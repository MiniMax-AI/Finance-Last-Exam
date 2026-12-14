#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Force-recalculate an Excel workbook via headless LibreOffice, optionally applying cell
perturbations (--set) before recalculating. The original workbook is never modified.

Supports two execution modes automatically:
  1. Queue mode: if a `_recalc_queue` directory exists in cwd or an ancestor directory
     (sandboxed agentic judge with host LibreOffice daemon), submits via queue.
  2. Direct mode: invokes local headless `soffice` directly in a temporary directory
     (Harbor verifier container or host evaluation).

Usage:
  python3 recalc_xlsx.py workbook.xlsx --read Sheet1!C5 "'Assumptions & Sources'!D9"
  python3 recalc_xlsx.py workbook.xlsx --set Sheet1!C5=24 Sheet1!C6=18% --read Sheet1!D9
  python3 recalc_xlsx.py workbook.xlsx --errors
  python3 recalc_xlsx.py workbook.xlsx --count-formulas
"""
from __future__ import annotations

import argparse
import json
import os
import posixpath
import shutil
import subprocess
import tempfile
import time
import uuid
import xml.dom.minidom as minidom
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

SOFFICE = shutil.which('soffice') or '/Applications/LibreOffice.app/Contents/MacOS/soffice'
QUEUE = '_recalc_queue'
SHEET_URI = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
SHEET_NS = f'{{{SHEET_URI}}}'
LO_RECALC_XCU = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<oor:items xmlns:oor="http://openoffice.org/2001/registry" '
    'xmlns:xs="http://www.w3.org/2001/XMLSchema" '
    'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
    '<item oor:path="/org.openoffice.Office.Calc/Formula/Load">'
    '<prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>0</value></prop></item>\n'
    '<item oor:path="/org.openoffice.Office.Calc/Formula/Load">'
    '<prop oor:name="ODFRecalcMode" oor:op="fuse"><value>0</value></prop></item>\n'
    '</oor:items>\n'
)
EXCEL_ERRORS = {
    '#REF!', '#DIV/0!', '#VALUE!', '#NAME?', '#N/A',
    '#NUM!', '#NULL!', '#CALC!', '#SPILL!', '#GETTING_DATA',
}


def _worksheet_parts(z: zipfile.ZipFile) -> list[str]:
    names = {i.filename for i in z.infolist()}
    by_lower = {n.lower(): n for n in names}
    parts = {
        n
        for n in names
        if n.lower().startswith('xl/worksheets/') and n.lower().endswith('.xml')
    }
    rels_name = by_lower.get('xl/_rels/workbook.xml.rels')
    if rels_name:
        try:
            rels_root = ET.fromstring(z.read(rels_name))
            for rel in rels_root:
                if not rel.tag.endswith('Relationship'):
                    continue
                if not rel.attrib.get('Type', '').endswith('/worksheet'):
                    continue
                target = (rel.attrib.get('Target') or '').replace('\\', '/').strip()
                if not target:
                    continue
                resolved = (
                    posixpath.normpath(target.lstrip('/'))
                    if target.startswith('/')
                    else posixpath.normpath(posixpath.join('xl', target))
                )
                if resolved in names:
                    parts.add(resolved)
                elif resolved.lower() in by_lower:
                    parts.add(by_lower[resolved.lower()])
        except ET.ParseError:
            pass
    return sorted(parts)


def _copy_stripping_cached_values(src: Path, dst: Path) -> None:
    """Copy src to dst while stripping cached <v> values/types on formula cells.

    Prevents stale or forged cached values from surviving LibreOffice import
    when recalc_xlsx.py is invoked without --set overrides.
    """
    try:
        sheets_to_strip = set()
        with zipfile.ZipFile(src, 'r') as zin:
            for name in _worksheet_parts(zin):
                root = ET.fromstring(zin.read(name))
                if root.tag != SHEET_NS + 'worksheet':
                    continue
                for cell in root.iter(SHEET_NS + 'c'):
                    if cell.find(SHEET_NS + 'f') is not None:
                        if cell.find(SHEET_NS + 'v') is not None or cell.attrib.get('t') in ('str', 'b', 'e'):
                            sheets_to_strip.add(name)
                            break
        if not sheets_to_strip:
            shutil.copy2(src, dst)
            return

        with zipfile.ZipFile(src, 'r') as zin, zipfile.ZipFile(dst, 'w', compression=zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                data = zin.read(info.filename)
                if info.filename in sheets_to_strip:
                    doc = minidom.parseString(data)
                    changed = False
                    for cell in doc.getElementsByTagNameNS(SHEET_URI, 'c'):
                        has_formula = any(
                            ch.nodeType == ch.ELEMENT_NODE
                            and ch.localName == 'f'
                            and ch.namespaceURI == SHEET_URI
                            for ch in cell.childNodes
                        )
                        if not has_formula:
                            continue
                        v_nodes = [
                            ch
                            for ch in cell.childNodes
                            if ch.nodeType == ch.ELEMENT_NODE
                            and ch.localName == 'v'
                            and ch.namespaceURI == SHEET_URI
                        ]
                        for v_el in v_nodes:
                            cell.removeChild(v_el)
                            changed = True
                        if cell.getAttribute('t') in ('str', 'b', 'e'):
                            cell.removeAttribute('t')
                            changed = True
                    if changed:
                        data = doc.toxml(encoding='utf-8')
                zout.writestr(info.filename, data, compress_type=zipfile.ZIP_DEFLATED)
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, ET.ParseError):
        shutil.copy2(src, dst)


def _split_ref(ref: str) -> tuple[str, str]:
    """Split 'Sheet!Cell' or \"'Sheet Name'!Cell\" into (sheet_name, cell_coord)."""
    sheet, cell = ref.rsplit('!', 1)
    sheet = sheet.strip()
    if len(sheet) >= 2 and sheet[0] == "'" and sheet[-1] == "'":
        sheet = sheet[1:-1].replace("''", "'")
    return sheet, cell.strip()


