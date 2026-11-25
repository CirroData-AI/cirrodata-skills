"""Explicit metadata-to-tree preparation, with separate generated/read identities."""
import copy
import hashlib
import json
import re

from .fragment_requests import validate_request
from .qualification import QualificationError


def identity(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def validate_navigation(question):
    if (question.get('requires_tree_binding') is not True or question.get('blob_id') is not None
            or 'unbound_proposal' in question or 'binding_metadata' in question
            or question['id'] != identity({k:v for k,v in question.items() if k != 'id'})):
        raise QualificationError('unbound navigation identity drift')
    request = copy.deepcopy(question['fragment_request'])
    if len(request['fragments']) != 1:
        raise QualificationError('one unbound navigation target required')
    item = request['fragments'][0]
    if item.get('blob_id') is not None or item.get('path') != question['path']:
        raise QualificationError('unbound navigation target drift')
    item['blob_id'] = '0' * 40
    validate_request(request)  # Validate the address before any tree lookup.


def materialize_navigation(question, blob, baseline):
    validate_navigation(question)
    if not re.fullmatch('[a-f0-9]{40}', blob) or not re.fullmatch('[a-f0-9]{40}', baseline):
        raise QualificationError('exact navigation tree/blob required')
    bound = copy.deepcopy(question)
    bound.update(blob_id=blob, requires_tree_binding=False, unbound_proposal=copy.deepcopy(question),
        binding_metadata={'baseline_commit':baseline, 'tree_lookups':1, 'source_body_bytes':0})
    bound['fragment_request']['fragments'][0]['blob_id'] = blob
    bound['id'] = identity({k:v for k,v in bound.items() if k != 'id'})
    if len((json.dumps(bound, indent=2)+'\n').encode()) > 65536:
        raise QualificationError('prepared navigation exceeds selected-proposal budget')
    return bound


def semantic_key(question):
    # Parent hashes change as the same observed question is reconstructed.
    # Keep the source/target/call/fragment evidence and hypothesis anchor exact.
    return identity({k:v for k,v in question.items() if k not in
                     ('id','continuation_binding','continuation_of')})


def resolve_from_history(question, selections):
    """Use verified selected inputs only; no tree, source, index or cache IO."""
    if question.get('requires_tree_binding') is not True:
        return question
    matches = [q for q in selections if 'unbound_proposal' in q
               and semantic_key(q['unbound_proposal']) == semantic_key(question)]
    if not matches:
        return question
    if len({q['blob_id'] for q in matches}) != 1:
        raise QualificationError('historical navigation blob ambiguity')
    return matches[-1]
