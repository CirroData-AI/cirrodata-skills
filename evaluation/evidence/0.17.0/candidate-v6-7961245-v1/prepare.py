from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
WORKSPACE = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay')
RUN_ID = 'development-68716-41-v6'
RUN = WORKSPACE / 'runs' / RUN_ID
REPO = WORKSPACE.parent / 'doris41'
OUT = BASE / 'evidence'
sys.path.insert(0, str(CONTROL))
from scripts.replay_localization_cohort import control_plane_state, repository_state
from cirrodata_skills.localization_review import validate_consumed_review


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


assert not OUT.exists() and not (RUN / 'candidate').exists()
control = control_plane_state(CONTROL)
main = control_plane_state(ROOT)
assert control['worktree_clean'] and main['worktree_clean']
assert control['head'] == main['head'] == '79612456e8dd097270649daff3d0ff7497c24dbe'
target = repository_state(REPO)
assert target == {'head': '5dbec55b399c2c4323f565bb2c6745cacb574416', 'status': ''}
manifest_path = RUN / 'patch-apply/patch-edit-manifest.json'
manifest = load(manifest_path)
assert sha(manifest_path) == 'fc9c1e5be931fed1b62e93331f0eae6bdafb45c69a0db345aaecf0180bfd7dc9'
plans = validate_consumed_review(CONTROL, manifest)
assert len(plans) == 8 and len(manifest['allowed_files']) == 1 and len(manifest['allowed_test_files']) == 2
protected = {str(path): sha(path) for path in RUN.rglob('*') if path.is_file()}
frozen = {str(path): sha(path) for path in (ROOT / 'evaluation/evidence/0.17.0').rglob('*') if path.is_file()}
OUT.mkdir()
save(OUT / 'authorization.json', {'source': 'explicit user request in current thread',
    'verbatim': '进入受限 Candidate，应用仍需新的 Executor 审批。',
    'candidate_generation_authorized': True, 'executor_approved': False,
    'build_deployment_runtime_commit_push_authorized': False})
env = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(CONTROL), PYTHONPATH=str(CONTROL))
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
command = ['make', '--workspace', str(WORKSPACE), 'candidate-cycle', f'RUN_ID={RUN_ID}',
    f'CIRRODATA_REPO={REPO}', f'BASE_REF={target["head"]}', 'CANDIDATE_CYCLE_ACTION=prepare']
with (OUT / '01-prepare.log').open('x') as stream:
    result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *command],
                            cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
assert result.returncode == 0, 'preserve prepare failure'
assert all(sha(Path(path)) == expected for path, expected in protected.items())
assert all(sha(Path(path)) == expected for path, expected in frozen.items())
assert control_plane_state(CONTROL) == control and repository_state(REPO) == target
scratch = OUT / 'scratch'
baseline_inputs = []
for relative in manifest['allowed_files'] + manifest['allowed_test_files']:
    blob = subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', target['head'] + ':' + relative], text=True).strip()
    raw = subprocess.check_output(['git', '-C', str(REPO), 'cat-file', 'blob', blob])
    assert raw == (REPO / relative).read_bytes()
    for side in ('before', 'after'):
        path = scratch / side / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
    baseline_inputs.append({'path': relative, 'blob': blob, 'sha256': hashlib.sha256(raw).hexdigest()})
save(OUT / 'prepare-report.json', {'status': 'candidate_prepared', 'run_id': RUN_ID,
    'control': control, 'main': main, 'repository': target, 'manifest_sha256': sha(manifest_path),
    'protected_parent_hashes': protected, 'old_frozen_evidence': frozen, 'baseline_inputs': baseline_inputs,
    'generation_inputs': ['exact baseline three-file blobs', 'v6 approved Manifest and receipt', 'v6 bound context/spec/evidence/instructions'],
    'prior_run_candidate_used_as_input': False, 'historical_patch_used_as_input': False,
    'executor_approved': False, 'runtime_executed': False, 'command': command})
print(json.dumps({'status': 'candidate_prepared', 'scratch': str(scratch), 'run_id': RUN_ID}, indent=2))
