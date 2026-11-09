"""Preserve the same action policy on the corrected development predictions."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

base = Path('/private/tmp/v018-factory-20261109-v6')
source = Path('/private/tmp/v018-factory-exercise.py')
raw = source.read_text()
old = '/private/tmp/v018-factory-20261109-v4'
assert raw.count(old) == 1
target = base / 'exercise.py'
with target.open('x') as handle:
    handle.write(raw.replace(old, str(base)))
with (base / 'exercise.log').open('xb') as handle:
    result = subprocess.run([sys.executable, '-B', str(target)],
        env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}, stdout=handle, stderr=subprocess.STDOUT)
with (base / 'exercise-adaptation.json').open('x') as handle:
    handle.write(json.dumps({'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
        'transformation': 'single_literal_caller_workspace_path_replacement', 'returncode': result.returncode}, indent=2) + '\n')
assert result.returncode == 0
print('CORRECTED_GENERATED_FACTORY_ACTION_PASSED')
