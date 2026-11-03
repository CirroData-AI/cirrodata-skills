import hashlib,json,shutil
from pathlib import Path
ROOT=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
source=BASE/'evidence-v2'
rows=[]
oldroot=ROOT/'evaluation/evidence/0.17.0/acceptance-recheck-7961245-v1/repository-rechecks'
for path in sorted(source.glob('branch-*-?e.json')):
 row=json.loads(path.read_bytes());previous=oldroot/(row['branch']+'-'+row['family']+'-selection.json')
 old=json.loads(previous.read_bytes())
 def core(xs):return [{k:v for k,v in x.items() if k!='reason'} for x in xs]
 result={'branch':row['branch'],'family':row['family'],'previous_report_sha256':sha(previous),
  'current_report_sha256':sha(path),'baseline_equal':row['baseline_commit']==old['baseline'],
  'query_equal':row['query_sha256']==old['query_sha256'],
  'selection_equal':core(row['rankings'])==core(old['rankings']),
  'diagnostics_equal':row['diagnostics']==old['selection_diagnostics'],
  'companions_equal':row['companions']==old['direct_include_companions'],
  'budget_equal':row['budget_same'] and old['budget_same']}
 assert all(result[k] for k in ('baseline_equal','query_equal','selection_equal','diagnostics_equal','companions_equal','budget_equal'))
 rows.append(result)
assert len(rows)==6
assert json.loads((source/'nine-case-comparison.json').read_bytes())['status']=='passed'
out=ROOT/'evaluation/evidence/0.18.0/cross-branch-7e7b6d1-v2'
shutil.copytree(source,out)
shutil.copytree(BASE/'nine-case-replay/runs',out/'nine-case-runs')
shutil.copyfile(Path(__file__),out/'archive.py')
shutil.copyfile(BASE/'check-v2.log',out/'check-v2.log')
failed=out/'previous-failed-orchestration';failed.mkdir()
for name in ('check.py','check.log'):shutil.copyfile(BASE/name,failed/name)
(out/'stable-comparison.json').write_text(json.dumps({'control_commit':'7e7b6d1dda27a39adc2dc17a0e927043a963f69e',
 'status':'passed','comparison_baseline':'0.17.0 archived selection reports','rows':rows,
 'older_0_16_diagnostics_difference':'retained in original rows; already present in 0.17.0 stable baseline',
 'nine_case_repository_replay':'passed','runtime_executed':False,'held_out_claim':False},indent=2)+'\n')
(out/'provenance.json').write_text(json.dumps({'files':[{'path':str(p.relative_to(out)),'sha256':sha(p),'size_bytes':p.stat().st_size}
 for p in sorted(out.rglob('*')) if p.is_file()]},indent=2)+'\n')
print('Archived nine-case full replay and six three-branch stable-baseline comparisons.')
