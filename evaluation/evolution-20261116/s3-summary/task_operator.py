"""Fixed local S3 tasks; explicit reads and unknown assessments, no model or labels."""
import argparse
import hashlib
import importlib.util
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import yaml


def main():
    parser=argparse.ArgumentParser()
    for flag in ('control','repo','index','input','output'):
        parser.add_argument('--'+flag,type=Path,required=True)
    parser.add_argument('--case-id',required=True)
    parser.add_argument('--baseline',required=True)
    parser.add_argument('--disposition-evidence',type=Path)
    parser.add_argument('--resume-only',action='store_true')
    args=parser.parse_args();control=args.control.resolve();output=args.output.resolve();cid=args.case_id
    sys.path.insert(0,str(control));os.environ['CIRRODATA_SKILLS_ROOT']=str(control)
    git=lambda p,*a:subprocess.check_output(['git','-C',str(p),*a],text=True).strip()
    assert git(args.repo,'rev-parse','HEAD')==args.baseline and not git(args.repo,'status','--porcelain')
    assert not git(control,'status','--porcelain')
    from cirrodata_skills.repair_cycle_bootstrap import create_contract,sha256_file
    from cirrodata_skills.localization_investigation import investigate_run
    workspace=output/'workspace';source=workspace/'inputs'/cid/'source-report.json'
    available=all(importlib.util.find_spec('cirrodata_skills.'+name) for name in
        ('investigation_guidance','investigation_proposals','investigation_session'))
    if args.resume_only:
        before={str(p):sha256_file(p) for p in workspace.rglob('*') if p.is_file()}
        if available:
            from cirrodata_skills.investigation_guidance import investigation_guidance
            value=investigation_guidance(workspace,cid,source_path=source,source_sha256=sha256_file(source),control_root=control)
        else:value={'status':'structured_investigation_not_available_in_stable','source_report_sha256':sha256_file(source)}
        assert before=={str(p):sha256_file(p) for p in workspace.rglob('*') if p.is_file()}
        (output/'fresh-process-resume.json').write_text(json.dumps(value,indent=2)+'\n');return
    output.mkdir(parents=True,exist_ok=False);source.parent.mkdir(parents=True)
    target=source.parent/args.input.name;target.write_bytes(args.input.read_bytes());payload=yaml.safe_load(target.read_bytes())
    create_contract(workspace_value=str(workspace),run_id=cid,repo_value=str(args.repo),base_ref=args.baseline,
        query=payload['description'],evidence_values=[str(target)],control_root_value=str(control))
    kwargs={'control_root':control}
    if 'relation_index' in inspect.signature(investigate_run).parameters:kwargs['relation_index']=args.index
    initial=investigate_run(workspace,cid,**kwargs);source.write_text(json.dumps(initial,indent=2)+'\n');source_sha=sha256_file(source)
    attempts=[];started=time.monotonic()
    if not available:
        result={'terminal_state':'structured_investigation_not_available_in_stable',
            'reason':'Stable0.17 has first-pass investigate but no fragment/action/guidance API; no alternate backend used.',
            'source_report_sha256':source_sha,'initial_bytes':initial['budget']['inspected_bytes'],
            'relation_index_supported':'relation_index' in inspect.signature(investigate_run).parameters,
            'attempts':attempts,'agent_trial_executed':False,'runtime_executed':False}
    else:
        from cirrodata_skills.investigation_proposals import prepare_proposal
        from cirrodata_skills.investigation_cycle import append_action,action_status
        from cirrodata_skills.investigation_session import inspect_next,fragment_status
        from cirrodata_skills.investigation_guidance import investigation_guidance
        from cirrodata_skills.qualification import QualificationError
        def status():return investigation_guidance(workspace,cid,source_path=source,source_sha256=source_sha,control_root=control)
        initial_questions=initial['budget']['hypothesis_schedule']['query_proposals']
        selected=None;disposition=None;observations=[];consumed=set()
        if not initial_questions:
            raise ValueError('Fixed task has no bounded initial question; preserve this unsupported result without inventing a path')
        if args.disposition_evidence:
            if cid!='development-69490-41-v1':raise ValueError('Disposition evidence is fixed only for known69490 stop control')
            evidence=json.loads(args.disposition_evidence.read_text())
            assert evidence['case_id']==cid and evidence['decision']=='baseline_not_applicable'
            (source.parent/'caller-disposition-evidence.json').write_bytes(args.disposition_evidence.read_bytes())
            disposition='baseline_not_applicable'
            observations.append('Preserved non-independent caller review '+args.disposition_evidence.name+
                ' SHA256='+sha256_file(args.disposition_evidence)+'; not an autonomous applicability or runtime finding.')
        for number in range(4 if disposition is None else 0):
            current=status();feedback=current['hypothesis_feedback']
            choices=initial_questions if number==0 else feedback['continuation_proposals']+feedback['next_requests']
            eligible=[q for q in choices if hashlib.sha256(json.dumps(q['fragment_request'],sort_keys=True).encode()).hexdigest() not in consumed]
            if not eligible:
                observations.append('No unexecuted exact question remains; stop rather than guess a declaration or runtime path.');break
            q=eligible[0];consumed.add(hashlib.sha256(json.dumps(q['fragment_request'],sort_keys=True).encode()).hexdigest())
            selected=prepare_proposal(workspace,cid,source,source_sha,q['id'],control_root=control)
            planned=append_action(workspace,cid,Path(selected['action_request']),parent_sha256=current['parent_sha256'],control_root=control)
            row={'proposal_id':q['id'],'path':q['path'],'purpose':q['purpose']};attempts.append(row)
            try:
                read=inspect_next(workspace,cid,Path(selected['fragment_request']),parent_sha256=current['fragment_resume']['parent_sha256'],control_root=control)
            except QualificationError as exc:
                row.update(status='failed',error_type=type(exc).__name__,error=str(exc))
                if not any(word in str(exc) for word in ('budget exhausted','UTF-8','offset beyond','line anchor beyond','occurrence absent')):raise
                response=source.parent/f'failure-{number}.json';response.write_text(json.dumps({'terminate_reason':str(exc),'disposition':'insufficient_evidence'}))
                append_action(workspace,cid,response,parent_sha256=planned['sha256'],control_root=control)
                observations.append(str(exc));break
            fragment=read['report']['fragments'][0]
            response=source.parent/f'assessment-{number}.json';response.write_text(json.dumps({'outcome':'inconclusive',
                'observation':f"Read hash-bound {fragment['path']} at byte {fragment['offset']}; written symbols are lexical facts. Frozen-input guards, actual dispatch and complete responsibility remain unverified.",
                'fragment_report_sha256':read['sha256'],'explanation_assessments':[
                    {'explanation_id':name,'state':'unknown','reason':'This bounded text alone does not verify the competing runtime responsibility.',
                     'fragment_index':0,'excerpt_sha256':fragment['excerpt_sha256']} for name in
                    ('entry_or_guard_owns_behavior','declared_target_owns_behavior','different_runtime_path_or_missing_contract')]}))
            append_action(workspace,cid,response,parent_sha256=planned['sha256'],control_root=control)
            row.update(status='read_and_assessed_unknown',fragment_report_sha256=read['sha256'],
                offset=fragment['offset'],excerpt_sha256=fragment['excerpt_sha256'],
                git_bytes=read['report']['round_read_bytes'],cache_bytes=read['report']['cache_read_bytes'],
                returned_bytes=len(fragment['text'].encode()))
        # Explicit administrative closure uses an existing address; no new read or path.
        current=status()
        if current['pending'] is None:
            q=initial_questions[0];fragments=source.parent/'closure-fragments.json'
            fragments.write_text(json.dumps(q['fragment_request'],indent=2)+'\n')
            action=source.parent/'closure-action.json';action.write_text(json.dumps({'source_report':{'path':str(source),'sha256':source_sha},
                'hypothesis_id':q['hypothesis_id'],'purpose':'Close the bounded task with its explicit remaining gap; no additional read requested.',
                'fragment_request':{'path':str(fragments),'sha256':sha256_file(fragments)}}))
            planned=append_action(workspace,cid,action,parent_sha256=current['parent_sha256'],control_root=control)
            stop=source.parent/'closure.json';stop.write_text(json.dumps({'disposition':disposition or 'insufficient_evidence',
                'terminate_reason':' '.join(observations) if observations else 'Fixed four-read bound reached. Written declarations and calls do not establish actual guard inputs, runtime dispatch or complete FE/BE/authorization responsibility; preserve unknowns and stop.'}))
            append_action(workspace,cid,stop,parent_sha256=planned['sha256'],control_root=control)
        final=status();assert not final['pending'] and not final['investigation_summary']['next_requests']
        (output/'guidance.json').write_text(json.dumps(final,indent=2)+'\n')
        (output/'investigation-summary.json').write_text(json.dumps(final['investigation_summary'],indent=2)+'\n')
        result={'terminal_state':final['investigation_summary']['state'],'source_report_sha256':source_sha,
            'initial_bytes':initial['budget']['inspected_bytes'],'attempts':attempts,
            'cost':final['investigation_summary']['cost'],'read_facts':final['investigation_summary']['read_facts'],
            'gaps':final['investigation_summary']['gaps'],'caller_interpretations':final['investigation_summary']['caller_interpretations'],
            'agent_trial_executed':False,'runtime_executed':False,'operator_claim':'local deterministic reachability, explicit caller decisions, not localization quality'}
    assert sha256_file(source)==source_sha and not git(args.repo,'status','--porcelain') and not git(control,'status','--porcelain')
    result.update(case_id=cid,control_commit=git(control,'rev-parse','HEAD'),baseline=args.baseline,elapsed_followup_seconds=time.monotonic()-started)
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'case_id':cid,'terminal_state':result['terminal_state'],'attempts':len(attempts)},indent=2))


if __name__=='__main__':main()
