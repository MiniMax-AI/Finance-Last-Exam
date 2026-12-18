# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in **Finance-Last-Exam**, please report it privately rather than opening a public GitHub issue:

- **Preferred**: GitHub Private Security Advisories (under this repository's **Security → Advisories** tab, once enabled).
- **Email**: `security.mcode@minimax.io` (please include `Finance-Last-Exam`, affected file paths / commit SHA, reproduction steps, and impact assessment).

We aim to acknowledge reports within 5 business days and coordinate remediation and disclosure timelines with reporters.

## Benchmark Threat Model & Safe Execution Guidance

Finance-Last-Exam evaluates arbitrary model-generated financial deliverables (`.xlsx`, `.docx`, `.pptx`, `.pdf`, `.md`, `.csv`, `.py`, etc.).

- **Candidate deliverables are untrusted data**: Submitted artifacts may contain adversarial text or prompt-injection payloads attempting to manipulate an LLM judge or trigger unintended tool execution.
- **Offline, credential-free verifiers by default**: All 10 public task folders (`canada-commercial-auto-actuarial-*`, `cn-redemption-shock-*`, `maotai-valuation-*`, `samsonite-china-survey-*`, `us-megacap-earnings-*`) run with `[verifier] network_mode = "no-network"` and carry no LLM API keys, aggregating externally computed verdicts passed via `RUBRIC_JUDGE_RESULT`, `JUDGE_VERDICT_FILE`, or `JUDGE_VERDICT_DIR`.
- **When running external or opt-in agentic judges (`JUDGE_CMD`)**:
  - Always execute inside an ephemeral, isolated container (never directly on a developer host or shared server).
  - Do not mount host credentials or pass raw multi-purpose environment variables into the judge process; prefer a host-side proxy or least-privilege, endpoint-scoped token with egress restricted to the inference API host.
  - Keep candidate deliverables and grading scripts read-only to the judge process.
