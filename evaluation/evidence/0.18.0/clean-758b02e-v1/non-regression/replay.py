import hashlib,importlib.util,json,os,subprocess,sys
from pathlib import Path
CONTROL=Path('/private/tmp/v018-clean-758b02e.t399O5/control')
BASE=Path(__file__).resolve().parent
EXPECTED='758b02e8b77eb5ce85a75cd193e1212326a3e6c6'
sys.path.insert(0,str(CONTROL))
from scripts.build_repo_index import build_index
from cirrodata_skills.repair_cycle_bootstrap import atomic_write
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args]).decode().strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert git(CONTROL,'rev-parse','HEAD')==EXPECTED and not git(CONTROL,'status','--porcelain')
out=BASE/'evidence';out.mkdir()
env={k:v for k,v in os.environ.items() if k not in ('RUN_ID','RUN_MANIFEST','RUN_DIR','CIRRODATA_WORKSPACE')}
env.update(PYTHONPATH=str(CONTROL),PYTHONDONTWRITEBYTECODE='1',CIRRODATA_SKILLS_ROOT=str(CONTROL))
repo31=Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31')
def run(args,name):
 with (out/name).open('xb') as handle:
  proc=subprocess.run(args,cwd=CONTROL,env=env,stdout=handle,stderr=subprocess.STDOUT)
 assert proc.returncode==0,name
# Resume only the missing-source stages. Reconsume completed nine-case/3.1 bytes.
old=BASE.parent/'cross-branch/evidence'
comparison=json.loads((old/'nine-case-comparison.json').read_bytes())
assert comparison['status']=='passed' and comparison['current_provenance']['control_plane_commits']==[EXPECTED]
assert comparison['current_report_sha256']==sha(old/'nine-case-evaluation.json')
reused={}
for path in old.iterdir():
 if path.is_file():
  __import__('shutil').copyfile(path,out/path.name);reused[path.name]=sha(path)
print('reused completed nine-case and 3.1 evidence without regeneration',flush=True)
branches=[('branch-3.1',repo31,'7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'),
 ('branch-4.0',Path('/private/tmp/v018-clean-758b02e.t399O5/doris40'),'bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36'),
 ('branch-4.1',Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris41'),'5dbec55b399c2c4323f565bb2c6745cacb574416')]
spec=importlib.util.spec_from_file_location('context',CONTROL/'scripts/context_pack.py')
ranker=importlib.util.module_from_spec(spec);sys.modules[spec.name]=ranker;spec.loader.exec_module(ranker)
rows=[json.loads((out/('branch-3.1-'+family+'.json')).read_bytes()) for family in ('fe','be')]
for row in rows:
 assert row['control_commit']==EXPECTED and all(row[k] for k in ('core_selection_same','diagnostics_same','companions_same','budget_same'))
for branch,repo,baseline in branches[1:]:
 assert git(repo,'rev-parse','HEAD')==baseline and not git(repo,'status','--porcelain')
 index=BASE/('index-'+branch)
 print('building',branch,flush=True)
 build_index(repo,index,512,False,[],True)
 binding=json.loads((index/'summary.json').read_bytes())['repository_binding']
 atomic_write(out/(branch+'-index-binding.json'),binding)
 files=[json.loads(x) for x in (index/'files.jsonl').read_text().splitlines() if x]
 symbols=[json.loads(x) for x in (index/'symbols.jsonl').read_text().splitlines() if x]
 for family in ('fe','be'):
  input_path=CONTROL/'evaluation/evidence/0.16.0/fe-be-v4-issue-verified-a636bf3-v4'/family/'run/repair-cycle-input.json'
  prior_path=CONTROL/'evaluation/evidence/0.18.0/cross-branch-7e7b6d1-v2'/f'{branch}-{family}.json'
  prior=json.loads(prior_path.read_bytes());query=json.loads(input_path.read_bytes())['query']
  assert hashlib.sha256(query.encode()).hexdigest()==prior['query_sha256'] and baseline==prior['baseline_commit']
  diagnostics={};plan={'task':{'query':query,'task_type':'bugfix'},'candidate_root_causes':[],
                      'patch_permission':{'status':'investigation_only'}}
  selected=ranker.select_candidate_files(repo,files,[],ranker.tokenize(query),[],ranker.build_symbol_map(symbols),plan,11,65536,selection_diagnostics=diagnostics)
  protected=set(diagnostics.get('direct_evidence_paths',[]))|set(diagnostics.get('protected_selected_paths',[]))
  selected,companions=ranker.expand_direct_cpp_include_companions(repo,selected,{x['path']:x for x in files},11,65536,protected_paths=protected)
  rankings=[{'path':path,'score':score[0],'source':score[3],'reason':score[4],
             'blob_id':git(repo,'rev-parse',f'HEAD:{path}'),'sha256':sha(repo/path)} for path,_,score in selected]
  def core(values):return [{k:v for k,v in x.items() if k!='reason'} for x in values]
  row={'branch':branch,'family':family,'baseline_commit':baseline,'query_sha256':prior['query_sha256'],
       'control_commit':EXPECTED,'rankings':rankings,'diagnostics':diagnostics,'companions':companions,
       'previous_report_sha256':sha(prior_path),'core_selection_same':core(rankings)==core(prior['rankings']),
       'diagnostics_same':diagnostics==prior['diagnostics'],'companions_same':companions==prior['companions'],
       'source_read_bytes':sum(min((repo/path).stat().st_size,65536) for path,_,_ in selected),
       'automatic_mutation_authorized':False}
  old_budget=sum(min((repo/r['path']).stat().st_size,65536) for r in prior['rankings'])
  row['budget_same']=row['source_read_bytes']==old_budget
  atomic_write(out/f'{branch}-{family}.json',row);rows.append(row)
  print(branch,family,'same' if all(row[k] for k in ('core_selection_same','diagnostics_same','companions_same','budget_same')) else 'DIFFERENCE',flush=True)
 assert git(repo,'rev-parse','HEAD')==baseline and not git(repo,'status','--porcelain')
assert git(CONTROL,'rev-parse','HEAD')==EXPECTED and not git(CONTROL,'status','--porcelain')
atomic_write(out/'summary.json',{'control_commit':EXPECTED,'nine_case_repository_replay':'passed',
 'comparison_control_commit':'7e7b6d1dda27a39adc2dc17a0e927043a963f69e',
 'scope':'three-branch FE/BE context selection equivalence; not runtime or independent quality acceptance',
 'status':'passed' if all(all(r[k] for k in ('core_selection_same','diagnostics_same','companions_same','budget_same')) for r in rows) else 'difference_requires_review',
 'rows':len(rows),'reused_stage_hashes':reused,
 'previous_failed_stage':'4.0 source path is no longer a Git checkout; exact commit re-prepared in new isolated checkout',
 'new_held_out_claim':False,'runtime_executed':False,'orchestrator_sha256':sha(Path(__file__))})
__import__('shutil').copyfile(Path(__file__),out/'replay.py')
atomic_write(out/'inventory.json',{'files':[{'path':p.name,'sha256':sha(p),'size_bytes':p.stat().st_size}
 for p in sorted(out.iterdir()) if p.is_file()]})
print('DONE',out,flush=True)
