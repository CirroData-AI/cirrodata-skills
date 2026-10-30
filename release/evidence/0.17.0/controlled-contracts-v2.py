"""Match unittest discovery's test-module import path; preserve first operator log."""
from pathlib import Path
import os

source = Path(__file__).with_name('controlled-contracts.py').read_text()
changes = {
    "path = BASE / 'controlled-contracts.log'": "path = BASE / 'controlled-contracts-v2.log'",
    "BASE / 'controlled-contracts-result.json'": "BASE / 'controlled-contracts-v2-result.json'",
    "cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)":
    "cwd=ROOT, env=dict(os.environ, PYTHONPATH=str(ROOT / 'tests') + os.pathsep + str(ROOT)), stdout=stream, stderr=subprocess.STDOUT)",
}
for old, new in changes.items():
    assert source.count(old) == 1
    source = source.replace(old, new)
exec(compile(source, str(Path(__file__).with_name('controlled-contracts.py')) + ':v2', 'exec'))
