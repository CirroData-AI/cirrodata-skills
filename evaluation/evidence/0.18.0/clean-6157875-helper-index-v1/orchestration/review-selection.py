"""Post-prediction mechanical drift review; never semantic approval."""
import hashlib
import json
from pathlib import Path

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
rows = []
for branch in ('branch-3.1', 'branch-4.0', 'branch-4.1'):
    for family in ('fe', 'be'):
        name = branch + '-' + family + '.json'
        current_path = base / 'non-regression/evidence' / name
        prior_path = root / 'evaluation/evidence/0.18.0/clean-f86ca92-v1/non-regression' / name
        current, prior = json.loads(current_path.read_bytes()), json.loads(prior_path.read_bytes())
        old_paths, new_paths = [r['path'] for r in prior['rankings']], [r['path'] for r in current['rankings']]
        keys = sorted(k for k in set(prior['diagnostics']) | set(current['diagnostics'])
                      if prior['diagnostics'].get(k) != current['diagnostics'].get(k))
        rows.append({'branch': branch, 'family': family,
            'current_report_sha256': hashlib.sha256(current_path.read_bytes()).hexdigest(),
            'prior_report_sha256': hashlib.sha256(prior_path.read_bytes()).hexdigest(),
            'core_selection_same': current['core_selection_same'],
            'companions_same': current['companions_same'], 'budget_same': current['budget_same'],
            'path_order_same': old_paths == new_paths,
            'added_paths': sorted(set(new_paths) - set(old_paths)),
            'removed_paths': sorted(set(old_paths) - set(new_paths)),
            'changed_diagnostic_keys': keys,
            'before_source_bytes': prior['source_read_bytes'],
            'after_source_bytes': current['source_read_bytes'],
            'classification': ('selection_or_cost_changed_not_approved' if not all(current[k] for k in
                ('core_selection_same', 'companions_same', 'budget_same')) else
                'diagnostic_only_difference' if keys else 'same_selection_and_diagnostics'),
            'semantic_quality_review': 'not_inferred'})
with (base / 'selection-drift-review.json').open('x') as handle:
    handle.write(json.dumps({'status': 'selection_drift_preserved_not_non_regression_pass',
        'rows': rows, 'quality_metrics_calculated': False, 'new_human_approvals': 0,
        'thresholds_changed': False, 'release_ready': False}, indent=2) + '\n')
print(json.dumps([(r['branch'], r['family'], r['classification']) for r in rows]))
