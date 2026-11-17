"""Preserve the final R1 candidate, measured failure and diagnostic costs."""
import datetime,hashlib,json,re,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
c=json.loads((HERE/'candidate.json').read_text());base=Path(c['control']).parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
for phase in ('tests','gates','indexes-replay'):
 assert (base/phase/'completed.json').exists(),phase
 shutil.copytree(base/phase,HERE/'checks'/phase,ignore=shutil.ignore_patterns('__pycache__'))
r=json.loads((HERE/'comparison.json').read_text());m=re.search(r'Ran (\d+) tests in ([\d.]+)s',(base/'tests/tests.log').read_text())
assert m and re.search(r'^OK$',(base/'tests/tests.log').read_text(),re.M)
report=base/'indexes-replay/replay/reports/issue-51168-create-view-analysis.report.json'
d=json.loads(report.read_text());budget=d['budget'];target='fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java'
assert target in budget['inspection_deferred']
trace=json.loads((HERE/'final-trace.json').read_text());before=[x for x in trace['reads'] if x['position']<21][-1]
used=before['charged_before']+before['bytes'];remaining=262144-used
assert used==202381 and remaining<62095
save(HERE/'remaining-diagnosis.json',{'case_id':'issue-51168-create-view-analysis','report_sha256':sha(report),
 'target':target,'target_queue_position':21,'source_bytes_before_target':used,'remaining_source_bytes':remaining,
 'target_blob_bytes':62095,'shortfall_bytes':62095-remaining,
 'known_wrong_type_body_mismatches_after_reads':len(budget['business_navigation']['entry_type_mismatches']),
 'indexed_rejection_actions':sum(len(e.get('indexed_qualified_type_rejections',[])) for e in budget['business_navigation']['entry_method_evidence']),
 'final_inspected_source_bytes':budget['inspected_bytes'],'final_inspected_files':budget['inspected_files'],
 'mechanism':'Known wrong qualified targets are filtered before charge. Savings are partly consumed by correct but earlier auxiliary branches; the later explicit constructor still cannot fit. Greedy whole-blob scheduling remains unresolved.',
 'audit_field_scope':'body_read=false describes the metadata rejection action, not a global ban on independent reads of that path',
 'new_behavior_change_authorized':False,'private_validation_used_for_tuning':False})
all_bytes=sum(json.loads(p.read_text())['budget']['inspected_bytes'] for p in (base/'indexes-replay/replay/reports').glob('*.report.json'))
save(HERE/'execution-costs.json',{'unique_fixed_cases':20,'frozen_prediction_executions':20,'first_pass_inspected_bytes_all20':all_bytes,
 'diagnostic_executions':2,'diagnostic_source_bytes':sum(json.loads((HERE/n).read_text())['inspected_bytes'] for n in ('trace.json','final-trace.json')),
 'index_rebuilds':0,'index_reuse':'candidate1 exact bound v2.31 indexes; extractor proof retained',
 'unit_suite_seconds':float(m[2]),'duplicate_diagnostic_runs_not_counted_as_independent_cases':True})
save(HERE/'decision.json',{'format':'release-gap-r1-candidate2-decision/v1','candidate_commit':c['commit'],
 'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'unit_tests':{'count':int(m[1]),'seconds':float(m[2]),'passed':True},
 'engineering_gates_passed':True,'all20_attempts_preserved':True,'original9':r['original_metrics']['release_gap_r1_c2/shared_role_bridge'],
 'new_complete_hits':r['new_complete_hits'],'lost_complete_hits':r['lost_complete_hits'],'acceptance':r['acceptance'],
 'engineering_progress_passed':r['engineering_progress_passed'],'candidate_accepted':False,'stop_behavior_development':True,
 'behavior_candidates_used':2,'behavior_candidate_limit':2,'release_ready':False,
 'disposition':'R1 remains unresolved; preserve both failures, restore accepted base, no automatic third candidate',
 'active_base':'d5cadfc0b14dcc2c8eb9b49a7adefdcf20922422','62746_excluded_from_tuning':True})
assert r['engineering_progress_passed'] is False
print('candidate2 archived: tests pass, R1 complete-hit/upper-noise gates fail')
