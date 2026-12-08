#!/bin/bash
# Harbor verifier entry point. Runs in the separate verifier environment (fresh copy of the agent image);
# the deliverables arrive at /output as an artifact, the supplied inputs are in the image at /input.
set -euo pipefail
mkdir -p /logs/verifier
python3 /tests/judge_driver.py 2>&1 | tee /logs/verifier/grading.log
