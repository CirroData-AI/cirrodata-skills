from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import yaml

temporary = Path(__file__).resolve().parent
control = temporary / 'control'
sys.path.insert(0, str(control))
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.generate_localization_predictions import query_text

role = sys.argv[1]
assert role in {'fe', 'be'}
is_be_restart = role == 'be' and sys.argv[2:] == ['restart-v4']
workspace = temporary / ('be-v4' if is_be_restart else role)
run_id = 'v016-fe-nullable-test-review-v4' if role == 'fe' else ('v016-be-modulo-test-review-v4' if is_be_restart else 'v016-be-modulo-test-review-v3')
baseline = 'f8a40ad95cc9314d133f9ab50dc6e9d93bba7f53' if role == 'fe' else '5dbec55b399c2c4323f565bb2c6745cacb574416'
repo = temporary / f'{role}-baseline'
prior_root = Path('/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV')
input_source = prior_root / ('formal-review-v3/fe/inputs/v016-fe-nullable-review-v3/input.yaml' if role == 'fe' else 'formal-review-v2/be-input.yaml')
previous_run = prior_root / ('formal-review-v3/fe/runs/v016-fe-nullable-review-v3' if role == 'fe' else 'formal-review-v2/be/runs/v016-be-modulo-review-v2')
old_verifier = previous_run / 'patch-verification/patch-verification-report.json'
assert json.loads(old_verifier.read_text())['status'] == 'validation_failed'
before = repository_state(repo)
state = control_plane_state(control)
assert state['worktree_clean'] and before == {'head': baseline, 'status': ''}
assert not workspace.exists()
inputs = workspace / 'inputs' / run_id
inputs.mkdir(parents=True)
value = yaml.safe_load(input_source.read_text())
reproduction = dict(value['reproduction'])
value['case_id'] = run_id
value['continuation'] = 'Explicitly human-authorized new development run after terminal validation_failed. Reproduction unchanged. No old Candidate or approval is imported; new test review and Executor gate required.'
issue = inputs / 'input.yaml'
issue.write_text(yaml.safe_dump(value, allow_unicode=True, sort_keys=False))
assert yaml.safe_load(issue.read_text())['reproduction'] == reproduction
query = query_text(value).replace('\n', ' ')
environment = dict(os.environ)
environment['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
environment['PATH'] = environment['JAVA_HOME'] + '/bin:' + environment.get('PATH', '')
environment['CIRRODATA_SKILLS_ROOT'] = str(control)
environment.pop('PYTHONPATH', None)
cli = [sys.executable, '-m', 'cirrodata_skills.cli']
def execute(arguments, name):
    with (workspace / name).open('x') as log:
        result = subprocess.run([*cli, *arguments], cwd=control, env=environment, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f'{role}: {name} failed, exit {result.returncode}')
options = [f'RUN_ID={run_id}', f'CIRRODATA_REPO={repo}', f'BASE_REF={baseline}', f'QUERY={query}',
           'TASK_TYPE=bugfix', 'TARGET_BRANCH=' + ('branch-4.0' if role == 'fe' else 'branch-4.1'),
           'PATCH_PHASE=pre_patch', 'WORKFLOW_NAME=localization_repository_replay']
def make(target, name, extra=()):
    execute(['make', '--workspace', str(workspace), target, *options, *extra], name)
execute(['install-skills', '--runtime', 'generic', '--target', str(workspace / 'agent-skills')], '00-install.log')
execute(['doctor', '--repo', str(repo), '--base-ref', baseline, '--agent-runtime', 'generic',
         '--generic-skills-root', str(workspace / 'agent-skills')], '01-doctor.log')
execute(['bootstrap', '--workspace', str(workspace), '--run-id', run_id, '--repo', str(repo),
         '--base-ref', baseline, '--query', query, '--evidence', str(issue)], '02-bootstrap.log')
make('init-run', '03-init.log')
make('repo-index', '04-index.log')
run = workspace / 'runs' / run_id
dependencies = [
    {'path': 'fe/fe-core/src/main/java/org/apache/doris/catalog/Column.java',
     'reason': 'Verify explicit nullable constructor on the exact clean FE baseline. Read only; not an editable dependency.'},
    {'path': 'regression-test/framework/src/main/groovy/org/apache/doris/regression/util/OutputUtils.groovy',
     'reason': 'Review sequential golden tag consumption and query/golden order before authoring regression assertions. Framework is read only.'}
] if role == 'fe' else [
    {'path': 'fe/fe-core/src/main/java/org/apache/doris/nereids/util/TypeCoercionUtils.java',
     'reason': 'Confirm arithmetic Mod operand promotion before selecting a SQL control for another physical integer width. This FE code is read only.'},
    {'path': 'fe/fe-core/src/main/java/org/apache/doris/nereids/types/DataType.java',
     'reason': 'Confirm INT promotion resolves to BIGINT so an INT SQL operand is not misreported as native INT execution coverage. Read only.'},
    {'path': 'regression-test/framework/src/main/groovy/org/apache/doris/regression/util/OutputUtils.groovy',
     'reason': 'Confirm sequential golden output parsing so new operand-shape blocks remain in actual suite execution order. Read only.'}
]
request = run / 'read-only-context-request.json'
request.write_text(json.dumps({'schema_version': 'cirrodata.read-only-context-request/v1',
    'baseline_commit': baseline, 'read_only': True, 'files': dependencies}, indent=2) + '\n')
make('import-issue-evidence', '05-import.log', [f'ISSUE_EVIDENCE={issue}', 'EVIDENCE_SOURCE=issue', 'EVIDENCE_CONFIDENCE=medium'])
make('cirrodata-patch-plan', '06-plan.log')
make('cirrodata-context-pack', '07-context.log', [f'READ_ONLY_CONTEXT_REQUEST={request}'])
make('spec-change', '08-spec.log')
make('apply-patch-plan', '09-manifest.log')
make('validate-artifacts-strict', '10-strict.log', ['ARTIFACT_PROFILE=patch-ready'])
execute(['replay', 'investigate', '--workspace', str(workspace), '--run-id', run_id], '11-investigate.log')
investigation = json.loads((workspace / '11-investigate.log').read_text())
(run / 'investigation.json').write_text(json.dumps(investigation, indent=2) + '\n')
if role == 'fe':
    selection = {'source_reviews': [{
        'path': 'fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java',
        'line_start': 158, 'line_end': 175,
        'rationale': 'Both createFinalCols branches own persistent view Column metadata and omit output Slot nullability. Limit production editing to this shared construction responsibility. Column.java API and regression framework evidence remain read only.'}],
        'test_reviews': [{
            'path': 'regression-test/suites/ddl_p0/test_create_view_nereids.groovy', 'line_start': 220, 'line_end': 228,
            'golden_tag': 'test_with_as_sql', 'coverage_decision': 'authoring_required',
            'rationale': 'Preserve the full original suite and golden sequence. Add native DESC metadata assertions for inferred and explicitly named nullable CAST NULL projections plus a NOT NULL control. If new qt calls execute before old calls, their golden blocks must precede the old blocks because OutputBlocksIterator cannot rewind. Golden presence alone is insufficient.',
            'expected_behavior': 'Both nullable projection columns have Null=YES and VARCHAR(512), nonnullable control stays NO, selected values are NULL and 1. Query tags and paired golden blocks follow identical execution order; all original suite results remain unchanged.'}, {
            'path': 'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy', 'line_start': 33, 'line_end': 42,
            'golden_tag': 'test_sql', 'coverage_decision': 'authoring_required',
            'rationale': 'This second exact suite protects persisted nested CAST and star-except behavior. Add named and inferred nullable metadata checks while preserving original SQL controls. Review new qt order against golden block order using the current baseline sequential reader, without regenerating expected output from a fixed runtime.',
            'expected_behavior': 'Nested CAST NULL view columns retain nullable VARCHAR(512) metadata, nonnullable controls and existing CAST/star-except results remain intact, and every new golden block is ordered with its qt invocation.'}]}
else:
    selection = {'source_reviews': [{
        'path': 'be/src/exprs/function/modulo.cpp', 'line_start': 41, 'line_end': 54,
        'rationale': 'The modulo implementation owns the BIGINT minimal signed value guard and execution paths. Limit production changes to BIGINT mod result semantics in this file; keep shared guard, pmod, decimal and other native integer implementations intact. SQL operand type alone does not establish native execution type.'}],
        'test_reviews': [{
            'path': 'regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy', 'line_start': 30, 'line_end': 45,
            'golden_tag': 'sql', 'coverage_decision': 'authoring_required',
            'rationale': 'The table dump and expected-error test do not assert desired BIGINT boundary results. Author four constant/vector operand-shape goldens with NULL, divisor zero, ordinary signs and minus-one cases. On this exact baseline TypeCoercionUtils uses commonType.promotion and DataType maps INT to BIGINT: INT SQL operands must assert zero, not expect an exception or claim native INT guard coverage. Preserve the independent pmod exception and all original input rows; order all golden blocks with actual qt execution.',
            'expected_behavior': 'BIGINT minimum modulo minus one returns 0 for all four shapes, ordinary 5 modulo 2 is 1, NULL and zero divisors return NULL. INT SQL operands promoted to BIGINT also return valid remainders. pmod keeps its existing exception. Other native integer-width guards remain source-review invariants, not falsely claimed SQL coverage.'}]}
selection_path = run / 'review-selection.json'
selection_path.write_text(json.dumps(selection, indent=2) + '\n')
execute(['replay', 'review-prepare', '--workspace', str(workspace), '--run-id', run_id,
         '--investigation', str(run / 'investigation.json'), '--selection', str(selection_path)], '12-review.log')
make('snapshot-run', '13-snapshot.log')
manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
context = json.loads((run / 'context-pack/context-pack.json').read_text())
for item in dependencies:
    assert item['path'] in manifest['review_context_files']
    assert item['path'] not in manifest['allowed_files'] + manifest['allowed_test_files']
assert context['context_budget']['used_total_bytes'] <= 262144 and len(context['context_files']) <= 11
proposal = json.loads((run / 'localization-review/review-proposal.json').read_text())
assert proposal['status'] == 'awaiting_human_review'
assert not (run / 'localization-review/approved-review.json').exists()
assert not (run / 'candidate').exists()
assert repository_state(repo) == before and control_plane_state(control) == state
assert hashlib.sha256(old_verifier.read_bytes()).hexdigest()
report = {'role': role, 'run_id': run_id, 'workspace': str(workspace), 'baseline': baseline,
    'consumer_control_commit': state['head'], 'consumer_control_clean': True,
    'primary_project_has_pending_docs_and_archives': True,
    'reproduction_unchanged': True, 'query_linebreaks_normalized_for_make': True,
    'previous_validation_failed': {'path': str(old_verifier), 'sha256': hashlib.sha256(old_verifier.read_bytes()).hexdigest()},
    'read_only_dependencies': context['read_only_context'], 'context_budget': context['context_budget'],
    'strict_patch_ready': 'passed', 'review_status': proposal['status'], 'review_token': proposal['approval_token'],
    'target_worktree_unchanged': True, 'candidate_generated': False, 'executor_approved': False,
    'runtime_executed': False, 'independent_held_out': False, 'source_policy': {
        'historical_fix_used': False, 'prior_run_candidate_used': False,
        'note': 'Operator test re-review uses authorized failed-run diagnosis, not a blind evaluation.'}}
(workspace / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
