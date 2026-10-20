from pathlib import Path
import datetime
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys

control = Path(__file__).resolve().parent / 'control'
sys.path.insert(0, str(control))
from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json

temporary = Path(__file__).resolve().parent
role = sys.argv[1]
attempt = os.environ.get('RUNTIME_VALIDATION_ATTEMPT', '')
assert not attempt or attempt == 'environment-retry-1'
base = temporary / 'runtime-validation' / attempt / role if attempt else temporary / 'runtime-validation' / role
plan = json.loads((base / 'runtime-plan.json').read_text())
workspace = temporary / ('fe' if role == 'fe' else 'be-v4')
run_id = 'v016-fe-nullable-test-review-v4' if role == 'fe' else 'v016-be-modulo-test-review-v4'
run = workspace / 'runs' / run_id
repo = Path(plan['repo'])
baseline = plan['baseline_commit']
manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
execution = json.loads((run / 'patch-execution/patch-execution-report.json').read_text())
before = json.loads((base / 'before-execution.json').read_text())
after = json.loads((base / 'after-execution.json').read_text())
assert before['command'] == after['command'] and before['test_sha256'] == after['test_sha256']
assert before['exit_code'] != 0 and after['exit_code'] == 0
count = len(manifest['required_tests'])
assert f'Test {count} suites, failed {count} suites, fatal 0 scripts, skipped 0 scripts' in (base / 'before-regression.log').read_text()
assert f'Test {count} suites, failed 0 suites, fatal 0 scripts, skipped 0 scripts' in (base / 'after-regression.log').read_text()
environment = dict(os.environ)
environment.update(RUN_ID=run_id, RUN_DIR=str(run), RUN_MANIFEST=str(run / 'run-manifest.json'))
environment['CIRRODATA_SKILLS_ROOT'] = str(control)
cli = [sys.executable, '-m', 'cirrodata_skills.cli']
options = [f'RUN_ID={run_id}', f'CIRRODATA_REPO={repo}', f'BASE_REF={baseline}', f'JAVA_HOME={environment["JAVA_HOME"]}']
def make(target, name, extra=(), allow_failure=False):
    destination = base / name
    if destination.exists() and target in {'test-runtime-preflight', 'select-tests-json'}:
        print('Resume completed immutable helper step', target, flush=True)
        return
    with destination.open('x') as log:
        result = subprocess.run([*cli, 'make', '--workspace', str(workspace), target, *options, *extra],
                                cwd=control, env=environment, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode and not allow_failure:
        raise RuntimeError(f'{target} failed; see {base / name}')

if role == 'fe':
    dependency = 'regression-test/suites/javaudf_p0/jars/java-udf-case-jar-with-dependencies.jar'
    target = repo / dependency
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(base / 'frozen-test' / dependency, target)
topology = json.loads((base / 'after-live-topology.json').read_text())
fe_lines = topology['fe_version'].strip().splitlines()
frontend = dict(zip(fe_lines[0].split('\t'), fe_lines[1].split('\t')))
backend = topology['backends'][0]
tz = datetime.timezone(datetime.timedelta(hours=8))
def timestamp(value):
    return datetime.datetime.fromisoformat(value).replace(tzinfo=tz).isoformat()
node_module = 'fe' if role == 'fe' else 'be'
build_artifact = base / 'build' / ('doris-fe.after.jar' if role == 'fe' else 'doris_be')
args = ['--check-topology', '--expected-runtime-commit', baseline, '--fe-query-port', str(plan['query_port']),
        '--be-health-url', f'http://127.0.0.1:{plan["web_port"]}/api/health',
        '--mysql-client', '/opt/homebrew/Homebrew/opt/mysql-client/bin/mysql']
for name in ('test-runtime-preflight.json', 'test-runtime-preflight.md'):
    original = run / 'test-runtime' / name
    if original.exists():
        destination = base / 'prior-runtime-preflight' / name
        destination.parent.mkdir(exist_ok=True)
        shutil.copy2(original, destination)
make('test-runtime-preflight', 'formal-runtime-preflight.log', [
    f'RUNTIME_ROOT={plan["runtime"]}', f'BUILD_{node_module.upper()}_ARTIFACT={build_artifact}',
    f'SOURCE_COMMIT={baseline}', f'DEPLOYED_SOURCE_COMMIT={baseline}',
    f'DEPLOYED_FE_VERSION={frontend["Version"]}', f'DEPLOYED_BE_VERSION={backend["Version"]}',
    f'FE_START_TIME={timestamp(frontend["LastStartTime"])}', f'BE_START_TIME={timestamp(backend["LastStartTime"])}',
    'REQUIRE_DEPLOYMENT_PROVENANCE=1', 'TEST_RUNTIME_ARGS=' + shlex.join(args),
    f'REGRESSION_FRAMEWORK_JAR={plan["runner_command"][plan["runner_command"].index("-jar")+1]}'])
runtime_report = json.loads((run / 'test-runtime/test-runtime-preflight.json').read_text())
assert runtime_report['decision']['can_execute_required_tests'] is True

validation = run / 'validation'
validation.mkdir(exist_ok=True)
for phase, result in [('before', before), ('after', after)]:
    log = base / (phase + '-regression.log')
    payload = {'schema_version': 'cirrodata.issue-observation/v1', 'case_id': run_id, 'phase': phase,
               'status': 'reproduced' if phase == 'before' else 'resolved',
               'command': shlex.join(result['command']),
               'expected': 'Required regression assertions preserve issue-specific semantics and existing controls.',
               'actual': f'Exact {count} suites fail on defect assertions.' if phase == 'before' else f'Exact {count} full suites pass with zero failed, fatal or skipped suites.',
               'evidence_refs': [str(log), str(base / 'regression-conf.groovy'), str(base / 'build/build-proof.json')],
               'test_path': manifest['required_tests'][0], 'base_ref': baseline,
               'candidate_patch_sha256': execution['patch']['sha256'], 'log_path': str(log),
               'log_sha256': hashlib.sha256(log.read_bytes()).hexdigest()}
    target = validation / f'reproduction-{phase}.json'
    if target.exists():
        existing = json.loads(target.read_text())
        assert existing['log_sha256'] == payload['log_sha256'] and existing['status'] == payload['status']
        continue
    payload = attach_artifact_metadata(payload, schema_version=payload['schema_version'], artifact_type='issue_observation',
        producer_name='observed_runtime_binding', producer_version='2026-10-19-v1', output_path=target,
        parent_paths=[log, base / f'{phase}-execution.json', base / 'build/build-proof.json', run / 'patch-execution/patch-execution-report.json'])
    atomic_write_json(target, payload)
selected = run / 'selected-tests-original.json'
make('select-tests-json', 'formal-select-tests.log', [f'SELECTED_TESTS_JSON={selected}', f'INDEX_DIR={workspace / "repo-index"}'])
selection = json.loads(selected.read_text())
selected_paths = []
for tier in selection['selected_tests'].values():
    for item in tier:
        selected_paths.append(item['path'])
        command = list(plan['runner_command'])
        command[command.index('-d')+1] = str(Path(item['path']).parent).removeprefix('regression-test/suites/')
        command[command.index('-s')+1] = Path(item['path']).stem
        item['suggested_command'] = shlex.join(command)
        item.setdefault('reasons', []).append('Explicit runtime command binding to frozen, hash-checked current Candidate suite and matching isolated nodes.')
assert set(selected_paths) == set(manifest['required_tests'])
bound_selected = run / 'selected-tests-runtime.json'
selection = attach_artifact_metadata(selection, schema_version='cirrodata.runtime-test-selection/v1', artifact_type='runtime_bound_selected_tests',
    producer_name='runtime_command_binding', producer_version='2026-10-19-v1', output_path=bound_selected,
    parent_paths=[selected, run / 'patch-apply/patch-edit-manifest.json', base / 'runtime-plan.json'])
atomic_write_json(bound_selected, selection)
make('run-selected-tests', 'formal-run-selected-tests.log', [f'SELECTED_TESTS_JSON={bound_selected}',
    'TEST_TIERS=all', 'TEST_MAX_TESTS=100', 'TEST_TIMEOUT_SEC=600',
    f'ISSUE_REPRODUCTION_BEFORE={validation}/reproduction-before.json',
    f'ISSUE_REPRODUCTION_AFTER={validation}/reproduction-after.json'])
test_report = json.loads((run / 'test-runs/test-execution-report.json').read_text())
assert test_report['summary']['failed'] == 0 and test_report['summary']['passed'] == count
make('patch-verifier', 'formal-patch-verifier.log')
verifier = json.loads((run / 'patch-verification/patch-verification-report.json').read_text())
assert verifier['status'] == 'issue_verified', verifier['status']
make('validate-artifacts-strict', 'formal-verified-strict.log', ['ARTIFACT_PROFILE=patch-verified'])
print(json.dumps({'role': role, 'status': verifier['status'], 'required_tests': count}), flush=True)
