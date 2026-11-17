"""Post-first-pass observed evidence and charged IO, never independent coverage."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
c=json.loads((HERE/'candidate.json').read_text());p=json.loads((HERE/'protocol.json').read_text())
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(HERE/'followup_operator.py')==c['operator_sha256']
locations={'baseline':Path('/private/tmp/cirrodata-h1-unbound-20261117/baseline-followup'),
 'candidate-1':Path('/private/tmp/cirrodata-h1-unbound-20261117/candidate-followup'),
 'final':Path(c['control']).parent/'followup'}
rows=[]
for name,directory in locations.items():
 r=json.loads((directory/'summary.json').read_text());resume=json.loads((directory/'fresh-process-resume.json').read_text())
 assert resume['actions']==r['actions'] and resume['feedback']==r['feedback']
 assert not r['new_manual_paths'] and not r['independent_labels_read'] and not r['runtime_executed']
 assert len(r['attempts'])<=6 and r['helper_reads']<=2 and r['first_pass_score_mutated'] is False
 attempts=r['attempts'];ledger=r['fragment_status']
 assert all(a['status'] in ('read_and_assessed_unreviewed','read_reused') for a in attempts)
 assert sum(a['git_bytes'] for a in attempts)==ledger['charged_read_bytes']
 assert sum(a['cache_bytes'] for a in attempts)==ledger['charged_cache_read_bytes']
 assert ledger['unreported_read_bytes']==0 and attempts[-1]['git_bytes']==0
 callees=[a for a in attempts if a['question_kind']=='inspect_fragment_helper_callee']
 reviews=r['feedback']['written_helper_reviews'];comparisons=[v for v in reviews if any(v['path']==a['path'] for a in callees)]
 for a in callees:
  assert a['generated_proposal_id']==a['navigation_proposal_id'] and a['proposal_id']!=a['navigation_proposal_id']
  assert a['binding_metadata']['source_body_bytes']==0 and a['binding_metadata']['tree_lookups']==1
 for v in reviews:assert not v['required_test_authority'] and not v['golden_binding'] and v['receiver_binding']=='not_verified'
 rows.append(dict(arm=name,summary_sha256=sha(directory/'summary.json'),initial_git_bytes=r['initial_git_bytes'],
  attempts=len(attempts),helper_reads=r['helper_reads'],git_bytes=ledger['charged_read_bytes'],cache_bytes=ledger['charged_cache_read_bytes'],
  returned_excerpt_bytes=sum(a['returned_excerpt_bytes'] for a in attempts),failed_source_bytes=ledger['unreported_read_bytes'],
  fresh_process_resume_identical=True,initial_selected_paths=r['initial_selected_paths'],
  unbound_callee_reads=len(callees),distinct_generated_and_bound_identity=bool(callees),
  callee_declarations=[dict(path=v['path'],blob_id=v['blob_id'],declaration_line=v['declaration_line'],
      excerpt_sha256=v['excerpt_sha256'],declaration_status=v['written_declaration_evidence']['status'],
      body_sha256=v['written_declaration_evidence'].get('body_sha256'),
      branch_count=len(v['written_declaration_evidence'].get('control_branches',[])),
      calls_truncated=v['written_declaration_evidence'].get('calls_truncated'),
      selected_proposal_id=v['selected_proposal_id']) for v in comparisons],
  assertion_coverage='unreviewed',runtime_verified=False,required_test_authority=False))
a,b,d=rows
assert all(r['initial_git_bytes']==a['initial_git_bytes'] and r['initial_selected_paths']==a['initial_selected_paths'] for r in rows)
assert a['unbound_callee_reads']==0 and d['unbound_callee_reads']==1
assert d['callee_declarations'][0]['declaration_status']=='exact_read_declaration_body'
assert d['callee_declarations'][0]['branch_count']>0
result=dict(format='h1-assisted-followup-comparison/v1',candidate_commit=c['commit'],baseline_commit=p['base_commit'],
 method='fixed_deterministic_local_tool_operator_not_independent_Agent_quality',arms=rows,
 first_pass_complete_hits=7,first_pass_denominator=9,first_pass_noise=[39,84],assisted_score_merged_into_first_pass=False,
 followup_noise='pending_independent_classification_no_ratio_claim',
 charged_git_delta=d['git_bytes']-a['git_bytes'],charged_cache_delta=d['cache_bytes']-a['cache_bytes'],
 charged_IO_delta=d['git_bytes']+d['cache_bytes']-a['git_bytes']-a['cache_bytes'],
 IO_scope='explicit_fragment_Git_and_cache_ledger; verification/hash_disk_IO_not_measured',
 release_ready=False)
path=HERE/'followup-comparison.json';assert not path.exists();path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'final':d,'git_delta':result['charged_git_delta'],'cache_delta':result['charged_cache_delta']},ensure_ascii=False))
