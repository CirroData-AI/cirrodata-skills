from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import shutil
import subprocess

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
out = root / 'release/evidence/0.16.1'
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(name, value):
    path = out / name
    assert not path.exists(), name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n')
def copy(source, name):
    path = out / name
    assert not path.exists(), name
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, path)

assert not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain'])
head = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
assert head.startswith('4b5d5db')
manifest_path = root / 'dist/0.16.1-preparation/release-manifest.json'
manifest = json.loads(manifest_path.read_text())
assert manifest['product_version'] == '0.16.1' and manifest['source_commit'] == head
assert manifest['source_dirty'] is False
package_log = (base / 'preparation-package.log').read_text()
assert 'Ran 530 tests' in package_log and '\nOK\n' in package_log
assert 'Installed release smoke passed' in package_log and 'Release archive valid:' in package_log
controlled_log = (base / 'controlled-contract-tests.log').read_text()
assert '\nOK\n' in controlled_log
count = int(re.search(r'Ran (\d+) tests', controlled_log).group(1))
now = datetime.now(timezone.utc).isoformat()
tracked = set(subprocess.check_output(['git', '-C', str(root), 'ls-files', '-z']).decode().split('\0'))
members = 0
inventories = []
for version in ('0.16.0', '0.16.1'):
    for inventory in sorted((root / 'evaluation/evidence' / version).glob('*/SHA256SUMS')):
        inventories.append(inventory.relative_to(root).as_posix())
        for line in inventory.read_text().splitlines():
            digest, relative = line.split('  ', 1)
            path = inventory.parent / relative
            assert path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(inventory.parent.resolve())
            assert path.relative_to(root).as_posix() in tracked and sha(path) == digest
            members += 1
copy(base / 'preparation-package.log', 'preparation-package.log')
copy(base / 'controlled-contract-tests.log', 'controlled-contract-tests.log')
copy(manifest_path, 'preparation-release-manifest.json')
copy(root / 'dist/0.16.1-preparation/release-checksums.txt', 'preparation-release-checksums.txt')
copy(Path(__file__), 'audit-release-scenarios.py')
write('archive-assessment.json', {'status': 'passed', 'audit_commit': head,
    'inventories': len(inventories), 'tracked_matching_members': members,
    'original_archives_modified': False})
write('installation-assessment.json', {'status': 'passed', 'validation_kind': 'isolated_clean_candidate_installation',
    'product_version': '0.16.1', 'source_commit': head, 'source_dirty': False,
    'wheel_sha256': manifest['artifacts'][0]['sha256'], 'profiles': ['codex', 'hermes', 'claude-code', 'generic'],
    'skills_per_profile': 5, 'tests_passed': 530, 'archive_checksums_passed': True,
    'raw_log': 'preparation-package.log', 'raw_log_sha256': sha(out / 'preparation-package.log'),
    'note': 'Preparation candidate; rebuild from the evidence-bearing candidate before readiness.'})
formal_path = root / 'evaluation/evidence/0.16.1/manifest-clean-1671c70-v1/manifest.json'
formal = json.loads(formal_path.read_text())
assert formal['status'] == 'passed' and formal['consumer_commit'].startswith('1671c70')
assert formal['strict_patch_ready_passed'] == 2 and formal['target_worktrees_unchanged'] is True
assert not subprocess.check_output(['git', '-C', str(root), 'diff', '--name-only', formal['consumer_commit'], head,
                                  '--', 'cirrodata_skills', 'scripts', 'tests', 'schemas', 'skills',
                                  'knowledge-map/localization-rules.yaml', 'Makefile'])
write('manifest-replay-assessment.json', {'status': 'passed', 'validation_kind': 'committed_static_manifest_audit',
    'audit_commit': head, 'original_consumer_commit': formal['consumer_commit'],
    'report': formal_path.relative_to(root).as_posix(), 'sha256': sha(formal_path),
    'cases': formal['cases'], 'product_runtime_code_unchanged_since_replay': True,
    'new_candidate_preparation': False, 'new_runtime_execution': False,
    'old_approvals_reused': False, 'independent_held_out': False})
write('controlled-contract-assessment.json', {'status': 'passed', 'validation_kind': 'controlled_contract_tests',
    'source_commit': head, 'tests_passed': count, 'log': 'controlled-contract-tests.log',
    'sha256': sha(out / 'controlled-contract-tests.log'),
    'modules': ['test_v0161_contracts', 'test_patch_executor', 'test_patch_verifier', 'test_commit_planner',
                'test_localization_review', 'test_release_governance'],
    'live_fault_injection': False, 'real_doris_mutation': False,
    'fixture_approvals_are_not_human_release_approvals': True})
historic_root = root / 'evaluation/evidence/0.16.0/fe-be-v4-issue-verified-a636bf3-v4'
historic = json.loads((historic_root / 'manifest.json').read_text())
assert historic['control_commit'].startswith('a636bf3')
closures = []
for case in historic['cases']:
    report_path = historic_root / case['role'] / 'run/patch-verification/patch-verification-report.json'
    report = json.loads(report_path.read_text())
    assert case['status'] == report['status'] == 'issue_verified'
    assert case['same_command_and_test_hashes'] and case['before_exit_code'] == 1 and case['after_exit_code'] == 0
    assert len(report['checks']) == 17 and all(check['status'] == 'pass' for check in report['checks'])
    closures.append({'family': case['role'], 'baseline': case['baseline_commit'],
        'report': report_path.relative_to(root).as_posix(), 'sha256': sha(report_path),
        'status': report['status'], 'strict_checks_passed': len(report['checks']),
        'same_test_fail_before_pass_after_recorded': True})
write('historical-closure-assessment.json', {'status': 'passed', 'validation_kind': 'read_only_original_historical_closure_audit',
    'audit_commit': head, 'original_control_commit': historic['control_commit'], 'closures': closures,
    'original_archives_integrity_checked': True, 'original_binding_unchanged': True,
    'new_runtime_or_delivery': False, 'doris_mutation': False, 'independent_held_out': False})
scenarios = [
    ('fresh_install_and_skill_discovery', 'installation-assessment.json', 'isolated_clean_candidate_installation'),
    ('candidate_prepare_without_worktree_mutation', 'manifest-replay-assessment.json', 'committed_static_manifest_audit'),
    ('environment_blocked_stops_commit', 'controlled-contract-assessment.json', 'controlled_contract_tests'),
    ('issue_verified_local_delivery', 'historical-closure-assessment.json', 'read_only_original_historical_closure_audit'),
]
for number, (scenario, assessment, kind) in enumerate(scenarios, start=1):
    write(f'scenario-{number:02}/evidence.json', {'schema_version': 'cirrodata.release-evidence/v1',
        'product_version': '0.16.1', 'scenario': scenario, 'status': 'passed', 'validation_kind': kind,
        'completed_at': now, 'operator': 'codex-release-evidence-audit',
        'assessment': assessment, 'assessment_sha256': sha(out / assessment),
        'new_runtime_or_doris_delivery': False, 'independent_held_out': False,
        'automatic_release_authorized': False})
print(json.dumps({'completed_at': now, 'source_commit': head, 'controlled_tests': count,
                  'tracked_archive_members': members}, indent=2))
