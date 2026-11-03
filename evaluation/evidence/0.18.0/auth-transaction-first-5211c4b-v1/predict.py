import hashlib,json,subprocess,sys,shutil
from pathlib import Path
CONTROL=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(CONTROL))
import yaml
from cirrodata_skills.repair_cycle_bootstrap import create_contract,atomic_write
from cirrodata_skills.localization_investigation import investigate_run
from scripts.validate_artifact_contract import validate_path
def git(repo,*args):
 return subprocess.check_output(['git','-C',str(repo),*args]).decode().strip()
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
head=git(CONTROL,'rev-parse','HEAD')
assert head.startswith('5211c4b') and not git(CONTROL,'status','--porcelain','--untracked-files=all')
repo=Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31')
baseline='7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'
assert git(repo,'rev-parse','HEAD')==baseline and not git(repo,'status','--porcelain','--untracked-files=all')
out=BASE/'evidence-v1';out.mkdir(exist_ok=False)
cases=[]
for path in sorted((BASE/'inputs').glob('*.yaml')):
 case=yaml.safe_load(path.read_bytes());cid=case['case_id']
 entry={'case_id':cid,'input':'inputs/'+path.name,'sha256':sha(path),'size_bytes':path.stat().st_size,
        'baseline_commit':baseline,'classification':'development','domain_proposal':'auth/transaction',
        'runtime_applicability':'unverified','public_analysis_exposure':True}
 cases.append(entry)
atomic_write(out/'input-lock.json',{'format':'source-only-evaluation-input-extension/v1',
 'parent_input_lock_sha256':sha(CONTROL/'evaluation/global-investigation-v1/input-lock.json'),
 'prior_cases_preserved':15,'additional_cases':2,'cases':cases,'held_out_claim':False,'control_commit':head})
results=[]
for entry in cases:
 path=BASE/entry['input'];case=yaml.safe_load(path.read_bytes());run_id='v018-auth-'+entry['case_id']
 bound_input=BASE/'workspace/inputs'/run_id/path.name
 bound_input.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(path,bound_input)
 contract=create_contract(workspace_value=str(BASE/'workspace'),run_id=run_id,repo_value=str(repo),base_ref=baseline,
  query=case['description'],evidence_values=[str(bound_input)],control_root_value=str(CONTROL))
 report=investigate_run(BASE/'workspace',run_id,relation_index=Path('/private/tmp/cirrodata-v018-corrected-replay.TSfSGg/index-7f5ba43'),control_root=CONTROL)
 dest=out/(entry['case_id']+'.report.json');atomic_write(dest,report)
 assert validate_path(dest,CONTROL/'schemas')['status']=='pass'
 assert report['allowed_files']==[] and report['allowed_test_files']==[] and not report['automatic_mutation_authorized']
 results.append({'case_id':entry['case_id'],'status':report['status'],'report_sha256':sha(dest)})
 print(entry['case_id'],report['status'],flush=True)
assert git(CONTROL,'rev-parse','HEAD')==head and not git(CONTROL,'status','--porcelain','--untracked-files=all')
assert not git(repo,'status','--porcelain','--untracked-files=all')
atomic_write(out/'summary.json',{'control_commit':head,'cases':results,'input_lock_sha256':sha(out/'input-lock.json'),
 'labels_consumed':False,'runtime_executed':False,'held_out_claim':False,'source_unchanged':True})
