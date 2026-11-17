"""Compare independently capped tool arms, preserving costs and unresolved semantics."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
c=load(HERE/'candidate.json');parent=Path(c['control']).parent
rows=[]
for mode in ('comparison','execution'):
 for arm in ('baseline','final'):
  d=parent/'followup'/mode/arm;r=load(d/'summary.json');resume=load(d/'fresh-process-resume.json')
  assert resume['actions']==r['actions'] and resume['feedback']==r['feedback']
  assert len(r['attempts'])<=6 and r['helper_reads']<=2
  assert not r['new_manual_paths'] and not r['independent_labels_read'] and not r['runtime_executed']
  ledger=r['fragment_status'];attempts=r['attempts']
  assert all(a['status']!='failed' for a in attempts)
  assert sum(a['git_bytes'] for a in attempts)==ledger['charged_read_bytes']
  assert sum(a['cache_bytes'] for a in attempts)==ledger['charged_cache_read_bytes']
  assert ledger['unreported_read_bytes']==0
  callees=[a for a in attempts if a['question_kind']=='inspect_fragment_helper_callee']
  for a in callees:
   assert a['generated_proposal_id']==a['navigation_proposal_id']!=a['proposal_id']
   assert a['binding_metadata']['source_body_bytes']==0
  reviews=r['feedback']['written_helper_reviews']
  for v in reviews:
   assert not v['required_test_authority'] and v['receiver_binding']=='not_verified'
  rows.append({'mode':mode,'arm':arm,'summary_sha256':sha(d/'summary.json'),'initial_git_bytes':r['initial_git_bytes'],
   'git_bytes':ledger['charged_read_bytes'],'cache_bytes':ledger['charged_cache_read_bytes'],
   'returned_excerpt_bytes':sum(a['returned_excerpt_bytes'] for a in attempts),'attempts':len(attempts),
   'helper_reads':r['helper_reads'],'read_path_kind_and_costs':[{k:a.get(k) for k in ('path','question_kind','status','git_bytes','cache_bytes','returned_excerpt_bytes')} for a in attempts],
   'observed_declarations':[{k:v[k] for k in ('path','blob_id','excerpt_sha256','declaration_line')}|{
    'body_sha256':v['written_declaration_evidence'].get('body_sha256'),
    'body_status':v['written_declaration_evidence']['status'],
    'locator':v.get('declaration_locator',{}),'branch_count':len(v['written_declaration_evidence'].get('control_branches',[])),
    'conditional_parameters':[m['candidate_parameter'] for m in v['invocation_mapping_candidates']],
    'selected_proposal_id':v['selected_proposal_id']} for v in reviews],
   'within_arm_resume_and_selection_identities_equal':True,'required_test_authority':False})
a,b,x,y=rows
for key in ('initial_git_bytes','git_bytes','cache_bytes','returned_excerpt_bytes','read_path_kind_and_costs'):assert a[key]==b[key],key
ca=next(v for v in a['observed_declarations'] if v['path'].endswith('OutputUtils.groovy'))
cb=next(v for v in b['observed_declarations'] if v['path'].endswith('OutputUtils.groovy'))
for k in ('path','blob_id','excerpt_sha256','declaration_line','body_sha256','branch_count'):assert ca[k]==cb[k],k
assert ca['branch_count']==13
assert not any(v['path'].endswith('JdbcUtils.groovy') for v in x['observed_declarations'])
jdbc=next(v for v in y['observed_declarations'] if v['path'].endswith('JdbcUtils.groovy'))
assert jdbc['body_status']=='exact_read_declaration_body' and jdbc['conditional_parameters']==['sql']
assert jdbc['locator']['declaration_count']==2 and jdbc['locator']['parameter_hint_result']=='exact_written_match'
assert jdbc['locator']['overload_resolution']=='not_verified'
assert y['attempts']==6 and y['helper_reads']==2
result={'format':'f345-bounded-followup-comparison/v1','candidate_commit':c['commit'],'baseline_commit':c['base_commit'],
 'method':'two frozen deterministic tool operators, each arm capped separately; no Agent or runtime effectiveness conclusion',
 'arms':rows,'comparison_body_13_branches_and_cost_preserved':True,'execution_SQL_formal_and_actual_callee_body_newly_observed':True,
 'within_arm_identities_and_read_only_resume_preserved':True,'cross_arm_ids_note':'source hashes differ; exact historical identities retained within each arm',
 'first_pass_complete_hits':8,'first_pass_backfilled':False,'followup_noise':'not independently classified, not approved by initial36/84 bound',
 'receiver_overload_JDBC_runtime_callbacks_and_coverage':'not_verified','independent_evidence':'pending','release_ready':False}
with (HERE/'followup-comparison.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'comparison_preserved':True,'execution_body_observed':True,'costs':[{k:a[k] for k in ('mode','arm','attempts','helper_reads','git_bytes','cache_bytes','returned_excerpt_bytes')} for a in rows]},ensure_ascii=False))
