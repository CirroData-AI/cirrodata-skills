"""One final evidence archive and a terminal, non-release decision."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
RESULTS = BASE / 'results'
WORK = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
COMMIT = '4b13e25f6681be26e12feceb1a50e2b119a14f29'
OUT = WORK / 'evaluation/evidence/0.18.0/final-4b13e25-v1'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path): return json.loads(path.read_bytes())
def git(repo, *args): return subprocess.check_output(['git', '-C', str(repo), *args]).decode().strip()
def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream: stream.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


assert git(CONTROL, 'rev-parse', 'HEAD') == COMMIT
assert not git(CONTROL, 'status', '--porcelain', '--untracked-files=all')
assert git(WORK, 'rev-parse', 'HEAD') == COMMIT
phases = ('engineering', 'investigation', 'actions', 'recovery', 'nonregression', 'quality')
for phase in phases:
    row = load(RESULTS / (phase + '-binding.json'))
    assert row['control_commit'] == COMMIT and row['control_clean_before_and_after']
    assert not row['new_permissions'] and row['new_human_approvals'] == 0
log = (RESULTS / 'engineering.log').read_text()
assert re.search(r'^Ran 1078 tests in [0-9.]+s$', log, re.M) and re.search(r'^OK$', log, re.M)
summary = load(RESULTS / 'investigation/summary.json')
assert len(summary['cases']) == 20 and not summary['labels_consumed_by_predictor']
comparisons = []
prior = CONTROL / 'evaluation/evidence/0.18.0/duty-semantics-development-20261112-v1/round-v5/reports'
old = CONTROL / 'evaluation/evidence/0.18.0/clean-426eb36-type-helper-v1/investigation/reports'
for case in summary['cases']:
    name = case['case_id'] + '.report.json'
    current = load(RESULTS / 'investigation/reports' / name)
    development, previous = load(prior / name), load(old / name)
    paths = lambda r: [x['path'] for x in r['files']]
    assert sha(RESULTS / 'investigation/reports' / name) == case['report_sha256']
    assert current['allowed_files'] == current['allowed_test_files'] == current['required_tests'] == []
    assert not current['automatic_mutation_authorized']
    comparisons.append({'case_id': case['case_id'], 'input_sha256': case['input_sha256'],
        'report_sha256': case['report_sha256'], 'same_order_as_frozen_v5': paths(current) == paths(development),
        'same_cost_as_frozen_v5': current['budget']['inspected_bytes'] == development['budget']['inspected_bytes'],
        'same_order_as_426eb36': paths(current) == paths(previous),
        'cost_426eb36': previous['budget']['inspected_bytes'], 'cost_current': current['budget']['inspected_bytes'],
        'interpretation': 'engineering_difference_only_not_quality_approval'})
actions = load(RESULTS / 'actions/summary.json')
assert not actions['new_permissions'] and actions['new_approvals'] == 0
assert all(r.get('repeat_source_bytes', 0) == 0 for r in actions['cases'])
recovery = load(RESULTS / 'recovery/evidence/summary.json')
assert len(recovery['cases']) == 2
assert all(r['identical_request_new_source_read_bytes'] == 0 and r['original_report_preserved'] for r in recovery['cases'])
drift = load(RESULTS / 'recovery/controlled-drift.json')
assert drift['observed'] == 'rejected' and drift['history_and_read_ledger_unchanged']
nonreg = load(RESULTS / 'non-regression/evidence/summary.json')
nine = load(RESULTS / 'non-regression/evidence/nine-case-comparison.json')
cloud = load(RESULTS / 'non-regression/evidence/nine-case-evaluation.json')['metrics']['blocker_accuracy']
quality = load(RESULTS / 'quality/quality.json')
assert quality['attempt_denominator'] == 20
assert not quality['quality_metrics_calculated'] and quality['status'] == 'blocked'

OUT.mkdir(exist_ok=False)
# All formal outputs are retained except the reproducible large nine-case index;
# its exact binding/summary is preserved separately. No old artifact is deleted.
for path in RESULTS.iterdir():
    if path.name == 'non-regression':
        target = OUT / path.name; target.mkdir()
        for child in path.iterdir():
            if child.name == 'nine-case-workspace':
                for name in ('inputs', 'predictions', 'runs'):
                    if (child / name).exists(): shutil.copytree(child / name, target / child.name / name)
                (target / 'nine-case-index').mkdir()
                shutil.copyfile(child / 'repo-index/summary.json', target / 'nine-case-index/summary.json')
            elif child.is_dir(): shutil.copytree(child, target / child.name)
            elif child.is_file(): shutil.copyfile(child, target / child.name)
    elif path.is_dir(): shutil.copytree(path, OUT / path.name)
    elif path.is_file(): shutil.copyfile(path, OUT / path.name)
sources = load(CONTROL / 'evaluation/finalization/v0180-sources.json')['sources']
(OUT / 'index-audit').mkdir()
for row in sources:
    assert git(Path(row['repo']), 'rev-parse', 'HEAD') == row['baseline']
    assert not git(Path(row['repo']), 'status', '--porcelain', '--untracked-files=all')
    shutil.copyfile(Path(row['index']) / 'summary.json', OUT / 'index-audit' / (row['branch'] + '.json'))
save(OUT / 'comparison-to-frozen-inputs.json', {'cases': comparisons, 'all_attempts_preserved': True})
save(OUT / 'final-decision.json', {'control_commit': COMMIT,
    'decision': 'do_not_release_v0.18.0', 'automatic_development': 'stopped',
    'original_scope_complete': False,
    'fixed_checklist_completed': True, 'tests': 1078, 'fresh_investigations': 20,
    'fresh_explicit_reads': len([r for r in actions['cases'] if r.get('source_bytes') is not None]),
    'real_recovery_comparisons': 2, 'controlled_drift': 'rejected',
    'nine_case_comparison': nine['status'], 'six_branch_comparisons': nonreg['status'],
    'historical_cloud_blocker_accuracy': cloud,
    'structured_source_labels_verified': quality['structured_labels_verified'],
    'scored_autonomous_cases': quality['scored_autonomous_cases'], 'domain_counts': quality['domain_counts'],
    'quality_status': quality['status'], 'quality_metrics_calculated': quality['quality_metrics_calculated'],
    'thresholds_changed': False, 'old_approvals_reused_without_resigning': True,
    'new_permissions': [], 'candidate_generated_or_applied': False, 'doris_modified_or_run': False,
    'version': '0.17.0', 'version_bumped': False, 'push_tag_release_performed': False,
    'reasons': ['Original independent quality/coverage gates remain blocked.',
        'Permission/lifecycle investigation effectiveness and complex helper value-flow claims remain unclosed.',
        'No scope revision or experimental release exception has been approved.'],
    'terminal_action': 'stop_feature_expansion_and_report_no_release_not_another_rule_or_receipt_cycle'})
shutil.copyfile(Path(__file__), OUT / 'archive_final.py')
shutil.copyfile(CONTROL / 'evaluation/operators/final_v018_closeout.py', OUT / 'final_v018_closeout.py')
for path in (CONTROL / 'evaluation/finalization/v0180-sources.json', CONTROL / 'docs/v0.18.0-final-freeze-2026-11-12.md'):
    shutil.copyfile(path, OUT / path.name)
assert not git(CONTROL, 'status', '--porcelain', '--untracked-files=all')
save(OUT / 'inventory.json', {'files': [{'path': str(p.relative_to(OUT)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
    for p in sorted(OUT.rglob('*')) if p.is_file()]})
for row in load(OUT / 'inventory.json')['files']:
    path = OUT / row['path']; assert sha(path) == row['sha256'] and path.stat().st_size == row['size_bytes']
print('FINAL_CLOSED_NO_RELEASE', len(load(OUT / 'inventory.json')['files']), sha(OUT / 'inventory.json'))
