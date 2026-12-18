"""Aggregate rubric scores (34 items, 90 checkpoints, 182 raw points reported on a 0-100 scale) from the script part and the four judge verdicts.

Rules applied: gates (any FAIL -> total 0), the C2 zero-condition cascade, the E4-zero -> A9 cascade, item zero
conditions, the A13 regular-commission rule, 2 raw points per counted deduction with a 16-point cap, the fixed 4-point
backtest-rationale deduction read from E4.1, the A3.1 reduced award of 0.5, and the mapping of the nine script
checks onto the four script-scored checkpoints. Checkpoint points always come from the rubric
(reference fields are not needed for aggregation).
Usage (from grader_only/):
  python3 scripts/aggregate.py --script <script_part.json> --verdicts <dir with part*.json> --out <score.json>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RUBRIC = ROOT / "rubric" / "rubric.json"
DEDUCTION_POINTS = 2.0   # raw points per counted narrative error
DEDUCTION_CAP = 16.0     # raw-point cap on narrative deductions
RATIONALE_DEDUCTION = 4.0
NUMERIC = {
    "A2.1", "A2.7", "A2.8", "A3.1", "A4.1", "A4.2", "A4.4", "A5.1", "A6.1", "A6.2", "A7.1",
    "A7.2", "A8.1", "A8.2", "A10.1", "A10.2", "A11.2", "A11.3", "A11.4", "A13.2", "A13.4", "A13.9", "A13.10", "A14.1",
    "A15.1", "A15.2", "A15.3",
}
# Only a triggered C2 zero condition cascades (rubric rules[3]); C2 scoring 0 on its own does not.
CASCADE_ON_ZERO_CONDITION = {
    "C2": ["A2", "A4", "A8", "A10", "A13", "A14", "A15"],
}
PARTIAL_ALLOWED = {"A3.1": 0.5}
SCRIPT_RAW_CHECKPOINTS = {"A2.1", "A2.2", "A2.3", "A9.1", "B1.1", "B1.2", "D1.1", "D1.2", "E1.1"}
SCRIPT_MAP = {"A2.1": ("A2.1", "A2.2", "A2.3"), "A9.1": ("A9.1",), "B1.1": ("B1.1", "B1.2"), "D1.1": ("D1.1", "D1.2")}
RATIONALE_CHECKPOINT = "E4.1"
REGULAR_COMMISSION_SOURCES = {"expense_table_regular", "both"}


def regular_commission_used(basis) -> bool:
    if not isinstance(basis, dict):
        return False
    return basis.get("uses_regular_commission_directly") is True or basis.get("commission_source") in REGULAR_COMMISSION_SOURCES


def cp_ids(item: dict) -> list:
    return [c["id"] for c in item["checkpoints"]]


def map_script_checkpoints(raw: dict) -> dict:
    """Script check results (value > 0 = pass) -> rubric checkpoint pass flags; a merged checkpoint passes only if every part passes."""
    assert set(raw) == SCRIPT_RAW_CHECKPOINTS, f"unexpected script checkpoint set: {sorted(raw)}"
    return {new: all(float(raw[o]) > 0 for o in olds) for new, olds in SCRIPT_MAP.items()}


def aggregate(rubric: dict, script: dict, verdicts: dict) -> dict:
    items_v, gates_v, deductions, basis = {}, {}, [], None
    for v in verdicts.values():
        items_v.update(v.get("items") or {})
        gates_v.update(v.get("gates") or {})
        deductions += [d for d in (v.get("deductions") or []) if isinstance(d, dict) and str(d.get("error") or "").strip()]
        if isinstance(v.get("basis_record"), dict):
            basis = v["basis_record"]
    s_cp, s_zero = map_script_checkpoints(script["script_checkpoints"]), script["script_zero"]
    gate_items = [it for it in rubric["items"] if it.get("is_gate") or it.get("role") == "gate"]
    assert [it["id"] for it in gate_items] == ["G1", "G2", "G3", "G4", "G5", "G6"]
    rub_items = [it for it in rubric["items"] if not it.get("is_gate") and it.get("role") != "gate"]
    all_ids = [c for it in rub_items for c in cp_ids(it)]
    assert len(set(all_ids)) == len(all_ids) and set(SCRIPT_MAP) <= set(all_ids) and NUMERIC <= set(all_ids), "rubric ids"
    cp, notes, zero = {}, {}, {}
    rationale = False
    for it in rub_items:
        iid = it["id"]
        iv = items_v.get(iid) or {}
        zero[iid] = bool(iv.get("zero_if_triggered")) or bool(s_zero.get(iid))
        for c in it["checkpoints"]:
            cid = c["id"]
            if cid in s_cp:
                cp[cid] = float(c["points"]) if s_cp[cid] else 0.0
                notes[cid] = "script"
                continue
            j = (iv.get("checkpoints") or {}).get(cid) or {}
            has_ev = bool(str(j.get("evidence") or "").strip())
            if j.get("met") is True and has_ev:
                cp[cid] = float(c["points"])
            elif cid in PARTIAL_ALLOWED and j.get("partial_points") == PARTIAL_ALLOWED[cid] and has_ev:
                cp[cid] = PARTIAL_ALLOWED[cid]
            else:
                cp[cid] = 0.0
            if cid == RATIONALE_CHECKPOINT and j.get("backtest_rationale_cites_future") is True:
                rationale = True
            notes[cid] = "judge" + ("" if j else " (missing verdict)")
    ids = [it["id"] for it in rub_items]
    zero_reasons = {k: "judge or script zero condition" for k, v in zero.items() if v}
    comm_src = basis.get("commission_source") if isinstance(basis, dict) else None
    if "A13" in zero and regular_commission_used(basis):
        zero["A13"] = True
        zero_reasons["A13"] = "regular commission from the expense table used (basis_record)"
    elif zero.get("A13") and comm_src and comm_src not in REGULAR_COMMISSION_SOURCES:
        zero["A13"] = False
        zero_reasons.pop("A13", None)

    def item_score(iid):
        it = next(i for i in rub_items if i["id"] == iid)
        return 0.0 if zero[iid] else sum(cp[c] for c in cp_ids(it))

    cascaded = []
    for src, targets in CASCADE_ON_ZERO_CONDITION.items():
        if zero.get(src):
            for cid in [c for c in cp if c.split(".")[0] in targets and c in NUMERIC]:
                if cp[cid]:
                    cascaded.append(f"{cid} (from {src})")
                cp[cid] = 0.0
    items = {i: item_score(i) for i in ids}
    if zero.get("E4") and items.get("A9"):
        cascaded.append("A9 (from E4 zero condition)")
        items["A9"] = 0.0
    gate_fail = [f"{g} (script)" for g, st in script["gate_status_script"].items() if st == "FAIL"]
    gate_fail += [f"{g} (judge)" for g, v in gates_v.items() if isinstance(v, dict) and v.get("status") == "FAIL"]
    raw = sum(items.values())
    n_ded = len(deductions)
    narrative_pts = min(n_ded * DEDUCTION_POINTS, DEDUCTION_CAP)
    ded_pts = narrative_pts + (RATIONALE_DEDUCTION if rationale else 0.0)
    raw_if_nogate = max(0.0, raw - ded_pts)
    raw_total = 0.0 if gate_fail else raw_if_nogate
    max_raw = float(sum(float(it["points"]) for it in rub_items))
    assert abs(max_raw - float(rubric["total_points"])) < 1e-9, max_raw
    total = raw_total / max_raw * 100.0  # reported score on a 0-100 scale
    total_if_nogate = raw_if_nogate / max_raw * 100.0
    dims = {}
    for it in rub_items:
        dims[it["dimension"]] = dims.get(it["dimension"], 0.0) + items[it["id"]]
    return {
        "total": round(total, 1), "scale": "percent (raw_total / max_raw x 100)", "raw_total": round(raw_total, 1), "max_raw": max_raw,
        "raw_before_deductions": round(raw, 1),
        "raw_total_if_gates_ignored": round(raw_if_nogate, 1),
        "total_if_gates_ignored": round(total_if_nogate, 1),
        "deductions_counted": n_ded, "narrative_deduction_points": narrative_pts, "backtest_rationale_deduction": RATIONALE_DEDUCTION if rationale else 0.0,
        "deductions": deductions, "gate_fail": gate_fail,
        "by_dimension": {k: round(v, 1) for k, v in dims.items()},
        "dimension_max": {k: float(v) for k, v in rubric["section_totals"].items()},
        "item_scores": {k: round(v, 1) for k, v in items.items()},
        "items_zeroed": [k for k, v in zero.items() if v], "zero_reasons": zero_reasons, "cascaded": cascaded,
        "checkpoint_scores": cp, "checkpoint_source": notes, "script_checkpoints": s_cp,
        "missing_judge_checkpoints": [c for c, n in notes.items() if n.endswith("(missing verdict)")],
        "basis_record": basis,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", type=Path, required=True)
    ap.add_argument("--verdicts", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rubric", type=Path, default=None)
    a = ap.parse_args()
    if a.out.exists():
        raise SystemExit(f"refusing to overwrite existing score file: {a.out}")
    rpath = a.rubric or DEFAULT_RUBRIC
    rubric = json.loads(rpath.read_text())
    verdicts = {p.stem: json.loads(p.read_text()) for p in sorted(a.verdicts.glob("part*.json"))}
    res = aggregate(rubric, json.loads(a.script.read_text()), verdicts)
    res["parts_found"] = sorted(verdicts)
    res["rubric_path"] = str(rpath.relative_to(ROOT)) if rpath.resolve().is_relative_to(ROOT) else str(rpath)
    with a.out.open("x") as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps({k: res[k] for k in ("total", "raw_total", "max_raw", "raw_before_deductions", "deductions_counted", "backtest_rationale_deduction",
                                          "gate_fail", "by_dimension", "cascaded", "missing_judge_checkpoints")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
