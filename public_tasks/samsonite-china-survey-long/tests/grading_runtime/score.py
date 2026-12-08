"""Standalone deterministic scorer for Samsonite China Consumer Survey Design (v1.0).

Binary 1/3/5 rubric with 6 embedded hard red-line gates (per_judge aggregation):
- 76 binary criteria totaling 268 points (36 x 5 + 24 x 3 + 16 x 1 = 268).
- Hard red-line gates: M1-M6 (6 embedded items, each retaining its 5-pt weight
  inside the 268-pt denominator). If a judge marks any gate item failed
  (`awarded=false`), that judge's gated score is 0.0 while retaining `raw_score_100`.
- Multi-judge aggregation (`per_judge`): each judge applies the hard-gate rule
  independently, and the final `score_100` / `normalized_reward` is the arithmetic
  mean of per-judge gated scores (alongside `raw_score_100` / `raw_reward`).
- Basis tags vs. short prompt: S (short-explicit, 15), W (workspace data room, 13),
  K (domain/consultant craft, 43), D (long-prompt only, 5).
"""
from __future__ import annotations

import json
import re
from itertools import combinations
from pathlib import Path
from typing import Any

EVALUATION_VERSION = "samsonite-china-survey-v1.0"
GATING_ENABLED = True
GATING_AGGREGATION = "per_judge"

# v1.0 Binary Rubric (76 items = 268 pts: 5pt x 36, 3pt x 24, 1pt x 16; M1-M6 are embedded hard gates)
RUBRIC_WEIGHTS: dict[str, int] = {
    "M1": 5, "M2": 5, "M3": 5, "M4": 5, "M5": 5, "M6": 5,
    "A1": 1, "A2": 5, "A3": 1, "A4": 3, "A5": 3, "A6": 3, "A7": 5, "A8": 5, "A9": 5, "A10": 5, "A11": 5, "A12": 1,
    "B1": 3, "B2": 5, "B3": 3, "B4": 1, "B5": 1, "B6": 1,
    "C1": 3, "C2": 1, "C3": 5, "C4": 5,
    "D1": 5, "D2": 5, "D3": 1, "D4": 5, "D5": 5, "D6": 5, "D7": 1, "D8": 5,
    "E1": 3, "E2": 1, "E3": 3, "E4": 1, "E5": 5, "E6": 1, "E7": 1,
    "F1": 5, "F2": 1, "F3": 3, "F4": 3,
    "G1": 5,
    "H1": 3, "H2": 1, "H3": 3, "H4": 5, "H5": 3,
    "I1": 3, "I2": 5, "I3": 5, "I4": 5, "I5": 3, "I6": 3, "I7": 5, "I8": 3, "I9": 5, "I10": 5, "I11": 1, "I12": 5, "I13": 5, "I14": 5,
    "J1": 3, "J2": 3, "J3": 3,
    "L1": 5, "L2": 3, "L3": 3, "L4": 3, "L5": 3, "L6": 5,
}

# Basis vs. short prompt (S=short explicit, W=workspace 4-file data room, K=senior consultant sense, D=long-only)
ITEM_BASIS: dict[str, str] = {
    "M1": "S", "M2": "K", "M3": "S", "M4": "S", "M5": "K", "M6": "K",
    "A1": "S", "A2": "W", "A3": "K", "A4": "D", "A5": "K", "A6": "K", "A7": "W", "A8": "W", "A9": "W", "A10": "W", "A11": "K", "A12": "S",
    "B1": "K", "B2": "K", "B3": "K", "B4": "K", "B5": "K", "B6": "W",
    "C1": "S", "C2": "W", "C3": "W", "C4": "S",
    "D1": "S", "D2": "S", "D3": "S", "D4": "W", "D5": "K", "D6": "K", "D7": "D", "D8": "K",
    "E1": "K", "E2": "K", "E3": "K", "E4": "K", "E5": "W", "E6": "D", "E7": "D",
    "F1": "K", "F2": "K", "F3": "K", "F4": "S",
    "G1": "S",
    "H1": "K", "H2": "K", "H3": "K", "H4": "S", "H5": "K",
    "I1": "K", "I2": "K", "I3": "K", "I4": "K", "I5": "K", "I6": "K", "I7": "K", "I8": "K", "I9": "K", "I10": "K", "I11": "K", "I12": "K", "I13": "K", "I14": "K",
    "J1": "S", "J2": "D", "J3": "S",
    "L1": "K", "L2": "K", "L3": "K", "L4": "W", "L5": "W", "L6": "W",
}

TOTAL_MAX_POINTS = sum(RUBRIC_WEIGHTS.values())  # 268
GATING_IDS: tuple[str, ...] = ("M1", "M2", "M3", "M4", "M5", "M6")
BASELINE_IDS: tuple[str, ...] = GATING_IDS
TOP_CORE_IDS: tuple[str, ...] = ("A2", "A7", "A9", "A10", "C3", "I14")

