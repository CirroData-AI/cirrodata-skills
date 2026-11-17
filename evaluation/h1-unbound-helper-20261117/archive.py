"""Freeze both H1 snapshots, all real attempts and separately assisted evidence."""
import datetime,hashlib,json,re,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(path,value):
 with path.open('x') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
p=json.loads((HERE/'protocol.json').read_text());follow=json.loads((HERE/'followup-comparison.json').read_text())
comparison=json.loads((HERE/'comparison.json').read_text());snapshots=[];costs=[]
for out in (HERE/'candidate-1',HERE):
 c=json.loads((out/'candidate.json').read_text());control=Path(c['control']);run=control.parent
 assert not subprocess.check_output(['git','-C',str(control),'status','--porcelain'])
 for name,digest in c['sha256'].items():
  assert sha(control/name)==digest
  if out==HERE:assert sha(ROOT/name)==digest
 phases=('tests','indexes-replay') if out!=HERE else ('tests','indexes-replay','gates')
 for phase in phases:
  assert json.loads((run/phase/'completed.json').read_text())['candidate_commit']==c['commit']
  shutil.copytree(run/phase,out/'checks'/phase)
 log=(out/'checks/tests/tests.log').read_text();m=re.search(r'Ran (\d+) tests in ([\d.]+)s\s+OK',log);assert m
 comp=json.loads((out/'comparison.json').read_text());assert comp['candidate_commit']==c['commit']
 snapshots.append({'candidate_commit':c['commit'],'unit_tests':int(m[1]),'unit_seconds':float(m[2]),
  'fixed_attempts':20,'first_pass_hits':7,'noise':[39,84],'source_bytes':comp['source_bytes_all20'],
  'additional_catalog_retained_bytes_all20':comp['additional_catalog_retained_bytes_all20'],
  'action_binding_module_drift':'passed' if out==HERE else 'failed_controlled_regression_before_fix',
  'engineering_gates':'passed' if out==HERE else 'not_separately_executed',
  'accepted_for_development':out==HERE,'release_ready':False})
 costs.append({'candidate_commit':c['commit'],'source_bytes':comp['source_bytes_all20'],
  'loaded_metadata_bytes':sum(r['loaded_metadata_bytes'] for r in comp['cases']),
  'catalog_retained_bytes':sum(r['catalog_retained_bytes'] for r in comp['cases']),
  'additional_catalog_retained_bytes':comp['additional_catalog_retained_bytes_all20'],
  'serialized_report_bytes_delta':sum(r['report_bytes_delta'] for r in comp['cases']),
  'cases':comp['cases']})
 save(out/'decision.json',snapshots[-1])
locations={'baseline':Path('/private/tmp/cirrodata-h1-unbound-20261117/baseline-followup'),
 'candidate-1':Path('/private/tmp/cirrodata-h1-unbound-20261117/candidate-followup'),
 'final':Path('/private/tmp/cirrodata-h1-unbound-20261117-c2/followup')}
for name,path in locations.items():shutil.copytree(path,HERE/'followup'/name)
source_fixed=sum(s['source_bytes'] for s in costs)
initial=sum(a['initial_git_bytes'] for a in follow['arms']);git=sum(a['git_bytes'] for a in follow['arms']);cache=sum(a['cache_bytes'] for a in follow['arms'])
save(HERE/'execution-costs.json',{'format':'h1-all-attempt-costs/v1','unique_fixed_cases':20,'fixed_prediction_attempts':40,
 'followup_initializations':3,'source_bytes_fixed40':source_fixed,'source_bytes_followup_initializations':initial,
 'source_bytes_followup_fragments':git,'cache_bytes_followup_fragments':cache,'total_investigation_source_bytes':source_fixed+initial+git,
 'returned_followup_excerpt_bytes':sum(a['returned_excerpt_bytes'] for a in follow['arms']),
 'source_bytes_without_successful_report':0,'index_rebuilds':0,'unfrozen_Doris_diagnostic_predictions':0,
 'cost_scope':'explicit inspection Git/cache/source ledger; full index/cache/provenance verification filesystem IO not instrumented',
 'new_metadata_output_included':True,'snapshots':costs,'followup':follow['arms']})
