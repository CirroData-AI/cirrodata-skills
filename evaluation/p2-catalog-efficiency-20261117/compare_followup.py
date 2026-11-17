"""Compare the two fixed reachability arms and within-arm fresh-process identity."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;c=json.loads((HERE/'candidate.json').read_text());parent=Path(c['control']).parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rows=[]
for name in ('baseline','final'):
 d=parent/'followup'/name;r=json.loads((d/'summary.json').read_text());resume=json.loads((d/'fresh-process-resume.json').read_text())
 assert resume['actions']==r['actions'] and resume['feedback']==r['feedback']
 assert len(r['attempts'])==6 and r['helper_reads']==2
 assert not r['new_manual_paths'] and not r['independent_labels_read'] and not r['runtime_executed']
 attempts=r['attempts'];ledger=r['fragment_status'];assert sum(a['git_bytes'] for a in attempts)==ledger['charged_read_bytes'];assert sum(a['cache_bytes'] for a in attempts)==ledger['charged_cache_read_bytes'];assert ledger['unreported_read_bytes']==0
 callees=[a for a in attempts if a['question_kind']=='inspect_fragment_helper_callee'];assert len(callees)==1
 for a in callees:
  assert a['generated_proposal_id']==a['navigation_proposal_id']!=a['proposal_id'];assert a['binding_metadata']['source_body_bytes']==0
 reviews=[v for v in r['feedback']['written_helper_reviews'] if any(v['path']==a['path'] for a in callees)]
 for v in reviews:assert v['written_declaration_evidence']['status']=='exact_read_declaration_body' and not v['required_test_authority'] and v['receiver_binding']=='not_verified'
 rows.append({'arm':name,'summary_sha256':sha(d/'summary.json'),'initial_git_bytes':r['initial_git_bytes'],'git_bytes':ledger['charged_read_bytes'],'cache_bytes':ledger['charged_cache_read_bytes'],'returned_excerpt_bytes':sum(a['returned_excerpt_bytes'] for a in attempts),'attempts':len(attempts),'helper_reads':r['helper_reads'],'read_path_kind_and_costs':[{k:a.get(k) for k in ('path','question_kind','status','git_bytes','cache_bytes','returned_excerpt_bytes')} for a in attempts],'observed_comparator':[{k:v[k] for k in ('path','blob_id','excerpt_sha256','declaration_line')}|{'body_sha256':v['written_declaration_evidence']['body_sha256'],'branch_count':len(v['written_declaration_evidence']['control_branches'])} for v in reviews],'within_arm_resume_and_selection_identities_equal':True,'required_test_authority':False})
a,b=rows
for key in ('initial_git_bytes','git_bytes','cache_bytes','returned_excerpt_bytes','read_path_kind_and_costs','observed_comparator'):assert a[key]==b[key],key
assert b['observed_comparator'][0]['branch_count']==13
result={'format':'p2-assisted-followup-comparison/v1','candidate_commit':c['commit'],'baseline_commit':c['base_commit'],'method':'same frozen deterministic H1 operator; no model or runtime','arms':rows,'source_cache_excerpt_costs_equal':True,'comparison_body_and_branches_preserved':True,'within_arm_identities_and_read_only_resume_preserved':True,'cross_arm_ids_note':'source report hashes differ legitimately; compare semantic addresses and preserve exact identities within each arm','first_pass_complete_hits':8,'first_pass_backfilled':False,'followup_noise':'pending independent classification, not initial noise','runtime_verified':False,'release_ready':False}
with (HERE/'followup-comparison.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'same_costs':True,'preserved_comparator_body_branches':13,'resume_exact_in_both_arms':True}))
