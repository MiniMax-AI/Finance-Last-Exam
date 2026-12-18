#!/usr/bin/env python3
'''按逐条判定计算一问的双口径分数（含门禁主分与无门禁辅分），写出 Harbor 的 reward.json（maotai-valuation-1.0）。

计分规则：
- 全部条目均参与本问加权得分（无门禁分 score_ungated = 100 × 通过权重 ÷ 有效总权重）；
- 标有 na_policy="exclude" 的合法启用条件项（Q1-39、Q1-46、Q1-48、Q1-49、Q2-15），判 na 时从分母剔除；
- 其余必交条目若判 na，按 fail 计并保留在分母里；
- 标有 is_gate=true 的核心门禁项（第一问 3 条、第二问 3 条），全部 pass 时含门禁主分 score_gated = score_ungated，任一未 pass 时 score_gated = 0.0；
- reward.json 中的 reward = round(score_gated / 100.0, 6)。
'''
from __future__ import annotations

import argparse
import json
import pathlib

STATUSES = ("pass", "fail", "na")


def compute(rubric: dict, statuses: dict, question: int, exclude_ids=()) -> dict:
    exclude_ids = set(exclude_ids)
    crit = [c for c in rubric["criteria"] if c["question"] == question and c["id"] not in exclude_ids]
    missing = [c["id"] for c in crit if statuses.get(c["id"]) not in STATUSES]
    if missing:
        raise ValueError("以下条目缺少判定或判定不是 pass/fail/na：" + ",".join(missing))

    gates = [c for c in crit if c.get("is_gate") or c.get("role") == "gate"]
    scored = [c for c in crit if c.get("role", "scored") == "scored"]

    na_excluded = sorted(c["id"] for c in scored if statuses[c["id"]] == "na" and c.get("na_policy") == "exclude")
    na_as_fail = sorted(c["id"] for c in scored if statuses[c["id"]] == "na" and c.get("na_policy") != "exclude")
    na_excl_set = set(na_excluded)

    full_total = sum(c["weight"] for c in scored)
    eff_scored = [c for c in scored if c["id"] not in na_excl_set]
    total = sum(c["weight"] for c in eff_scored)
    passed = sum(c["weight"] for c in eff_scored if statuses[c["id"]] == "pass")

    gates_not_passed = sorted(c["id"] for c in gates if statuses[c["id"]] != "pass")
    gate_passed = len(gates) - len(gates_not_passed)

    score_ungated = 100.0 * passed / total if total else 0.0
    score_gated = 0.0 if gates_not_passed else score_ungated

    return {
        "question": question,
        "score_gated": round(score_gated, 4),
        "score_ungated": round(score_ungated, 4),
        "scored_count": len(eff_scored),
        "scored_weight": total,
        "full_scored_weight": full_total,
        "passed_weight": passed,
        "gate_count": len(gates),
        "gate_passed": gate_passed,
        "gates_not_passed": gates_not_passed,
        "fail_ids": sorted(c["id"] for c in crit if statuses[c["id"]] == "fail"),
        "na_ids_excluded_from_denom": na_excluded,
        "na_ids_counted_as_fail": na_as_fail,
        "excluded_ids": sorted(exclude_ids),
    }


def score_all(rubric: dict, statuses: dict, question: int, variant: str) -> tuple[dict, dict]:
    main = compute(rubric, statuses, question)
    reward = {
        "reward": round(main["score_gated"] / 100.0, 6),
        "score_gated": main["score_gated"],
        "score_ungated": main["score_ungated"],
        "gate_passed": main["gate_passed"],
        "gate_count": main["gate_count"],
    }
    details = {
        "rubric_version": rubric.get("rubric_version"),
        "prompt_variant": variant,
        "main": main,
    }
    return reward, details


def statuses_from_score_json(score: dict) -> dict:
    out = {}
    for item in score.get("items", []):
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            out[item["id"]] = item.get("status")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rubric", required=True, type=pathlib.Path)
    ap.add_argument("--score-json", required=True, type=pathlib.Path)
    ap.add_argument("--question", required=True, type=int, choices=(1, 2))
    ap.add_argument("--variant", required=True, choices=("short", "long"))
    ap.add_argument("--reward-out", type=pathlib.Path)
    ap.add_argument("--details-out", type=pathlib.Path)
    a = ap.parse_args()
    rubric = json.loads(a.rubric.read_text(encoding="utf-8"))
    score = json.loads(a.score_json.read_text(encoding="utf-8"))
    reward, details = score_all(rubric, statuses_from_score_json(score), a.question, a.variant)
    if a.reward_out:
        a.reward_out.parent.mkdir(parents=True, exist_ok=True)
        a.reward_out.write_text(json.dumps(reward, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if a.details_out:
        a.details_out.parent.mkdir(parents=True, exist_ok=True)
        a.details_out.write_text(json.dumps(details, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"reward": reward, "details": details}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
