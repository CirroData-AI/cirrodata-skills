from pathlib import Path
import json
import os
import subprocess
import sys

BASE = Path(__file__).resolve().parent
CONTROL = Path('/private/tmp/cirrodata-v017-v6-candidate.wUYjPG/control')
OUT = BASE / 'engineering'
env = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(CONTROL), PYTHONPATH=str(CONTROL))
commands = [
    ('06-compileall.log', [sys.executable, '-m', 'compileall', '-q', 'cirrodata_skills', 'scripts', 'tests']),
    ('07-validate-no-repo.log', [sys.executable, '-m', 'cirrodata_skills.cli', 'make', '--workspace', str(BASE / 'supplemental-workspace'),
        'validate-no-repo', 'RUN_ID=v017-acceptance-check', f'PYTHON={sys.executable}']),
]
results = []
for name, command in commands:
    with (OUT / name).open('xb') as stream:
        result = subprocess.run(command, cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
    results.append({'log': name, 'returncode': result.returncode, 'command': command})
assert subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain']) == b''
with (OUT / 'supplemental-summary.json').open('x') as stream:
    json.dump({'results': results, 'passed': all(x['returncode'] == 0 for x in results), 'control_clean_after': True}, stream, indent=2)
    stream.write('\n')
print(json.dumps(results))
assert all(x['returncode'] == 0 for x in results)
