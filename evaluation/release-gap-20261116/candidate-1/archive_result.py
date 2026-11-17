"""Seal the bounded R1 result; do not alter product, labels or old evidence."""
import datetime,hashlib,json,re,shutil
from pathlib import Path

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
c=json.loads((HERE/'candidate.json').read_text());base=Path(c['control']).parent.parent
final=base/'final';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def ignore(directory,names):
 return [n for n in names if n in ('control','.git','__pycache__') or n.startswith('index-') and (Path(directory)/n).is_dir()]
for phase in ('tests','gates','indexes-replay'):assert (final/phase/'completed.json').exists(),phase
assert (base/'indexes-replay/completed.json').exists()
for label,source in [('original',base),('final',final)]:
 for phase in ('tests','gates','indexes-replay'):
  shutil.copytree(source/phase,HERE/'checks'/label/phase,ignore=ignore)
comparison=json.loads((HERE/'comparison.json').read_text())
test_log=(final/'tests/tests.log').read_text();m=re.search(r'Ran (\d+) tests in ([\d.]+)s',test_log)
assert re.search(r'^OK$',test_log,re.M) and m
old=base/'indexes-replay/replay';new=final/'indexes-replay/replay';same=[];differences=[]
metric_bytes={'original':0,'final':0}
for p in sorted((new/'reports').glob('*.report.json')):
 left=json.loads((old/'reports'/p.name).read_text());right=json.loads(p.read_text())
 fields=lambda r:[{k:f.get(k) for k in ('path','kind','blob_id','inspection_status')} for f in r['files']]
 equal=fields(left)==fields(right) and left['budget']['inspected_bytes']==right['budget']['inspected_bytes']
 same.append(equal)
 prior=json.loads((ROOT/'evaluation/evolution-20261116/s3-summary/replay/reports'/p.name).read_text())
 if fields(prior)!=fields(right):differences.append(p.name)
 metric_bytes['original']+=left['budget']['inspected_bytes'];metric_bytes['final']+=right['budget']['inspected_bytes']
assert len(same)==20 and all(same)
indexes=json.loads((base/'indexes-replay/indexes.json').read_text())
save(HERE/'retry-costs.json',{'behavior_candidates':1,'test_only_revisions':1,'unique_cases':20,
 'prediction_executions':40,'all20_revision_contexts_and_source_costs_identical':True,
 'first_pass_source_bytes_all20_by_revision':metric_bytes,'total_first_pass_source_bytes':sum(metric_bytes.values()),
 'index_rebuilds':6,'index_setup_seconds':sum(r['setup_seconds'] for r in indexes),
 'index_setup_physical_bytes':'not instrumented; distinct setup cost, not part of first-pass budget',
 'unit_suite_seconds':{'original_failed':335.279,'final_passed':float(m[2])}})
d=json.loads((new/'reports/issue-51168-create-view-analysis.report.json').read_text());b=d['budget'];target='fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java'
assert target in b['inspection_deferred'] and b['inspected_files']+b['golden_files']<64
save(HERE/'remaining-diagnosis.json',{'case_id':'issue-51168-create-view-analysis','target':target,
 'report_sha256':sha(new/'reports/issue-51168-create-view-analysis.report.json'),
 'written_target_enters_queue':target in b['candidate_sampling']['scheduled_paths'],
 'source_blob_bytes':62095,'within_blob_limit':True,'body_deferred':True,
 'actual_inspected_files':b['inspected_files'],'actual_total_source_bytes':b['inspected_bytes'],
 'mechanism':'The earlier prefix loss is repaired, but the target still exceeds remaining shared source-byte budget when inspected. Metadata discovery is not a complete responsibility hit.',
 'context_differences_from_S4':differences,'new_unclassified_context':'fe/fe-common/src/main/java/org/apache/doris/common/Pair.java',
 'next_behavior_change_authorized':False,'private_validation_score_used':False})
decision={'format':'release-gap-r1-decision/v1','candidate_commit':c['commit'],'behavior_commit':c['behavior_commit'],
 'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'unit_tests':{'count':int(m[1]),'seconds':float(m[2]),'passed':True},'engineering_gates_passed':True,
 'fixed20_attempts_retained':True,'original9':comparison['original_metrics']['release_gap_r1/shared_role_bridge'],
 'new_complete_hits':comparison['new_complete_hits'],'lost_complete_hits':comparison['lost_complete_hits'],
 'acceptance':comparison['acceptance'],'engineering_progress_passed':comparison['engineering_progress_passed'],
 'stop_behavior_development':comparison['stop_behavior_development'],
 'candidate_accepted':False,'active_product_commit':'d5cadfc0b14dcc2c8eb9b49a7adefdcf20922422',
 'second_behavior_candidate_started':False,'R2':'not_started_due_to_R1_stop_condition',
 '62746':'pending independent export, never a prerequisite to this run',
 'independent_quality':'not recomputed from incomplete new context labels','release_ready':False,
 'disposition':'preserve_candidate_and_failure_restore_accepted_base_stop_this_round'}
assert decision['stop_behavior_development'] is True
save(HERE/'decision.json',decision)
print(json.dumps({'tests':int(m[1]),'progress':False,'source_bytes':metric_bytes,'different_cases':differences}))
