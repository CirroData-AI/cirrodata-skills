from pathlib import Path
import hashlib
import json
import shutil

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
source = Path('/private/tmp/v017-review-consumption-jt_kfhol')
dest = root / 'evaluation/evidence/0.17.0/review-consumption-202bab2-v1'
assert not dest.exists(), 'append-only archive; do not overwrite'
shutil.copytree(source, dest)
note = {
    'classification': 'development/post-correction qualification; not held-out',
    'status': 'approved_review_manifest_consumption_pass',
    'parent_pending_archive': '../clean-5bdab43-v4-final',
    'consumer_commit': json.loads((source / 'consumption-report.json').read_bytes())['consumer']['head'],
    'authority': 'semantic/assertion review consumed into bounded Manifest only',
    'candidate_generated': False, 'executor_approved': False, 'runtime_executed': False,
    'release_ready_claim': False,
    'absolute_paths': 'Original receipt and lineage paths preserved verbatim. This archive is for audit, not a relocated executable run; parent artifacts remain in the linked immutable archive.'
}
(dest / 'archive-note.json').write_text(json.dumps(note, indent=2) + '\n')
shutil.copy2(Path(__file__), dest / 'archive-operator.py')
files = {str(p.relative_to(dest)): hashlib.sha256(p.read_bytes()).hexdigest()
         for p in sorted(dest.rglob('*')) if p.is_file()}
(dest / 'manifest.json').write_text(json.dumps({'status': note['status'], 'files': files,
                                              'file_count': len(files)}, indent=2) + '\n')
files['manifest.json'] = hashlib.sha256((dest / 'manifest.json').read_bytes()).hexdigest()
(dest / 'SHA256SUMS').write_text(''.join(f'{value}  {key}\n' for key, value in sorted(files.items())))
print(json.dumps({'archive': str(dest), 'checksummed_files': len(files),
                  'manifest_sha256': files['manifest.json']}, indent=2))
