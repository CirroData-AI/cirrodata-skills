from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path('/private/tmp/cirrodata-v017-followup.f54BVy')
SOURCE = BASE / 'v5-executor-apply-evidence'
DEST = BASE / 'executor-apply-v5-c7ca9a7-v1'
assert not DEST.exists()
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
report = json.loads((SOURCE / 'apply-report.json').read_bytes())
assert report['status'] == 'approved_candidate_applied'
assert report['strict_patch_executed_profile'] == 'pass'
assert not report['build_executed'] and not report['runtime_executed']
verified = 0
for directory in (ROOT / 'evaluation/evidence/0.17.0').iterdir():
    if not directory.is_dir():
        continue
    for line in (directory / 'SHA256SUMS').read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert sha(directory / relative) == expected
        verified += 1
shutil.copytree(SOURCE, DEST)
shutil.copy2(Path(__file__), DEST / 'archive-operator.py')
note = {'status': 'approved_candidate_applied_no_runtime_validation', 'classification': 'development; not held-out',
    'parent_candidate_archive': '../candidate-v5-c7ca9a7-v1',
    'parent_preflight_archive': '../executor-preflight-v5-c7ca9a7-v1',
    'authority': 'Exact v5 Executor token explicitly approved by the human; only three-file application in the isolated checkout.',
    'date': '2026-10-28', 'prior_archive_checksum_entries_verified': verified,
    'paths': 'Original absolute report/lineage paths retained; audit archive, not relocated executable run.',
    'rollback': 'Exact rollback patch retained but not executed. Application is uncommitted and recoverable.',
    'build_executed': False, 'services_changed': False, 'runtime_executed': False,
    'doris_commit_created': False, 'doris_pushed': False,
    'issue_verified': False, 'release_ready_claim': False}
(DEST / 'archive-note.json').write_text(json.dumps(note, ensure_ascii=False, indent=2) + '\n')
files = {str(path.relative_to(DEST)): sha(path) for path in sorted(DEST.rglob('*')) if path.is_file()}
(DEST / 'manifest.json').write_text(json.dumps({'status': note['status'], 'files': files, 'file_count': len(files)}, indent=2) + '\n')
files['manifest.json'] = sha(DEST / 'manifest.json')
(DEST / 'SHA256SUMS').write_text(''.join(f'{value}  {key}\n' for key, value in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksum_entries': len(files), 'prior_checksums_verified': verified}, indent=2))
