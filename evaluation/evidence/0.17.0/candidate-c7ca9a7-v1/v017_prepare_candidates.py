from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
WORKSPACE = Path('/private/tmp/cirrodata-v017-clean-final.b2aeHk/formal/replay')
REPO = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
OUT = Path(tempfile.mkdtemp(prefix='v017-candidates-', dir='/private/tmp'))
print(str(OUT), flush=True)
env = dict(os.environ)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
def git(*args):
    return subprocess.check_output(['git', *args], cwd=REPO).decode().strip()
assert not git('status', '--porcelain')
assert git('rev-parse', 'HEAD') == '5dbec55b399c2c4323f565bb2c6745cacb574416'
rows = []
for issue in (68716, 69490):
    run_id = f'development-{issue}-41-v4'
    run = WORKSPACE / 'runs' / run_id
    assert not (run / 'candidate').exists(), 'preserve prior Candidate, do not overwrite'
    manifest_path = run / 'patch-apply/patch-edit-manifest.json'
    manifest = json.loads(manifest_path.read_bytes())
    assert manifest['semantic_review']['status'] == 'approved'
    before = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    command = [sys.executable, '-m', 'cirrodata_skills.cli', 'make', '--workspace', str(WORKSPACE),
        'candidate-cycle', f'RUN_ID={run_id}', f'CIRRODATA_REPO={REPO}',
        'BASE_REF=5dbec55b399c2c4323f565bb2c6745cacb574416', 'CANDIDATE_CYCLE_ACTION=prepare']
    with (OUT / f'{issue}-prepare.log').open('x') as stream:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
    assert result.returncode == 0, f'prepare failed: {issue}'
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == before
    rows.append({'issue': issue, 'run_id': run_id, 'manifest_sha256': before, 'command': command})
assert not git('status', '--porcelain')
(OUT / 'prepare-report.json').write_text(json.dumps({'cases': rows, 'target_unchanged': True,
    'executor_authorized': False, 'candidate_generation_authorized': True}, indent=2) + '\n')