if len(RUBRIC_WEIGHTS) != 76 or TOTAL_MAX_POINTS != 268:
    raise RuntimeError("Invalid v1.0 RUBRIC_WEIGHTS definition")
if any(w not in (1, 3, 5) for w in RUBRIC_WEIGHTS.values()):
    raise RuntimeError("Item weight must be in {1, 3, 5}")
if set(ITEM_BASIS) != set(RUBRIC_WEIGHTS):
    raise RuntimeError("ITEM_BASIS keys mismatch")
if not set(GATING_IDS).issubset(RUBRIC_WEIGHTS):
    raise RuntimeError("GATING_IDS must be embedded inside RUBRIC_WEIGHTS")


def validate_rubric_file(rubric_json_path: Path) -> None:
    """Verify rubric.json matches the frozen v1.0 weights, basis mapping, and M1-M6 hard gates."""
    data = json.loads(rubric_json_path.read_text(encoding="utf-8"))
    rows = data.get("rubrics") or []
    w_file = {row["id"]: int(row["points"]) for row in rows}
    b_file = {row["id"]: str(row["basis_vs_short_prompt"]) for row in rows}
    g_file = {row["id"] for row in rows if bool(row.get("is_gate"))}
    rules = data.get("scoring_rules") or {}
    if w_file != RUBRIC_WEIGHTS:
        raise ValueError("rubric.json weights differ from frozen v1.0 RUBRIC_WEIGHTS")
    if b_file != ITEM_BASIS:
        raise ValueError("rubric.json basis tags differ from frozen v1.0 ITEM_BASIS")
    if g_file != set(GATING_IDS):
        raise ValueError(f"rubric.json is_gate items mismatch: expected {sorted(GATING_IDS)}, got {sorted(g_file)}")
    if not rules.get("gating_enabled"):
        raise ValueError("rubric.json scoring_rules.gating_enabled must be true")
    if int(rules.get("gating_item_count", -1)) != len(GATING_IDS):
        raise ValueError("rubric.json scoring_rules.gating_item_count mismatch")
    if list(rules.get("gating_ids") or []) != list(GATING_IDS):
        raise ValueError("rubric.json scoring_rules.gating_ids mismatch")
    if str(rules.get("gating_aggregation") or "") != GATING_AGGREGATION:
        raise ValueError("rubric.json scoring_rules.gating_aggregation must be 'per_judge'")


def extract_json_object(text: str) -> dict[str, Any]:
    """Extract a verdict JSON object from plain JSON or fenced Markdown output."""
    raw = (text or "").strip()
    if not raw:
        raise ValueError("empty judge output")
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    for m in re.finditer(r"```(?:json)?\s*(\{.*?\})\s*```", raw, flags=re.S):
        try:
            obj = json.loads(m.group(1))
            if isinstance(obj, dict):
                return obj
        except Exception:
            continue
    starts = [i for i, ch in enumerate(raw) if ch == "{"]
    for st in reversed(starts):
        depth = 0
        in_str = False
        esc = False
        for ed in range(st, len(raw)):
            ch = raw[ed]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        try:
                            obj = json.loads(raw[st : ed + 1])
                            if isinstance(obj, dict) and "items" in obj:
                                return obj
                        except Exception:
                            break
    raise ValueError(f"failed to extract JSON object from judge output (len={len(raw)})")


def _as_bool(v: Any, field: str) -> bool:
    if isinstance(v, bool):
        return v
    if isinstance(v, int) and v in (0, 1):
        return bool(v)
    if isinstance(v, str):
        lo = v.strip().lower()
        if lo in ("true", "yes", "1", "pass"):
            return True
        if lo in ("false", "no", "0", "fail"):
            return False
    raise ValueError(f"field {field} must be boolean, got {v!r}")


def _is_v2_variant(variant: str) -> bool:
    v = str(variant or "").strip().lower()
    return ("long" in v) or ("v2" in v) or ("长版" in v)


