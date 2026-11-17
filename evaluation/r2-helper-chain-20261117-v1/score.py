"""Score first-pass identity independently from assisted fragment reachability."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

p = argparse.ArgumentParser(); p.add_argument('--candidate-subdir', default=''); args = p.parse_args()
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; OUT = HERE / args.candidate_subdir
candidate = json.loads((OUT/'candidate.json').read_text()); control = Path(candidate['control'])
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for name, digest in candidate['sha256'].items():
    assert sha(control/name) == digest
assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain'])
reference = ROOT/'evaluation/context-selection-20261117-v1/candidate-2'
prior = json.loads((reference/'comparison.json').read_text())
protocol = json.loads((HERE/'protocol.json').read_text())
for binding in protocol['bindings'].values():
    assert sha(ROOT/binding['path']) == binding['sha256']
old_code = json.loads((reference/'candidate.json').read_text())
baseline_control = Path('/private/tmp/cirrodata-r2-helper-20261117/baseline-control')
for name, digest in old_code['sha256'].items():
    assert sha(baseline_control/name) == digest
lock = json.loads((ROOT/protocol['bindings']['input_lock']['path']).read_text())
locked = {r['case_id']:r for r in lock['cases']}
NEW = control.parent/'indexes-replay/replay'
summary = json.loads((NEW/'summary.json').read_text())
assert summary['control_commit'] == candidate['commit']
assert summary['labels_consumed_by_predictor'] is False
assert len(summary['cases']) == 20 and {r['case_id'] for r in summary['cases']} == set(locked)
keys = ('max_files','max_terms','max_inspected_files','max_blob_bytes','max_source_bytes',
        'inspected_bytes','inspected_files','golden_bytes','golden_files','total_search_probes')
cases = []
for row in summary['cases']:
    cid = row['case_id']; f = NEW/'reports'/f'{cid}.report.json'
    report = json.loads(f.read_text()); old = json.loads((reference/'checks/indexes-replay/replay/reports'/f'{cid}.report.json').read_text())
    assert row['input_sha256'] == locked[cid]['input_sha256']
    assert report['baseline_commit'] == locked[cid]['baseline']
    assert report['files'] == old['files'], cid
    assert all(report['budget'].get(k) == old['budget'].get(k) for k in keys), cid
    assert report['budget']['hypothesis_schedule'] == old['budget']['hypothesis_schedule'], cid
    catalog = report['budget']['helper_declaration_catalog']
    assert catalog['source_bytes_read'] == catalog['metadata_tree_lookups'] == 0
    assert len(catalog['declarations']) <= 512 and catalog['retained_bytes'] <= 262144
    assert not any(report[k] for k in ('allowed_files','allowed_test_files','required_tests','automatic_mutation_authorized'))
    cases.append(dict(case_id=cid, report_sha256=sha(f), context_equal=True, first_pass_questions_equal=True,
        physical_cost_equal=True, git_bytes=report['budget']['inspected_bytes'], reads=report['budget']['inspected_files'],
        catalog_entries=len(catalog['declarations']), catalog_bytes=catalog['retained_bytes'], catalog_truncated=catalog['truncated']))
metrics = prior['original_metrics']['candidate/shared_role_bridge']
assert (metrics['complete_hits'],metrics['known_unrelated'],metrics['context_count'],metrics['unclassified_context_count']) == (7,39,84,0)
# Equal ordered file/blob/inspection/assertion records have exactly the same
# separated scoring inputs. Reuse the previously independently reviewed truth;
# do not feed labels to the predictor or reinterpret unknown files.
original = [dict(case_id=r['case_id'], source=r['scores']['candidate/shared_role_bridge']['source_responsibility_hit'],
    necessary_test=r['scores']['candidate/shared_role_bridge']['necessary_test_evidence_hit'],
    complete=r['scores']['candidate/shared_role_bridge']['complete_responsibility_hit']) for r in prior['cases'] if r.get('cohort')=='original' and r.get('status')=='compared']
result = dict(format='r2-first-pass-comparison/v1',candidate_commit=candidate['commit'],
    baseline_commit=protocol['base_commit'], reference_snapshot=old_code['commit'],
    reference_comparison_sha256=sha(reference/'comparison.json'),
    scoring_method='identical_ordered_context_and_assertion_records_reuse_frozen_independent_truth',
    first_pass=metrics, original_cases=original, lost_hits=[], new_hits=[],
    noise_cap_passed=((metrics['known_unrelated']+metrics['unclassified_context_count'])*protocol['first_pass']['noise_upper_cap'][1]
        <= protocol['first_pass']['noise_upper_cap'][0]*metrics['context_count']), physical_budget_expanded=False,
    cases=cases, source_bytes_all20=sum(r['git_bytes'] for r in cases),
    assisted_followup_merged_into_first_pass=False, formal_quality_passed=False, release_ready=False)
path = OUT/'comparison.json'
assert not path.exists(), 'preserve frozen comparisons'
path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'first_pass':metrics,'source_bytes_all20':result['source_bytes_all20'],'cases_equal':len(cases)},ensure_ascii=False))
