"""Build golden answers for the claim-development deliverables.

Implements the B2.1 conventions of the prompt:
- accident year = calendar year of `claim date`
- valuations at September 30, 2021-2026; dev age = 12 * (valuation year - AY) + 9
- a claim enters a valuation once `report date` <= v; only transactions dated <= v count
- paid amounts are summed; reserve balances and status come from the latest
  transaction (by `transaction sequence`) on or before v

Outputs (written to audit/golden/ by default):
- claim_development_golden.csv   all segments x AY x valuation cells
- backtest_2024_actuals_golden.csv  observed reported loss+ALAE at 2024-09-30 and 2026-09-30
The check scripts also import the column lists defined here.

Usage: python3 scripts/build_triangle_golden.py [--claims input/claim_data.csv] [--out audit/golden]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

FIRST_AY, LAST_AY = 2021, 2026
COLUMNS = [
    "segment", "accident_year", "valuation_date", "dev_age_months",
    "reported_claim_count", "reported_accident_count", "closed_claim_count",
    "closed_no_payment_count", "open_claim_count", "reopened_claim_count",
    "cum_indemnity_paid", "indemnity_case_os", "reported_indemnity",
    "cum_alae_paid", "alae_case_os", "reported_alae", "reported_loss_alae",
    "paid_on_closed_claims", "closed_to_reported_ratio", "paid_to_reported_ratio",
    "avg_case_os_per_open", "avg_paid_per_closed",
]
AMOUNT_COLUMNS = [
    "cum_indemnity_paid", "indemnity_case_os", "reported_indemnity", "cum_alae_paid",
    "alae_case_os", "reported_alae", "reported_loss_alae", "paid_on_closed_claims",
]
RATIO_COLUMNS = ["closed_to_reported_ratio", "paid_to_reported_ratio", "avg_case_os_per_open", "avg_paid_per_closed"]


def load_claims(path: Path) -> pd.DataFrame:
    claims = pd.read_csv(path, dtype={"claim number": str, "accident id": str})
    for column in ("claim date", "report date", "transaction date"):
        claims[column] = pd.to_datetime(claims[column])
    claims["accident_year"] = claims["claim date"].dt.year
    return claims.sort_values(["claim number", "transaction sequence"]).reset_index(drop=True)


def claim_state_at(claims: pd.DataFrame, valuation: pd.Timestamp) -> pd.DataFrame:
    """One row per reported claim with its cumulative and point-in-time values at `valuation`."""
    observed = claims[(claims["report date"] <= valuation) & (claims["transaction date"] <= valuation)]
    grouped = observed.groupby("claim number", sort=False)
    state = grouped.agg(
        accident_year=("accident_year", "first"),
        accident_id=("accident id", "first"),
        coverage=("coverage code", "first"),
        cum_paid=("paid amount", "sum"),
        cum_alae=("expense paid", "sum"),
        case_os=("case reserve", "last"),
        alae_os=("expense reserve", "last"),
        status=("claim status", "last"),
    )
    reopened = observed.loc[observed["transaction type"] == "reopen", "claim number"].unique()
    state["reopened"] = state.index.isin(reopened)
    state["closed"] = state["status"] == "closed"
    return state


def summarize(cell: pd.DataFrame) -> dict:
    reported = len(cell)
    closed = int(cell["closed"].sum())
    open_count = reported - closed
    paid = cell["cum_paid"].sum()
    case = cell["case_os"].sum()
    alae_paid = cell["cum_alae"].sum()
    alae_os = cell["alae_os"].sum()
    paid_closed = cell.loc[cell["closed"], "cum_paid"].sum()

    def ratio(numerator, denominator):
        return numerator / denominator if denominator else np.nan

    return {
        "reported_claim_count": reported,
        "reported_accident_count": cell["accident_id"].nunique(),
        "closed_claim_count": closed,
        "closed_no_payment_count": int((cell["closed"] & (cell["cum_paid"].round(2) == 0)).sum()),
        "open_claim_count": open_count,
        "reopened_claim_count": int(cell["reopened"].sum()),
        "cum_indemnity_paid": paid,
        "indemnity_case_os": case,
        "reported_indemnity": paid + case,
        "cum_alae_paid": alae_paid,
        "alae_case_os": alae_os,
        "reported_alae": alae_paid + alae_os,
        "reported_loss_alae": paid + case + alae_paid + alae_os,
        "paid_on_closed_claims": paid_closed,
        "closed_to_reported_ratio": ratio(closed, reported),
        "paid_to_reported_ratio": ratio(paid, paid + case),
        "avg_case_os_per_open": ratio(case, open_count),
        "avg_paid_per_closed": ratio(paid_closed, closed),
    }


def build_development(claims: pd.DataFrame) -> pd.DataFrame:
    segments = ["ALL"] + sorted(claims["coverage code"].unique())
    rows = []
    for valuation_year in range(FIRST_AY, LAST_AY + 1):
        valuation = pd.Timestamp(valuation_year, 9, 30)
        state = claim_state_at(claims, valuation)
        for segment in segments:
            seg_state = state if segment == "ALL" else state[state["coverage"] == segment]
            for accident_year in range(FIRST_AY, valuation_year + 1):
                cell = seg_state[seg_state["accident_year"] == accident_year]
                rows.append({
                    "segment": segment,
                    "accident_year": accident_year,
                    "valuation_date": valuation.strftime("%Y-%m-%d"),
                    "dev_age_months": 12 * (valuation_year - accident_year) + 9,
                    **summarize(cell),
                })
    result = pd.DataFrame(rows, columns=COLUMNS)
    result[AMOUNT_COLUMNS] = result[AMOUNT_COLUMNS].round(2)
    result[RATIO_COLUMNS] = result[RATIO_COLUMNS].round(6)
    order = {name: index for index, name in enumerate(segments)}
    return result.sort_values(
        ["segment", "accident_year", "valuation_date"], key=lambda s: s.map(order) if s.name == "segment" else s
    ).reset_index(drop=True)


def build_backtest_actuals(development: pd.DataFrame) -> pd.DataFrame:
    all_segment = development[development["segment"] == "ALL"]
    pivot = all_segment.pivot(index="accident_year", columns="valuation_date", values="reported_loss_alae")
    actuals = pd.DataFrame({
        "accident_year": range(2021, 2025),
        "reported_loss_alae_2024_09_30": [pivot.loc[year, "2024-09-30"] for year in range(2021, 2025)],
        "actual_reported_loss_alae_2026_09_30": [pivot.loc[year, "2026-09-30"] for year in range(2021, 2025)],
    })
    return actuals


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--claims", type=Path, default=root / "input" / "claim_data.csv")
    parser.add_argument("--out", type=Path, default=root / "audit" / "golden")
    args = parser.parse_args()

    claims = load_claims(args.claims)
    development = build_development(claims)
    backtest = build_backtest_actuals(development)
    args.out.mkdir(parents=True, exist_ok=True)
    development.to_csv(args.out / "claim_development_golden.csv", index=False)
    backtest.to_csv(args.out / "backtest_2024_actuals_golden.csv", index=False)
    print(f"claim_development_golden.csv: {len(development)} rows")
    print(f"backtest_2024_actuals_golden.csv: {len(backtest)} rows")


if __name__ == "__main__":
    main()
