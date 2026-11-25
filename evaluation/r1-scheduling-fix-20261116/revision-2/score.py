"""Development-only comparison; never reads validation-62746 private labels."""
import hashlib,json,sys,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CONTROL=Path(json.loads((Path(__file__).parent/'candidate.json').read_text())['control'])
sys.path.insert(0,str(CONTROL))
from cirrodata_skills.file_roles import is_test_path as classify,ROLE_POLICY
from evaluation.investigation_scoring import score_separated,bound_test_evidence
FROZEN=ROOT/'evaluation/evidence/0.18.0/rescore-decisions-20261113-v1'
NEW=Path('/private/tmp/cirrodata-r1-scheduling-fix-r2-20261116/indexes-replay/replay')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
candidate=json.loads((ROOT/'evaluation/r1-scheduling-fix-20261116/revision-2/candidate.json').read_text())
assert all(sha(CONTROL/name)==expected for name,expected in candidate['sha256'].items())
lock=json.loads((ROOT/'evaluation/release-gap-20261116/input-lock.json').read_text())
summary=json.loads((NEW/'summary.json').read_text())
assert summary['control_commit']==candidate['commit'] and summary['labels_consumed_by_predictor'] is False
assert len(summary['cases'])==20 and {r['case_id'] for r in summary['cases']}=={r['case_id'] for r in lock['cases']}
locked={r['case_id']:r for r in lock['cases']}
for row in summary['cases']:
 assert row['input_sha256']==locked[row['case_id']]['input_sha256'] and row['baseline_commit']==locked[row['case_id']]['baseline']
 for key in ('allowed_files','allowed_test_files','required_tests'):
  assert not json.loads((NEW/'reports'/(row['case_id']+'.report.json')).read_text())[key]
quality=json.loads((FROZEN/'quality/quality.json').read_text());cons=json.loads((FROZEN/'quality/consumption.json').read_text());labels={r['case_id']:r['structured_label'] for r in cons['cases'] if r.get('structured_label')}
manifest=json.loads((FROZEN/'quality/baseline.json').read_text())
rows=[]
def arm(report,bridge):
 context=copy.deepcopy(report['files'])
 if bridge:
  for r in context:r['kind']='test' if classify(r['path']) else 'source'
 return {'context':context,'test_evidence':bound_test_evidence(context)}
for case in quality['cases']:
 cid=case['case_id'];r={'case_id':cid,'cohort':case.get('cohort'),'old_disposition_gaps':case.get('gaps',[])}
 if not case.get('candidate') or not case.get('baseline'):
  r['status']='original_unscored_disposition_retained';rows.append(r);continue
 label=labels[cid];oldp=FROZEN/'investigation/reports'/(cid+'.report.json');newp=NEW/'reports'/(cid+'.report.json');baseline_ref=manifest['cases'][cid]['report'];basep=FROZEN/baseline_ref['path'] if baseline_ref else None
 if basep:assert sha(basep)==baseline_ref['sha256']
 reports={'0d6317b':json.loads(basep.read_text()) if basep else {'files':[], 'budget':{}, 'outcome':manifest['cases'][cid]['outcome']},'4b13e25':json.loads(oldp.read_text()),'d5cadfc0':json.loads((ROOT/'evaluation/evolution-20261116/s3-summary/replay/reports'/(cid+'.report.json')).read_text()),'failed_r1':json.loads((ROOT/'evaluation/release-gap-20261116/candidate-1/checks/final/indexes-replay/replay/reports'/(cid+'.report.json')).read_text()),'r1_scheduling_fix':json.loads(newp.read_text())};r['reports_sha256']={'0d6317b':sha(basep) if basep else None,'4b13e25':sha(oldp),'r1_scheduling_fix':sha(newp)}
 r['reports_sha256']['failed_r1']=sha(ROOT/'evaluation/release-gap-20261116/candidate-1/checks/final/indexes-replay/replay/reports'/(cid+'.report.json'))
 r['reports_sha256']['d5cadfc0']=sha(ROOT/'evaluation/evolution-20261116/s3-summary/replay/reports'/(cid+'.report.json'))
 r['scores']={};r['unknown_context']={};r['budgets']={};known=set(label['source_blobs'])|set(label['relevant_context_paths'])|set(label['unrelated_paths'])
 for name,d in reports.items():
  for variant in ('legacy','shared_role_bridge'):
   try:r['scores'][name+'/'+variant]=score_separated(label,arm(d,variant!='legacy'),5,**({'role_classifier':classify} if variant!='legacy' else {}))
   except ValueError as e:r['scores'][name+'/'+variant]={'error':str(e)}
  r['unknown_context'][name]=sorted({f['path'] for f in d['files']}-known)
  r['budgets'][name]={k:d['budget'].get(k) for k in ('max_files','max_terms','max_inspected_files','max_blob_bytes','max_source_bytes','inspected_bytes')}
 r['status']='compared';rows.append(r)
