from pathlib import Path
import hashlib
import json
import os
import shutil
import sys

temporary = Path(__file__).resolve().parent
role = sys.argv[1]
attempt = os.environ.get('RUNTIME_VALIDATION_ATTEMPT', '')
assert not attempt or attempt == 'environment-retry-1'
base = temporary / 'runtime-validation' / attempt / role if attempt else temporary / 'runtime-validation' / role
runtime = base / 'runtime'
assert not runtime.exists()
runtime.mkdir()
old41 = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.14.1-development/runtime41')
old40source = Path('/Users/kingstar158/workspace/doris/doris_4.0_fe_historical')
old40be = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/fe-matching-runtime/be')
inventory = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory')
if role == 'be':
    repo = temporary / 'be-baseline'
    fe_lib = old41 / 'fe/lib'
    fe_bin = old41 / 'fe/bin'
    be_old = old41 / 'be'
    fe_jar = fe_lib / 'doris-fe.jar'
    be_binary = inventory / 'be/output/lib/doris_be'
    query, http, rpc, edit, heartbeat, web, brpc, be_port = 49330, 48330, 49320, 49310, 49450, 48440, 48460, 49460
    required = ['regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy']
    suites, directories = 'test_mod', 'query_p0/sql_functions/math_functions'
    commit = '5dbec55b399c2c4323f565bb2c6745cacb574416'
else:
    repo = temporary / 'fe-baseline'
    fe_lib = old40source / 'fe/fe-core/target/lib'
    fe_bin = old40source / 'bin'
    be_old = old40be
    fe_jar = base / 'build/doris-fe.before.jar'
    be_binary = be_old / 'lib/doris_be'
    query, http, rpc, edit, heartbeat, web, brpc, be_port = 59330, 58330, 59320, 59310, 59450, 58440, 58460, 59460
    required = ['regression-test/suites/ddl_p0/test_create_view_nereids.groovy',
                'regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy']
    suites, directories = 'test_create_view_nereids,create_view_star_except_and_cast_to_sql', 'ddl_p0,view_p0'
    commit = 'f8a40ad95cc9314d133f9ab50dc6e9d93bba7f53'
for kind, source_bin in [('fe', fe_bin), ('be', be_old / 'bin')]:
    node = runtime / kind
    node.mkdir()
    shutil.copytree(source_bin, node / 'bin', ignore=shutil.ignore_patterns('*.pid', '*.out'))
    for directory in ('conf', 'lib', 'log', 'storage' if kind == 'be' else 'doris-meta'):
        (node / directory).mkdir()
for path in fe_lib.iterdir():
    if path.name != 'doris-fe.jar':
        (runtime / 'fe/lib' / path.name).symlink_to(path, target_is_directory=path.is_dir())
(runtime / 'fe/lib/doris-fe.jar').symlink_to(fe_jar)
for path in (be_old / 'lib').iterdir():
    if path.name == 'doris_be':
        continue
    target = runtime / 'be/lib' / path.name
    if path.name in {'udf', 'small_file'} and path.is_dir():
        shutil.copytree(path, target)
    else:
        target.symlink_to(path, target_is_directory=path.is_dir())
