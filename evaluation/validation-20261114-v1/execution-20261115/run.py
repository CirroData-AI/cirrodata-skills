import os,sys,json,hashlib,shutil,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
cfg=json.loads((HERE/'execution-config.json').read_text()); arm=sys.argv[1]
BASE=Path('/private/tmp/cirrodata-validation-20261115'); control=BASE/('control-'+arm)
sys.path.insert(0,str(control));os.environ['CIRRODATA_SKILLS_ROOT']=str(control)
from cirrodata_skills.repair_cycle_bootstrap import create_contract
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.qualification import validate_document

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def git(p,*a):return subprocess.check_output(['git','-C',str(p),*a],text=True).strip()
def clean(p,commit):
 assert git(p,'rev-parse','HEAD')==commit
 assert not git(p,'status','--porcelain','--untracked-files=all')
repo=Path(cfg['source']['repo']);clean(control,cfg['controls'][arm]);clean(repo,cfg['source']['commit']);assert git(repo,'rev-parse','HEAD^{tree}')==cfg['source']['tree']
src=Path(cfg['input']);assert sha(src)==cfg['input_sha256'];out=HERE/arm;out.mkdir(exist_ok=False)
workspace=BASE/('workspace-'+arm);run_id='validation-62746-v1';target=workspace/'inputs'/run_id/'input.json';target.parent.mkdir(parents=True,exist_ok=False);shutil.copyfile(src,target)
index=None
if arm=='4b13e25':
 from scripts.build_repo_index import build_index
 index=BASE/'index-62746-4b13e25';index.mkdir(exist_ok=False)
 summary=build_index(repo,index,**cfg['index_config']);put(out/'index-summary.json',summary)
 put(out/'index-inventory.json',{'files':[{'path':str(p),'sha256':sha(p),'size':p.stat().st_size} for p in sorted(index.iterdir()) if p.is_file()]})
# Index artifacts are frozen before report generation.
put(out/'pre-prediction.json',{'config_sha256':sha(HERE/'execution-config.json'),'runner_sha256':sha(Path(__file__)),'input_sha256':sha(src),'control':cfg['controls'][arm],'source':cfg['source'],'index_inventory_sha256':sha(out/'index-inventory.json') if index else None})
contract=create_contract(workspace_value=str(workspace),run_id=run_id,repo_value=str(repo),base_ref=cfg['source']['commit'],query=json.loads(src.read_text())['description'],evidence_values=[str(target)],control_root_value=str(control))
shutil.copyfile(contract,out/'contract.json');start=time.monotonic()
try:
 kw={'relation_index':index} if index else {}
 report=investigate_run(workspace,run_id,max_files=11,max_terms=12,control_root=control,**kw)
 assert not report['allowed_files'] and not report['required_tests']
 put(out/'report.json',report)
 schema='localization-investigation-v2.schema.json' if arm=='4b13e25' else 'localization-investigation.schema.json'
 if (control/'schemas'/schema).exists():validate_document(control,out/'report.json',schema)
 result={'outcome':'report_produced','status':report['status'],'report_sha256':sha(out/'report.json'),'budget':report['budget']}
except Exception as e:result={'outcome':'blocked','error_type':type(e).__name__,'error':str(e)}
clean(control,cfg['controls'][arm]);clean(repo,cfg['source']['commit'])
result.update(elapsed_seconds=time.monotonic()-start,source_and_control_clean=True,labels_consumed=False,runtime_executed=False)
put(out/'result.json',result);print(arm,result['outcome'],result.get('error',''),flush=True)
