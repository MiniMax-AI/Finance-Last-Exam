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
REL_ID_ATTR = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
MAX_ARCHIVE_BYTES = 256 * 1024 * 1024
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


class _MemberSizeError(ValueError):
    pass


class _ZipBudget:
    """Enforce a cumulative uncompressed read budget per zip archive."""

    def __init__(self, limit: int = MAX_ARCHIVE_BYTES) -> None:
        self.limit = limit
        self.used = 0

    def read(self, z: zipfile.ZipFile, name: str) -> bytes:
        info = z.getinfo(name)
        if info.file_size > self.limit or self.used + info.file_size > self.limit:
            raise _MemberSizeError(
                f'{name} exceeds the {self.limit // (1024 * 1024)} MiB cumulative uncompressed limit'
            )
        remaining = self.limit - self.used
        chunks: list[bytes] = []
        got = 0
        with z.open(info, 'r') as fh:
            while True:
                chunk = fh.read(min(1 << 20, remaining - got + 1))
                if not chunk:
                    break
                got += len(chunk)
                if got > remaining:
                    raise _MemberSizeError(
                        f'{name} exceeds the {self.limit // (1024 * 1024)} MiB cumulative uncompressed limit'
                    )
                chunks.append(chunk)
        self.used += got
        return b''.join(chunks)


