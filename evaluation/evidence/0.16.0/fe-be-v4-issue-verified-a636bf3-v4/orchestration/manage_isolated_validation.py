from pathlib import Path
import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request

temporary = Path(__file__).resolve().parent
role, action = sys.argv[1:3]
attempt = os.environ.get('RUNTIME_VALIDATION_ATTEMPT', '')
assert not attempt or attempt == 'environment-retry-1'
base = temporary / 'runtime-validation' / attempt / role if attempt else temporary / 'runtime-validation' / role
plan = json.loads((base / 'runtime-plan.json').read_text())
runtime = Path(plan['runtime'])
assert runtime.is_relative_to(temporary / 'runtime-validation')
environment = dict(os.environ)
environment['JAVA_HOME'] = '/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home'
environment['PATH'] = '/opt/homebrew/Homebrew/opt/mysql-client/bin:/opt/homebrew/Homebrew/opt/gnu-getopt/bin:' + environment['JAVA_HOME'] + '/bin:/opt/homebrew/Homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'
for key in ('http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'all_proxy', 'MYSQL_PWD'):
    environment.pop(key, None)
def sql(query):
    result = subprocess.run(['mysql', '--protocol=TCP', '-h127.0.0.1', f'-P{plan["query_port"]}', '-uroot',
        '--connect-timeout=2', '--batch', '-e', query], env=environment, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout
def start(kind):
    pidfile = runtime / kind / 'bin' / (kind + '.pid')
    if pidfile.exists():
        pid = int(pidfile.read_text().strip())
        existing = subprocess.run(['ps', 'eww', '-p', str(pid), '-o', 'command='], capture_output=True, text=True).stdout
        if existing.strip():
            assert str(runtime / kind) in existing, 'Recorded PID belongs to a different process'
            print('Reusing owned isolated process', role, kind, pid, flush=True)
            return
    keys = ('query_port', 'http_port', 'rpc_port', 'edit_port') if kind == 'fe' else ('heartbeat_port', 'web_port', 'brpc_port', 'be_port')
    for key in keys:
        with socket.socket() as connection:
            connection.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            connection.bind(('127.0.0.1', plan[key]))
    script = runtime / kind / 'bin' / ('start_fe.sh' if kind == 'fe' else 'start_be.sh')
    with (base / f'{kind}-{int(time.time())}-start.log').open('x') as log:
        subprocess.run(['/bin/bash', str(script), '--daemon'], env=environment, stdout=log, stderr=subprocess.STDOUT, check=True)
    print('Started isolated', role, kind, flush=True)
def stop(kind):
    pidfile = runtime / kind / 'bin' / (kind + '.pid')
    if not pidfile.exists():
        return
    pid = int(pidfile.read_text().strip())
    check = subprocess.run(['ps', 'eww', '-p', str(pid), '-o', 'command='], capture_output=True, text=True)
    if not check.stdout.strip():
        return
    if str(runtime / kind) not in check.stdout:
        raise RuntimeError('Refusing to signal a process outside this isolated runtime')
    os.kill(pid, signal.SIGTERM)
    for _ in range(60):
        check = subprocess.run(['ps', '-p', str(pid), '-o', 'state='], capture_output=True, text=True)
        if not check.stdout.strip() or check.stdout.strip().startswith('Z'):
            pidfile.unlink(missing_ok=True)
            print('Stopped isolated', role, kind, flush=True)
            return
        time.sleep(0.5)
    check = subprocess.run(['ps', 'eww', '-p', str(pid), '-o', 'command='], capture_output=True, text=True)
    if str(runtime / kind) not in check.stdout:
        raise RuntimeError('PID identity changed during graceful shutdown')
    os.kill(pid, signal.SIGKILL)
    print('Forced stop after graceful timeout for owned isolated process', role, kind, pid, flush=True)
    pidfile.unlink(missing_ok=True)
def ready():
    for _ in range(45):
        try:
            version = sql('SHOW FRONTENDS')
            break
        except RuntimeError:
            time.sleep(1)
    else:
        raise RuntimeError('Isolated FE did not become ready')
    backends = sql('SHOW BACKENDS')
    if f'\t{plan["heartbeat_port"]}\t' not in backends:
        sql(f'ALTER SYSTEM ADD BACKEND "127.0.0.1:{plan["heartbeat_port"]}"')
    for _ in range(120):
        try:
            backends = sql('SHOW BACKENDS')
            rows = backends.strip().splitlines()
            fields = rows[0].split('\t')
            records = [dict(zip(fields, row.split('\t'))) for row in rows[1:]]
            if len(records) == 1 and records[0].get('Alive') == 'true':
                disk_info = sql(f"SHOW PROC '/backends/{records[0]['BackendId']}'")
                disk_lines = disk_info.strip().splitlines()
                if len(disk_lines) < 2:
                    time.sleep(1)
                    continue
                with urllib.request.urlopen(f'http://127.0.0.1:{plan["web_port"]}/api/health', timeout=2) as response:
                    health = response.read().decode()
                report = {'phase': plan['phase'], 'fe_version': version, 'backends': records,
                          'be_health': health, 'observed_at': time.time(),
                          'query_port': plan['query_port'], 'main_services_touched': False}
                report['backend_disk_info'] = disk_info
                (base / f'{plan["phase"]}-live-topology.json').write_text(json.dumps(report, indent=2) + '\n')
                print(json.dumps(report), flush=True)
                return
        except Exception:
            pass
        time.sleep(1)
    raise RuntimeError('Isolated BE did not become ready')

if action == 'start':
    start('fe')
    start('be')
    ready()
elif action == 'ready':
    ready()
elif action == 'run':
    for path, expected in plan['test_sha256'].items():
        assert hashlib.sha256((base / 'frozen-test' / path).read_bytes()).hexdigest() == expected
    phase = plan['phase']
    started = time.time()
    with (base / f'{phase}-regression.log').open('x') as log:
        result = subprocess.run(plan['runner_command'], cwd=plan['repo'], env=environment,
                                stdout=log, stderr=subprocess.STDOUT)
    report = {'phase': phase, 'exit_code': result.returncode, 'command': plan['runner_command'],
              'test_sha256': plan['test_sha256'], 'started_at': started, 'finished_at': time.time(),
              'log_sha256': hashlib.sha256((base / f'{phase}-regression.log').read_bytes()).hexdigest()}
    (base / f'{phase}-execution.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'phase': phase, 'exit_code': result.returncode, 'elapsed_seconds': time.time() - started}), flush=True)
elif action == 'deploy-after':
    assert plan['phase'] == 'before'
    module = 'be' if role == 'be' else 'fe'
    stop(module)
    deployed = runtime / module / 'lib' / ('doris_be' if module == 'be' else 'doris-fe.jar')
    assert deployed.is_symlink()
    binary = base / 'build' / ('doris_be' if module == 'be' else 'doris-fe.after.jar')
    assert binary.exists()
    replacement = deployed.with_suffix(deployed.suffix + '.next')
    replacement.symlink_to(binary)
    os.replace(replacement, deployed)
    plan['phase'] = 'after'
    (base / 'runtime-plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    start(module)
    ready()
elif action == 'stop':
    stop('be')
    stop('fe')
elif action in {'cycle', 'after-cycle'}:
    def invoke(step):
        subprocess.run([sys.executable, str(Path(__file__).resolve()), role, step], env=environment, check=True)
    try:
        invoke('start')
        if action == 'cycle' and not (base / 'before-execution.json').exists():
            invoke('run')
        observed = json.loads((base / 'before-execution.json').read_text())
        before_log = (base / 'before-regression.log').read_text()
        expected_signal = 'Division of minimal signed number by minus one' if role == 'be' else 'equalsIgnoreCase("YES")'
        assert observed['exit_code'] != 0 and expected_signal in before_log, 'Baseline did not fail on the authored defect assertion'
        print('Expected baseline defect failure observed', role, flush=True)
        if action == 'cycle':
            invoke('deploy-after')
        else:
            assert plan['phase'] == 'after'
        invoke('run')
        after = json.loads((base / 'after-execution.json').read_text())
        assert observed['command'] == after['command'] and observed['test_sha256'] == after['test_sha256']
        assert after['exit_code'] == 0, 'After regression failed; preserve evidence, do not rewrite source'
        (base / 'cycle-result.json').write_text(json.dumps({'status': 'runtime_pair_passed',
            'same_command': True, 'same_tests': True, 'before_exit': observed['exit_code'], 'after_exit': after['exit_code'],
            'main_services_touched': False}, indent=2) + '\n')
        print('Runtime pair passed', role, flush=True)
        subprocess.run([sys.executable, str(temporary / 'formalize_runtime_pair.py'), role], env=environment, check=True)
    finally:
        invoke('stop')
else:
    raise ValueError(action)
