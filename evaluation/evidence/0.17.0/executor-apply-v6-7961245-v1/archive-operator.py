from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
OUT = BASE / 'executor-apply-evidence'
DEST = ROOT / 'evaluation/evidence/0.17.0/executor-apply-v6-7961245-v1'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


assert not DEST.exists()
report = json.loads((OUT / 'apply-report.json').read_bytes())
assert report['status'] == 'v6_approved_candidate_applied'
assert report['strict_patch_executed_profile'] == 'pass'
old_entries = 0
for inventory in (ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS'):
    for line in inventory.read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert sha(inventory.parent / relative) == expected
        old_entries += 1
shutil.copytree(OUT, DEST)
shutil.copy2(BASE / 'apply-approved.py', DEST / 'apply-operator.py')
shutil.copy2(Path(__file__), DEST / 'archive-operator.py')
save(DEST / 'archive-note.json', {'status': report['status'], 'date': '2026-10-30',
    'control_commit': report['control']['head'], 'old_checksum_entries_verified': old_entries,
    'parent_preflight_archive': '../candidate-v6-7961245-v1',
    'only_approved_three_files_applied': True, 'doris_head_unchanged': True,
    'no_staging_doris_commit_or_push': True, 'bound_artifacts_unchanged': True,
    'rollback_saved_not_executed': True, 'build_deploy_services_sql_executed': False,
    'issue_verified': False, 'held_out_claim': False, 'release_ready_claim': False,
    'local_material_committed': False,
    'paths': 'Frozen audit paths retain original run/checkouts; not a relocated executable run'})
files = {path.relative_to(DEST).as_posix(): sha(path) for path in sorted(DEST.rglob('*')) if path.is_file()}
save(DEST / 'manifest.json', {'status': report['status'], 'files': files, 'file_count': len(files)})
files['manifest.json'] = sha(DEST / 'manifest.json')
with (DEST / 'SHA256SUMS').open('x') as stream:
    stream.write(''.join(f'{digest}  {name}\n' for name, digest in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksum_entries': len(files), 'old_checksum_entries_verified': old_entries}, indent=2))
