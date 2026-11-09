"""Keep uncommitted helper-index development separate from clean verification."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path('/private/tmp/v018-helper-declarations-replay-v1')
index = Path('/private/tmp/v018-helper-declarations-index31-v1')
repo = Path('/private/tmp/v018-protocol-build.Q96p9J/doris31')
output = root / 'evaluation/evidence/0.18.0/helper-declarations-development-v1'
prior = root / 'evaluation/evidence/0.18.0/clean-8e6f454-factory-navigation-v1/investigation'
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    return json.loads(path.read_bytes())
def save(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
def git(*args):
    return subprocess.check_output(['git', '-C', str(root), *args])

assert git('rev-parse', 'HEAD').decode().startswith('88dcdcd')
tests = Path('/private/tmp/v018-helper-declarations-full-tests-v1.log').read_text()
assert re.search(r'^Ran 991 tests in [0-9.]+s$', tests, re.M) and re.search(r'^OK$', tests, re.M)
summary = load(base / 'summary.json')
assert len(summary['cases']) == 6 and summary['labels_consumed_by_predictor'] is False
action = load(base / 'generated-helper-action/summary.json')
assert action['interpretation'] == 'inconclusive' and action['repeat_source_bytes'] == 0
assert action['physical_second_stage_source_bytes'] == 131392 and not action['permissions']
index_summary = load(index / 'summary.json')
assert index_summary['repository_binding']['producer_version'] == '2026-11-09-v2.27-bounded-helper-declarations'
baseline = index_summary['repository_binding']['head_sha']
assert baseline == '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'
assert not subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain'])
for name, expected in index_summary['repository_binding']['index_files_sha256'].items():
    assert sha(index / name) == expected
old_rows = {r['case_id']: r for r in load(prior / 'summary.json')['cases']}
comparison = []
for row in summary['cases']:
    cid = row['case_id']
    assert old_rows[cid]['input_sha256'] == row['input_sha256']
    before, after = load(prior / 'reports' / (cid + '.report.json')), load(base / (cid + '.report.json'))
    assert before['baseline_commit'] == after['baseline_commit'] == row['baseline_commit']
    assert not after['allowed_files'] and not after['allowed_test_files'] and not after['required_tests']
    assert after['budget']['inspected_bytes'] <= 262144
    comparison.append({'case_id': cid, 'same_frozen_input': True, 'baseline_commit': row['baseline_commit'],
        'before_report_sha256': sha(prior / 'reports' / (cid + '.report.json')), 'after_report_sha256': row['report_sha256'],
        'index_changed': row['baseline_commit'] == baseline,
        'added_paths': sorted({r['path'] for r in after['files']} - {r['path'] for r in before['files']}),
        'removed_paths': sorted({r['path'] for r in before['files']} - {r['path'] for r in after['files']}),
        'context_quality': 'unreviewed', 'quality_metrics_calculated': False})
output.mkdir(parents=True, exist_ok=False)
shutil.copytree(base, output / 'replay')
meta = output / 'index-audit'; meta.mkdir()
shutil.copyfile(index / 'summary.json', meta / 'summary.json')
rows = []
for line in (index / 'symbols.jsonl').read_text().splitlines():
    row = json.loads(line)
    if row['name'] in ('testFoldConst', 'check_function', 'createMV'):
        rows.append(row)
assert any(row['name'] == 'testFoldConst' for row in rows) and any(row['name'] == 'check_function' for row in rows)
# This is a post-prediction audit of observed helper spellings, not predictor
# input, approved responsibilities, compiler resolution or test coverage.
blobs = output / 'source-blobs'; blobs.mkdir()
for row in rows:
    spec = baseline + ':' + row['path']
    blob = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', spec]).decode().strip()
    raw = subprocess.check_output(['git', '-C', str(repo), 'cat-file', 'blob', blob])
    assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == blob
    target = blobs / blob
    if not target.exists():
        with target.open('xb') as handle:
            handle.write(raw)
    row['audit_blob_id'] = blob
    row['audit_source_sha256'] = hashlib.sha256(raw).hexdigest()
save(meta / 'observed-helper-declarations.json', {'stage': 'post_prediction_source_audit_not_predictor_input',
    'rows': rows, 'receiver_and_overload_resolution': 'not_evaluated', 'coverage': 'unreviewed', 'required_tests': []})
save(output / 'comparison.json', {'cases': comparison, 'new_cases': 0, 'quality_metrics_calculated': False})
implementation = output / 'implementation'
names = ['scripts/build_repo_index.py', 'scripts/VERSIONS.md', 'scripts/VERSIONS.zh-CN.md',
    'cirrodata_skills/helper_declarations.py', 'cirrodata_skills/sql_assertion_evidence.py', 'tests/test_helper_declarations.py']
for name in names:
    path = implementation / name; path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / name, path)
orchestration = output / 'orchestration'; orchestration.mkdir()
logs = ['v018-helper-declarations-targeted-v1.log', 'v018-helper-declarations-targeted-v2.log',
    'v018-helper-declarations-targeted-v3.log', 'v018-helper-declarations-full-tests-v1.log',
    'v018-helper-declarations-gates-v1.log', 'v018-helper-declarations-no-repo.log',
    'v018-helper-declarations-compile.log', 'v018-helper-declarations-index31-v1.log',
    'v018-helper-declarations-replay-launch.py', 'v018-helper-declarations-replay.py',
    'v018-helper-declarations-replay-adaptation.json', 'v018-helper-declarations-replay.log',
    'v018-helper-declarations-action-launch.py', 'v018-helper-declarations-action.log']
for name in logs:
    shutil.copyfile(Path('/private/tmp') / name, orchestration / name)
shutil.copyfile(Path(__file__), orchestration / 'freeze.py')
save(output / 'binding.json', {'classification': 'uncommitted_development_not_clean_acceptance',
    'base_control_commit': git('rev-parse', 'HEAD').decode().strip(), 'control_clean': False, 'tests': 991,
    'source_snapshots': [{'path': name, 'sha256': sha(root / name)} for name in names],
    'producer_version': index_summary['repository_binding']['producer_version'],
    'index_files_sha256': index_summary['repository_binding']['index_files_sha256'],
    'metadata_changed_attempts': 4, 'unchanged_metadata_auth_controls': 2, 'new_cases': 0,
    'explicit_helper_read_interpretation': 'inconclusive', 'new_human_approvals': 0,
    'existing_source_approvals_require_resigning': False, 'old_predictions_overwritten': False,
    'required_tests': [], 'allowed_files': [], 'quality_status': 'blocked', 'quality_metrics_calculated': False,
    'runtime_executed': False, 'doris_source_modified': False, 'held_out_claim': False, 'release_ready': False,
    'remaining': ['native_call_argument_to_helper_binding', 'helper_assertion_and_golden_contract',
        'business_authorization_traversal', 'independent_coverage_and_quality']})
members = [{'path': str(path.relative_to(output)), 'size_bytes': path.stat().st_size, 'sha256': sha(path)}
           for path in sorted(output.rglob('*')) if path.is_file()]
save(output / 'inventory.json', {'format': 'helper-declaration-development/v1', 'files': members})
print('FROZEN', len(members), sha(output / 'inventory.json'))
