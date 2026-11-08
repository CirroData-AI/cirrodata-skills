"""Fragment-grounded follow-up questions, not automatic hypothesis rejection."""
from __future__ import annotations

import hashlib
import json
import re

from .source_clues import TOKENS
from .investigation_explanations import EXPLANATIONS
from .investigation_relations import duty_checks


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def continuation_questions(schedule, rows, matched, next_questions, reports, *,
                           source_sha256, action_parent_sha256, fragment_parent_sha256):
    """Refine an existing *other-side* read using verified, already-read text.

    No new path, fragment range, hypothesis, read budget or edit authority is
    introduced. A directory group is explicitly not a semantic responsibility.
    The caller must select a fresh, state-bound ID before materializing a read.
    """
    available={row['proposal_id'] for row in next_questions}
    questions=schedule.get('query_proposals',[])
    by_group={row['hypothesis_id']:row for row in rows}
    result=[]
    for previous in matched:
        relation=previous.get('distinguishing_relation')
        side=previous.get('relation_side')
        if not relation or side not in ('source','target'):
            continue
        events=by_group[previous['hypothesis_id']]['events']
        for event in reversed(events):
            report=reports.get(event.get('fragment_report_sha256'))
            if not report:
                continue
            wanted=previous['fragment_request']['fragments'][0]
            fragments=[f for f in report['fragments'] if f['path']==previous['path']
                       and f['blob_id']==previous['blob_id'] and f['offset']==wanted['offset']
                       and f['length']==wanted['length'] and f['terms']==wanted['terms']]
            if not fragments:
                continue
            fragment=fragments[0]
            offset=relation.get(side+'_byte_offset')
            symbol=relation[side+'_symbol']
            code=TOKENS.sub(lambda m:re.sub(r'[^\n]',' ',m.group()),fragment['text'])
            # A matching word elsewhere is not evidence that this anchor was read.
            if (type(offset) is not int or not fragment['offset']<=offset<fragment['offset']+len(fragment['text'].encode())
                    or not re.search(r'\b'+re.escape(symbol)+r'\b',code)):
                continue
            member=relation.get('referenced_member') or relation['target_symbol']
            literal_call=bool(side=='source' and re.search(
                r'(?:\.|->|\breturn\s+)\s*'+re.escape(member)+r'\s*\(',code))
            observation='literal_call_present' if literal_call else 'explicit_anchor_present'
            for other in questions:
                if (other['id'] not in available or other.get('distinguishing_relation')!=relation
                        or other.get('relation_side')==side):
                    continue
                evidence={'action_sequence':event['sequence'],'action_sha256':event['action_sha256'],
                    'fragment_report_sha256':event['fragment_report_sha256'],
                    'excerpt_sha256':fragment['excerpt_sha256'],'path':fragment['path'],
                    'blob_id':fragment['blob_id'],'anchor_symbol':symbol,'anchor_byte_offset':offset,
                    'observation':observation,'caller_outcome':event['outcome'],
                    'interpretation':'lexical_presence_not_runtime_reachability'}
                question={k:v for k,v in other.items() if k!='id'}
                question.update(question_kind='evidence_driven_relation_countercheck',
                    continuation_of=other['id'],
                    continuation_binding={'source_report_sha256':source_sha256,
                        'action_parent_sha256':action_parent_sha256,
                        'fragment_parent_sha256':fragment_parent_sha256},
                    discriminating_evidence=evidence,
                    competing_explanations=list(EXPLANATIONS),
                    discrimination_checks=duty_checks(relation['kind']),
                    explicit_relation_constraints={key:relation[key] for key in
                        ('guard_expression','configuration_status','receiver_kind','referenced_member',
                         'target_qualified_name','request_type','response_type','build_conditions',
                         'reference_role','target_gap','reference_byte_offset') if key in relation},
                    constraint_basis='index_metadata_not_observed_fragment_semantics',
                    caller_explanation_assessments=event.get('explanation_assessments', []),
                    purpose=(f"Previously read {symbol} in {fragment['path']} contains {observation}; "
                        f"the caller assessment is {event['outcome']}, not independent truth. "
                        f"Inspect the {other['relation_side']} side {other['path']} to distinguish "
                        "entry/guard responsibility from the declared target or a different runtime path. "
                        "Check the actual input/field contract, delegation conditions and a counterexample; "
                        "record which explanation is contradicted or still unknown, not an automatic rejection. "
                        f"Evidence report {event['fragment_report_sha256']}; "
                        f"action parent {action_parent_sha256}.")[:2000])
                question['id']=digest(question)
                if not any(q['continuation_of']==other['id'] for q in result):
                    result.append(question)
                if len(result)==4:
                    return result
            break
    return result
