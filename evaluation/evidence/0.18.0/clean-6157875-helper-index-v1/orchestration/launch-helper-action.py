"""Repeat first generated helper question on exact clean predictions."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = '6157875ce80aa41730c0f2dafd4d8ffa90a3d8eb'
def check():
    assert subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD']).decode().strip() == commit
    assert not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=all'])
check()
source = Path('/private/tmp/v018-helper-declarations-replay-v1/helper-action.py')
raw = source.read_text()
changes = [
    ('/private/tmp/v018-helper-declarations-replay-v1', str(base / 'investigation'), 1),
    ("original = base / (run_id + '.report.json')", "original = base / 'reports' / (run_id + '.report.json')", 1),
    ('dirty_control_development_assisted_read_not_quality_or_runtime',
     'clean_commit_bound_assisted_read_not_quality_or_runtime', 1),
]
for old, new, count in changes:
    assert raw.count(old) == count
    raw = raw.replace(old, new)
target = base / 'helper-action.py'
with target.open('x') as handle:
    handle.write(raw)
result = subprocess.run([sys.executable, '-B', str(target)], cwd=root,
    env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
check()
with (base / 'helper-action-binding.json').open('x') as handle:
    handle.write(json.dumps({'control_commit': commit, 'control_clean_before_and_after': True,
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
        'changes': changes, 'returncode': result.returncode}, indent=2) + '\n')
raise SystemExit(result.returncode)
