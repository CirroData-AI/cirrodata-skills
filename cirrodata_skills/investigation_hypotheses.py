"""Evidence-derived investigation directions, never root-cause or edit authority."""
from __future__ import annotations

import hashlib
import json


def schedule_hypotheses(files: list[dict], *, limit: int = 8) -> dict:
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError('hypothesis budget must be 1..8')
    groups = {}
    for item in files:
        if item['kind'] != 'source' or not item['symbol_evidence']:
            continue
        group = item['path'].rpartition('/')[0] or '.'
        groups.setdefault(group, []).append(item)
    hypotheses = []
    for group, members in groups.items():
        evidence = [{'path': item['path'], 'blob_id': item['blob_id'],
                     'symbols': item['symbol_evidence']} for item in members]
        fingerprint = hashlib.sha256(json.dumps(evidence, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        hypotheses.append({
            'id': hashlib.sha256(group.encode()).hexdigest()[:16],
            'group': group, 'group_basis': 'lexical_path_parent',
            'status': 'unconfirmed', 'evidence': evidence,
            'evidence_sha256': fingerprint,
            'counterevidence_status': 'not_checked',
            'next_action': 'inspect_responsibility_and_seek_counterevidence',
            'editable': False,
            'review_tasks': ['verify_implementation_responsibility', 'seek_competing_owner',
                             'check_input_to_output_path', 'identify_missing_evidence'],
        })
    return {'strategy': 'evidence_package_order/v1', 'hypotheses': hypotheses[:limit],
            'deferred_hypothesis_ids': [item['id'] for item in hypotheses[limit:]],
            'cross_group_relations': 'not_evaluated', 'automatic_selection': False}
