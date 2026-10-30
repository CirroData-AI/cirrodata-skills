from pathlib import Path
import hashlib
import json
import shutil
import socket
import subprocess
from datetime import datetime, timezone

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
RUN = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/replay/runs/development-68716-41-v6')
REPO = RUN.parents[2] / 'doris41'
DEST = ROOT / 'evaluation/evidence/0.17.0/formal-verification-v6-7961245-v1'
FORMAL = BASE / 'formal-verification-v3'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(path, data):
    with path.open('x') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

assert not DEST.exists()
report = json.loads((RUN / 'patch-verification/patch-verification-report.json').read_bytes())
assert report['status'] == 'issue_verified' and not report['errors']
assert all(item['status'] == 'pass' for item in report['checks'])
result = json.loads((FORMAL / 'formal-result.json').read_bytes())
assert result['strict_patch_verified']
shutdown = json.loads((FORMAL / 'shutdown-proof.json').read_bytes())
snapshot = subprocess.check_output(['ps', '-axo', 'pid=,pgid=,command='], text=True)
remaining = [line for line in snapshot.splitlines() if len(line.split(None, 2)) == 3 and int(line.split(None, 2)[1]) in shutdown['owned_groups']]
assert not remaining
for port in shutdown['expected_ports']:
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(('127.0.0.1', port))
old_count = 0
for inventory in sorted((ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS')):
    for line in inventory.read_text().splitlines():
        expected, relative = line.split('  ', 1)
        assert sha(inventory.parent / relative) == expected
        old_count += 1
assert subprocess.check_output(['git', '-C', str(REPO), 'diff', '--cached', '--name-only']) == b''
assert subprocess.check_output(['git', '-C', str(REPO), 'ls-files', '--others', '--exclude-standard']) == b''
assert subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == '5dbec55b399c2c4323f565bb2c6745cacb574416'
subprocess.run(['git', '-C', str(REPO), 'diff', '--check'], check=True)
DEST.mkdir()
mapping = {}

def copy(path, relative):
    target = DEST / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, target)
    mapping[relative] = {'original_path': str(path), 'sha256': sha(path)}

for name in ('formal-verification-v1', 'formal-verification-v2', 'formal-verification-v3'):
    for path in sorted((BASE / name).rglob('*')):
        if path.is_file():
            copy(path, 'operator-attempts/' + name + '/' + path.relative_to(BASE / name).as_posix())
for name in ('test-runtime', 'test-runs', 'patch-verification'):
    for path in sorted((RUN / name).rglob('*')):
        if path.is_file():
            copy(path, 'run/' + name + '/' + path.relative_to(RUN / name).as_posix())
for name in ('patch-apply/patch-edit-manifest.json', 'patch-proposal/patch-proposal.json',
             'candidate-quality/candidate-quality-report.json', 'patch-execution/patch-execution-report.json',
             'run-manifest.json', 'selected-tests.json'):
    copy(RUN / name, 'run/' + name)
for name in ('formal-verify.py', 'formal-verify-v2.py', 'formal-verify-v3.py', 'runtime-resume-after.py', 'archive-formal.py'):
    copy(BASE / name, 'operators/' + name)
for relative in ('before-regression.log', 'after-resume-1/after-regression.log', 'build-proof.json', 'runner-binding.json', 'before-observation-review.json'):
    copy(BASE / 'runtime-v6-validation' / relative, 'bound-runtime/' + relative)
for component in ('fe', 'be'):
    for path in sorted((BASE / 'runtime-v6-validation/runtime' / component / 'log').iterdir()):
        if path.is_file() and not path.is_symlink():
            copy(path, 'raw-service-logs/' + component + '/' + path.name + '.txt')
save(DEST / 'archive-note.json', {'status': 'issue_verified', 'date': '2026-10-30',
    'control_commit': '79612456e8dd097270649daff3d0ff7497c24dbe', 'old_checksum_entries_verified': old_count,
    'strict_profile': 'patch-verified', 'strict_profile_passed': True, 'verifier_checks_passed': len(report['checks']),
    'same_test_fail_before_pass_after_consumed': True, 'formal_required_test_actually_rerun': True,
    'command_plan_adaptation': 'Explicit caller-owned input adaptation to the exact native runner/configuration; original selector output preserved; no test result edited.',
    'operator_failures_preserved': ['v1 selector shape assumption, before service startup', 'v2 missing resource import, before service startup'],
    'candidate_source_test_golden_unchanged': True, 'main_services_touched': False,
    'post_worker_shutdown_check': {'checked_at': datetime.now(timezone.utc).isoformat(), 'owned_groups': shutdown['owned_groups'],
        'remaining_processes': remaining, 'ports_rebind_verified': shutdown['expected_ports'], 'signals_sent': False},
    'doris_commit_or_push': False, 'held_out_claim': False, 'release_ready_claim': False,
    'full_maven_rebuild': False, 'product_committed_or_pushed': False,
    'audit_paths': 'Original bound paths retained for audit, not a relocated executable run.', 'copied_sources': mapping})
files = {path.relative_to(DEST).as_posix(): sha(path) for path in sorted(DEST.rglob('*')) if path.is_file()}
save(DEST / 'manifest.json', {'status': 'issue_verified', 'file_count': len(files), 'files': files})
files['manifest.json'] = sha(DEST / 'manifest.json')
with (DEST / 'SHA256SUMS').open('x') as stream:
    stream.write(''.join(f'{digest}  {name}\n' for name, digest in sorted(files.items())))
print(json.dumps({'archive': str(DEST), 'checksum_entries': len(files), 'old_checksum_entries_verified': old_count,
                  'verifier_checks_passed': len(report['checks'])}, indent=2))
