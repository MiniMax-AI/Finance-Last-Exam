#!/usr/bin/env python3
"""Offline Harbor 1.4 verifier driver for canada-commercial-auto-actuarial.

Aligns with the offline verifier architecture used by the other public FLE tasks
(`cn-redemption-shock-*`, `us-megacap-earnings-*`, `samsonite-china-survey-*`):
the verifier container runs with `network_mode = "no-network"`, carries no LLM
API credentials, and does not invoke any built-in coding agent CLI.

Execution modes (checked in order):
  1. Always runs Step 1 (`grader/run_grading.py --submission <SUB> --out <WORK>/out`)
     to compute deterministic script checkpoints, deterministic gate checks (G1-G6),
     untrusted-data-framed readable views (`submission_views/`), and the four
     anti-injection-hardened judge prompts (`judge_prompts/part1..4.md`).
  2. Pre-computed trusted verdicts (recommended offline path) via:
       - `JUDGE_VERDICT_DIR`   directory containing `part1.json .. part4.json`
       - `RUBRIC_JUDGE_RESULT` JSON string, combined JSON file, or verdict directory
       - `JUDGE_VERDICT_FILE`  combined JSON file (single-judge or multi-judge)
     Validates all four parts, runs `run_grading.py --aggregate`, and writes
     `/logs/verifier/reward.json`, `reward.txt`, and `verification.json`.
  3. Opt-in external judge command via `JUDGE_CMD` (or legacy `JUDGE_COMMAND`):
     executes the user-supplied command per part (`cwd=<out>/judge_work`) with
     SHA-256 tamper detection over `grader/`, `out/script/`, `SUBMISSION_DIR`,
     and `out/submission_views/` before aggregation.
  4. Default offline pre-audit (when neither verdicts nor `JUDGE_CMD` is given):
     exports deterministic checks, views, and `judge_prompts/` to
     `/logs/verifier/grading/`, writes `verification.json` and fail-closed
     `reward.json` (`reward: 0.0`, `artifact_valid`, `rubric_scored: 0`). Set
     `REQUIRE_JUDGE=1` to exit non-zero (without writing `reward.json`) when
     valid deliverables lack a judge; invalid/missing deliverables (`nop`) exit
     0 with `reward: 0.0`.

Environment variables
  SUBMISSION_DIR          deliverables directory              (default /output)
  INPUT_DIR               supplied input files                (default /input)
  GRADER_DIR              grading package                     (default: grader/ next to this file)
  WORK_DIR                scratch directory, must not exist   (default /tmp/grading)
  REWARD_DIR              Harbor verifier log directory       (default /logs/verifier)
  RUBRIC_JUDGE_RESULT     pre-computed verdict JSON string, file path, or part*.json directory
  JUDGE_VERDICT_FILE      pre-computed combined verdict JSON file path
  JUDGE_VERDICT_DIR       directory containing pre-computed part1.json .. part4.json
  JUDGE_CMD / JUDGE_COMMAND  optional user-supplied command to run each part. Placeholders:
                          {prompt_file}, {workdir}, {output_file}, {part}, {model}, {effort}.
  JUDGE_MODEL             metadata / placeholder value        (default gpt-6.1)
  JUDGE_REASONING_EFFORT  metadata / placeholder value        (default xhigh)
  JUDGE_TIMEOUT_SEC       timeout per JUDGE_CMD call          (default 10800)
  REQUIRE_JUDGE           if 1/true/yes, exit non-zero when no verdict or JUDGE_CMD is provided
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
SUB = Path(os.environ.get("SUBMISSION_DIR") or "/output")
INPUT = Path(os.environ.get("INPUT_DIR") or "/input")
GRADER_SRC = Path(os.environ.get("GRADER_DIR") or HERE / "grader")
WORK = Path(os.environ.get("WORK_DIR") or "/tmp/grading")
LOGS = Path(os.environ.get("REWARD_DIR") or "/logs/verifier")
MODEL = os.environ.get("JUDGE_MODEL") or "gpt-6.1"
EFFORT = os.environ.get("JUDGE_REASONING_EFFORT") or "xhigh"
TIMEOUT = int(os.environ.get("JUDGE_TIMEOUT_SEC") or 10800)
JUDGE_CMD = (os.environ.get("JUDGE_CMD") or os.environ.get("JUDGE_COMMAND") or "").strip()
REQUIRE_JUDGE = (os.environ.get("REQUIRE_JUDGE") or "").strip().lower() in ("1", "true", "yes")


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def fail(msg: str) -> None:
    log("FAILED: " + msg)
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / "grading_failed.txt").write_text(msg + "\n", encoding="utf-8")
    sys.exit(1)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot_tree(root: Path) -> dict[str, str]:
    """Record relative-path SHA-256 digests for every regular file under root (skipping symlinks)."""
    digests: dict[str, str] = {}
    if not root.is_dir():
        return digests
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__" and not (Path(dirpath) / d).is_symlink())
        for fn in sorted(filenames):
            if fn.endswith(".pyc"):
                continue
            p = Path(dirpath) / fn
            if p.is_symlink() or not p.is_file():
                continue
            digests[p.relative_to(root).as_posix()] = sha256_file(p)
    return digests


def verify_snapshots(before: dict[str, dict[str, str]], roots: dict[str, Path]) -> list[str]:
    """Detect any file creation, deletion, or modification in protected trees during judge execution."""
    diffs: list[str] = []
    for label, root in roots.items():
        after = snapshot_tree(root)
        prev = before[label]
        if after == prev:
            continue
        added = sorted(set(after) - set(prev))
        removed = sorted(set(prev) - set(after))
        changed = sorted(k for k in (set(after) & set(prev)) if after[k] != prev[k])
        if added:
            diffs.append(f"{label} added: {added[:5]}")
        if removed:
            diffs.append(f"{label} removed: {removed[:5]}")
        if changed:
            diffs.append(f"{label} modified: {changed[:5]}")
    return diffs


def check_artifact_validity(script_part: dict[str, Any], views_index_path: Path) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    script_errors = script_part.get("script_errors") or {}
    if script_errors:
        reasons.append(f"script_errors: {sorted(script_errors)}")
    gates = script_part.get("gate_status_script") or {}
    if gates.get("G3") != "PASS":
        reasons.append(f"G3 core deliverables status={gates.get('G3')}: {((script_part.get('gate_detail_script') or {}).get('G3'))}")
    sc = script_part.get("script_checkpoints") or {}
    if float(sc.get("E1.1") or 0.0) <= 0.0:
        reasons.append("missing one or more of the 12 required deliverables (E1.1)")
    if not views_index_path.is_file():
        reasons.append("submission_views/_views_index.json not generated")
    return (len(reasons) == 0), reasons


def _split_single_judge_payload(payload: Any, specs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Normalize a single judge's verdict into {'part1': ..., 'part2': ..., 'part3': ..., 'part4': ...}."""
    expected_parts = [s["part"] for s in specs]

    if isinstance(payload, list):
        by_part: dict[str, dict[str, Any]] = {}
        for elem in payload:
            if not isinstance(elem, dict) or "part" not in elem:
                raise ValueError("verdict list elements must be objects containing 'part'")
            by_part[str(elem["part"])] = elem
        if set(by_part) == set(expected_parts):
            return {p: by_part[p] for p in expected_parts}
        raise ValueError(f"verdict list parts {sorted(by_part)} do not match expected {expected_parts}")

    if not isinstance(payload, dict):
        raise ValueError("single-judge verdict payload must be a JSON object or list of part objects")

    if isinstance(payload.get("parts"), dict) and set(expected_parts) <= set(payload["parts"]):
        return {p: payload["parts"][p] for p in expected_parts}

    if set(expected_parts) <= set(payload):
        return {p: payload[p] for p in expected_parts}

    if isinstance(payload.get("items"), dict):
        # Merged flat verdict across all 4 parts -> split deterministically using specs.json.
        items_all = payload["items"]
        gates_all = payload.get("gates") or {}
        deductions_all = payload.get("deductions")
        basis_record = payload.get("basis_record")
        split: dict[str, dict[str, Any]] = {}
        for spec in specs:
            part_obj: dict[str, Any] = {
                "part": spec["part"],
                "items": {iid: items_all[iid] for iid in spec["items"] if iid in items_all},
            }
            if spec.get("gates"):
                part_obj["gates"] = {g: gates_all[g] for g in spec["gates"] if g in gates_all}
            if spec.get("deductions"):
                part_obj["deductions"] = deductions_all if isinstance(deductions_all, list) else []
            if spec.get("basis_record") and basis_record is not None:
                part_obj["basis_record"] = basis_record
            split[spec["part"]] = part_obj
        return split

    raise ValueError(
        "unrecognized verdict JSON shape (expected {'part1'.. 'part4'}, {'parts': ...}, "
        "list of 4 part objects, merged {'items': ...}, or multi-judge {'verdicts': ...})"
    )


