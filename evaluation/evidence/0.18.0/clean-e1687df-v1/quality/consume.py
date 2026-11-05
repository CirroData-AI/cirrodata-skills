"""Consume the fresh committed investigation arm; no labels are manufactured."""
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent
ROOT=BASE.parent
CONTROL=ROOT/'control'
sys.path.insert(0,str(CONTROL))
from cirrodata_skills.repair_cycle_bootstrap import atomic_write
from evaluation.investigation_quality import evaluate
from evaluation.paired_review import prepare_paired_review
from evaluation.review_consumption import consume_reviews

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def ref(path):return {'path':str(path.relative_to(ROOT)),'sha256':sha(path)}
def clean():
 assert subprocess.check_output(['git','-C',str(CONTROL),'rev-parse','HEAD']).decode().strip()==sys.argv[1]
 assert not subprocess.check_output(['git','-C',str(CONTROL),'status','--porcelain','--untracked-files=all'])

clean()
packet=CONTROL/'evaluation/global-investigation-labels-v4'
old=packet/'review-requests/2026-11-05-paired-roles-v5'
baseline=json.loads((old/'baseline.json').read_bytes())
def prefix(value):
 if isinstance(value,dict):
  return {key:('control/'+item if key=='path' else prefix(item)) for key,item in value.items()}
 if isinstance(value,list):return [prefix(item) for item in value]
 return value
baseline=prefix(baseline)
atomic_write(BASE/'baseline.json',baseline)
evidence=ROOT/'investigation/evidence'
candidate={'format':'investigation-evaluation-arm/v1','arm':'candidate','cases':{}}
for cid,previous in baseline['cases'].items():
 candidate['cases'][cid]={'control_commit':sys.argv[1],'input':previous['input'],
  'contract':ref(evidence/(cid+'.contract.json')),'report':ref(evidence/(cid+'.report.json')),
  'result':ref(evidence/(cid+'.result.json')),'outcome':'report_produced',
  'provenance':{'summary':ref(evidence/'summary.json'),'inventory':ref(evidence/'inventory.json')}}
atomic_write(BASE/'candidate.json',candidate)
summary=packet/'review-submissions/2026-11-05-summary-v6.json'
atomic_write(BASE/'review-consumption.json',consume_reviews(packet,summary,sha(summary)))
baseline_ref,candidate_ref=ref(BASE/'baseline.json'),ref(BASE/'candidate.json')
work=prepare_paired_review(ROOT,packet,summary,sha(summary),baseline_ref,candidate_ref)
atomic_write(BASE/'review-work.json',work)
result=evaluate(ROOT,packet,summary,sha(summary),baseline_ref,candidate_ref,
 ref(CONTROL/'evaluation/global-investigation-v1/thresholds-v1.json'),
 ref(CONTROL/'evaluation/global-investigation-v1/input-lock.json'))
assert result['status']=='blocked' and result['attempt_denominator']==17
assert result['independent_responses']==11 and result['structured_labels_verified']==0
assert result['quality_metrics_calculated'] is False and result['original_metrics'] is None
assert not result['allowed_files'] and not result['required_tests'] and not result['automatic_mutation_authorized']
atomic_write(BASE/'quality.json',result)
snap=BASE/'source-snapshot';snap.mkdir()
for name in ('investigation_quality.py','investigation_arms.py','review_consumption.py'):
 shutil.copyfile(CONTROL/'evaluation'/name,snap/name)
 assert sha(snap/name)==result['scoring_implementation_sha256'][name]
clean()
atomic_write(BASE/'summary.json',{'control_commit':sys.argv[1],'control_worktree_clean':True,
 'status':'formal_label_missing_block_verified_not_quality_acceptance','attempts':17,
 'independent_responses':11,'structured_labels_verified':0,'quality_metrics_calculated':False,
 'baseline_manifest_sha256':sha(BASE/'baseline.json'),'candidate_manifest_sha256':sha(BASE/'candidate.json'),
 'quality_report_sha256':sha(BASE/'quality.json'),'review_work_sha256':sha(BASE/'review-work.json'),
 'runtime_executed':False,'held_out_claim':False,'automatic_mutation_authorized':False})
atomic_write(BASE/'inventory.json',{'files':[{'path':str(p.relative_to(BASE)),'sha256':sha(p),'size_bytes':p.stat().st_size}
 for p in sorted(BASE.rglob('*')) if p.is_file() and p.name not in ('inventory.json','consume.log')]})
print('fresh paired arm consumed; 17 attempts retained; 11 independent responses / 0 structured labels; blocked')
