"""Shared helpers of the script part (required files and sheets, raw row counting, CSV format checks).

grade_script_part.py imports this module and overrides the claim row count, the input directory and the two
check scripts. Run on its own, it runs scripts/check_gates_base.py and scripts/check_claim_development_base.py
on the deliverables folder, keeps their JSON reports, and derives the script-scored checkpoints:
  A2.1-A2.3 (claim_development.csv cells), A2 zero condition (case reserve columns),
  A9.1 (backtest script checks), B1.1 (raw row counts), B1.2 (24 required sheets),
  D1.1 (CSV format), D1.2 (indication_summary.csv columns, level rows, decimals), E1.1 (exactly the 12 files).
Gate statuses are passed on; FAIL is final, FLAG/MANUAL are left to the judge.

Usage (from grader_only/): python3 scripts/grade_script_part.py --submission <deliverables dir> --out <dir>
Writes <out>/gates.json, <out>/dev.json, <out>/script_part.json.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FILES = [
    "ca_commercial_auto_experience_workbook.xlsx", "technical_memo.md", "diagnose_report.md", "policy_year_adequacy.csv",
    "province_cross_province_analysis.csv", "claim_development.csv", "backtest_2024.csv", "indication_summary.csv",
    "executive_summary.md", "pricing_committee_deck.pptx", "committee_memo.docx", "executive_email.md",
]
REQUIRED_SHEETS = [
    "Read_Me", "Source_Control", "Assumptions", "Premium_Raw", "Claim_Raw", "Vehicle_Raw", "Premium_Database",
    "Loss_Database", "Policy_Terms", "Claim_As_Of", "Claim_Development_Triangles", "Triangle_Diagnostics",
    "Development_Methods", "Backtest_2024", "Accident_Year", "Calendar_Year", "On_Level_Premium", "Trend",
    "Large_Loss", "Indication", "Province_Cross_Province", "Province_Indication", "Renewal_Cohorts", "Validation",
]
RAW_ROWS = {"Premium_Raw": 49559, "Claim_Raw": 181016, "Vehicle_Raw": 131645}
RATIO_COLS_INDICATION = ["large_loss_load", "projected_loss_alae_ratio", "permissible_loss_ratio", "credibility",
                         "indicated_rate_change", "credibility_weighted_rate_change"]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_triangle_golden import AMOUNT_COLUMNS as AMOUNT_COLS_DEV, RATIO_COLUMNS as RATIO_COLS_DEV  # noqa: E402


def run(script: str, sub: Path, report: Path) -> dict:
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--submission", str(sub), "--report", str(report)],
                       capture_output=True, text=True, cwd=ROOT, timeout=3600)
    try:
        return json.loads(report.read_text())
    except Exception:
        return {"error": (p.stdout + p.stderr)[-2000:]}


RAW_SOURCES = {"Premium_Raw": "premium_data.csv", "Claim_Raw": "claim_data.csv", "Vehicle_Raw": "vehicle_data.csv"}


def _norm(v) -> str:
    return re.sub(r"[\s_]+", " ", str(v).replace("\ufeff", "")).strip().lower() if v is not None else ""


def count_rows(ws, source: str | None = None) -> int:
    """Data rows below the header (rubric: 'excluding headers').

    The header row is the first row whose leading cells equal the source CSV's first two column names, so title or
    note rows written above the header are not counted. Falls back to 'non-empty rows minus one' if no header matches.
    """
    head = None
    if source:
        try:
            with open(ROOT / "input" / source, newline="", encoding="utf-8-sig") as fh:
                head = [_norm(c) for c in next(csv.reader(fh))[:2]]
        except Exception:
            head = None
    n, found = 0, False
    for row in ws.iter_rows(values_only=True):
        if not any(v is not None and v != "" for v in row):
            continue
        if head and not found:
            cells = [_norm(v) for v in row if v is not None and v != ""][:2]
            if cells == head:
                found = True
            continue
        n += 1
    if head and found:
        return n
    n = sum(1 for row in ws.iter_rows(values_only=True) if any(v is not None and v != "" for v in row))
    return max(n - 1, 0)


def workbook_facts(path: Path) -> dict:
    from openpyxl import load_workbook
    try:
        wb = load_workbook(path, read_only=True, data_only=True)
    except Exception as exc:
        return {"error": str(exc)[:300]}
    names = wb.sheetnames
    lower = {s.lower(): s for s in names}
    raw = {}
    for s in RAW_ROWS:
        raw[s] = count_rows(wb[lower[s.lower()]], RAW_SOURCES[s]) if s.lower() in lower else None
    return {"sheets": names, "missing_sheets": [s for s in REQUIRED_SHEETS if s.lower() not in lower], "raw_rows": raw}


def dev_format(path: Path) -> dict:
    """D1.1 extras: dates YYYY-MM-DD, amounts <= 2 decimals, ratios <= 6 decimals, no nan/inf text."""
    problems = []
    try:
        with open(path, newline="") as fh:
            rows = list(csv.DictReader(fh))
    except Exception as exc:
        return {"ok": False, "problems": [str(exc)[:200]]}
    ratio_cols = RATIO_COLS_DEV
    for r in rows:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r.get("valuation_date", "")):
            problems.append("valuation_date format")
        for c in AMOUNT_COLS_DEV:
            v = (r.get(c) or "").strip()
            if "." in v and len(v.split(".")[1]) > 2:
                problems.append(f"{c} > 2 decimals")
        for c in ratio_cols:
            v = (r.get(c) or "").strip()
            if v.lower() in ("nan", "inf", "-inf", "none", "null"):
                problems.append(f"{c} text {v}")
            if "." in v and len(v.split(".")[1]) > 6:
                problems.append(f"{c} > 6 decimals")
    return {"ok": not problems, "problems": sorted(set(problems))[:20]}


def indication_decimals(path: Path) -> dict:
    problems = []
    try:
        with open(path, newline="") as fh:
            rows = list(csv.DictReader(fh))
    except Exception as exc:
        return {"ok": False, "problems": [str(exc)[:200]]}
    for r in rows:
        for c in RATIO_COLS_INDICATION:
            v = (r.get(c) or "").strip()
            if not v:
                continue
            try:
                x = float(v.rstrip("%"))
            except ValueError:
                problems.append(f"{c} not numeric: {v}")
                continue
            if v.endswith("%") or abs(x) > 5:
                problems.append(f"{c} not a decimal: {v} ({r.get('level')}/{r.get('group')})")
    return {"ok": not problems, "problems": problems[:20]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--submission", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    sub, out = a.submission.resolve(), a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    gates = run("check_gates_base.py", sub, out / "gates.json")
    dev = run("check_claim_development_base.py", sub, out / "dev.json")
    cd, bt = dev.get("claim_development") or {}, dev.get("backtest_2024") or {}
    a2, cdc, btc = cd.get("a2_checks") or {}, cd.get("checks") or {}, bt.get("checks") or {}
    fa = cd.get("field_accuracy") or {}
    wb = workbook_facts(sub / REQUIRED_FILES[0])
    files = sorted(p.name for p in sub.iterdir() if p.is_file() and not p.name.startswith("_collect_manifest"))
    devfmt = dev_format(sub / "claim_development.csv")
    inddec = indication_decimals(sub / "indication_summary.csv")
    levels = gates.get("D1_indication_levels") or {}
    g3 = gates.get("G3_core_deliverables_unusable") or {}

    s = {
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
    gate_status = {k.split("_")[0]: v.get("status") for k, v in gates.items() if isinstance(v, dict) and "status" in v}
    report = {
        "submission": str(sub),
        "script_checkpoints": s,
        "script_zero": zero,
        "gate_status_script": gate_status,
        "gate_detail_script": {k.split("_")[0]: v.get("detail") for k, v in gates.items() if isinstance(v, dict) and "status" in v},
        "facts": {
            "files": files, "workbook": wb, "claim_development_checks": cdc, "a2_checks": a2,
            "field_accuracy": fa, "backtest_checks": btc, "dev_format": devfmt, "indication_levels": levels,
            "indication_decimals": inddec,
        },
        "script_errors": {k: v["error"] for k, v in (("gates", gates), ("dev", dev)) if isinstance(v, dict) and "error" in v},
    }
    (out / "script_part.json").write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps({"script_checkpoints": s, "script_zero": zero, "gates": gate_status,
                      "errors": report["script_errors"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
