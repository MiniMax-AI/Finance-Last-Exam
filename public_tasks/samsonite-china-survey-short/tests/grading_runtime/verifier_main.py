#!/usr/bin/env python3
"""Standalone Harbor 1.4 verifier for Samsonite China Consumer Survey Design (v1.0).

Execution modes (checked in order):
1. Missing deliverables (e.g. `nop` agent): writes zero score and `artifact_valid=0`.
2. Pre-computed trusted verdict via `--judge-result`, `RUBRIC_JUDGE_RESULT`, or
   `JUDGE_VERDICT_FILE` (accepts single-judge JSON object or multi-judge list/dict).
3. Live judge command via `JUDGE_CMD` (receives prepared evidence, `judge_prompt.md`,
   and `verdict_skeleton.json`, writes `VERDICT_FILE`).
4. Deterministic pre-audit / artifact validation only (default when no judge is set):
   validates OOXML `.docx` + `.xlsx` readability, live formulas, and zero formula
   errors, writes full `judge_prep/` artifacts and numeric `reward.json`
   (`artifact_valid`, `rubric_scored`). Set `REQUIRE_JUDGE=1` to exit non-zero when
   no judge is supplied.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
from typing import Any

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score as scorer


def _sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_json(path: pathlib.Path, obj: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _resolve_input_dir() -> pathlib.Path:
    env_dir = (os.environ.get("INPUT_DIR") or "").strip()
    if env_dir:
        return pathlib.Path(env_dir)
    for cand in (pathlib.Path("/workspace/input"), pathlib.Path("/workspace/work/workspace")):
        if cand.is_dir():
            return cand
    return pathlib.Path("/workspace/input")


def _parse_verdicts_payload(raw_obj: Any) -> list[tuple[str, dict[str, Any]]]:
    """Normalize single-judge or multi-judge payload into [(label, verdict_dict), ...]."""
    if isinstance(raw_obj, list):
        out: list[tuple[str, dict[str, Any]]] = []
        for idx, item in enumerate(raw_obj, 1):
            if not isinstance(item, dict):
                raise ValueError(f"verdict list element #{idx} must be a JSON object")
            lbl = str(item.get("judge") or item.get("judge_id") or f"judge_{idx}")
            payload = item.get("verdict") if isinstance(item.get("verdict"), dict) else item
            out.append((lbl, payload))
        return out
    if isinstance(raw_obj, dict):
        if "items" in raw_obj:
            lbl = str(raw_obj.get("judge") or raw_obj.get("judge_id") or "judge_1")
            return [(lbl, raw_obj)]
        if "verdicts" in raw_obj:
            vs = raw_obj["verdicts"]
            if isinstance(vs, dict):
                return [(str(k), v) for k, v in vs.items()]
            return _parse_verdicts_payload(vs)
    raise ValueError("unrecognized judge verdict JSON structure (expected object with 'items', object with 'verdicts', or list)")


def _check_artifact_validity(pre_audit: dict[str, Any]) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    dfc = pre_audit.get("dual_file_check") or {}
    if not dfc.get("has_docx"):
        reasons.append("missing .docx deliverable")
    if not dfc.get("has_xlsx"):
        reasons.append("missing .xlsx deliverable")
    ws_stats = (pre_audit.get("word_structure") or {}).get("stats_list") or []
    if dfc.get("has_docx") and not any(isinstance(s, dict) and (s.get("chars") or 0) > 0 for s in ws_stats):
        reasons.append(".docx could not be parsed or is empty")
    x_audits = pre_audit.get("excel_audits") or []
    if dfc.get("has_xlsx") and not x_audits:
        reasons.append(".xlsx could not be parsed")
    for xa in x_audits:
        if (xa.get("total_formulas") or 0) <= 0:
            reasons.append(f"{xa.get('file')}: contains no live Excel formulas")
        if (xa.get("formula_error_count") or 0) > 0:
            reasons.append(f"{xa.get('file')}: {xa.get('formula_error_count')} formula error(s)")
    return (len(reasons) == 0), reasons


def _load_precomputed_verdict(arg_val: str | None) -> Any | None:
    raw = (arg_val or os.environ.get("RUBRIC_JUDGE_RESULT") or "").strip()
    if raw:
        maybe_path = pathlib.Path(raw)
        if not raw.startswith(("{", "[")) and maybe_path.is_file():
            return json.loads(maybe_path.read_text(encoding="utf-8"))
        return json.loads(raw)
    vfile = (os.environ.get("JUDGE_VERDICT_FILE") or "").strip()
    if vfile:
        p = pathlib.Path(vfile)
        if not p.is_file():
            raise FileNotFoundError(f"JUDGE_VERDICT_FILE not found: {p}")
        return json.loads(p.read_text(encoding="utf-8"))
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Harbor 1.4 verifier for Samsonite China Consumer Survey (v1.0)")
    parser.add_argument("--tests-dir", type=pathlib.Path, default=pathlib.Path(os.environ.get("TESTS_DIR", "/tests")))
    parser.add_argument("--deliverables-dir", type=pathlib.Path, default=pathlib.Path(os.environ.get("DELIVERABLES_DIR", "/workspace/deliverables")))
    parser.add_argument("--input-dir", type=pathlib.Path, default=_resolve_input_dir())
    parser.add_argument("--logs-dir", type=pathlib.Path, default=pathlib.Path(os.environ.get("LOGS_DIR", "/logs/verifier")))
    parser.add_argument("--judge-result", help="Pre-computed trusted verdict JSON string or file path")
    args = parser.parse_args()

    tests_dir: pathlib.Path = args.tests_dir
    deliv_dir: pathlib.Path = args.deliverables_dir
    input_dir: pathlib.Path = args.input_dir
    logs_dir: pathlib.Path = args.logs_dir
    logs_dir.mkdir(parents=True, exist_ok=True)
    (logs_dir / "reward.json").unlink(missing_ok=True)

    task_info = json.loads((tests_dir / "task_info.json").read_text(encoding="utf-8"))
    task_id = str(task_info.get("task_id", "samsonite-china-survey"))
    variant = str(task_info.get("variant", "short"))
    rubric_json_path = tests_dir / "rubric.json"
    rubric_md_path = tests_dir / "rubric.md"
    scorer.validate_rubric_file(rubric_json_path)

    found = (
        sorted(
            p for p in deliv_dir.rglob("*")
            if p.is_file() and not p.is_symlink()
            and p.suffix.lower() in (".docx", ".xlsx")
            and not p.name.startswith("~$")
        )
        if deliv_dir.is_dir()
        else []
    )
    if not found:
        reason = "未在交付目录中找到有效的 .docx / .xlsx 文件。"
        scored = scorer._zero_artifact_score(reason, variant=variant)
        _write_json(logs_dir / "score_details.json", scored)
        _write_json(logs_dir / "verification.json", {
            "task_id": task_id,
            "variant": variant,
            "artifact_valid": False,
            "rubric_scored": False,
            "gating_enabled": True,
            "gating_aggregation": scorer.GATING_AGGREGATION,
            "gating_ids": list(scorer.GATING_IDS),
            "gate_pass_rate": 0.0,
            "failed_gate_ids": list(scorer.GATING_IDS),
            "reasons": ["no .docx or .xlsx files found in deliverables directory"],
            "deliverables": [],
        })
        _write_json(logs_dir / "reward.json", {
            "artifact_valid": 0,
            "rubric_scored": 0,
            "reward": 0.0,
            "score_100": 0.0,
            "raw_score_100": 0.0,
            "raw_reward": 0.0,
            "gate_pass_rate": 0.0,
            "gate_failed_count": len(scorer.GATING_IDS),
            "excl_d_score_100": 0.0,
            "raw_excl_d_score_100": 0.0,
        })
        return 0

    prep_dir = logs_dir / "judge_prep"
    prep_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [sys.executable, str(HERE / "prepare_evidence.py"), str(deliv_dir), str(prep_dir), str(input_dir)],
        check=True,
    )

    task_prompt_src = tests_dir / "task_prompt.md"
    if task_prompt_src.is_file():
        shutil.copyfile(task_prompt_src, prep_dir / "TASK.md")

    deliv_meta = [
        {"path": str(p), "name": p.name, "size_bytes": p.stat().st_size, "sha256": _sha256(p)}
        for p in found
    ]
    skeleton_path = prep_dir / "verdict_skeleton.json"
    verdict_file = logs_dir / "judge_verdict.json"
    _write_json(skeleton_path, scorer.build_verdict_skeleton())

    judge_prompt = scorer.build_judge_prompt(
        task_id=task_id,
        variant=variant,
        deliverables=deliv_meta,
        input_dir=str(input_dir),
        deliverables_dir=str(deliv_dir),
        prep_dir=str(prep_dir),
        rubric_md_path=str(rubric_md_path),
        rubric_json_path=str(rubric_json_path),
        skeleton_path=str(skeleton_path),
        verdict_path=str(verdict_file),
    )
    judge_prompt_path = prep_dir / "judge_prompt.md"
    judge_prompt_path.write_text(judge_prompt, encoding="utf-8")

    pre_audit = json.loads((prep_dir / "pre_audit_report.json").read_text(encoding="utf-8"))
    artifact_valid, invalid_reasons = _check_artifact_validity(pre_audit)

    # Check pre-computed trusted judgment first
    raw_judgment = _load_precomputed_verdict(args.judge_result)
    if raw_judgment is None:
        judge_cmd = (os.environ.get("JUDGE_CMD") or "").strip()
        if judge_cmd:
            env = dict(os.environ)
            env.update(
                TESTS_DIR=str(tests_dir),
                DELIVERABLES_DIR=str(deliv_dir),
                INPUT_DIR=str(input_dir),
                PREP_DIR=str(prep_dir),
                LOGS_DIR=str(logs_dir),
                TASK_ID=task_id,
                TASK_VARIANT=variant,
                JUDGE_PROMPT_FILE=str(judge_prompt_path),
                VERDICT_SKELETON_FILE=str(skeleton_path),
                VERDICT_FILE=str(verdict_file),
            )
            subprocess.run(["bash", "-lc", judge_cmd], check=True, env=env)
            raw_text = verdict_file.read_text(encoding="utf-8")
            try:
                raw_judgment = json.loads(raw_text)
            except json.JSONDecodeError:
                raw_judgment = scorer.extract_json_object(raw_text)

    if raw_judgment is not None:
        verdicts = _parse_verdicts_payload(raw_judgment)
        scored = scorer.aggregate_judge_verdicts(verdicts, variant=variant)
        _write_json(logs_dir / "score_details.json", scored)
        _write_json(logs_dir / "verification.json", {
            "task_id": task_id,
            "variant": variant,
            "artifact_valid": artifact_valid,
            "rubric_scored": True,
            "gating_enabled": True,
            "gating_aggregation": scorer.GATING_AGGREGATION,
            "gating_ids": list(scorer.GATING_IDS),
            "judge_count": scored["judge_count"],
            "judges_gate_passed": scored["judges_gate_passed"],
            "judges_gate_failed": scored["judges_gate_failed"],
            "gate_pass_rate": scored["gate_pass_rate"],
            "failed_gate_ids": scored.get("failed_gate_ids", scored.get("failed_gate_ids_any", [])),
            "reasons": invalid_reasons,
            "deliverables": deliv_meta,
            "score_100": scored["score_100"],
            "raw_score_100": scored["raw_score_100"],
            "excl_d_score_100": scored["excl_d_score_100"],
            "raw_excl_d_score_100": scored["raw_excl_d_score_100"],
            "grade": scored["grade"],
        })
        # Strictly numeric values only in reward.json (Harbor 1.4 contract)
        reward_out: dict[str, int | float] = {
            "artifact_valid": int(artifact_valid),
            "rubric_scored": 1,
            "reward": float(scored["normalized_reward"]),
            "score_100": float(scored["score_100"]),
            "raw_score_100": float(scored["raw_score_100"]),
            "raw_reward": float(scored["raw_reward"]),
            "gate_pass_rate": float(scored["gate_pass_rate"]),
            "gate_failed_count": int(scored["gate_failed_count"]),
            "excl_d_score_100": float(scored["excl_d_score_100"]),
            "raw_excl_d_score_100": float(scored["raw_excl_d_score_100"]),
        }
        if scored["judge_count"] > 1:
            reward_out["majority_score_100"] = float(scored["majority_score_100"])
            reward_out["majority_raw_score_100"] = float(scored["majority_raw_score_100"])
            reward_out["judges_gate_passed"] = int(scored["judges_gate_passed"])
            reward_out["judges_gate_failed"] = int(scored["judges_gate_failed"])
            reward_out["unanimous_rate"] = float(scored["unanimous_rate"])
            reward_out["pairwise_agreement"] = float(scored["pairwise_agreement"])
        _write_json(logs_dir / "reward.json", reward_out)
        return 0

    # No judge configured: emit deterministic pre-audit + artifact validity
    _write_json(logs_dir / "verification.json", {
        "task_id": task_id,
        "variant": variant,
        "artifact_valid": artifact_valid,
        "rubric_scored": False,
        "reasons": invalid_reasons,
        "deliverables": deliv_meta,
        "pre_audit_summary": str(prep_dir / "pre_audit_summary.md"),
        "judge_prompt": str(judge_prompt_path),
        "verdict_skeleton": str(skeleton_path),
    })
    _write_json(logs_dir / "reward.json", {
        "artifact_valid": int(artifact_valid),
        "rubric_scored": 0,
    })

    require_judge = (os.environ.get("REQUIRE_JUDGE") or "").strip().lower() in ("1", "true", "yes")
    if require_judge:
        print(
            "ERROR: REQUIRE_JUDGE=1 but neither JUDGE_CMD, RUBRIC_JUDGE_RESULT, nor JUDGE_VERDICT_FILE was provided.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
