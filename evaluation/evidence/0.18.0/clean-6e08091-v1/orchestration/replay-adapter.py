"""Run sealed source-only orchestrators on the exact clean 6e08091 control."""
import hashlib,json,os,subprocess,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
CONTROL=ROOT/'control'
EXPECTED='6e08091309c420dc9c1dcead4729bb6a8f1fc50b'
ORIGINAL=CONTROL/'evaluation/evidence/0.18.0/clean-e1687df-v1'
REPLACEMENTS=[
 ('/private/tmp/v018-clean-quality.SvHoIv/control',str(CONTROL)),
 ('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31','/private/tmp/v018-protocol-build.Q96p9J/doris31'),
 ('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris41','/private/tmp/v018-protocol-build.Q96p9J/doris41'),
 ('clean-cea00d7-v1','clean-570fb18-v1'),
 ('cea00d731769497beb62074000bffdd2da279ecb','570fb18cc64c73a6f98970e3fefaf545d7d9248a'),
]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def clean():
 assert subprocess.check_output(['git','-C',str(CONTROL),'rev-parse','HEAD']).decode().strip()==EXPECTED
 assert not subprocess.check_output(['git','-C',str(CONTROL),'status','--porcelain','--untracked-files=all'])
phase=sys.argv[1]
paths={'investigation':['investigation/replay.py'],'recovery':['recovery/recover.py','recovery/drift.py'],
 'non-regression':['non-regression/replay.py']}[phase]
inventory={r['path']:r for r in json.loads((ORIGINAL/'inventory.json').read_bytes())['files']}
env={k:v for k,v in os.environ.items() if k not in ('RUN_ID','RUN_MANIFEST','RUN_DIR','CIRRODATA_WORKSPACE')}
env.update(PYTHONPATH=str(CONTROL),PYTHONDONTWRITEBYTECODE='1',CIRRODATA_SKILLS_ROOT=str(CONTROL))
entries=[]
for relative in paths:
 clean();source=ORIGINAL/relative
 assert sha(source)==inventory[relative]['sha256'] and source.stat().st_size==inventory[relative]['size_bytes']
 text=source.read_text();applied=[]
 for old,new in REPLACEMENTS:
  count=text.count(old)
  if count:text=text.replace(old,new);applied.append({'old':old,'new':new,'count':count})
 target=ROOT/relative;target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('x') as handle:handle.write(text)
 log=target.with_suffix('.log')
 with log.open('xb') as handle:
  process=subprocess.run([sys.executable,'-B',str(target),EXPECTED],cwd=CONTROL,env=env,stdout=handle,stderr=subprocess.STDOUT)
 clean()
 entries.append({'source':str(source.relative_to(CONTROL)),'source_sha256':sha(source),
  'generated':relative,'generated_sha256':sha(target),'literal_adapter':applied,
  'log':str(log.relative_to(ROOT)),'log_sha256':sha(log),'returncode':process.returncode})
 receipt=ROOT/(phase+'-orchestration.json')
 receipt.write_text(json.dumps({'control_commit':EXPECTED,'control_worktree_clean':True,'entries':entries,
  'runtime_executed':False,'held_out_claim':False,'automatic_mutation_authorized':False},indent=2)+'\n')
 if process.returncode:raise RuntimeError(f'{relative} failed, retained {log}')
 print(relative,'PASS',flush=True)
