from pathlib import Path
import hashlib
import json
import os
import re
import resource
import shutil
import signal
import socket
import subprocess
import time
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
ORIGINAL = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.14.1-development/native-output')
OUT = BASE / '69490-baseline'
OUT.mkdir()
RUNTIME = OUT / 'runtime'
RUNTIME.mkdir()
PORTS = [62000, 62020, 62030, 62010, 62060, 62040, 62050, 62070, 62080]
MYSQL = '/opt/homebrew/Homebrew/opt/mysql-client/bin/mysql'
JDK = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
env = dict(os.environ, JAVA_HOME=JDK)
env['PATH'] = JDK + '/bin:/opt/homebrew/Homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'
for key in ('http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'all_proxy'):
    env.pop(key, None)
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
    with (OUT / name).open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

def event(kind, **fields):
    value = {'time': datetime.now(timezone.utc).isoformat(), 'event': kind, **fields}
    with (OUT / 'lifecycle.jsonl').open('a') as stream:
        stream.write(json.dumps(value) + '\n')
    print(json.dumps(value), flush=True)

def members(group):
    return [line for line in subprocess.check_output(['ps', '-axo', 'pid=,pgid=,command='], text=True).splitlines()
            if len(line.split(None, 2)) == 3 and int(line.split(None, 2)[1]) == group]

def limits():
    _, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (min(65536, hard), hard))

def start(component):
    stream = (OUT / f'{component}-launcher.log').open('xb')
    streams.append(stream)
    command = ['/bin/bash', str(RUNTIME / component / 'bin' / ('start_fe.sh' if component == 'fe' else 'start_be.sh'))]
    proc = subprocess.Popen(command, cwd=RUNTIME / component, env=env, stdout=stream, stderr=subprocess.STDOUT,
        start_new_session=True, preexec_fn=limits)
    processes[component] = proc
    groups.append(proc.pid)
    event('owned_process_started', component=component, pgid=proc.pid, command=command)

def stop(component):
    proc = processes.get(component)
    if not proc:
        return
    proc.poll()
    current = [line for line in members(proc.pid) if not line.endswith('<defunct>')]
    if current:
        assert any(str(RUNTIME / component) in line for line in current), 'identity mismatch; no signal'
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    try:
        proc.wait(timeout=35)
    except subprocess.TimeoutExpired:
        assert any(str(RUNTIME / component) in line for line in members(proc.pid)), 'identity mismatch; no signal'
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait(timeout=10)
    deadline = time.monotonic() + 15
    while members(proc.pid) and time.monotonic() < deadline:
        time.sleep(0.5)
    event('owned_process_stopped', component=component, pgid=proc.pid, returncode=proc.returncode)

def sql(statement, database=None):
    command = [MYSQL, '--protocol=TCP', '--connect-timeout=3', '-h127.0.0.1', '-P62030', '-uroot', '--batch', '--raw']
    if database:
        command.append(database)
    command += ['-e', statement]
    return subprocess.run(command, env=env, capture_output=True, text=True, timeout=30)

