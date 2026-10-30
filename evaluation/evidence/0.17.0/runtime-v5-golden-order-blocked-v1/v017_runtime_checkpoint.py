from pathlib import Path
import hashlib
import json
import shutil
import socket
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
OUT = Path('/private/tmp/cirrodata-v017-followup.f54BVy/v5-runtime-validation')
REPO = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
SOURCE_OUTPUT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.14.1-development/native-output')
DEST = ROOT / 'evaluation/evidence/0.17.0/runtime-v5-golden-order-blocked-v1'
assert not DEST.exists()
def sha(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            result.update(block)
    return result.hexdigest()
def load(path):
    return json.loads(path.read_bytes())
def dump(path, data):
    assert not path.exists()
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
build = load(OUT / 'build-proof.json')
assert sha(OUT / 'runtime/fe/lib/doris-fe.jar') == build['baseline_fe_jar_sha256']
assert sha(SOURCE_OUTPUT / 'fe/lib/doris-fe.jar') == build['baseline_fe_jar_sha256']
assert sha(SOURCE_OUTPUT / 'be/lib/doris_be') == build['baseline_be_sha256']
assert sha(OUT / 'doris-fe-candidate.jar') == build['candidate_fe_jar_sha256']
assert all(sha(OUT / name) == value for name, value in build['frozen_test_files'].items())
expected = load(Path('/private/tmp/cirrodata-v017-followup.f54BVy/v5-executor-apply-evidence/execution-after-apply/patch-execution-report.json'))
assert all(sha(REPO / entry['path']) == entry['sha256'] for entry in expected['after'])
assert subprocess.check_output(['git', 'diff', '--name-only'], cwd=REPO).decode().splitlines() == sorted(expected['patch']['paths'])
before = OUT / 'attempt-02/before-regression.log'
text = before.read_text()
assert "Missing output block for tag 'review_fold_rightmost'" in text
assert 'Test 1 suites, failed 1 suites, fatal 0 scripts, skipped 0 scripts' in text
command = [str(Path(build['jdk']) / 'bin/java'), '-cp',
    '/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar',
    'groovy.ui.GroovyMain', str(OUT / 'GoldenOrderProbe.groovy'),
    str(OUT / 'frozen-test/regression-test/data/function_p0/test_substring_index_columns.out')]
probe = subprocess.run(command, capture_output=True, text=True)
assert probe.returncode == 0, probe.stderr
(OUT / 'golden-order-probe.log').write_text(probe.stdout + probe.stderr)
observed = json.loads(probe.stdout)
assert observed['reviewedTagPresentInFreshIterator'] and not observed['reviewedTagReachableAfterExistingSqlBlocks']
assert observed['reviewedTagRowsInFreshIterator'] == [['']]
ports = [58030, 59020, 59030, 59010, 59060, 58040, 59050, 58060, 58050]
for port in ports:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', port))
processes = subprocess.check_output(['ps', '-axo', 'pid=,command='], text=True)
owned = [line for line in processes.splitlines() if str(OUT / 'runtime') in line and
         ('org.apache.doris.DorisFE' in line or '/lib/doris_be' in line or '/bin/start_fe.sh' in line or '/bin/start_be.sh' in line)]
assert not owned, owned
dump(OUT / 'shutdown-proof.json', {'owned_runtime_processes': owned, 'exclusive_ports_rebind_verified': ports,
    'main_services_signaled': False, 'only_owned_groups_terminated': [6327, 6732, 6965]})
citations = OUT / 'diagnostic-source'
citations.mkdir()
records = []
for relative, start, end, name in [
    ('regression-test/framework/src/main/groovy/org/apache/doris/regression/util/OutputUtils.groovy', 338, 385, 'sequential-tag-iterator'),
    ('regression-test/framework/src/main/groovy/org/apache/doris/regression/util/OutputUtils.groovy', 390, 410, 'empty-string-parser'),
    ('regression-test/framework/src/main/groovy/org/apache/doris/regression/suite/Suite.groovy', 1756, 1774, 'block-lookup-before-sql')]:
    source = REPO / relative
    data = ''.join(source.read_text().splitlines(keepends=True)[start-1:end])
    (citations / (name + '.txt')).write_text(data)
    records.append({'path': relative, 'line_start': start, 'line_end': end, 'file_sha256': sha(source),
        'excerpt_sha256': hashlib.sha256(data.encode()).hexdigest(), 'snapshot': name + '.txt'})
report = {'status': 'runtime_validation_blocked_by_candidate_golden_order', 'run_id': 'development-68716-41-v5',
    'baseline_commit': build['baseline_commit'], 'incremental_compile': 'passed',
    'build_proof_sha256': sha(OUT / 'build-proof.json'), 'candidate_fe_jar_sha256': build['candidate_fe_jar_sha256'],
    'baseline_deployed_fe_jar_sha256': sha(OUT / 'runtime/fe/lib/doris-fe.jar'),
    'candidate_fe_deployed': False, 'baseline_suite_exit': 1, 'baseline_log_sha256': sha(before),
    'fail_before_status': 'not_established_artifact_lookup_failure', 'pass_after_status': 'not_executed',
    'reviewed_assertion_sql_executed_before_blocker': False,
    'classification': 'test_coverage_missing / candidate golden execution-order incompatibility; not environment_blocked or proven production semantic failure',
    'diagnosis': 'Native OutputBlocksIterator consumes forward and drains unmatched blocks. New golden tags precede the three old sql blocks, while the suite executes the old sql queries first. Once those are matched, review_fold_rightmost is behind the iterator. A fresh iterator recognizes its one-empty-string row, so this is order, not missing bytes or invalid empty-row serialization.',
    'controlled_counterexample': observed, 'diagnostic_source': records,
    'first_setup_failure': 'SELECT VERSION() readiness depended on BE before its registration; controlled shutdown and separate attempt-02 retained.',
    'no_source_or_test_rewrite_after_failure': True, 'old_v4_v5_evidence_preserved': True,
    'isolated_services_stopped': True, 'main_services_touched': False, 'doris_commit_created': False,
    'doris_pushed': False, 'issue_verified': False, 'held_out_claim': False, 'release_ready_claim': False,
    'required_next_review': 'Generic Skills golden-order guard plus adjacent positive/negative tests; preserve v5 runtime failure. Any repaired Candidate/test must use a separately authorized new run and fresh review/Executor approvals, never post-execution automatic rewrite.'}
dump(OUT / 'runtime-checkpoint.json', report)
DEST.mkdir()
for name in ['01-javac.log', 'build-proof.json', 'runtime-copy-proof.json', 'runtime-failure.json',
             'lifecycle.jsonl', 'setup-retry-note.json', 'before-fe-launcher.log', 'regression-conf.groovy',
             'GoldenOrderProbe.groovy', 'golden-order-probe.log', 'shutdown-proof.json', 'runtime-checkpoint.json']:
    source = OUT / name
    if source.is_file():
        shutil.copy2(source, DEST / name)
for name in ['attempt-02', 'frozen-test', 'diagnostic-source']:
    shutil.copytree(OUT / name, DEST / name)
for component in ['fe', 'be']:
    dest = DEST / 'runtime' / component
    shutil.copytree(OUT / 'runtime' / component / 'log', dest / 'log')
    (dest / 'conf').mkdir()
    shutil.copy2(OUT / 'runtime' / component / 'conf' / f'{component}.conf', dest / 'conf' / f'{component}.conf')
for helper in ['/private/tmp/v017_runtime_build.py', '/private/tmp/v017_prepare_runtime.py',
               '/private/tmp/v017_run_runtime.py', '/private/tmp/v017_run_runtime_v2.py', __file__]:
    shutil.copy2(helper, DEST / Path(helper).name)
dump(DEST / 'archive-note.json', {'status': report['status'], 'classification': 'development; not held-out',
    'parent_apply_archive': '../executor-apply-v5-c7ca9a7-v1', 'large_artifacts': 'Candidate/base jars, BE binaries, runtime metadata/storage omitted; exact hashes and original paths retained in proof. Source/class-only incremental build, not full rebuild.',
    'paths': 'Original paths retained; local audit archive, not relocated executable run.',
    'no_automatic_source_rewrite': True, 'issue_verified': False, 'release_ready_claim': False})
files = {str(path.relative_to(DEST)): sha(path) for path in sorted(DEST.rglob('*')) if path.is_file()}
dump(DEST / 'manifest.json', {'status': report['status'], 'files': files, 'file_count': len(files)})
files['manifest.json'] = sha(DEST / 'manifest.json')
(DEST / 'SHA256SUMS').write_text(''.join(f'{value}  {key}\n' for key, value in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksum_entries': len(files), 'status': report['status']}, indent=2))
