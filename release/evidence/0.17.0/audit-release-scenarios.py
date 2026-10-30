from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import shutil
import subprocess

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
OUT = ROOT / 'release/evidence/0.17.0'
DIST = BASE / 'package-94f657c'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(name, value):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')

def copy(path, relative):
    target = OUT / relative
    assert not target.exists()
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, target)

assert subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain']) == b''
head = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
assert head == '94f657c11a6a6f6588d1807b59860ee3d63c6bb8'
package = json.loads((BASE / 'package-preparation-v3-result.json').read_bytes())
assert package['returncode'] == 0 and package['source_commit'] == head
manifest = json.loads((DIST / 'release-manifest.json').read_bytes())
assert manifest['product_version'] == '0.17.0' and manifest['source_commit'] == head and manifest['source_dirty'] is False
log = (BASE / 'package-preparation-v3.log').read_text()
assert 'Ran 572 tests' in log and '\nOK\n' in log and 'Installed release smoke passed:' in log and 'Release archive valid:' in log
assert 'codex_skills=5, hermes_skills=5, claude_code_skills=5, generic_skills=5' in log
controlled = json.loads((BASE / 'controlled-contracts-v2-result.json').read_bytes())
assert controlled['status'] == 'passed'
assert not subprocess.check_output(['git', '-C', str(ROOT), 'diff', '--name-only', controlled['source_commit'], head,
    '--', 'tests', 'scripts', 'cirrodata_skills', 'schemas', 'knowledge-map', 'skills', 'Makefile'])
assert controlled['log_sha256'] == sha(BASE / 'controlled-contracts-v2.log')
tracked = set(subprocess.check_output(['git', '-C', str(ROOT), 'ls-files', '-z']).decode().split('\0'))
members = 0
for inventory in sorted((ROOT / 'evaluation/evidence/0.17.0').glob('*/SHA256SUMS')):
    for line in inventory.read_text().splitlines():
        expected, relative = line.split('  ', 1)
        path = inventory.parent / relative
        assert sha(path) == expected and path.relative_to(ROOT).as_posix() in tracked
        members += 1
assert members == 1427
assert not subprocess.check_output(['git', '-C', str(ROOT), 'diff', '--name-only', '7961245', head,
    '--', 'scripts', 'cirrodata_skills', 'schemas', 'skills', 'knowledge-map', 'Makefile', '.github'])
now = datetime.now(timezone.utc).isoformat()
for name in ('package-preparation-v3.log', 'package-preparation-v3-result.json', 'package-preparation-v3.py',
             'controlled-contracts.log', 'controlled-contracts.py', 'controlled-contracts-v2.log',
             'controlled-contracts-v2-result.json', 'controlled-contracts-v2.py'):
    copy(BASE / name, name)
copy(DIST / 'release-manifest.json', 'preparation-release-manifest.json')
copy(DIST / 'release-checksums.txt', 'preparation-release-checksums.txt')
copy(Path(__file__), 'audit-release-scenarios.py')
write('installation-assessment.json', {'status': 'passed', 'validation_kind': 'isolated_clean_candidate_installation',
    'source_commit': head, 'source_dirty': False, 'product_version': '0.17.0', 'tests_passed': 572,
    'profiles': ['codex', 'hermes', 'claude-code', 'generic'], 'skills_per_profile': 5,
    'package_log_sha256': sha(BASE / 'package-preparation-v3.log'), 'artifact_hashes': package['artifacts'],
    'note': 'Preparation package; freeze all core receipts and rebuild the actual approval candidate.'})
replay_root = ROOT / 'evaluation/evidence/0.17.0/acceptance-recheck-7961245-v1'
comparison = json.loads((replay_root / 'repository-rechecks/nine-case-comparison.json').read_bytes())
cross = json.loads((replay_root / 'cross-branch-manifests-v2/scope-set-review.json').read_bytes())
selection = json.loads((replay_root / 'repository-rechecks/selection-differences-review.json').read_bytes())
assert comparison['status'] == 'passed' and cross['status'] == 'passed'
assert len(cross['rows']) == 4 and len(selection['rows']) == 6
write('manifest-replay-assessment.json', {'status': 'passed', 'validation_kind': 'committed_static_manifest_audit',
    'audit_commit': head, 'original_control_commit': '79612456e8dd097270649daff3d0ff7497c24dbe',
    'nine_case_comparison_sha256': sha(replay_root / 'repository-rechecks/nine-case-comparison.json'),
    'four_new_4x_manifest_rows': cross['rows'], '3_1_rows_covered_by_nine_case': True,
    'six_source_selection_core_equal': True, 'raw_diagnostic_equality_claim': False,
    'historical_cloud_blocker_accuracy': 0.888889, 'permission_array_order_difference_preserved': True,
    'runtime_code_unchanged_since_replay': True, 'new_candidate_preparation': False, 'new_runtime_execution': False,
    'tracked_raw_evidence_members_verified': members, 'independent_held_out': False})
