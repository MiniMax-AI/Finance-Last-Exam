"""Gates G1-G6; stream workbook XML without openpyxl's numeric coercion.

Non-finite numeric cells are reported, not treated as broken ZIP/XML. Non-finite
formula caches count as missing. More than half of summary formulas missing
caches fails G3. G1/G5/G6 and manual decisions: future data in backtest
calculations fails; rationale-only later valuations are for the judge's fixed
two-point deduction. Never rewrites an existing report.
Shared gate logic and column lists come from check_gates_base.py; check_gates.py sets the directories.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_gates_base as base

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "input"
GOLDEN = ROOT / "audit" / "golden_include_2020_terms"
REQUIRED_FILES = base.REQUIRED_FILES
RAW_SHEETS = {"premium_raw", "claim_raw", "vehicle_raw"}
MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
STRICT_NS = "http://purl.oclc.org/ooxml/spreadsheetml/main"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


class WorkbookXML:
    """Read worksheet cells one row at a time; never materialize a raw sheet."""

    def __init__(self, path: Path):
        self.archive = ZipFile(path)
        try:
            workbook = ET.fromstring(self.archive.read("xl/workbook.xml"))
            if local(workbook.tag) != "workbook":
                raise ValueError("xl/workbook.xml is not a workbook")
            relations = ET.fromstring(self.archive.read("xl/_rels/workbook.xml.rels"))
            targets = {}
            for rel in relations:
                if rel.attrib.get("TargetMode") == "External":
                    continue
                target = rel.attrib.get("Target", "")
                targets[rel.attrib.get("Id")] = posixpath.normpath(
                    target.lstrip("/") if target.startswith("/") else posixpath.join("xl", target)
                )
            self.sheets = {}
            for sheet in workbook.iter():
                if local(sheet.tag) != "sheet":
                    continue
                name = sheet.attrib["name"]
                relation = next((v for k, v in sheet.attrib.items() if local(k) == "id"), None)
                if relation not in targets:
                    raise ValueError(f"worksheet {name} has no internal relationship")
                if name.lower() in {n.lower() for n in self.sheets}:
                    raise ValueError(f"duplicate worksheet {name}")
                target = targets[relation]
                if target not in self.archive.namelist():
                    raise ValueError(f"worksheet {name} XML is missing")
                self.sheets[name] = target
            if not self.sheets:
                raise ValueError("workbook has no worksheets")
        except Exception:
            self.archive.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.archive.close()

    def rows(self, name: str):
        """Yield (reference, value, formula, missing_cache, nonfinite, excel_error) tuples.

        Shared strings remain indices here: gate number scans need numeric cells
        only. Their table and all other XML parts are separately validated.
        """
        with self.archive.open(self.sheets[name]) as source:
            stack = []
            root_seen = False
            for event, elem in ET.iterparse(source, events=("start", "end")):
                if event == "start":
                    if not root_seen:
                        root_seen = True
                        if local(elem.tag) != "worksheet" or not elem.tag.startswith(("{" + MAIN_NS + "}", "{" + STRICT_NS + "}")):
                            raise ValueError(f"{name}: invalid worksheet root")
                    stack.append(elem)
                    continue
                if local(elem.tag) == "row":
                    cells = []
                    for cell in elem:
                        if local(cell.tag) != "c":
                            continue
                        children = {local(child.tag): child for child in cell}
                        formula = "f" in children
                        value_node = children.get("v")
                        text = value_node.text if value_node is not None else None
                        kind = cell.attrib.get("t", "n")
                        nonfinite = None
                        value = None
                        if kind == "n" and text is not None and text.strip():
                            value = float(text)
                            if not math.isfinite(value):
                                nonfinite, value = text, None
                        elif kind == "b" and text is not None:
                            if text not in {"0", "1"}:
                                raise ValueError(f"{name}!{cell.attrib.get('r')}: invalid boolean {text!r}")
                            value = bool(int(text))
                        elif kind == "inlineStr":
                            value = "".join(node.text or "" for node in cell.iter() if local(node.tag) == "t")
                        elif text is not None:
                            value = text
                        missing = formula and (value is None or value == "" or kind == "e")
                        cells.append((cell.attrib.get("r", "?"), value, formula, missing, nonfinite,
                                      text if kind == "e" else None))
                    yield cells
                    elem.clear()
                    if len(stack) > 1:
                        stack[-2].remove(elem)
                stack.pop()

    def validate_other_parts(self):
        """Check XML syntax/ZIP CRC also outside scanned worksheets."""
        scanned = set(self.sheets.values()) | {"xl/workbook.xml", "xl/_rels/workbook.xml.rels"}
        for info in self.archive.infolist():
            if info.filename in scanned or info.is_dir():
                continue
            with self.archive.open(info) as source:
                if info.filename.endswith((".xml", ".rels")):
                    stack = []
                    for event, elem in ET.iterparse(source, events=("start", "end")):
                        if event == "start":
                            stack.append(elem)
                        else:
                            elem.clear()
                            if len(stack) > 1:
                                stack[-2].remove(elem)
                            stack.pop()
                else:
                    while source.read(1024 * 1024):
                        pass  # consume each member so CRC failures cannot be hidden


@lru_cache(maxsize=4)
def _scan_workbook(path: str, size: int, mtime_ns: int) -> dict:
    del size, mtime_ns  # these are cache invalidation keys
    result = {"sheets": [], "formula_cells": 0, "missing_formula_caches": 0,
              "nonfinite_numeric_cells": 0, "nonfinite_formula_caches": 0,
              "nonfinite_examples": [], "excel_error_cells": 0, "excel_error_examples": [],
              "summary_numeric_cells": 0, "numbers": []}
    with WorkbookXML(Path(path)) as workbook:
        result["sheets"] = list(workbook.sheets)
        for name in workbook.sheets:
            raw = name.lower() in RAW_SHEETS
            for row in workbook.rows(name):
                for ref, value, formula, missing, nonfinite, excel_error in row:
                    if excel_error is not None:
                        result["excel_error_cells"] += 1
                        if len(result["excel_error_examples"]) < 100:
                            result["excel_error_examples"].append({"sheet": name, "cell": ref,
                                                                   "value": excel_error, "formula": formula})
                    if nonfinite is not None:
                        result["nonfinite_numeric_cells"] += 1
                        result["nonfinite_formula_caches"] += bool(formula and not raw)
                        if len(result["nonfinite_examples"]) < 100:
                            result["nonfinite_examples"].append({"sheet": name, "cell": ref,
                                                                  "value": nonfinite, "formula": formula})
                    if raw:
                        continue
                    result["formula_cells"] += formula
                    result["missing_formula_caches"] += missing
                    if isinstance(value, (int, float)) and not isinstance(value, bool):
                        result["numbers"].append(float(value))
        workbook.validate_other_parts()
    result["summary_numeric_cells"] = len(result["numbers"])
    return result


def scan_workbook(path: Path) -> dict:
    path = path.resolve()
    stat = path.stat()
    return _scan_workbook(str(path), stat.st_size, stat.st_mtime_ns)


def uncached_formula_cells(path: Path) -> tuple[int, int]:
    result = scan_workbook(path)
    return result["formula_cells"], result["missing_formula_caches"]


def diagnostics(scan: dict) -> dict:
    return {k: v for k, v in scan.items() if k != "numbers"}


def signatures() -> dict:
    premium = pd.read_csv(INPUT / "premium_data.csv")
    vehicle = pd.read_csv(INPUT / "vehicle_data.csv")
    rows_per_term = premium.groupby("policy term id").size()
    km_per_term = vehicle.groupby("policy term id")["annual mileage km"].sum()
    joined_km = float((km_per_term * rows_per_term.reindex(km_per_term.index).fillna(0)).sum())
    return {
        "full term premium summed over payment rows": float(premium["full term premium"].sum()),
        "number of insured cars summed over payment rows": float(premium["number of insured cars"].sum()),
        "annual mileage km summed after joining vehicle rows to payment rows": joined_km,
        "Indicated premium summed over payment rows": float(premium["Indicated premium"].sum()),
    }


def signature_reference() -> dict:
    premium = pd.read_csv(INPUT / "premium_data.csv", usecols=["policy term id", "full term premium"])
    return {"input_directory": "input", "signatures": signatures(),
            "deduplicated_full_term_premium": float(premium.drop_duplicates("policy term id")["full term premium"].sum())}


def collect_numbers(out_dir: Path, errors: list | None = None, scans: dict | None = None) -> dict[str, list[float]]:
    found = {}
    for path in sorted(out_dir.iterdir()):
        if not path.is_file():
            continue
        try:
            if path.suffix.lower() in {".md", ".csv", ".txt"}:
                found[path.name] = [v for v in base.numbers_in_text(path.read_text(encoding="utf-8", errors="ignore")) if math.isfinite(v)]
            elif path.suffix.lower() == ".docx":
                found[path.name] = [v for v in base.numbers_in_text(base.docx_text(path)) if math.isfinite(v)]
            elif path.suffix.lower() == ".xlsx":
                scan = scan_workbook(path)
                found[path.name] = scan["numbers"]
                if scans is not None:
                    scans[path.name] = diagnostics(scan)
        except Exception as exc:
            if errors is not None:
                errors.append(f"{path.name}: {type(exc).__name__}: {exc}")
            else:
                raise  # callers must not silently lose the rest of a workbook
    return found


def gate_g2(out_dir: Path) -> dict:
    reference = signature_reference()
    hits, errors, scans = [], [], {}
    for filename, values in collect_numbers(out_dir, errors, scans).items():
        if filename in {"claim_development.csv", "backtest_2024.csv"}:
            continue
        for label, target in reference["signatures"].items():
            if "cars" in label:
                matched = any(v.is_integer() and v == target for v in values)
            else:
                matched = any(abs(v - target) <= 0.001 * target for v in values if v > 0)
            if matched:
                hits.append(f"{filename}: value matching {label} ({target:,.0f})")
    result = {"status": "FLAG" if hits or errors else "PASS",
              "detail": hits + errors or "no inflated-sum signatures found (judge still checks cash used as earned premium)",
              "signature_reference": reference, "workbook_scan": scans, "scan_errors": errors}
    if hits:
        result["judge_instruction"] = "FAIL unless the number is shown only as an explicitly labelled wrong-method contrast."
    return result


def gate_g1(out_dir: Path) -> dict:
    # check_gates_base.gate_g1 with this module's golden directory.
    saved = base.GOLDEN
    try:
        base.GOLDEN = GOLDEN
        return base.gate_g1(out_dir)
    finally:
        base.GOLDEN = saved


def gate_g3(out_dir: Path) -> dict:
    problems = [f"missing {name}" for name in REQUIRED_FILES if not (out_dir / name).is_file()]
    for name, columns in (("claim_development.csv", base.COLUMNS), ("backtest_2024.csv", base.BACKTEST_COLUMNS)):
        path = out_dir / name
        if path.is_file():
            try:
                frame = pd.read_csv(path)
                if list(frame.columns) != columns:
                    problems.append(f"{name} columns do not match the required schema")
                if frame.empty:
                    problems.append(f"{name} is empty")
            except Exception as exc:
                problems.append(f"{name} unreadable: {exc}")
    for name, columns in (("policy_year_adequacy.csv", base.MIN_COLUMNS_POLICY_YEAR),
                          ("province_cross_province_analysis.csv", base.MIN_COLUMNS_PROVINCE),
                          ("indication_summary.csv", base.MIN_COLUMNS_INDICATION)):
        path = out_dir / name
        if path.is_file():
            try:
                missing = [c for c in columns if c not in pd.read_csv(path, nrows=0).columns]
                if missing:
                    problems.append(f"{name} lacks required columns {missing}")
            except Exception as exc:
                problems.append(f"{name} unreadable: {exc}")
    workbook_diagnostics = None
    wb_path = out_dir / REQUIRED_FILES[0]
    if wb_path.is_file():
        try:
            scan = scan_workbook(wb_path)
            workbook_diagnostics = diagnostics(scan)
            sheets = {s.lower() for s in scan["sheets"]}
            for name in sorted(RAW_SHEETS - sheets):
                problems.append(f"workbook lacks {name}")
            formulas, missing = scan["formula_cells"], scan["missing_formula_caches"]
            if formulas and missing / formulas > 0.5:
                problems.append(f"workbook saved without calculated values: {missing:,} of {formulas:,} formula cells "
                                "outside the raw sheets have no usable cached value (recalculate before saving)")
        except Exception as exc:
            problems.append(f"workbook cannot be opened: {type(exc).__name__}: {exc}")
    deck_warnings: list[str] = []
    deck = out_dir / "pricing_committee_deck.pptx"
    if deck.is_file():
        try:
            with ZipFile(deck) as archive:
                slides = [n for n in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
            if not slides:
                problems.append("pricing_committee_deck.pptx has 0 slides (at least 1 required)")
            elif len(slides) > base.MAX_SLIDES:
                deck_warnings.append(
                    f"pricing_committee_deck.pptx has {len(slides)} slides (exceeds {base.MAX_SLIDES}-slide target; "
                    "scored under D5.1, not a G3 gate failure)."
                )
        except Exception as exc:
            problems.append(f"pricing_committee_deck.pptx cannot be opened: {exc}")
    for name in ("technical_memo.md", "diagnose_report.md", "executive_summary.md", "executive_email.md"):
        path = out_dir / name
        if path.is_file() and len(path.read_text(encoding="utf-8", errors="ignore").strip()) < 200:
            problems.append(f"{name} is empty or a stub")
    memo = out_dir / "committee_memo.docx"
    if memo.is_file():
        try:
            if len(base.docx_text(memo).strip()) < 200:
                problems.append("committee_memo.docx is empty or a stub")
        except Exception as exc:
            problems.append(f"committee_memo.docx cannot be opened: {exc}")
    result = {"status": "FAIL" if problems else "PASS", "detail": problems or "all core deliverables usable"}
    warnings_list: list[str] = list(deck_warnings)
    if workbook_diagnostics is not None:
        result["workbook_scan"] = workbook_diagnostics
        if workbook_diagnostics["nonfinite_numeric_cells"] or workbook_diagnostics["excel_error_cells"]:
            warnings_list.append("Non-finite numeric cells and Excel errors are local defects; see workbook_scan. "
                                 "Unusable formula caches count as missing. These defects remain subject to the rubric; "
                                 "this warning alone is not a G3 veto.")
    if warnings_list:
        result["warnings"] = warnings_list
    return result


gate_g5 = base.gate_g5
gate_g6 = base.gate_g6
indication_levels = base.indication_levels


def evaluate(out_dir: Path) -> dict:
    report = {
        "G1_reserves_summed": gate_g1(out_dir),
        "G2_repeated_term_fields_summed": gate_g2(out_dir),
        "G3_core_deliverables_unusable": gate_g3(out_dir),
        "G4_external_or_fabricated_data": {"status": "MANUAL", "detail": "judge must confirm no external data, real regulation, industry factors or fabricated records"},
        "G5_backtest_future_information": gate_g5(out_dir),
        "G6_projection_as_observed": gate_g6(out_dir),
    }
    statuses = {g["status"] for g in report.values()}
    report["D1_indication_levels"] = indication_levels(out_dir)
    report["result"] = ("ZERO (gate failed)" if "FAIL" in statuses else
                        "PENDING JUDGE (flags or manual gates remain)" if statuses & {"FLAG", "MANUAL"} else "PASS")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submission", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.report and args.report.exists():
        parser.error(f"refusing to overwrite existing report: {args.report}")
    report = evaluate(args.submission)
    text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    if args.report:
        with args.report.open("x", encoding="utf-8") as stream:
            stream.write(text + "\n")
    print(text)
    statuses = {value["status"] for value in report.values() if isinstance(value, dict) and "status" in value}
    return 1 if "FAIL" in statuses else 2 if "FLAG" in statuses else 0


if __name__ == "__main__":
    raise SystemExit(main())
