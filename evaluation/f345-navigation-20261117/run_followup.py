"""Run the same frozen H1 operator on each P2 arm, then restart for read-only resume."""
import argparse,datetime,hashlib,json,os,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
p=argparse.ArgumentParser();p.add_argument('arm',choices=['baseline','final']);p.add_argument('mode',choices=['comparison','execution']);args=p.parse_args()
c=json.loads((HERE/'candidate.json').read_text());control=Path(c['baseline_control'] if args.arm=='baseline' else c['control']);parent=Path(c['control']).parent
assert not subprocess.check_output(['git','status','--porcelain'],cwd=control)
assert hashlib.sha256((HERE/(args.mode+'_operator.py')).read_bytes()).hexdigest()==c['operator_sha256'][args.mode]
logs=parent/'followup-executions';logs.mkdir(exist_ok=True);out=parent/'followup'/args.mode/args.arm
out.parent.mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env.update(PYTHONPATH=str(control),CIRRODATA_SKILLS_ROOT=str(control),PYTHONDONTWRITEBYTECODE='1')
command=[sys.executable,'-B',str(HERE/(args.mode+'_operator.py')),'--control',str(control),'--repo','/Users/kingstar158/workspace/doris/v018-baselines/src-31','--index','/private/tmp/cirrodata-release-gap-r1-20261116/indexes-replay/index-0','--input',str(control/'evaluation/global-investigation-v1/inputs/issue-64803-string-split-return.yaml'),'--output',str(out)]
for phase,cmd in [('investigation',command),('resume',command+['--resume-only'])]:
 start=time.monotonic()
 with (logs/(args.mode+'-'+args.arm+'-'+phase+'.log')).open('xb') as log:r=subprocess.run(cmd,cwd=control,env=env,stdout=log,stderr=subprocess.STDOUT)
 (logs/(args.mode+'-'+args.arm+'-'+phase+'-execution.json')).write_text(json.dumps({'command':cmd,'returncode':r.returncode,'elapsed_seconds':time.monotonic()-start,'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2)+'\n')
 assert r.returncode==0,(args.arm,phase)
assert not subprocess.check_output(['git','status','--porcelain'],cwd=control)
(logs/(args.mode+'-'+args.arm+'-completed.json')).write_text(json.dumps({'arm':args.arm,'control':str(control),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=control,text=True).strip(),'complete':True},indent=2)+'\n')
