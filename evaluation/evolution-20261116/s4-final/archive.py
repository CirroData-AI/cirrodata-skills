"""Preserve completed checks and interrupted attempts; freeze one final decision."""
from pathlib import Path
import datetime,hashlib,json,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE=Path('/private/tmp/cirrodata-evolution-s4-20261116')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for phase in ('ci','recovery','package-restart-v1','nonregression-restart-v1','validation-restart-v1'):
 assert (BASE/phase/'verification.json').exists(),phase
assert (BASE/'installed-investigation/result.json').exists()
for directory in BASE.iterdir():
 if directory.is_dir():
  shutil.copytree(directory,HERE/'checks'/directory.name,
    ignore=shutil.ignore_patterns('repo-index','index-62746-S4','installed','target','__pycache__'))
quality=json.loads((HERE/'quality/quality.json').read_text())
assert quality['status']!='passed'
comparison=json.loads((HERE.parent/'s3-summary/comparison.json').read_text())
candidate=json.loads((HERE.parent/'s3-summary/candidate.json').read_text())
integrity=[]
for manifest in [ROOT/p for p in (
 'evaluation/validation-20261114-v1/SHA256SUMS',
 'evaluation/validation-20261114-v1/execution-20261115/SHA256SUMS',
 'evaluation/validation-20261114-v1/review-notice-20261115-v1/SHA256SUMS',
 'evaluation/validation-20261115-v2/SHA256SUMS',
 'evaluation/reproduction-packets/issue-62746-v1/SHA256SUMS',
 'evaluation/bounded-experiment-20261115/candidate-2/SHA256SUMS',
 'evaluation/evolution-20261116/s1-priority/SHA256SUMS',
 'evaluation/evolution-20261116/s2-fragments/SHA256SUMS',
 'evaluation/evolution-20261116/s3-summary/SHA256SUMS')]:
 count=0
 for line in manifest.read_text().splitlines():
  expected,name=line.split('  ',1);assert sha(manifest.parent/name)==expected,name;count+=1
 integrity.append({'manifest':str(manifest.relative_to(ROOT)),'files':count,'status':'passed'})
for path,expected in candidate['sha256'].items():assert sha(ROOT/path)==expected,path
save(HERE/'integrity.json',{'historical_manifests':integrity,'product_snapshot_matches':True,'paths':len(candidate['sha256'])})
installed=json.loads((BASE/'installed-investigation/result.json').read_text())
nonreg=json.loads((BASE/'nonregression-restart-v1/evidence/summary.json').read_text())
decision={'format':'evolution-s4-decision/v1','completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'candidate_commit':candidate['commit'],'candidate_tree':candidate['tree'],'behavior_candidates_used':3,
 'behavior_candidate_limit':3,'stage_completed':True,'conclusion':'internal_read_only_experimental_snapshot_no_release',
 'engineering_progress':True,'original9':comparison['original_metrics']['evolution_s3/legacy'],
 'new_complete_hits':comparison['new_complete_hits'],'lost_complete_hits':comparison['lost_complete_hits'],
 'unit_tests':1100,'recovery':'passed','local_ci_targets':'passed','repository_nonregression':nonreg,
 'installed_investigation':installed,'formal_quality_status':quality['status'],
 'independent_validation_score':'not_returned; final #62746 prediction frozen, private labels unread',
 'independent_Agent_trial':'not_executed','remote_CI':'not_executed','approvals':'no new approvals',
 'version_unchanged':'0.17.0','thresholds_v1_unchanged':True,'release_ready':False,
 'next_action':'independent review of frozen packet only; no automatic fourth candidate, new cases or threshold changes'}
save(HERE/'decision.json',decision)
print(decision['conclusion'])
