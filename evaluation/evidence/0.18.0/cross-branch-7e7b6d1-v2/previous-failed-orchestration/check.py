import hashlib,importlib.util,json,os,subprocess,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent
CONTROL=BASE/'control'
ROOT=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
sys.path.insert(0,str(CONTROL))
from scripts.build_repo_index import build_index
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args]).decode().strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert git(CONTROL,'rev-parse','HEAD')=='7e7b6d1dda27a39adc2dc17a0e927043a963f69e'
assert not git(CONTROL,'status','--porcelain')
out=BASE/'evidence';out.mkdir()
env={k:v for k,v in os.environ.items() if k not in ('RUN_ID','RUN_MANIFEST','RUN_DIR','CIRRODATA_WORKSPACE')}
env.update(PYTHONPATH=str(CONTROL),PYTHONDONTWRITEBYTECODE='1')
repo31=Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31')
def run(args,name):
 with (out/name).open('xb') as f:
  proc=subprocess.run(args,cwd=CONTROL,env=env,stdout=f,stderr=subprocess.STDOUT)
 assert proc.returncode==0,name
run(['make','evaluate-localization-repository',f'PYTHON={sys.executable}',f'LOCALIZATION_REPLAY_REPO={repo31}',
 f'LOCALIZATION_REPLAY_WORKSPACE={BASE/"nine-case-replay"}',f'LOCALIZATION_REPLAY_REPORT={out/"nine-case-replay.json"}',
 f'LOCALIZATION_REPLAY_EVALUATION={out/"nine-case-evaluation.json"}'],'nine-case.log')
run([sys.executable,'scripts/compare_localization_reports.py','--baseline',str(CONTROL/'evaluation/baselines/0.10.0/localization-non-regression-baseline.json'),
 '--current',str(out/'nine-case-evaluation.json'),'--output',str(out/'nine-case-comparison.json')],'nine-case-comparison.log')
print('nine-case formal repository replay PASS',flush=True)
branches=[('branch-3.1',repo31,'7f5ba43de6c7f148e1dacdb7cb838394d2ec1537',Path('/private/tmp/v018-final-replay.6oVqMx/index-7f5ba43')),
 ('branch-4.0',Path('/private/tmp/cirrodata-v017-69490-acceptance.Fo3itG/branch-4.0-source'),'bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36',BASE/'index40'),
 ('branch-4.1',Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris41'),'5dbec55b399c2c4323f565bb2c6745cacb574416',Path('/private/tmp/v018-final-replay.6oVqMx/index-5dbec55'))]
spec=importlib.util.spec_from_file_location('context',CONTROL/'scripts/context_pack.py')
ranker=importlib.util.module_from_spec(spec);sys.modules[spec.name]=ranker;spec.loader.exec_module(ranker)
rows=[]
for branch,repo,baseline,index in branches:
 assert git(repo,'rev-parse','HEAD')==baseline and not git(repo,'status','--porcelain')
 if not index.exists():build_index(repo,index,512,False,[],True)
 binding=json.loads((index/'summary.json').read_bytes())['repository_binding']
 (out/(branch+'-index-binding.json')).write_text(json.dumps(binding,indent=2)+'\n')
 files=[json.loads(x) for x in (index/'files.jsonl').read_text().splitlines() if x]
 symbols=[json.loads(x) for x in (index/'symbols.jsonl').read_text().splitlines() if x]
 for family in ('fe','be'):
  input_path=CONTROL/'evaluation/evidence/0.16.0/fe-be-v4-issue-verified-a636bf3-v4'/family/'run/repair-cycle-input.json'
  old_path=CONTROL/'evaluation/evidence/0.16.0/context-trimming-clean-99a172c-v1/source-selection-structured'/f'{branch}-{family}-row.json'
  query=json.loads(input_path.read_bytes())['query'];prior=json.loads(old_path.read_bytes())
  assert hashlib.sha256(query.encode()).hexdigest()==prior['query_sha256'] and baseline==prior['baseline']
  diagnostics={};plan={'task':{'query':query,'task_type':'bugfix'},'candidate_root_causes':[],
                       'patch_permission':{'status':'investigation_only'}}
  selected=ranker.select_candidate_files(repo,files,[],ranker.tokenize(query),[],ranker.build_symbol_map(symbols),plan,11,65536,selection_diagnostics=diagnostics)
  protected=set(diagnostics.get('direct_evidence_paths',[]))|set(diagnostics.get('protected_selected_paths',[]))
  selected,companions=ranker.expand_direct_cpp_include_companions(repo,selected,{x['path']:x for x in files},11,65536,protected_paths=protected)
  rankings=[{'path':path,'score':score[0],'source':score[3],'reason':score[4],
             'blob_id':git(repo,'rev-parse',f'HEAD:{path}'),'sha256':sha(repo/path)} for path,_,score in selected]
  def core(values):return [{k:v for k,v in x.items() if k!='reason'} for x in values]
  old=prior['runs']['after']
  row={'branch':branch,'family':family,'baseline_commit':baseline,'query_sha256':prior['query_sha256'],
       'rankings':rankings,'diagnostics':diagnostics,'companions':companions,
       'core_selection_same':core(rankings)==core(old['rankings']),
       'diagnostics_same':diagnostics==prior['selection_diagnostics'],
       'companions_same':companions==prior['direct_include_companions'],
       'budget_same':sum(min((repo/path).stat().st_size,65536) for path,_,_ in selected)==prior['source_read_bytes'],
       'automatic_mutation_authorized':False}
  (out/f'{branch}-{family}.json').write_text(json.dumps(row,indent=2)+'\n');rows.append(row)
 assert git(repo,'rev-parse','HEAD')==baseline and not git(repo,'status','--porcelain')
assert not git(CONTROL,'status','--porcelain')
summary={'control_commit':git(CONTROL,'rev-parse','HEAD'),'nine_case_repository_replay':'passed',
 'scope':'three-branch FE/BE context selection equivalence; no runtime qualification',
 'status':'passed' if all(all(r[k] for k in ('core_selection_same','diagnostics_same','companions_same','budget_same')) for r in rows) else 'difference_requires_review',
 'rows':len(rows),'new_held_out_claim':False,'runtime_executed':False}
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
shutil_copy=__import__('shutil').copyfile
shutil_copy(Path(__file__),out/'check.py')
(out/'inventory.json').write_text(json.dumps({'files':[{'path':p.name,'sha256':sha(p),'size_bytes':p.stat().st_size} for p in sorted(out.iterdir()) if p.is_file()]},indent=2)+'\n')
print(json.dumps(summary),flush=True)
