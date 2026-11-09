"""Exact mechanical control-path adaptation of the retained recovery tests."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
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
        handle.write(raw.replace(old, str(base / 'control')))
    with (directory / (name + '.log')).open('xb') as handle:
        result = subprocess.run([sys.executable, '-B', str(target), '429e9c1e9b690e1c3f6e1b567b3ad26611628b37'],
            cwd=base / 'control', env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'},
            stdout=handle, stderr=subprocess.STDOUT)
    rows.append({'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'returncode': result.returncode})
    assert result.returncode == 0
with (directory / 'orchestration.json').open('x') as handle:
    handle.write(json.dumps({'control_commit': '429e9c1e9b690e1c3f6e1b567b3ad26611628b37', 'entries': rows}, indent=2) + '\n')
print('RECOVERY_AND_DRIFT_PASSED')