def _normalize_judges_payload(raw_obj: Any, specs: list[dict[str, Any]]) -> list[tuple[str, dict[str, dict[str, Any]]]]:
    """Normalize single-judge or multi-judge payload into [(judge_label, {'part1': ..., ...}), ...]."""
    expected_parts = {s["part"] for s in specs}

    if isinstance(raw_obj, dict) and isinstance(raw_obj.get("verdicts"), (dict, list)):
        vs = raw_obj["verdicts"]
        if isinstance(vs, dict):
            return [(str(k), _split_single_judge_payload(v, specs)) for k, v in vs.items()]
        raw_obj = vs

    if isinstance(raw_obj, list):
        if raw_obj and all(isinstance(x, dict) and str(x.get("part")) in expected_parts for x in raw_obj):
            return [("judge_1", _split_single_judge_payload(raw_obj, specs))]
        out: list[tuple[str, dict[str, dict[str, Any]]]] = []
        for idx, item in enumerate(raw_obj, 1):
            if not isinstance(item, dict):
                raise ValueError(f"multi-judge list element #{idx} must be a JSON object")
            lbl = str(item.get("judge") or item.get("judge_id") or f"judge_{idx}")
            inner = item.get("verdict") if "verdict" in item else item
            out.append((lbl, _split_single_judge_payload(inner, specs)))
        return out

    if isinstance(raw_obj, dict):
        lbl = str(raw_obj.get("judge") or raw_obj.get("judge_id") or "judge_1")
        return [(lbl, _split_single_judge_payload(raw_obj, specs))]

    raise ValueError("pre-computed verdict must be a JSON object or array")


