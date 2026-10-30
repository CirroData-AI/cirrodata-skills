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

ROOT_OUT = Path('/private/tmp/cirrodata-v017-followup.f54BVy/v5-runtime-validation')
OUT = ROOT_OUT / 'attempt-02'
assert not OUT.exists()
assert (ROOT_OUT / 'runtime-failure.json').is_file(), 'preserve and finish initial setup attempt first'
OUT.mkdir()
REPO = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
RUNTIME = ROOT_OUT / 'runtime'
JDK = Path('/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home')
MYSQL = '/opt/homebrew/Homebrew/opt/mysql-client/bin/mysql'
RUNNER = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar')
assert not (OUT / 'lifecycle.jsonl').exists(), 'never overwrite or automatically rerun runtime evidence'
env = dict(os.environ)
for key in ('http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'all_proxy'):
    env.pop(key, None)
env['JAVA_HOME'] = str(JDK)
env['PATH'] = '/opt/homebrew/Homebrew/opt/gnu-getopt/bin:/opt/homebrew/Homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'
processes = {}
streams = []
def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            digest.update(block)
    return digest.hexdigest()
def event(kind, **fields):
    row = {'time': datetime.now(timezone.utc).isoformat(), 'event': kind, **fields}
    with (OUT / 'lifecycle.jsonl').open('a') as stream:
        stream.write(json.dumps(row) + '\n')
    print(json.dumps(row), flush=True)
def dump(path, value):
    assert not path.exists()
    path.write_text(json.dumps(value, indent=2) + '\n')
def fd_limit():
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (min(65536, hard), hard))
def start(component, phase):
    key = component
    assert key not in processes
    command = ['/bin/bash', str(RUNTIME / component / 'bin' / ('start_fe.sh' if component == 'fe' else 'start_be.sh'))]
    log = (OUT / f'{phase}-{component}-launcher.log').open('xb')
    streams.append(log)
    proc = subprocess.Popen(command, env=env, cwd=RUNTIME / component, stdout=log, stderr=subprocess.STDOUT,
                            start_new_session=True, preexec_fn=fd_limit)
    processes[key] = proc
    event('started_owned_process_group', component=component, phase=phase, pid=proc.pid, pgid=proc.pid, command=command)
def stop(component):
    proc = processes.pop(component, None)
    if proc is None:
        return
    # Only signal the process group explicitly created and recorded by this harness.
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.wait(timeout=10)
    event('stopped_owned_process_group', component=component, pid=proc.pid, returncode=proc.returncode)
def sql(query, check=True):
    result = subprocess.run([MYSQL, '--protocol=tcp', '-h127.0.0.1', '-P59030', '-uroot', '--batch', '--raw',
                             '--connect-timeout=2', '-e', query], env=env, capture_output=True, text=True, timeout=20)
    if check and result.returncode:
        raise RuntimeError(result.stderr)
    return result
def wait_fe(phase):
    deadline = time.monotonic() + 150
    while time.monotonic() < deadline:
        proc = processes['fe']
        if proc.poll() is not None:
            raise RuntimeError(f'{phase} FE exited: {proc.returncode}')
        result = sql('show frontends', check=False)
        if not result.returncode:
            (OUT / f'{phase}-version.log').write_text(result.stdout)
            assert '5dbec55b' in result.stdout and '59030' in result.stdout and '127.0.0.1' in result.stdout
            event('fe_ready', phase=phase, version=result.stdout.strip())
            return
        time.sleep(2)
    raise RuntimeError('FE readiness timed out')
def wait_be(phase):
    deadline = time.monotonic() + 100
    while time.monotonic() < deadline:
        if processes['be'].poll() is not None:
            raise RuntimeError('owned BE exited')
        result = sql('show backends', check=False)
        if not result.returncode:
            lines = result.stdout.splitlines()
            if len(lines) == 2:
                row = dict(zip(lines[0].split('\t'), lines[1].split('\t')))
                if row.get('Alive') == 'true':
                    assert row.get('Host') == '127.0.0.1' and row.get('HeartbeatPort') == '59050'
                    assert '5dbec55b' in row.get('Version', '')
                    (OUT / f'{phase}-backends.log').write_text(result.stdout)
                    event('be_ready', phase=phase, backend=row)
                    return
        time.sleep(2)
    raise RuntimeError('BE readiness timed out')
