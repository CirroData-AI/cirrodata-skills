from pathlib import Path
import hashlib
import json
import shutil
import subprocess

base = Path(__file__).resolve().parent
project = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
output = project / 'evaluation/evidence/0.16.0/fe-v4-applied-be-v4-proposed-a636bf3-v3'
assert not output.exists()
output.mkdir()
def copy(source, relative):
    target = output / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
records = []
for role, workspace_name, run_id in [('fe', 'fe', 'v016-fe-nullable-test-review-v4'),
                                     ('be', 'be-v4', 'v016-be-modulo-test-review-v4')]:
    workspace = base / workspace_name
    run = workspace / 'runs' / run_id
    repo = base / f'{role}-baseline'
    manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
    execution = json.loads((run / 'patch-execution/patch-execution-report.json').read_text())
    quality = json.loads((run / 'candidate-quality/candidate-quality-report.json').read_text())
    decision = json.loads((run / 'agent-patch-loop/attempts/attempt-01-decision.json').read_text())
    assert quality['status'] == 'passed' and decision['next_action'] == 'review_executor'
    assert manifest['inputs']['localization_review'] == str(run / 'localization-review/approved-review.json')
    modified = subprocess.check_output(['git', '-C', str(repo), 'diff', '--name-only'], text=True).splitlines()
    baseline = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
    if role == 'fe':
        assert execution['status'] == 'applied' and execution['execute_requested']
        assert len(modified) == 5 and set(modified) == set(execution['patch']['paths'])
        for item in execution['after']:
            assert hashlib.sha256((repo / item['path']).read_bytes()).hexdigest() == item['sha256']
    else:
        assert execution['status'] == 'ready' and not execution['execute_requested'] and not modified
        assert len(execution['patch']['paths']) == 3
    records.append({'role': role, 'run_id': run_id, 'original_workspace': str(workspace), 'baseline': baseline,
        'review_receipt_consumed': True, 'candidate_quality': 'passed', 'candidate_attempt': 1,
        'repairs_used': decision['candidate_generation']['attempt']['repairs_used'],
        'executor_status': execution['status'], 'executor_token': execution['approval']['expected_token'],
        'candidate_patch_sha256': execution['patch']['sha256'], 'modified_paths': modified,
        'required_tests': manifest['required_tests'], 'runtime_executed': False})
    for path in run.rglob('*'):
        if path.is_file():
            copy(path, Path(role) / 'run' / path.relative_to(run))
    for path in workspace.glob('*.log'):
        copy(path, Path(role) / 'logs' / path.name)
assert not subprocess.check_output(['git', '-C', str(base / 'control'), 'status', '--porcelain'])
for name in ('approve_be_v4.py', 'check_be_static.py', 'archive_fe_applied_be_proposed.py'):
    copy(base / name, Path('orchestration') / name)
report = {'authoritative': False, 'purpose': 'approved_FE_executor_and_BE_review_consumption_audit',
    'control_commit': subprocess.check_output(['git', '-C', str(base / 'control'), 'rev-parse', 'HEAD'], text=True).strip(),
    'consumer_control_clean': True, 'primary_project_worktree_clean': False, 'cases': records,
    'runtime_executed': False, 'main_services_touched': False, 'doris_commit_created': False,
    'product_version_bumped': False, 'independent_held_out': False, 'release_ready': False,
    'notes': ['User supplied exact FE v4 Executor and BE v4 review tokens; no old-run approval was migrated.',
        'FE applied exactly five approved files and passed strict patch-executed. Its current file hashes match Executor after snapshots.',
        'BE review receipt was consumed with supported APPLY_PATCH_ARGS, then exact receipt/production/test count was asserted before immutable Candidate preparation.',
        'BE independently generated a three-file Candidate from the current clean baseline and read-only current-run dependencies, without a prior Candidate or historical patch input.',
        'BE first finalized attempt passed quality, strict patch-proposed and Executor preflight. No repair or second attempt.',
        'BE static checks verify all six literal qt/golden tags in order, mathematical expected rows for four BIGINT shapes, NULL/zero/ordinary controls and INT SQL results after promotion. No native INT runtime-coverage claim.',
        'Shared FPE guard, pmod implementation and original pmod SQL exception control are preserved. Other native widths remain source invariants only.',
        'No build, deploy, restart, regression execution or Doris commit in this stage. Fresh before/after evidence is still required; old failures remain immutable.',
        'Archive copies are non-authoritative; original run paths retain Executor authority.']}
(output / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
(output / 'SHA256SUMS').write_text(''.join(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.relative_to(output).as_posix() + '\n'
    for path in sorted(output.rglob('*')) if path.is_file()))
print(json.dumps(records, indent=2))
