"""Fresh explicit helper action on newly frozen clean predictions."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = 'facd795f7f22880aa286513f2e031422f79dbfd3'
def clean():
    assert subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD']).decode().strip() == commit
    assert not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=all'])
clean()
source = Path('/private/tmp/v018-helper-clean-6157875/helper-action.py')
raw = source.read_text()
old = '/private/tmp/v018-helper-clean-6157875/investigation'
assert raw.count(old) == 1
target = base / 'helper-action.py'
with target.open('x') as handle:
    handle.write(raw.replace(old, str(base / 'investigation')))
result = subprocess.run([sys.executable, '-B', str(target)], cwd=root,
    env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
clean()
with (base / 'helper-action-binding.json').open('x') as handle:
    handle.write(json.dumps({'control_commit': commit, 'control_clean_before_and_after': True,
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
        'transformation': 'only_new_frozen_prediction_directory', 'returncode': result.returncode}, indent=2) + '\n')
raise SystemExit(result.returncode)
