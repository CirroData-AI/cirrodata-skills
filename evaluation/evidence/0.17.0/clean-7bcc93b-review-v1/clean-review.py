"""Clean committed control-plane verification; no Candidate generation or apply."""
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
OUT = BASE / 'verification'
WORKSPACE = BASE / 'checks-workspace'
V6_WORKSPACE = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay')
RUN_ID = 'development-68716-41-v6'
RUN = V6_WORKSPACE / 'runs' / RUN_ID
REPO = V6_WORKSPACE.parent / 'doris41'
COMMIT = '7bcc93bd4739bc2c7ae26be3a0c9026713a584e9'
sys.path.insert(0, str(CONTROL))
from cirrodata_skills.localization_review import validate_consumed_review
from cirrodata_skills.reviewed_assertions import check_golden_order
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.run_status import build_status
from scripts.patch_executor import validate_manifest
from scripts.replay_localization_cohort import control_plane_state, repository_state
from scripts.validate_artifact_contract import validate_path


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


assert not OUT.exists()
OUT.mkdir()
control = control_plane_state(CONTROL)
main = control_plane_state(ROOT)
assert control['worktree_clean'] and main['worktree_clean']
assert control['head'] == main['head'] == COMMIT
target = repository_state(REPO)
assert target == {'head': '5dbec55b399c2c4323f565bb2c6745cacb574416', 'status': ''}
protected = {str(path): sha(path) for path in RUN.rglob('*') if path.is_file()}
frozen = {str(path): sha(path) for path in (CONTROL / 'evaluation/evidence/0.17.0').rglob('*') if path.is_file()}
env = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(CONTROL), PYTHONPATH=str(CONTROL))
env['JAVA_HOME'] = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env['PATH'] = env['JAVA_HOME'] + '/bin:' + env.get('PATH', '')
commands = []


