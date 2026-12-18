# Finance Last Exam — Public Harbor 1.4 Tasks (`public_tasks`)

This directory bundles **5 open-source scenarios × 2 prompt variants (`short` / `long`) = 10 standalone [Harbor](https://docs.harborframework.com/tasks/overview) (`schema_version = "1.4"`) task folders** spanning four Finance Last Exam verticals: **PE & Fundamental Research**, **Strategy Consulting & CDD**, **Asset Management & Risk**, and **Insurance & Actuarial**.

Every task folder is self-contained and includes its own `task.toml`, `environment/Dockerfile`, offline data room, `instruction.md` (or multi-step `steps/`), atomic rubric with embedded hard red-line gates (`per_judge` protocol), and `tests/` verifier.

## Task Catalog (10 Harbor Folders)

| # | Folder | Vertical | Variant | Lang | Steps | Workspace Files | Rubric & Hard Red-Line Gates | Oracle Ref | Size |
| --- | --- | --- | --- | --- | --- | ---: | --- | :---: | ---: |
| 1 | `canada-commercial-auto-actuarial-short/` | Insurance & Actuarial | `short` | `en` | 1 | 21 | 40 items / 96 checkpoints (182 raw pts); **6 gates**: `G1–G6` | No | 232.5 MB |
| 2 | `canada-commercial-auto-actuarial-long/` | Insurance & Actuarial | `long` | `en` | 1 | 21 | 40 items / 96 checkpoints (182 raw pts); **6 gates**: `G1–G6` | No | 232.5 MB |
| 3 | `cn-redemption-shock-short/` | Asset Management & Risk | `short` *(Brief)* | `en/zh` | 1 | 35 | 21 items; **2 gates**: `R02`, `R06a` | No | 0.4 MB |
| 4 | `cn-redemption-shock-long/` | Asset Management & Risk | `long` *(Detailed)* | `en/zh` | 1 | 35 | 21 items; **3 gates**: `R05b`, `R09b`, `R14` | No | 0.4 MB |
| 5 | `maotai-valuation-short/` | PE & Fundamental Research | `short` | `zh-CN` | 2 (`q1→q2`) | 212 | 77 items (Q1 53 / 127 pts; Q2 24 / 70 pts); **6 gates**: `Q1-01..03`, `Q2-01..03` | No | 267.3 MB |
| 6 | `maotai-valuation-long/` | PE & Fundamental Research | `long` | `zh-CN` | 2 (`q1→q2`) | 212 | 77 items (Q1 53 / 127 pts; Q2 24 / 70 pts); **6 gates**: `Q1-01..03`, `Q2-01..03` | No | 267.3 MB |
| 7 | `samsonite-china-survey-short/` | Strategy Consulting & CDD | `short` | `zh-CN` | 1 | 4 | 76 items (268 pts); **6 gates**: `M1–M6` | Yes | 0.3 MB |
| 8 | `samsonite-china-survey-long/` | Strategy Consulting & CDD | `long` | `zh-CN` | 1 | 4 | 76 items (268 pts); **6 gates**: `M1–M6` | Yes | 0.3 MB |
| 9 | `us-megacap-earnings-short/` | Asset Management & Risk | `short` *(Brief)* | `en/zh` | 1 | 72 | 43 items; **3 gates**: `G03`, `S01a`, `S16` | No | 35.2 MB |
| 10 | `us-megacap-earnings-long/` | Asset Management & Risk | `long` *(Detailed)* | `en/zh` | 1 | 72 | 43 items; **3 gates**: `G03`, `S01a`, `S16` | No | 35.2 MB |

Total uncompressed size: **~1.07 GB** (see [`dataset_manifest.json`](./dataset_manifest.json) for machine-readable metadata).

### Source Folder Mapping

- `canada-commercial-auto-actuarial-{short,long}` ← `Actuarial_canada_commercial_auto_{short,long}`
- `cn-redemption-shock-{short,long}` ← `cn-redemption-shock-{brief,detailed}`
- `us-megacap-earnings-{short,long}` ← `us-megacap-earnings-{brief,detailed}`
- `maotai-valuation-{short,long}` ← `maotai-valuation-{short,long}`
- `samsonite-china-survey-{short,long}` ← `samsonite-china-survey-{short,long}` (`v1.0`)

## Repository Layout

```text
public_tasks/
├── README.md
├── dataset_manifest.json
├── canada-commercial-auto-actuarial-short/
├── canada-commercial-auto-actuarial-long/
├── cn-redemption-shock-short/
├── cn-redemption-shock-long/
├── maotai-valuation-short/
├── maotai-valuation-long/
├── samsonite-china-survey-short/
├── samsonite-china-survey-long/
├── us-megacap-earnings-short/
└── us-megacap-earnings-long/
```

## Quickstart (`harbor >= 0.25.0`)

```bash
# Static schema & lint check
harbor lint ./public_tasks/<task-folder>

# Single-step tasks (e.g. cn-redemption-shock, us-megacap-earnings, canada-commercial-auto-actuarial)
harbor run --path ./public_tasks/cn-redemption-shock-short --agent claude-code --model <model-id>

# Consulting task with built-in oracle reference & offline deterministic pre-audit
harbor run --path ./public_tasks/samsonite-china-survey-short --env docker --agent nop --yes
harbor run --path ./public_tasks/samsonite-china-survey-short --env docker --agent oracle --yes

# Multi-step task (maotai-valuation): requires --resume-trajectory for q1 -> q2 session continuity
harbor run \
  --path ./public_tasks/maotai-valuation-short \
  --agent claude-code \
  --model <model-id> \
  --resume-trajectory
```

### Per-Vertical Verifier Interfaces

- **`canada-commercial-auto-actuarial-*`**: Separate offline verifier (`network_mode = "no-network"`, `tests/test.sh` → `judge_driver.py`) runs deterministic gate/triangle checks (`G1–G6` + 4 scripted checkpoints), materializes untrusted-data-framed views (`submission_views/sheet_*.csv`, `deck_slides.md`, `committee_memo.md`) and 4 hardened judge prompts (`judge_prompts/part1..4.md`), holds fail-closed `reward = 0.0` (`rubric_scored = 0`) when no judge is supplied, and supports pre-computed single/multi-judge verdicts (`RUBRIC_JUDGE_RESULT` / `JUDGE_VERDICT_FILE` (and `JUDGE_VERDICT_DIR` where supported)), opt-in `JUDGE_CMD` (with SHA-256 tamper verification over `grader/`, `script/`, `submission/`, and `submission_views/`), and `REQUIRE_JUDGE=1` (exits non-zero without writing `reward.json` when valid deliverables lack a judge; invalid/`nop` submissions exit `0` with `reward = 0.0`). Requires **16 GiB RAM** in `[environment]`.
- **`cn-redemption-shock-*` & `us-megacap-earnings-*`**: Separate offline verifier image (`tests/Dockerfile`, `tests/test.sh` → `tests/verify.py`) uses `rubric_full.json` as the single source of truth for both scorer and judge (falling back cleanly to `rubric_v4.json`/`rubric.json` only if absent) and performs fail-closed structural deliverable validation: symlink-safe paths, OOXML/PDF integrity, non-placeholder content density (requiring `>= 80` non-whitespace chars or substantial embedded media — blocking tiny 1×1 PNG placeholders), all-sibling validation per artifact group (enforcing structural integrity and zero recalculated Excel formula errors on every sibling while requiring live-formula/content-density fulfillment on at least one primary deliverable per group, so valid auxiliary data-only workbooks or vector charts do not trigger false negatives), `.xlsx`-only workbook contract (for `us-megacap-earnings-*`, macro-free OOXML workbooks only), and **fail-closed** headless LibreOffice recalculation via `tests/recalc_xlsx.py` (cached `<v>` stripping, `OOXMLRecalcMode=0`/`ODFRecalcMode=0`, bounded cumulative archive read budgets, O(populated cells) sparse-grid scanning, and hard failure when `require_formula=true` and `soffice` is unavailable). Whenever `artifact_valid == 1` — **including on default offline unjudged runs** — `verify.py` exports `judge_prep/` (`pre_audit_report.json`, `verdict_skeleton.json`, anti-injection-hardened `judge_prompt.md`, and sanitized `submission_views/` populated with LibreOffice-recalculated workbook values and framed in per-run cryptographic `UNTRUSTED_SUBMISSION_<nonce>` delimiters with bidi/zero-width/Unicode-tag characters, NUL bytes, HTML comments, untrusted filenames, and spoofed delimiter tokens stripped/neutralized). Holds fail-closed `reward = 0.0` (`rubric_scored = 0`) when no judge is supplied, and supports three judge input modes in strict priority order (CLI flags override env vars): `RUBRIC_JUDGE_RESULT` (`--judge-result`, strict `artifacts_sha256` verification) > `JUDGE_VERDICT_FILE` (`--judge-verdict-file`, strict `artifacts_sha256` verification) > opt-in `JUDGE_CMD` (`--judge-cmd`, executed only when `artifact_valid == 1`, exporting `SUBMISSION_VIEWS_DIR` alongside `TESTS_DIR`/`PREP_DIR`/`SUBMISSION_DIR`/etc., with pre/post SHA-256 tamper verification across `SUBMISSION_DIR`, `TESTS_DIR`, and `PREP_DIR` (`judge_prep/`) and auditable `artifacts_sha256_backfilled: true` if omitted on a live run), plus `REQUIRE_JUDGE=1` (unlinks `reward.json`, records `judge_error`, and exits non-zero when valid deliverables lack a judge; invalid/`nop` submissions exit `0` with `reward = 0.0`).
- **`maotai-valuation-*`**: Separate offline verifier (`network_mode = "no-network"`) with two sequential steps (`steps/q1`, `steps/q2`) scored independently (`0–100` each) via `tests/grading_runtime/verifier_main.py`. Assembles read-only, untrusted-data-framed judge packages with LibreOffice recalculation self-check, exports `judge_prep/` for offline external judging by default (fail-closed `reward = 0.0`, `rubric_scored = 0`), and supports pre-computed single/multi-judge verdicts (`RUBRIC_JUDGE_RESULT` / `JUDGE_VERDICT_FILE` (and `JUDGE_VERDICT_DIR` where supported), or per-step `*_Q1`/`*_Q2`), opt-in `JUDGE_CMD` (with SHA-256 tamper verification over read-only inputs and `grading_runtime/`), and `REQUIRE_JUDGE=1` (exits non-zero without writing `reward.json` when valid deliverables lack a judge; invalid/`nop` submissions exit `0` with `reward = 0.0`). Read per-step outputs under `steps/q1/verifier/` and `steps/q2/verifier/`.
- **`samsonite-china-survey-*`**: Separate verifier (`tests/grading_runtime/verifier_main.py`) runs offline LibreOffice formula recalc, PDF/PNG rendering, Python + Node.js regex audit (`L4`), and supports pre-computed single/multi-judge verdicts (`RUBRIC_JUDGE_RESULT` / `JUDGE_VERDICT_FILE`), live `JUDGE_CMD`, and strict `REQUIRE_JUDGE=1`. Primary `reward` uses `per_judge` hard-gate averaging (`M1–M6`).

### Local Verifier CLI Examples (`cn-redemption-shock-*` & `us-megacap-earnings-*`)

```bash
# 1. Print artifact manifest SHA-256 for an external judge:
python3 public_tasks/cn-redemption-shock-short/tests/verify.py \
  --submission-dir /path/to/submission \
  --log-dir /tmp/verify_logs \
  --print-manifest

# 2. Run offline structural verification & export nonce-framed judge_prep/ + submission_views/:
python3 public_tasks/cn-redemption-shock-short/tests/verify.py \
  --submission-dir /path/to/submission \
  --log-dir /tmp/verify_logs

# 3. Aggregate a pre-computed judge verdict JSON:
python3 public_tasks/cn-redemption-shock-short/tests/verify.py \
  --submission-dir /path/to/submission \
  --log-dir /tmp/verify_logs \
  --judge-verdict-file /path/to/judge_verdict.json

# 4. Invoke an opt-in live JUDGE_CMD via test.sh with strict judge enforcement:
SUBMISSION_DIR=/path/to/submission \
VERIFIER_LOG_DIR=/tmp/verify_logs \
REQUIRE_JUDGE=1 \
JUDGE_CMD='python3 /path/to/run_judge.py' \
  public_tasks/us-megacap-earnings-short/tests/test.sh
```

## Network & Runtime Notes

- **Three-phase network isolation (requires `harbor >= 0.25.0`)**: All 10 tasks use a uniform strict offline answering policy:
  - **`[environment] network_mode = "public"`**: Allows Harbor to install agent CLIs (e.g., `claude-code`, `codex`) during container setup before answering begins.
  - **`[agent] network_mode = "no-network"`**: Blocks general internet access and automatically disables built-in `WebSearch` / `WebFetch` during `agent.run()`. On `harbor >= 0.25.0`, Harbor automatically allowlists **only** the active installed agent's inferred LLM API endpoint (`inference_base_url`) without hardcoding vendor domains; for custom gateways or proxies, pass `--allow-agent-host <your-api-host>`.
  - **`[verifier]` (`environment_mode = "separate"`)**:
    - All 10 public tasks (`canada-commercial-auto-actuarial-*`, `cn-redemption-shock-*`, `maotai-valuation-*`, `samsonite-china-survey-*`, `us-megacap-earnings-*`) enforce `network_mode = "no-network"` and carry no LLM API keys by default. By default, verifiers run deterministic checks / offline prep (exporting `judge_prep/` and sanitized `submission_views/`) and aggregate externally supplied verdicts (`RUBRIC_JUDGE_RESULT` / `JUDGE_VERDICT_FILE` (and `JUDGE_VERDICT_DIR` where supported)); for opt-in `JUDGE_CMD` calling an external API, allow only the judge API host at runtime and isolate credentials outside the container.
  - **Security / Threat Model**: Treat all model-generated deliverables under `/output`, `/workspace/output`, or `/workspace/deliverables` as untrusted input. Always run evaluation and any external agentic judge inside ephemeral, isolated containers with least-privilege / proxy-scoped credentials rather than directly on a developer host.
  - *Container runtime note*: Dynamic `public → no-network` switching requires Linux Docker (with iptables/`docker0`) or macOS **OrbStack** (Docker Desktop on macOS does not support iptables/nftables egress filtering).
- **Large files (GitHub / Hugging Face)**: `canada-commercial-auto-actuarial-{short,long}` each contain `claim_data.csv` (**81.1 MB**) and `claim_data_extract.csv` (**79.6 MB**). All files are below GitHub's 100 MB hard limit, but exceed GitHub's 50 MB warning threshold — track `*.csv` with **Git LFS** (or host on Hugging Face with Xet/LFS) before pushing.
- **Scoring & Hard Red-Line Gates**: Under the benchmark's `per_judge` protocol, each independent judge computes the task's binary weighted score and zeroes its own gated score (`0.0`) if any embedded hard gate fails; multi-judge final score is the arithmetic mean of per-judge gated scores (alongside ungated raw scores for comparison).

