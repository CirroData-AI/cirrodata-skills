"""Re-execute retained recovery scenarios under the exact reviewed commit."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
commit = '8e6f4549e37719a852805dd6321723126883c3d9'
source = Path('/private/tmp/v018-line-anchor-clean-c2e0471/recovery-launch.py')
raw = source.read_text()
old = 'c2e0471aa54f5b23c101c18d97c6098989594e4b'
assert raw.count(old) == 1
target = base / 'retained-recovery-launch.py'
with target.open('x') as handle:
    handle.write(raw.replace(old, commit))
with (base / 'recovery-adaptation.json').open('x') as handle:
    handle.write(json.dumps({'control_commit': commit, 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest()}, indent=2) + '\n')
raise SystemExit(subprocess.call([sys.executable, '-B', str(target)]))
