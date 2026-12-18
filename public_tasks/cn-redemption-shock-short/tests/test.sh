#!/bin/sh
set -eu
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
submission_dir="${SUBMISSION_DIR:-${DELIVERABLES_DIR:-/workspace/output}}"
log_dir="${VERIFIER_LOG_DIR:-${LOGS_DIR:-/logs/verifier}}"
exec python3 "$script_dir/verify.py" \
    --submission-dir "$submission_dir" \
    --log-dir "$log_dir" \
    "$@"
