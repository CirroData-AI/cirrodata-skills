from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

import yaml

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
role = sys.argv[1]
sys.path.insert(0, str(root))
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.generate_localization_predictions import query_text
from cirrodata_skills.index_binding import validate_index

old = Path('/private/tmp/cirrodata-v016-clean-50a7f03-ASszQV')
settings = {
    'fe': ('branch-4.0', base / 'fe-baseline', 'f8a40ad95cc9314d133f9ab50dc6e9d93bba7f53'),
    'be': ('branch-4.1', Path('/private/tmp/cirrodata-v016-trimming.g9HadO/doris41'), '5dbec55b399c2c4323f565bb2c6745cacb574416'),
}
branch, repo, baseline = settings[role]
control = control_plane_state(root)
assert control['worktree_clean'] and control['head'].startswith('1671c70'), control
before = repository_state(repo)
assert before == {'head': baseline, 'status': ''}, before
workspace = base / role
assert not workspace.exists()
workspace.mkdir()
run_id = 'v0161-' + role + '-manifest-v1'
inputs = workspace / 'inputs'
inputs.mkdir()
source_input = old / 'formal-review-v2' / (role + '-input.yaml')
issue = inputs / 'input.yaml'
shutil.copyfile(source_input, issue)
input_hash = hashlib.sha256(issue.read_bytes()).hexdigest()
value = yaml.safe_load(issue.read_text())
query = query_text(value).replace('\n', ' ')
cli = [sys.executable, '-m', 'cirrodata_skills.cli']
environment = dict(os.environ)
environment['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
environment['PATH'] = environment['JAVA_HOME'] + '/bin:' + environment.get('PATH', '')
commands = []

def execute(arguments, label):
    commands.append(arguments)
    with (workspace / (label + '.log')).open('x') as stream:
        result = subprocess.run([*cli, *arguments], cwd=root, env=environment, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f'{role} {label} failed: {result.returncode}; see preserved log')

execute(['install-skills', '--runtime', 'generic', '--target', str(workspace / 'agent-skills')], '00-install')
execute(['doctor', '--repo', str(repo), '--base-ref', baseline, '--agent-runtime', 'generic',
         '--generic-skills-root', str(workspace / 'agent-skills')], '01-doctor')
execute(['bootstrap', '--workspace', str(workspace), '--run-id', run_id,
         '--repo', str(repo), '--base-ref', baseline, '--query', query, '--evidence', str(issue)], '02-bootstrap')
options = [f'RUN_ID={run_id}', f'CIRRODATA_REPO={repo}', f'BASE_REF={baseline}',
           f'QUERY={query}', f'TASK_TYPE={value["task_type"]}', f'TARGET_BRANCH={branch}',
           'PATCH_PHASE=pre_patch', 'WORKFLOW_NAME=localization_repository_replay']

def make(target, label, extra=()):
    execute(['make', '--workspace', str(workspace), target, *options, *extra], label)

make('init-run', '03-init')
make('import-issue-evidence', '04-import', [f'ISSUE_EVIDENCE={issue}', 'EVIDENCE_SOURCE=issue', 'EVIDENCE_CONFIDENCE=medium'])
make('repo-index', '05-index')
binding = validate_index(repo, workspace / 'repo-index', baseline)
make('cirrodata-patch-plan', '06-plan')
run = workspace / 'runs' / run_id
extra = []
if role == 'fe':
    request = run / 'read-only-context-request.json'
    shutil.copyfile(root / 'evaluation/evidence/0.16.0/fe-dependency-review-a636bf3-v3/read-only-context-request.json', request)
    extra = [f'READ_ONLY_CONTEXT_REQUEST={request}']
make('cirrodata-context-pack', '07-context', extra)
make('spec-change', '08-spec')
make('apply-patch-plan', '09-manifest')
make('validate-artifacts-strict', '10-strict', ['ARTIFACT_PROFILE=patch-ready'])
make('snapshot-run', '11-snapshot')
execute(['status', '--workspace', str(workspace), '--run-id', run_id, '--json'], '12-status')
context = json.loads((run / 'context-pack/context-pack.json').read_text())
manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
if role == 'fe':
    comparison = root / 'evaluation/evidence/0.16.0/fe-dependency-review-a636bf3-v3/repository-replay.json'
    previous = json.loads(comparison.read_text())
    expected_files = previous['manifest_allowed_files']
    expected_tests = previous['required_tests']
    column = 'fe/fe-core/src/main/java/org/apache/doris/catalog/Column.java'
    assert column in manifest['review_context_files'] and column not in manifest['allowed_files']
else:
    comparison = old / 'formal-review-v2/be/runs/v016-be-modulo-review-v2/patch-apply/patch-edit-manifest.json'
    previous = json.loads(comparison.read_text())
    expected_files = previous['allowed_files']
    expected_tests = previous['required_tests']
assert set(manifest['allowed_files']) == set(expected_files), manifest['allowed_files']
assert manifest['required_tests'] == expected_tests, manifest['required_tests']
assert manifest['mode'] == 'patch_manifest' and not manifest['blocked_reasons']
assert manifest['artifact_metadata']['lineage_status'] == 'bound'
assert context['summary']['index_provenance'] == 'bound'
assert context['summary']['index_source_commit'] == baseline
assert hashlib.sha256(issue.read_bytes()).hexdigest() == input_hash == hashlib.sha256(source_input.read_bytes()).hexdigest()
assert validate_index(repo, workspace / 'repo-index', baseline) == binding
assert repository_state(repo) == before
assert control_plane_state(root) == control
report = {
    'schema_version': 'cirrodata.formal-manifest-replay/v1', 'status': 'passed',
    'role': role, 'run_id': run_id, 'consumer_commit': control['head'],
    'consumer_source_dirty': False, 'control_state_before_after': control,
    'target_branch': branch, 'baseline': baseline, 'repository_before_after': before,
    'target_worktree_unchanged': True, 'index_regenerated': True, 'index_binding': binding,
    'original_input_sha256': input_hash, 'input_bytes_unchanged': True,
    'query_linebreaks_normalized_for_make': True,
    'manifest_mode': manifest['mode'], 'manifest_decision': manifest['localization']['decision'],
    'allowed_files': manifest['allowed_files'], 'allowed_test_files': manifest['allowed_test_files'],
    'required_tests': manifest['required_tests'], 'strict_patch_ready': 'passed',
    'same_default_scope_and_required_tests_as_previous': True,
    'comparison_source': str(comparison), 'comparison_sha256': hashlib.sha256(comparison.read_bytes()).hexdigest(),
    'historical_development_case': True, 'new_held_out_claim': False,
    'new_human_review_or_executor_approval': False, 'old_approvals_reused': False,
    'candidate_generated': False, 'patch_applied': False, 'runtime_executed': False,
    'scope_boundary': 'Default declarative Manifest replay; previous human narrowing is not automatically authorized in this new run.',
    'commands': commands,
}
(workspace / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
