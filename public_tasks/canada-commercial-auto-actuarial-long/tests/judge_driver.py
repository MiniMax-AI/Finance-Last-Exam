#!/usr/bin/env python3
"""Harbor verifier driver: deterministic checks -> four agentic judge parts -> aggregation -> /logs/verifier/reward.json.

It wraps grader/run_grading.py (the same grading chain as the stand-alone package):
  1. copy grader/ to a scratch directory and link grader/input -> the supplied inputs (/input);
  2. run_grading.py --submission /output --out <work>/out   (script checkpoints, gates, readable views, judge prompts);
  3. for part1..part4: run the judge with the part prompt; the judge writes <work>/out/judge_work/partN.json;
     an invalid or missing file gets exactly one more call with the validation problems appended (as in the reference runs);
  4. copy the four verdicts to <work>/out/verdicts and run run_grading.py --aggregate (score.json, total on a 0-100 scale = raw / 182 x 100);
  5. write reward.json: {"reward": total/100, "total": total (0-100), "raw_total": .., "max_raw": 182, "A": .., ..} (sections in raw points).
If any part is still invalid after its second call, no reward is written and the script exits non-zero
(the trial is reported as a verifier failure instead of a partial score).

Environment variables
  SUBMISSION_DIR          deliverables directory              (default /output)
  INPUT_DIR               supplied input files                (default /input)
  GRADER_DIR              grading package                     (default: grader/ next to this file)
  WORK_DIR                scratch directory, must not exist   (default /tmp/grading)
  REWARD_DIR              Harbor verifier log directory       (default /logs/verifier)
  JUDGE_MODEL             default judge model                 (default gpt-6.1)
  JUDGE_REASONING_EFFORT  default judge reasoning effort      (default xhigh)
  JUDGE_TIMEOUT_SEC       timeout per judge call              (default 10800)
  OPENAI_API_KEY / CODEX_AUTH_JSON   credentials for the default Codex CLI judge
  JUDGE_COMMAND           optional shell command replacing the default judge. Placeholders: {prompt_file}, {workdir},
                          {output_file}, {part}, {model}, {effort}. The prompt is also given on stdin. The command must
                          let the judge read the grading directory and run python, and must make it write {output_file}.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUB = Path(os.environ.get("SUBMISSION_DIR") or "/output")
INPUT = Path(os.environ.get("INPUT_DIR") or "/input")
GRADER_SRC = Path(os.environ.get("GRADER_DIR") or HERE / "grader")
WORK = Path(os.environ.get("WORK_DIR") or "/tmp/grading")
LOGS = Path(os.environ.get("REWARD_DIR") or "/logs/verifier")
MODEL = os.environ.get("JUDGE_MODEL") or "gpt-6.1"
EFFORT = os.environ.get("JUDGE_REASONING_EFFORT") or "xhigh"
TIMEOUT = int(os.environ.get("JUDGE_TIMEOUT_SEC") or 10800)
JUDGE_COMMAND = (os.environ.get("JUDGE_COMMAND") or "").strip()


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def fail(msg: str) -> None:
    log("FAILED: " + msg)
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / "grading_failed.txt").write_text(msg + "\n", encoding="utf-8")
    sys.exit(1)


def setup_codex() -> None:
    """Credentials for the default judge. An existing ~/.codex/auth.json is kept."""
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    auth = home / "auth.json"
    if auth.exists():
        return
    home.mkdir(parents=True, exist_ok=True)
    if os.environ.get("CODEX_AUTH_JSON"):
        auth.write_text(os.environ["CODEX_AUTH_JSON"], encoding="utf-8")
        auth.chmod(0o600)
    elif os.environ.get("OPENAI_API_KEY"):
        subprocess.run(["codex", "login", "--with-api-key"], input=os.environ["OPENAI_API_KEY"], text=True,
                       check=True, capture_output=True)
    else:
        fail("no judge credentials: set OPENAI_API_KEY or CODEX_AUTH_JSON (or JUDGE_COMMAND)")


def judge_call(prompt: str, part: str, attempt: int, out: Path) -> dict:
    pfile = out / "judge_calls" / f"{part}_attempt{attempt}.md"
    pfile.parent.mkdir(exist_ok=True)
    pfile.write_text(prompt, encoding="utf-8")
    output_file = out / "judge_work" / f"{part}.json"
    if JUDGE_COMMAND:
        cmd = JUDGE_COMMAND.format(prompt_file=shlex.quote(str(pfile)), workdir=shlex.quote(str(out)),
                                   output_file=shlex.quote(str(output_file)), part=part, model=MODEL, effort=EFFORT)
        argv, shell = cmd, True
    else:
        argv = ["codex", "exec", "--model", MODEL, "-c", f'model_reasoning_effort="{EFFORT}"',
                "--dangerously-bypass-approvals-and-sandbox", "--skip-git-repo-check", "--ephemeral",
                "-C", str(out), "-"]
        shell = False
    started = time.time()
    err = None
    with (pfile.parent / f"{part}_attempt{attempt}.log").open("w", encoding="utf-8") as fh:
        try:
            proc = subprocess.run(argv, shell=shell, input=prompt, text=True, stdout=fh, stderr=subprocess.STDOUT,
                                  timeout=TIMEOUT, cwd=out)
            if proc.returncode:
                err = f"judge exited {proc.returncode}"
        except subprocess.TimeoutExpired:
            err = f"judge timed out after {TIMEOUT} s"
    return {"attempt": attempt, "agent_error": err, "seconds": round(time.time() - started, 1)}


def main() -> None:
    if not SUB.is_dir():
        fail(f"submission directory {SUB} not found")
    if WORK.exists():
        fail(f"{WORK} already exists")
    grader = WORK / "grader"
    shutil.copytree(GRADER_SRC, grader)
    (grader / "input").symlink_to(INPUT.resolve(), target_is_directory=True)
    out = WORK / "out"

    log(f"step 1: script part and judge prompts (submission {SUB})")
    proc = subprocess.run([sys.executable, str(grader / "run_grading.py"), "--submission", str(SUB), "--out", str(out)])
    if proc.returncode or not (out / "judge_prompts" / "specs.json").exists():
        fail("run_grading.py step 1 failed")

    spec_ = importlib.util.spec_from_file_location("run_grading", grader / "run_grading.py")
    rg = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(rg)
    specs, work = rg.load_specs(out)

    if not JUDGE_COMMAND:
        setup_codex()
    audit, ok = {}, True
    for spec in specs:
        part = spec["part"]
        base = (out / "judge_prompts" / f"{part}.md").read_text(encoding="utf-8")
        prompt, attempts = base, []
        target = out / "judge_work" / f"{part}.json"
        for attempt in (1, 2):
            if target.exists():
                target.unlink()
            log(f"step 2: {part} attempt {attempt} ({MODEL if not JUDGE_COMMAND else 'JUDGE_COMMAND'})")
            rec = judge_call(prompt, part, attempt, out)
            if target.exists():
                _, problems, _ = rg.check_part(target, spec)
            else:
                problems = ["no output file"]
            rec["problems"] = problems[:20]
            attempts.append(rec)
            log(f"  {part} attempt {attempt}: {'valid' if not problems else problems[:3]}")
            if not problems:
                break
            prompt = base + rg.retry_text(spec, problems, work)
        audit[part] = attempts
        (out / "judge_audit.json").write_text(json.dumps(audit, indent=1), encoding="utf-8")
        if attempts[-1]["problems"]:
            ok = False
            break
    if not ok:
        shutil.copytree(out, LOGS / "grading", dirs_exist_ok=True, ignore=shutil.ignore_patterns("submission_views"))
        fail("a judge part is still invalid after two calls; see grading/judge_audit.json")

    (out / "verdicts").mkdir()
    for spec in specs:
        shutil.copy2(out / "judge_work" / f"{spec['part']}.json", out / "verdicts" / f"{spec['part']}.json")
    log("step 3: aggregate")
    proc = subprocess.run([sys.executable, str(grader / "run_grading.py"), "--out", str(out), "--aggregate"])
    if proc.returncode or not (out / "score.json").exists():
        fail("aggregation failed")
    score = json.loads((out / "score.json").read_text(encoding="utf-8"))
    gates_failed = list(score.get("gate_fail") or [])
    # Harbor 1.4 requires strictly numeric (int/float) values in reward.json;
    # the full `gate_fail` list is preserved in /logs/verifier/grading/score.json.
    reward = {
        "reward": round(score["total"] / 100, 6),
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
    LOGS.mkdir(parents=True, exist_ok=True)
    shutil.copytree(out, LOGS / "grading", dirs_exist_ok=True, ignore=shutil.ignore_patterns("submission_views"))
    (LOGS / "reward.json").write_text(json.dumps(reward, indent=1) + "\n", encoding="utf-8")
    (LOGS / "reward.txt").write_text(f"{reward['reward']:.6f}\n", encoding="utf-8")
    log("reward: " + json.dumps(reward) + (f" | gates_failed={gates_failed}" if gates_failed else ""))


if __name__ == "__main__":
    main()
