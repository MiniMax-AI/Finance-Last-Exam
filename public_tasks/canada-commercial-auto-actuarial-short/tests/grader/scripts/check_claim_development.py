"""Scripted check of claim_development.csv / backtest_2024.csv (read-only wrapper).

Prompt B2.5 says "reported loss" while the backtest columns keep the reported_loss_alae_* names, so the
backtest is scored against four goldens (exclude/include 2020-term claims x loss+ALAE/indemnity-only) and the
best is kept. The claim-development basis is chosen separately (ties -> exclude basis).
The scoring functions are those of check_claim_development_base.py; only the golden directory is switched.
Exit 0 when every check passes on the chosen bases, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_claim_development_base as base  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BASES = {"exclude_py2020": ROOT / "audit" / "golden_matched_basis",
         "include_py2020": ROOT / "audit" / "golden_include_2020_terms"}
BT_IND = ROOT / "audit" / "golden_backtest_indemnity"
BT_BASES = {"exclude_py2020|loss_alae": BASES["exclude_py2020"],
            "include_py2020|loss_alae": BASES["include_py2020"],
            "exclude_py2020|indemnity": BT_IND / "exclude_py2020",
            "include_py2020|indemnity": BT_IND / "include_py2020"}


def with_golden(golden: Path, fn, path: Path) -> dict:
    old = base.GOLDEN_DIR
    base.GOLDEN_DIR = golden
    try:
        return fn(path)
    finally:
        base.GOLDEN_DIR = old


def cd_score(cd: dict) -> tuple:
    checks = list((cd.get("checks") or {}).values()) + list((cd.get("a2_checks") or {}).values())
    fa = cd.get("field_accuracy") or {}
    return (sum(bool(c) for c in checks), sum(fa.values()) if fa else 0.0)


def bt_score(bt: dict) -> int:
    return sum(bool(c) for c in (bt.get("checks") or {}).values())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submission", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.report and args.report.exists():
        parser.error(f"refusing to overwrite {args.report}")
    cds = {k: with_golden(g, base.check_development, args.submission / "claim_development.csv") for k, g in BASES.items()}
    for v in cds.values():
        v.setdefault("passed", False)
    bts = {k: with_golden(g, base.check_backtest, args.submission / "backtest_2024.csv") for k, g in BT_BASES.items()}
    order = list(BT_BASES)
    cd_basis = max(cds, key=lambda k: (cd_score(cds[k]), k == "exclude_py2020"))
    bt_basis = max(bts, key=lambda k: (bt_score(bts[k]), -order.index(k)))
    report = {"claim_development": cds[cd_basis], "backtest_2024": bts[bt_basis]}
    report["passed"] = report["claim_development"]["passed"] and report["backtest_2024"]["passed"]
    report["basis"] = cd_basis
    report["backtest_basis"] = bt_basis
    report["basis_scores"] = {k: list(cd_score(v)) for k, v in cds.items()}
    report["backtest_basis_scores"] = {k: bt_score(v) for k, v in bts.items()}
    report["basis_golden"] = {k: str(v.relative_to(ROOT)) for k, v in BASES.items()}
    report["backtest_basis_golden"] = {k: str(v.relative_to(ROOT)) for k, v in BT_BASES.items()}
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.report:
        with args.report.open("x", encoding="utf-8") as stream:
            stream.write(text)
    print(text)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
