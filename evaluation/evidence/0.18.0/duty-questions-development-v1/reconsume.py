"""Portable byte check for a development-only duty-question probe."""
import hashlib
import json
from pathlib import Path

BASE=Path(__file__).resolve().parent


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


inventory=json.loads((BASE/'inventory.json').read_bytes())
all_paths=list(BASE.rglob('*'))
assert not any(p.is_symlink() for p in all_paths)
actual={str(p.relative_to(BASE)) for p in all_paths if p.is_file() and p!=BASE/'inventory.json'}
assert actual=={r['path'] for r in inventory['files']}
assert len(actual)==len(inventory['files'])
for item in inventory['files']:
    path=BASE/item['path']
    assert path.resolve().is_relative_to(BASE) and path.stat().st_size==item['size_bytes'] and sha(path)==item['sha256']
summary=json.loads((BASE/'summary.json').read_bytes())
assert summary['mode']=='dirty_control_development_probe_not_formal_acceptance'
assert len(summary['cases'])==17 and len({r['case_id'] for r in summary['cases']})==17
assert summary['source_worktrees_unchanged'] is True
assert summary['quality_metrics_calculated'] is False and summary['independent_labels_consumed'] is False
assert not summary['runtime_executed'] and not summary['held_out_claim']
assert sum(r.get('action_cycle')=='assessed_unreviewed' for r in summary['cases'])==4
for name in ('investigation_hypotheses.py','investigation_relations.py'):
    assert sha(BASE/'source-snapshot'/name)==summary['product_source_sha256'][name]
for case in summary['cases']:
    report=BASE/(case['case_id']+'.report.json')
    assert sha(report)==case['report_sha256']
    value=json.loads(report.read_bytes())
    assert not value['allowed_files'] and not value['allowed_test_files'] and not value['required_tests']
    assert value['automatic_mutation_authorized'] is False
    assert case['display_paths_unchanged'] and case['initial_budget_unchanged']
    schedule=value['budget']['hypothesis_schedule']
    assert len(schedule['query_proposals'])<=8
    for chain in schedule['relation_review']['chains']:
        assert len(chain['edges'])==2 and chain['root_cause_confirmed'] is False
        assert chain['automatic_selection'] is False
print(json.dumps({'status':'development_bytes_reconsumed','reports':17,'action_cycles':4,
                  'quality_acceptance':False,'formal_clean_replay':False}))
