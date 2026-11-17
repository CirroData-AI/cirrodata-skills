"""Check lossless catalog encoding and unchanged first-pass evidence, not new quality labels."""
import hashlib,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
c=load(HERE/'candidate.json');p=load(HERE/'protocol.json');control=Path(c['control'])
assert c['protocol_sha256']==sha(HERE/'protocol.json')
for ref in p['bindings']:assert sha(ROOT/ref['path'])==ref['sha256']
for name,digest in c['sha256'].items():assert sha(control/name)==digest
assert not subprocess.check_output(['git','status','--porcelain'],cwd=control)
new=control.parent/'indexes-replay/replay';summary=load(new/'summary.json');assert summary['control_commit']==c['commit'] and summary['labels_consumed_by_predictor'] is False
prior=ROOT/'evaluation/f1-cross-file-20261117';oldcomp=load(prior/'comparison.json');lock={r['case_id']:r for r in load(ROOT/'evaluation/release-gap-20261116/input-lock.json')['cases']}
assert len(summary['cases'])==20 and {r['case_id'] for r in summary['cases']}==set(lock)
def decode(catalog):
 rows=[]
 for row in catalog['files']:
  if isinstance(row,str):rows.append({'path':row,'type_name':Path(row).stem,'blob_id':None})
  else:rows.append(row)
 return rows
serialized=lambda value:len(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
keys=('max_files','max_terms','max_inspected_files','max_blob_bytes','max_source_bytes','inspected_bytes','inspected_files','golden_bytes','golden_files','total_search_probes')
rows=[]
for case in summary['cases']:
 cid=case['case_id'];file=new/'reports'/(cid+'.report.json');oldfile=prior/'checks/indexes-replay/replay/reports'/file.name
 a,b=load(oldfile),load(file);assert case['input_sha256']==lock[cid]['input_sha256'];assert b['baseline_commit']==lock[cid]['baseline']
 assert a['files']==b['files'],cid
 assert a['budget']['hypothesis_schedule']==b['budget']['hypothesis_schedule'],cid
 assert all(a['budget'][k]==b['budget'][k] for k in keys),cid
 x,y=a['budget']['helper_declaration_catalog'],b['budget']['helper_declaration_catalog']
 assert x['declarations']==y['declarations'] and x['files']==decode(y),cid
 assert x['retained_bytes']==y['admission_bytes'] and x['truncated']==y['truncated'],cid
 assert len(y['declarations'])+len(y['files'])<=512 and y['retained_bytes']<=262144
 assert y['source_bytes_read']==y['metadata_tree_lookups']==0
 assert a['budget']['native_companions']['shared_metadata_bytes']==b['budget']['native_companions']['shared_metadata_bytes']
 assert not any(b[k] for k in ('allowed_files','allowed_test_files','required_tests','automatic_mutation_authorized'))
 rows.append({'case_id':cid,'report_sha256':sha(file),'files_assertions_hypotheses_and_cost_equal':True,'decoded_catalog_equal':True,'truncation_equal':True,'source_bytes':b['budget']['inspected_bytes'],'source_reads':b['budget']['inspected_files'],'golden_bytes_included':b['budget']['golden_bytes'],'loaded_metadata_bytes':b['budget']['native_companions']['shared_metadata_bytes'],'previous_catalog_serialized_bytes':serialized(x),'catalog_serialized_bytes':serialized(y),'previous_catalog_retained_bytes':x['retained_bytes'],'catalog_retained_bytes':y['retained_bytes'],'previous_report_bytes':oldfile.stat().st_size,'report_bytes':file.stat().st_size})
oldsize=sum(r['previous_catalog_serialized_bytes'] for r in rows);newsize=sum(r['catalog_serialized_bytes'] for r in rows);delta=sum(r['report_bytes']-r['previous_report_bytes'] for r in rows)
checks={'files_assertions_hypotheses_and_source_cost_same_all20':True,'catalog_roundtrip_and_original_truncation_preserved':True,'catalog_output_reduced_at_least25percent':newsize*4<=oldsize*3,'total_report_output_not_increased':delta<=0,'first_pass8_retained_and_noise_identical':True}
result={'format':'p2-first-pass-lossless-comparison/v1','candidate_commit':c['commit'],'base_commit':p['base_commit'],'reference_behavior_snapshot':oldcomp['candidate_commit'],'reference_comparison_sha256':sha(prior/'comparison.json'),'scoring':'equal ordered files/blob/assertions reuse frozen F1 truth, not new labels','first_pass':oldcomp['first_pass'],'lost_complete_hits':[],'new_complete_hits':[],'paired_noise_difference_upper':0,'source_bytes_all20':sum(r['source_bytes'] for r in rows),'previous_catalog_serialized_bytes':oldsize,'catalog_serialized_bytes':newsize,'catalog_output_reduction_fraction':1-newsize/oldsize,'serialized_report_delta_bytes':delta,'physical_costs_all20':rows,'acceptance':checks,'initial_objective_met':all(checks.values()),'followup_still_required':True,'followup_merged_into_first_pass':False,'formal_quality':'not_evaluated_for_whole_cohort','release_ready':False}
with (HERE/'comparison.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:result[k] for k in ('first_pass','catalog_output_reduction_fraction','serialized_report_delta_bytes','acceptance')},ensure_ascii=False))
