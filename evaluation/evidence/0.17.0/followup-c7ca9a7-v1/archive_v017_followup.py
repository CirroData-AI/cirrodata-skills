from pathlib import Path
import hashlib
import json
import shutil
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path('/private/tmp/cirrodata-v017-followup.f54BVy')
DEST = ROOT / 'evaluation/evidence/0.17.0/followup-c7ca9a7-v1'
assert not DEST.exists()
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
review = json.loads((BASE / 'v5-review-report.json').read_bytes())
investigation = json.loads((BASE / 'readonly-69490-v3/investigation-report.json').read_bytes())
assert review['status'] == 'new_run_semantic_review_pending'
assert review['control']['worktree_clean'] and not review['approval_transferred']
assert not review['candidate_generated'] and investigation['read_only']
run = BASE / 'replay/runs/development-68716-41-v5'
assert not (run / 'candidate').exists() and not (run / 'localization-review/approved-review.json').exists()
old_entries = 0
for directory in (ROOT / 'evaluation/evidence/0.17.0').iterdir():
    if not directory.is_dir():
        continue
    for line in (directory / 'SHA256SUMS').read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert sha(directory / relative) == expected
        old_entries += 1
DEST.mkdir()
for path in sorted(BASE.glob('v5-*')):
    if path.is_file():
        shutil.copy2(path, DEST / path.name)
for name in ('readonly-69490', 'readonly-69490-v2', 'readonly-69490-v3'):
    shutil.copytree(BASE / name, DEST / name)
shutil.copytree(run, DEST / 'replay/runs/development-68716-41-v5')
input_dir = BASE / 'replay/inputs/development-68716-41-v5'
shutil.copytree(input_dir, DEST / 'replay/inputs/development-68716-41-v5')
(DEST / 'replay/repo-index').mkdir()
shutil.copy2(BASE / 'replay/repo-index/summary.json', DEST / 'replay/repo-index/summary.json')
for path in (Path('/private/tmp/v017_68716_v5_prepare.py'), Path(__file__)):
    shutil.copy2(path, DEST / path.name)
note = {'status': 'v5_review_pending_and_69490_baseline_review_required',
    'classification': 'development; not held-out', 'consumer_commit': review['control']['head'],
    'control': 'Clean local source clone of c7ca9a7; main worktree contains only uncommitted audit/docs from the prior authorized Candidate checkpoint.',
    'parent_candidate_archive': '../candidate-c7ca9a7-v1', 'prior_checksum_entries_verified': old_entries,
    '68716_authority': 'New run prepared only. No old semantic approval or Candidate transferred; exact new review token required before Candidate.',
    '69490_authority': 'Read-only investigation only. No routing, labels, original input, scope, expected rows or old results changed.',
    'index': 'JSONL omitted; full exact baseline/tree/config/content hash binding verified before reuse and recorded in v5-review-report.json.',
    'paths': 'Original absolute lineage paths are preserved. Audit archive, not a relocated executable run.',
    'candidate_generated': False, 'executor_approved': False, 'runtime_executed': False, 'release_ready_claim': False}
(DEST / 'archive-note.json').write_text(json.dumps(note, indent=2) + '\n')
files = {str(path.relative_to(DEST)): sha(path) for path in sorted(DEST.rglob('*')) if path.is_file()}
(DEST / 'manifest.json').write_text(json.dumps({'status': note['status'], 'files': files, 'file_count': len(files)}, indent=2) + '\n')
files['manifest.json'] = sha(DEST / 'manifest.json')
(DEST / 'SHA256SUMS').write_text(''.join(f'{value}  {key}\n' for key, value in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksum_entries': len(files),
    'token': review['review_token'], 'prior_checksum_entries_verified': old_entries}, indent=2))