def regression(phase):
    with (OUT / f'{phase}-regression.log').open('xb') as log:
        started = time.monotonic()
        result = subprocess.run(runner_command, cwd=OUT, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=300)
    elapsed = time.monotonic() - started
    text = (OUT / f'{phase}-regression.log').read_text(errors='replace')
    event('regression_finished', phase=phase, returncode=result.returncode, elapsed_seconds=elapsed)
    return result.returncode, text

runner_command = [str(JDK / 'bin/java'), '-Xmx1g', '--add-opens=java.base/java.nio=ALL-UNNAMED',
    '--add-opens=java.base/java.lang=ALL-UNNAMED', f'-DDORIS_HOME={REPO}', f'-DLOG_PATH={OUT / "runner-log"}',
    '-Dfile.encoding=UTF-8', f'-Dlogback.configurationFile={REPO / "regression-test/conf/logback.xml"}',
    '-jar', str(RUNNER), '-cf', str(ROOT_OUT / 'regression-conf.groovy'), '-d', 'function_p0', '-s', 'test_substring_index_columns']
try:
    ports = [58030, 59020, 59030, 59010, 59060, 58040, 59050, 58060, 58050]
    for port in ports:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', port))
    frozen = {str(path): sha(path) for path in (ROOT_OUT / 'frozen-test').rglob('*') if path.is_file()}
    assert len(frozen) == 2
    build = json.loads((ROOT_OUT / 'build-proof.json').read_bytes())
    assert sha(RUNTIME / 'fe/lib/doris-fe.jar') == build['baseline_fe_jar_sha256']
    assert sha(RUNTIME / 'be/lib/doris_be') == build['baseline_be_sha256']
    dump(OUT / 'runner-binding.json', {'command': runner_command, 'runner_sha256': sha(RUNNER),
        'frozen_files': frozen, 'configuration_sha256': sha(ROOT_OUT / 'regression-conf.groovy'), 'ports': ports,
        'authority': 'Explicit human authorization to compile/deploy/start/stop isolated services and run identical fail-before/pass-after; no main services or Doris commit/push.'})
    start('fe', 'before')
    wait_fe('before')
    start('be', 'before')
    sql('ALTER SYSTEM ADD BACKEND "127.0.0.1:59050"')
    wait_be('before')
    before_code, before_text = regression('before')
    assert before_code != 0, 'baseline unexpectedly passed; do not claim fail-before'
    assert 'review_fold_rightmost' in before_text, 'failure did not establish approved regression assertion'
    assert 'a' in before_text and ('expected' in before_text.lower() or 'actual' in before_text.lower()), 'inspect failure cause before continuing'
    assert all(sha(Path(path)) == value for path, value in frozen.items())
    event('fail_before_confirmed', failure_tag='review_fold_rightmost')
    stop('fe')
    assert sha(RUNTIME / 'fe/lib/doris-fe.jar') == build['baseline_fe_jar_sha256']
    shutil.copy2(ROOT_OUT / 'doris-fe-candidate.jar', RUNTIME / 'fe/lib/doris-fe.jar')
    assert sha(RUNTIME / 'fe/lib/doris-fe.jar') == build['candidate_fe_jar_sha256']
    event('candidate_fe_deployed', artifact_sha256=build['candidate_fe_jar_sha256'])
    start('fe', 'after')
    wait_fe('after')
    wait_be('after')
    after_code, after_text = regression('after')
    assert all(sha(Path(path)) == value for path, value in frozen.items())
    assert after_code == 0, 'candidate regression failed; preserve failure, no source rewrite'
    assert 'test_substring_index_columns' in after_text
    dump(OUT / 'runtime-result.json', {'status': 'same_test_fail_before_pass_after',
        'baseline_commit': build['baseline_commit'], 'build': build, 'runner_command': runner_command,
        'before_exit': before_code, 'after_exit': after_code, 'before_log_sha256': sha(OUT / 'before-regression.log'),
        'after_log_sha256': sha(OUT / 'after-regression.log'), 'frozen_files_unchanged': frozen,
        'failure_tag': 'review_fold_rightmost', 'main_services_touched': False, 'doris_commit_created': False,
        'doris_pushed': False, 'strict_issue_verifier_complete': False})
    event('same_test_fail_before_pass_after_complete')
except BaseException as exc:
    dump(OUT / 'runtime-failure.json', {'status': 'runtime_validation_blocked', 'exception_type': type(exc).__name__, 'message': str(exc),
        'no_automatic_source_rewrite': True, 'main_services_touched': False})
    event('blocked', exception_type=type(exc).__name__, message=str(exc))
    raise
finally:
    stop('fe')
    stop('be')
    for stream in streams:
        stream.close()
