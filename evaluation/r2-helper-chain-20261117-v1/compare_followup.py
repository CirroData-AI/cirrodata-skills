"""Compare charged post-first-pass evidence, never backfill initial scores."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
protocol=json.loads((HERE/'protocol.json').read_text())
candidate=json.loads((HERE/'candidate.json').read_text())
assert sha(HERE/'followup_operator.py')==candidate['operator_sha256']
paths={'5561d71':Path('/private/tmp/cirrodata-r2-helper-20261117/baseline-followup'),
       'first_candidate':Path('/private/tmp/cirrodata-r2-helper-20261117/candidate-followup'),
       'final':Path(candidate['control']).parent/'followup'}
rows=[]
for name,path in paths.items():
    report=json.loads((path/'summary.json').read_text())
    resumed=json.loads((path/'fresh-process-resume.json').read_text())
    assert report['actions']==resumed['actions'] and report['feedback']==resumed['feedback']
    assert not report['new_manual_paths'] and not report['runtime_executed'] and not report['independent_labels_read']
    initial=path/'workspace/inputs/issue-64803-string-split-return/source-report.json'
    assert sha(initial)==report['initial_source_sha256']
    attempts=report['attempts']; state=report['fragment_status']
    assert len(attempts)<=6 and report['helper_reads']<=2
    assert all(a['status'] in ('read_and_assessed_unreviewed','read_reused') for a in attempts)
    assert sum(a['git_bytes'] for a in attempts)==state['charged_read_bytes']
    assert sum(a['cache_bytes'] for a in attempts)==state['charged_cache_read_bytes']
    assert state['unreported_read_bytes']==0
    assert attempts[-1]['status']=='read_reused' and attempts[-1]['git_bytes']==0
    reviews=report['feedback']['written_helper_reviews']
    exact=[r for r in reviews if r['written_declaration_evidence']['status']=='exact_read_declaration_body']
    calls=[c for r in exact for c in r['written_declaration_evidence']['calls']]
    for review in reviews:
        assert not review['required_test_authority'] and not review['golden_binding']
        assert review['assertion_semantics']==review['receiver_binding']=='not_verified'
    rows.append(dict(arm=name, summary_sha256=sha(path/'summary.json'),initial_report_sha256=sha(initial),
        initial_git_bytes=report['initial_git_bytes'],fragment_attempts=len(attempts),helper_reads=report['helper_reads'],
        followup_git_bytes=state['charged_read_bytes'],followup_cache_bytes=state['charged_cache_read_bytes'],
        returned_excerpt_bytes=sum(a['returned_excerpt_bytes'] for a in attempts),failed_attempts=0,
        unreported_source_bytes=state['unreported_read_bytes'],fresh_process_resume_equal=True,
        exact_helper_declaration_observed=bool(exact),
        written_comparison_call_observed=any(c['symbol']=='checkOutput' for c in calls),
        written_sql_formal_known=any(r['written_declaration_evidence'].get('formal_parameters') for r in exact),
        signature_nonempty=all(r['written_declaration_evidence']['signature_sha256']!=hashlib.sha256(b'').hexdigest() for r in exact) if exact else False,
        unverified=['receiver_and_overload','JDBC_execution_implementation','comparator_implementation',
                    'actual_branch_execution','runtime_result','independent_defect_coverage'],
        required_test_authority=False,independent_review=False))
base,first,final=rows
assert not base['exact_helper_declaration_observed']
assert final['exact_helper_declaration_observed'] and final['written_comparison_call_observed'] and final['written_sql_formal_known'] and final['signature_nonempty']
assert all(r['initial_git_bytes']==base['initial_git_bytes'] for r in rows)
comparison=dict(format='r2-assisted-followup-comparison/v1',candidate_commit=candidate['commit'],
    scope='post_first_pass_tool_reachability_not_agent_quality_or_independent_coverage',arms=rows,
    old_first_pass_scores_changed=False,first_pass_complete_hits=7,first_pass_denominator=9,
    assisted_complete_hit_score='unreviewed_do_not_count_as_initial_8_of_9',
    first_pass_noise=[39,84],followup_noise='not_independently_classified_no_ratio_claim',
    limits_unchanged=protocol['followup'],new_manual_paths=0,
    followup_git_delta=final['followup_git_bytes']-base['followup_git_bytes'],
    followup_cache_delta=final['followup_cache_bytes']-base['followup_cache_bytes'],
    followup_total_io_delta=(final['followup_git_bytes']+final['followup_cache_bytes']-base['followup_git_bytes']-base['followup_cache_bytes']),
    new_contexts_followup_only=['regression-test/framework/src/main/groovy/org/apache/doris/regression/suite/Suite.groovy'],
    release_ready=False)
p=HERE/'followup-comparison.json';assert not p.exists();p.write_text(json.dumps(comparison,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(comparison,ensure_ascii=False,indent=2))
