"""Compare changed helper metadata on the same frozen inputs, not new cases."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

source = Path('/private/tmp/v018-retrieval-20261109.py')
raw = source.read_text()
old = '/private/tmp/v018-final-clean.iFa2g6/investigation/index-7f5ba43'
assert raw.count(old) == 1
target = Path('/private/tmp/v018-helper-declarations-replay.py')
with target.open('x') as handle:
    handle.write(raw.replace(old, '/private/tmp/v018-helper-declarations-index31-v1'))
args = [sys.executable, '-B', str(target), '/private/tmp/v018-helper-declarations-replay-v1']
result = subprocess.run(args, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
with Path('/private/tmp/v018-helper-declarations-replay-adaptation.json').open('x') as handle:
    handle.write(json.dumps({'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
        'change': 'only_exact_3.1_index_path_4_affected_inputs_2_unchanged_auth_controls',
        'returncode': result.returncode}, indent=2) + '\n')
assert result.returncode == 0