(runtime / 'be/lib/doris_be').symlink_to(be_binary)
jdk = '/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home'
(runtime / 'fe/conf/fe.conf').write_text(f'''JAVA_HOME={jdk}
JAVA_OPTS_FOR_JDK_17="-Xmx2g -Xms512m -Dfile.encoding=UTF-8 -Djavax.security.auth.useSubjectCredsOnly=false --add-opens=java.base/java.lang=ALL-UNNAMED --add-opens=java.base/java.nio=ALL-UNNAMED --add-opens=java.base/sun.nio.ch=ALL-UNNAMED"
http_port={http}
rpc_port={rpc}
query_port={query}
edit_log_port={edit}
arrow_flight_sql_port=-1
priority_networks=127.0.0.1/32
meta_dir={runtime}/fe/doris-meta
''')
(runtime / 'be/conf/be.conf').write_text(f'''JAVA_HOME={jdk}
JAVA_OPTS="-Xmx512m -Dlog4j2.formatMsgNoLookups=true --add-opens=java.base/java.lang=ALL-UNNAMED --add-opens=java.base/java.nio=ALL-UNNAMED"
be_port={be_port}
webserver_port={web}
heartbeat_service_port={heartbeat}
brpc_port={brpc}
arrow_flight_sql_port=-1
priority_networks=127.0.0.1/32
mem_limit=2G
pipeline_executor_size=4
storage_root_path={runtime}/be/storage
enable_java_support=true
''')
frozen = base / 'frozen-test'
hashes = {}
for suite in required:
    relative = suite.removeprefix('regression-test/suites/').removesuffix('.groovy')
    golden = f'regression-test/data/{relative}.out'
    for path in (suite, golden):
        target = frozen / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo / path, target)
        hashes[path] = hashlib.sha256(target.read_bytes()).hexdigest()
if role == 'fe':
    relative = 'regression-test/suites/javaudf_p0/jars/java-udf-case-jar-with-dependencies.jar'
    target = frozen / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(old40source / relative, target)
    hashes[relative] = hashlib.sha256(target.read_bytes()).hexdigest()
config = base / 'regression-conf.groovy'
config.write_text(f'''defaultDb = "regression_test"
jdbcUrl = "jdbc:mysql://127.0.0.1:{query}/?useLocalSessionState=true&allowLoadLocalInfile=true&zeroDateTimeBehavior=round"
targetJdbcUrl = jdbcUrl
jdbcUser = "root"
jdbcPassword = ""
feHttpAddress = "127.0.0.1:{http}"
feHttpUser = "root"
feHttpPassword = ""
feSourceThriftAddress = "127.0.0.1:{rpc}"
feTargetThriftAddress = feSourceThriftAddress
suitePath = "{frozen}/regression-test/suites"
dataPath = "{frozen}/regression-test/data"
pluginPath = "{repo}/regression-test/plugins"
realDataPath = "{repo}/regression-test/realdata"
sslCertificatePath = "{repo}/regression-test/ssl_default_certificate"
testGroups = ""
testSuites = ""
testDirectories = ""
excludeGroups = ""
excludeSuites = ""
excludeDirectories = ""
excludeDockerTest = true
suites = {{}}
''')
runner_jar = inventory / 'output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar' if role == 'be' else old40source / 'output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar'
if not runner_jar.exists() and role == 'fe':
    runner_jar = old40source / 'regression-test/framework/target/regression-test-1.0-SNAPSHOT.jar'
assert runner_jar.exists(), runner_jar
command = [jdk + '/bin/java', '--add-opens=java.base/java.nio=ALL-UNNAMED', '--add-opens=java.base/java.lang=ALL-UNNAMED',
    f'-DDORIS_HOME={repo}', f'-DLOG_PATH={base}/runner-logs', '-Dfile.encoding=UTF-8',
    f'-Dlogback.configurationFile={repo}/regression-test/conf/logback.xml', '-jar', str(runner_jar),
    '-cf', str(config), '-d', directories, '-s', suites]
manifest = {'role': role, 'runtime': str(runtime), 'repo': str(repo), 'baseline_commit': commit,
            'query_port': query, 'http_port': http, 'rpc_port': rpc, 'edit_port': edit,
            'heartbeat_port': heartbeat, 'web_port': web, 'brpc_port': brpc, 'be_port': be_port,
            'test_sha256': hashes, 'runner_command': command,
            'runner_jar_sha256': hashlib.sha256(runner_jar.read_bytes()).hexdigest(),
            'phase': 'before', 'main_services_touched': False}
(base / 'runtime-plan.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps({'role': role, 'runtime': str(runtime), 'query_port': query, 'heartbeat_port': heartbeat}))
