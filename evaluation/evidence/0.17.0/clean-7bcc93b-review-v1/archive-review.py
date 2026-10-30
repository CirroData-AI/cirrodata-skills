from pathlib import Path
import hashlib
import json
import shutil
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
OUT = BASE / 'verification'
DEST = ROOT / 'evaluation/evidence/0.17.0/clean-7bcc93b-review-v1'
RUN = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay/runs/development-68716-41-v6')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


assert not DEST.exists()
report = json.loads((OUT / 'clean-review-report.json').read_bytes())
assert report['status'] == 'clean_commit_review_pass'
assert report['control']['worktree_clean'] and report['engineering_tests'] == 571
assert subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain']) == b''
old_entries = 0
for inventory in (ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS'):
    for line in inventory.read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert sha(inventory.parent / relative) == expected
        old_entries += 1
DEST.mkdir()
for path in OUT.iterdir():
    assert path.is_file()
    shutil.copy2(path, DEST / path.name)
for name in ('clean-review.py', 'readonly-manifest-check.py', 'archive-review.py', 'verify-index.py', 'index-proof.json'):
    shutil.copy2(BASE / name, DEST / name)
for name in ('localization-current.json', 'localization-non-regression.json', 'index-ranking-current.json'):
    target = DEST / 'checks' / name
    target.parent.mkdir(exist_ok=True)
    shutil.copy2(CONTROL / '.generated/evaluation' / name, target)
shutil.copytree(CONTROL / '.generated/evaluation/current-predictions', DEST / 'checks/current-predictions')
shutil.copy2(BASE / 'checks-workspace/evaluation/clue-impact-current.json', DEST / 'checks/clue-impact-current.json')
shutil.copy2(BASE / 'checks-workspace/runs/clean-v017-golden-order/validation-report.md', DEST / 'checks/no-repo-validation.md')
for relative in ('localization-review/approved-review.json', 'localization-review/review-proposal.json',
                 'patch-apply/patch-edit-manifest.json'):
    target = DEST / 'v6-frozen-binding' / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(RUN / relative, target)
names = subprocess.check_output(['git', '-C', str(CONTROL), 'ls-files', '-z'], text=True).split('\0')
product = {name: sha(CONTROL / name) for name in names if name and (
    name.startswith(('cirrodata_skills/', 'scripts/', 'schemas/', 'knowledge-map/', 'tests/'))
    or name in ('Makefile', 'VERSION', '.gitignore', '.gitattributes')) and (CONTROL / name).is_file()}
save(DEST / 'tested-product-sha256.json', product)
save(DEST / 'archive-note.json', {'status': 'clean_commit_review_pass',
    'tested_product_commit': report['control']['head'], 'date': '2026-10-30',
    'parent_run': 'development-68716-41-v6', 'same_approval_receipt_no_reapproval_or_transfer': True,
    'original_pending_and_approved_artifacts_unchanged': True,
    'old_checksum_entries_verified': old_entries,
    'no_repo_warning': 'REPO_DIR_NOT_PROVIDED: optional path validation skipped in validate-no-repo; zero blocked/errors',
    'offline_nine_case_gate_not_new_repository_or_held_out_acceptance': True,
    'read_only_manifest_regeneration_not_artifact_overwrite': True,
    'candidate_generated': False, 'runtime_sql_executed': False, 'executor_approved': False,
    'release_ready_claim': False,
    'paths': 'Audit copies retain original absolute paths; not a relocated executable run',
    'followup_evidence_commit': 'May append this archive/docs only; verify tested product hashes remain unchanged'})
files = {p.relative_to(DEST).as_posix(): sha(p) for p in sorted(DEST.rglob('*')) if p.is_file()}
save(DEST / 'manifest.json', {'status': 'clean_commit_review_pass', 'files': files, 'file_count': len(files)})
files['manifest.json'] = sha(DEST / 'manifest.json')
with (DEST / 'SHA256SUMS').open('x') as stream:
    stream.write(''.join(f'{digest}  {name}\n' for name, digest in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksum_entries': len(files), 'old_checksum_entries_verified': old_entries}, indent=2))
