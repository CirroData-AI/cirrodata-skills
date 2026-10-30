from pathlib import Path
import hashlib
import json
import os
import resource
import shutil
import signal
import socket
import subprocess
import time
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
OUT = BASE / 'runtime-v6-validation'
RUNTIME = OUT / 'runtime'
REPO = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41')
RUN = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay/runs/development-68716-41-v6')
RUNNER = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar')
MYSQL = '/opt/homebrew/Homebrew/opt/mysql-client/bin/mysql'
build = json.loads((OUT / 'build-proof.json').read_bytes())
JDK = Path(build['jdk'])
PORTS = [60030,61020,61030,61010,61060,60040,61050,60060,60050]
assert not (OUT / 'lifecycle.jsonl').exists(), 'preserve any previous runtime attempt'
env = dict(os.environ)
for key in ('http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'all_proxy'):
    env.pop(key, None)
env['JAVA_HOME'] = str(JDK)
env['PATH'] = '/opt/homebrew/Homebrew/opt/gnu-getopt/bin:/opt/homebrew/Homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'
processes = {}
streams = []
owned_groups = []


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def event(kind, **fields):
    value = {'time': datetime.now(timezone.utc).isoformat(), 'event': kind, **fields}
    with (OUT / 'lifecycle.jsonl').open('a') as stream:
        stream.write(json.dumps(value, ensure_ascii=False) + '\n')
    print(json.dumps(value, ensure_ascii=False), flush=True)


def members(group):
    lines = subprocess.check_output(['ps', '-axo', 'pid=,pgid=,command='], text=True).splitlines()
    result = []
    for line in lines:
        fields = line.strip().split(None, 2)
        if len(fields) == 3 and int(fields[1]) == group:
            result.append({'pid': int(fields[0]), 'pgid': int(fields[1]), 'command': fields[2]})
    return result


def fd_limit():
    _, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (min(65536, hard), hard))


def start(component, phase):
    assert component not in processes
    command = ['/bin/bash', str(RUNTIME / component / 'bin' / ('start_fe.sh' if component == 'fe' else 'start_be.sh'))]
    stream = (OUT / f'{phase}-{component}-launcher.log').open('xb')
    streams.append(stream)
    proc = subprocess.Popen(command, env=env, cwd=RUNTIME / component, stdout=stream, stderr=subprocess.STDOUT,
                            start_new_session=True, preexec_fn=fd_limit)
    processes[component] = proc
    owned_groups.append(proc.pid)
    event('owned_process_group_started', component=component, phase=phase, pid=proc.pid, pgid=proc.pid, command=command)


def stop(component):
    proc = processes.get(component)
    if proc is None:
        return
    current = members(proc.pid)
    if current:
        assert any(str(RUNTIME / component) in item['command'] for item in current), 'owned group identity changed; do not signal'
        os.killpg(proc.pid, signal.SIGTERM)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and members(proc.pid):
        time.sleep(0.5)
    if members(proc.pid):
        current = members(proc.pid)
        assert any(str(RUNTIME / component) in item['command'] for item in current)
        os.killpg(proc.pid, signal.SIGKILL)
    proc.wait(timeout=10)
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline and members(proc.pid):
        time.sleep(0.5)
    assert not members(proc.pid), 'owned process group still exists'
    processes.pop(component)
    event('owned_process_group_stopped', component=component, pid=proc.pid, returncode=proc.returncode)


def sql(statement, check=True):
    result = subprocess.run([MYSQL, '--protocol=tcp', '-h127.0.0.1', '-P61030', '-uroot', '--batch', '--raw',
        '--connect-timeout=2', '-e', statement], env=env, capture_output=True, text=True, timeout=20)
    if check and result.returncode:
        raise RuntimeError(result.stderr)
    return result


