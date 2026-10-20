from pathlib import Path
import hashlib
import json
import shutil
import subprocess

base = Path(__file__).resolve().parent
project = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
output = project / 'evaluation/evidence/0.16.0/fe-be-v4-issue-verified-a636bf3-v4'
assert not output.exists()
assert not subprocess.check_output(['git', '-C', str(base / 'control'), 'status', '--porcelain'])
assert not subprocess.check_output(['git', '-C', str(project), 'diff', '--name-only', 'HEAD', '--',
    'scripts', 'cirrodata_skills', 'schemas', 'skills', 'Makefile'])
output.mkdir()
def sha(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1048576), b''):
            result.update(chunk)
    return result.hexdigest()
def copy(source, relative):
    destination = output / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
def check_stopped(runtime):
    stopped = []
    for kind in ('fe', 'be'):
        node = runtime / kind
        pidfile = node / 'bin' / (kind + '.pid')
        if pidfile.exists():
            pid = pidfile.read_text().strip()
            process = subprocess.run(['ps', 'eww', '-p', pid, '-o', 'command='], text=True, capture_output=True).stdout
            assert str(node) not in process, 'Owned isolated node still running: ' + str(node)
        stopped.append(str(node))
    return stopped
cases = []
for role, name, run_id in [('fe', 'fe', 'v016-fe-nullable-test-review-v4'),
                            ('be', 'be-v4', 'v016-be-modulo-test-review-v4')]:
    workspace = base / name
    run = workspace / 'runs' / run_id
    runtime_base = base / ('runtime-validation/environment-retry-1/fe' if role == 'fe' else 'runtime-validation/be')
    plan = json.loads((runtime_base / 'runtime-plan.json').read_text())
    repo = Path(plan['repo'])
    verifier = json.loads((run / 'patch-verification/patch-verification-report.json').read_text())
    tests = json.loads((run / 'test-runs/test-execution-report.json').read_text())
    execution = json.loads((run / 'patch-execution/patch-execution-report.json').read_text())
    build = json.loads((runtime_base / 'build/build-proof.json').read_text())
    before = json.loads((runtime_base / 'before-execution.json').read_text())
    after = json.loads((runtime_base / 'after-execution.json').read_text())
    assert verifier['status'] == 'issue_verified' and tests['regression_lifecycle']['status'] == 'captured'
    assert tests['summary']['failed'] == 0 and tests['summary']['passed'] == (2 if role == 'fe' else 1)
    assert before['exit_code'] == 1 and after['exit_code'] == 0
    assert before['command'] == after['command'] and before['test_sha256'] == after['test_sha256']
    assert build['patch_sha256'] == execution['patch']['sha256']
    assert sha(runtime_base / 'before-regression.log') == before['log_sha256']
    assert sha(runtime_base / 'after-regression.log') == after['log_sha256']
    for item in execution['after']:
        assert sha(repo / item['path']) == item['sha256']
    for relative, expected in plan['test_sha256'].items():
        assert sha(runtime_base / 'frozen-test' / relative) == expected
    modified = subprocess.check_output(['git', '-C', str(repo), 'diff', '--name-only'], text=True).splitlines()
    head = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
    assert head == plan['baseline_commit'] and set(modified) == set(execution['patch']['paths'])
    stopped = check_stopped(Path(plan['runtime']))
    for path in run.rglob('*'):
        if path.is_file():
            copy(path, Path(role) / 'run' / path.relative_to(run))
    for path in runtime_base.rglob('*'):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(runtime_base)
        if relative.parts[0] in {'runtime', 'runner-logs', 'build'} or path.suffix == '.jar':
            continue
        copy(path, Path(role) / 'runtime' / relative)
    copy(runtime_base / 'build/build-proof.json', Path(role) / 'runtime/build/build-proof.json')
    for path in workspace.glob('*.log'):
        copy(path, Path(role) / 'logs' / path.name)
    cases.append({'role': role, 'run_id': run_id, 'original_workspace': str(workspace),
        'source_repo': str(repo), 'baseline_commit': head, 'modified_paths': modified,
        'patch_sha256': execution['patch']['sha256'], 'status': verifier['status'],
        'required_tests_passed': tests['summary']['passed'], 'exact_test_set': True,
        'same_command_and_test_hashes': True, 'before_exit_code': 1, 'after_exit_code': 0,
        'before_log_sha256': before['log_sha256'], 'after_log_sha256': after['log_sha256'],
        'build_method': build['method'], 'clean_full_rebuild': False,
        'verification_checks': verifier['checks'], 'stopped_nodes': stopped})
