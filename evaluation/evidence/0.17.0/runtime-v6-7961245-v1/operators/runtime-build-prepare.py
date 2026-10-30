from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import zipfile

BASE = Path(__file__).resolve().parent
OUT = BASE / 'runtime-v6-validation'
REPO = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41')
RUN = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay/runs/development-68716-41-v6')
ORIGINAL = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.14.1-development/native-output')
PROOF = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.14.1-development/formal-e07ea9e/runs/v0141-fe-source/test-runtime/test-runtime-preflight.json')
assert not OUT.exists()
OUT.mkdir()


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


save(OUT / 'authorization.json', {'source': 'explicit human agreement in current thread',
    'verbatim': '同意隔离环境编译、部署、启停，并执行同一测试的 fail-before/pass-after？',
    'authority': 'v6 isolated build/deploy/lifecycle and identical test verification only',
    'main_services_or_doris_commit_push_authorized': False})
execution = json.loads((RUN / 'patch-execution/patch-execution-report.json').read_bytes())
assert execution['status'] == 'applied' and execution['approval']['matched']
assert execution['approval']['expected_token'] == 'a69ab7fa09ed303914ff657a44a6bf12e09ee28126bae25661df37a06b674e85'
assert all(sha(REPO / item['path']) == item['sha256'] for item in execution['after'])
assert subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == '5dbec55b399c2c4323f565bb2c6745cacb574416'
assert subprocess.check_output(['git', '-C', str(REPO), 'diff', '--cached', '--name-only']) == b''
baseline = ORIGINAL / 'fe/lib/doris-fe.jar'
be = ORIGINAL / 'be/lib/doris_be'
assert sha(baseline) == '686d84118a7ab2330c129bac00013115ec2daabf11f5c2f6474324bf8a99d996'
assert sha(be) == 'e818d6ac5d3a5426a8d2b85a70c3afb26604a83f8b766d6cb737788fadd714b1'
jdk = Path(subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip())
source = REPO / 'fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java'
classes = OUT / 'compiled-classes'
classes.mkdir()
command = [str(jdk / 'bin/javac'), '-proc:none', '--release', '17', '-encoding', 'UTF-8',
           '-cp', str(ORIGINAL / 'fe/lib/*'), '-d', str(classes), str(source)]
with (OUT / '01-javac.log').open('x') as stream:
    result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
assert result.returncode == 0, 'retain compile failure; do not rewrite Candidate'
generated = {p.relative_to(classes).as_posix(): p for p in classes.rglob('*.class')}
assert set(generated) == {'org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.class'}
candidate = OUT / 'doris-fe-candidate.jar'
with zipfile.ZipFile(baseline) as before, zipfile.ZipFile(candidate, 'w') as after:
    for entry in before.infolist():
        after.writestr(entry, generated[entry.filename].read_bytes() if entry.filename in generated else before.read(entry.filename))
with zipfile.ZipFile(baseline) as before, zipfile.ZipFile(candidate) as after:
    assert before.namelist() == after.namelist()
    changed = [name for name in before.namelist() if before.read(name) != after.read(name)]
    assert set(changed) == set(generated)
frozen = OUT / 'frozen-test/regression-test'
for relative in ('suites/function_p0/test_substring_index_columns.groovy', 'data/function_p0/test_substring_index_columns.out'):
    target = frozen / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO / 'regression-test' / relative, target)
save(OUT / 'build-proof.json', {'status': 'incremental_compile_and_jar_check_pass',
    'method': 'JDK17 javac of the approved FE source against exact baseline dependencies; only StringArithmetic.class replaced, not a full Maven rebuild',
    'baseline_commit': '5dbec55b399c2c4323f565bb2c6745cacb574416',
    'source': str(source), 'source_sha256': sha(source), 'execution_report_sha256': sha(RUN / 'patch-execution/patch-execution-report.json'),
    'baseline_fe_jar_sha256': sha(baseline), 'candidate_fe_jar_sha256': sha(candidate),
    'baseline_be_sha256': sha(be), 'changed_jar_entries': changed, 'jdk': str(jdk),
    'jdk_version': subprocess.check_output([str(jdk / 'bin/javac'), '-version'], stderr=subprocess.STDOUT).decode(),
    'compile_command': command, 'baseline_runtime_proof': str(PROOF), 'baseline_runtime_proof_sha256': sha(PROOF),
    'frozen_test_files': {p.relative_to(OUT).as_posix(): sha(p) for p in frozen.rglob('*') if p.is_file()},
    'applied_files_sha256': {item['path']: item['sha256'] for item in execution['after']},
    'runtime_verified': False})
