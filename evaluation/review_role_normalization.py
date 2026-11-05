"""Pure evaluator draft normalization; never approve or alter source responsibilities."""
from __future__ import annotations

import copy

from evaluation.review_consumption import paths, payload_digest


FIELDS = {'case_id', 'baseline_commit', 'input_sha256', 'responsibility_groups',
          'relevant_context_paths', 'unrelated_paths', 'source_blobs'}


def normalize_context_payload(payload):
    """Keep group-owned roles in groups and only additional context at top level.

    Legacy label consumers deliberately accept redundant relevance membership.
    This helper changes draft representation only, never necessity, alternatives,
    unrelated judgments, source bindings, approvals, or editable scope.
    """
    if set(payload) != FIELDS:
        raise ValueError('unapproved role payload without metadata required')
    groups = payload['responsibility_groups']
    if not isinstance(groups, list) or not 1 <= len(groups) <= 8:
        raise ValueError('bounded responsibility alternatives required')
    required, companions, read_only, seen = set(), set(), set(), set()
    for group in groups:
        if set(group) != {'required_files', 'required_companions', 'read_only_context'}:
            raise ValueError('responsibility group fields invalid')
        files, peers, context = (paths(group[k]) for k in
                                ('required_files', 'required_companions', 'read_only_context'))
        if not files or files & peers or (files | peers) & context:
            raise ValueError('conflicting group roles require human clarification')
        key = payload_digest({k: sorted(v) for k, v in
            [('required_files', files), ('required_companions', peers), ('read_only_context', context)]})
        if key in seen:
            raise ValueError('duplicate responsibility alternative')
        seen.add(key)
        required |= files
        companions |= peers
        read_only |= context
    relevant, unrelated = paths(payload['relevant_context_paths']), paths(payload['unrelated_paths'])
    owned = required | companions | read_only
    if unrelated & (owned | relevant):
        raise ValueError('related/unrelated contradiction requires human clarification')
    if set(payload['source_blobs']) != owned | relevant | unrelated:
        raise ValueError('exact source bindings must cover all roles')
    result = copy.deepcopy(payload)
    result['relevant_context_paths'] = sorted(relevant - owned)
    assert owned | relevant == owned | set(result['relevant_context_paths'])
    assert result['responsibility_groups'] == payload['responsibility_groups']
    assert result['source_blobs'] == payload['source_blobs']
    return result, {
        'old_payload_sha256': payload_digest(payload),
        'new_payload_sha256': payload_digest(result),
        'removed_required_duplicates': sorted(relevant & required),
        'removed_companion_duplicates': sorted(relevant & companions),
        'removed_read_only_duplicates': sorted(relevant & read_only),
        'responsibility_groups_unchanged': True,
        'relevance_union_unchanged': True,
        'unrelated_paths_unchanged': True,
        'source_blobs_unchanged': True,
        'human_approved': False,
        'automatic_mutation_authorized': False,
    }
