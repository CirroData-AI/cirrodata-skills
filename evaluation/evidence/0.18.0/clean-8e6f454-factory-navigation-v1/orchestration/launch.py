"""Adapt the retained twenty-input operator without changing inputs or budgets."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD']).decode().strip()
assert len(commit) == 40 and commit.startswith('8e6f454')
source = Path('/private/tmp/v018-line-anchor-clean-c2e0471/launch.py')
raw = source.read_text()
old = 'c2e0471aa54f5b23c101c18d97c6098989594e4b'
assert raw.count(old) == 1
target = base / 'twenty-input-launch.py'
with target.open('x') as handle:
    handle.write(raw.replace(old, commit))
with (base / 'adaptation.json').open('x') as handle:
    handle.write(json.dumps({'control_commit': commit, 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'transformation': 'exact_expected_control_commit_only'}, indent=2) + '\n')
raise SystemExit(subprocess.call([sys.executable, '-B', str(target)]))
