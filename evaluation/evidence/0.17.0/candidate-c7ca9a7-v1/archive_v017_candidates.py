from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
sys.path.insert(0, str(ROOT))
from cirrodata_skills.reviewed_assertions import check_reviewed_assertions
from cirrodata_skills.run_status import build_status
from scripts.validate_artifact_contract import validate_path

WORKSPACE = Path('/private/tmp/cirrodata-v017-clean-final.b2aeHk/formal/replay')
REPO = Path('/private/tmp/cirrodata-development-68716-69490.tPvS27/doris41')
OUT = Path('/private/tmp/v017-candidates-zb2dzbp3')
DEST = ROOT / 'evaluation/evidence/0.17.0/candidate-c7ca9a7-v1'
assert not DEST.exists()
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    return json.loads(path.read_bytes())
def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
def git(*args, cwd=REPO):
    return subprocess.check_output(['git', *args], cwd=cwd).decode().strip()
assert not git('status', '--porcelain', cwd=ROOT)
assert not git('status', '--porcelain')
control = git('rev-parse', 'HEAD', cwd=ROOT)
first_report = load(OUT / 'candidate-report.json')
assert control == first_report['consumer_commit']
assert all(sha(Path(path)) == value for path, value in first_report['parent_hashes'].items())
verified = 0
for folder in (ROOT / 'evaluation/evidence/0.17.0').iterdir():
    if not folder.is_dir():
        continue
    for line in (folder / 'SHA256SUMS').read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert sha(folder / relative) == expected
        verified += 1
rows = []
for issue in (68716, 69490):
    run_id = f'development-{issue}-41-v4'
    run = WORKSPACE / 'runs' / run_id
    number = 2 if issue == 68716 else 1
    decision_path = run / f'agent-patch-loop/attempts/attempt-{number:02d}-decision.json'
    decision = load(decision_path)
    proposal = load(run / 'patch-proposal/patch-proposal.json')
    assert proposal['status'] == 'blocked'
    assert decision['status'] == ('exhausted' if issue == 68716 else 'quality_blocked_terminal')
    assert decision['cycle']['executor_allowed'] is False
    assert not (run / 'candidate-quality/candidate-quality-report.json').exists()
    assert not (run / 'patch-execution').exists()
    artifact_paths = [run / 'patch-proposal/patch-proposal.json', decision_path]
    contracts = [validate_path(path, ROOT / 'schemas') for path in artifact_paths]
    assert all(result['status'] == 'pass' for result in contracts), contracts
    row = {'issue': issue, 'run_id': run_id, 'status': decision['status'],
           'next_action': decision['next_action'], 'proposal_status': proposal['status'],
           'quality_gate_status': 'not_run_proposal_blocked',
           'repairs_used': decision['candidate_generation']['attempt']['repairs_used'],
           'blockers': proposal['blocker_details'], 'contracts': contracts,
           'run_status': build_status(WORKSPACE, run_id), 'executor_approved': False}
    if issue == 68716:
        manifest = load(run / 'patch-apply/patch-edit-manifest.json')
        supplemental = check_reviewed_assertions(ROOT, manifest, run / 'candidate/candidate.patch', REPO)
        assert supplemental['status'] == 'passed' and len(supplemental['assertions']) == 8
        row['supplemental_assertion_inspection'] = supplemental
        row['supplemental_is_not_finalizer_override'] = True
        row['patch_sha256'] = sha(run / 'candidate/candidate.patch')
        row['format_failure_analysis'] = {
            'attempt_1': 'Operator diff serialization omitted the no-newline-at-EOF marker for the baseline Groovy suite, producing corrupt patch line 74.',
            'attempt_2': 'After the one permitted serialization repair, strict git apply --whitespace=error rejected the newly appended blank line at golden EOF.',
            'responsibility': 'Candidate artifact authoring failure; not a Doris compile/runtime failure and not proof that production semantics pass or fail.',
            'possible_future_approach': 'A separately authorized new run could insert reviewed golden sections before existing sections, preserving their required row separators without appending a new blank EOF. Do not relax either gate or open attempt 3.'}
    else:
        assert not (run / 'candidate/candidate.patch').exists()
        row['implementation_evidence_gap'] = 'No reviewed implementation proof that preserving correlated LIMIT/OFFSET/top-1 is both executable and semantically correct in the current one-file scope. This is not a proof that a larger scope is necessarily required.'
        row['classification_note'] = 'The generic workflow records candidate_declared_blocker as terminal contract_or_policy_violation; the underlying operator finding is insufficient implementation evidence, not an observed runtime failure.'
    rows.append(row)

assert not git('status', '--porcelain') and not git('status', '--porcelain', cwd=ROOT)
report = {'status': 'candidate_checkpoint_blocked', 'consumer_commit': control,
          'baseline': git('rev-parse', 'HEAD'), 'cases': rows,
          'approved_manifests_and_parents_unchanged': True,
          'prior_archive_checksum_entries_verified': verified,
          'target_worktree_unchanged': True, 'candidate_attempt_3_created': False,
          'executor_approved': False, 'runtime_executed': False,
          'held_out_claim': False, 'release_ready_claim': False}
dump(OUT / 'final-checkpoint.json', report)
DEST.mkdir()
for name in ['prepare-report.json', 'candidate-report.json', 'final-checkpoint.json',
             '68716-prepare.log', '69490-prepare.log', '68716-finalize.log', '69490-finalize.log',
             'finalize-operator.py']:
    shutil.copy2(OUT / name, DEST / name)
for helper in ['/private/tmp/v017_prepare_candidates.py', '/private/tmp/v017_stage_candidate.py', __file__]:
    shutil.copy2(helper, DEST / Path(helper).name)
for issue in (68716, 69490):
    run_id = f'development-{issue}-41-v4'
    run = WORKSPACE / 'runs' / run_id
    dest = DEST / 'runs' / run_id
    for name in ['agent-patch-loop', 'candidate', 'patch-proposal', 'patch-apply', 'localization-review']:
        if (run / name).is_dir():
            shutil.copytree(run / name, dest / name)
dump(DEST / 'archive-note.json', {'classification': 'development; not held-out',
     'status': report['status'], 'user_authority': 'Limited Candidate preparation/generation/static checks only; Executor approval remains separate.',
     'parent_review_archive': '../review-consumption-202bab2-v1',
     'note': 'Original receipts, failures, paths and attempt outputs are byte-preserved. This is an audit archive, not a relocated executable run. Static assertion inspection did not override either terminal state.',
     'source_worktree_changed': False, 'runtime_executed': False, 'release_ready_claim': False})
files = {str(path.relative_to(DEST)): sha(path) for path in sorted(DEST.rglob('*')) if path.is_file()}
dump(DEST / 'manifest.json', {'status': report['status'], 'files': files, 'file_count': len(files)})
files['manifest.json'] = sha(DEST / 'manifest.json')
(DEST / 'SHA256SUMS').write_text(''.join(f'{value}  {key}\n' for key, value in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'files': len(files), 'status': report['status'],
     'cases': [{'issue': row['issue'], 'status': row['status']} for row in rows]}, indent=2))
