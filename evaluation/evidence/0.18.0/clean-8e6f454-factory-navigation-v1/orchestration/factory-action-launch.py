"""Select the first generated written dependency after all predictions freeze."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
control = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
commit = '8e6f4549e37719a852805dd6321723126883c3d9'
def clean():
    assert subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip() == commit
    assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all'])
clean()
assert json.loads((base / 'investigation/summary.json').read_bytes())['control_commit'] == commit
source = Path('/private/tmp/v018-factory-exercise.py')
raw = source.read_text()
assert raw.count('/private/tmp/v018-factory-20261109-v4') == 1
raw = raw.replace('/private/tmp/v018-factory-20261109-v4', str(base / 'investigation'))
old = "original = base / (run_id + '.report.json')"
assert raw.count(old) == 1
raw = raw.replace(old, "original = base / 'reports' / (run_id + '.report.json')")
target = base / 'factory-action.py'
with target.open('x') as handle:
    handle.write(raw)
result = subprocess.run([sys.executable, '-B', str(target)])
clean()
with (base / 'factory-action-binding.json').open('x') as handle:
    handle.write(json.dumps({'control_commit': commit, 'control_clean_before_and_after': True,
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'generated_sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'returncode': result.returncode,
        'selection': 'explicit_first_generated_written_dependency_no_evaluator_path',
        'semantic_or_runtime_acceptance': False}, indent=2) + '\n')
assert result.returncode == 0
