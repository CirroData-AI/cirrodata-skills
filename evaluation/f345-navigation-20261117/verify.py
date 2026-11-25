"""Frozen F345 checks and one fixed20 replay per behavior snapshot; no label input."""
import argparse,datetime,hashlib,json,os,subprocess,sys,time
from pathlib import Path

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
c=json.loads((HERE/'candidate.json').read_text());CONTROL=Path(c['control'])
BASE=CONTROL.parent
p=argparse.ArgumentParser();p.add_argument('phase',choices=['indexes-replay','tests','gates']);p.add_argument('--reuse-indexes',type=Path);args=p.parse_args()
out=BASE/args.phase;out.mkdir(exist_ok=False)
env=os.environ.copy();env.update(PYTHONPATH=str(CONTROL),CIRRODATA_SKILLS_ROOT=str(CONTROL),PYTHONDONTWRITEBYTECODE='1')
for key in ('RUN_DIR','RUN_ID','RUN_MANIFEST','CIRRODATA_WORKSPACE'):env.pop(key,None)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def run(command,name):
 start=time.monotonic()
 with (out/(name+'.log')).open('xb') as f:r=subprocess.run(command,cwd=CONTROL,env=env,stdout=f,stderr=subprocess.STDOUT)
 save(out/(name+'-execution.json'),{'command':command,'cwd':str(CONTROL),'returncode':r.returncode,
  'elapsed_seconds':time.monotonic()-start,'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 if r.returncode:raise RuntimeError(name+' failed, preserve output')
assert subprocess.check_output(['git','-C',str(CONTROL),'rev-parse','HEAD'],text=True).strip()==c['commit']
assert not subprocess.check_output(['git','-C',str(CONTROL),'status','--porcelain'])
try:
 if args.phase=='tests':run([sys.executable,'-B','-m','unittest','discover','-s','tests','-p','test_*.py','-q'],'tests')
 elif args.phase=='gates':
  run(['make','validate-skills','validate-script-versions','validate-localization-debt','validate-release-state',
   'evaluate-localization-baseline','validate-no-repo','PYTHON='+sys.executable,
   'LOCALIZATION_EVAL_REPORT='+str(out/'localization-baseline.json'),'RUN_DIR='+str(out/'no-repo'),
   'RUN_ID=release-gap-r1','VALIDATION_REPORT='+str(out/'no-repo/validation-report.md')],'gates')
 else:
  sys.path.insert(0,str(CONTROL));os.environ.update(env)
  from scripts.build_repo_index import build_index
  if args.reuse_indexes:
   from cirrodata_skills.index_binding import validate_index
   rows=json.loads(args.reuse_indexes.read_text())
   for row in rows:assert validate_index(Path(row['repo']),Path(row['index']),row['baseline'])==row['binding']
   save(out/'reused-indexes.json',{'path':str(args.reuse_indexes),'sha256':sha(args.reuse_indexes),'producer_source_unchanged':True})
  else:
   bindings=json.loads((ROOT/'evaluation/release-gap-20261116/source-index-lock.json').read_text())['bindings'];rows=[]
   for n,row in enumerate(bindings):
    repo=Path(row['repo']);binding=row['binding'];index=out/('index-'+str(n));index.mkdir()
    config={k:v for k,v in binding['extraction_config'].items() if k!='relation_index_version'}
    started=time.monotonic();summary=build_index(repo,index,**config)
    assert summary['repository_binding']['head_sha']==binding['head_sha']
    save(out/('index-'+str(n)+'-summary.json'),summary)
    rows.append({'baseline':binding['head_sha'],'repo':str(repo),'index':str(index),
     'setup_seconds':time.monotonic()-started,'setup_cost_not_first_pass':True,
     'binding':summary['repository_binding']})
    save(out/'indexes-progress.json',rows)
  save(out/'indexes.json',rows)
  command=[sys.executable,'-B',str(CONTROL/'evaluation/evidence/0.18.0/rescore-decisions-20261113-v1/investigation/operator.py'),
   '--control',str(CONTROL),'--commit',c['commit'],'--output',str(out/'replay')]
  for row in rows:command+=['--repo',row['baseline']+'='+row['repo'],'--index',row['baseline']+'='+row['index']]
  run(command,'fixed20')
 assert not subprocess.check_output(['git','-C',str(CONTROL),'status','--porcelain'])
 save(out/'completed.json',{'phase':args.phase,'candidate_commit':c['commit'],'control_clean':True,'private_labels_read':False})
except BaseException as e:
 save(out/'failure.json',{'error_type':type(e).__name__,'error':str(e),'candidate_commit':c['commit'],'automatic_behavior_retry':False})
 raise
