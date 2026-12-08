"""Script checkpoints (A2.1-A2.3, A9.1, B1.1, B1.2, D1.1, D1.2, E1.1) and script zero conditions.

Runs check_gates.py and check_claim_development.py (claim_development against the goldens that exclude or
include the 2020-term claims; the backtest additionally accepts the indemnity-only "reported loss" reading of
prompt B2.5); Claim_Raw = 195,246 rows; raw header detection uses the supplied input files. The workbook
must have 24 sheets (including Renewal_Cohorts).
All reports go to a new output directory; existing output is refused.
This script reports checkpoints only and does not calculate a formal total.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grade_script_part_base as base

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "input"
REQUIRED_FILES = base.REQUIRED_FILES
REQUIRED_SHEETS = list(base.REQUIRED_SHEETS)
assert len(REQUIRED_SHEETS) == 24 and "Renewal_Cohorts" in REQUIRED_SHEETS
RAW_ROWS = dict(base.RAW_ROWS, Claim_Raw=195246)
GATES_SCRIPT = "check_gates.py"
DEV_SCRIPT = "check_claim_development.py"
RAW_SOURCES = base.RAW_SOURCES


def run(script: str, sub: Path, report: Path, executions: list) -> dict:
    if report.exists():
        raise FileExistsError(f"refusing to overwrite existing report: {report}")
    command = [sys.executable, str(ROOT / "scripts" / script), "--submission", str(sub), "--report", str(report)]
    process = subprocess.run(command, capture_output=True, text=True, cwd=ROOT, timeout=3600)
    executions.append({"command": command, "returncode": process.returncode})
    allowed = {0, 1, 2} if script == GATES_SCRIPT else {0, 1}
    try:
        result = json.loads(report.read_text(encoding="utf-8"))
        if process.returncode not in allowed:
            return {"error": f"exit {process.returncode}: {(process.stdout + process.stderr)[-2000:]}"}
        return result
    except Exception as exc:
        return {"error": f"{exc}: {(process.stdout + process.stderr)[-2000:]}"}


def count_rows(ws, source: str) -> int:
    """Header/fallback row counting, with the headers of the supplied input files."""
    with (INPUT / source).open(newline="", encoding="utf-8-sig") as stream:
        head = [base._norm(c) for c in next(csv.reader(stream))[:2]]
    total = after_header = 0
    found = False
    for row in ws.iter_rows(values_only=True):
        if not any(v is not None and v != "" for v in row):
            continue
        total += 1
        if not found:
            cells = [base._norm(v) for v in row if v is not None and v != ""][:2]
            if cells == head:
                found = True
            continue
        after_header += 1
    return after_header if found else max(total - 1, 0)


def workbook_facts(path: Path) -> dict:
    # Only raw worksheets are traversed with openpyxl. Summary n=nan cells are
    # never coerced by this reader; the gate uses streaming XML for summaries.
    from openpyxl import load_workbook
    workbook = None
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
        names = workbook.sheetnames
        lower = {s.lower(): s for s in names}
        raw = {s: count_rows(workbook[lower[s.lower()]], RAW_SOURCES[s]) if s.lower() in lower else None
               for s in RAW_ROWS}
        return {"sheets": names, "missing_sheets": [s for s in REQUIRED_SHEETS if s.lower() not in lower],
                "raw_rows": raw, "header_source": "input", "required_sheet_count": len(REQUIRED_SHEETS)}
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"[:500]}
    finally:
        if workbook is not None:
            workbook.close()


def golden_compatibility() -> dict:
    # The exclude-basis golden must equal audit/golden (used by the base checks); the include-basis golden is recorded by hash.
    evidence = {}
    for name in ("claim_development_golden.csv", "backtest_2024_actuals_golden.csv"):
        base_path = ROOT / "audit" / "golden" / name
        exclude = ROOT / "audit" / "golden_matched_basis" / name
        include = ROOT / "audit" / "golden_include_2020_terms" / name
        h = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in
             (("base", base_path), ("exclude", exclude), ("include", include))}
        if h["base"] != h["exclude"]:
            raise ValueError(f"exclude-basis golden differs from audit/golden: {name}")
        evidence[name] = {"exclude_py2020": str(exclude.relative_to(ROOT)), "include_py2020": str(include.relative_to(ROOT)), "sha256": h,
                          "exclude_equals_base": True}
    return evidence


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submission", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sub, out = args.submission.resolve(), args.out.resolve()
    if out.exists():
        parser.error(f"refusing to overwrite existing output directory: {out}")
    if not sub.is_dir():
        parser.error(f"submission is not a directory: {sub}")
    compatibility = golden_compatibility()
    out.mkdir(parents=True, exist_ok=False)
    executions = []
    gates = run(GATES_SCRIPT, sub, out / "gates.json", executions)
    dev = run(DEV_SCRIPT, sub, out / "dev.json", executions)
    cd, bt = dev.get("claim_development") or {}, dev.get("backtest_2024") or {}
    a2, cdc, btc = cd.get("a2_checks") or {}, cd.get("checks") or {}, bt.get("checks") or {}
    fa = cd.get("field_accuracy") or {}
    wb = workbook_facts(sub / REQUIRED_FILES[0])
    files = sorted(p.name for p in sub.iterdir() if p.is_file() and not p.name.startswith("_collect_manifest"))
    devfmt = base.dev_format(sub / "claim_development.csv")
    inddec = base.indication_decimals(sub / "indication_summary.csv")
    levels = gates.get("D1_indication_levels") or {}
    g3 = gates.get("G3_core_deliverables_unusable") or {}
    scores = {
        "A2.1": 0.5 if a2.get("A2.1_counts_amounts_ratios_correct") else 0.0,
        "A2.2": 0.5 if a2.get("A2.2_avg_case_os_per_open_correct") else 0.0,
        "A2.3": 0.5 if a2.get("A2.3_avg_paid_per_closed_excl_cwp_correct") else 0.0,
        "A9.1": 0.5 if all(btc.get(k) for k in ("observed_2024_09_30_correct", "actual_2026_09_30_correct",
                                               "projection_arithmetic", "difference_arithmetic", "ratio_arithmetic")) else 0.0,
        "B1.1": 0.5 if wb.get("raw_rows") == RAW_ROWS else 0.0,
        "B1.2": 0.5 if wb.get("sheets") and not wb.get("missing_sheets") else 0.0,
        "D1.1": 0.5 if (all(cdc.get(k) for k in ("columns_exact", "no_duplicate_cells", "all_cells_present", "no_extra_cells",
                                                "dev_age_correct")) and btc.get("columns_exact") and devfmt["ok"]) else 0.0,
        "D1.2": 0.5 if (levels.get("ok") and inddec["ok"] and "lacks required columns" not in json.dumps(g3)) else 0.0,
        "E1.1": 0.5 if files == sorted(REQUIRED_FILES) else 0.0,
    }
    zero = {
        "A2": not (fa.get("indemnity_case_os") == 1.0 and fa.get("alae_case_os") == 1.0) or not cdc.get("columns_exact"),
        "A9": not (sub / "backtest_2024.csv").exists(),
        "B1": any(v is not None and v < RAW_ROWS[k] for k, v in (wb.get("raw_rows") or {}).items()),
        "D1": not cdc.get("columns_exact"),
        "E1": any(f not in files for f in REQUIRED_FILES),
    }
    statuses = {k.split("_")[0]: v.get("status") for k, v in gates.items() if isinstance(v, dict) and "status" in v}
    errors = {k: v["error"] for k, v in (("gates", gates), ("dev", dev), ("workbook", wb))
              if isinstance(v, dict) and "error" in v}
    report = {
        "submission": str(sub), "claim_basis": dev.get("basis"), "claim_basis_scores": dev.get("basis_scores"), "backtest_basis": dev.get("backtest_basis"), "backtest_basis_scores": dev.get("backtest_basis_scores"), "script_checkpoints": scores, "script_zero": zero,
        "gate_status_script": statuses,
        "gate_detail_script": {k.split("_")[0]: v.get("detail") for k, v in gates.items() if isinstance(v, dict) and "status" in v},
        "facts": {"files": files, "workbook": wb, "claim_development_checks": cdc, "a2_checks": a2,
                  "field_accuracy": fa, "backtest_checks": btc, "dev_format": devfmt, "indication_levels": levels,
                  "indication_decimals": inddec, "golden_compatibility": compatibility},
        "executions": executions, "script_errors": errors,
    }
    with (out / "script_part.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"script_checkpoints": scores, "script_zero": zero, "gates": statuses, "errors": errors}, ensure_ascii=False))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