original=[r for r in rows if r.get('cohort')=='original' and r['status']=='compared'];metrics={}
for name in ('0d6317b','4b13e25','d5cadfc0','failed_r1','r1_scheduling_fix'):
 for variant in ('legacy','shared_role_bridge'):
  key=name+'/'+variant;scores=[r['scores'][key] for r in original];unknown=sum(len(r['unknown_context'][name]) for r in original)
  if any('error' in s for s in scores):metrics[key]={'status':'role_incompatible'};continue
  unrelated=sum(s['unrelated_files'] for s in scores);total=sum(s['context_files'] for s in scores)
  metrics[key]={'scorable':len(scores),'complete_hits':sum(s['complete_responsibility_hit'] for s in scores),'known_unrelated':unrelated,'context_count':total,'unclassified_context_count':unknown,'noise_ratio':unrelated/total if total and not unknown else None,'noise_ratio_lower_bound':unrelated/total if total else None,'noise_ratio_upper_bound':(unrelated+unknown)/total if total else None,'upper_bound_no_increase':(unrelated+unknown)*95<=47*total,'cumulative_inspected_bytes':sum(r['budgets'][name]['inspected_bytes'] or 0 for r in original),'noise_gate':unrelated*95<=47*total if not unknown else 'unconfirmed'}
newhits=[r['case_id'] for r in original if not r['scores']['d5cadfc0/shared_role_bridge']['complete_responsibility_hit'] and r['scores']['r1_scheduling_fix/shared_role_bridge']['complete_responsibility_hit']]
regressed=[r['case_id'] for r in original if r['scores']['d5cadfc0/shared_role_bridge']['complete_responsibility_hit'] and not r['scores']['r1_scheduling_fix/shared_role_bridge']['complete_responsibility_hit']]
result={'format':'r1-scheduling-fix-development-comparison/v1','role_policy':ROLE_POLICY,'original_quality_sha256':sha(FROZEN/'quality/quality.json'),'consumption_sha256':sha(FROZEN/'quality/consumption.json'),'cases':rows,'original_metrics':metrics,'new_complete_hits':newhits,'lost_complete_hits':regressed,'target_improvement':bool(set(newhits)&{'issue-51168-create-view-analysis','issue-50939-numeric-date-cast','issue-64803-string-split-return'}),'private_validation_labels_consumed':False,'release_ready':False}
base=metrics['d5cadfc0/shared_role_bridge'];current=metrics['r1_scheduling_fix/shared_role_bridge']
assert base['complete_hits']==6 and base['context_count']==96 and base['known_unrelated']==43 and base['unclassified_context_count']==3
result['acceptance']={'new_complete_hit':bool(newhits),'original_six_preserved':not regressed,
 'noise_upper_bound_not_above_S4':(current['known_unrelated']+current['unclassified_context_count'])*96<=46*current['context_count'],
 'noise_upper_bound_not_above_4b13e25':current['upper_bound_no_increase']}
result['engineering_progress_passed']=all(result['acceptance'].values())
result['stop_behavior_development']=not result['engineering_progress_passed']
target=ROOT/'evaluation/r1-scheduling-fix-20261116/revision-2/comparison.json'
if target.exists():
 assert json.loads(target.read_text())==result, 'archived scores differ; do not overwrite'
else:
 target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('cases',)},ensure_ascii=False,indent=2))
