from pathlib import Path
import json

BASE = Path(__file__).resolve().parent
OUT = BASE / 'cross-branch-manifests-v2'
original = json.loads((OUT / 'summary.json').read_bytes())
rows = []
for row in original['branch_4_0_and_4_1_rows']:
    actual = row['allowed_files']
    expected = row['expected_files']
    assert len(actual) == len(set(actual)) and set(actual) == set(expected)
    assert row['tests_match'] and row['source_unchanged'] and row['strict_patch_ready_passed'] and row['decision'] == 'resolved'
    rows.append({**row, 'scope_set_matches': True, 'raw_path_order_matches': actual == expected})
report = {'status': 'passed', 'scope_contract': 'Allowed-file permissions are a duplicate-free set, not a ranking-order contract across different branch trees.',
    'original_order_sensitive_summary_preserved': True, 'rows': rows,
    'ordering_difference': '4.1 FE has the same three allowed files in a different score-derived order; no file is added or removed.',
    'required_tests_exact_in_all_rows': True, 'all_worktrees_clean_and_unchanged': True,
    'runtime_qualification_or_held_out_claim': False}
with (OUT / 'scope-set-review.json').open('x') as stream:
    json.dump(report, stream, indent=2)
    stream.write('\n')
print(json.dumps({'status': report['status'], 'rows': len(rows), 'order_differences_preserved': sum(not x['raw_path_order_matches'] for x in rows)}))
