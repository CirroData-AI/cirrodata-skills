"""Mechanical path adapters for retained read-only acceptance operators."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
control = base / 'control'
expected = sys.argv[1]
python = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills/.venv/bin/python')
assert subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip() == expected
assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all'])
env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'CIRRODATA_SKILLS_ROOT': str(control), 'PYTHONPATH': str(control)}
rows = []
old_control = '/private/tmp/v018-final-clean.iFa2g6/control'
for phase, names in (('recovery', ['recover.py', 'drift.py']), ('non-regression', ['replay.py'])):
    target = base / phase
    target.mkdir(exist_ok=False)
    for name in names:
        source = Path('/private/tmp/v018-final-clean.iFa2g6') / phase / name
        raw = source.read_text()
        assert raw.count(old_control) == 1
        changed = raw.replace(old_control, str(control))
        path = target / name
        with path.open('x') as handle:
            handle.write(changed)
        log = target / (name + '.log')
        with log.open('xb') as handle:
            result = subprocess.run([str(python), '-B', str(path), expected], cwd=control,
                                    env=env, stdout=handle, stderr=subprocess.STDOUT)
        rows.append({'phase': phase, 'source': str(source),
            'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'generated': str(path.relative_to(base)), 'generated_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'replacement_count': 1, 'returncode': result.returncode,
            'log_sha256': hashlib.sha256(log.read_bytes()).hexdigest()})
        with (base / 'orchestration.json').open('w') as handle:
            handle.write(json.dumps({'control_commit': expected, 'entries': rows}, indent=2) + '\n')
        assert result.returncode == 0, str(log)
        print(phase, name, 'PASS', flush=True)
assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all'])
