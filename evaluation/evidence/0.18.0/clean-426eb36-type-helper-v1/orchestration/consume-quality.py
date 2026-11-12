"""Strict paired consumption of fresh predictions and existing personal approvals."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

root=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from evaluation.investigation_quality import evaluate
from evaluation.review_consumption import consume_reviews

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_bytes())
def write(path,value):
 with path.open('x') as handle:json.dump(value,handle,ensure_ascii=False,indent=2);handle.write('\n')
def ref(path):return {'path':str(path.relative_to(base)),'sha256':sha(path)}
commit=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip()
assert commit == '426eb36892fd03bf72ddc6017571f53ea14e28ee'
assert not subprocess.check_output(['git','-C',str(root),'status','--porcelain','--untracked-files=all'])
summary=load(base/'investigation/summary.json')
assert summary['control_commit']==commit and len(summary['cases'])==20 and not summary['labels_consumed_by_predictor']
out=base/'quality';out.mkdir(exist_ok=False)
oldroot=Path('/private/tmp/v018-retrieval-clean.QQXOfu')
oldmanifest=oldroot/'extension-review/baseline.json'
copied={}
def relocate(value):
 if isinstance(value,dict) and set(value)=={'path','sha256'}:
  source=oldroot/value['path'];assert source.resolve().is_relative_to(oldroot)
  assert sha(source)==value['sha256']
  target=out/'retained-baseline'/value['path']
  if not target.exists():
   target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
  assert sha(target)==value['sha256'];copied[str(target.relative_to(base))]=value['sha256']
  return ref(target)
 if isinstance(value,dict):return {key:relocate(item) for key,item in value.items()}
 if isinstance(value,list):return [relocate(item) for item in value]
 return value
baseline=relocate(load(oldmanifest));write(out/'baseline.json',baseline)
candidate={'format':'investigation-evaluation-arm/v2','arm':'candidate','cases':{}}
for row in summary['cases']:
 cid=row['case_id'];contract_path=base/'investigation/workspace/runs'/cid/'repair-cycle-input.json'
 contract=load(contract_path);input_path=Path(contract['evidence'][0]['path'])
 assert input_path.is_relative_to(base) and sha(input_path)==row['input_sha256']
 candidate['cases'][cid]={'control_commit':commit,'input':ref(input_path),
     'contract':ref(contract_path),'report':ref(base/'investigation/reports'/(cid+'.report.json')),
     'result':None,'outcome':'report_produced',
     'provenance':{'summary':ref(base/'investigation/summary.json'),'inventory':ref(base/'investigation/inventory.json')}}
write(out/'candidate.json',candidate)
packet=root/'evaluation/global-investigation-labels-v4'
human_summary=packet/'review-submissions/2026-11-06-personal-import-v2/summary-v9.json'
approved=packet/'review-submissions/2026-11-08-filled-delta-approved-v1'
def pref(path):return {'path':str(path.relative_to(packet)),'sha256':sha(path)}
args=load(base/'investigation-arguments.json');repos={}
for index,value in enumerate(args):
 if value=='--repo':
  key,path=args[index+1].split('=',1);repos[key]=Path(path)
kwargs={'repositories':repos,'review_batch_ref':pref(approved/'batch.json'),
        'review_receipt_ref':pref(approved/'receipt.json'),'extension_inventory_ref':pref(packet/'extension-inventory-v1.json')}
consumed=consume_reviews(packet,human_summary,sha(human_summary),**kwargs)
write(out/'consumption.json',consumed)
for name in ('thresholds-v1.json','input-lock.json','scoring-protocol-v2.json'):
 shutil.copyfile(root/'evaluation/global-investigation-v1'/name,out/name)
quality=evaluate(base,packet,human_summary,sha(human_summary),ref(out/'baseline.json'),ref(out/'candidate.json'),
    ref(out/'thresholds-v1.json'),ref(out/'input-lock.json'),scoring_protocol_ref=ref(out/'scoring-protocol-v2.json'),**kwargs)
write(out/'quality.json',quality)
write(out/'provenance.json',{'control_commit':commit,'control_clean_before_and_after':True,
    'actual_new_prediction_arm':True,'old_source_approvals_reused':True,'new_human_approvals':0,
    'old_baseline_manifest_sha256':sha(oldmanifest),'copied_baseline_bytes':copied,
    'thresholds_changed':False,'baseline_outcomes_preserved':True,'new_metrics_not_borrowed_from_old_arm':True,
    'release_ready':False,'quality_status':quality['status']})
assert not subprocess.check_output(['git','-C',str(root),'status','--porcelain','--untracked-files=all'])
print(json.dumps({key:quality[key] for key in ('status','attempt_denominator','structured_labels_verified',
    'scored_autonomous_cases','scored_assisted_cases','quality_metrics_calculated','domain_counts')},ensure_ascii=False),flush=True)