def wait_fe(phase):
    deadline = time.monotonic() + 150
    while time.monotonic() < deadline:
        if processes['fe'].poll() is not None:
            raise RuntimeError(f'{phase} FE exited {processes["fe"].returncode}')
        result = sql('SHOW FRONTENDS', check=False)
        if result.returncode == 0:
            assert '5dbec55b' in result.stdout and '61030' in result.stdout and '127.0.0.1' in result.stdout
            with (OUT / f'{phase}-frontends.log').open('x') as stream:
                stream.write(result.stdout)
            event('fe_ready', phase=phase, deployed_jar_sha256=sha(RUNTIME / 'fe/lib/doris-fe.jar'))
            return
        time.sleep(2)
    raise RuntimeError('FE readiness timed out')


def wait_be(phase):
    deadline = time.monotonic() + 100
    while time.monotonic() < deadline:
        if processes['be'].poll() is not None:
            raise RuntimeError('owned BE exited')
        result = sql('SHOW BACKENDS', check=False)
        if result.returncode == 0:
            lines = result.stdout.splitlines()
            if len(lines) == 2:
                row = dict(zip(lines[0].split('\t'), lines[1].split('\t')))
                if row.get('Alive') == 'true':
                    assert row.get('Host') == '127.0.0.1' and row.get('HeartbeatPort') == '61050'
                    assert '5dbec55b' in row.get('Version', '')
                    with (OUT / f'{phase}-backends.log').open('x') as stream:
                        stream.write(result.stdout)
                    event('be_ready', phase=phase, backend_id=row.get('BackendId'))
                    return
        time.sleep(2)
    raise RuntimeError('BE readiness timed out')


def regression(phase):
    started = time.monotonic()
    with (OUT / f'{phase}-regression.log').open('xb') as stream:
        result = subprocess.run(runner_command, cwd=OUT, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=300)
    event('regression_finished', phase=phase, returncode=result.returncode, elapsed_seconds=time.monotonic() - started)
    return result.returncode, (OUT / f'{phase}-regression.log').read_text(errors='replace')


runner_command = [str(JDK / 'bin/java'), '-Xmx1g', '--add-opens=java.base/java.nio=ALL-UNNAMED',
    '--add-opens=java.base/java.lang=ALL-UNNAMED', f'-DDORIS_HOME={REPO}', f'-DLOG_PATH={OUT / "runner-log"}',
    '-Dfile.encoding=UTF-8', f'-Dlogback.configurationFile={REPO / "regression-test/conf/logback.xml"}',
    '-jar', str(RUNNER), '-cf', str(OUT / 'regression-conf.groovy'), '-d', 'function_p0', '-s', 'test_substring_index_columns']