runtime = OUT / 'runtime'
runtime.mkdir()
copy_commands = []
for component, directories in (('fe', ('bin', 'lib', 'plugins', 'webroot', 'mysql_ssl_default_certificate')),
                               ('be', ('bin', 'lib', 'plugins', 'dict', 'www'))):
    target = runtime / component
    target.mkdir()
    for name in directories:
        copy_command = ['/bin/cp', '-cR', str(ORIGINAL / component / name), str(target / name)]
        copy_commands.append(copy_command)
        result = subprocess.run(copy_command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert result.returncode == 0, result.stderr.decode()
    shutil.copytree(ORIGINAL / component / 'conf', target / 'conf', ignore=shutil.ignore_patterns('fe.conf', 'be.conf'))
    (target / 'log').mkdir()
    (target / ('doris-meta' if component == 'fe' else 'storage')).mkdir()
with (runtime / 'fe/conf/fe.conf').open('x') as stream:
    stream.write(f'''JAVA_HOME={jdk}
JAVA_OPTS_FOR_JDK_17="-Xmx2g -Xms512m -Dfile.encoding=UTF-8 -Djavax.security.auth.useSubjectCredsOnly=false --add-opens=java.base/java.lang=ALL-UNNAMED --add-opens=java.base/java.nio=ALL-UNNAMED --add-opens=java.base/sun.nio.ch=ALL-UNNAMED"
http_port=60030
rpc_port=61020
query_port=61030
edit_log_port=61010
arrow_flight_sql_port=-1
priority_networks=127.0.0.1/32
meta_dir={runtime}/fe/doris-meta
''')
with (runtime / 'be/conf/be.conf').open('x') as stream:
    stream.write(f'''JAVA_HOME={jdk}
JAVA_OPTS="-Xmx1024m -Dlog4j2.formatMsgNoLookups=true --add-opens=java.base/java.lang=ALL-UNNAMED --add-opens=java.base/java.nio=ALL-UNNAMED"
be_port=61060
webserver_port=60040
heartbeat_service_port=61050
brpc_port=60060
arrow_flight_sql_port=60050
priority_networks=127.0.0.1/32
mem_limit=2G
storage_root_path={runtime}/be/storage
enable_java_support=true
''')
with (OUT / 'regression-conf.groovy').open('x') as stream:
    stream.write(f'''defaultDb = "regression_test"
jdbcUrl = "jdbc:mysql://127.0.0.1:61030/?useLocalSessionState=true&allowLoadLocalInfile=true&zeroDateTimeBehavior=round"
targetJdbcUrl = jdbcUrl
jdbcUser = "root"
jdbcPassword = ""
feHttpAddress = "127.0.0.1:60030"
feHttpUser = "root"
feHttpPassword = ""
feSourceThriftAddress = "127.0.0.1:61020"
feTargetThriftAddress = feSourceThriftAddress
suitePath = "{frozen}/suites"
dataPath = "{frozen}/data"
pluginPath = "${{DORIS_HOME}}/regression-test/plugins"
realDataPath = "${{DORIS_HOME}}/regression-test/realdata"
sslCertificatePath = "${{DORIS_HOME}}/regression-test/ssl_default_certificate"
testGroups = ""
testSuites = ""
testDirectories = ""
excludeGroups = ""
excludeSuites = ""
excludeDirectories = ""
excludeDockerTest = true
suites = {{}}
''')
save(OUT / 'runtime-copy-proof.json', {'method': 'APFS CoW baseline install copies; fresh configs/logs/metadata/storage, no old runtime state',
    'runtime': str(runtime), 'copy_commands': copy_commands, 'baseline_artifacts': str(ORIGINAL),
    'ports': [60030,61020,61030,61010,61060,60040,61050,60060,60050]})
print(json.dumps({'status': 'compiled_and_fresh_runtime_prepared', 'output': str(OUT),
    'candidate_fe_sha256': sha(candidate), 'services_started': False}, indent=2))
