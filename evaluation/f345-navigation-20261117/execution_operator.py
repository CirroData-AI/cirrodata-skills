"""Fixed local reachability operator. No labels, model, manual path or runtime."""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    for flag in ('control','repo','index','input','output'):
        parser.add_argument('--'+flag, type=Path, required=True)
    parser.add_argument('--resume-only', action='store_true')
    args = parser.parse_args()
    control = args.control.resolve(); output = args.output.resolve()
    sys.path.insert(0, str(control)); os.environ['CIRRODATA_SKILLS_ROOT'] = str(control)
    from cirrodata_skills.repair_cycle_bootstrap import create_contract, sha256_file
    from cirrodata_skills.localization_investigation import investigate_run
    from cirrodata_skills.investigation_proposals import prepare_proposal
    from cirrodata_skills.investigation_cycle import append_action, action_status
    from cirrodata_skills.investigation_session import inspect_next, fragment_status
    from cirrodata_skills.investigation_feedback import hypothesis_feedback
    from cirrodata_skills.qualification import QualificationError
    cid = 'issue-64803-string-split-return'; workspace = output/'workspace'
    source = workspace/'inputs'/cid/'source-report.json'
    if args.resume_only:
        before = {str(p):sha256_file(p) for p in workspace.rglob('*') if p.is_file()}
        result = {'actions':action_status(workspace,cid,control_root=control),
                  'feedback':hypothesis_feedback(workspace,cid,source,sha256_file(source),control_root=control)}
        assert before == {str(p):sha256_file(p) for p in workspace.rglob('*') if p.is_file()}
        (output/'fresh-process-resume.json').write_text(json.dumps(result,indent=2)+'\n')
        return
    output.mkdir(parents=True, exist_ok=False)
    import yaml
    payload = yaml.safe_load(args.input.read_text())
    import subprocess
    baseline = subprocess.check_output(['git','-C',str(args.repo),'rev-parse','HEAD'],text=True).strip()
    target=source.parent/args.input.name;target.parent.mkdir(parents=True);target.write_bytes(args.input.read_bytes())
    create_contract(workspace_value=str(workspace),run_id=cid,repo_value=str(args.repo),base_ref=baseline,
        query=payload['description'],evidence_values=[str(target)],control_root_value=str(control))
    initial=investigate_run(workspace,cid,relation_index=args.index,control_root=control)
    source.write_text(json.dumps(initial,indent=2)+'\n'); source_sha=sha256_file(source)
    choices=sorted((q for q in initial['budget']['hypothesis_schedule']['query_proposals']
                    if q.get('question_kind')=='inspect_deferred_test_candidate'),key=lambda q:q['path'])[:3]
    attempts=[]; helpers=0; last_request=None
    def execute(q):
        nonlocal last_request
        if len(attempts)>=6: return False
        start=time.monotonic(); selected=prepare_proposal(workspace,cid,source,source_sha,q['id'],control_root=control)
        state=action_status(workspace,cid,control_root=control)
        awaiting=append_action(workspace,cid,Path(selected['action_request']),parent_sha256=state['parent_sha256'],control_root=control)
        row={'generated_proposal_id':q['id'],'proposal_id':selected['proposal_id'],'navigation_proposal_id':selected.get('navigation_proposal_id'),'binding_metadata':selected.get('binding_metadata'),'path':q['path'],'question_kind':q['question_kind']};attempts.append(row)
        try:
            state=fragment_status(workspace,cid,control_root=control)
            read=inspect_next(workspace,cid,Path(selected['fragment_request']),parent_sha256=state['parent_sha256'],control_root=control)
        except QualificationError as exc:
            row.update(status='failed',error_type=type(exc).__name__,error=str(exc))
            (output/('failure-'+str(len(attempts))+'.json')).write_text(json.dumps(row,indent=2)+'\n')
            termination=source.parent/('termination-'+str(len(attempts))+'.json')
            termination.write_text(json.dumps({'terminate_reason':str(exc)}))
            append_action(workspace,cid,termination,parent_sha256=awaiting['sha256'],control_root=control)
            if not any(word in str(exc) for word in ('occurrence absent','physical-read budget','UTF-8','requested excerpt')):
                raise
            return False
        assessment=source.parent/('assessment-'+str(len(attempts))+'.json')
        assessment.write_text(json.dumps({'outcome':'inconclusive',
            'observation':'Read explicit text. Written SQL/helper facts are review clues; receiver, overload, comparator semantics and defect coverage remain unverified.',
            'fragment_report_sha256':read['sha256']}))
        append_action(workspace,cid,assessment,parent_sha256=awaiting['sha256'],control_root=control)
        row.update(status='read_and_assessed_unreviewed',fragment_report_sha256=read['sha256'],
            git_bytes=read['report']['round_read_bytes'],cache_bytes=read['report']['cache_read_bytes'],
            returned_excerpt_bytes=sum(len(f['text'].encode()) for f in read['report']['fragments']),elapsed_seconds=time.monotonic()-start)
        last_request=Path(selected['fragment_request'])
        return True
    for q in choices:
        if len(attempts)>=5: break
        execute(q)
    while helpers < 2 and len(attempts) < 5:
        feedback=hypothesis_feedback(workspace,cid,source,source_sha,control_root=control)
        follow=[q for q in feedback['continuation_proposals'] if q.get('question_kind') in
                ('inspect_fragment_test_helper','inspect_fragment_helper_delegation','inspect_fragment_helper_callee')]
        follow=[q for q in follow if q.get('question_kind')=='inspect_fragment_test_helper' or any(type(i.get('query_argument_index')) is int for i in q.get('written_dependency',{}).get('helper_invocations',[]))]
        if not follow: break
        q=sorted(follow,key=lambda q:(q.get('navigation_priority',0),q['path'],q['fragment_request']['fragments'][0].get('line_start',1),q['id']))[0]
        execute(q); helpers+=1
    if last_request and len(attempts)<6:
        state=fragment_status(workspace,cid,control_root=control)
        repeat=inspect_next(workspace,cid,last_request,parent_sha256=state['parent_sha256'],control_root=control)
        assert repeat['report']['round_read_bytes']==0 and repeat['report']['fragments'][0]['reused']
        attempts.append({'question_kind':'exact_repeat_cache_check','status':'read_reused',
            'git_bytes':0,'cache_bytes':repeat['report']['cache_read_bytes'],
            'returned_excerpt_bytes':sum(len(f['text'].encode()) for f in repeat['report']['fragments']),
            'fragment_report_sha256':repeat['sha256']})
    status=action_status(workspace,cid,control_root=control)
    feedback=hypothesis_feedback(workspace,cid,source,source_sha,control_root=control)
    assert not status['allowed_files'] and not feedback['required_tests'] and not feedback['automatic_mutation_authorized']
    result={'method':'deterministic_local_tool_reachability_not_agent_quality','initial_source_sha256':source_sha,
        'initial_git_bytes':initial['budget']['inspected_bytes'],'initial_selected_paths':[f['path'] for f in initial['files']],
        'generated_test_choices':len(choices),'attempts':attempts,'fragment_status':status['fragment_resume'],
        'actions':status,'feedback':feedback,'new_manual_paths':0,'independent_labels_read':False,'runtime_executed':False, 'first_pass_score_mutated':False,
        'helper_reads':helpers, 'protocol':'h1-unbound-helper-protocol/v1'}
    (output/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'generated_choices':len(choices),'fragment_attempts':len(attempts),
        'charged_git_bytes':status['fragment_resume']['charged_read_bytes'],
        'charged_cache_bytes':status['fragment_resume']['charged_cache_read_bytes'],
        'helper_reviews':len(feedback.get('written_helper_reviews',[]))},indent=2))
if __name__=='__main__': main()
