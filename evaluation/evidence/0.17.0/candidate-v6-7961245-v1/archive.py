from pathlib import Path
import hashlib
import json
import shutil
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
OUT = BASE / 'evidence'
DEST = ROOT / 'evaluation/evidence/0.17.0/candidate-v6-7961245-v1'
RUN = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay/runs/development-68716-41-v6')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


assert not DEST.exists()
report = json.loads((OUT / 'preflight-report.json').read_bytes())
assert report['status'] == 'v6_static_candidate_ready_executor_approval_required'
assert not report['executor_approved'] and not report['patch_applied']
assert report['repairs_used'] == 0
assert subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain']) == b''
old_entries = 0
for inventory in (ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS'):
    for line in inventory.read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert sha(inventory.parent / relative) == expected
        old_entries += 1
DEST.mkdir()
for path in OUT.iterdir():
    if path.is_file():
        shutil.copy2(path, DEST / path.name)
shutil.copytree(OUT / 'scratch', DEST / 'scratch')
for name in ('prepare.py', 'finalize.py', 'validate-preflight.py', 'archive.py'):
    shutil.copy2(BASE / name, DEST / name)
for name in ('candidate', 'agent-patch-loop', 'patch-proposal', 'candidate-quality', 'patch-execution', 'localization-review', 'patch-apply'):
    shutil.copytree(RUN / name, DEST / 'runs/development-68716-41-v6' / name)
for name in ('run-manifest.json', 'repair-cycle-input.json', 'review-selection.json'):
    shutil.copy2(RUN / name, DEST / 'runs/development-68716-41-v6' / name)
save(DEST / 'archive-note.json', {'status': report['status'], 'date': '2026-10-30',
    'control_commit': report['control']['head'], 'old_checksum_entries_verified': old_entries,
    'candidate_generated_from_exact_baseline_and_approved_v6_inputs': True,
    'prior_run_candidate_or_upstream_patch_as_input': False,
    'native_parser_probe_only_not_sql_execution': True, 'target_worktree_unchanged': True,
    'manifest_and_review_bindings_unchanged': True, 'attempt_number': 1, 'repairs_used': 0,
    'executor_approved': False, 'patch_applied': False, 'build_or_services_or_sql_executed': False,
    'issue_verified': False, 'held_out_claim': False, 'release_ready_claim': False,
    'paths': 'Frozen audit copies preserve original paths; not a relocated executable run',
    'local_material_commit_created': False, 'pushed': False})
files = {p.relative_to(DEST).as_posix(): sha(p) for p in sorted(DEST.rglob('*')) if p.is_file()}
save(DEST / 'manifest.json', {'status': report['status'], 'files': files, 'file_count': len(files)})
files['manifest.json'] = sha(DEST / 'manifest.json')
with (DEST / 'SHA256SUMS').open('x') as stream:
    stream.write(''.join(f'{digest}  {relative}\n' for relative, digest in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksum_entries': len(files), 'old_checksum_entries_verified': old_entries,
                  'executor_token': report['executor_token']}, indent=2))