report=HERE/'followup/final/workspace/runs/issue-64803-string-split-return/investigation-v2/0005.json'
fragment=json.loads(report.read_text())['fragments'][0]
save(HERE/'independent-review-request.json',{'format':'h1-followup-evidence-review-request/v1',
 'candidate_commit':comparison['candidate_commit'],'case_id':'issue-64803-string-split-return','baseline_commit':'7f5ba43de6c7f148e1dacdb7cb838394d2ec1537',
 'fragment':{'path':str(report.relative_to(ROOT)),'sha256':sha(report)},
 'source':{k:fragment[k] for k in ('path','blob_id','offset','line_start','length','excerpt_sha256')},
 'request':'independently classify new followup context and assess observed comparator evidence, remaining receiver/callback/runtime/coverage gaps; give reason and participation disclosures',
 'scope':'followup_only_not_initial_rescore_or_permission','first_pass_score_unchanged':[7,9],
 'first_pass_noise_not_a_followup_noise_approval':[39,84],'required_tests_authorized':False,
 'delivery':'prepared_locally_not_sent','status':'pending_actual_independent_reply',
 'old_reviews_not_requested':['five_context_files','62746_historical_scores'],
 'existing_parallel_material':'evaluation/r3-release-consolidation-20261117/review-bindings.json'})
now=datetime.datetime.now(datetime.timezone.utc);elapsed=(now-datetime.datetime.fromisoformat(p['locked_utc'])).total_seconds()
assert elapsed<8*3600
save(HERE/'status.json',{'format':'h1-current-state/v1','base_commit':p['base_commit'],'candidate_commit':comparison['candidate_commit'],
 'status':'bounded_implementation_verified_independent_coverage_pending','first_pass':comparison['first_pass'],
 'first_pass_source_bytes_all20':comparison['source_bytes_all20'],'lost_complete_hits':0,'new_complete_hits':0,
 'noise':[39,84],'followup':{'unbound_comparator_read':True,'generic_declaration_body':'exact_read_declaration_body',
  'written_control_branches':follow['arms'][-1]['callee_declarations'][0]['branch_count'],'generated_and_bound_identity_verified':True,
  'fresh_process_resume_identical':True,'action_binding_code_drift_rejected':True,
  'attempts':6,'helper_reads':2,'runtime_verified':False,'independent_coverage':'pending','scored_as_initial_8_of_9':False},
 'metadata_output_cost_increased':True,'additional_catalog_retained_bytes_all20':comparison['additional_catalog_retained_bytes_all20'],
 'snapshots':snapshots,'behavior_snapshots_used':2,'behavior_snapshots_limit':2,
 'unit_tests_passed':snapshots[-1]['unit_tests'],'engineering_gates_passed':True,
 'R3_package_repeated':False,'current_implementation_package_and_CI':'not_executed_no_old_evidence_transfer',
 'formal_quality':'blocked','release_ready':False,'VERSION':'0.17.0','thresholds_changed':False,
 'new_real_cases':0,'Doris_runtime':False,'private_labels_read':False,'new_independent_results_received':0,
 'old_R2_and_R3_results_overwritten':False,'finished_utc':now.isoformat(),'wall_upper_bound_seconds':elapsed,
 'next_action':'Independent coverage/context returns remain parallel; first-pass quality and metadata output improvements are separate future ranges, not an automatic third H1 candidate.'})
print(json.dumps({'unit_tests':snapshots[-1]['unit_tests'],'candidate_commit':comparison['candidate_commit'],
 'first_pass':[7,9],'noise':[39,84],'elapsed_seconds':elapsed}))
