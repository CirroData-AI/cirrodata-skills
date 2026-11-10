"""Exact clean-control engineering checks, never issue or quality approval."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base=Path(__file__).resolve().parent
commit=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD']).decode().strip()
assert commit.startswith('77cf252')
bindings=[
 ('7f5ba43de6c7f148e1dacdb7cb838394d2ec1537','/private/tmp/v018-protocol-build.Q96p9J/doris31','branch-3.1'),
 ('5dbec55b399c2c4323f565bb2c6745cacb574416','/private/tmp/v018-protocol-build.Q96p9J/doris41','branch-4.1'),
 ('bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36','/private/tmp/v018-retrieval-clean.QQXOfu/doris40','branch-4.0'),
 ('e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c','/private/tmp/v018-domain-sources.bsqUS5/doris403','auth-e909629'),
 ('4a9956e0a9355407b0388001b1f1d7c70ea22cd0','/private/tmp/v018-domain-sources.bsqUS5/doris_master_reported','auth-4a9956e'),
 ('0c29961f45ee976ef61c6a5dfe7b38b40a6ec131','/private/tmp/v018-storage-source-0c29961',None)]
def clean(path,expected):
 assert subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD']).decode().strip()==expected
 assert not subprocess.check_output(['git','-C',str(path),'status','--porcelain','--untracked-files=all'])
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,data):
 with path.open('x') as handle:json.dump(data,handle,indent=2);handle.write('\n')
def run(args,path):
 with path.open('xb') as handle:result=subprocess.run(args,cwd=root,stdout=handle,stderr=subprocess.STDOUT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 assert result.returncode==0,str(path)
def index_path(name):
 return base/('index-'+name) if name else Path('/private/tmp/v018-final-clean.iFa2g6/extensions/index-0c29961')
clean(root,commit)
mode=sys.argv[1]
if mode=='indexes':
 def build(row):
  baseline,repo,name=row;clean(Path(repo),baseline)
  args=['make','repo-index','PYTHON='+sys.executable,'CIRRODATA_REPO='+repo,'INDEX_DIR='+str(index_path(name))]
  run(args,base/('index-'+name+'.log'));clean(Path(repo),baseline)
  return {'baseline_commit':baseline,'repo':repo,'index':str(index_path(name)),'args':args,
          'summary_sha256':sha(index_path(name)/'summary.json')}
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(build,[row for row in bindings if row[2]]))
 save(base/'index-launches.json',{'control_commit':commit,'control_clean_before_and_after':True,'rebuilds':rows})
elif mode=='investigation':
 args=[sys.executable,'-B',str(root/'evaluation/operators/replay_v018_retrieval.py'),
       '--control',str(root),'--commit',commit,'--output',str(base/'investigation')]
 for baseline,repo,name in bindings:args+=['--repo',baseline+'='+repo,'--index',baseline+'='+str(index_path(name))]
 save(base/'investigation-arguments.json',args);run(args,base/'investigation.log')
elif mode in ('helper','throw'):
 source=root/'evaluation/evidence/0.18.0/clean-facd795-ranking-separation-v1/orchestration/helper-action.py'
 text=source.read_text();old='/private/tmp/v018-ranking-clean-facd795/investigation';assert text.count(old)==1
 text=text.replace(old,str(base/'investigation'))
 if mode=='throw':
  text=text.replace("out = base / 'generated-helper-action'", "out = base / 'generated-thrown-action'")
  text=text.replace("run_id = 'issue-64803-string-split-return'", "run_id = 'historical-auth-67345-v1'")
  text=text.replace("question = next(q for q in report['budget']['hypothesis_schedule']['query_proposals']\n                if q.get('question_kind') == 'inspect_written_dependency_target')",
      "thrown = {(r['path'], r['symbol']) for entry in report['budget']['business_navigation']['entry_method_evidence'] for r in entry.get('deferred_type_candidates', []) if r.get('deferred_reason') == 'thrown_constructor_not_business_target'}\nquestion = next(q for q in report['budget']['hypothesis_schedule']['query_proposals'] if q.get('question_kind') == 'inspect_written_dependency_target' and (q['path'], q['written_dependency']['target_symbol']) in thrown)")
  text=text.replace('An indexed helper declaration was read. Receiver/overload binding, assertion semantics, defect coverage and runtime behavior remain unverified.',
       'A generated thrown-constructor dependency was read. Its necessity, exception behavior, business semantics and runtime effect remain unverified.')
  text=text.replace('first_generated_written_dependency_question_no_evaluator_path','first_generated_thrown_dependency_question_no_evaluator_path')
 target=base/(mode+'-action.py')
 with target.open('x') as handle:handle.write(text)
 run([sys.executable,'-B',str(target)],base/(mode+'-action.log'))
 save(base/(mode+'-action-binding.json'),{'control_commit':commit,'control_clean_before_and_after':True,
      'source_sha256':sha(source),'generated_sha256':sha(target),'transformation':'fresh_prediction_directory_and_explicit_relation_selection' if mode=='throw' else 'only_fresh_prediction_directory'})
elif mode=='nonregression':
 source=root/'evaluation/evidence/0.18.0/clean-facd795-ranking-separation-v1/non-regression/replay.py'
 out=base/'non-regression';out.mkdir(exist_ok=False);target=out/'replay.py'
 with target.open('xb') as handle:handle.write(source.read_bytes())
 run([sys.executable,'-B',str(target),commit],base/'non-regression.log')
 save(out/'adaptation.json',{'control_commit':commit,'source_sha256':sha(source),'copied_byte_identically':True,
                           'fresh_rebuilt_indexes':3})
else:raise ValueError(mode)
clean(root,commit)
print(mode,'CLEAN_COMMIT_CHECK_COMPLETED',commit,flush=True)
