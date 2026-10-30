"""Prepare a new review-pending run; never transfer approval or create a patch."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz')
WORKSPACE = BASE / 'replay'
REPO = BASE / 'doris41'
RUN_ID = 'development-68716-41-v6'
BASELINE = '5dbec55b399c2c4323f565bb2c6745cacb574416'
V5 = Path('/private/tmp/cirrodata-v017-followup.f54BVy/replay/runs/development-68716-41-v5')
sys.path.insert(0, str(ROOT))
from cirrodata_skills.index_binding import validate_index
from cirrodata_skills.run_status import build_status
from cirrodata_skills.reviewed_assertions import check_golden_order
from cirrodata_skills.qualification import QualificationError
from evaluation.operators.v017_review_replay import selection
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.validate_artifact_contract import validate_path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


control = control_plane_state(ROOT)
assert control['head'] == 'c7ca9a7f63245ab9f77d647fe14c21dabbf2fc69'
assert not control['worktree_clean'], 'this is explicitly development-tree preparation'
target = repository_state(REPO)
assert target == {'head': BASELINE, 'status': ''}
old_runs = {str(p): sha(p) for p in V5.rglob('*') if p.is_file()}
old_evidence = {str(p): sha(p) for p in (ROOT / 'evaluation/evidence/0.17.0').rglob('*') if p.is_file()}
code_paths = subprocess.check_output(['git', '-C', str(ROOT), 'ls-files', '-z'], text=True).split('\0')
code_paths = [p for p in code_paths if p and (
    p.startswith(('cirrodata_skills/', 'scripts/', 'schemas/', 'knowledge-map/'))
    or p in ('Makefile', 'VERSION'))]
product_snapshot = {p: sha(ROOT / p) for p in code_paths if (ROOT / p).is_file()}
save(BASE / 'development-product-sha256.json', product_snapshot)

archive = ROOT / 'evaluation/evidence/0.17.0/runtime-v5-golden-order-blocked-v1'
suite = archive / 'frozen-test/regression-test/suites/function_p0/test_substring_index_columns.groovy'
golden = archive / 'frozen-test/regression-test/data/function_p0/test_substring_index_columns.out'
try:
    check_golden_order(suite.read_bytes().decode(), golden.read_bytes().decode())
except QualificationError as exc:
    assert 'not reachable' in str(exc) and 'review_fold_rightmost' in str(exc)
    save(BASE / 'v5-negative-control.json', {'status': 'rejected_by_new_guard', 'error': str(exc),
        'suite_sha256': sha(suite), 'golden_sha256': sha(golden), 'runtime_executed': False,
        'v5_report_or_files_modified': False})
else:
    raise AssertionError('new guard failed to reject the real frozen v5 counterexample')

assert not WORKSPACE.exists()
WORKSPACE.mkdir()
frozen = ROOT / 'evaluation/evidence/development-2026-10-24-two-families-v1'
path = WORKSPACE / 'inputs' / RUN_ID / 'input.yaml'
path.parent.mkdir(parents=True)
path.write_bytes((frozen / 'frozen-inputs-v2/development-68716-41-v1/input.yaml').read_bytes())
query = load(frozen / 'replay/runs/development-68716-41-v1/repair-cycle-input.json')['query']
env = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(ROOT), PYTHONPATH=str(ROOT))
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
commands = []


def execute(args, output):
    commands.append(args)
    with output.open('x') as stream:
        result = subprocess.run([sys.executable, '-m', 'cirrodata_skills.cli', *args],
                                cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
    assert result.returncode == 0, f'{output}: exit {result.returncode}'


execute(['make', '--workspace', str(WORKSPACE), 'repo-index', f'CIRRODATA_REPO={REPO}'],
        BASE / 'v6-00-index.log')
index = validate_index(REPO, WORKSPACE / 'repo-index', BASELINE)
execute(['bootstrap', '--workspace', str(WORKSPACE), '--run-id', RUN_ID, '--repo', str(REPO),
         '--base-ref', BASELINE, '--query', query, '--evidence', str(path)], BASE / 'v6-01-bootstrap.log')
options = [f'RUN_ID={RUN_ID}', f'CIRRODATA_REPO={REPO}', f'BASE_REF={BASELINE}', f'QUERY={query}',
           'TASK_TYPE=wrong_result_bugfix', 'TARGET_BRANCH=branch-4.1', 'PATCH_PHASE=pre_patch',
           'WORKFLOW_NAME=localization_repository_replay', 'CONTEXT_MAX_FILES=11', 'CONTEXT_MAX_TOTAL_BYTES=262144']
for number, (command, extra) in enumerate([
    ('init-run', []), ('import-issue-evidence', [f'ISSUE_EVIDENCE={path}', 'EVIDENCE_SOURCE=issue', 'EVIDENCE_CONFIDENCE=medium']),
    ('cirrodata-patch-plan', []), ('cirrodata-context-pack', []), ('spec-change', []), ('apply-patch-plan', [])], 2):
    execute(['make', '--workspace', str(WORKSPACE), command, *options, *extra], BASE / f'v6-{number:02d}-{command}.log')
run = WORKSPACE / 'runs' / RUN_ID
execute(['replay', 'investigate', '--workspace', str(WORKSPACE), '--run-id', RUN_ID], run / 'investigation.json')
review = selection(68716)
test_review = review['test_reviews'][0]
test_review['rationale'] += (' v6 additionally requires native forward golden reachability, including all three existing sql calls; '
                            'the v5 prepended-block layout is rejected. This is a new review, not inherited approval.')
test_review['expected_behavior'] += (' Place the new insert and eight reviewed assertions after the existing test_dynamic_params '
    'data insert but before its existing qt_sql query; delete only the temporary id=11 row before that old query so its '
    'original result is unchanged. Place the eight new golden blocks after the first two old sql blocks and before the '
    'third old sql block, preserving all existing output rows and original EOF bytes. Keep statement-local hints, '
    'approved literal SQL/expected rows and cleanup unchanged. Do not append whitespace-only EOF or relax any gate.')
selection_path = run / 'review-selection.json'
save(selection_path, review)
execute(['replay', 'review-prepare', '--workspace', str(WORKSPACE), '--run-id', RUN_ID,
         '--investigation', str(run / 'investigation.json'), '--selection', str(selection_path)], BASE / 'v6-08-review-prepare.log')
proposal = load(run / 'localization-review/review-proposal.json')
manifest = load(run / 'patch-apply/patch-edit-manifest.json')
assert manifest['mode'] == 'semantic_review_required' and manifest['allowed_files'] == []
assert proposal['payload']['execution_authorized'] is False
assert not (run / 'localization-review/approved-review.json').exists()
assert not (run / 'candidate').exists()
old_proposal = load(V5 / 'localization-review/review-proposal.json')
assert proposal['approval_token'] != old_proposal['approval_token']
assert proposal['payload']['source_reviews'] == old_proposal['payload']['source_reviews']
assert proposal['payload']['test_reviews'][0]['planned_assertions'] == old_proposal['payload']['test_reviews'][0]['planned_assertions']
contracts = [validate_path(run / relative, ROOT / 'schemas') for relative in
    ['evidence.yaml', 'patch-plan.json', 'context-pack/context-pack.json',
     'spec-change/spec-change.json', 'patch-apply/patch-edit-manifest.json', 'investigation.json']]
assert all(result['status'] == 'pass' for result in contracts)
assert repository_state(REPO) == target
assert all(sha(Path(name)) == value for name, value in old_runs.items())
assert all(sha(Path(name)) == value for name, value in old_evidence.items())
assert all(sha(ROOT / name) == value for name, value in product_snapshot.items())
report = {'status': 'development_tree_v6_semantic_review_pending', 'run_id': RUN_ID,
    'control': control, 'formal_clean_commit_acceptance': False, 'product_snapshot': str(BASE / 'development-product-sha256.json'),
    'repository': target, 'repo_path': str(REPO), 'index': index,
    'input_sha256': sha(path), 'same_frozen_input': True,
    'same_query': load(run / 'repair-cycle-input.json')['query'] == query,
    'same_source_responsibility_and_eight_assertions': True, 'test_layout_new_review_required': True,
    'prior_run_candidate_used': False, 'historical_patch_used': False,
    'old_v5_run_preserved_files': len(old_runs), 'old_evidence_preserved_files': len(old_evidence),
    'review_token': proposal['approval_token'], 'approval_transferred': False,
    'candidate_generated': False, 'executor_approved': False, 'runtime_executed': False,
    'held_out_claim': False, 'contracts': contracts, 'run_status': build_status(WORKSPACE, RUN_ID), 'commands': commands}
save(BASE / 'v6-review-report.json', report)
print(json.dumps({'run': RUN_ID, 'token': proposal['approval_token'], 'workspace': str(WORKSPACE)}, indent=2), flush=True)