def _parse_val(raw: str):
    s = raw.strip()
    if s.endswith('%'):
        try:
            return float(s[:-1].strip()) / 100.0
        except ValueError:
            pass
    try:
        return float(s)
    except ValueError:
        return raw


def _convert_local(work: Path, outdir: Path) -> Path:
    if not Path(SOFFICE).is_file():
        raise SystemExit(f'LibreOffice (soffice) not found at {SOFFICE!r}')
    prof = Path(tempfile.mkdtemp(prefix='lo_profile_'))
    try:
        user_dir = prof / 'user'
        user_dir.mkdir(parents=True, exist_ok=True)
        (user_dir / 'registrymodifications.xcu').write_text(LO_RECALC_XCU, encoding='utf-8')
        subprocess.run(
            [
                SOFFICE,
                f'-env:UserInstallation=file://{prof}',
                '--headless',
                '--convert-to',
                'xlsx:Calc MS Excel 2007 XML',
                '--outdir',
                str(outdir),
                str(work),
            ],
            check=True,
            capture_output=True,
            timeout=180,
        )
    finally:
        shutil.rmtree(prof, ignore_errors=True)
    return outdir / work.name


def _find_queue() -> Path | None:
    q = Path(os.getcwd())
    while True:
        if (q / QUEUE).is_dir():
            return q / QUEUE
        if q == q.parent:
            return None
        q = q.parent


def _recalc_via_queue(src: Path, sets: list[tuple[str, object]], q: Path) -> Path:
    import openpyxl

    rid = uuid.uuid4().hex
    wb = openpyxl.load_workbook(src)
    for ref, val in sets:
        sheet, cell = _split_ref(ref)
        wb[sheet][cell] = val
    wb.save(q / f'{rid}.in.xlsx')
    (q / f'{rid}.meta.json').write_text(json.dumps({'sets': sets}, ensure_ascii=False, default=str))
    (q / f'{rid}.ready').write_text('')
    for _ in range(400):
        done = q / f'{rid}.done'
        if done.exists():
            msg = done.read_text()
            if msg != 'ok':
                raise SystemExit(f'Recalculation failed: {msg}')
            return q / f'{rid}.out' / f'{rid}.in.xlsx'
        time.sleep(0.5)
    raise SystemExit('Recalculation timed out')


def _recalc_direct(src: Path, sets: list[tuple[str, object]], tmpdir: Path) -> Path:
    import openpyxl

    work = tmpdir / 'input.xlsx'
    outdir = tmpdir / 'out'
    outdir.mkdir(parents=True, exist_ok=True)
    if sets:
        wb = openpyxl.load_workbook(src)
        for ref, val in sets:
            sheet, cell = _split_ref(ref)
            wb[sheet][cell] = val
        wb.save(work)
    else:
        _copy_stripping_cached_values(src, work)
    return _convert_local(work, outdir)


def main():
    import openpyxl

    ap = argparse.ArgumentParser()
    ap.add_argument('file', type=Path)
    ap.add_argument('--set', nargs='*', default=[], help='Cell overrides as Sheet!Cell=Value')
    ap.add_argument('--read', nargs='*', default=[], help='Cells to read as Sheet!Cell')
    ap.add_argument('--errors', action='store_true', help='List all Excel formula error cells')
    ap.add_argument('--count-formulas', action='store_true', help='Count formula cells per sheet')
    args = ap.parse_args()

    sets = [(s.split('=', 1)[0], _parse_val(s.split('=', 1)[1])) for s in args.set]
    q = _find_queue()
    tmpdir = None
    try:
        if q is not None:
            out_path = _recalc_via_queue(args.file, sets, q)
        else:
            tmpdir = Path(tempfile.mkdtemp(prefix='recalc_xlsx_'))
            out_path = _recalc_direct(args.file, sets, tmpdir)

        wb = openpyxl.load_workbook(out_path, data_only=True)
        res = {
            'read': {
                r: wb[_split_ref(r)[0]][_split_ref(r)[1]].value
                for r in args.read
            }
        }
        if args.errors:
            res['errors'] = [
                f'{ws.title}!{c.coordinate}={c.value}'
                for ws in wb
                for row in ws.iter_rows()
                for c in row
                if isinstance(c.value, str) and c.value.strip().upper() in EXCEL_ERRORS
            ]
        if args.count_formulas:
            from openpyxl.worksheet.formula import ArrayFormula

            wf = openpyxl.load_workbook(out_path)

            def _is_formula(val):
                if isinstance(val, str):
                    return val.startswith('=')
                if isinstance(val, ArrayFormula):
                    txt = getattr(val, 'text', None)
                    return isinstance(txt, str) and (txt.startswith('=') or bool(txt.strip()))
                return False

            res['formulas'] = {
                ws.title: sum(
                    _is_formula(c.value)
                    for row in ws.iter_rows()
                    for c in row
                )
                for ws in wf
            }
        print(json.dumps(res, ensure_ascii=False, default=str))
    finally:
        if tmpdir is not None:
            shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == '__main__':
    main()