write('controlled-contract-assessment.json', {**controlled, 'audit_commit': head,
    'test_and_runtime_code_unchanged_since_execution': True,
    'fixture_approvals_are_not_release_approvals': True})
formal = ROOT / 'evaluation/evidence/0.17.0/formal-verification-v6-7961245-v1'
report_path = formal / 'run/patch-verification/patch-verification-report.json'
report = json.loads(report_path.read_bytes())
tests = json.loads((formal / 'run/test-runs/test-execution-report.json').read_bytes())
assert report['status'] == 'issue_verified' and not report['errors'] and len(report['checks']) == 17
assert all(item['status'] == 'pass' for item in report['checks'])
assert tests['summary']['status'] == 'passed' and len(tests['results']) == 1 and tests['dry_run'] is False
assert tests['regression_lifecycle']['before']['log_sha256'] == sha(formal / 'bound-runtime/before-regression.log')
assert tests['regression_lifecycle']['after']['log_sha256'] == sha(formal / 'bound-runtime/after-resume-1/after-regression.log')
assessment_path = ROOT / 'evaluation/evidence/0.17.0/69490-baseline-applicability-7961245-v1/observation/review-assessment.json'
assessment = json.loads(assessment_path.read_bytes())
approval = json.loads((replay_root / 'acceptance-amendment-approval.json').read_bytes())
assert assessment['status'] == 'baseline_inapplicable_to_reported_wrong_result' and not assessment['environment_blocked']
assert approval['verbatim_answer'] == '批准该口径修订，保留阻断案例' and approval['assessment_sha256'] == sha(assessment_path)
for source, name in ((report_path, 'patch-verification-report.json'),
    (formal / 'run/test-runs/test-execution-report.json', 'test-execution-report.json'),
    (formal / 'run/test-runtime/test-runtime-preflight.json', 'runtime-preflight.json'),
    (formal / 'bound-runtime/before-regression.log', 'before-regression.log'),
    (formal / 'bound-runtime/after-resume-1/after-regression.log', 'after-regression.log'),
    (formal / 'bound-runtime/build-proof.json', 'build-proof.json'),
    (assessment_path, '69490-assessment.json'), (replay_root / 'acceptance-amendment-approval.json', '69490-acceptance-amendment-approval.json')):
    copy(source, 'runtime-proof/' + name)
write('current-verification-assessment.json', {'status': 'passed', 'validation_kind': 'current_development_frozen_runtime_verification_audit',
    'audit_commit': head, '68716_verification_status': 'issue_verified', 'verifier_checks_passed': 17,
    'report_sha256': sha(report_path), 'same_test_lifecycle_verified': True, 'formal_required_test_actually_rerun': True,
    '69490_status': assessment['status'], '69490_scope_amendment_explicitly_approved': True,
    'two_repairs_claim': False, 'new_runtime_or_doris_delivery': False, 'independent_held_out': False,
    'full_maven_rebuild': False, 'original_run_and_failure_evidence_unchanged': True})
for number, (scenario, name, kind) in enumerate([
    ('fresh_install_and_skill_discovery', 'installation-assessment.json', 'isolated_clean_candidate_installation'),
    ('candidate_prepare_without_worktree_mutation', 'manifest-replay-assessment.json', 'committed_static_manifest_audit'),
    ('environment_blocked_stops_commit', 'controlled-contract-assessment.json', 'controlled_contract_tests'),
    ('issue_verified_local_delivery', 'current-verification-assessment.json', 'current_development_frozen_runtime_verification_audit')], start=1):
    write(f'scenario-{number:02}/evidence.json', {'schema_version': 'cirrodata.release-evidence/v1', 'product_version': '0.17.0',
        'scenario': scenario, 'status': 'passed', 'validation_kind': kind, 'completed_at': now,
        'operator': 'codex-release-evidence-audit', 'assessment': name, 'assessment_sha256': sha(OUT / name),
        'new_runtime_or_doris_delivery': False, 'independent_held_out': False, 'automatic_release_authorized': False})
core = [path for path in OUT.rglob('*') if path.is_file() and 'material-commit-recheck' not in path.parts
        and 'preparation-v1-blocked' not in path.parts and 'preparation-v2-blocked' not in path.parts
        and path.name not in {'SHA256SUMS', 'README.md'}]
files = {path.relative_to(OUT).as_posix(): sha(path) for path in core}
with (OUT / 'scenario-SHA256SUMS').open('x') as stream:
    stream.write(''.join(f'{digest}  {name}\n' for name, digest in sorted(files.items())))
print(json.dumps({'completed_at': now, 'scenarios': 4, 'source_commit': head, 'controlled_tests': controlled['tests_passed'],
    'core_entries': len(files), 'core_checksums_sha256': sha(OUT / 'scenario-SHA256SUMS')}, indent=2))
