import hashlib,json,shutil,sys
from pathlib import Path
ROOT=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from scripts.validate_artifact_contract import validate_path
source=BASE/'evidence'
summary=json.loads((source/'summary.json').read_bytes())
assert len(summary['cases'])==17
oldroot=ROOT/'evaluation/evidence/0.18.0/clean-a4e2b9e-v2'
extensionroot=ROOT/'evaluation/evidence/0.18.0/auth-transaction-first-5211c4b-v1'
rows=[]
for case in summary['cases']:
 assert case['outcome']=='report_produced'
 path=source/(case['case_id']+'.report.json')
 assert validate_path(path,ROOT/'schemas')['status']=='pass'
 raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==case['report_sha256']
 report=json.loads(raw)
 assert report['allowed_files']==[] and report['allowed_test_files']==[] and report['required_tests']==[]
 assert report['automatic_mutation_authorized'] is False
 old=(oldroot/path.name) if (oldroot/path.name).exists() else (extensionroot/path.name)
 prior=json.loads(old.read_bytes())
 rows.append({'case_id':case['case_id'],'cohort':case['cohort'],'old_status':prior['status'],'new_status':report['status'],
  'old_relation_hits':len(prior['relation_evidence']),'new_relation_hits':len(report['relation_evidence']),
  'deferred_navigation_requests':len(report['budget'].get('deferred_navigation',[])),
  'quality_metrics':'not_evaluated_pending_independent_labels'})
out=ROOT/'evaluation/evidence/0.18.0/clean-7e7b6d1-v4'
shutil.copytree(source,out)
for name in ('replay.py','replay.log','archive.py'):shutil.copyfile(BASE/name,out/name)
(out/'comparison.json').write_text(json.dumps({'control_commit':summary['control_commit'],'cases':rows,
 'original_fifteen':{'clues_found':sum(r['new_status']=='clues_found' for r in rows[:15]),
                     'evidence_required':sum(r['new_status']=='evidence_required' for r in rows[:15])},
 'extension_count':2,'held_out_claim':False},indent=2)+'\n')
(out/'provenance.json').write_text(json.dumps({'files':[{'path':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
 'size_bytes':p.stat().st_size} for p in sorted(out.iterdir()) if p.is_file()]},indent=2)+'\n')
recovery=ROOT/'evaluation/evidence/0.18.0/recovery-7e7b6d1-v2'
shutil.copytree('/private/tmp/v018-recovery-formal-v2.MSyj6O/evidence',recovery)
shutil.copyfile('/private/tmp/v018-recovery-formal-v2.MSyj6O/recovery.log',recovery/'recovery.log')
failed=recovery/'previous-failed-orchestration';failed.mkdir()
for name in ('recover.py','recovery.log','interrupt-41-stopped.marker'):
 shutil.copyfile(Path('/private/tmp/v018-recovery-formal.wfKgj5')/name,failed/name)
(recovery/'provenance.json').write_text(json.dumps({'files':[{'path':str(p.relative_to(recovery)),
 'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size_bytes':p.stat().st_size}
 for p in sorted(recovery.rglob('*')) if p.is_file()]},indent=2)+'\n')
print('Archived 17 predictions, two real repository recoveries, and failed orchestration log.')
