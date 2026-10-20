from pathlib import Path
import hashlib
import json
import shutil
import subprocess

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
temporary = Path(__file__).resolve().parent
output = root / 'evaluation/evidence/0.16.0/runtime-regression-failed-a636bf3-v1'
assert not output.exists()
assert not subprocess.check_output(['git', '-C', str(root), 'diff', '--name-only', 'HEAD', '--',
    'scripts', 'cirrodata_skills', 'schemas', 'skills', 'Makefile'])
output.mkdir()
def copy(source, relative):
    target = output / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
records = []
for role, workspace, run_id in [('fe', temporary / 'formal-review-v3/fe', 'v016-fe-nullable-review-v3'),
                               ('be', temporary / 'formal-review-v2/be', 'v016-be-modulo-review-v2')]:
    run = workspace / 'runs' / run_id
    base = temporary / 'runtime-validation' / role
    plan = json.loads((base / 'runtime-plan.json').read_text())
    repo = Path(plan['repo'])
    execution = json.loads((run / 'patch-execution/patch-execution-report.json').read_text())
    verification = json.loads((run / 'patch-verification/patch-verification-report.json').read_text())
    assert execution['status'] == 'applied' and verification['status'] == 'validation_failed'
    assert subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip() == plan['baseline_commit']
    modified = subprocess.check_output(['git', '-C', str(repo), 'diff', '--name-only'], text=True).splitlines()
    assert set(modified) == set(execution['patch']['paths'])
    for item in execution['after']:
        assert hashlib.sha256((repo / item['path']).read_bytes()).hexdigest() == item['sha256']
    stopped = []
    for kind in ('fe', 'be'):
        node = Path(plan['runtime']) / kind
        pidfile = node / 'bin' / (kind + '.pid')
        if pidfile.exists():
            pid = pidfile.read_text().strip()
            live = subprocess.run(['ps', 'eww', '-p', pid, '-o', 'command='], text=True, capture_output=True).stdout
            assert str(node) not in live, f'Owned isolated {role}/{kind} still running'
        stopped.append(kind)
    before = json.loads((base / 'before-execution.json').read_text())
    after = json.loads((base / 'after-execution.json').read_text())
    assert before['exit_code'] != 0 and after['exit_code'] != 0
    assert before['command'] == after['command'] and before['test_sha256'] == after['test_sha256']
    for phase in ('before', 'after'):
        observed = before if phase == 'before' else after
        assert hashlib.sha256((base / f'{phase}-regression.log').read_bytes()).hexdigest() == observed['log_sha256']
    for path in base.rglob('*'):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(base)
        if relative.parts[0] in {'runtime', 'runner-logs'}:
            continue
        if relative.parts[0] == 'build' and relative.name != 'build-proof.json':
            continue
        copy(path, Path(role) / 'runtime' / relative)
    for directory in ('patch-execution', 'test-runtime', 'test-runs', 'patch-verification', 'validation'):
        for path in (run / directory).rglob('*'):
            if path.is_file():
                copy(path, Path(role) / 'run' / path.relative_to(run))
    for relative in ('run-manifest.json', 'repair-cycle-input.json', 'patch-apply/patch-edit-manifest.json',
                     'selected-tests-original.json', 'selected-tests-runtime.json'):
        copy(run / relative, Path(role) / 'run' / relative)
    records.append({'role': role, 'run_id': run_id, 'original_workspace': str(workspace),
        'repository_head': plan['baseline_commit'], 'modified_paths': modified,
        'executor_status': execution['status'], 'candidate_patch_sha256': execution['patch']['sha256'],
        'before_exit': before['exit_code'], 'after_exit': after['exit_code'],
        'same_test_command_and_hashes': True, 'verifier_status': verification['status'],
        'issue_verified': False, 'isolated_nodes_stopped': stopped})
for name in ('build_current_candidates.py', 'setup_isolated_validation.py', 'manage_isolated_validation.py',
             'formalize_runtime_pair.py', 'record_failed_runtime.py', 'archive_runtime_failure.py'):
    copy(temporary / name, Path('helpers') / name)
for pattern in ('*-current-build.log', '*runtime-cycle*.log', '*runtime-after-cycle.log', '*formal-failure-cycle*.log',
                'fe-v3-executed-strict.log'):
    for path in temporary.glob(pattern):
        copy(path, Path('logs') / path.name)
inventory = Path(records[1]['original_workspace'])
be_repo = json.loads((temporary / 'runtime-validation/be/runtime-plan.json').read_text())['repo']
for relative, start, end in [
    ('fe/fe-core/src/main/java/org/apache/doris/nereids/util/TypeCoercionUtils.java', 930, 981),
    ('fe/fe-core/src/main/java/org/apache/doris/nereids/types/DataType.java', 93, 102)]:
    content = subprocess.check_output(['git', '-C', be_repo, 'show', 'HEAD:' + relative], text=True).splitlines()
    destination = output / 'diagnosis' / (Path(relative).stem + '.txt')
    destination.parent.mkdir(exist_ok=True)
    destination.write_text('\n'.join(f'{index+1}: {content[index]}' for index in range(start-1, end)) + '\n')
report = {'authoritative': False, 'purpose': 'fresh_isolated_historical_regression_failure_audit',
    'control_commit': subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip(),
    'control_runtime_code_unchanged': True, 'control_worktree_clean': False,
    'cases': records, 'independent_held_out': False, 'runtime_validation_complete': False,
    'release_ready': False, 'main_services_touched': False, 'doris_commit_created': False,
    'post_execution_source_rewrite': False,
    'diagnosis': {
        'fe': 'New qt queries precede old suite queries, but their golden blocks were appended. The sequential golden iterator cannot rewind to the old tags. Both metadata assertions and new values passed before the original golden lookup failed.',
        'be': 'All four new BIGINT operand-shape golden checks passed. The subsequent expectation that INT operands still throw is invalid: this baseline promotes INT arithmetic operands to BIGINT (TypeCoercionUtils commonType.promotion and DataType PROMOTION_MAP). pmod control was not reached.'},
    'limitations': [
        'Builds are fresh changed-class/object compilations with hash-verified exact-baseline dependencies and jar/archive replacement, not full clean builds.',
        'Frozen same tests and commands failed before and after; partial assertion successes are not full regression or issue verification.',
        'Original bound artifacts remain in caller workspace. These copies carry no execution/commit authority.',
        'Failed helper invocations and environmental orchestration corrections are preserved. No additional Candidate attempt was made.',
        'Public run-selected-tests reran the exact required suites with per-suite runtime commands and recorded failures. Failed after observations remain separate; no successful regression_lifecycle was fabricated.',
        'Formal preflight succeeded for the same binaries and baseline before helper restart. Subsequent topology observations record the restarted isolated nodes.',
        'Future test corrections require explicit new run/review/Executor gates; this run remains terminal validation_failed.']}
(output / 'manifest.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
(output / 'SHA256SUMS').write_text(''.join(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.relative_to(output).as_posix() + '\n'
    for path in sorted(output.rglob('*')) if path.is_file()))
print(output)
