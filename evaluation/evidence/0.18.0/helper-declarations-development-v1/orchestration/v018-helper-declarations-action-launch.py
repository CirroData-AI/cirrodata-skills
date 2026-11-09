"""Explicit first helper-declaration question, with overloads left unverified."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

source = Path('/private/tmp/v018-factory-exercise.py')
raw = source.read_text()
changes = [
    ('/private/tmp/v018-factory-20261109-v4', '/private/tmp/v018-helper-declarations-replay-v1', 1),
    ('historical-auth-61631-v1', 'issue-64803-string-split-return', 1),
    ('generated-factory-action', 'generated-helper-action', 1),
    ('The generated target method and job-delegation fragment were read. Authorization traversal, competing paths and runtime behavior remain unverified.',
     'An indexed helper declaration was read. Receiver/overload binding, assertion semantics, defect coverage and runtime behavior remain unverified.', 1),
    ('GENERATED_FACTORY_MEMBER_READ_ASSESSED_UNKNOWN_REPEAT_SOURCE_ZERO',
     'GENERATED_HELPER_DECLARATION_READ_ASSESSED_UNKNOWN_REPEAT_SOURCE_ZERO', 1),
]
for old, new, count in changes:
    assert raw.count(old) == count
    raw = raw.replace(old, new)
base = Path('/private/tmp/v018-helper-declarations-replay-v1')
target = base / 'helper-action.py'
with target.open('x') as handle:
    handle.write(raw)
result = subprocess.run([sys.executable, '-B', str(target)], env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
with (base / 'helper-action-adaptation.json').open('x') as handle:
    handle.write(json.dumps({'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'changes': changes,
        'returncode': result.returncode, 'overload_binding': 'unreviewed', 'required_tests': []}, indent=2) + '\n')
assert result.returncode == 0
