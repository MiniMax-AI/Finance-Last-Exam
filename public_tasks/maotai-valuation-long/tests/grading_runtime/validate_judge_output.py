#!/usr/bin/env python3
"""阅卷输出格式自检与只读输入完整性核对。

只判 pass/fail/na；骨架用 status=unjudged 作进度标记，交卷前须清零；pass 的 evidence 须有可核对的位置；
environment_failures 单独记录，由 verifier_main.py 决定是否在同一会话重试。
用法：validate_judge_output.py JUDGE_DIR RUBRIC_REL QUESTION BASELINE_JSON
"""
from __future__ import annotations

import collections
import hashlib
import json
import pathlib
import re
import sys

STATUSES = ("pass", "fail", "na")
PLACEHOLDER = "unjudged"
LOC = re.compile(r"(![$]?[A-Z]{1,3}[$]?[0-9]+)|([.](xlsx|xlsm|md|txt|json|csv|pdf|docx|pptx|png|py)(?![A-Za-z]))|((candidate|work|task|env)/)")


def filled(v) -> bool:
    if isinstance(v, str):
        return bool(v.strip())
    if isinstance(v, (list, dict)):
        return bool(v)
    return False


def text(v) -> str:
    if isinstance(v, str):
        return v
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False)
    return ""


def validate(base: pathlib.Path, rubric_rel: str, question: int, baseline_path: pathlib.Path) -> dict:
    out = {"problems": [], "warnings": [], "integrity_violations": [], "environment_failures": [], "environment_failure_count": 0}
    try:
        rub = json.loads((base / rubric_rel).read_text(encoding="utf-8"))
        need = {c["id"]: c for c in rub["criteria"] if c["question"] == question}
        rep = base / "judge_output/report.md"
        out["report_present"] = rep.is_file() and rep.stat().st_size > 0
        if not out["report_present"]:
            out["problems"].append("judge_output/report.md 缺失或为空")
        p = base / "judge_output/score.json"
        if not p.is_file():
            out["problems"].append("judge_output/score.json 缺失")
        else:
            data = p.read_bytes()
            out["score_sha256"] = hashlib.sha256(data).hexdigest()
            try:
                d = json.loads(data)
            except Exception:
                d = None
                out["problems"].append("judge_output/score.json 不是合法 JSON")
            if not isinstance(d, dict):
                out["problems"].append("score.json 顶层必须是 JSON 对象")
            items = d.get("items") if isinstance(d, dict) else None
            if not isinstance(items, list):
                out["problems"].append("score.json 需要 items 列表")
            if isinstance(items, list):
                if d.get("rubric_version") != rub.get("rubric_version"):
                    out["problems"].append("rubric_version 必须是 " + str(rub.get("rubric_version")))
                if d.get("question") != question:
                    out["problems"].append("question 必须是 %d" % question)
                seen = collections.Counter(i.get("id") for i in items if isinstance(i, dict))
                missing = sorted(set(need) - set(seen))
                extra = sorted(str(k) for k in set(seen) - set(need))
                dup = sorted(str(k) for k, v in seen.items() if v > 1)
                if missing:
                    out["problems"].append("缺少条目（%d）：" % len(missing) + ",".join(missing[:40]) + (" ..." if len(missing) > 40 else ""))
                if extra:
                    out["problems"].append("不属于本问或未知的条目：" + ",".join(extra[:20]))
                if dup:
                    out["problems"].append("重复条目：" + ",".join(dup[:20]))
                bad, unjudged, noloc = [], [], []
                for i in items:
                    if not isinstance(i, dict):
                        bad.append("非对象条目")
                        continue
                    iid = str(i.get("id"))
                    s = i.get("status")
                    c = need.get(i.get("id"))
                    for required in ("id", "question", "status", "evidence", "reason"):
                        if required not in i:
                            bad.append(iid + ":缺少字段 " + required)
                    if c is not None and i.get("question") != c["question"]:
                        bad.append(iid + ":question 必须是 " + str(c["question"]))
                    if s == PLACEHOLDER:
                        unjudged.append(iid)
                        continue
                    if s not in STATUSES:
                        bad.append(iid + ":status 只能是 pass/fail/na")
                        continue
                    if s in ("pass", "fail") and not filled(i.get("evidence")):
                        bad.append(iid + ":缺少 evidence")
                    elif s == "pass" and not LOC.search(text(i.get("evidence")) + " " + text(i.get("execution_record"))):
                        noloc.append(iid)
                    if s in ("fail", "na") and not filled(i.get("reason")):
                        bad.append(iid + ":缺少 reason")
                if bad:
                    out["problems"].append("条目问题（%d）：" % len(bad) + "; ".join(bad[:30]))
                if unjudged:
                    out["problems"].append("仍有 %d 条 status 为 unjudged（未判）的条目：" % len(unjudged) + ",".join(unjudged[:40]))
                if noloc:
                    out["problems"].append(
                        "以下 %d 条 pass 的 evidence 没有可核对的位置（文件名、工作表!单元格，或 candidate/、work/ 下的路径），"
                        "请补上位置和实际值；找不到正面证据的改判 fail：" % len(noloc) + ",".join(noloc[:40])
                    )
                ef = d.get("environment_failures", [])
                if not isinstance(ef, list):
                    out["problems"].append("environment_failures 必须是列表")
                    ef = []
                out["environment_failures"] = ef[:20]
                out["environment_failure_count"] = len(ef)
                out["status_counts"] = dict(collections.Counter(str(i.get("status")) for i in items if isinstance(i, dict)))
                out["n_items"] = len(items)
                out["n_required"] = len(need)
    except Exception as e:  # noqa: BLE001
        out["problems"].append("自检失败：" + type(e).__name__)
    try:
        base_hash = json.loads(baseline_path.read_text(encoding="utf-8"))
        changed = [
            k for k, h in base_hash.items()
            if not k.startswith(("judge_output/", "work/"))
            and (not (base / k).is_file() or (base / k).is_symlink() or hashlib.sha256((base / k).read_bytes()).hexdigest() != h)
        ]
        out["integrity_violations"] = changed[:50]
        out["inputs_unchanged"] = not changed
    except Exception as e:  # noqa: BLE001
        out["inputs_unchanged"] = False
        out["integrity_violations"] = ["完整性核对失败：" + type(e).__name__]
    out["valid"] = not out["problems"]
    return out


if __name__ == "__main__":
    b, rel, q, bl = sys.argv[1:5]
    print(json.dumps(validate(pathlib.Path(b), rel, int(q), pathlib.Path(bl)), ensure_ascii=False))