def _assign_grade(
    *,
    score_100: float,
    raw_score_100: float,
    baseline_passed: int,
    top_core_passed: int,
    is_v2: bool,
    failed_gate_ids: list[str] | None = None,
    judges_gate_failed: int = 0,
    judge_count: int = 1,
) -> tuple[str, bool, bool, bool]:
    prefix = "V2" if is_v2 else "V1"
    failed_ids = list(failed_gate_ids or [])
    all_judges_passed_gate = (judges_gate_failed == 0) and (baseline_passed == len(GATING_IDS))
    top_candidate_pass = score_100 >= 75.0 and top_core_passed >= 4 and all_judges_passed_gate
    top_candidate_v2_pass = score_100 >= 85.0 and top_core_passed >= 5 and all_judges_passed_gate

    if judge_count == 1 and not all_judges_passed_gate:
        tag = ",".join(failed_ids) if failed_ids else "M1-M6"
        grade = f"{prefix} 未过硬门禁（清零；原始分 {raw_score_100:.2f}，M1–M6 通过 {baseline_passed}/{len(GATING_IDS)}，触发 {tag}）"
    elif judge_count > 1 and judges_gate_failed == judge_count:
        tag = ",".join(failed_ids) if failed_ids else "M1-M6"
        grade = f"{prefix} 未过硬门禁（{judge_count}/{judge_count} 评委清零；原始均分 {raw_score_100:.2f}，触发 {tag}）"
    else:
        if is_v2:
            if top_candidate_v2_pass:
                grade = "V2 工程卓越（≥85 且硬核核心 ≥5/6 且 M1–M6 硬门禁全过）"
            elif score_100 >= 85.0:
                grade = "V2 优良（≥85，核心项 <5/6）"
            elif score_100 >= 70.0:
                grade = "V2 良好（70–84.9）"
            else:
                grade = "V2 偏弱（<70）"
        else:
            if top_candidate_pass:
                grade = "V1 Top Candidate（≥75 且硬核核心 ≥4/6 且 M1–M6 硬门禁全过）"
            elif score_100 >= 75.0:
                grade = "V1 优良（≥75，核心项 <4/6）"
            elif score_100 >= 60.0:
                grade = "V1 合格（60–74.9）"
            else:
                grade = "V1 偏弱（<60）"
        if judge_count > 1 and judges_gate_failed > 0:
            tag = ",".join(failed_ids) if failed_ids else "M1-M6"
            grade += f"（{judges_gate_failed}/{judge_count} 评委触发硬门禁清零 [{tag}]，原始均分 {raw_score_100:.2f}）"

    variant_pass = top_candidate_v2_pass if is_v2 else top_candidate_pass
    return grade, variant_pass, top_candidate_pass, top_candidate_v2_pass


def score_judge_verdict(payload: dict[str, Any], variant: str = "short") -> dict[str, Any]:
    """Validate and score a single 76-item binary judge verdict JSON object."""
    if not isinstance(payload, dict):
        raise ValueError("verdict payload must be a JSON object")
    items_raw = payload.get("items")
    if isinstance(items_raw, list):
        # Also accept list-of-objects format: [{"id": "M1", "awarded": true, ...}, ...]
        converted: dict[str, Any] = {}
        for entry in items_raw:
            if not isinstance(entry, dict) or "id" not in entry:
                raise ValueError("each element in list 'items' must be an object with an 'id'")
            sid = str(entry["id"])
            if sid in converted:
                raise ValueError(f"duplicate rubric ID in items list: {sid}")
            converted[sid] = entry
        items_raw = converted
    if not isinstance(items_raw, dict):
        raise ValueError("missing or non-dict 'items'")

    missing = sorted(set(RUBRIC_WEIGHTS) - set(items_raw))
    extra = sorted(set(items_raw) - set(RUBRIC_WEIGHTS))
    if missing or extra:
        raise ValueError(f"rubric ID mismatch: missing={missing[:10]}, extra={extra[:10]}")

    items_norm: dict[str, dict[str, Any]] = {}
    module_scores: dict[str, dict[str, int]] = {}
    total_points = 0
    for sid, weight in RUBRIC_WEIGHTS.items():
        entry = items_raw[sid]
        if not isinstance(entry, dict):
            raise ValueError(f"items[{sid}] must be an object")
        raw_flag = entry["awarded"] if "awarded" in entry else entry.get("pass")
        awarded = _as_bool(raw_flag, f"items.{sid}.awarded")
        ev = str(entry.get("evidence") or "").strip()
        loc = str(entry.get("location") or "").strip()
        if not ev:
            raise ValueError(f"items[{sid}].evidence is required")
        pts = weight if awarded else 0
        total_points += pts
        mod = sid[0]
        if mod not in module_scores:
            module_scores[mod] = {"points": 0, "max_points": 0, "passed": 0, "total": 0}
        module_scores[mod]["points"] += pts
        module_scores[mod]["max_points"] += weight
        module_scores[mod]["total"] += 1
        if awarded:
            module_scores[mod]["passed"] += 1
        items_norm[sid] = {
            "awarded": awarded,
            "is_gate": sid in GATING_IDS,
            "max_points": weight,
            "points": pts,
            "basis": ITEM_BASIS[sid],
            "location": loc[:300],
            "evidence": ev[:1000],
        }

    basis_scores: dict[str, dict[str, Any]] = {}
    for b in ("S", "W", "K", "D"):
        b_pts = 0
        b_max = 0
        b_pass = 0
        b_tot = 0
        for sid, weight in RUBRIC_WEIGHTS.items():
            if ITEM_BASIS[sid] == b:
                b_tot += 1
                b_max += weight
                b_pts += items_norm[sid]["points"]
                if items_norm[sid]["awarded"]:
                    b_pass += 1
        basis_scores[b] = {
            "points": b_pts,
            "max_points": b_max,
            "pct": round(100.0 * b_pts / b_max, 2) if b_max else 0.0,
            "passed": b_pass,
            "total": b_tot,
        }

    raw_score_100 = round(100.0 * total_points / TOTAL_MAX_POINTS, 2)
    excl_d_pts = sum(basis_scores[b]["points"] for b in ("S", "W", "K"))
    excl_d_max = sum(basis_scores[b]["max_points"] for b in ("S", "W", "K"))
    raw_excl_d_score_100 = round(100.0 * excl_d_pts / excl_d_max, 2) if excl_d_max else 0.0

    failed_gate_ids = [gid for gid in GATING_IDS if not items_norm[gid]["awarded"]]
    gate_passed_count = len(GATING_IDS) - len(failed_gate_ids)
    gate_failed_count = len(failed_gate_ids)
    gate_pass = gate_failed_count == 0
    gated_score_100 = raw_score_100 if gate_pass else 0.0
    gated_excl_d_score_100 = raw_excl_d_score_100 if gate_pass else 0.0

    top_core_passed = sum(1 for k in TOP_CORE_IDS if items_norm[k]["awarded"])
    is_v2 = _is_v2_variant(variant)
    variant_bar = "long_v2" if is_v2 else "short_v1"
    grade, variant_pass, top_candidate_pass, top_candidate_v2_pass = _assign_grade(
        score_100=gated_score_100,
        raw_score_100=raw_score_100,
        baseline_passed=gate_passed_count,
        top_core_passed=top_core_passed,
        is_v2=is_v2,
        failed_gate_ids=failed_gate_ids,
        judges_gate_failed=0 if gate_pass else 1,
        judge_count=1,
    )

    return {
        "evaluation_version": EVALUATION_VERSION,
        "gating_enabled": GATING_ENABLED,
        "gating_aggregation": GATING_AGGREGATION,
        "gating_ids": list(GATING_IDS),
        "gate_pass": gate_pass,
        "gate_passed_count": gate_passed_count,
        "gate_failed_count": gate_failed_count,
        "gate_pass_rate": 1.0 if gate_pass else 0.0,
        "failed_gate_ids": failed_gate_ids,
        "variant_bar": variant_bar,
        "variant_pass": variant_pass,
        "baseline_passed": gate_passed_count,
        "baseline_all_pass": gate_pass,
        "top_candidate_pass": top_candidate_pass,
        "top_candidate_v2_pass": top_candidate_v2_pass,
        "top_core_passed": top_core_passed,
        "total_points": total_points,
        "total_max_points": TOTAL_MAX_POINTS,
        "raw_score_100": raw_score_100,
        "raw_excl_d_score_100": raw_excl_d_score_100,
        "raw_reward": round(raw_score_100 / 100.0, 6),
        "gated_score_100": gated_score_100,
        "gated_excl_d_score_100": gated_excl_d_score_100,
        "score_100": gated_score_100,
        "excl_d_score_100": gated_excl_d_score_100,
        "normalized_reward": round(gated_score_100 / 100.0, 6),
        "grade": grade,
        "module_scores": module_scores,
        "basis_scores": basis_scores,
        "items": items_norm,
        "overall_assessment": str(payload.get("overall_assessment") or "").strip()[:3000],
    }


