#!/usr/bin/env bash
set -euo pipefail
mkdir -p "${LOGS_DIR:-/logs/verifier}"
exec python3 /tests/grading_runtime/verifier_main.py "$@"
