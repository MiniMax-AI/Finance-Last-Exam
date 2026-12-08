#!/usr/bin/env bash
# 第二问阅卷：组装阅卷包，调用阅卷 agent，计分。结果写到 /logs/verifier/。
set -uo pipefail
mkdir -p /logs/verifier
exec python3 /tests/grading_runtime/verifier_main.py --question 2
