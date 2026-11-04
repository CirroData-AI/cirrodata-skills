"""Reconsume the completed frozen predictions; repair only the comparison reader."""
import collections,hashlib,json,shutil,subprocess,sys
from pathlib import Path
CONTROL=Path('/private/tmp/v018-clean-758b02e.t399O5/control')
BASE=Path(__file__).resolve().parent
EXPECTED='758b02e8b77eb5ce85a75cd193e1212326a3e6c6'
sys.path.insert(0,str(CONTROL))
from cirrodata_skills.qualification import validate_document
from cirrodata_skills.repair_cycle_bootstrap import atomic_write
from cirrodata_skills.investigation_guidance import investigation_guidance
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args]).decode().strip()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
assert git(CONTROL,'rev-parse','HEAD')==EXPECTED and not git(CONTROL,'status','--porcelain','--untracked-files=all')
source=BASE/'evidence';out=BASE/'evidence-v2';out.mkdir()
for path in source.iterdir():
 if path.is_file():shutil.copyfile(path,out/path.name)
shutil.copyfile(BASE/'replay.py',out/'prediction-orchestrator-v1.py')
shutil.copyfile(BASE/'replay.log',out/'prediction-orchestrator-v1-failure.txt')
shutil.copyfile(Path(__file__),out/'finalize-v2.py')
locks=[];all_cases=[]
for name in ('global-investigation-v1','global-investigation-v2'):
 root=CONTROL/'evaluation'/name;path=root/'input-lock.json';locks.append(sha(path))
 lock=json.loads(path.read_bytes())
 for item in lock['cases']:
  raw=(root/item['input']).read_bytes()
  assert sha(root/item['input'])==item['sha256'] and len(raw)==item['size_bytes']
  all_cases.append({**item,'cohort':item['cohort'] if name.endswith('v1') else 'auth_transaction_development_extension'})
old_root=CONTROL/'evaluation/evidence/0.18.0/clean-b8c5567-v1'
records=[];comparison=[]
for case in all_cases:
 case_id=case['case_id'];path=out/(case_id+'.report.json');prior_path=old_root/path.name
 current=validate_document(CONTROL,path,'localization-investigation-v2.schema.json')
 prior=validate_document(CONTROL,prior_path,'localization-investigation-v2.schema.json')
 contract_path=out/(case_id+'.contract.json');old_contract_path=old_root/contract_path.name
 contract=json.loads(contract_path.read_bytes());old_contract=json.loads(old_contract_path.read_bytes())
 result=json.loads((out/(case_id+'.result.json')).read_bytes())
 assert result['outcome']=='report_produced' and result['control_commit']==EXPECTED
 assert result['report_sha256']==sha(path) and result['input_sha256']==case['sha256']
 assert current['input_sha256']==sha(contract_path) and prior['input_sha256']==sha(old_contract_path)
 assert len(contract['evidence'])==len(old_contract['evidence'])==1
 assert contract['evidence'][0]['sha256']==old_contract['evidence'][0]['sha256']==case['sha256']
 assert contract['evidence'][0]['size']==old_contract['evidence'][0]['size']==case['size_bytes']
 assert contract['query']==old_contract['query']
 assert contract['repository']['base_sha']==old_contract['repository']['base_sha']==current['baseline_commit']==prior['baseline_commit']==case['baseline_commit']
 assert not current['allowed_files'] and not current['allowed_test_files'] and not current['required_tests'] and not current['automatic_mutation_authorized']
 assert all(not item['editable'] for item in current['files'])
 for key in ('max_files','max_terms','max_inspected_files','max_blob_bytes','max_source_bytes'):
  assert current['budget'][key]==prior['budget'][key],(case_id,key)
 old_paths={item['path'] for item in prior['files']};new_paths={item['path'] for item in current['files']}
 comparison.append({'case_id':case_id,'cohort':case['cohort'],'old_report_sha256':sha(prior_path),
  'new_report_sha256':sha(path),'frozen_input_equal':True,'baseline_equal':True,'query_equal':True,
  'initial_budget_limits_equal':True,'old_status':prior['status'],'new_status':current['status'],
  'old_relation_hits':len(prior['relation_evidence']),'new_relation_hits':len(current['relation_evidence']),
  'generated_questions':len(current['budget']['hypothesis_schedule']['query_proposals']),
  'added_display_paths':sorted(new_paths-old_paths),'removed_display_paths':sorted(old_paths-new_paths),
  'permissions_empty':True,'quality_metrics':'not_evaluated_pending_independent_labels'})
 records.append(result)
cycles=json.loads((out/'generated-cycles.json').read_bytes())
assert len(cycles['cases'])==4 and cycles['control_commit']==EXPECTED
for case in cycles['cases']:
 run_id='v018-clean-'+case['case_id']
 report_source=BASE/'workspace/inputs'/run_id/'investigation.json'
 state=investigation_guidance(BASE/'workspace',run_id,control_root=CONTROL,
     source_path=report_source,source_sha256=sha(report_source))
 assert state['state']=='assessed_unreviewed' and not state['allowed_files'] and not state['automatic_mutation_authorized']
 assert state==json.loads((out/(case['case_id']+'.action-resolved.json')).read_bytes())
for repo,baseline in [(Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31'),'7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'),
                      (Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris41'),'5dbec55b399c2c4323f565bb2c6745cacb574416')]:
 assert git(repo,'rev-parse','HEAD')==baseline and not git(repo,'status','--porcelain','--untracked-files=all')
assert git(CONTROL,'rev-parse','HEAD')==EXPECTED and not git(CONTROL,'status','--porcelain','--untracked-files=all')
atomic_write(out/'comparison.json',{'control_commit':EXPECTED,'comparison_control_commit':'b8c55672d446dbe1eb01c442a641add26f63f828',
 'original_fifteen':dict(collections.Counter(r['new_status'] for r in comparison if r['cohort']!='auth_transaction_development_extension')),
 'extension':dict(collections.Counter(r['new_status'] for r in comparison if r['cohort']=='auth_transaction_development_extension')),
 'schemas_passed':len(comparison),'cases':comparison,'held_out_claim':False,'quality_metrics_calculated':False})
atomic_write(out/'summary.json',{'control_commit':EXPECTED,'input_lock_sha256':locks[0],'extension_input_lock_sha256':locks[1],
 'mode':'committed_read_only_development_replay','orchestrator_sha256':sha(BASE/'replay.py'),
 'finalizer_sha256':sha(Path(__file__)),'prediction_reports_reused_without_regeneration':True,
 'comparison_failure_retained':'NotADirectoryError at summary construction after all 17 predictions, four cycles and comparison were frozen; loop source variable shadowed input directory',
 'runtime_executed':False,'held_out_claim':False,'source_worktrees_unchanged':True,
 'quality_acceptance':'not_evaluated_pending_independent_labels','cases':records,
 'outcomes':dict(collections.Counter(r['status'] for r in records))})
atomic_write(out/'inventory.json',{'files':[{'path':p.name,'sha256':sha(p),'size_bytes':p.stat().st_size} for p in sorted(out.iterdir()) if p.is_file()]})
print('PASS',len(records),'schemas; four cycles; input/baseline/budgets/permissions unchanged',flush=True)
print(json.dumps(json.loads((out/'comparison.json').read_bytes())['original_fifteen']),flush=True)