try:
    for port in PORTS:
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('127.0.0.1', port))
    assert sha(ORIGINAL / 'fe/lib/doris-fe.jar') == '686d84118a7ab2330c129bac00013115ec2daabf11f5c2f6474324bf8a99d996'
    assert sha(ORIGINAL / 'be/lib/doris_be') == 'e818d6ac5d3a5426a8d2b85a70c3afb26604a83f8b766d6cb737788fadd714b1'
    save('authorization.json', {'verbatim': '授权隔离基线复现', 'scope': 'New isolated baseline FE/BE lifecycle, temporary tables, original frozen SQL. No source edits/Candidate/patch/main services.'})
    copies = []
    for component, names in (('fe', ('bin', 'lib', 'plugins', 'webroot', 'mysql_ssl_default_certificate')),
                              ('be', ('bin', 'lib', 'plugins', 'dict', 'www'))):
        target = RUNTIME / component
        target.mkdir()
        for name in names:
            command = ['/bin/cp', '-cR', str(ORIGINAL / component / name), str(target / name)]
            subprocess.run(command, check=True, capture_output=True)
            copies.append(command)
        shutil.copytree(ORIGINAL / component / 'conf', target / 'conf', ignore=shutil.ignore_patterns('fe.conf', 'be.conf'))
        (target / 'log').mkdir()
        (target / ('doris-meta' if component == 'fe' else 'storage')).mkdir()
    (RUNTIME / 'fe/conf/fe.conf').write_text(f'''JAVA_HOME={JDK}
JAVA_OPTS_FOR_JDK_17="-Xmx2g -Xms512m -Dfile.encoding=UTF-8 --add-opens=java.base/java.lang=ALL-UNNAMED --add-opens=java.base/java.nio=ALL-UNNAMED --add-opens=java.base/sun.nio.ch=ALL-UNNAMED"
http_port=62000
rpc_port=62020
query_port=62030
edit_log_port=62010
arrow_flight_sql_port=-1
priority_networks=127.0.0.1/32
meta_dir={RUNTIME}/fe/doris-meta
''')
    (RUNTIME / 'be/conf/be.conf').write_text(f'''JAVA_HOME={JDK}
JAVA_OPTS="-Xmx1024m --add-opens=java.base/java.lang=ALL-UNNAMED --add-opens=java.base/java.nio=ALL-UNNAMED"
be_port=62060
webserver_port=62040
heartbeat_service_port=62050
brpc_port=62070
arrow_flight_sql_port=62080
priority_networks=127.0.0.1/32
mem_limit=2G
storage_root_path={RUNTIME}/be/storage
enable_java_support=true
''')
    issue = ROOT / 'evaluation/evidence/development-2026-10-24-two-families-v1/audit/issue-69490.json'
    selection = ROOT / 'evaluation/evidence/0.17.0/review-consumption-202bab2-v1/development-69490-41-v4/review-selection.json'
    body = json.loads(issue.read_bytes())['body']
    queries = re.findall(r'SELECT a\.k FROM a\nWHERE .*?;', body, re.S)
    assert len(queries) == 3
    assertions = json.loads(selection.read_bytes())['test_reviews'][0]['planned_assertions']
    assert len(assertions) == 8
    frozen = [{'id': f'original_{i+1}', 'sql': query, 'expected_rows': expected} for i, (query, expected) in enumerate(zip(queries, [[['1']], [], [['2']]]))]
    frozen += [{'id': item['tag'], 'sql': item['sql'], 'expected_rows': item['expected_rows']} for item in assertions]
    save('frozen-queries.json', {'issue_sha256': sha(issue), 'review_selection_sha256': sha(selection), 'queries': frozen,
        'environment_adaptation': 'Dedicated database; identical column definitions/data with replication_num=1 for one isolated BE; SELECT statements unchanged.'})
    save('baseline-binding.json', {'commit': '5dbec55b399c2c4323f565bb2c6745cacb574416', 'version': '4.1.4.1',
        'fe_jar_sha256': sha(RUNTIME / 'fe/lib/doris-fe.jar'), 'be_sha256': sha(RUNTIME / 'be/lib/doris_be'),
        'source_artifacts': str(ORIGINAL), 'copies': copies, 'baseline_unpatched': True, 'ports': PORTS,
        'historical_provenance': str(ROOT / 'evaluation/evidence/0.17.0/runtime-v6-7961245-v1/provenance/original-baseline-runtime-proof.json')})
    start('fe')
    deadline = time.monotonic() + 150
    while time.monotonic() < deadline:
        assert processes['fe'].poll() is None, 'FE exited'
        result = sql('SHOW FRONTENDS')
        if result.returncode == 0:
            assert '5dbec55b' in result.stdout
            save('frontends.json', {'stdout': result.stdout})
            break
        time.sleep(2)
    else:
        raise RuntimeError('FE timeout')
    start('be')
    result = sql('ALTER SYSTEM ADD BACKEND "127.0.0.1:62050"')
    assert result.returncode == 0, result.stderr
    deadline = time.monotonic() + 100
    while time.monotonic() < deadline:
        assert processes['be'].poll() is None, 'BE exited'
        result = sql('SHOW BACKENDS')
        lines = result.stdout.splitlines()
        if result.returncode == 0 and len(lines) == 2:
            backend = dict(zip(lines[0].split('\t'), lines[1].split('\t')))
            if backend.get('Alive') == 'true':
                assert backend['Host'] == '127.0.0.1' and backend['HeartbeatPort'] == '62050' and '5dbec55b' in backend['Version']
                save('backends.json', {'stdout': result.stdout})
                break
        time.sleep(2)
    else:
        raise RuntimeError('BE timeout')
    database = 'v017_69490_baseline_only'
    assert sql('CREATE DATABASE ' + database).returncode == 0
    for a, b in (('a', 'b'), ('review_limit_a', 'review_limit_b')):
        statements = [f"CREATE TABLE {a}(k INT, x INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1 PROPERTIES('replication_num'='1')",
            f"CREATE TABLE {b}(k INT, v INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1 PROPERTIES('replication_num'='1')",
            f'INSERT INTO {a} VALUES (1,100),(2,300)', f'INSERT INTO {b} VALUES (1,100),(1,200),(2,300)']
        for statement in statements:
            result = sql(statement, database)
            assert result.returncode == 0, result.stderr
    observations = []
    for item in frozen:
        result = sql('SET enable_fallback_to_original_planner=false; SET enable_nereids_planner=true; ' + item['sql'], database)
        rows = [line.split('\t') for line in result.stdout.splitlines()[1:]] if result.returncode == 0 else []
        status = 'semantic_match' if result.returncode == 0 and rows == item['expected_rows'] else ('wrong_result' if result.returncode == 0 else 'query_rejected')
        observation = {**item, 'returncode': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr,
            'actual_rows': rows if result.returncode == 0 else None, 'status': status}
        save(item['id'] + '.json', observation)
        observations.append(observation)
        event('query_observed', id=item['id'], status=status, actual_rows=observation['actual_rows'], error=result.stderr[:350])
    result = sql('DROP DATABASE ' + database)
    save('database-cleanup.json', {'returncode': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr})
    assert result.returncode == 0
    save('baseline-result.json', {'status': 'baseline_behavior_observed_requires_review', 'baseline_commit': '5dbec55b399c2c4323f565bb2c6745cacb574416',
        'observations': observations, 'wrong_result_count': sum(x['status'] == 'wrong_result' for x in observations),
        'query_rejected_count': sum(x['status'] == 'query_rejected' for x in observations), 'source_or_test_edits': False,
        'candidate_generated': False, 'held_out': False, 'issue_verified': False})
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
    for port in PORTS:
        try:
            with socket.socket() as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind(('127.0.0.1', port))
            available.append(port)
        except OSError:
            pass
    save('shutdown-proof.json', {'owned_groups': groups, 'remaining_processes': [line for group in groups for line in members(group)],
        'ports_rebind_verified': available, 'expected_ports': PORTS, 'cleanup_errors': errors, 'main_services_signaled': False})
