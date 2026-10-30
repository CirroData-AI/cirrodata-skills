from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz')
DEST = ROOT / 'evaluation/evidence/0.17.0/precommit-review-development-v1'
sys.path.insert(0, str(ROOT))
from tests.test_evidence_git_attributes import inventory_errors


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


assert not DEST.exists()
log = (BASE / 'post-review-full-tests.log').read_bytes()
assert b'Ran 569 tests' in log and b'\nOK\n' in log
inventories = sorted((ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS'))
errors = inventory_errors(ROOT, inventories)
assert not errors, errors
protected_count = sum(len(path.read_text().splitlines()) for path in inventories)
negative = json.loads((BASE / 'archive-ignore-pre-fix.json').read_bytes())
assert len(negative['errors']) == 6
repo = BASE / 'doris41'
assert subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain']) == b''
run = BASE / 'replay/runs/development-68716-41-v6'
assert not (run / 'candidate').exists() and not (run / 'patch-execution').exists()
manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_bytes())
assert manifest['mode'] == 'patch_manifest' and len(manifest['reviewed_assertions']) == 8
DEST.mkdir()
for name in ('archive-ignore-pre-fix.json', 'archive-ignore-tests.log', 'post-review-full-tests.log', 'post-review-gates.log'):
    shutil.copy2(BASE / name, DEST / name)
for name in ('.gitignore', 'tests/test_evidence_git_attributes.py'):
    target = DEST / 'source-snapshot' / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / name, target)
shutil.copy2(Path(__file__), DEST / 'operator.py')
save(DEST / 'review-report.json', {
    'status': 'review_pass_pending_commit_authorization', 'engineering_tests': 569,
    'finding': 'six frozen v5 audit logs would be omitted by normal Git staging',
    'correction': 'allow only those exact six paths; guard 0.17.0 inventories and reject unrelated outputs/binaries',
    'old_archive_inventories_verified': len(inventories), 'old_checksum_entries_verified': protected_count,
    'archive_inventory_errors': [], 'frozen_artifacts_rewritten': False,
    'v6_review_consumed': True, 'v6_manifest_sha256': sha(run / 'patch-apply/patch-edit-manifest.json'),
    'v6_doris_clean': True, 'candidate_generated': False, 'executor_approved': False,
    'services_started': False, 'runtime_sql_executed': False,
    'project_commit_created': False, 'doris_commit_created': False, 'pushed': False,
    'clean_commit_replay_completed': False, 'release_ready_claim': False})
files = {p.relative_to(DEST).as_posix(): sha(p) for p in sorted(DEST.rglob('*')) if p.is_file()}
save(DEST / 'manifest.json', {'status': 'review_pass_pending_commit_authorization', 'files': files, 'file_count': len(files)})
files['manifest.json'] = sha(DEST / 'manifest.json')
with (DEST / 'SHA256SUMS').open('x') as stream:
    stream.write(''.join(f'{digest}  {name}\n' for name, digest in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksums': len(files), 'engineering_tests': 569,
                  'old_checksum_entries_verified': protected_count}, indent=2))