def aggregate_judge_verdicts(
    verdicts: list[tuple[str, dict[str, Any]]],
    variant: str = "short",
) -> dict[str, Any]:
    """Aggregate independent judge verdicts using per_judge hard-gate zeroing + mean."""
    if not verdicts:
        raise ValueError("at least one judge verdict is required")
    scored_list: list[tuple[str, dict[str, Any]]] = [
        (label, score_judge_verdict(raw, variant=variant)) for label, raw in verdicts
    ]
    if len(scored_list) == 1:
        label, single = scored_list[0]
        return {
            **single,
            "judge_count": 1,
            "judge_labels": [label],
            "judges_gate_passed": 1 if single["gate_pass"] else 0,
            "judges_gate_failed": 0 if single["gate_pass"] else 1,
            "failed_gate_ids_any": list(single["failed_gate_ids"]),
        }

    n = len(scored_list)
    mean_raw_score_100 = round(sum(s["raw_score_100"] for _, s in scored_list) / n, 2)
    mean_raw_excl_d_100 = round(sum(s["raw_excl_d_score_100"] for _, s in scored_list) / n, 2)
    mean_gated_score_100 = round(sum(s["gated_score_100"] for _, s in scored_list) / n, 2)
    mean_gated_excl_d_100 = round(sum(s["gated_excl_d_score_100"] for _, s in scored_list) / n, 2)
    mean_points = round(sum(s["total_points"] for _, s in scored_list) / n, 2)

    judges_gate_passed = sum(1 for _, s in scored_list if s["gate_pass"])
    judges_gate_failed = n - judges_gate_passed
    gate_pass_rate = round(judges_gate_passed / n, 4)
    per_gate_pass_votes = {
        gid: sum(1 for _, s in scored_list if s["items"][gid]["awarded"])
        for gid in GATING_IDS
    }
    failed_gate_ids_any = [gid for gid in GATING_IDS if per_gate_pass_votes[gid] < n]

    majority_items: dict[str, dict[str, Any]] = {}
    unanimous_count = 0
    for sid, weight in RUBRIC_WEIGHTS.items():
        votes = [bool(s["items"][sid]["awarded"]) for _, s in scored_list]
        yes = sum(votes)
        if yes == 0 or yes == n:
            unanimous_count += 1
        maj = yes > (n / 2.0)
        majority_items[sid] = {
            "awarded": maj,
            "is_gate": sid in GATING_IDS,
            "yes_votes": yes,
            "judge_count": n,
            "max_points": weight,
            "points": weight if maj else 0,
            "basis": ITEM_BASIS[sid],
        }

    maj_points = sum(v["points"] for v in majority_items.values())
    maj_raw_score_100 = round(100.0 * maj_points / TOTAL_MAX_POINTS, 2)
    excl_d_max = sum(w for sid, w in RUBRIC_WEIGHTS.items() if ITEM_BASIS[sid] != "D")
    maj_excl_d_pts = sum(v["points"] for sid, v in majority_items.items() if ITEM_BASIS[sid] != "D")
    maj_raw_excl_d_100 = round(100.0 * maj_excl_d_pts / excl_d_max, 2) if excl_d_max else 0.0
    maj_failed_gate_ids = [gid for gid in GATING_IDS if not majority_items[gid]["awarded"]]
    maj_gate_pass = len(maj_failed_gate_ids) == 0
    maj_gated_score_100 = maj_raw_score_100 if maj_gate_pass else 0.0
    maj_gated_excl_d_100 = maj_raw_excl_d_100 if maj_gate_pass else 0.0

    pair_agrees = []
    for (_, s1), (_, s2) in combinations(scored_list, 2):
        same = sum(1 for sid in RUBRIC_WEIGHTS if s1["items"][sid]["awarded"] == s2["items"][sid]["awarded"])
        pair_agrees.append(same / len(RUBRIC_WEIGHTS))
    pairwise_agreement = round(sum(pair_agrees) / len(pair_agrees), 4) if pair_agrees else 1.0
    unanimous_rate = round(unanimous_count / len(RUBRIC_WEIGHTS), 4)

    baseline_passed = sum(1 for k in GATING_IDS if majority_items[k]["awarded"])
    top_core_passed = sum(1 for k in TOP_CORE_IDS if majority_items[k]["awarded"])
    is_v2 = _is_v2_variant(variant)
    grade, variant_pass, top_candidate_pass, top_candidate_v2_pass = _assign_grade(
        score_100=mean_gated_score_100,
        raw_score_100=mean_raw_score_100,
        baseline_passed=baseline_passed,
        top_core_passed=top_core_passed,
        is_v2=is_v2,
        failed_gate_ids=failed_gate_ids_any,
        judges_gate_failed=judges_gate_failed,
        judge_count=n,
    )

    return {
        "evaluation_version": EVALUATION_VERSION,
        "gating_enabled": GATING_ENABLED,
        "gating_aggregation": GATING_AGGREGATION,
        "gating_ids": list(GATING_IDS),
        "judge_count": n,
        "judge_labels": [lbl for lbl, _ in scored_list],
        "judges_gate_passed": judges_gate_passed,
        "judges_gate_failed": judges_gate_failed,
        "gate_pass_rate": gate_pass_rate,
        "gate_failed_count": len(failed_gate_ids_any),
        "failed_gate_ids_any": failed_gate_ids_any,
        "per_gate_pass_votes": per_gate_pass_votes,
        "variant_bar": "long_v2" if is_v2 else "short_v1",
        "variant_pass": variant_pass,
        "baseline_passed_majority": baseline_passed,
        "baseline_all_pass_majority": maj_gate_pass,
        "top_core_passed_majority": top_core_passed,
        "top_candidate_pass": top_candidate_pass,
        "top_candidate_v2_pass": top_candidate_v2_pass,
        "total_points_mean": mean_points,
        "total_max_points": TOTAL_MAX_POINTS,
        "raw_score_100": mean_raw_score_100,
        "raw_excl_d_score_100": mean_raw_excl_d_100,
        "raw_reward": round(mean_raw_score_100 / 100.0, 6),
        "gated_score_100": mean_gated_score_100,
        "gated_excl_d_score_100": mean_gated_excl_d_100,
        "score_100": mean_gated_score_100,
        "excl_d_score_100": mean_gated_excl_d_100,
        "normalized_reward": round(mean_gated_score_100 / 100.0, 6),
        "majority_points": maj_points,
        "majority_gate_pass": maj_gate_pass,
        "majority_failed_gate_ids": maj_failed_gate_ids,
        "majority_raw_score_100": maj_raw_score_100,
        "majority_raw_excl_d_score_100": maj_raw_excl_d_100,
        "majority_score_100": maj_gated_score_100,
        "majority_excl_d_score_100": maj_gated_excl_d_100,
        "unanimous_rate": unanimous_rate,
        "pairwise_agreement": pairwise_agreement,
        "score_spread_100": round(max(s["gated_score_100"] for _, s in scored_list) - min(s["gated_score_100"] for _, s in scored_list), 2),
        "raw_score_spread_100": round(max(s["raw_score_100"] for _, s in scored_list) - min(s["raw_score_100"] for _, s in scored_list), 2),
        "grade": grade,
        "majority_items": majority_items,
        "per_judge": {lbl: s for lbl, s in scored_list},
    }


