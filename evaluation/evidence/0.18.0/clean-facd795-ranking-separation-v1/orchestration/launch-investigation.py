"""Run the retained label-blind operator on fresh, clean-bound 3.1 metadata."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = 'facd795f7f22880aa286513f2e031422f79dbfd3'
assert subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD']).decode().strip() == commit
assert not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=all'])
source = Path('/private/tmp/v018-helper-clean-6157875/retained-investigation-launch.py')
raw = source.read_text()
changes = [
    ('6157875ce80aa41730c0f2dafd4d8ffa90a3d8eb', commit, 1),
    ('/private/tmp/v018-helper-clean-6157875-index31', str(base / 'index-branch-3.1'), 1),
]
for old, new, count in changes:
    assert raw.count(old) == count
    raw = raw.replace(old, new)
target = base / 'retained-investigation-launch.py'
with target.open('x') as handle:
    handle.write(raw)
result = subprocess.run([sys.executable, '-B', str(target)], cwd=root,
    env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
with (base / 'investigation-adaptation.json').open('x') as handle:
    handle.write(json.dumps({'control_commit': commit,
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
        'changes': changes, 'returncode': result.returncode,
        'old_index_controls_claim_new_capability': False}, indent=2) + '\n')
raise SystemExit(result.returncode)
