from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
OUT = BASE / '69490-baseline'
DEST = ROOT / 'evaluation/evidence/0.17.0/69490-baseline-applicability-7961245-v1'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

assert not DEST.exists()
assessment = json.loads((OUT / 'review-assessment.json').read_bytes())
assert assessment['status'] == 'baseline_inapplicable_to_reported_wrong_result'
post = json.loads((OUT / 'post-worker-shutdown-proof.json').read_bytes())
assert not post['remaining_processes'] and len(post['ports_rebind_verified']) == 9
old_count = 0
for inventory in sorted((ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS')):
    for line in inventory.read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert sha(inventory.parent / relative) == expected
        old_count += 1
DEST.mkdir()
mapping = {}

def copy(path, relative):
    target = DEST / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, target)
    mapping[relative] = {'original_path': str(path), 'sha256': sha(path)}

for path in sorted(OUT.iterdir()):
    if path.is_file():
        copy(path, 'observation/' + path.name)
for component in ('fe', 'be'):
    copy(OUT / 'runtime' / component / 'conf' / (component + '.conf'), 'configuration/' + component + '.conf')
    for path in sorted((OUT / 'runtime' / component / 'log').iterdir()):
        if path.is_file() and not path.is_symlink():
            copy(path, 'raw-service-logs/' + component + '/' + path.name + '.txt')
for name in ('69490-baseline.py', '69490-assessment.py', 'archive-69490.py'):
    copy(BASE / name, 'operators/' + name)
copy(ROOT / 'evaluation/evidence/development-2026-10-24-two-families-v1/audit/issue-69490.json', 'parents/frozen-issue.json')
copy(ROOT / 'evaluation/evidence/0.17.0/review-consumption-202bab2-v1/development-69490-41-v4/review-selection.json', 'parents/original-review-selection.json')
prior = ROOT / 'evaluation/evidence/0.17.0/followup-c7ca9a7-v1/readonly-69490-v3'
for path in sorted(prior.iterdir()):
    if path.is_file():
        copy(path, 'parents/source-investigation/' + path.name)
copy(ROOT / 'evaluation/evidence/0.17.0/runtime-v6-7961245-v1/provenance/original-baseline-runtime-proof.json', 'parents/original-baseline-runtime-proof.json')
save(DEST / 'archive-note.json', {'status': assessment['status'], 'date': '2026-10-30',
    'old_checksum_entries_verified': old_count, 'source_commit': assessment['baseline_commit'],
    'runtime_authority': 'Explicit human approval for isolated baseline reproduction only',
    'original_predictions_and_approvals_unchanged': True, 'expected_rows_unchanged': True,
    'source_or_test_edits': False, 'candidate_or_patch_generated': False, 'environment_blocked': False,
    'existing_candidate_kept_blocked': True, 'release_scope_change_approved': False,
    'issue_verified': False, 'held_out_claim': False, 'main_services_touched': False,
    'excluded': ['runtime binaries', 'metadata', 'storage'],
    'raw_logs': 'Copied byte-for-byte with neutral .txt suffix; original paths/hashes retained.', 'copied_sources': mapping})
files = {path.relative_to(DEST).as_posix(): sha(path) for path in sorted(DEST.rglob('*')) if path.is_file()}
save(DEST / 'manifest.json', {'status': assessment['status'], 'file_count': len(files), 'files': files})
files['manifest.json'] = sha(DEST / 'manifest.json')
with (DEST / 'SHA256SUMS').open('x') as stream:
    stream.write(''.join(f'{digest}  {name}\n' for name, digest in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksum_entries': len(files), 'old_checksum_entries_verified': old_count}, indent=2))