try:
    for port in PORTS:
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('127.0.0.1', port))
    assert all(sha(OUT / name) == expected for name, expected in build['frozen_test_files'].items())
    assert all(sha(REPO / name) == expected for name, expected in build['applied_files_sha256'].items())
    assert sha(RUNTIME / 'fe/lib/doris-fe.jar') == build['baseline_fe_jar_sha256']
    assert sha(RUNTIME / 'be/lib/doris_be') == build['baseline_be_sha256']
    save(OUT / 'runner-binding.json', {'command': runner_command, 'runner_sha256': sha(RUNNER),
        'frozen_files': build['frozen_test_files'], 'configuration_sha256': sha(OUT / 'regression-conf.groovy'),
        'ports': PORTS, 'baseline_commit': build['baseline_commit'],
        'authority': 'Explicit v6 isolated runtime authorization; no main services or Doris commit/push'})
    (OUT / 'realdata').mkdir()
    start('fe', 'before')
    wait_fe('before')
    start('be', 'before')
    sql('ALTER SYSTEM ADD BACKEND "127.0.0.1:61050"')
    wait_be('before')
    before_exit, before_text = regression('before')
    save(OUT / 'before-result.json', {'exit_code': before_exit, 'log_sha256': sha(OUT / 'before-regression.log'),
        'deployed_fe_jar_sha256': sha(RUNTIME / 'fe/lib/doris-fe.jar'),
        'frozen_files_unchanged': all(sha(OUT / name) == value for name, value in build['frozen_test_files'].items())})
    assert before_exit != 0, 'baseline unexpectedly passed; no valid fail-before'
    assert all(sha(OUT / name) == value for name, value in build['frozen_test_files'].items())
    event('awaiting_operator_failure_classification', before_log=str(OUT / 'before-regression.log'))
    review_path = OUT / 'before-observation-review.json'
    deadline = time.monotonic() + 180
    while not review_path.exists() and time.monotonic() < deadline:
        time.sleep(1)
    assert review_path.is_file(), 'before failure was not classified; do not deploy Candidate'
    review = json.loads(review_path.read_bytes())
    assert review['before_log_sha256'] == sha(OUT / 'before-regression.log')
    assert review['allow_after_phase'] is True, review.get('reason', 'operator rejected fail-before')
    assert review['classification'] == 'approved_semantic_assertion_mismatch'
    event('fail_before_confirmed', tag='review_fold_rightmost', observation_review_sha256=sha(review_path))
    stop('fe')
    shutil.copy2(OUT / 'doris-fe-candidate.jar', RUNTIME / 'fe/lib/doris-fe.jar')
    assert sha(RUNTIME / 'fe/lib/doris-fe.jar') == build['candidate_fe_jar_sha256']
    event('candidate_fe_deployed', deployed_jar_sha256=build['candidate_fe_jar_sha256'])
    start('fe', 'after')
    wait_fe('after')
    wait_be('after')
    after_exit, after_text = regression('after')
    assert all(sha(OUT / name) == value for name, value in build['frozen_test_files'].items())
    assert after_exit == 0, 'Candidate regression failed; preserve failure, never rewrite source/tests automatically'
    assert 'Test 1 suites, failed 0 suites, fatal 0 scripts, skipped 0 scripts' in after_text
    plans = json.loads((RUN / 'patch-apply/patch-edit-manifest.json').read_bytes())['reviewed_assertions']
    assert all('Execute tag: ' + plan['tag'] + ', sql:' in after_text for plan in plans)
    save(OUT / 'runtime-result.json', {'status': 'same_test_fail_before_pass_after', 'run_id': 'development-68716-41-v6',
        'baseline_commit': build['baseline_commit'], 'baseline_fe_jar_sha256': build['baseline_fe_jar_sha256'],
        'candidate_fe_jar_sha256': build['candidate_fe_jar_sha256'], 'be_sha256': build['baseline_be_sha256'],
        'build_method': build['method'], 'runner_command': runner_command,
        'before_exit': before_exit, 'after_exit': after_exit,
        'before_log_sha256': sha(OUT / 'before-regression.log'), 'after_log_sha256': sha(OUT / 'after-regression.log'),
        'frozen_files': build['frozen_test_files'], 'eight_reviewed_tags_executed_and_suite_passed': True,
        'observation_review_sha256': sha(review_path), 'main_services_touched': False,
        'doris_commit_created': False, 'pushed': False, 'strict_issue_verifier_complete': False})
    event('same_test_fail_before_pass_after_complete')
except BaseException as exc:
    save(OUT / 'runtime-failure.json', {'status': 'runtime_validation_blocked', 'exception_type': type(exc).__name__,
        'message': str(exc), 'no_automatic_source_or_test_rewrite': True, 'main_services_touched': False})
    event('blocked', exception_type=type(exc).__name__, message=str(exc))
    raise
finally:
    cleanup_errors = []
    for component in ('fe', 'be'):
        try:
            stop(component)
        except BaseException as exc:
            cleanup_errors.append({'component': component, 'error': str(exc)})
    for stream in streams:
        stream.close()
    remaining = [entry for group in owned_groups for entry in members(group)]
    available = []
    for port in PORTS:
        try:
            with socket.socket() as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind(('127.0.0.1', port))
            available.append(port)
        except OSError:
            pass
    save(OUT / 'shutdown-proof.json', {'owned_groups': owned_groups, 'owned_remaining_processes': remaining,
        'exclusive_ports_rebind_verified': available, 'expected_ports': PORTS,
        'cleanup_errors': cleanup_errors, 'main_services_signaled': False})
