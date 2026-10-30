from pathlib import Path
import ast
import hashlib
import json
import os
import shlex
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
OUT = BASE / 'runtime-v6-validation'
RESUME = BASE / 'formal-verification-v1'
RESUME.mkdir(exist_ok=False)
RUNTIME = OUT / 'runtime'
WORKSPACE = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay')
RUN_ID = 'development-68716-41-v6'
RUN = WORKSPACE / 'runs' / RUN_ID
REPO = WORKSPACE.parent / 'doris41'
build = json.loads((OUT / 'build-proof.json').read_bytes())
binding = json.loads((OUT / 'runner-binding.json').read_bytes())
env = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(CONTROL), PYTHONPATH=str(CONTROL),
           RUN_ID=RUN_ID, RUN_MANIFEST=str(RUN / 'run-manifest.json'))
for key in ('http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'all_proxy'):
    env.pop(key, None)
env['JAVA_HOME'] = build['jdk']
env['JAVA_OPTS'] = '-Xmx1g --add-opens=java.base/java.nio=ALL-UNNAMED --add-opens=java.base/java.lang=ALL-UNNAMED'
env['PATH'] = build['jdk'] + '/bin:/opt/homebrew/Homebrew/opt/gnu-getopt/bin:/opt/homebrew/Homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'
MYSQL = '/opt/homebrew/Homebrew/opt/mysql-client/bin/mysql'
processes = {}
streams = []
groups = []
# Reuse only these audited function definitions, not the prior worker's main block.
tree = ast.parse((BASE / 'runtime-resume-after.py').read_text())
names = {'sha', 'save', 'event', 'members', 'fd_limit', 'start', 'sql', 'assert_files'}
definitions = ast.Module(body=[node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names], type_ignores=[])
exec(compile(definitions, str(BASE / 'runtime-resume-after.py'), 'exec'))

def command(target, *arguments, log):
    args = [sys.executable, '-m', 'cirrodata_skills.cli', 'make', '--workspace', str(WORKSPACE), target,
            f'RUN_ID={RUN_ID}', f'CIRRODATA_REPO={REPO}', f'BASE_REF={build["baseline_commit"]}', *arguments]
    with (RESUME / log).open('x') as stream:
        result = subprocess.run(args, cwd=CONTROL, env=env, stdout=stream, stderr=subprocess.STDOUT)
    event('control_command_finished', target=target, returncode=result.returncode, log=log)
    assert result.returncode == 0, f'{target} blocked; preserve {log}'

def stop(component):
    proc = processes.get(component)
    if proc is None:
        return
    proc.poll()
    current = [item for item in members(proc.pid) if item['command'] != '<defunct>' and not item['state'].startswith('Z')]
    if current:
        assert any(str(RUNTIME / component) in item['command'] for item in current), 'unrecognized live group, no signal'
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    try:
        proc.wait(timeout=35)
    except subprocess.TimeoutExpired:
        current = members(proc.pid)
        assert any(str(RUNTIME / component) in item['command'] for item in current), 'unrecognized live group, no signal'
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait(timeout=10)
    deadline = time.monotonic() + 15
    while members(proc.pid) and time.monotonic() < deadline:
        time.sleep(0.5)
    assert not members(proc.pid), 'owned group remains'
    event('owned_process_group_stopped', component=component, pid=proc.pid, returncode=proc.returncode)

old = {str(path): sha(path) for path in RUN.rglob('*') if path.is_file()}
try:
    assert subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain']) == b''
    assert not (RUN / 'test-runtime').exists() and not (RUN / 'test-runs').exists() and not (RUN / 'patch-verification').exists()
    assert_files()
    assert sha(RUNTIME / 'fe/lib/doris-fe.jar') == build['candidate_fe_jar_sha256']
    for port in binding['ports']:
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('127.0.0.1', port))
    manifest = json.loads((RUN / 'patch-apply/patch-edit-manifest.json').read_bytes())
    test_path = 'regression-test/suites/function_p0/test_substring_index_columns.groovy'
    assert manifest['required_tests'] == [test_path]
    original_result = json.loads((OUT / 'after-resume-1/runtime-result.json').read_bytes())
    for phase, log_path, status, actual in (
        ('before', OUT / 'before-regression.log', 'failed', 'Native CHAR assertion review_fold_rightmost expected one empty string cell, actual a; one suite failed, zero fatal/skipped.'),
        ('after', OUT / 'after-resume-1/after-regression.log', 'passed', 'Same frozen suite/golden passed; eight reviewed tags executed; zero failed/fatal/skipped.')):
        expected_hash = original_result[f'{phase}_log_sha256']
        assert sha(log_path) == expected_hash
        save(f'reproduction-{phase}.json', {'phase': phase, 'case_id': 'development-68716-41-v6',
            'status': status, 'command': shlex.join(binding['command']),
            'expected': 'substring_index(aaa, aa, -1) yields one empty string cell consistently across folding and runtime; all reviewed assertions pass.',
            'actual': actual, 'evidence_refs': [str(log_path), str(OUT / 'build-proof.json'), str(OUT / 'runner-binding.json')],
            'test_path': test_path, 'base_ref': build['baseline_commit'],
            'candidate_patch_sha256': sha(RUN / 'candidate/candidate.patch'), 'log_sha256': expected_hash, 'log_path': str(log_path)})
    command('select-tests-json', log='01-select-tests.log')
    selected_path = RUN / 'selected-tests.json'
    shutil = __import__('shutil')
    shutil.copy2(selected_path, RESUME / 'selected-tests-original.json')
    selected = json.loads(selected_path.read_bytes())
    candidates = [(tier, item) for tier in ('fast', 'medium', 'heavy') for item in selected.get(tier, [])]
    # Selector output may use a nested tiers object; fail closed if its shape differs.
    if not candidates and isinstance(selected.get('tiers'), dict):
        candidates = [(tier, item) for tier in ('fast', 'medium', 'heavy') for item in selected['tiers'].get(tier, [])]
    assert len(candidates) == 1 and candidates[0][1]['path'] == test_path, selected.keys()
    item = candidates[0][1]
    original_command = item['suggested_command']
    item['suggested_command'] = shlex.join(binding['command'])
    item.setdefault('reasons', []).append('Explicit isolated-runtime command adaptation: same native runner, exact frozen suite/golden and approved ports; required test identity unchanged.')
    save('selected-tests-runtime-bound.json', selected)
    save('runtime-command-adaptation.json', {'type': 'operator_input_plan_adaptation_not_test_result',
        'original_plan_sha256': sha(RESUME / 'selected-tests-original.json'), 'adapted_plan_sha256': sha(RESUME / 'selected-tests-runtime-bound.json'),
        'original_command': original_command, 'adapted_command': item['suggested_command'],
        'reason': 'Use existing exact native runner and frozen isolated configuration without editing the Doris launcher, source config or required tests.',
        'required_tests_unchanged': [test_path], 'runner_binding_sha256': sha(OUT / 'runner-binding.json')})
    start('fe')
    deadline = time.monotonic() + 150
    while time.monotonic() < deadline:
        assert processes['fe'].poll() is None, 'FE exited'
        result = sql('SHOW FRONTENDS')
        if result.returncode == 0:
            assert '5dbec55b' in result.stdout
            save('frontends.json', {'raw': result.stdout})
            break
        time.sleep(2)
    else:
        raise RuntimeError('FE readiness timeout')
    start('be')
    deadline = time.monotonic() + 100
    while time.monotonic() < deadline:
        assert processes['be'].poll() is None, 'BE exited'
        result = sql('SHOW BACKENDS')
        rows = result.stdout.splitlines()
        if result.returncode == 0 and len(rows) == 2:
            backend = dict(zip(rows[0].split('\t'), rows[1].split('\t')))
            if backend.get('Alive') == 'true':
                assert backend['Host'] == '127.0.0.1' and backend['HeartbeatPort'] == '61050'
                save('backends.json', {'raw': result.stdout})
                break
        time.sleep(2)
    else:
        raise RuntimeError('BE readiness timeout')
    fe_start = json.loads((RESUME / 'lifecycle.jsonl').read_text().splitlines()[1]) if False else None
    events = [json.loads(line) for line in (RESUME / 'lifecycle.jsonl').read_text().splitlines()]
    fe_start = next(item['time'] for item in events if item['event'] == 'owned_process_group_started' and item['component'] == 'fe')
    runtime_args = shlex.join(['--be-health-url', 'http://127.0.0.1:60040/api/health', '--fe-query-port', '61030',
        '--mysql-client', MYSQL, '--check-topology', '--expected-runtime-commit', '5dbec55b'])
    command('test-runtime-preflight', f'REGRESSION_FRAMEWORK_JAR={binding["command"][binding["command"].index("-jar") + 1]}',
        f'RUNTIME_ROOT={RUNTIME}', f'BUILD_FE_ARTIFACT={OUT / "doris-fe-candidate.jar"}',
        f'SOURCE_COMMIT={build["baseline_commit"]}', f'DEPLOYED_SOURCE_COMMIT={build["baseline_commit"]}',
        'DEPLOYED_FE_VERSION=4.1.4.1-5dbec55b-candidate-jar-5c5ac1bc', f'FE_START_TIME={fe_start}',
        'REQUIRE_DEPLOYMENT_PROVENANCE=1', f'TEST_RUNTIME_ARGS={runtime_args}', log='02-runtime-preflight.log')
    command('run-selected-tests', f'SELECTED_TESTS_JSON={RESUME / "selected-tests-runtime-bound.json"}',
        'TEST_TIERS=all', 'TEST_MAX_TESTS=1', 'TEST_TIMEOUT_SEC=300',
        f'ISSUE_REPRODUCTION_BEFORE={RESUME / "reproduction-before.json"}',
        f'ISSUE_REPRODUCTION_AFTER={RESUME / "reproduction-after.json"}', log='03-run-selected-tests.log')
    report = json.loads((RUN / 'test-runs/test-execution-report.json').read_bytes())
    assert report['summary']['status'] == 'passed' and len(report['results']) == 1
    native_log = Path(report['results'][0]['log_file']).read_text()
    assert 'Test 1 suites, failed 0 suites, fatal 0 scripts, skipped 0 scripts' in native_log
    assert all('Execute tag: ' + plan['tag'] + ', sql:' in native_log for plan in manifest['reviewed_assertions'])
    assert_files()
    command('patch-verifier', log='04-patch-verifier.log')
    verification = json.loads((RUN / 'patch-verification/patch-verification-report.json').read_bytes())
    assert verification['status'] == 'issue_verified', verification
    command('validate-artifacts-strict', 'ARTIFACT_PROFILE=patch-verified', log='05-strict-patch-verified.log')
    assert all(sha(Path(path)) == value for path, value in old.items()), 'preexisting run artifact changed'
    save('formal-result.json', {'status': 'issue_verified', 'verification_report_sha256': sha(RUN / 'patch-verification/patch-verification-report.json'),
        'test_report_sha256': sha(RUN / 'test-runs/test-execution-report.json'),
        'runtime_preflight_sha256': sha(RUN / 'test-runtime/test-runtime-preflight.json'),
        'strict_patch_verified': True, 'all_existing_run_artifacts_unchanged': len(old),
        'source_test_golden_unchanged': True, 'no_doris_commit_or_push': True, 'held_out_claim': False})
    event('strict_verification_complete', status='issue_verified')
except BaseException as exc:
    save('formal-failure.json', {'exception_type': type(exc).__name__, 'message': str(exc), 'no_source_test_rewrite': True})
    event('blocked', message=str(exc))
    raise
finally:
    errors = []
    for component in ('fe', 'be'):
        try:
            stop(component)
        except BaseException as exc:
            errors.append({'component': component, 'error': str(exc)})
    for stream in streams:
        stream.close()
    available = []
    for port in binding['ports']:
        try:
            with socket.socket() as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind(('127.0.0.1', port))
            available.append(port)
        except OSError:
            pass
    save('shutdown-proof.json', {'owned_groups': groups, 'owned_remaining_processes': [item for group in groups for item in members(group)],
        'ports_rebind_verified': available, 'expected_ports': binding['ports'], 'cleanup_errors': errors, 'main_services_signaled': False})
