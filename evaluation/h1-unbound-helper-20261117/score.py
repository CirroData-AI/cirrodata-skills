"""Fixed first-pass equivalence and separately assisted unbound navigation evidence."""
import argparse
import hashlib
import json
from pathlib import Path

p=argparse.ArgumentParser();p.add_argument('--first-candidate',action='store_true');args=p.parse_args()
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];OUT=HERE/'candidate-1' if args.first_candidate else HERE
c=json.loads((OUT/'candidate.json').read_text());control=Path(c['control']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
protocol=json.loads((HERE/'protocol.json').read_text())
for ref in protocol['bindings']:assert sha(ROOT/ref['path'])==ref['sha256']
for name,digest in c['sha256'].items():assert sha(control/name)==digest
r2=ROOT/'evaluation/r2-helper-chain-20261117-v1';old=json.loads((r2/'comparison.json').read_text())
lock=json.loads((ROOT/'evaluation/release-gap-20261116/input-lock.json').read_text());locked={r['case_id']:r for r in lock['cases']}
new=control.parent/'indexes-replay/replay';summary=json.loads((new/'summary.json').read_text())
assert summary['control_commit']==c['commit'] and summary['labels_consumed_by_predictor'] is False
assert len(summary['cases'])==20 and {r['case_id'] for r in summary['cases']}==set(locked)
keys=('max_files','max_terms','max_inspected_files','max_blob_bytes','max_source_bytes',
      'inspected_bytes','inspected_files','golden_bytes','golden_files','total_search_probes')
rows=[]
for row in summary['cases']:
 cid=row['case_id'];path=new/'reports'/(cid+'.report.json');prior=r2/'checks/indexes-replay/replay/reports'/(cid+'.report.json')
 report=json.loads(path.read_text());reference=json.loads(prior.read_text())
 assert row['input_sha256']==locked[cid]['input_sha256'] and report['baseline_commit']==locked[cid]['baseline']
 assert report['files']==reference['files'],cid
 assert report['budget']['hypothesis_schedule']==reference['budget']['hypothesis_schedule'],cid
 assert all(report['budget'][k]==reference['budget'][k] for k in keys),cid
 b=report['budget'];nav=b['helper_declaration_catalog']
 assert len(nav['declarations'])+len(nav['files'])<=512 and nav['retained_bytes']<=262144
 assert nav['source_bytes_read']==nav['metadata_tree_lookups']==0
 assert b['native_companions']['shared_metadata_bytes']==reference['budget']['native_companions']['shared_metadata_bytes']
 assert not any(report[k] for k in ('allowed_files','allowed_test_files','required_tests','automatic_mutation_authorized'))
 rows.append(dict(case_id=cid,report_sha256=sha(path),files_and_assertions_equal=True,initial_questions_equal=True,
  source_bytes=b['inspected_bytes'],source_reads=b['inspected_files'],golden_bytes_included=b['golden_bytes'],
  loaded_metadata_bytes=b['native_companions']['shared_metadata_bytes'],
  catalog_records=len(nav['declarations'])+len(nav['files']),catalog_retained_bytes=nav['retained_bytes'],
  previous_catalog_retained_bytes=reference['budget']['helper_declaration_catalog']['retained_bytes'],
  report_bytes_delta=path.stat().st_size-prior.stat().st_size,catalog_truncated=nav['truncated']))
result=dict(format='h1-first-pass-comparison/v1',candidate_commit=c['commit'],baseline_commit=protocol['base_commit'],
 reference_prediction_snapshot=old['candidate_commit'],reference_comparison_sha256=sha(r2/'comparison.json'),
 scoring='identical_ordered_context_assertion_inputs_reuse_existing_independent_truth',
 first_pass=old['first_pass'],original_cases=old['original_cases'],lost_complete_hits=[],new_complete_hits=[],noise=[39,84],
 first_pass_noise_gate_passed=True,physical_costs_equal_all20=True,initial_hypothesis_plans_equal_all20=True,
 source_bytes_all20=sum(r['source_bytes'] for r in rows),navigation_metadata_output_changed=True,
 additional_catalog_retained_bytes_all20=sum(r['catalog_retained_bytes']-r['previous_catalog_retained_bytes'] for r in rows),
 cases=rows,followup_merged_into_first_pass=False,formal_quality='not_evaluated_for_current_whole_cohort',release_ready=False)
path=OUT/'comparison.json';assert not path.exists();path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('candidate_commit','first_pass','source_bytes_all20','additional_catalog_retained_bytes_all20')},ensure_ascii=False))
