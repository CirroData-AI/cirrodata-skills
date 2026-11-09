"""Clean helper-index replay; old auth metadata is a control, not a new capability."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = '6157875ce80aa41730c0f2dafd4d8ffa90a3d8eb'
assert subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD']).decode().strip() == commit
assert not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=all'])
source = Path('/private/tmp/v018-clean-factory-8e6f454/twenty-input-launch.py')
raw = source.read_text()
changes = [
    ('8e6f4549e37719a852805dd6321723126883c3d9', commit, 1),
    ('/private/tmp/v018-final-clean.iFa2g6/investigation/index-7f5ba43',
     '/private/tmp/v018-helper-clean-6157875-index31', 1),
]
for old, new, count in changes:
    assert raw.count(old) == count
    raw = raw.replace(old, new)
target = base / 'retained-investigation-launch.py'
with target.open('x') as handle:
    handle.write(raw)
with (base / 'investigation-adaptation.json').open('x') as handle:
    handle.write(json.dumps({'control_commit': commit,
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
        'changes': changes, 'auth_control_new_capability_claim': False}, indent=2) + '\n')
raise SystemExit(subprocess.call([sys.executable, '-B', str(target)],
    env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}))
