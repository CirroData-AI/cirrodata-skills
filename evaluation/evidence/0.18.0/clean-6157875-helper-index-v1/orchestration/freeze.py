"""Freeze a clean new-index review, preserving changed and unreviewed results."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
commit = '6157875ce80aa41730c0f2dafd4d8ffa90a3d8eb'
version = '2026-11-09-v2.27-bounded-helper-declarations'
output = root / 'evaluation/evidence/0.18.0/clean-6157875-helper-index-v1'
prior = root / 'evaluation/evidence/0.18.0/clean-8e6f454-factory-navigation-v1'
development = root / 'evaluation/evidence/0.18.0/helper-declarations-development-v1'
new31 = Path('/private/tmp/v018-helper-clean-6157875-index31')
old31 = Path('/private/tmp/v018-final-clean.iFa2g6/investigation/index-7f5ba43')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path):
    return json.loads(path.read_bytes())

def save(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

def git(*args):
    return subprocess.check_output(['git', '-C', str(root), *args])

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))

assert git('rev-parse', 'HEAD').decode().strip() == commit
assert not git('status', '--porcelain', '--untracked-files=all')
tests = Path('/private/tmp/v018-helper-clean-6157875-full-tests.log').read_text()
assert re.search(r'^Ran 991 tests in [0-9.]+s$', tests, re.M) and re.search(r'^OK$', tests, re.M)
for packet in (prior, development):
    for row in load(packet / 'inventory.json')['files']:
        path = packet / row['path']
        assert path.stat().st_size == row['size_bytes'] and sha(path) == row['sha256']
retrieval = load(base / 'investigation/summary.json')
assert retrieval['control_commit'] == commit and retrieval['control_clean_before_and_after']
assert len(retrieval['cases']) == 20 and not retrieval['labels_consumed_by_predictor']
old_rows = {r['case_id']: r for r in load(prior / 'investigation/summary.json')['cases']}
comparison = []
for row in retrieval['cases']:
    cid = row['case_id']
    before_path = prior / 'investigation/reports' / (cid + '.report.json')
    after_path = base / 'investigation/reports' / (cid + '.report.json')
    before, after = load(before_path), load(after_path)
    assert sha(after_path) == row['report_sha256']
    assert old_rows[cid]['input_sha256'] == row['input_sha256']
    assert before['baseline_commit'] == after['baseline_commit'] == row['baseline_commit']
    assert not after['allowed_files'] and not after['allowed_test_files'] and not after['required_tests']
    budget = after['budget']
    assert budget['inspected_bytes'] <= 262144 and budget['total_search_probes'] <= 12
    assert budget['deferred_written_dependencies']['metadata_tree_lookups'] + budget['deferred_indexed_operations']['metadata_tree_lookups'] <= 8
    changed = row['baseline_commit'] == '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'
    paths_before, paths_after = [r['path'] for r in before['files']], [r['path'] for r in after['files']]
    comparison.append({'case_id': cid, 'input_sha256': row['input_sha256'],
        'baseline_commit': row['baseline_commit'], 'index_rebuilt': changed,
        'classification': 'rebuilt_index_investigation' if changed else 'unchanged_index_control_not_new_capability',
        'before_report_sha256': sha(before_path), 'after_report_sha256': sha(after_path),
        'added_paths': sorted(set(paths_after) - set(paths_before)),
        'removed_paths': sorted(set(paths_before) - set(paths_after)),
        'path_order_same': paths_before == paths_after,
        'before_initial_source_bytes': before['budget']['inspected_bytes'],
        'after_initial_source_bytes': budget['inspected_bytes'],
        'top5_hypothesis_groups_before': [h['group'] for h in before['budget']['hypothesis_schedule']['hypotheses'][:5]],
        'top5_hypothesis_groups_after': [h['group'] for h in budget['hypothesis_schedule']['hypotheses'][:5]],
        'context_classification': 'not_newly_approved', 'quality_metrics_calculated': False})
assert sum(r['index_rebuilt'] for r in comparison) == 11
changed_rows = [r for r in comparison if not r['path_order_same']]
assert {r['case_id'] for r in changed_rows} == {'issue-51188-mysql-local-infile', 'issue-66419-mysql-load-reserved-identifier'}
action = load(base / 'helper-action-binding.json')
assert action['control_commit'] == commit and action['control_clean_before_and_after'] and action['returncode'] == 0
helper = load(base / 'investigation/generated-helper-action/summary.json')
assert helper['interpretation'] == 'inconclusive' and helper['physical_second_stage_source_bytes'] == 131392
assert helper['repeat_source_bytes'] == 0 and helper['repeat_cache_bytes'] == 131392
assert helper['initial_prediction_preserved'] and not helper['permissions']
nonreg = load(base / 'non-regression/evidence/summary.json')
assert nonreg['control_commit'] == commit and nonreg['rows'] == 6
assert nonreg['nine_case_repository_replay'] == 'passed'
# A difference remains a difference. Do not assert or fabricate an aggregate pass.
assert nonreg['status'] in ('passed', 'difference_requires_review')
indexes = [('branch-3.1', new31),
           ('branch-4.0', base / 'non-regression/index-branch-4.0'),
           ('branch-4.1', base / 'non-regression/index-branch-4.1')]
for branch, index in indexes:
    binding = load(index / 'summary.json')['repository_binding']
    assert binding['producer_version'] == version
    for name, expected in binding['index_files_sha256'].items():
        assert sha(index / name) == expected
for name, expected in load(development / 'binding.json')['index_files_sha256'].items():
    assert sha(new31 / name) == expected

proofs = []
groups = [
    ('recovery_and_controlled_drift_reused_not_rerun', ['cirrodata_skills/' + name + '.py' for name in
        ('index_binding', 'investigation_session', 'investigation_cycle', 'investigation_proposals', 'investigation_guidance')]),
    ('retained_quality_consumers_unchanged_not_new_arm_scoring', ['evaluation/' + name + '.py' for name in
        ('investigation_arms', 'investigation_extensions', 'investigation_quality', 'investigation_scoring', 'review_batches', 'review_consumption')]),
    ('frozen_quality_thresholds_and_permissions_unchanged', ['evaluation/global-investigation-v1/thresholds-v1.json', 'schemas', 'knowledge-map', 'Makefile']),
    ('context_and_nine_case_consumers_unchanged_new_index_only', ['scripts/context_pack.py',
        'scripts/replay_localization_cohort.py', 'scripts/evaluate_localization.py', 'scripts/compare_localization_reports.py']),
]
for scope, names in groups:
    for name in names:
        assert (root / name).exists(), name
    args = ['diff', '--exit-code', '8e6f454', commit, '--', *names]
    assert not git(*args)
    proofs.append({'scope': scope, 'args': args, 'returncode': 0})

output.mkdir(parents=True, exist_ok=False)
shutil.copytree(base / 'investigation', output / 'investigation')
nonreg_out = output / 'non-regression'; nonreg_out.mkdir()
shutil.copytree(base / 'non-regression/evidence', nonreg_out / 'evidence')
for name in ('replay.py', 'adaptation.json'):
    shutil.copyfile(base / 'non-regression' / name, nonreg_out / name)
index_audit = output / 'index-audit'; index_audit.mkdir()
shutil.copyfile(old31 / 'summary.json', index_audit / 'branch-3.1-prior-summary.json')
for branch, index in indexes:
    shutil.copyfile(index / 'summary.json', index_audit / (branch + '-summary.json'))
old_symbols = Counter(map(canonical, map(json.loads, (old31 / 'symbols.jsonl').read_text().splitlines())))
new_symbols = Counter(map(canonical, map(json.loads, (new31 / 'symbols.jsonl').read_text().splitlines())))
removed_symbols = old_symbols - new_symbols
assert not removed_symbols
added_symbols = new_symbols - old_symbols
with (index_audit / 'branch-3.1-added-symbols.jsonl').open('x') as handle:
    for value, count in sorted(added_symbols.items()):
        for _ in range(count):
            handle.write(value + '\n')
record_deltas = {}
for name in ('files.jsonl', 'tests.jsonl'):
    old = {r['path']: r for r in map(json.loads, (old31 / name).read_text().splitlines())}
    new = {r['path']: r for r in map(json.loads, (new31 / name).read_text().splitlines())}
    assert old.keys() == new.keys()
    record_deltas[name] = {'paths_added': [], 'paths_removed': [],
        'changed_record_paths': sorted(p for p in old if old[p] != new[p])}
save(index_audit / 'branch-3.1-delta.json', {'old_symbols': sum(old_symbols.values()),
    'new_symbols': sum(new_symbols.values()), 'added_symbols': sum(added_symbols.values()),
    'removed_symbols': 0, 'record_deltas': record_deltas,
    'interpretation': 'lexical_declarations_not_test_coverage_or_necessary_responsibilities'})
implementation = output / 'implementation'; implementation.mkdir()
for name in git('ls-files', 'cirrodata_skills', 'scripts/build_repo_index.py').decode().splitlines():
    if name.endswith('.py'):
        assert (root / name).read_bytes() == git('show', commit + ':' + name)
        target = implementation / name; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, target)
orchestration = output / 'orchestration'; orchestration.mkdir()
for path in sorted(base.iterdir()):
    if path.is_file():
        shutil.copyfile(path, orchestration / path.name)
for name in ('v018-helper-clean-6157875-full-tests.log', 'v018-helper-clean-6157875-index31.log',
             'v018-helper-precommit-review.log', 'v018-helper-precommit-gates.log'):
    shutil.copyfile(Path('/private/tmp') / name, orchestration / name)
save(output / 'comparison.json', {'cases': comparison, 'new_index_attempts': 11,
    'unchanged_index_controls': 9, 'changed_context_attempts': len(changed_rows),
    'unreviewed_changes_retained': True, 'quality_non_regression_proven': False,
    'quality_metrics_calculated': False})
save(output / 'reuse-proof.json', {'checks': proofs, 'prior_inventory_sha256': sha(prior / 'inventory.json'),
    'reused_recoveries': 2, 'reused_active_interruption': True, 'reused_controlled_drift_rejection': True,
    'new_helper_action_executed': True, 'old_responsibilities_require_resigning': False})
threshold = root / 'evaluation/global-investigation-v1/thresholds-v1.json'
save(output / 'quality-scope.json', {'status': 'blocked_not_evaluated_on_new_arm',
    'thresholds_sha256': sha(threshold), 'thresholds_changed': False,
    'retained_arm_only': {'source_labels': 12, 'scorable_cases': 5},
    'new_arm_scored_cases': None, 'new_arm_eligible_cases': None,
    'new_arm_context_quality': 'not_newly_approved', 'new_coverage_status': 'pending',
    'old_approved_facts_require_resigning': False, 'new_human_approvals': 0,
    'top5_recall': None, 'unrelated_context_fraction': None, 'quality_metrics_calculated': False,
    'reason': 'New predictions and changed contexts are not the retained arms. No aggregate quality or coverage pass is inferred.'})
save(output / 'binding.json', {'control_commit': commit, 'control_clean_during_execution': True,
    'tests': 991, 'attempts': 20, 'new_index_investigation_attempts': 11,
    'unchanged_index_controls': 9, 'unchanged_auth_controls_claim_new_capability': False,
    'changed_load_contexts': 2, 'new_helper_actions': 1, 'helper_action_interpretation': 'inconclusive',
    'nine_case_repository_replay': 'passed', 'fresh_producer_crossbranch_selection_status': nonreg['status'],
    'newly_executed_recoveries': 0, 'old_recovery_evidence_reused': True,
    'quality_metrics_calculated': False, 'quality_status': 'blocked', 'release_ready': False,
    'existing_facts_require_resigning': False, 'new_human_approvals': 0,
    'old_predictions_overwritten': False, 'runtime_executed': False, 'doris_source_modified': False,
    'investigation_allowed_files': [], 'investigation_required_tests': [], 'new_held_out_claim': False,
    'predecessor_control_commit': '8e6f4549e37719a852805dd6321723126883c3d9',
    'development_inventory_sha256': sha(development / 'inventory.json')})
members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
           for p in sorted(output.rglob('*')) if p.is_file()]
save(output / 'inventory.json', {'format': 'commit-bound-helper-index-review/v1', 'files': members})
print('FROZEN', len(members), sha(output / 'inventory.json'))
