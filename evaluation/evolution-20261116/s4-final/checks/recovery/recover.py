import hashlib,json,os,shutil,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path('/private/tmp/cirrodata-evolution-s3-20261116/final-control')
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from cirrodata_skills.repair_cycle_bootstrap import create_contract,atomic_write
from cirrodata_skills.investigation_session import inspect_next,fragment_status
from cirrodata_skills.qualification import QualificationError

if len(sys.argv)>1 and sys.argv[1]=='child':
 workspace,run_id,request,parent,result,stop=sys.argv[2:]
 if stop!='-':
  import cirrodata_skills.investigation_session as session
  original=session.publish_report
  def publish(path,raw):
   if path.name=='0002.json':
    Path(stop).write_text(str(os.getpid()))
    os.kill(os.getpid(),signal.SIGSTOP)
   original(path,raw)
  session.publish_report=publish
 value=inspect_next(Path(workspace),run_id,Path(request),parent_sha256=None if parent=='-' else parent,control_root=ROOT)
 Path(result).write_text(json.dumps(value,indent=2)+'\n')
 sys.exit(0)

def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args]).decode().strip()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
control=sys.argv[1]
assert git(ROOT,'rev-parse','HEAD')==control and not git(ROOT,'status','--porcelain','--untracked-files=all')
workspace=BASE/'workspace';out=BASE/'evidence';out.mkdir(exist_ok=False)
scenarios=[('restart-31',Path('/Users/kingstar158/workspace/doris/v018-baselines/src-31'),
 '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537',
 'fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java','rewriteSql',False),
 ('interrupt-41',Path('/Users/kingstar158/workspace/doris/v018-baselines/src-41'),
 '5dbec55b399c2c4323f565bb2c6745cacb574416',
 'fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java','uncheckedCastTo',True)]
