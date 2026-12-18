#!/bin/sh
# Creates grader/input as a link to the supplied input files (the deterministic checks read them there).
# Harbor supplies them through judge_driver.py (INPUT_DIR, default /input); this script is for grading
# outside Harbor, where the package's own environment/input holds the same nine files.
set -eu
cd "$(dirname "$0")"
if [ -e input ] || [ -L input ]; then
  echo 'input already exists, left as is'
  [ -f input/claim_data.csv ] && echo 'ok: input resolves'
  exit 0
fi
if [ -n "${INPUT_DIR:-}" ]; then
  target="$INPUT_DIR"
elif [ -d ../../environment/input ]; then
  target=../../environment/input
elif [ -d ../answerer/input ]; then
  target=../answerer/input
else
  echo 'no input directory found; set INPUT_DIR to the folder with the nine supplied files' >&2
  exit 1
fi
ln -s "$target" input
echo "created input -> $target"
[ -f input/claim_data.csv ] && echo 'ok: input link resolves'
