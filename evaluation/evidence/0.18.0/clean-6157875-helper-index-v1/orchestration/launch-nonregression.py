"""Repeat nine-case and six selection checks with current producer indexes."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
directory = base / 'non-regression'
directory.mkdir(exist_ok=False)
source = Path('/private/tmp/v018-retrieval-clean.QQXOfu/non-regression/replay.py')
raw = source.read_text()
changes = [
    ('/private/tmp/v018-retrieval-clean.QQXOfu/control', str(root), 1),
    ('/private/tmp/v018-clean-758b02e.t399O5/doris40', '/private/tmp/v018-retrieval-clean.QQXOfu/doris40', 1),
    (' build_index(repo,index,512,False,[],True)',
     " if branch == 'branch-3.1':\n  from cirrodata_skills.index_binding import validate_index\n  index = Path('/private/tmp/v018-helper-clean-6157875-index31')\n  validate_index(repo,index,baseline)\n else:\n  build_index(repo,index,512,False,[],True)", 1),
]
for old, new, count in changes:
    assert raw.count(old) == count
    raw = raw.replace(old, new)
target = directory / 'replay.py'
with target.open('x') as handle:
    handle.write(raw)
result = subprocess.run([sys.executable, '-B', str(target), '6157875ce80aa41730c0f2dafd4d8ffa90a3d8eb'],
    cwd=root, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
with (directory / 'adaptation.json').open('x') as handle:
    handle.write(json.dumps({'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'changes': changes,
        'returncode': result.returncode, 'scope': 'selection_not_runtime_or_quality'}, indent=2) + '\n')
raise SystemExit(result.returncode)
