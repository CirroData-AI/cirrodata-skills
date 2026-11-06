"""Consume existing exact role approval against the newly frozen candidate arm."""
import hashlib,json,os,sys
from pathlib import Path

BASE=Path(__file__).resolve().parent
ROOT=BASE.parent;CONTROL=ROOT/'control'
sys.path.insert(0,str(CONTROL))
os.environ['CIRRODATA_SKILLS_ROOT']=str(CONTROL)
from cirrodata_skills.repair_cycle_bootstrap import atomic_write
from evaluation.investigation_quality import evaluate
from evaluation.review_consumption import consume_reviews

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
packet=CONTROL/'evaluation/global-investigation-labels-v4'
approved=packet/'review-submissions/2026-11-05-66024-kingstar158-approved-v2'
summary=approved/'summary-v7.json';labels=approved/'structured-labels.json'
old=CONTROL/'evaluation/evidence/0.18.0/clean-570fb18-v1/quality/baseline.json'
baseline=json.loads(old.read_bytes())
atomic_write(BASE/'baseline.json',baseline)
evidence=ROOT/'investigation/evidence'
candidate={'format':'investigation-evaluation-arm/v1','arm':'candidate','cases':{}}
for cid,previous in baseline['cases'].items():
 candidate['cases'][cid]={'control_commit':'6e08091309c420dc9c1dcead4729bb6a8f1fc50b','input':previous['input'],
  'contract':ref(evidence/(cid+'.contract.json')),'report':ref(evidence/(cid+'.report.json')),
  'result':ref(evidence/(cid+'.result.json')),'outcome':'report_produced',
  'provenance':{'summary':ref(evidence/'summary.json'),'inventory':ref(evidence/'inventory.json')}}
atomic_write(BASE/'candidate.json',candidate)
repositories={'7f5ba43de6c7f148e1dacdb7cb838394d2ec1537':Path('/private/tmp/v018-protocol-build.Q96p9J/doris31')}
consumed=consume_reviews(packet,summary,sha(summary),structured_path=labels,
 structured_sha256=sha(labels),repositories=repositories)
atomic_write(BASE/'review-consumption.json',consumed)
quality=evaluate(ROOT,packet,summary,sha(summary),ref(BASE/'baseline.json'),ref(BASE/'candidate.json'),
 ref(CONTROL/'evaluation/global-investigation-v1/thresholds-v1.json'),
 ref(CONTROL/'evaluation/global-investigation-v1/input-lock.json'),structured_path=labels,
 structured_sha=sha(labels),repositories=repositories)
atomic_write(BASE/'quality.json',quality)
assert quality['status']=='blocked' and quality['structured_labels_verified']==1
assert quality['scored_autonomous_cases']==quality['scored_assisted_cases']==0
assert quality['original_metrics'] is None and not quality['quality_metrics_calculated']
print('17 attempts; 11 independent responses; 1 structured role; 0 scored; quality blocked')
