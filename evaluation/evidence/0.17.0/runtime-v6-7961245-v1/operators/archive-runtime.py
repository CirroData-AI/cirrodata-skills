from pathlib import Path
import hashlib
import json
import shutil
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
OUT = BASE / 'runtime-v6-validation'
AFTER = OUT / 'after-resume-1'
DEST = ROOT / 'evaluation/evidence/0.17.0/runtime-v6-7961245-v1'
REPO = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/doris41')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

assert not DEST.exists()
result = json.loads((AFTER / 'runtime-result.json').read_bytes())
assert result['status'] == 'same_test_fail_before_pass_after'
shutdown = json.loads((AFTER / 'shutdown-proof.json').read_bytes())
assert not shutdown['owned_remaining_processes']
assert shutdown['exclusive_ports_rebind_verified'] == shutdown['expected_ports']
post_shutdown = json.loads((OUT / 'post-worker-shutdown-proof.json').read_bytes())
assert post_shutdown['status'] == 'all_owned_groups_gone_and_ports_released'
assert not post_shutdown['remaining_processes']
old_count = 0
for inventory in sorted((ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS')):
    for line in inventory.read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert sha(inventory.parent / relative) == expected
        old_count += 1
build = json.loads((OUT / 'build-proof.json').read_bytes())
assert all(sha(REPO / path) == expected for path, expected in build['applied_files_sha256'].items())
assert subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == build['baseline_commit']
assert not subprocess.check_output(['git', '-C', str(REPO), 'diff', '--cached', '--name-only'])
subprocess.run(['git', '-C', str(REPO), 'diff', '--check'], check=True)
DEST.mkdir()
mapping = {}

def copy(source, relative):
    target = DEST / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    mapping[relative] = {'original_path': str(source), 'sha256': sha(source)}

for path in sorted(OUT.iterdir()):
    if path.is_file() and path.suffix in ('.json', '.jsonl', '.log', '.groovy'):
        copy(path, 'first-runtime/' + path.name)
for path in sorted(AFTER.iterdir()):
    if path.is_file():
        copy(path, 'after-resume-1/' + path.name)
for path in sorted((OUT / 'frozen-test').rglob('*')):
    if path.is_file():
        copy(path, path.relative_to(OUT).as_posix())
for component in ('fe', 'be'):
    copy(OUT / 'runtime' / component / 'conf' / f'{component}.conf', 'configuration/' + component + '.conf')
    for path in sorted((OUT / 'runtime' / component / 'log').iterdir()):
        if path.is_file() and not path.is_symlink():
            copy(path, 'raw-service-logs/' + component + '/' + path.name + '.txt')
for path in sorted((OUT / 'runner-log').rglob('*')):
    if path.is_file() and not path.is_symlink():
        copy(path, 'raw-runner-logs/' + path.relative_to(OUT / 'runner-log').as_posix() + '.txt')
for name in ('runtime-build-prepare.py', 'runtime-run.py', 'runtime-resume-after.py', 'verify-runtime-shutdown.py', 'archive-runtime.py'):
    copy(BASE / name, 'operators/' + name)
copy(Path(build['baseline_runtime_proof']), 'provenance/original-baseline-runtime-proof.json')
save(DEST / 'source-state.json', {
    'head': build['baseline_commit'],
    'status_porcelain': subprocess.check_output(['git', '-C', str(REPO), 'status', '--porcelain'], text=True),
    'applied_files_sha256': build['applied_files_sha256'], 'staged_files': [], 'doris_commit_created': False})
save(DEST / 'archive-note.json', {
    'status': result['status'], 'date': '2026-10-30', 'control_commit': '79612456e8dd097270649daff3d0ff7497c24dbe',
    'old_checksum_entries_verified': old_count, 'original_runtime_failure_preserved': True,
    'resume_only_changes_owned_process_reaping': True, 'candidate_source_test_golden_unchanged': True,
    'original_shutdown_race_warnings_preserved': True, 'post_worker_independent_shutdown_check': post_shutdown,
    'same_native_runner_command_and_frozen_test': True, 'strict_issue_verifier_complete': False,
    'full_maven_rebuild': False, 'main_services_touched': False, 'doris_commit_created': False,
    'held_out_claim': False, 'release_ready_claim': False, 'local_material_committed': False,
    'excluded': ['compiled classes', 'JAR and BE binaries', 'metadata', 'storage', 'temporary database state'],
    'raw_log_naming': 'Raw logs copied byte-for-byte under neutral .txt archive names; mapping preserves original paths and hashes.',
    'copied_sources': mapping})
files = {path.relative_to(DEST).as_posix(): sha(path) for path in sorted(DEST.rglob('*')) if path.is_file()}
save(DEST / 'manifest.json', {'status': result['status'], 'file_count': len(files), 'files': files})
files['manifest.json'] = sha(DEST / 'manifest.json')
with (DEST / 'SHA256SUMS').open('x') as stream:
    stream.write(''.join(f'{digest}  {name}\n' for name, digest in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksum_entries': len(files), 'old_checksum_entries_verified': old_count}, indent=2))
