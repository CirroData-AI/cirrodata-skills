"""Prepare result-only independent handoff references, never send or fabricate reviews."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
c=load(HERE/'candidate.json');out=Path(c['control']).parent/'followup/execution/final'
r=load(out/'summary.json');review=next(v for v in r['feedback']['written_helper_reviews'] if v['path'].endswith('JdbcUtils.groovy'))
folder=out/'workspace/runs/issue-64803-string-split-return/investigation-v2'
fragment=next(p for p in folder.glob('*.json') if sha(p)==review['fragment_report_sha256'])
request={'format':'f345-independent-followup-review-request/v1','status':'prepared_locally_not_sent','candidate_commit':c['commit'],
 'case_id':'issue-64803-string-split-return','baseline_commit':r['actions']['baseline_commit'] if 'baseline_commit' in r['actions'] else r['feedback']['source_binding']['baseline_commit'],
 'fragment':{'path':str(HERE.relative_to(ROOT)/'followup/execution/final/workspace/runs/issue-64803-string-split-return/investigation-v2'/fragment.name),'sha256':sha(fragment)},
 'source':{k:review[k] for k in ('path','blob_id','excerpt_sha256','declaration_line')},
 'parent_helper_and_operator':'followup/execution/final/summary.json and frozen execution_operator.py; exact selected and navigation identities preserved',
 'existing_comparator_request':'evaluation/h1-unbound-helper-20261117/independent-review-request.json',
 'questions':['classify the newly read execution-helper context independently; initial noise bound does not classify this fragment',
 'assess conditional source-formal/argument/declaration evidence without assuming receiver/overload dispatch',
 'identify remaining JDBC implementation/callback/runtime/comparison and defect-coverage evidence; sufficient or insufficient are valid results'],
 'return_requirements':['actual reviewer identity, UTC and participation/ranking exposure disclosure','bound candidate/input/fragment/source hashes, explicit reasons and unknowns','export results only, no private duty-label bodies or directories'],
 'scope':'followup_only_not_initial_rescore_permission_or_runtime_confirmation',
 'no_new_independent_result_received':True,'required_test_authority':False,'first_pass_complete_hits':[8,9],
 'completed_reviews_not_requested_again':['five_context_files','62746_historical_three_arm_scores'],
 'independent_evidence_blocks_development':False}
with (HERE/'independent-review-request.json').open('x') as f:json.dump(request,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'prepared':True,'sent':False,'fragment':fragment.name}))
