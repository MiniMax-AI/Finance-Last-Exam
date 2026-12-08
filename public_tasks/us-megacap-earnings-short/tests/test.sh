#!/bin/sh
set -eu
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
set -- --submission-dir "${SUBMISSION_DIR:-/workspace/output}" \
       --log-dir "${VERIFIER_LOG_DIR:-/logs/verifier}"
if [ -n "${RUBRIC_JUDGE_RESULT:-}" ]; then
    set -- "$@" --judge-result "$RUBRIC_JUDGE_RESULT"
fi
exec python3 "$script_dir/verify.py" "$@"
