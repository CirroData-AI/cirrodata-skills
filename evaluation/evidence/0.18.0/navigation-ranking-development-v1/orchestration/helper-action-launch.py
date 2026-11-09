"""Retain one explicit helper body read after generic ranking is restored."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
source = Path('/private/tmp/v018-helper-clean-6157875/helper-action.py')
raw = source.read_text()
changes = [
    ('/private/tmp/v018-helper-clean-6157875/investigation', str(base / 'investigation'), 1),
    ('clean_commit_bound_assisted_read_not_quality_or_runtime',
     'uncommitted_development_assisted_read_not_quality_or_runtime', 1),
]
for old, new, count in changes:
    assert raw.count(old) == count
    raw = raw.replace(old, new)
target = base / 'helper-action.py'
with target.open('x') as handle:
    handle.write(raw)
result = subprocess.run([sys.executable, '-B', str(target)], env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
with (base / 'helper-action-adaptation.json').open('x') as handle:
    handle.write(json.dumps({'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'changes': changes,
        'returncode': result.returncode, 'new_human_approvals': 0, 'required_tests': []}, indent=2) + '\n')
raise SystemExit(result.returncode)