def _worksheet_parts(z: zipfile.ZipFile, budget: _ZipBudget | None = None) -> list[str]:
    read_member = budget.read if budget is not None else (lambda zf, nm: zf.read(nm))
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
            rels_root = ET.fromstring(read_member(z, rels_name))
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
    when recalc_xlsx.py is invoked without --set overrides. Enforces a
    cumulative uncompressed read budget across archive members.
    """
    try:
        sheets_to_strip = set()
        with zipfile.ZipFile(src, 'r') as zin:
            budget_scan = _ZipBudget()
            for name in _worksheet_parts(zin, budget=budget_scan):
                root = ET.fromstring(budget_scan.read(zin, name))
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
            budget_copy = _ZipBudget()
            for info in zin.infolist():
                data = budget_copy.read(zin, info.filename)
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
    except _MemberSizeError as exc:
        raise SystemExit(str(exc))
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
    expected = outdir / f'{work.stem}.xlsx'
    if expected.is_file():
        return expected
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
    is_xlsm = src.suffix.lower() == '.xlsm'
    in_name = f'{rid}.in.xlsm' if is_xlsm else f'{rid}.in.xlsx'
    wb = openpyxl.load_workbook(src, keep_vba=is_xlsm)
    for ref, val in sets:
        sheet, cell = _split_ref(ref)
        wb[sheet][cell] = val
    wb.save(q / in_name)
    (q / f'{rid}.meta.json').write_text(json.dumps({'sets': sets}, ensure_ascii=False, default=str))
    (q / f'{rid}.ready').write_text('')
    for _ in range(400):
        done = q / f'{rid}.done'
        if done.exists():
            msg = done.read_text()
            if msg != 'ok':
                raise SystemExit(f'Recalculation failed: {msg}')
            out_dir = q / f'{rid}.out'
            out_xlsx = out_dir / f'{rid}.in.xlsx'
            return out_xlsx if out_xlsx.is_file() else (out_dir / in_name)
        time.sleep(0.5)
    raise SystemExit('Recalculation timed out')


def _recalc_direct(src: Path, sets: list[tuple[str, object]], tmpdir: Path) -> Path:
    import openpyxl

    is_xlsm = src.suffix.lower() == '.xlsm'
    work = tmpdir / ('input.xlsm' if is_xlsm else 'input.xlsx')
    outdir = tmpdir / 'out'
    outdir.mkdir(parents=True, exist_ok=True)
    if sets:
        wb = openpyxl.load_workbook(src, keep_vba=is_xlsm)
        for ref, val in sets:
            sheet, cell = _split_ref(ref)
            wb[sheet][cell] = val
        wb.save(work)
    else:
        _copy_stripping_cached_values(src, work)
    return _convert_local(work, outdir)


def _scan_workbook_xml(out_path: Path, want_errors: bool, want_formulas: bool) -> tuple[list[str], dict[str, int]]:
    """Scan only populated XML cell elements in O(populated cells) time and bounded RAM.

    Avoids openpyxl's full-grid iter_rows() expansion so sparse sheets (e.g. a
    single cell at XFD1048576) never materialize billions of empty cells.
    """
    errors: list[str] = []
    formulas: dict[str, int] = {}
    with zipfile.ZipFile(out_path, 'r') as z:
        budget = _ZipBudget()
        names = {i.filename for i in z.infolist()}
        by_lower = {n.lower(): n for n in names}

        shared_strings: list[str] = []
        if want_errors:
            ss_name = by_lower.get('xl/sharedstrings.xml')
            if ss_name:
                ss_root = ET.fromstring(budget.read(z, ss_name))
                for si in ss_root.findall(SHEET_NS + 'si'):
                    shared_strings.append(''.join(t.text or '' for t in si.iter(SHEET_NS + 't')))

        rel_map: dict[str, str] = {}
        rels_name = by_lower.get('xl/_rels/workbook.xml.rels')
        if rels_name:
            rels_root = ET.fromstring(budget.read(z, rels_name))
            for rel in rels_root:
                if not rel.tag.endswith('Relationship'):
                    continue
                if not rel.attrib.get('Type', '').endswith('/worksheet'):
                    continue
                rid = rel.attrib.get('Id') or ''
                target = (rel.attrib.get('Target') or '').replace('\\', '/').strip()
                if not rid or not target:
                    continue
                resolved = (
                    posixpath.normpath(target.lstrip('/'))
                    if target.startswith('/')
                    else posixpath.normpath(posixpath.join('xl', target))
                )
                if resolved in names:
                    rel_map[rid] = resolved
                elif resolved.lower() in by_lower:
                    rel_map[rid] = by_lower[resolved.lower()]

        sheet_entries: list[tuple[str, str]] = []
        wb_name = by_lower.get('xl/workbook.xml')
        if wb_name:
            wb_root = ET.fromstring(budget.read(z, wb_name))
            for sh in wb_root.iter(SHEET_NS + 'sheet'):
                title = sh.attrib.get('name') or ''
                rid = sh.attrib.get(REL_ID_ATTR) or ''
                part = rel_map.get(rid)
                if title and part:
                    sheet_entries.append((title, part))

        if not sheet_entries:
            for part in _worksheet_parts(z, budget=budget):
                sheet_entries.append((Path(part).stem, part))

        for title, part in sheet_entries:
            ws_root = ET.fromstring(budget.read(z, part))
            if ws_root.tag != SHEET_NS + 'worksheet':
                continue
            f_count = 0
            for cell in ws_root.iter(SHEET_NS + 'c'):
                if want_formulas:
                    f_el = cell.find(SHEET_NS + 'f')
                    if f_el is not None and (
                        (f_el.text or '').strip() or f_el.attrib.get('t') in ('shared', 'array')
                    ):
                        f_count += 1
                if want_errors:
                    ctype = cell.attrib.get('t', '')
                    val_str: str | None = None
                    if ctype == 'e' or ctype == 'str':
                        v_el = cell.find(SHEET_NS + 'v')
                        val_str = v_el.text if v_el is not None else None
                    elif ctype == 's':
                        v_el = cell.find(SHEET_NS + 'v')
                        if v_el is not None and v_el.text is not None:
                            try:
                                idx = int(v_el.text.strip())
                                if 0 <= idx < len(shared_strings):
                                    val_str = shared_strings[idx]
                            except ValueError:
                                pass
                    elif ctype == 'inlineStr':
                        is_el = cell.find(SHEET_NS + 'is')
                        if is_el is not None:
                            val_str = ''.join(is_el.itertext())
                    if isinstance(val_str, str) and val_str.strip().upper() in EXCEL_ERRORS:
                        coord = cell.attrib.get('r') or '?'
                        errors.append(f'{title}!{coord}={val_str.strip()}')
            if want_formulas:
                formulas[title] = f_count
    return errors, formulas


def _read_cells_readonly(out_path: Path, refs: list[str]) -> dict[str, object]:
    if not refs:
        return {}
    import openpyxl
    from openpyxl.utils.cell import coordinate_to_tuple

    wb = openpyxl.load_workbook(out_path, data_only=True, read_only=True)
    try:
        out: dict[str, object] = {}
        for ref in refs:
            sheet, cell = _split_ref(ref)
            row_idx, col_idx = coordinate_to_tuple(cell)
            ws = wb[sheet]
            row_iter = ws.iter_rows(
                min_row=row_idx,
                max_row=row_idx,
                min_col=col_idx,
                max_col=col_idx,
                values_only=True,
            )
            first_row = next(row_iter, None)
            out[ref] = first_row[0] if first_row else None
        return out
    finally:
        wb.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file', type=Path)
    ap.add_argument('--set', nargs='*', default=[], help='Cell overrides as Sheet!Cell=Value')
    ap.add_argument('--read', nargs='*', default=[], help='Cells to read as Sheet!Cell')
    ap.add_argument('--errors', action='store_true', help='List all Excel formula error cells')
    ap.add_argument('--count-formulas', action='store_true', help='Count formula cells per sheet')
    ap.add_argument(
        '--save-recalculated',
        type=Path,
        default=None,
        help='Optional path to save a copy of the LibreOffice-recalculated .xlsx',
    )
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

        if args.save_recalculated is not None:
            args.save_recalculated.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(out_path, args.save_recalculated)

        res: dict[str, object] = {'read': _read_cells_readonly(out_path, args.read)}
        if args.errors or args.count_formulas:
            errors, formulas = _scan_workbook_xml(
                out_path,
                want_errors=bool(args.errors),
                want_formulas=bool(args.count_formulas),
            )
            if args.errors:
                res['errors'] = errors
            if args.count_formulas:
                res['formulas'] = formulas
        print(json.dumps(res, ensure_ascii=False, default=str))
    except _MemberSizeError as exc:
        raise SystemExit(str(exc))
    finally:
        if tmpdir is not None:
            shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == '__main__':
    main()