def _load_verdict_dir(vdir: Path, specs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    parts: dict[str, dict[str, Any]] = {}
    for spec in specs:
        p = vdir / f"{spec['part']}.json"
        if not p.is_file():
            raise FileNotFoundError(f"missing {p.name} in verdict directory {vdir}")
        parts[spec["part"]] = json.loads(p.read_text(encoding="utf-8"))
    return parts


def load_precomputed_verdicts(specs: list[dict[str, Any]]) -> list[tuple[str, dict[str, dict[str, Any]]]] | None:
    """Load trusted pre-computed verdicts from JUDGE_VERDICT_DIR, RUBRIC_JUDGE_RESULT, or JUDGE_VERDICT_FILE."""
    vdir_env = (os.environ.get("JUDGE_VERDICT_DIR") or "").strip()
    if vdir_env:
        vdir = Path(vdir_env)
        if not vdir.is_dir():
            fail(f"JUDGE_VERDICT_DIR not found or not a directory: {vdir}")
        try:
            return [("judge_1", _load_verdict_dir(vdir, specs))]
        except Exception as exc:  # noqa: BLE001
            fail(f"failed to load JUDGE_VERDICT_DIR ({vdir}): {exc}")

    raw_env = (os.environ.get("RUBRIC_JUDGE_RESULT") or "").strip()
    if raw_env:
        try:
            maybe_path = Path(raw_env)
            if not raw_env.startswith(("{", "[")):
                if maybe_path.is_dir():
                    return [("judge_1", _load_verdict_dir(maybe_path, specs))]
                if maybe_path.is_file():
                    raw_obj = json.loads(maybe_path.read_text(encoding="utf-8"))
                    return _normalize_judges_payload(raw_obj, specs)
            raw_obj = json.loads(raw_env)
            return _normalize_judges_payload(raw_obj, specs)
        except Exception as exc:  # noqa: BLE001
            fail(f"invalid RUBRIC_JUDGE_RESULT: {exc}")

    vfile_env = (os.environ.get("JUDGE_VERDICT_FILE") or "").strip()
    if vfile_env:
        vfile = Path(vfile_env)
        if not vfile.is_file():
            fail(f"JUDGE_VERDICT_FILE not found: {vfile}")
        try:
            raw_obj = json.loads(vfile.read_text(encoding="utf-8"))
            return _normalize_judges_payload(raw_obj, specs)
        except Exception as exc:  # noqa: BLE001
            fail(f"invalid JUDGE_VERDICT_FILE ({vfile}): {exc}")

    return None


def _render_judge_cmd(template: str, *, pfile: Path, work_dir: Path, output_file: Path, part: str) -> str:
    """Substitute known JUDGE_CMD placeholders without failing on unrelated shell/Python braces."""
    replacements = {
        "{prompt_file}": shlex.quote(str(pfile)),
        "{workdir}": shlex.quote(str(work_dir)),
        "{output_file}": shlex.quote(str(output_file)),
        "{part}": shlex.quote(part),
        "{model}": shlex.quote(MODEL),
        "{effort}": shlex.quote(EFFORT),
    }
    cmd = template
    for key, val in replacements.items():
        if key in cmd:
            cmd = cmd.replace(key, val)
    return cmd


def judge_call(prompt: str, part: str, attempt: int, out: Path, grader: Path) -> dict[str, Any]:
    pfile = out / "judge_calls" / f"{part}_attempt{attempt}.md"
    pfile.parent.mkdir(parents=True, exist_ok=True)
    pfile.write_text(prompt, encoding="utf-8")
    work_dir = out / "judge_work"
    work_dir.mkdir(parents=True, exist_ok=True)
    output_file = work_dir / f"{part}.json"

    cmd = _render_judge_cmd(
        JUDGE_CMD,
        pfile=pfile,
        work_dir=work_dir,
        output_file=output_file,
        part=part,
    )
    env = dict(os.environ)
    env.update(
        JUDGE_PROMPT_FILE=str(pfile),
        VERDICT_FILE=str(output_file),
        JUDGE_PART=part,
        JUDGE_WORKDIR=str(work_dir),
        SUBMISSION_DIR=str(SUB.resolve()),
        VIEWS_DIR=str((out / "submission_views").resolve()),
        GRADER_DIR=str(grader.resolve()),
        INPUT_DIR=str(INPUT.resolve()),
    )
    started = time.time()
    err = None
    with (pfile.parent / f"{part}_attempt{attempt}.log").open("w", encoding="utf-8") as fh:
        try:
            proc = subprocess.run(
                cmd,
                shell=True,
                input=prompt,
                text=True,
                stdout=fh,
                stderr=subprocess.STDOUT,
                timeout=TIMEOUT,
                cwd=work_dir,
                env=env,
            )
            if proc.returncode:
                err = f"judge command exited {proc.returncode}"
        except subprocess.TimeoutExpired:
            err = f"judge command timed out after {TIMEOUT} s"
    return {"attempt": attempt, "agent_error": err, "seconds": round(time.time() - started, 1)}


def run_aggregate_for_parts(
    grader: Path,
    out: Path,
    specs: list[dict[str, Any]],
    rg: Any,
    parts_map: dict[str, dict[str, Any]],
    verdicts_dir: Path,
    score_out_path: Path,
) -> dict[str, Any]:
    """Validate 4 part verdicts, run aggregate.py, and return parsed score dict."""
    verdicts_dir.mkdir(parents=True, exist_ok=True)
    norm_dir = verdicts_dir.parent / (verdicts_dir.name + "_normalized")
    norm_dir.mkdir(parents=True, exist_ok=True)
    problems_by_part: dict[str, list[str]] = {}
    for spec in specs:
        part = spec["part"]
        raw_path = verdicts_dir / f"{part}.json"
        write_json(raw_path, parts_map[part])
        data, problems, _ = rg.check_part(raw_path, spec)
        if problems:
            problems_by_part[part] = problems[:20]
        else:
            write_json(norm_dir / f"{part}.json", data)
    if problems_by_part:
        fail("verdict validation failed: " + json.dumps(problems_by_part, ensure_ascii=False))

    cmd = [
        sys.executable,
        str(grader / "scripts" / "aggregate.py"),
        "--script",
        str(out / "script" / "script_part.json"),
        "--verdicts",
        str(norm_dir),
        "--out",
        str(score_out_path),
        "--rubric",
        str(grader / "rubric" / "rubric.json"),
    ]
    proc = subprocess.run(cmd, cwd=grader, capture_output=True, text=True)
    if proc.returncode != 0 or not score_out_path.is_file():
        fail("aggregation failed: " + (proc.stdout + proc.stderr)[-2000:])
    score = json.loads(score_out_path.read_text(encoding="utf-8"))
    if score.get("parts_found") != ["part1", "part2", "part3", "part4"] or score.get("missing_judge_checkpoints"):
        fail("incomplete aggregated score: " + json.dumps({k: score.get(k) for k in ("parts_found", "missing_judge_checkpoints")}))
    return score


def main() -> None:
    if not SUB.is_dir():
        fail(f"submission directory {SUB} not found")
    if WORK.exists():
        fail(f"{WORK} already exists")

    grader = WORK / "grader"
    shutil.copytree(GRADER_SRC, grader)
    (grader / "input").symlink_to(INPUT.resolve(), target_is_directory=True)
    out = WORK / "out"

    log(f"step 1: offline deterministic script checks, views, and judge prompts (submission {SUB})")
    proc = subprocess.run([sys.executable, str(grader / "run_grading.py"), "--submission", str(SUB), "--out", str(out)])
    if proc.returncode or not (out / "judge_prompts" / "specs.json").exists():
        fail("run_grading.py step 1 failed")

    spec_ = importlib.util.spec_from_file_location("run_grading", grader / "run_grading.py")
    rg = importlib.util.module_from_spec(spec_)
    assert spec_ and spec_.loader
    spec_.loader.exec_module(rg)
    specs, work_prompt_dir = rg.load_specs(out)

    script_part = json.loads((out / "script" / "script_part.json").read_text(encoding="utf-8"))
    artifact_valid, invalid_reasons = check_artifact_validity(script_part, out / "submission_views" / "_views_index.json")
    script_gates = script_part.get("gate_status_script") or {}
    script_gates_failed = sorted(g for g, st in script_gates.items() if st == "FAIL")

    # Mode 2: Pre-computed trusted verdicts (recommended offline path)
    judges_payload = load_precomputed_verdicts(specs)

    # Mode 3: Optional user-supplied JUDGE_CMD (with SHA-256 tamper checks)
    if judges_payload is None and JUDGE_CMD:
        protected_roots = {
            "grader": grader,
            "script_out": out / "script",
            "submission": SUB,
            "submission_views": out / "submission_views",
        }
        before_hashes = {k: snapshot_tree(p) for k, p in protected_roots.items()}

        audit: dict[str, Any] = {}
        ok = True
        collected: dict[str, dict[str, Any]] = {}
        for spec in specs:
            part = spec["part"]
            base_prompt = (out / "judge_prompts" / f"{part}.md").read_text(encoding="utf-8")
            prompt, attempts = base_prompt, []
            target = out / "judge_work" / f"{part}.json"
            for attempt in (1, 2):
                if target.exists():
                    target.unlink()
                log(f"step 2: {part} attempt {attempt} (user JUDGE_CMD)")
                rec = judge_call(prompt, part, attempt, out, grader)
                if target.exists():
                    parsed, problems, _ = rg.check_part(target, spec)
                else:
                    parsed, problems = None, ["no output file"]
                rec["problems"] = problems[:20]
                attempts.append(rec)
                log(f"  {part} attempt {attempt}: {'valid' if not problems else problems[:3]}")
                if not problems and parsed is not None:
                    collected[part] = parsed
                    break
                prompt = base_prompt + rg.retry_text(spec, problems, work_prompt_dir)
            audit[part] = attempts
            write_json(out / "judge_audit.json", audit)
            if attempts[-1]["problems"]:
                ok = False
                break

        tamper_diffs = verify_snapshots(before_hashes, protected_roots)
        if tamper_diffs:
            shutil.copytree(out, LOGS / "grading", dirs_exist_ok=True, ignore=shutil.ignore_patterns("submission_views"))
            fail("integrity check failed: protected grading files modified during JUDGE_CMD: " + "; ".join(tamper_diffs))
        if not ok:
            shutil.copytree(out, LOGS / "grading", dirs_exist_ok=True, ignore=shutil.ignore_patterns("submission_views"))
            fail("a judge part is still invalid after two calls; see grading/judge_audit.json")
        judges_payload = [("judge_1", collected)]

    # Mode 4: Default offline deterministic pre-audit (no verdict / no JUDGE_CMD)
    if judges_payload is None:
        LOGS.mkdir(parents=True, exist_ok=True)
        shutil.copytree(out, LOGS / "grading", dirs_exist_ok=True)
        verification = {
            "artifact_valid": artifact_valid,
            "rubric_scored": False,
            "reasons": invalid_reasons,
            "script_checkpoints": rg.jp.map_script_checkpoints(script_part["script_checkpoints"]),
            "gate_status_script": script_gates,
            "script_gates_failed": script_gates_failed,
            "judge_prompts_dir": str(LOGS / "grading" / "judge_prompts"),
            "submission_views_dir": str(LOGS / "grading" / "submission_views"),
            "script_part_file": str(LOGS / "grading" / "script" / "script_part.json"),
            "note": (
                "Offline deterministic pre-audit completed without an LLM judge. "
                "Run the 4 prompts under grading/judge_prompts/ externally and supply "
                "RUBRIC_JUDGE_RESULT, JUDGE_VERDICT_FILE, or JUDGE_VERDICT_DIR to compute the full rubric score."
            ),
        }
        write_json(LOGS / "verification.json", verification)
        if REQUIRE_JUDGE and artifact_valid:
            (LOGS / "reward.json").unlink(missing_ok=True)
            (LOGS / "reward.txt").unlink(missing_ok=True)
            err = (
                "REQUIRE_JUDGE=1 and deliverables are structurally valid, but no pre-computed verdicts "
                "(RUBRIC_JUDGE_RESULT / JUDGE_VERDICT_FILE / JUDGE_VERDICT_DIR) or JUDGE_CMD were supplied."
            )
            verification["judge_error"] = err
            write_json(LOGS / "verification.json", verification)
            fail(err)
        # Harbor 1.4 requires strictly numeric values in reward.json; hold reward=0.0 (fail-closed)
        # so unjudged or missing/broken submissions (e.g., nop) never score positively.
        reward_offline = {
            "reward": 0.0,
            "artifact_valid": int(artifact_valid),
            "rubric_scored": 0,
            "script_gates_failed_count": len(script_gates_failed),
        }
        write_json(LOGS / "reward.json", reward_offline)
        (LOGS / "reward.txt").write_text("0.000000\n", encoding="utf-8")
        log("offline pre-audit complete: " + json.dumps(reward_offline))
        return

    # Step 3: Aggregate single-judge or multi-judge verdicts
    log(f"step 3: aggregate ({len(judges_payload)} judge(s))")
    LOGS.mkdir(parents=True, exist_ok=True)

    if len(judges_payload) == 1:
        label, parts_map = judges_payload[0]
        score = run_aggregate_for_parts(grader, out, specs, rg, parts_map, out / "verdicts", out / "score.json")
        gates_failed = list(score.get("gate_fail") or [])
        reward: dict[str, int | float] = {
            "artifact_valid": int(artifact_valid),
            "rubric_scored": 1,
            "reward": round(score["total"] / 100.0, 6),
            "total": score["total"],
            "raw_total": score["raw_total"],
            "max_raw": score["max_raw"],
            "total_if_gates_ignored": score.get("total_if_gates_ignored", score["total"]),
            "raw_total_if_gates_ignored": score.get("raw_total_if_gates_ignored", score["raw_total"]),
            "gate_pass": int(len(gates_failed) == 0),
            "gates_failed_count": len(gates_failed),
        }
        reward.update({
            k: v for k, v in score["by_dimension"].items()
            if isinstance(v, (int, float)) and not isinstance(v, bool)
        })
        write_json(LOGS / "verification.json", {
            "artifact_valid": artifact_valid,
            "rubric_scored": True,
            "judge_count": 1,
            "judges": [label],
            "reasons": invalid_reasons,
            "gate_fail": gates_failed,
            "total": score["total"],
            "total_if_gates_ignored": score.get("total_if_gates_ignored", score["total"]),
        })
    else:
        per_judge_scores: dict[str, dict[str, Any]] = {}
        for idx, (label, parts_map) in enumerate(judges_payload, 1):
            safe_lbl = f"judge_{idx}_" + "".join(c if c.isalnum() or c in "._-" else "_" for c in label)
            jroot = out / "judges" / safe_lbl
            per_judge_scores[label] = run_aggregate_for_parts(
                grader, out, specs, rg, parts_map, jroot / "verdicts", jroot / "score.json"
            )
        n_judges = len(per_judge_scores)
        mean_total = round(sum(s["total"] for s in per_judge_scores.values()) / n_judges, 2)
        mean_raw = round(sum(s["raw_total"] for s in per_judge_scores.values()) / n_judges, 2)
        mean_nogate = round(sum(s.get("total_if_gates_ignored", s["total"]) for s in per_judge_scores.values()) / n_judges, 2)
        mean_raw_nogate = round(sum(s.get("raw_total_if_gates_ignored", s["raw_total"]) for s in per_judge_scores.values()) / n_judges, 2)
        judges_gate_passed = sum(1 for s in per_judge_scores.values() if not (s.get("gate_fail") or []))
        any_failed_gates = sorted({g for s in per_judge_scores.values() for g in (s.get("gate_fail") or [])})
        max_raw = next(iter(per_judge_scores.values()))["max_raw"]

        multi_summary = {
            "gating_aggregation": "per_judge",
            "judge_count": n_judges,
            "judges_gate_passed": judges_gate_passed,
            "judges_gate_failed": n_judges - judges_gate_passed,
            "total": mean_total,
            "raw_total": mean_raw,
            "max_raw": max_raw,
            "total_if_gates_ignored": mean_nogate,
            "raw_total_if_gates_ignored": mean_raw_nogate,
            "gate_fail_any": any_failed_gates,
            "per_judge": per_judge_scores,
        }
        write_json(out / "score.json", multi_summary)
        reward = {
            "artifact_valid": int(artifact_valid),
            "rubric_scored": 1,
            "judge_count": n_judges,
            "reward": round(mean_total / 100.0, 6),
            "total": mean_total,
            "raw_total": mean_raw,
            "max_raw": max_raw,
            "total_if_gates_ignored": mean_nogate,
            "raw_total_if_gates_ignored": mean_raw_nogate,
            "gate_pass": int(judges_gate_passed == n_judges),
            "gate_pass_rate": round(judges_gate_passed / n_judges, 6),
            "gates_failed_count": len(any_failed_gates),
        }
        write_json(LOGS / "verification.json", {
            "artifact_valid": artifact_valid,
            "rubric_scored": True,
            "gating_aggregation": "per_judge",
            "judge_count": n_judges,
            "judges": list(per_judge_scores),
            "judges_gate_passed": judges_gate_passed,
            "judges_gate_failed": n_judges - judges_gate_passed,
            "reasons": invalid_reasons,
            "gate_fail_any": any_failed_gates,
            "total": mean_total,
            "total_if_gates_ignored": mean_nogate,
        })

    shutil.copytree(out, LOGS / "grading", dirs_exist_ok=True, ignore=shutil.ignore_patterns("submission_views"))
    write_json(LOGS / "reward.json", reward)
    (LOGS / "reward.txt").write_text(f"{reward['reward']:.6f}\n", encoding="utf-8")
    log("reward: " + json.dumps(reward))


if __name__ == "__main__":
    main()
