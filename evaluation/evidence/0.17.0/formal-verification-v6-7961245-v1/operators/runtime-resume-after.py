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
import traceback
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
OUT = BASE / 'runtime-v6-validation'
RESUME = OUT / 'after-resume-1'
RUNTIME = OUT / 'runtime'
REPO = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41')
RUN = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay/runs/development-68716-41-v6')
RESUME.mkdir(exist_ok=False)
build = json.loads((OUT / 'build-proof.json').read_bytes())
binding = json.loads((OUT / 'runner-binding.json').read_bytes())
env = dict(os.environ)
for key in ('http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'all_proxy'):
    env.pop(key, None)
env['JAVA_HOME'] = build['jdk']
env['PATH'] = '/opt/homebrew/Homebrew/opt/gnu-getopt/bin:/opt/homebrew/Homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'
MYSQL = '/opt/homebrew/Homebrew/opt/mysql-client/bin/mysql'
processes = {}
streams = []
groups = []

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def save(name, value):
    with (RESUME / name).open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

def event(kind, **fields):
    value = {'time': datetime.now(timezone.utc).isoformat(), 'event': kind, **fields}
    with (RESUME / 'lifecycle.jsonl').open('a') as stream:
        stream.write(json.dumps(value, ensure_ascii=False) + '\n')
    print(json.dumps(value, ensure_ascii=False), flush=True)

def members(group):
    result = []
    for line in subprocess.check_output(['ps', '-axo', 'pid=,pgid=,stat=,command='], text=True).splitlines():
        fields = line.strip().split(None, 3)
        if len(fields) == 4 and int(fields[1]) == group:
            result.append({'pid': int(fields[0]), 'pgid': group, 'state': fields[2], 'command': fields[3]})
    return result

def fd_limit():
    _, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (min(65536, hard), hard))

def start(component):
    stream = (RESUME / f'after-{component}-launcher.log').open('xb')
    streams.append(stream)
    command = ['/bin/bash', str(RUNTIME / component / 'bin' / ('start_fe.sh' if component == 'fe' else 'start_be.sh'))]
    proc = subprocess.Popen(command, env=env, cwd=RUNTIME / component, stdout=stream, stderr=subprocess.STDOUT,
                            start_new_session=True, preexec_fn=fd_limit)
    processes[component] = proc
    groups.append(proc.pid)
    event('owned_process_group_started', component=component, pid=proc.pid, pgid=proc.pid, command=command)

def stop(component):
    proc = processes.get(component)
    if proc is None:
        return
    # poll reaps our own exited launcher; zombies are never signal targets.
    proc.poll()
    live = [item for item in members(proc.pid) if not item['state'].startswith('Z')]
    if live:
        assert any(str(RUNTIME / component) in item['command'] for item in live), 'live group identity changed'
        os.killpg(proc.pid, signal.SIGTERM)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        proc.poll()
        live = [item for item in members(proc.pid) if not item['state'].startswith('Z')]
        if not live:
            break
        time.sleep(0.5)
    if live:
        assert any(str(RUNTIME / component) in item['command'] for item in live), 'live group identity changed'
        os.killpg(proc.pid, signal.SIGKILL)
    proc.wait(timeout=10)
    assert not [item for item in members(proc.pid) if not item['state'].startswith('Z')]
    event('owned_process_group_stopped', component=component, pid=proc.pid, returncode=proc.returncode)
    processes.pop(component)

def sql(statement):
    return subprocess.run([MYSQL, '--protocol=tcp', '-h127.0.0.1', '-P61030', '-uroot', '--batch', '--raw',
        '--connect-timeout=2', '-e', statement], env=env, capture_output=True, text=True, timeout=20)

def assert_files():
    assert all(sha(OUT / name) == expected for name, expected in build['frozen_test_files'].items())
    assert all(sha(REPO / name) == expected for name, expected in build['applied_files_sha256'].items())
    assert sha(OUT / 'regression-conf.groovy') == binding['configuration_sha256']
    assert sha(Path(binding['command'][binding['command'].index('-jar') + 1])) == binding['runner_sha256']

