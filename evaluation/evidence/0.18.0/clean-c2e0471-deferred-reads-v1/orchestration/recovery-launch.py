"""Mechanical re-run of retained recovery and drift scenarios on new control."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
control = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
commit = 'c2e0471aa54f5b23c101c18d97c6098989594e4b'
directory = base / 'recovery'
directory.mkdir(exist_ok=False)
rows = []
for name in ('recover.py', 'drift.py'):
    source = Path('/private/tmp/v018-retrieval-clean.QQXOfu/recovery') / name
    raw = source.read_text()
    old = '/private/tmp/v018-retrieval-clean.QQXOfu/control'
    assert raw.count(old) == 1
    target = directory / name
    with target.open('x') as handle:
        handle.write(raw.replace(old, str(control)))
    with (directory / (name + '.log')).open('xb') as handle:
        result = subprocess.run([sys.executable, '-B', str(target), commit], cwd=control,
            env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}, stdout=handle, stderr=subprocess.STDOUT)
    rows.append({'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'returncode': result.returncode})
    assert result.returncode == 0
with (directory / 'orchestration.json').open('x') as handle:
    handle.write(json.dumps({'control_commit': commit, 'entries': rows}, indent=2) + '\n')
print('RECOVERY_AND_DRIFT_PASSED', flush=True)
