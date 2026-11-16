"""Consume existing public reviews once; never read private validation labels."""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
S3=HERE.parent/'s3-summary'
candidate=json.loads((S3/'candidate.json').read_text())
sys.path.insert(0,candidate['control'])
from evaluation.investigation_quality import evaluate
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
out=HERE/'quality';out.mkdir(exist_ok=False)
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
OLD=ROOT/'evaluation/evidence/0.18.0/rescore-decisions-20261113-v1'
def relocate(v):
 if isinstance(v,dict) and set(v)=={'path','sha256'}:
  p=OLD/v['path'];assert sha(p)==v['sha256'];return ref(p)
 if isinstance(v,dict):return {k:relocate(x) for k,x in v.items()}
 if isinstance(v,list):return [relocate(x) for x in v]
 return v
save(out/'baseline.json',relocate(json.loads((OLD/'quality/baseline.json').read_text())))
old=json.loads((OLD/'quality/candidate.json').read_text())
arm={'format':'investigation-evaluation-arm/v2','arm':'candidate','cases':{}}
for cid,row in old['cases'].items():
 arm['cases'][cid]={'control_commit':candidate['commit'],'input':ref(OLD/row['input']['path']),
  'contract':ref(S3/'replay/workspace/runs'/cid/'repair-cycle-input.json'),
  'report':ref(S3/'replay/reports'/(cid+'.report.json')),'result':None,'outcome':'report_produced',
  'provenance':{'summary':ref(S3/'replay/summary.json'),'inventory':ref(S3/'replay/inventory.json')}}
save(out/'candidate.json',arm)
packet=ROOT/'evaluation/global-investigation-labels-v4'
human=packet/'review-submissions/2026-11-06-personal-import-v2/summary-v9.json'
approved=packet/'review-submissions/2026-11-13-case-decisions-approved-v1'
pref=lambda p:{'path':str(p.relative_to(packet)),'sha256':sha(p)}
bindings=json.loads(Path('/private/tmp/cirrodata-bounded-20261115/indexes.json').read_text())
try:
 result=evaluate(ROOT,packet,human,sha(human),ref(out/'baseline.json'),ref(out/'candidate.json'),
  ref(ROOT/'evaluation/global-investigation-v1/thresholds-v1.json'),ref(ROOT/'evaluation/global-investigation-v1/input-lock.json'),
  scoring_protocol_ref=ref(ROOT/'evaluation/global-investigation-v1/scoring-protocol-v2.json'),
  repositories={r['baseline']:Path(r['repo']) for r in bindings},review_batch_ref=pref(approved/'batch.json'),
  review_receipt_ref=pref(approved/'receipt.json'),extension_inventory_ref=pref(packet/'extension-inventory-v1.json'))
 save(out/'quality.json',result)
 print(json.dumps({k:result[k] for k in ('status','checks','unscored_supported_cases','domain_counts')}))
except Exception as exc:
 save(out/'consumption-error.json',{'error_type':type(exc).__name__,'error':str(exc),'status':'blocked','private_labels_read':False})
 raise
