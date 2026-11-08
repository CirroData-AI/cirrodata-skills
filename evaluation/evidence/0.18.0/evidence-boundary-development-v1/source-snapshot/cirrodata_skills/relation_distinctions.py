"""Concrete competing responsibility axes from explicit anchors, not directories."""
import hashlib
import json


def comparison_axes(edge):
    endpoints = {}
    for side, explanation in (('source', 'entry_or_guard_owns_behavior'), ('target', 'declared_target_owns_behavior')):
        anchor = {name: edge[side + '_' + name] for name in ('path', 'blob_id', 'symbol', 'line')}
        anchor['byte_offset'] = edge.get(side + '_byte_offset')
        endpoints[explanation] = {'anchor': anchor, 'group_id': hashlib.sha256(
            json.dumps(anchor, sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
            'status': 'unconfirmed', 'automatic_rejection': False}
    conditions = []
    if edge.get('guard_expression'):
        conditions.append({'kind': 'guard_branch_counterfactual', 'expression': edge['guard_expression'],
            'polarity': edge.get('guard_polarity', 'compound_unknown'),
            'check': 'Compare guarded and alternate paths only after verifying the effective value; absent value evidence remains unknown.',
            'configuration_status': 'not_evaluated'})
    if edge.get('registration_anchors'):
        conditions.append({'kind': 'test_registration_vs_assertions',
            'filter_candidates': [a['filter_candidate'] for a in edge['registration_anchors'] if a.get('filter_candidate')],
            'check': 'Inspect the registered body and required assertion, then verify the runner and build exclusions. Registration alone proves neither execution nor coverage.',
            'test_coverage_status': 'not_evaluated'})
    if edge.get('exclusion_candidates') or edge.get('exclusions_truncated'):
        conditions.append({'kind': 'build_exclusion_countercheck',
            'truncated': edge.get('exclusions_truncated', False),
            'matching_candidates':edge.get('matching_exclusion_candidates', []),
            'check': 'Check literal and variable exclusions plus later source additions before treating pattern membership as configured membership.',
            'configuration_status': 'not_evaluated'})
    return {'group_basis': 'exact_relation_endpoints_not_directory', 'endpoints': endpoints,
        'different_runtime_path_or_missing_contract': {'status': 'unknown', 'automatic_rejection': False},
        'conditions': conditions, 'independent_review': False, 'automatic_selection': False}
