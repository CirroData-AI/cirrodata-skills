from pathlib import Path
import hashlib
import json
import shutil
import subprocess

base = Path(__file__).resolve().parent
project = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
output = project / 'evaluation/evidence/0.16.0/test-review-consumed-fe-proposed-a636bf3-v2'
assert not output.exists()
output.mkdir()
def copy(source, relative):
    target = output / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
records = []
for label, workspace_name in [('fe-v4', 'fe'), ('be-v3', 'be'), ('be-v4', 'be-v4')]:
    workspace = base / workspace_name
    report = json.loads((workspace / 'report.json').read_text())
    run = workspace / 'runs' / report['run_id']
    repo = base / ('fe-baseline' if label.startswith('fe') else 'be-baseline')
    assert not subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain'])
    record = {'case': label, 'run_id': report['run_id'], 'original_workspace': str(workspace),
        'baseline': report['baseline'], 'worktree_unchanged': True, 'runtime_executed': False}
    if label == 'fe-v4':
        execution = json.loads((run / 'patch-execution/patch-execution-report.json').read_text())
        quality = json.loads((run / 'candidate-quality/candidate-quality-report.json').read_text())
        manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
        assert execution['status'] == 'ready' and not execution['execute_requested'] and quality['status'] == 'passed'
        assert manifest['inputs']['localization_review'].endswith('/localization-review/approved-review.json')
        assert len(execution['patch']['paths']) == 5
        decision = json.loads((run / 'agent-patch-loop/attempts/attempt-01-decision.json').read_text())
        assert decision['next_action'] == 'review_executor'
        assert not (run / 'agent-patch-loop/attempts/attempt-02-decision.json').exists()
        record.update(status='review_executor', executor_token=execution['approval']['expected_token'],
            review_approved=True, review_receipt_consumed=True, candidate_patch_sha256=execution['patch']['sha256'],
            required_tests=manifest['required_tests'], quality='passed', candidate_attempt=1)
    elif label == 'be-v3':
        decision = json.loads((run / 'agent-patch-loop/attempts/attempt-01-decision.json').read_text())
        assert decision['next_action'] == 'terminal_blocked'
        assert not (run / 'candidate/candidate.patch').exists()
        record.update(status='terminal_blocked', review_approved=True, review_receipt_consumed=False,
            candidate_patch_generated=False, cause='Operator passed an unsupported Make variable, then bound the un-narrowed Manifest in an immutable prepared attempt. No source patch generated; preserved rather than reset.')
    else:
        proposal = json.loads((run / 'localization-review/review-proposal.json').read_text())
        assert proposal['status'] == 'awaiting_human_review'
        assert not (run / 'localization-review/approved-review.json').exists()
        assert not (run / 'candidate').exists()
        record.update(status='awaiting_human_review', review_token=proposal['approval_token'],
            review_approved=False, candidate_patch_generated=False)
    for path in run.rglob('*'):
        if path.is_file():
            copy(path, Path(label) / 'run' / path.relative_to(run))
    for path in workspace.glob('*.log'):
        copy(path, Path(label) / 'logs' / path.name)
    if (workspace / 'pre-finalization-errors').exists():
        for path in (workspace / 'pre-finalization-errors').iterdir():
            copy(path, Path(label) / 'pre-finalization-errors' / path.name)
    copy(workspace / 'report.json', Path(label) / 'pre-approval-report.json')
    records.append(record)
assert not subprocess.check_output(['git', '-C', str(base / 'control'), 'status', '--porcelain'])
for relative in ('approve_and_prepare.py', 'continue_fe_prepare.py', 'prepare_corrected_review.py',
                 'check_fe_static.py', 'archive_candidate_stage.py', 'be-v4-prepare.log'):
    copy(base / relative, Path('orchestration') / relative)
manifest = {'authoritative': False, 'purpose': 'review_consumption_candidate_preexecution_and_operator_failure_audit',
    'control_commit': subprocess.check_output(['git', '-C', str(base / 'control'), 'rev-parse', 'HEAD'], text=True).strip(),
    'consumer_control_clean': True, 'primary_project_worktree_clean': False, 'cases': records,
    'source_worktrees_modified': False, 'runtime_executed': False, 'doris_commit_created': False,
    'version_bumped': False, 'independent_held_out': False,
    'notes': ['Both user-approved review receipts were registered with exact tokens and reviewer kingstar158; these are not Executor approvals.',
        'The temporary helper initially used unsupported APPLY_PATCH_PLAN_ARGS. Make silently ignored it. FE assertion stopped before preparation; BE reached prepared without consuming the receipt.',
        'FE corrected supported APPLY_PATCH_ARGS before an immutable Candidate attempt existed, then strict patch-ready passed and receipt became a Manifest lineage parent.',
        'BE v3 was finalized as a blocked decision without any patch. Its policy failure is terminal and cannot be repaired by resetting the prepared attempt or migrating approval.',
        'BE v4 independently regenerated the same reproduction, evidence, index, read-only dependency context and narrowed-review proposal. It awaits a new exact token.',
        'FE Candidate was generated independently from current baseline and approved current-run context, never by copying old Candidate or historical patch.',
        'The first FE finalizer entry rejected plain unified diff before proposal/decision creation because diff --git headers were absent. Original bytes and error log are preserved. Only headers were added; stripping them yields the original draft exactly.',
        'FE has one persisted finalized Candidate attempt, passed quality and strict patch-proposed, and Executor preflight is ready. No additional semantic Candidate or repair attempt was made.',
        'Manual static review reconstructs the current patch in memory, checks all 50/5 literal query tags in exact golden order, original test/golden lines preserved and four new static value bindings. Metadata coverage still requires runtime.',
        'No source patch applied, compile, deploy, restart, regression execution, Doris commit, push, tag or release. Old failed runtime archives are unchanged.',
        'Archive copies are audit-only; original run paths must be validated before approval or application.']}
(output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
(output / 'SHA256SUMS').write_text(''.join(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.relative_to(output).as_posix() + '\n'
    for path in sorted(output.rglob('*')) if path.is_file()))
print(json.dumps(records, indent=2))