failed_base = base / 'runtime-validation/fe'
for relative in ('runtime-plan.json', 'regression-conf.groovy', 'before-execution.json', 'after-execution.json',
                 'before-regression.log', 'after-regression.log', 'before-live-topology.json', 'after-live-topology.json'):
    copy(failed_base / relative, Path('fe-first-environment-attempt') / relative)
for relative in ('runtime/fe/log/fe.log', 'runtime/be/log/be.INFO'):
    copy(failed_base / relative, Path('fe-first-environment-attempt') / relative)
check_stopped(failed_base / 'runtime')
assert 'doesn\'t have path info' in (failed_base / 'runtime/fe/log/fe.log').read_text()
assert 'Failed to find enough backend' in (failed_base / 'after-regression.log').read_text()
for name in ('build_v4.py', 'setup_runtime_v4.py', 'manage_isolated_validation.py', 'formalize_runtime_pair.py', 'archive_verified_runtime_v4.py'):
    copy(base / name, Path('orchestration') / name)
for pattern in ('*-v4-current-build.log', '*-v4-runtime-cycle.log', '*-v4-runtime-environment-retry-1.log'):
    for path in base.glob(pattern):
        copy(path, Path('logs') / path.name)
report = {'authoritative': False, 'purpose': 'historical_development_pair_fresh_verified_runtime_evidence',
    'control_commit': subprocess.check_output(['git', '-C', str(base / 'control'), 'rev-parse', 'HEAD'], text=True).strip(),
    'consumer_control_clean': True, 'primary_project_worktree_clean': False,
    'primary_product_runtime_code_unchanged': True, 'cases': cases,
    'verification_acceptance': 'FE and BE exact historical development cases issue_verified',
    'all_required_suites_passed': 3, 'all_owned_isolated_nodes_stopped': True,
    'main_services_touched': False, 'doris_commits_created': False, 'product_version_bumped': False,
    'independent_held_out': False, 'whole_branch_qualification_claim': False, 'release_ready_claim': False,
    'notes': ['Exact new FE/BE Executor approvals were consumed; applied file sets/hashes remain unchanged through runtime verification.',
        'Both before/after pairs use the same frozen current tests, golden bytes and batch runner command. Before uses accurate baseline binaries; after uses newly compiled approved source and matching baseline companions.',
        'Public run-selected-tests independently reran all exact required suites using bound per-suite commands. Before/after observations, log hashes, baseline and patch hashes are captured in report lineage; strict patch-verified passed.',
        'The first FE after run passed new metadata/value checks but lacked Backend disk-path registration after FE restart. It is retained as environment evidence, not semantic patch failure.',
        'FE environment retry uses a new runtime, meta/storage and immutable logs with the same Candidate/tests; readiness now waits for SHOW PROC disk rows as well as Alive. No source/test rewrite or additional Candidate attempt.',
        'Readiness adjustment is in the temporary orchestration helper only, not a released product feature.',
        'Builds are exact-baseline, hash-tracked incremental Java class-family replacement and C++ object/archive relinking, not full clean builds. Large runtime binaries/JARs and mutable databases are not archived; hashes and commands are.',
        'Previously frozen v3/v2 semantic failures, BE v3 preparation block and first predictions remain unchanged. These cases are development/post-correction qualification, not held-out generalization.',
        'No Doris commit, main service operation, product push, version bump, tag or release. Verification is complete but local-delivery/commit authorization was not requested.',
        'Archive is audit-only. Original caller workspaces retain authoritative bound artifacts and frozen logs.']}
(output / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
(output / 'SHA256SUMS').write_text(''.join(sha(path) + '  ' + path.relative_to(output).as_posix() + '\n'
    for path in sorted(output.rglob('*')) if path.is_file()))
print(output)