def execute(args, log, *, raw=False):
    command = args if raw else [sys.executable, '-m', 'cirrodata_skills.cli', *args]
    commands.append(command)
    with (OUT / log).open('x') as stream:
        result = subprocess.run(command, cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
    assert result.returncode == 0, f'{log}: exit {result.returncode}; keep failure'


execute([sys.executable, '-m', 'compileall', '-q', 'cirrodata_skills', 'scripts', 'tests'], '01-compileall.log', raw=True)
execute(['make', '--workspace', str(WORKSPACE), 'test', 'RUN_ID=clean-v017-golden-order',
         f'PYTHON={sys.executable}'], '02-full-tests.log')
assert b'Ran 571 tests' in (OUT / '02-full-tests.log').read_bytes()
assert b'\nOK\n' in (OUT / '02-full-tests.log').read_bytes()
for number, command in enumerate(('validate-skills', 'validate-script-versions', 'validate-localization-debt',
                                  'validate-release-state', 'evaluate-localization-non-regression',
                                  'evaluate-index-ranking', 'evaluate-clue-impact', 'validate-no-repo'), 3):
    execute(['make', '--workspace', str(WORKSPACE), command, 'RUN_ID=clean-v017-golden-order',
             f'PYTHON={sys.executable}'], f'{number:02d}-{command}.log')
manifest_path = RUN / 'patch-apply/patch-edit-manifest.json'
receipt_path = RUN / 'localization-review/approved-review.json'
assert sha(manifest_path) == 'fc9c1e5be931fed1b62e93331f0eae6bdafb45c69a0db345aaecf0180bfd7dc9'
assert sha(receipt_path) == 'e3f96feb751fbcf139487a0e85ebd3b89d3d74b35f409a2d62474383238e5672'
manifest = load(manifest_path)
plans = validate_consumed_review(CONTROL, manifest)
assert len(plans) == 8
assert len(manifest['allowed_files']) == len(manifest['required_tests']) == 1
assert len(manifest['allowed_test_files']) == 2
validate_manifest(manifest)
contracts = [validate_path(path, CONTROL / 'schemas') for path in (manifest_path, receipt_path)]
assert all(value['status'] == 'pass' for value in contracts)
execute(['make', '--workspace', str(V6_WORKSPACE), 'validate-artifacts-strict', f'RUN_ID={RUN_ID}',
         f'CIRRODATA_REPO={REPO}', f'BASE_REF={target["head"]}', 'ARTIFACT_PROFILE=patch-ready',
         f'PYTHON={sys.executable}'], '11-v6-strict-patch-ready.log')
status = build_status(V6_WORKSPACE, RUN_ID)
assert status['authoritative_stage'] == 'manifest_ready' and not status['worktree_mutation_allowed']
assert not (RUN / 'candidate').exists() and not (RUN / 'patch-execution').exists()
save(OUT / 'v6-status.json', status)
save(OUT / 'v6-binding.json', {'manifest_sha256': sha(manifest_path), 'receipt_sha256': sha(receipt_path),
    'allowed_files': manifest['allowed_files'], 'required_tests': manifest['required_tests'],
    'allowed_test_files': manifest['allowed_test_files'], 'reviewed_assertion_count': len(plans),
    'contracts': contracts, 'executor_approved': False})

# Re-check the original frozen v5 counterexample using this committed code.
v5 = CONTROL / 'evaluation/evidence/0.17.0/runtime-v5-golden-order-blocked-v1/frozen-test/regression-test'
try:
    check_golden_order((v5 / 'suites/function_p0/test_substring_index_columns.groovy').read_bytes().decode(),
                       (v5 / 'data/function_p0/test_substring_index_columns.out').read_bytes().decode())
except QualificationError as exc:
    assert 'not reachable' in str(exc) and 'review_fold_rightmost' in str(exc)
    save(OUT / 'v5-negative-control.json', {'status': 'rejected', 'error': str(exc), 'sql_executed': False})
else:
    raise AssertionError('frozen v5 false pass returned')

# Native Groovy stub controls: no Doris SQL, network or service lifecycle.
previous = CONTROL / 'evaluation/evidence/0.17.0/conditional-order-development-v1'
fixtures = load(previous / 'fixtures.json')
static = []
for fixture in fixtures:
    output = '-- !review --\n1\n\n' + ('-- !other --\n2\n\n' if fixture['id'] == 'ternary' else '')
    try:
        check_golden_order(fixture['source'], output)
        passed = True
    except QualificationError:
        passed = False
    assert passed == (fixture['id'] == 'plain')
    static.append({'id': fixture['id'], 'passed': passed})
jar = Path(load(previous / 'review-report.json')['native_framework_jar'])
assert sha(jar) == load(previous / 'review-report.json')['native_framework_jar_sha256']
execute([env['JAVA_HOME'] + '/bin/java', '-cp', str(jar), 'groovy.ui.GroovyMain',
         str(previous / 'native-probe.groovy'), str(previous / 'fixtures.json')], '12-native-stub-controls.log', raw=True)
native = load(OUT / '12-native-stub-controls.log')
assert native['sqlExecuted'] is False and native['stubCallsOnly'] is True
assert {item['id']: item['observedCalls'] for item in native['results']} == {item['id']: item['observed'] for item in fixtures}
save(OUT / 'conditional-controls.json', {'status': 'committed_guard_controls_pass', 'static': static, 'native': native})
assert all(sha(Path(path)) == value for path, value in protected.items())
assert all(sha(Path(path)) == value for path, value in frozen.items())
assert control_plane_state(CONTROL) == control and control_plane_state(ROOT) == main
assert repository_state(REPO) == target
save(OUT / 'clean-review-report.json', {'status': 'clean_commit_review_pass', 'date': '2026-10-30',
    'control': control, 'main_checkout': main, 'repository': target, 'engineering_tests': 571,
    'strict_v6_patch_ready': 'pass', 'approved_v6_artifacts_unchanged_files': len(protected),
    'frozen_evidence_unchanged_files': len(frozen), 'native_stub_cases': 4,
    'candidate_generated': False, 'executor_approved': False, 'runtime_sql_executed': False,
    'services_started': False, 'doris_committed': False, 'pushed': False,
    'runtime_verified': False, 'held_out_claim': False, 'release_ready_claim': False,
    'commands': commands})
print(json.dumps({'status': 'clean_commit_review_pass', 'commit': COMMIT, 'engineering_tests': 571,
                  'output': str(OUT)}, indent=2))
