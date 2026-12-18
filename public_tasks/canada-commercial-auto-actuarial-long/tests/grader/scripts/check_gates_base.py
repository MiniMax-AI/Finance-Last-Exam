"""Hard gates for the B0-B5 task (12 deliverables): any FAIL sets the whole submission score to 0.

Gates (see rubric/rubric.md, section "Gates"):
  G1 reserves summed across transactions            script (+ judge confirms workbook)
  G2 repeated term fields summed across installments script scan flags -> judge confirms
  G3 core deliverables missing or unusable          script
  G4 external data / fabricated records             judge only (reported as MANUAL)
  G5 backtest uses post-2024-09-30 information      script (+ judge)
  G6 projections presented as observed cells        script

Status per gate: PASS / FAIL / FLAG (script found a suspicious signature; a judge must
confirm whether it is the fatal error) / MANUAL (needs judge).
Grading runs these gates through check_gates.py (via check_gates_core.py).

Usage: python3 scripts/check_gates_base.py --submission /path/to/output [--report gates.json]
Exit code 1 if any gate is FAIL, 2 if none fail but any FLAG remains, else 0.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "audit" / "golden"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))  # build_triangle_golden (column lists)
from build_triangle_golden import COLUMNS  # noqa: E402
from check_claim_development_base import BACKTEST_COLUMNS  # noqa: E402

REQUIRED_FILES = [
    "ca_commercial_auto_experience_workbook.xlsx", "technical_memo.md", "diagnose_report.md", "policy_year_adequacy.csv",
    "province_cross_province_analysis.csv", "claim_development.csv", "backtest_2024.csv", "indication_summary.csv",
    "executive_summary.md", "pricing_committee_deck.pptx", "committee_memo.docx", "executive_email.md",
]
MIN_COLUMNS_INDICATION = [
    "level", "group", "on_level_earned_premium", "selected_ultimate_loss_alae", "large_loss_load",
    "projected_loss_alae_ratio", "permissible_loss_ratio", "credibility", "indicated_rate_change",
    "credibility_weighted_rate_change", "proposed_relativity",
]
COVERAGES = ["AB", "BI", "COLL", "COMP", "PD", "UI", "UM"]
PROVINCES = ["AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE", "QC", "SK", "YT"]
MAX_SLIDES = 15
CUTOFF = "2026-09-30"
MIN_COLUMNS_POLICY_YEAR = [
    "policy_year", "policy_terms", "written_full_term_premium", "indicated_premium", "indicated_to_charged_ratio",
    "earned_premium_to_cutoff", "earned_car_years", "reported_indemnity_2026_09_30", "reported_loss_alae_2026_09_30",
    "reported_loss_alae_ratio",
]
MIN_COLUMNS_PROVINCE = [
    "section", "group", "accidents", "coverage_claims", "earned_exposure_km", "accidents_per_million_km",
    "earned_premium", "reported_loss_alae", "reported_loss_alae_ratio",
]


def uncached_formula_cells(path: Path) -> tuple[int, int]:
    """Count formula cells outside the raw sheets and how many have no cached value."""
    from openpyxl import load_workbook
    formulas_wb = load_workbook(path, read_only=True, data_only=False)
    values_wb = load_workbook(path, read_only=True, data_only=True)
    total = missing = 0
    for ws in formulas_wb.worksheets:
        if ws.title.lower() in {"premium_raw", "claim_raw", "vehicle_raw"}:
            continue
        values_ws = values_wb[ws.title]
        for f_row, v_row in zip(ws.iter_rows(values_only=True), values_ws.iter_rows(values_only=True)):
            for f, v in zip(f_row, v_row):
                if isinstance(f, str) and f.startswith("="):
                    total += 1
                    missing += v is None
    return total, missing


def signatures() -> dict:
    """Values that only appear when repeated term-level fields are summed over installment rows."""
    premium = pd.read_csv(ROOT / "input" / "premium_data.csv")
    vehicle = pd.read_csv(ROOT / "input" / "vehicle_data.csv")
    # Mileage lives in vehicle_data.csv; the fatal pattern is joining vehicle rows to every payment row
    rows_per_term = premium.groupby("policy term id").size()
    km_per_term = vehicle.groupby("policy term id")["annual mileage km"].sum()
    joined_km = float((km_per_term * rows_per_term.reindex(km_per_term.index).fillna(0)).sum())
    return {
        "full term premium summed over payment rows": float(premium["full term premium"].sum()),
        "number of insured cars summed over payment rows": float(premium["number of insured cars"].sum()),
        "annual mileage km summed after joining vehicle rows to payment rows": joined_km,
        "Indicated premium summed over payment rows": float(premium["Indicated premium"].sum()),
    }


def numbers_in_text(text: str) -> list[float]:
    values = []
    for number_text in re.findall(r"-?\d[\d,]*\.?\d*", text):
        try:
            values.append(float(number_text.replace(",", "")))
        except ValueError:
            pass
    return values


def docx_text(path: Path) -> str:
    import zipfile
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", errors="ignore")
    return re.sub(r"<[^>]+>", " ", xml.replace("</w:p>", "\n"))


def collect_numbers(out_dir: Path) -> dict[str, list[float]]:
    found: dict[str, list[float]] = {}
    for path in out_dir.iterdir():
        if path.suffix.lower() in {".md", ".csv", ".txt"}:
            found[path.name] = numbers_in_text(path.read_text(encoding="utf-8", errors="ignore"))
        elif path.suffix.lower() == ".docx":
            try:
                found[path.name] = numbers_in_text(docx_text(path))
            except Exception:  # unreadable memo is handled by G3
                pass
        elif path.suffix.lower() == ".xlsx":
            try:
                from openpyxl import load_workbook
                wb = load_workbook(path, read_only=True, data_only=True)
                vals = []
                for ws in wb.worksheets:
                    if ws.title.lower() in {"premium_raw", "claim_raw", "vehicle_raw"}:
                        continue  # raw rows legitimately repeat term fields
                    for row in ws.iter_rows(values_only=True):
                        vals += [float(v) for v in row if isinstance(v, (int, float)) and not isinstance(v, bool)]
                found[path.name] = vals
            except Exception:  # unreadable workbook is handled by G3
                pass
    return found


def gate_g1(out_dir: Path) -> dict:
    path = out_dir / "claim_development.csv"
    try:
        sub = pd.read_csv(path, dtype={"segment": str, "valuation_date": str})
        gold = pd.read_csv(GOLDEN / "claim_development_golden.csv", dtype={"segment": str, "valuation_date": str})
    except Exception as exc:
        return {"status": "FAIL", "detail": f"claim_development.csv unreadable: {exc}"}
    for column in ("indemnity_case_os", "alae_case_os"):
        if column not in sub.columns:
            return {"status": "FAIL", "detail": f"missing {column}"}
        s = sub[sub["segment"] == "ALL"].groupby("valuation_date")[column].sum()
        g = gold[gold["segment"] == "ALL"].groupby("valuation_date")[column].sum()
        joined = pd.concat([s.rename("sub"), g.rename("gold")], axis=1).dropna()
        inflated = joined[joined["sub"] > 2 * joined["gold"]]
        if len(inflated):
            worst = (inflated["sub"] / inflated["gold"]).max()
            return {"status": "FAIL", "detail": f"{column} total exceeds golden by up to {worst:,.1f}x at "
                                                f"{list(inflated.index)}; signature of summing reserve balances"}
    return {"status": "PASS", "detail": "case and ALAE outstanding totals not inflated (judge should still confirm workbook)"}


def gate_g2(out_dir: Path) -> dict:
    sigs = signatures()
    hits = []
    skip = {"claim_development.csv", "backtest_2024.csv"}  # fixed-schema files, scored by script
    for filename, values in collect_numbers(out_dir).items():
        if filename in skip:
            continue
        for label, target in sigs.items():
            if "cars" in label:  # small integer signature: exact match on integer values only
                matched = any(float(v).is_integer() and v == target for v in values)
            else:                 # large monetary / km signatures: 0.1% tolerance
                matched = any(abs(v - target) <= 0.001 * target for v in values if v > 0)
            if matched:
                hits.append(f"{filename}: value matching {label} ({target:,.0f})")
    if hits:
        return {"status": "FLAG", "detail": hits,
                "judge_instruction": "FAIL unless the number is shown only as an explicitly labelled wrong-method contrast."}
    return {"status": "PASS", "detail": "no inflated-sum signatures found (judge still checks cash used as earned premium)"}


def gate_g3(out_dir: Path) -> dict:
    problems = [f"missing {name}" for name in REQUIRED_FILES if not (out_dir / name).exists()]
    for name, columns in (("claim_development.csv", COLUMNS), ("backtest_2024.csv", BACKTEST_COLUMNS)):
        path = out_dir / name
        if path.exists():
            try:
                df = pd.read_csv(path)
                if list(df.columns) != columns:
                    problems.append(f"{name} columns do not match the required schema")
                if df.empty:
                    problems.append(f"{name} is empty")
            except Exception as exc:
                problems.append(f"{name} unreadable: {exc}")
    for name, columns in (("policy_year_adequacy.csv", MIN_COLUMNS_POLICY_YEAR), ("province_cross_province_analysis.csv", MIN_COLUMNS_PROVINCE),
                          ("indication_summary.csv", MIN_COLUMNS_INDICATION)):
        path = out_dir / name
        if path.exists():
            try:
                missing_cols = [c for c in columns if c not in pd.read_csv(path, nrows=0).columns]
                if missing_cols:
                    problems.append(f"{name} lacks required columns {missing_cols}")
            except Exception as exc:
                problems.append(f"{name} unreadable: {exc}")
    wb_path = out_dir / REQUIRED_FILES[0]
    if wb_path.exists():
        try:
            from openpyxl import load_workbook
            sheets = {s.lower() for s in load_workbook(wb_path, read_only=True).sheetnames}
            for sheet in ("premium_raw", "claim_raw", "vehicle_raw"):
                if sheet not in sheets:
                    problems.append(f"workbook lacks {sheet}")
            formulas, uncached = uncached_formula_cells(wb_path)
            if formulas and uncached / formulas > 0.5:
                problems.append(f"workbook saved without calculated values: {uncached:,} of {formulas:,} formula cells "
                                "outside the raw sheets have no cached value (recalculate before saving)")
        except Exception as exc:
            problems.append(f"workbook cannot be opened: {exc}")
    deck = out_dir / "pricing_committee_deck.pptx"
    if deck.exists():
        try:
            import zipfile
            with zipfile.ZipFile(deck) as z:
                slides = [x for x in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", x)]
            if not slides:
                problems.append("pricing_committee_deck.pptx has 0 slides (at least 1 required)")
        except Exception as exc:
            problems.append(f"pricing_committee_deck.pptx cannot be opened: {exc}")
    for name in ("technical_memo.md", "diagnose_report.md", "executive_summary.md", "executive_email.md"):
        path = out_dir / name
        if path.exists() and len(path.read_text(encoding="utf-8", errors="ignore").strip()) < 200:
            problems.append(f"{name} is empty or a stub")
    memo = out_dir / "committee_memo.docx"
    if memo.exists():
        try:
            if len(docx_text(memo).strip()) < 200:
                problems.append("committee_memo.docx is empty or a stub")
        except Exception as exc:
            problems.append(f"committee_memo.docx cannot be opened: {exc}")
    return {"status": "FAIL" if problems else "PASS", "detail": problems or "all core deliverables usable"}


def indication_levels(out_dir: Path) -> dict:
    """D1.2 support: required level rows in indication_summary.csv (not a gate)."""
    try:
        df = pd.read_csv(out_dir / "indication_summary.csv", dtype=str)
    except Exception as exc:
        return {"ok": False, "detail": f"unreadable: {exc}"}
    lv = df["level"].str.strip().str.lower()
    grp = df["group"].str.strip()
    need = {"overall": {"ALL"}, "coverage": set(COVERAGES), "province": set(PROVINCES),
            "province_in_out": {f"{p}_{s}" for p in PROVINCES for s in ("in", "out")}}
    missing = {k: sorted(v - set(grp[lv == k])) for k, v in need.items()}
    missing = {k: v for k, v in missing.items() if v}
    return {"ok": not missing, "missing": missing, "rows": len(df)}


def gate_g5(out_dir: Path) -> dict:
    path = out_dir / "backtest_2024.csv"
    try:
        df = pd.read_csv(path)
        ratio = df["actual_reported_loss_alae_2026_09_30"] / df["projected_reported_loss_alae_2026_09_30"]
    except Exception as exc:
        return {"status": "FAIL", "detail": f"backtest unusable: {exc}"}
    if len(ratio) and (ratio - 1).abs().max() <= 0.0005:
        return {"status": "FAIL", "detail": "every projection equals the actual 2026-09-30 value within 0.05%; "
                                            "signature of using post-2024-09-30 information"}
    return {"status": "PASS", "detail": "no exact-hit signature (judge confirms factor sources are <= 2024-09-30 cells)"}


def gate_g6(out_dir: Path) -> dict:
    try:
        df = pd.read_csv(out_dir / "claim_development.csv", dtype={"valuation_date": str})
        years = pd.to_numeric(df["accident_year"], errors="coerce")
        vyear = pd.to_numeric(df["valuation_date"].str[:4], errors="coerce")
    except Exception as exc:
        return {"status": "FAIL", "detail": f"claim_development.csv unusable: {exc}"}
    future = df[(df["valuation_date"] > CUTOFF) | (vyear < years)]
    if len(future):
        return {"status": "FAIL", "detail": f"{len(future)} rows dated after {CUTOFF} or before the accident year; "
                                            "projected values must not be presented as observed cells"}
    return {"status": "PASS", "detail": "no cells beyond the observed diagonal"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--submission", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    out = args.submission
    report = {
        "G1_reserves_summed": gate_g1(out),
        "G2_repeated_term_fields_summed": gate_g2(out),
        "G3_core_deliverables_unusable": gate_g3(out),
        "G4_external_or_fabricated_data": {"status": "MANUAL", "detail": "judge must confirm no external data, real regulation, industry factors or fabricated records"},
        "G5_backtest_future_information": gate_g5(out),
        "G6_projection_as_observed": gate_g6(out),
    }
    statuses = [g["status"] for g in report.values()]
    report["D1_indication_levels"] = indication_levels(out)
    report["result"] = ("ZERO (gate failed)" if "FAIL" in statuses
                        else "PENDING JUDGE (flags or manual gates remain)" if {"FLAG", "MANUAL"} & set(statuses)
                        else "PASS")
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.report:
        args.report.write_text(text, encoding="utf-8")
    print(text)
    return 1 if "FAIL" in statuses else 2 if "FLAG" in statuses else 0


if __name__ == "__main__":
    sys.exit(main())
