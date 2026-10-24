from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

base = Path(__file__).resolve().parent
root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
old = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27')
frozen = root / 'evaluation/evidence/development-2026-10-24-two-families-v1'
sys.path.insert(0, str(root))
from scripts.replay_localization_cohort import control_plane_state, repository_state
from cirrodata_skills.index_binding import validate_index

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
control = control_plane_state(root)
assert control['head'] == '113fd2bb328d5b15ca92be8211630aec6a3798ec' and not control['worktree_clean']
repo = old / 'doris41'
before = repository_state(repo)
assert before == {'head': '5dbec55b399c2c4323f565bb2c6745cacb574416', 'status': ''}
prior_hashes = {str(p.relative_to(frozen)): sha(p) for p in frozen.rglob('*') if p.is_file()}
source_paths = ['cirrodata_skills/sql_problem_features.py', 'cirrodata_skills/localization_investigation.py',
    'cirrodata_skills/semantic_retrieval.py', 'knowledge-map/investigation-semantics.yaml',
    'schemas/investigation-semantics.schema.json', 'scripts/patch_planner.py',
    'scripts/VERSIONS.md', 'scripts/VERSIONS.zh-CN.md', 'skills/doris-patch-plan/SKILL.md',
    'tests/test_sql_problem_features.py', 'tests/test_localization_investigation.py', 'tests/test_patch_planner.py']
sources = {p: sha(root / p) for p in source_paths}
workspace = base / 'replay'
workspace.mkdir()
shutil.copytree(old / 'replay/repo-index', workspace / 'repo-index')
index = validate_index(repo, workspace / 'repo-index', before['head'])
env = dict(os.environ)
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
cli = [sys.executable, '-m', 'cirrodata_skills.cli']
commands = []
def execute(args, log, allow_failure=False):
    commands.append(args)
    with log.open('x') as stream:
        done = subprocess.run([*cli, *args], cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT)
    if done.returncode and not allow_failure:
        raise RuntimeError(f'{log}: exit {done.returncode}')
    return done.returncode

execute(['install-skills', '--runtime', 'generic', '--target', str(workspace / 'agent-skills')], base / '00-install.log')
execute(['doctor', '--repo', str(repo), '--base-ref', before['head'], '--agent-runtime', 'generic',
         '--generic-skills-root', str(workspace / 'agent-skills')], base / '01-doctor.log')
rows = []
for number in (68716, 69490):
    old_case, run_id = f'development-{number}-41-v1', f'development-{number}-41-v2'
    input_path = workspace / 'inputs' / run_id / 'input.yaml'
    input_path.parent.mkdir(parents=True)
    input_path.write_bytes((frozen / 'frozen-inputs-v2' / old_case / 'input.yaml').read_bytes())
    query = json.loads((frozen / 'replay/runs' / old_case / 'repair-cycle-input.json').read_text())['query']
    execute(['bootstrap', '--workspace', str(workspace), '--run-id', run_id, '--repo', str(repo),
             '--base-ref', before['head'], '--query', query, '--evidence', str(input_path)], base / f'{number}-02-bootstrap.log')
    options = [f'RUN_ID={run_id}', f'CIRRODATA_REPO={repo}', f'BASE_REF={before["head"]}', f'QUERY={query}',
        'TASK_TYPE=wrong_result_bugfix', 'TARGET_BRANCH=branch-4.1', 'PATCH_PHASE=pre_patch',
        'WORKFLOW_NAME=localization_repository_replay', 'CONTEXT_MAX_FILES=11', 'CONTEXT_MAX_TOTAL_BYTES=262144']
    def make(target, label, extra=(), allow_failure=False):
        return execute(['make', '--workspace', str(workspace), target, *options, *extra], base / f'{number}-{label}.log', allow_failure)
    make('init-run', '03-init')
    make('import-issue-evidence', '04-import', [f'ISSUE_EVIDENCE={input_path}', 'EVIDENCE_SOURCE=issue', 'EVIDENCE_CONFIDENCE=medium'])
    code = make('cirrodata-patch-plan', '05-plan', allow_failure=True)
    run = workspace / 'runs' / run_id
    assert code and (run / 'patch-planning-failure.json').exists(), 'Unexpected planning change requires review'
    failure = json.loads((run / 'patch-planning-failure.json').read_text())
    assert failure['code'] == 'BRANCH_MAPPING_PENDING' and failure['artifact_metadata']['lineage_status'] == 'bound'
    execute(['replay', 'investigate', '--workspace', str(workspace), '--run-id', run_id], base / f'{number}-06-investigate.json')
    report = json.loads((base / f'{number}-06-investigate.json').read_text())
    old_report = json.loads((frozen / f'audit/investigate-{number}.log').read_text())
    assert report['allowed_files'] == report['allowed_test_files'] == report['required_tests'] == []
    assert report['automatic_mutation_authorized'] is False
    assert all(not item['editable'] for item in report['files'])
    assert report['problem_features']['query_source']['kind'] == 'bound_localization_input'
    assert sha(input_path) == sha(frozen / 'frozen-inputs-v2' / old_case / 'input.yaml')
    rows.append({'issue': number, 'run_id': run_id, 'v1_case_id': old_case,
        'input_bytes_equal_v1': True, 'input_sha256': sha(input_path), 'query_equal_v1': True,
        'v1_planning_code': 'PLANNING_FAILED', 'v2_planning_code': failure['code'],
        'v2_planning_message': failure['message'], 'full_manifest_generated': False,
        'v1_investigation_status': old_report['status'], 'v2_investigation_status': report['status'],
        'v1_search_terms': old_report['search_terms'], 'v2_search_terms': report['search_terms'],
        'v1_operations': [o['id'] for o in old_report['problem_features']['operations']],
        'v2_operations': [o['id'] for o in report['problem_features']['operations']],
        'v1_files': [f['path'] for f in old_report['files']], 'v2_files': [f['path'] for f in report['files']],
        'v2_scope_review': report['review_assessment']['scope']['decision'],
        'v2_search_probes': report['budget']['total_search_probes'], 'v2_max_probes': report['budget']['max_terms'],
        'edit_authority_unchanged': True})
assert {p: sha(root / p) for p in source_paths} == sources
assert control_plane_state(root) == control
assert repository_state(repo) == before
assert validate_index(repo, workspace / 'repo-index', before['head']) == index
assert prior_hashes == {str(p.relative_to(frozen)): sha(p) for p in frozen.rglob('*') if p.is_file()}
(base / 'comparison.json').write_text(json.dumps({'status': 'development_comparison_uncommitted',
    'control_plane': control, 'source_files': sources, 'source_and_control_unchanged_during_v2': True,
    'target_repository_before_after': before, 'same_bound_index_content': index, 'v1_archive_unchanged': True,
    'v1_file_hashes': prior_hashes, 'cases': rows, 'new_evaluation_first_record': False,
    'candidate_generated': False, 'runtime_executed': False, 'held_out_claim': False,
    'qualification_claim': 'Read-only retrieval/diagnosis development comparison, not localization/Manifest or runtime acceptance.',
    'commands': commands}, indent=2) + '\n')
print(json.dumps(rows, indent=2))