try:
    failure = json.loads((OUT / 'runtime-failure.json').read_bytes())
    assert failure['exception_type'] == 'AssertionError'
    before = json.loads((OUT / 'before-result.json').read_bytes())
    review = json.loads((OUT / 'before-observation-review.json').read_bytes())
    assert before['exit_code'] != 0 and before['frozen_files_unchanged']
    assert review['allow_after_phase'] is True and review['classification'] == 'approved_semantic_assertion_mismatch'
    assert sha(OUT / 'before-regression.log') == before['log_sha256'] == review['before_log_sha256']
    assert_files()
    for port in binding['ports']:
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('127.0.0.1', port))
    save('resume-binding.json', {'reason': 'Reap owned exited launcher before group identity checks; original failure preserved.',
        'before_log_sha256': before['log_sha256'], 'before_observation_review_sha256': sha(OUT / 'before-observation-review.json'),
        'original_failure_sha256': sha(OUT / 'runtime-failure.json'), 'original_worker_sha256': sha(BASE / 'runtime-run.py'),
        'runner_binding_sha256': sha(OUT / 'runner-binding.json'), 'same_runner_command': binding['command'],
        'source_test_or_golden_changes': False, 'new_candidate_attempt': False})
    assert sha(RUNTIME / 'fe/lib/doris-fe.jar') == build['baseline_fe_jar_sha256']
    assert sha(OUT / 'doris-fe-candidate.jar') == build['candidate_fe_jar_sha256']
    shutil.copy2(OUT / 'doris-fe-candidate.jar', RUNTIME / 'fe/lib/doris-fe.jar')
    assert sha(RUNTIME / 'fe/lib/doris-fe.jar') == build['candidate_fe_jar_sha256']
    assert sha(RUNTIME / 'be/lib/doris_be') == build['baseline_be_sha256']
    event('candidate_fe_deployed', deployed_jar_sha256=build['candidate_fe_jar_sha256'])
    start('fe')
    deadline = time.monotonic() + 150
    while time.monotonic() < deadline:
        assert processes['fe'].poll() is None, 'FE exited'
        result = sql('SHOW FRONTENDS')
        if result.returncode == 0:
            assert '5dbec55b' in result.stdout and '61030' in result.stdout
            (RESUME / 'after-frontends.log').write_text(result.stdout)
            break
        time.sleep(2)
    else:
        raise RuntimeError('FE readiness timed out')
    start('be')
    deadline = time.monotonic() + 100
    while time.monotonic() < deadline:
        assert processes['be'].poll() is None, 'BE exited'
        result = sql('SHOW BACKENDS')
        lines = result.stdout.splitlines()
        if result.returncode == 0 and len(lines) == 2:
            row = dict(zip(lines[0].split('\t'), lines[1].split('\t')))
            if row.get('Alive') == 'true':
                assert row.get('Host') == '127.0.0.1' and row.get('HeartbeatPort') == '61050' and '5dbec55b' in row['Version']
                (RESUME / 'after-backends.log').write_text(result.stdout)
                break
        time.sleep(2)
    else:
        raise RuntimeError('BE readiness timed out')
    assert_files()
    with (RESUME / 'after-regression.log').open('xb') as stream:
        result = subprocess.run(binding['command'], cwd=OUT, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=300)
    event('regression_finished', phase='after', returncode=result.returncode)
    text = (RESUME / 'after-regression.log').read_text(errors='replace')
    assert_files()
    assert result.returncode == 0, 'Candidate regression failed; no automatic rewrite'
    assert 'Test 1 suites, failed 0 suites, fatal 0 scripts, skipped 0 scripts' in text
    plans = json.loads((RUN / 'patch-apply/patch-edit-manifest.json').read_bytes())['reviewed_assertions']
    assert all('Execute tag: ' + plan['tag'] + ', sql:' in text for plan in plans)
    save('runtime-result.json', {'status': 'same_test_fail_before_pass_after', 'run_id': 'development-68716-41-v6',
        'baseline_commit': build['baseline_commit'], 'baseline_fe_jar_sha256': build['baseline_fe_jar_sha256'],
        'candidate_fe_jar_sha256': build['candidate_fe_jar_sha256'], 'be_sha256': build['baseline_be_sha256'],
        'build_method': build['method'], 'runner_command': binding['command'], 'before_exit': before['exit_code'],
        'after_exit': result.returncode, 'before_log_sha256': before['log_sha256'],
        'after_log_sha256': sha(RESUME / 'after-regression.log'), 'frozen_files': build['frozen_test_files'],
        'eight_reviewed_tags_executed_and_suite_passed': True, 'frozen_files_unchanged': True,
        'main_services_touched': False, 'doris_commit_created': False, 'pushed': False, 'strict_issue_verifier_complete': False})
    event('same_test_fail_before_pass_after_complete')
except BaseException as exc:
    save('runtime-failure.json', {'status': 'runtime_validation_blocked', 'exception_type': type(exc).__name__,
        'message': str(exc), 'traceback': traceback.format_exc(), 'no_automatic_source_or_test_rewrite': True})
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
        'exclusive_ports_rebind_verified': available, 'expected_ports': binding['ports'], 'cleanup_errors': errors,
        'main_services_signaled': False})
