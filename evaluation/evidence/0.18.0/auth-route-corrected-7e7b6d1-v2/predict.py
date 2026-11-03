import hashlib,json,shutil,subprocess,sys
from pathlib import Path
CONTROL=Path('/private/tmp/v018-three-branch.8gqYwU/control')
ROOT=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(CONTROL))
import yaml
from cirrodata_skills.repair_cycle_bootstrap import create_contract,atomic_write
from cirrodata_skills.localization_investigation import investigate_run
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args]).decode().strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
head=git(CONTROL,'rev-parse','HEAD');assert head.startswith('7e7b6d1') and not git(CONTROL,'status','--porcelain')
source=BASE/'input.yaml';run_id='v018-66024-route-corrected';workspace=BASE/'workspace'
target=workspace/'inputs'/run_id/'input.yaml';target.parent.mkdir(parents=True);shutil.copyfile(source,target)
repo=Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31');baseline='7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'
assert git(repo,'rev-parse','HEAD')==baseline and not git(repo,'status','--porcelain')
payload=yaml.safe_load(source.read_bytes())
contract=create_contract(workspace_value=str(workspace),run_id=run_id,repo_value=str(repo),base_ref=baseline,
 query=payload['description'],evidence_values=[str(target)],control_root_value=str(CONTROL))
out=BASE/'evidence';out.mkdir()
report=investigate_run(workspace,run_id,relation_index=Path('/private/tmp/v018-final-replay.6oVqMx/index-7f5ba43'),control_root=CONTROL)
atomic_write(out/'report.json',report);shutil.copyfile(source,out/'input.yaml');shutil.copyfile(contract,out/'contract.json')
atomic_write(out/'revision.json',{'family':'community-66024','input_revision':2,'control_commit':head,
 'prior_input_sha256':sha(ROOT/'evaluation/global-investigation-v2/inputs/community-66024-v1.yaml'),
 'input_sha256':sha(source),'report_sha256':sha(out/'report.json'),'reason':'exact-baseline route includes namespaces segment',
 'analyst_source_assistance':True,'same_input_comparison':False,'new_family_count':0,'runtime_executed':False,'held_out_claim':False})
assert not git(CONTROL,'status','--porcelain') and not git(repo,'status','--porcelain')
print(report['status'])
