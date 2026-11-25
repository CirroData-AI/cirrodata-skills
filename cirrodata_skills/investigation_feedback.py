"""Source-bound caller feedback summaries; not truth labels or repair authority."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .investigation_cycle import action_status
from .qualification import QualificationError, validate_document
from .repair_cycle_bootstrap import sha256_file
from .replay_workflow import run_directory


def _digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def hypothesis_feedback(workspace: Path, run_id: str, source_path: Path, source_sha256: str,
                        *, control_root=None) -> dict:
    try:
        return _feedback(workspace,run_id,source_path,source_sha256,control_root=control_root)
    except (OSError,KeyError,TypeError,ValueError) as exc:
        raise QualificationError('invalid or unavailable hypothesis feedback binding') from exc


def _feedback(workspace,run_id,source_path,source_sha256,*,control_root):
    root=control_root or Path(__file__).resolve().parents[1]
    status=action_status(workspace,run_id,control_root=root)
    run=run_directory(workspace,run_id)
    contract_path=run/'repair-cycle-input.json'
    contract_hash=sha256_file(contract_path)
    contract=json.loads(contract_path.read_bytes())
    input_root=Path(contract['input_root']).resolve()
    source_path=source_path.absolute()
    if (source_path.is_symlink() or not source_path.resolve().is_relative_to(input_root)
            or source_path.stat().st_size>4194304 or sha256_file(source_path)!=source_sha256):
        raise QualificationError('feedback source must be hash-bound inside the current input root')
    source=validate_document(root,source_path,'localization-investigation-v2.schema.json')
    if (source['run_id']!=run_id or source['input_sha256']!=contract_hash
            or source['baseline_commit']!=contract['repository']['base_sha']):
        raise QualificationError('feedback source belongs to another run, input or baseline')
    schedule=source['budget'].get('hypothesis_schedule',{})
    hypotheses=schedule.get('hypotheses',[])
    if len(hypotheses)>8 or len({h['id'] for h in hypotheses})!=len(hypotheses):
        raise QualificationError('feedback requires bounded unique hypotheses')
    for hypothesis in hypotheses:
        if (not re.fullmatch(r'[a-f0-9]{16}',hypothesis['id'])
                or hypothesis['status']!='unconfirmed' or hypothesis['editable'] is not False
                or _digest(hypothesis['evidence'])!=hypothesis['evidence_sha256']):
            raise QualificationError('feedback hypothesis evidence drift')
    counters={h['id']:{name:0 for name in ('supports','refutes','inconclusive','terminated_blocked')} for h in hypotheses}
    events={h['id']:[] for h in hypotheses}
    touched=set();executed_questions=set();excluded=[];pending=None
    directory=run/'investigation-actions'
    history=sorted(directory.glob('*.json'))
    hashes={path:sha256_file(path) for path in history}
    selected_inputs={}; selected_questions=[]
    def read_selection(value):
        path=Path(value).absolute()
        if (path.is_symlink() or not path.resolve().is_relative_to(input_root) or path.stat().st_size>65536):
            raise QualificationError('selected proposal must be bounded inside current input root')
        raw=path.read_bytes();actual=hashlib.sha256(raw).hexdigest();selected_inputs[path]=actual
        return json.loads(raw),actual
    if len(history)!=status['records'] or (hashes[history[-1]] if history else None)!=status['parent_sha256']:
        raise QualificationError('feedback history changed during inspection')
    for path in history:
        value=json.loads(path.read_bytes())
        if value['state']=='awaiting_fragments':
            pending=value
            if value['request']['source_report']['sha256']==source_sha256 and value['hypothesis_id'] in counters:
                touched.add(value['hypothesis_id'])
                executed_questions.add((value['hypothesis_id'],value['request']['purpose'],
                                        value['request']['fragment_request']['sha256']))
            continue
        # action_status has verified every transition and fragment citation.
        if pending is None:
            raise QualificationError('feedback resolution lacks a verified pending action')
        hypothesis_id=value['hypothesis_id']
        if pending['request']['source_report']['sha256']!=source_sha256 or hypothesis_id not in counters:
            excluded.append({'sequence':value['sequence'],'reason':'different_source_snapshot_or_hypothesis'})
        else:
            outcome=value['request'].get('outcome','terminated_blocked')
            from .investigation_selection import selected_proposal
            historical_id=selected_proposal(pending['request'],read_selection)
            if historical_id:
                reference = pending['request']['selected_proposal']
                selected, selected_sha = read_selection(reference['path'])
                if selected_sha != reference['sha256']:
                    raise QualificationError('historical selected question changed during feedback')
                selected_questions.append(selected)
            counters[hypothesis_id][outcome]+=1
            events[hypothesis_id].append({'sequence':value['sequence'],'action_sha256':hashes[path],
                'outcome':outcome,'fragment_report_sha256':value['request'].get('fragment_report_sha256'),
                'observation':value['request'].get('observation'),
                'selected_proposal_id':historical_id,
                'planned_action_sha256':hashes[history[pending['sequence']-1]],
                'fragment_request_sha256':pending['request']['fragment_request']['sha256'],
                'explanation_assessments':value['request'].get('explanation_assessments', []),
                'termination_reason':value['request'].get('terminate_reason'),
                'caller_disposition':value['request'].get('disposition')})
        pending=None
    rows=[]
    for hypothesis in hypotheses:
        counts=counters[hypothesis['id']]
        if pending and pending['hypothesis_id']==hypothesis['id'] and pending['request']['source_report']['sha256']==source_sha256:
            state,check='awaiting_action_resolution','complete_or_terminate_the_existing_action'
        elif counts['supports'] and counts['refutes']:
            state,check='conflicting_caller_assessments','reconcile_support_and_counterevidence'
        elif counts['refutes']:
            state,check='refutation_requires_review','inspect_competing_or_delegated_responsibility'
        elif counts['supports']:
            state,check='support_requires_counterevidence','seek_counterevidence_and_other_relation_side'
        elif counts['inconclusive']:
            state,check='insufficient_evidence','form_a_new_bounded_question_for_the_remaining_gap'
        elif counts['terminated_blocked']:
            state,check='blocked_action','review_blocking_reason_before_any_new_action'
        else:
            state,check='not_investigated','inspect_existing_bounded_question'
        from .investigation_explanations import explanation_summary
        rows.append({'hypothesis_id':hypothesis['id'],'evidence_sha256':hypothesis['evidence_sha256'],
                     'feedback_state':state,'counts':counts,'events':events[hypothesis['id']],
                     'next_check':check,'explanations':explanation_summary(events[hypothesis['id']]),
                     'root_cause_confirmed':False,'independent_review':False})
    related=set()
    for edge in schedule.get('relation_review',{}).get('edges',[]):
        left,right=edge['source_group_id'],edge['target_group_id']
        if left in touched and right not in touched:related.add(right)
        if right in touched and left not in touched:related.add(left)
    questions=schedule.get('query_proposals',[])
    if len(questions)>8 or len({q['id'] for q in questions})!=len(questions):
        raise QualificationError('feedback requires bounded unique questions')
    next_questions=[]
    by_id={h['id']:h for h in hypotheses}
    matched=[]
    executed_fragments={(hypothesis_id,request_sha) for hypothesis_id,_,request_sha in executed_questions}
    for question in questions:
        request_sha=hashlib.sha256((json.dumps(question['fragment_request'],indent=2)+'\n').encode()).hexdigest()
        # A refined question can reuse this exact bounded read with a different
        # purpose. Do not reoffer an already-read side under another question ID.
        if (question['hypothesis_id'],request_sha) in executed_fragments:
            matched.append(question)
    matched_groups={q['hypothesis_id'] for q in matched}
    matched_ids={q['id'] for q in matched}
    for question in questions:
        if (question['id']!=_digest({k:v for k,v in question.items() if k!='id'})
                or question['hypothesis_id'] not in counters
                or question['automatic_execution'] is not False or question['root_cause_confirmed'] is not False):
            raise QualificationError('feedback question binding drift')
        owner=by_id[question['hypothesis_id']]
        if (question['hypothesis_evidence_sha256']!=owner['evidence_sha256']
                or not any(e['path']==question['path'] and e['blob_id']==question['blob_id'] for e in owner['evidence'])):
            raise QualificationError('feedback question lacks matching hypothesis evidence')
        # For manual actions that do not match a generated question, keep the
        # conservative old group-level suppression. Otherwise suppress the exact
        # question, not a different explicit side sharing that directory proxy.
        if question['id'] not in matched_ids and (question['hypothesis_id'] not in touched
                                                 or question['hypothesis_id'] in matched_groups):
            other_side=any(q.get('distinguishing_relation')==question.get('distinguishing_relation')
                           and q.get('distinguishing_relation') is not None
                           and (q['path']!=question['path']
                                or (q.get('relation_side') is not None
                                    and question.get('relation_side') is not None
                                    and q['relation_side']!=question['relation_side'])) for q in matched)
            next_questions.append({'proposal_id':question['id'],'hypothesis_id':question['hypothesis_id'],
                                   'reason':'inspect_other_relation_side' if question['hypothesis_id'] in related or other_side
                                            else 'uninspected_existing_question'})
    next_questions.sort(key=lambda q:(q['reason']!='inspect_other_relation_side',q['proposal_id']))
    blocked=status['pending'] is not None or status['fragment_resume']['status']=='budget_exhausted'
    if blocked:next_questions=[]
    # Already verified fragment history only: no new blob reads or hidden truth.
    from .investigation_discrimination import continuation_questions
    needed={event['fragment_report_sha256'] for row in rows for event in row['events']
            if event.get('fragment_report_sha256')}
    reports={};report_hashes={}
    if needed and not blocked:
        for number in range(1,status['fragment_resume']['completed_rounds']+1):
            path=run/'investigation-v2'/f'{number:04d}.json'
            if path.is_symlink() or path.stat().st_size>4194304:
                raise QualificationError('feedback fragment report must be bounded and regular')
            raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
            report_hashes[path]=digest
            if digest in needed:reports[digest]=json.loads(raw)
    continuations=continuation_questions(schedule,rows,matched,next_questions,reports,
        source_sha256=source_sha256,action_parent_sha256=status['parent_sha256'],
        fragment_parent_sha256=status['fragment_resume']['parent_sha256']) if not blocked else []
    from .helper_fragment_review import reviewed_helper_fragments
    from .test_fragment_navigation import test_fragment_followups
    from .helper_continuations import DeclarationLookup
    catalog = DeclarationLookup(source['budget'].get('helper_declaration_catalog', {})) if not blocked else None
    test_reviews,test_continuations,helper_questions=test_fragment_followups(schedule,rows,reports,
        source_sha256=source_sha256,action_parent_sha256=status['parent_sha256'],
        fragment_parent_sha256=status['fragment_resume']['parent_sha256'],
        catalog=catalog,
        selections=selected_questions) if not blocked else ([],[],[])
    continuations=(continuations+test_continuations)[:4]
    from .helper_tree_binding import resolve_from_history
    helper_questions=[resolve_from_history(q,selected_questions) for q in helper_questions]
    review_questions=list({q['id']:q for q in matched+helper_questions+selected_questions}.values())
    helper_reviews=reviewed_helper_fragments(review_questions,rows,reports) if not blocked else []
    from .helper_continuations import helper_delegations, helper_callees
    binding={'source_report_sha256':source_sha256,'action_parent_sha256':status['parent_sha256'],
             'fragment_parent_sha256':status['fragment_resume']['parent_sha256']}
    delegated=helper_delegations(review_questions,helper_reviews,reports,
        catalog,binding) if not blocked else []
    callees=helper_callees(review_questions,helper_reviews,reports,
        catalog,binding) if not blocked else []
    extra=[resolve_from_history(q,selected_questions) for q in delegated+callees]
    helper_reviews=reviewed_helper_fragments(review_questions+extra,rows,reports) if not blocked else []
    completed_requests={r.get('request_sha256') for r in reports.values()}
    delegated=[q for q in delegated+callees if resolve_from_history(q,selected_questions) is q and hashlib.sha256(
        (json.dumps(q['fragment_request'],indent=2)+'\n').encode()).hexdigest() not in completed_requests]
    continuations=(continuations+delegated)[:4]
    from .dependency_fragment_review import reviewed_dependency_fragments
    dependency_reviews=reviewed_dependency_fragments(matched,rows,reports) if not blocked else []
    read_facts=[{'fragment_report_sha256':report_sha, 'length':len(f['text'].encode()),
        'requested_length':f['length'], **{k:f[k] for k in
        ('path','blob_id','offset','line_start','excerpt_sha256','symbols')}}
        for report_sha,report in reports.items() for f in report['fragments']]
    next_ids={q['proposal_id'] for q in next_questions}
    next_requests=([q for q in questions if q['id'] in next_ids]+continuations)[:8] if not blocked else []
    if (source_path.is_symlink() or sha256_file(source_path)!=source_sha256
            or sha256_file(contract_path)!=contract_hash or sorted(directory.glob('*.json'))!=history
            or any(p.is_symlink() or sha256_file(p)!=digest for p,digest in hashes.items())
            or any(p.is_symlink() or sha256_file(p)!=digest for p,digest in report_hashes.items())
            or any(p.is_symlink() or sha256_file(p)!=digest for p,digest in selected_inputs.items())
            or action_status(workspace,run_id,control_root=root)!=status):
        raise QualificationError('feedback inputs or history changed during inspection')
    return {'source_report_sha256':source_sha256,'action_parent_sha256':status['parent_sha256'],
            'source_binding':{k:source[k] for k in ('run_id','baseline_commit','input_sha256')},
            'fragment_parent_sha256':status['fragment_resume']['parent_sha256'],
            'hypotheses':rows,'excluded_resolutions':excluded,'next_questions':next_questions,
            'continuation_proposals':continuations,'continuation_limit':4,
            'written_helper_reviews':helper_reviews,
            'helper_navigation_scope':source['budget'].get('helper_declaration_catalog', {}).get('scope', 'legacy_same_file_only'),
            'helper_catalog_truncated':source['budget'].get('helper_declaration_catalog', {}).get('truncated', False),
            'written_test_reviews':test_reviews,
            'written_dependency_reviews':dependency_reviews,
            'read_facts':read_facts,
            'problem_features': source.get('problem_features', {}),
            'source_context':[{'path':f['path'],'blob_id':f['blob_id'],
                'inspection_status':f['inspection_status']} for f in source['files']],
            'next_requests':next_requests,
            'selection_blocked':blocked,'requires_new_bounded_question':bool(touched and not next_questions and not blocked),
            'interpretation':'caller_assessments_not_independent_labels','automatic_selection':False,
            'allowed_files':[],'required_tests':[],'automatic_mutation_authorized':False}