results=[]
for name,repo,baseline,path,term,interrupt in scenarios:
 assert git(repo,'rev-parse','HEAD')==baseline and not git(repo,'status','--porcelain','--untracked-files=all')
 requests=[{'fragments':[{'path':path,'offset':offset,'length':4096,'terms':[term]}]} for offset in (0,4096)]
 def setup(run_id):
  inputs=workspace/'inputs'/run_id;inputs.mkdir(parents=True)
  note=inputs/'operation.txt';note.write_text('Read source fragments for a real repository recovery comparison. Analyst-selected path; no edit authorization.\n')
  create_contract(workspace_value=str(workspace),run_id=run_id,repo_value=str(repo),base_ref=baseline,
   query='Verify persisted investigation state across process restart',evidence_values=[str(note)],control_root_value=str(ROOT))
  paths=[]
  for i,request in enumerate(requests):
   p=inputs/f'request-{i}.json';atomic_write(p,request);paths.append(p)
  return paths
 def child(run_id,request,parent=None,stop=None):
  result=BASE/(run_id+'-'+request.stem+('-interrupted' if stop else '')+'.json')
  args=[sys.executable,str(Path(__file__)),'child',str(workspace),run_id,str(request),parent or '-',str(result),str(stop) if stop else '-']
  proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  return proc,result
 baseline_reports=[]
 for i in (0,1):
  run_id=name+f'-cold-{i}';paths=setup(run_id);proc,result=child(run_id,paths[i]);stdout,stderr=proc.communicate(timeout=60)
  assert proc.returncode==0,stderr.decode();baseline_reports.append(json.loads(result.read_bytes()))
 run_id=name+'-resume';paths=setup(run_id);start=time.monotonic()
 proc,result=child(run_id,paths[0]);stdout,stderr=proc.communicate(timeout=60)
 assert proc.returncode==0,stderr.decode();first=json.loads(result.read_bytes());first_hash=first['sha256']
 first_path=Path(first['report_path']);original_hash=sha(first_path)
 manual_lock_recovery=False;interrupted_record=None
 if interrupt:
  stop=BASE/(name+'-stopped.marker');proc,result=child(run_id,paths[1],first_hash,stop)
  deadline=time.monotonic()+30
  while not stop.exists() and time.monotonic()<deadline:
   if proc.poll() is not None:raise RuntimeError(proc.communicate()[1].decode())
   time.sleep(.02)
  assert stop.exists() and proc.poll() is None
  waited,status=os.waitpid(proc.pid,os.WUNTRACED)
  assert waited==proc.pid and os.WIFSTOPPED(status)
  stopped_state='SIGSTOP observed by parent waitpid'
  proc.kill();proc.communicate(timeout=10);assert proc.returncode==-signal.SIGKILL
  run=workspace/'runs'/run_id;lock=run/'investigation-v2.lock'
  assert lock.is_dir() and not list(lock.iterdir())
  blocked=False
  try:fragment_status(workspace,run_id,control_root=ROOT)
  except QualificationError:blocked=True
  assert blocked
  # Explicit operator recovery after proving our own child dead; never automatic
  # production lock cleanup. Preserve the empty lock as audit evidence.
  saved_lock=BASE/(name+'-recovered-empty-lock');lock.rename(saved_lock)
  manual_lock_recovery=True
  status=fragment_status(workspace,run_id,control_root=ROOT)
  interrupted_record={'child_pid':proc.pid,'stopped_state':stopped_state,'returncode':proc.returncode,
   'status_rejected_stale_lock':True,'recovery_decision':'operator verified dead owned child and preserved empty lock',
   'status_after_lock_recovery':status}
 proc,result=child(run_id,paths[1],first_hash);stdout,stderr=proc.communicate(timeout=60)
 assert proc.returncode==0,stderr.decode();second=json.loads(result.read_bytes())
 assert sha(first_path)==original_hash
 # Identical request through another fresh process must not read its blob again.
 proc,result_repeat=child(run_id,paths[1],second['sha256']);stdout,stderr=proc.communicate(timeout=60)
 assert proc.returncode==0,stderr.decode();repeated=json.loads(result_repeat.read_bytes())
 assert repeated['report']['round_read_bytes']==0
 assert second['report']['round_read_bytes']==0
 assert repeated['report']['fragments'][0]['reused'] is True
 assert baseline_reports[1]['report']['fragments'][0]['excerpt_sha256']==second['report']['fragments'][0]['excerpt_sha256']
 status=fragment_status(workspace,run_id,control_root=ROOT)
 row={'scenario':name,'control_commit':control,'baseline_commit':baseline,'path':path,'cohort':'assisted_real_repository_recovery',
  'active_interruption':interrupt,'manual_lock_recovery':manual_lock_recovery,
  'cold_source_read_bytes':sum(x['report']['round_read_bytes'] for x in baseline_reports),
  'resumed_source_read_bytes':repeated['report']['cumulative_read_bytes'],
  'identical_request_new_source_read_bytes':repeated['report']['round_read_bytes'],
  'elapsed_seconds':round(time.monotonic()-start,3),'interrupted_attempt':interrupted_record,
  'status':status,'original_report_preserved':True,'automatic_mutation_authorized':False,'held_out_claim':False}
 assert row['resumed_source_read_bytes']<row['cold_source_read_bytes']
 atomic_write(out/(name+'.json'),row);results.append(row)
 print(name,'PASS',flush=True)
for _,repo,baseline,_,_,_ in scenarios:
 assert git(repo,'rev-parse','HEAD')==baseline and not git(repo,'status','--porcelain','--untracked-files=all')
assert git(ROOT,'rev-parse','HEAD')==control and not git(ROOT,'status','--porcelain','--untracked-files=all')
atomic_write(out/'summary.json',{'control_commit':control,'cases':results,'scope':'source_investigation_recovery_only',
 'runtime_executed':False,'quality_metrics_evaluated':False,'operator_source_hints':True,'held_out_claim':False})
# Preserve input/contract/history/ledger/cache evidence with the exact bytes.
shutil.copytree(workspace,out/'workspace')
shutil.copyfile(Path(__file__),out/'recover.py')
atomic_write(out/'inventory.json',{'files':[{'path':str(p.relative_to(out)),'sha256':sha(p),'size_bytes':p.stat().st_size}
 for p in sorted(out.rglob('*')) if p.is_file()]})
