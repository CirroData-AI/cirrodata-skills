from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
OUT = BASE / 'evidence'
WORKSPACE = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay')
RUN_ID = 'development-68716-41-v6'
RUN = WORKSPACE / 'runs' / RUN_ID
REPO = WORKSPACE.parent / 'doris41'
sys.path.insert(0, str(CONTROL))
from cirrodata_skills.sql_assertion_evidence import literal_queries
from cirrodata_skills.run_status import build_status
from scripts.patch_executor import approval_token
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


prepared = load(OUT / 'prepare-report.json')
assert load(OUT / 'candidate-report.json')['quality_status'] == 'passed'
assert control_plane_state(CONTROL) == prepared['control'] and repository_state(REPO) == prepared['repository']
assert not (RUN / 'patch-execution').exists()
bound = {name: RUN / relative for name, relative in {
    'manifest': 'patch-apply/patch-edit-manifest.json', 'proposal': 'patch-proposal/patch-proposal.json',
    'quality': 'candidate-quality/candidate-quality-report.json', 'patch': 'candidate/candidate.patch'}.items()}
hashes = {name: sha(path) for name, path in bound.items()}
manifest = load(bound['manifest'])
quality = load(bound['quality'])
assert len(quality['checks']) == 15 and all(item['status'] == 'pass' for item in quality['checks'])
reviewed = json.loads(next(item['detail'] for item in quality['checks'] if item['name'] == 'reviewed_assertion_contract'))
assert reviewed['status'] == 'passed' and len(reviewed['assertions']) == 8 and not reviewed['runtime_verified']
assert len(reviewed['golden_order_checks'][0]['calls']) == 11
env = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(CONTROL), PYTHONPATH=str(CONTROL))
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
commands = []


def execute(args, log, *, raw=False):
    command = args if raw else [sys.executable, '-m', 'cirrodata_skills.cli', *args]
    commands.append(command)
    with (OUT / log).open('x') as stream:
        result = subprocess.run(command, cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
    assert result.returncode == 0, f'{log}: exit {result.returncode}; preserve failure'


for profile in ('patch-ready', 'patch-proposed'):
    execute(['make', '--workspace', str(WORKSPACE), 'validate-artifacts-strict', f'RUN_ID={RUN_ID}',
        f'CIRRODATA_REPO={REPO}', f'BASE_REF={prepared["repository"]["head"]}', f'ARTIFACT_PROFILE={profile}'],
        '03-strict-' + profile + '.log')
execute([sys.executable, '-m', 'unittest', 'tests.test_golden_order', 'tests.test_v017_review_bridge',
         'tests.test_candidate_quality_gate', 'tests.test_candidate_cycle', '-v'], '04-targeted-tests.log', raw=True)
suite = OUT / 'scratch/after' / manifest['required_tests'][0]
golden = OUT / 'scratch/after' / manifest['reviewed_assertions'][0]['path']
query = literal_queries(suite.read_bytes().decode(), max_queries=4096)
assert query['unresolved_calls'] == 0 and not query['queries_truncated'] and len(query['queries']) == 11
fixture = OUT / 'native-order-fixture.json'
save(fixture, [{'id': 'v6-exact-candidate', 'golden': str(golden), 'tags': [item['tag'] for item in query['queries']]}])
native_source = CONTROL / 'evaluation/evidence/0.17.0/golden-order-v6-development-v1/v017_golden_order_native.groovy'
jar = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar')
execute([env['JAVA_HOME'] + '/bin/java', '-cp', str(jar), 'groovy.ui.GroovyMain', str(native_source), str(fixture)],
        '05-native-golden-order.log', raw=True)
native = load(OUT / '05-native-golden-order.log')
assert native['sqlExecuted'] is False
assert native['results'][0]['reachable'] is True and native['results'][0]['found'] == [True] * 11
execute(['make', '--workspace', str(WORKSPACE), 'patch-executor-preflight', f'RUN_ID={RUN_ID}',
    f'CIRRODATA_REPO={REPO}', f'BASE_REF={prepared["repository"]["head"]}', f'PATCH_INPUT={bound["patch"]}'],
    '06-executor-preflight.log')
execution_path = RUN / 'patch-execution/patch-execution-report.json'
execution = load(execution_path)
expected = approval_token(hashes['manifest'], hashes['proposal'], hashes['quality'], hashes['patch'])
assert execution['status'] == 'ready' and execution['execute_requested'] is False
assert execution['approval']['expected_token'] == expected
assert execution['approval']['provided'] is False and execution['approval']['matched'] is False
assert execution['errors'] == []
assert {name: sha(path) for name, path in bound.items()} == hashes
assert all(sha(Path(path)) == value for path, value in prepared['protected_parent_hashes'].items())
assert all(sha(Path(path)) == value for path, value in prepared['old_frozen_evidence'].items())
assert control_plane_state(CONTROL) == prepared['control'] and control_plane_state(ROOT) == prepared['main']
assert repository_state(REPO) == prepared['repository']
contracts = [validate_path(path, CONTROL / 'schemas') for path in [*bound.values()][:3] + [execution_path]]
assert all(value['status'] == 'pass' for value in contracts)
status = build_status(WORKSPACE, RUN_ID)
save(OUT / 'status-after-preflight.json', status)
save(OUT / 'preflight-report.json', {'status': 'v6_static_candidate_ready_executor_approval_required',
    'run_id': RUN_ID, 'control': prepared['control'], 'repository': prepared['repository'],
    'approved_target': str(REPO), 'approved_paths': execution['patch']['paths'], 'bound_hashes': hashes,
    'executor_token': expected, 'preflight_sha256': sha(execution_path), 'checks': 15,
    'reviewed_assertions': 8, 'native_forward_blocks': 11,
    'native_parser_probe_sql_executed': False, 'native_probe_source_sha256': sha(native_source),
    'strict_profiles': ['patch-ready', 'patch-proposed'], 'contracts': contracts,
    'attempt_number': 1, 'repairs_used': 0, 'old_evidence_unchanged': True,
    'control_and_doris_worktrees_unchanged': True, 'executor_approved': False,
    'patch_applied': False, 'build_executed': False, 'services_started': False,
    'runtime_sql_executed': False, 'issue_verified': False, 'held_out_claim': False,
    'release_ready_claim': False, 'commands': commands})
print(json.dumps({'status': 'v6_static_candidate_ready_executor_approval_required',
                  'executor_token': expected, 'bound_hashes': hashes}, indent=2))
