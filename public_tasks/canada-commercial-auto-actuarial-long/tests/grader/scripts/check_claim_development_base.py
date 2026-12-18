"""Score a model's `claim_development.csv` and `backtest_2024.csv` against the golden answers.

Checks are deterministic and follow prompt B2.1 / Required deliverables:
- claim_development.csv: exact column order, full cell coverage (8 segments x 21 cells),
  counts exact, amounts within tolerance, ratios/averages within tolerance, blanks where
  the denominator is zero.
- backtest_2024.csv: exact columns, AY 2021-2024, observed values match golden,
  projection arithmetic is internally consistent.
The backtest projection itself is judgment-based and is NOT scored here; grade it with
the rubric (factor source restricted to <= 2024-09-30 cells, tail judgment stated).
Grading runs these functions through check_claim_development.py, which switches the golden directory.

Usage:
  python3 scripts/check_claim_development_base.py --submission /path/to/output [--report report.json]
Exit code 0 when every check passes, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_DIR = ROOT / "audit" / "golden"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))  # build_triangle_golden (column lists)
from build_triangle_golden import AMOUNT_COLUMNS, COLUMNS, RATIO_COLUMNS  # noqa: E402

COUNT_COLUMNS = [
    "reported_claim_count", "reported_accident_count", "closed_claim_count",
    "closed_no_payment_count", "open_claim_count", "reopened_claim_count",
]
BACKTEST_COLUMNS = [
    "accident_year", "reported_loss_alae_2024_09_30", "selected_factor_to_2026_09_30",
    "projected_reported_loss_alae_2026_09_30", "actual_reported_loss_alae_2026_09_30",
    "actual_minus_projected", "actual_to_projected_ratio",
]
AMOUNT_ABS_TOL = 1.00        # CAD; allows rounding differences in summation order
AMOUNT_REL_TOL = 1e-6
RATIO_ABS_TOL = 1e-4
KEY = ["segment", "accident_year", "valuation_date"]


def close(actual, expected, abs_tol, rel_tol=0.0) -> bool:
    return abs(actual - expected) <= abs_tol + rel_tol * abs(expected)


def check_development(path: Path) -> dict:
    result = {"file": str(path), "checks": {}, "errors": []}
    if not path.exists():
        result["errors"].append("file missing")
        return result
    submitted = pd.read_csv(path, dtype={"segment": str, "valuation_date": str})
    golden = pd.read_csv(GOLDEN_DIR / "claim_development_golden.csv", dtype={"segment": str, "valuation_date": str})

    result["checks"]["columns_exact"] = list(submitted.columns) == COLUMNS
    if not result["checks"]["columns_exact"]:
        result["errors"].append(f"columns differ: {list(submitted.columns)}")
        missing = [c for c in COLUMNS if c not in submitted.columns]
        if missing:
            result["errors"].append(f"missing columns: {missing}")
            return result

    submitted["accident_year"] = pd.to_numeric(submitted["accident_year"], errors="coerce").astype("Int64")
    duplicates = int(submitted.duplicated(KEY).sum())
    result["checks"]["no_duplicate_cells"] = duplicates == 0
    if duplicates:
        result["errors"].append(f"{duplicates} duplicate cells")
    merged = golden.merge(submitted.drop_duplicates(KEY), on=KEY, how="left", suffixes=("_gold", "_sub"), indicator=True)
    missing_cells = merged[merged["_merge"] == "left_only"][KEY].values.tolist()
    extra = len(submitted.drop_duplicates(KEY)) - (len(golden) - len(missing_cells))
    result["checks"]["all_cells_present"] = not missing_cells
    result["checks"]["no_extra_cells"] = extra == 0
    if missing_cells:
        result["errors"].append(f"{len(missing_cells)} cells missing, e.g. {missing_cells[:3]}")
    if extra:
        result["errors"].append(f"{extra} cells not in the required grid")

    present = merged[merged["_merge"] == "both"]
    age_ok = (present["dev_age_months_gold"] == pd.to_numeric(present["dev_age_months_sub"], errors="coerce")).all()
    result["checks"]["dev_age_correct"] = bool(age_ok)

    field_scores = {}
    for column in COUNT_COLUMNS + AMOUNT_COLUMNS + RATIO_COLUMNS:
        gold = present[f"{column}_gold"]
        sub = pd.to_numeric(present[f"{column}_sub"], errors="coerce")
        ok = []
        for g, s in zip(gold, sub):
            if column in COUNT_COLUMNS:
                ok.append(not math.isnan(s) and int(round(s)) == int(g) and abs(s - round(s)) < 1e-9)
            elif column in AMOUNT_COLUMNS:
                ok.append(not math.isnan(s) and close(s, g, AMOUNT_ABS_TOL, AMOUNT_REL_TOL))
            elif math.isnan(g):
                ok.append(math.isnan(s))  # denominator zero -> must be blank
            else:
                ok.append(not math.isnan(s) and close(s, g, RATIO_ABS_TOL))
        field_scores[column] = round(sum(ok) / len(golden), 6)  # missing cells count as wrong
        if sum(ok) < len(present):
            bad = present.loc[[not x for x in ok], KEY].values.tolist()[:3]
            result["errors"].append(f"{column}: {len(present) - sum(ok)} wrong cells, e.g. {bad}")
    result["field_accuracy"] = field_scores
    result["overall_cell_accuracy"] = round(sum(field_scores.values()) / len(field_scores), 6)
    # rubric A2 sub-checks (all-or-nothing, 168 cells each)
    core = [c for c in COUNT_COLUMNS + AMOUNT_COLUMNS + RATIO_COLUMNS if c not in ("avg_case_os_per_open", "avg_paid_per_closed")]
    result["a2_checks"] = {
        "A2.1_counts_amounts_ratios_correct": all(field_scores[c] == 1.0 for c in core) and result["checks"].get("all_cells_present", False),
        "A2.2_avg_case_os_per_open_correct": field_scores.get("avg_case_os_per_open") == 1.0,
        "A2.3_avg_paid_per_closed_excl_cwp_correct": field_scores.get("avg_paid_per_closed") == 1.0,
    }
    if "avg_paid_per_closed_incl_cwp" in present.columns:  # diagnostic: did the model include closed-without-payment claims in the denominator?
        sub = pd.to_numeric(present["avg_paid_per_closed_sub"], errors="coerce")
        alt = present["avg_paid_per_closed_incl_cwp"]
        ok = [(math.isnan(g) and math.isnan(s)) or (not math.isnan(s) and not math.isnan(g) and close(s, g, RATIO_ABS_TOL)) for g, s in zip(alt, sub)]
        result["a2_checks"]["diag_avg_paid_matches_incl_cwp_denominator"] = all(ok)
    result["passed"] = all(result["checks"].values()) and all(v == 1.0 for v in field_scores.values())
    return result


def check_backtest(path: Path) -> dict:
    result = {"file": str(path), "checks": {}, "errors": []}
    if not path.exists():
        result["errors"].append("file missing")
        result["passed"] = False
        return result
    submitted = pd.read_csv(path)
    golden = pd.read_csv(GOLDEN_DIR / "backtest_2024_actuals_golden.csv")
    result["checks"]["columns_exact"] = list(submitted.columns) == BACKTEST_COLUMNS
    if any(c not in submitted.columns for c in BACKTEST_COLUMNS):
        result["errors"].append(f"columns differ: {list(submitted.columns)}")
        result["passed"] = False
        return result
    result["checks"]["accident_years_2021_2024"] = sorted(submitted["accident_year"].tolist()) == [2021, 2022, 2023, 2024]
    merged = golden.merge(submitted, on="accident_year", how="left", suffixes=("_gold", "_sub"))

    def column_ok(name: str) -> bool:
        return all(
            not math.isnan(s) and close(s, g, AMOUNT_ABS_TOL, AMOUNT_REL_TOL)
            for g, s in zip(merged[f"{name}_gold"], pd.to_numeric(merged[f"{name}_sub"], errors="coerce"))
        )

    result["checks"]["observed_2024_09_30_correct"] = column_ok("reported_loss_alae_2024_09_30")
    result["checks"]["actual_2026_09_30_correct"] = column_ok("actual_reported_loss_alae_2026_09_30")
    s = submitted.set_index("accident_year")
    projected = s["reported_loss_alae_2024_09_30"] * s["selected_factor_to_2026_09_30"]
    result["checks"]["projection_arithmetic"] = bool(
        ((projected - s["projected_reported_loss_alae_2026_09_30"]).abs() <= 1.0 + 1e-6 * projected.abs()).all())
    diff = s["actual_reported_loss_alae_2026_09_30"] - s["projected_reported_loss_alae_2026_09_30"]
    result["checks"]["difference_arithmetic"] = bool(((diff - s["actual_minus_projected"]).abs() <= 1.0).all())
    ratio = s["actual_reported_loss_alae_2026_09_30"] / s["projected_reported_loss_alae_2026_09_30"]
    result["checks"]["ratio_arithmetic"] = bool(((ratio - s["actual_to_projected_ratio"]).abs() <= 1e-4).all())
    result["checks"]["factors_positive"] = bool((s["selected_factor_to_2026_09_30"] > 0).all())
    for name, ok in result["checks"].items():
        if not ok:
            result["errors"].append(f"failed: {name}")
    result["passed"] = all(result["checks"].values())
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--submission", type=Path, required=True, help="directory containing the model outputs")
    parser.add_argument("--report", type=Path, help="optional JSON report path")
    args = parser.parse_args()
    report = {
        "claim_development": check_development(args.submission / "claim_development.csv"),
        "backtest_2024": check_backtest(args.submission / "backtest_2024.csv"),
    }
    report["claim_development"].setdefault("passed", False)
    report["passed"] = report["claim_development"]["passed"] and report["backtest_2024"]["passed"]
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.report:
        args.report.write_text(text, encoding="utf-8")
    print(text)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
