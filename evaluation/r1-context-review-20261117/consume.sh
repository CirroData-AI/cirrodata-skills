#!/bin/sh
set -eu
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
  echo 'Usage: sh consume.sh NEW_OUTPUT_PATH [RELATIVE_RESULT_PATH=SHA256]' >&2
  exit 2
fi
repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$repo_root"
if [ "$#" -eq 2 ]; then
  exec "$repo_root/.venv/bin/python" -B -m evaluation.context_review_return --root "$repo_root" --request evaluation/r1-scheduling-fix-20261116/review-context/request.json=99484bdd07d99158db50520767e42b5307b9288c1ab8a0039d483a57cdab3106 --comparison evaluation/r1-scheduling-fix-20261116/revision-2/comparison.json=5b90ae4817f1ad6ec2044018f2d070fde6b2f16430e1a6123614a8178af5e095 --output "$1" --result "$2"
fi
exec "$repo_root/.venv/bin/python" -B -m evaluation.context_review_return --root "$repo_root" --request evaluation/r1-scheduling-fix-20261116/review-context/request.json=99484bdd07d99158db50520767e42b5307b9288c1ab8a0039d483a57cdab3106 --comparison evaluation/r1-scheduling-fix-20261116/revision-2/comparison.json=5b90ae4817f1ad6ec2044018f2d070fde6b2f16430e1a6123614a8178af5e095 --output "$1"
