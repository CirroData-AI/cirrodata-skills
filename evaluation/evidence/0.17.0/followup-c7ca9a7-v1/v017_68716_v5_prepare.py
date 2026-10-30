from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path('/private/tmp/cirrodata-v017-followup.f54BVy')
CONTROL = BASE / 'control'
WORKSPACE = BASE / 'replay'
REPO = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
OLD = Path('/private/tmp/cirrodata-v017-clean-final.b2aeHk/formal/replay')
RUN_ID = 'development-68716-41-v5'
BASELINE = '5dbec55b399c2c4323f565bb2c6745cacb574416'
sys.path.insert(0, str(CONTROL))
from cirrodata_skills.index_binding import validate_index
from cirrodata_skills.run_status import build_status
from evaluation.operators.v017_review_replay import selection
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.validate_artifact_contract import validate_path

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    return json.loads(path.read_bytes())
control = control_plane_state(CONTROL)
assert control['worktree_clean'] and control['head'] == 'c7ca9a7f63245ab9f77d647fe14c21dabbf2fc69'
target = repository_state(REPO)
assert target == {'head': BASELINE, 'status': ''}
old_runs = {str(p): sha(p) for p in (OLD / 'runs').rglob('*') if p.is_file()}
old_evidence = {str(p): sha(p) for p in (ROOT / 'evaluation/evidence').rglob('*') if p.is_file()}
assert not WORKSPACE.exists()
WORKSPACE.mkdir()
shutil.copytree(OLD / 'repo-index', WORKSPACE / 'repo-index')
index = validate_index(REPO, WORKSPACE / 'repo-index', BASELINE)
frozen = ROOT / 'evaluation/evidence/development-2026-10-24-two-families-v1'
path = WORKSPACE / 'inputs' / RUN_ID / 'input.yaml'
path.parent.mkdir(parents=True)
path.write_bytes((frozen / 'frozen-inputs-v2/development-68716-41-v1/input.yaml').read_bytes())
query = load(frozen / 'replay/runs/development-68716-41-v1/repair-cycle-input.json')['query']
env = dict(os.environ)
env['CIRRODATA_SKILLS_ROOT'] = str(CONTROL)
env['PYTHONPATH'] = str(CONTROL)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
commands = []
def execute(args, output):
    commands.append(args)
    with output.open('x') as stream:
        result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *args],
              cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
    assert result.returncode == 0, f'{output}: exit {result.returncode}'
execute(['bootstrap', '--workspace', str(WORKSPACE), '--run-id', RUN_ID, '--repo', str(REPO),
         '--base-ref', BASELINE, '--query', query, '--evidence', str(path)], BASE / 'v5-01-bootstrap.log')
options = [f'RUN_ID={RUN_ID}', f'CIRRODATA_REPO={REPO}', f'BASE_REF={BASELINE}', f'QUERY={query}',
           'TASK_TYPE=wrong_result_bugfix', 'TARGET_BRANCH=branch-4.1', 'PATCH_PHASE=pre_patch',
           'WORKFLOW_NAME=localization_repository_replay', 'CONTEXT_MAX_FILES=11', 'CONTEXT_MAX_TOTAL_BYTES=262144']
for number, (command, extra) in enumerate([
    ('init-run', []), ('import-issue-evidence', [f'ISSUE_EVIDENCE={path}', 'EVIDENCE_SOURCE=issue', 'EVIDENCE_CONFIDENCE=medium']),
    ('cirrodata-patch-plan', []), ('cirrodata-context-pack', []), ('spec-change', []), ('apply-patch-plan', [])], 2):
    execute(['make', '--workspace', str(WORKSPACE), command, *options, *extra], BASE / f'v5-{number:02d}-{command}.log')
run = WORKSPACE / 'runs' / RUN_ID
execute(['replay', 'investigate', '--workspace', str(WORKSPACE), '--run-id', RUN_ID], run / 'investigation.json')
review = run / 'review-selection.json'
review.write_text(json.dumps(selection(68716), ensure_ascii=False, indent=2) + '\n')
execute(['replay', 'review-prepare', '--workspace', str(WORKSPACE), '--run-id', RUN_ID,
         '--investigation', str(run / 'investigation.json'), '--selection', str(review)], BASE / 'v5-08-review-prepare.log')
proposal = load(run / 'localization-review/review-proposal.json')
manifest = load(run / 'patch-apply/patch-edit-manifest.json')
assert manifest['mode'] == 'semantic_review_required' and manifest['allowed_files'] == []
assert proposal['payload']['execution_authorized'] is False
assert not (run / 'localization-review/approved-review.json').exists()
assert not (run / 'candidate').exists()
old_receipt = load(OLD / 'runs/development-68716-41-v4/localization-review/approved-review.json')
assert proposal['approval_token'] != old_receipt['approval']['token']
for key in ('source_reviews', 'test_reviews'):
    assert proposal['payload'][key] == old_receipt['payload'][key]
contracts = [validate_path(run / relative, CONTROL / 'schemas') for relative in
    ['evidence.yaml', 'patch-plan.json', 'context-pack/context-pack.json',
     'spec-change/spec-change.json', 'patch-apply/patch-edit-manifest.json', 'investigation.json']]
assert all(result['status'] == 'pass' for result in contracts)
assert control_plane_state(CONTROL) == control and repository_state(REPO) == target
assert all(sha(Path(name)) == value for name, value in old_runs.items())
assert all(sha(Path(name)) == value for name, value in old_evidence.items())
report = {'status': 'new_run_semantic_review_pending', 'run_id': RUN_ID, 'control': control,
    'repository': target, 'index': index, 'input_sha256': sha(path), 'same_frozen_input': True,
    'same_query': load(run / 'repair-cycle-input.json')['query'] == query,
    'same_source_and_eight_assertion_reviews': True,
    'prior_run_candidate_used': False, 'historical_patch_used': False,
    'old_runs_preserved_files': len(old_runs), 'old_evidence_preserved_files': len(old_evidence),
    'review_token': proposal['approval_token'], 'approval_transferred': False,
    'candidate_prepared': False, 'candidate_generated': False, 'executor_approved': False,
    'held_out_claim': False, 'runtime_executed': False, 'contracts': contracts,
    'run_status': build_status(WORKSPACE, RUN_ID), 'commands': commands}
(BASE / 'v5-review-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'run': RUN_ID, 'token': proposal['approval_token'], 'workspace': str(WORKSPACE)}, indent=2), flush=True)