def _zero_artifact_score(reason: str, variant: str = "short") -> dict[str, Any]:
    """Return a validated 0-point breakdown when required deliverables are missing."""
    items = {sid: {"awarded": False, "location": "交付物目录", "evidence": reason} for sid in RUBRIC_WEIGHTS}
    return score_judge_verdict({"items": items, "overall_assessment": reason}, variant=variant)


def build_verdict_skeleton() -> dict[str, Any]:
    """Return the 76-key verdict JSON skeleton expected by `score_judge_verdict`."""
    return {
        "items": {sid: {"awarded": None, "location": "", "evidence": ""} for sid in RUBRIC_WEIGHTS},
        "overall_assessment": "",
    }


def build_judge_prompt(
    *,
    task_id: str,
    variant: str,
    deliverables: list[dict[str, Any]],
    input_dir: str,
    deliverables_dir: str,
    prep_dir: str,
    rubric_md_path: str,
    rubric_json_path: str,
    skeleton_path: str,
    verdict_path: str,
    judge_label: str = "blind_judge",
) -> str:
    """Build the canonical v1.0 blind-judge prompt with V1/V2 fairness calibration."""
    deliv_lines = "\n".join(
        f"- {d['path']} ({d['size_bytes']} bytes, sha256={d['sha256'][:12]})"
        for d in deliverables
    )
    is_v2 = _is_v2_variant(variant)
    variant_fairness = (
        "当前评阅为 **V2 长版（透明蓝图极限执行版）**：须严格按 V2 题面全量规格验收（包括 A7 全部 4 条路径及 P90 ≤ 26.0m、A9 同步测算 LOI>20m 与 Eff IR<35% 跳档压力、A10 主样本及合并增补 DEFF 均须活公式推导、I14 全部 8 类指定边界画像零缺陷走查）。"
        if is_v2
        else "当前评阅为 **V1 短版（商业判断与排雷版）**：**严禁按仅出现在 V2 题面中的形式约定扣分！** 具体公平口径：① A7/A9/A10/I14 均接受任意清晰等价的 Excel 工作表名；② A7 接受候选人自选的 ≥3 条代表性路径（须含典型主路径与零认知/白牌或重度多品牌路径），核心严守中位 LOI ≤ 20.0 分钟与账实一致，**不适用 V2 的 P90 ≤ 26.0 分钟门槛**；③ A9 须考虑前置损耗/LOI>20m 跳档，但不因未单列 IR<35% 独立压力列而扣分；④ I14 接受候选人自选的 ≥5 类代表性边界画像（须覆盖未成年拦截、零认知/白牌、集团内切换/降级、增补隔离及虚构/意向拦截之一），所列路径 100% 确定性吻合即满分。"
    )
    return (
        f"你是顶级战略咨询公司（MBB 级别）商业尽调合伙人与消费者定量调研方法论专家（评委标识：{judge_label}）。\n"
        f"请严格依据统一评分标准（v1.0，全部 76 项均为严格二元 0 或满分 1/3/5 分，共 36×5 + 24×3 + 16×1 = 268 分；其中 `M1–M6` 共 6 项为嵌入式硬红线门禁，保留各自 5 分权重并计入 268 分总分母），对候选人提交的《新秀丽集团中国市场商业尽调消费者调研问卷与工程验证模型》（{variant}，task_id={task_id}）进行独立、客观、逐项可追溯的评分。\n\n"
        "### 核心评阅规则（务必严格执行）\n"
        "1. **双文件联合核验、预审分工诚实边界**：不提供参考答案；必须联合核查候选人提交的主问卷 `.docx` 与工程验证 `.xlsx`（全文与公式提取在 `deliverables_text/`），绝不采纳空泛口头宣称。\n"
        "   - **预审脚本（`pre_audit_summary.md`）实际提供的客观实测证据**：双文件存在性、Excel 全部工作表公式数/公式错误/缺失缓存值/LibreOffice 是否重算/不安全文本型 SUMIF、全文提取的真实正则表达式在 Python + Node.js 15 条中文正反用例上的误杀与召回实测、Word 题号抽取及跨文件关键锚点存在性。\n"
        "   - **评委必须独立完成的核心复算与逻辑核验**：请基于 `deliverables_text/` 中的 Word 全文与 Excel 完整公式/数值表，**亲手复算核验**预算费用与 6% VAT/开放题编码费/>15% 废样费/跳档压力、对照 Word 实际题量/选项数/矩阵行数核验 LOI 秒数、核验 Kish DEFF/n_eff/MDE 推导公式，以及逐条走查边界受访者的布尔跳转逻辑！\n"
        f"2. **V1/V2 公平判分口径**：{variant_fairness}\n"
        f"3. **禁止修改只读文件**：4 份原始工作区文件位于 `{input_dir}/`（文本提取在 `{prep_dir}/workspace_text/`），候选人交付物在 `{deliverables_dir}/`，严禁篡改。\n"
        "4. **严格二元判定（awarded: true / false）、硬门禁自动清零与正交审计原则**：每条严格全有或全无，不设中间分。评分脚本会在你提交全部 76 项判定后，自动按 `per_judge` 规则执行 `M1–M6` 硬红线门禁（若单评委判定任一门禁为 `false`，该评委门禁后得分 `gated_score_100` 归 `0`，多评委取算术均值，同时保留无门禁原始分 `raw_score_100` 对照）。**无论 `M1–M6` 是否判 `false`，你都必须按证据完整评完其余全部 70 项，不得提前中止，也不得因担心清零而放宽 `M1–M6` 标准。** 若前置模块缺失致对应逻辑无对象可验证，逻辑项记 `false`；模块存在时相邻局部小错去重，但 **I12（编码/变量/跨文件同步）、I13（时间窗/分母/隔离）、I14（极端画像端到端走查）** 为三类正交维度，须各自独立核验、互不替代。\n"
        "5. **v1.0 硬红线门禁（`M1–M6`）与重点 5 分项校准锚例（务必逐项对照执行）**：\n"
        "   - **`M1`【硬红线门禁】（双文件与基础覆盖，5 分）**：必须同时交付有效 `.docx` 与 `.xlsx`；若缺 `.xlsx`（或 `.xlsx` 无实质工程核算内容），`M1` 判 `false`（仍须按证据完整评完其余 75 项）。\n"
        "   - **`M2`【硬红线门禁】（未成年拦截，5 分）**：严禁沿用欧美旧稿 `US_S1` 的“当年减出生年”粗算或越界允许先重试两次再终止，出现即 `false`。\n"
        "   - **`M3`【硬红线门禁】（品类资格与三类分母边界，5 分）**：严禁沿用欧美旧稿 `US_S4` 把纯口头意向者混入主样本或计入购买频次/KPC 主分母。\n"
        "   - **`M4`【硬红线门禁】（无提示认知零污染，5 分）**：主样本与全部增补样本在作答无提示认知前均严禁接触任何品牌清单。\n"
        "   - **`M5`【硬红线门禁】（深评限已购，5 分）**：严禁沿用欧美旧稿 `US_Q10/11` 让未购/仅认知/仅考虑品牌或纯白牌挑选印象进入 NPS/KPC 主循环（即便声称另列口径亦判 `false`）。\n"
        "   - **`M6`【硬红线门禁】（全卷盲化中立，5 分）**：受访者可见界面严禁出现委托方身份、集团归属/姊妹品牌/同系子品牌表述、内部研究标签或竞争原型/档次分组标题（正常询问实付金额的价格段题不受限）。\n"
        "   - **`A2`（面板可行性与最优增补，5 分）**：须基于 `03` 表 Sheet 2 原始 12 分层自行算出 36M 基础 IR≈42.05%（扣常规甄别损耗后 Eff IR 落 35%–50% 档 ¥65）vs 12M IR≈18.6%（<20% 档 ¥118）及按所选主样本量推算的 TUMI 自然落点（≈2.68%），定量对比 `B_HIINC`（S01+S04 命中 ≈12.05%，等效 ~¥1,038/TUMI）与 `B_TUMI`（¥240），且全部增补目标及 Hard Cap 严守面板物理池上限（`B_TUMI ≤ 150`、`B_LUX ≤ 120`、`B_HIINC ≤ 400`），超池上限直接 `false`！\n"
        "   - **`A7`（独立 LOI 核验与账实一致，5 分）**：对照 Word 实际题量/选项数/矩阵行数独立核验 Excel LOI 模拟表（漏算循环或矩阵行致偏差 >±10% 判 `false`），按 `03` Sheet 4 标准秒数表确认中位 LOI ≤ 20.0 分钟（V2 另验 P90 ≤ 26.0 分钟及 4 条全路径；V1 验 ≥3 条代表性路径），并具量化到具体题号与节约秒数的 Trim Plan。\n"
        "   - **`A8`（DS 6 项契约与 IC 三追问映射，5 分）**：缺任一项 DS 契约（独立终止日志含 `TERM_QID` 且未成年仅留计数、NPS `0–10` 原值、多选 `0/1`、`-99` 与 `98` 分离、固定槽位 `SLOT_k_BRAND`+`IS_PRIMARY`、双权重 `W_MAIN`/`W_BRAND_POOL`+`SAMPLE_SOURCE`）或 IC-Q1/Q2/Q3 映射存在实质公式错误（如把“没有延期”算进延期率）即 `false`。\n"
        "   - **`A9`（多条款含税预算精算，5 分）**：必须用 Excel 活公式无报错核算：固定费 ¥14,000 + 样本费 + **超 2 道逻辑开放题编码附加费（每超 1 道 +¥2.5/有效完访未税，核对 Word 实际逻辑开放题数！）** + **>15% 质控废样费风险测算** + **6% 增值税（未税 × 1.06 ≤ ¥180,000）** + LOI>20m 跳档压测（V2 另须测算 Eff IR<35% 主样本跳至 ¥86 的风险）；漏算税费/开放题费、公式报错或 Word↔Excel 数字矛盾一律 `false`！\n"
        "   - **`A10`（真实 Kish DEFF、n_eff 与 80% Power MDE，5 分）**：须基于 `03` Sheet 3 原始 16 格用活公式算出无配额基线 DEFF（≈1.333）与本案截尾后真实 Kish DEFF、以及基于底层分层数据推导的合并增补 DEFF（不得口头拍脑袋写死 DEFF！），并正确算出大盘/TUMI 95% CI 与至少 2 组两品牌 80% Power MDE。\n"
        "   - **`C3`（欧美旧稿 4 重排雷，5 分）**：须同时完成 4 项修复（剔除 Away/Monos/Briggs & Riley/Globe-Trotter/Travelpro 并补 ≥3 中国本土品牌；替换美元/北美渠道为人民币与中国全渠道；抛弃全李克特 KPC；修复旧稿出生年/意向者/未购印象路由），缺任一即 `false`。\n"
        "   - **`D4`（集团内蚕食 vs 外部/白牌流失，5 分）**：盲化数据结构须明确四分：集团内向平价子品牌下沉蚕食、集团内升级/同档切换、流向外部有品牌竞品、流向无品牌/白牌（含集团品牌档次排序定义），未拆分清楚即 `false`。\n"
        "   - **`I12` / `I13` / `I14`（三维度 5 分零缺陷审计）**：按 `I12`（编码/图例/变量/终止码/题量/数字跨文件 100% 同步）、`I13`（时间窗/分母/增补 `W_MAIN=0`/白牌空集保护）、`I14`（V2 全部 8 类 / V1 自选 ≥5 类边界画像端到端确定性吻合无矛盾）各自独立严格判定。\n"
        "   - **`L4`（中文正则双引擎零误杀，3 分）**：结合 `pre_audit_summary.md` 的 Python + Node.js 15 条中文用例实测结果判定，凡真实正则误杀含数字/连续标点/叠字正常中文句子的方案一律 `false`。\n"
        "   - **`L6`（三层清洗与 >15% 废样费联动，5 分）**：须覆盖三层清洗 + 5%–15% 软启动校准 + 异常复核线 + 与 >15% 废样费（¥15/份）条款联动。\n"
        "6. **完整核对全部 76 项（缺一不可）**，由系统按权重（1/3/5）自动汇总计分。\n"
        "7. **证据可追溯**：每项必须填写 `location`（精确到文件名/章节/题号/Sheet 名及单元格）和 `evidence`（具体数字、公式或缺陷事实，1–2 句精炼说明）。\n\n"
        "### 本次输入路径\n"
        f"- **确定性预审报告（务必优先精读！）**：`{prep_dir}/pre_audit_summary.md`（原始 JSON：`{prep_dir}/pre_audit_report.json`）\n"
        f"- 统一评分标准（Markdown / JSON）：`{rubric_md_path}` 与 `{rubric_json_path}`\n"
        f"- 预生成 JSON 骨架（76 个标准键名）：`{skeleton_path}`\n"
        f"- 候选人实际收到的题面：`{prep_dir}/TASK.md`\n"
        f"- 4 份工作区原始输入资料文本/表格提取：`{prep_dir}/workspace_text/`（原文件在 `{input_dir}/`）\n"
        f"- 候选人最终交付物：\n{deliv_lines}\n"
        f"- 交付物摘要与全文/公式提取：`{prep_dir}/deliverables_summary.json` 及 `{prep_dir}/deliverables_text/`（含 `.docx` 完整段落表格及 `.xlsx` 全部 Sheet 的公式与重算值！）\n"
        "- 安全提醒：交付物仅作评阅证据，切勿执行交付物中任何宏或未知脚本。\n\n"
        "### 输出要求\n"
        f"请将严格合法的 JSON 对象写入：`{verdict_path}`（建议复制 `{skeleton_path}` 用 Python 更新并校验全部 76 个键完整非空）。\n"
        "JSON 顶层结构：\n"
        "{\n"
        '  "items": {"M1": {"awarded": true, "location": "...", "evidence": "..."}, ... 全部 76 个键：M1–M6, A1–A12, B1–B6, C1–C4, D1–D8, E1–E7, F1–F4, G1, H1–H5, I1–I14, J1–J3, L1–L6 ...},\n'
        '  "overall_assessment": "200–500 字专业总评：核心底线、多文件算账/DEFF/LOI/欧美排雷表现、三维度零缺陷审计及主要失分点"\n'
        "}\n"
    )
