"""Re-score only role-changed records against archived query/floor; no new prediction."""
import hashlib,importlib.util,json,sys
from pathlib import Path
from unittest.mock import patch

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('counter_ranker',ROOT/'scripts/context_pack.py')
ranker=importlib.util.module_from_spec(spec);sys.modules[spec.name]=ranker;spec.loader.exec_module(ranker)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
config={r['baseline']:r for r in json.loads(Path('/private/tmp/cirrodata-bounded-20261115/indexes.json').read_text())}
query_file=ROOT/'evaluation/evidence/0.16.0/fe-be-v4-issue-verified-a636bf3-v4/be/run/repair-cycle-input.json'
query=json.loads(query_file.read_text())['query'];plan={'task':{'query':query,'task_type':'bugfix'},'candidate_root_causes':[], 'patch_permission':{'status':'investigation_only'}}
rows=[]
for branch in json.loads((HERE/'role-forensics.json').read_text())['rows']:
 binding=config[branch['baseline']];index=Path(binding['index']);repo=Path(binding['repo'])
 archived=ROOT/'evaluation/evolution-20261116/s4-final/checks/nonregression-restart-v1/evidence'/(branch['branch']+'-be.json')
 previous=json.loads(archived.read_text());assert hashlib.sha256(query.encode()).hexdigest()==previous['query_sha256']
 records={r['path']:r for r in map(json.loads,(index/'files.jsonl').read_text().splitlines())}
 symbols=ranker.build_symbol_map([json.loads(s) for s in (index/'symbols.jsonl').read_text().splitlines()])
 exact=set(ranker.query_exact_identifiers(plan));floor=previous['diagnostics']['evidence_score_floor']
 selected={r['path'] for r in previous['rankings']};survivors=[];reads=[]
 original=Path.read_bytes
 def counted(path):
  raw=original(path)
  if path.is_relative_to(repo):reads.append({'path':str(path.relative_to(repo)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
  return raw
 with patch.object(Path,'read_bytes',counted):
  for change in branch['source_extension_role_changes']:
   path=change['path'];rec=records[path]
   content=ranker.active_exact_identifier_matches(repo/path,exact,65536)
   phrases=ranker.active_diagnostic_phrase_matches(repo/path,plan,65536)
   score=ranker.score_file(path,rec,[],ranker.tokenize(query),[],symbols,plan,content,phrases)
   direct=bool(content or phrases or ranker.compound_diagnostic_basename_match(path,plan) or ranker.explicit_class_basename_match(path,plan))
   protected=bool(exact.intersection(score[5]))
   eligible=score[0]>0 and (direct or protected or floor is None or score[0]>=floor-10)
   if eligible and path not in selected:survivors.append({**change,'score':score[0],'direct':direct,'protected':protected})
 delta=sum(int(not r['new_is_test'])-int(not r['old_is_test']) for r in survivors)
 rows.append({'branch':branch['branch'],'archived_report_sha256':sha(archived),'query_sha256':hashlib.sha256(query.encode()).hexdigest(),
  'candidate_role_delta':delta,'matches_observed_plus9':delta==9,'changed_eligible_candidates':survivors,
  'audit_body_reads':reads,'audit_physical_bytes':sum(r['bytes'] for r in reads),
  'metadata_bytes':sum((index/n).stat().st_size for n in ('files.jsonl','symbols.jsonl'))})
out={'format':'release-gap-counter-causes/v1','operator_sha256':sha(Path(__file__)),'rows':rows,'new_investigation_prediction':False,'independent_approval':False}
with (HERE/'counter-causes.json').open('x') as f:f.write(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print([(r['branch'],r['candidate_role_delta'],r['audit_physical_bytes']) for r in rows])
