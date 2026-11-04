"""Evidence-derived investigation directions, never root-cause or edit authority."""
from __future__ import annotations

import hashlib
import json


def _question(hypothesis, candidate, members, links):
    proposal = {'hypothesis_id': hypothesis['id'],
                'hypothesis_evidence_sha256': hypothesis['evidence_sha256'],
                'path': candidate['path'], 'blob_id': candidate['blob_id'],
                'fragment_request': candidate['request'], 'automatic_execution': False,
                'review_required': True,
                'purpose': ('Check whether this entry delegates, is unsupported, or owns the observed operation; '
                            'look for guards or fallback paths that refute ownership.' if not members else
                            'Check input-to-output responsibility in this body; seek guards, delegation, '
                            'or competing owners that would refute this hypothesis.'),
                'expected_observations': ['implementation_or_delegation', 'counterevidence_or_missing_context'],
                'interpretation': 'caller_assessment_required', 'root_cause_confirmed': False}
    related = next((edge for edge in links if candidate['path'] in
                    (edge['source_path'], edge['target_path'])), None)
    if related:
        side = 'source' if candidate['path'] == related['source_path'] else 'target'
        proposal['question_kind'] = 'compare_explicit_navigation_sides'
        proposal['distinguishing_relation'] = related
        proposal['purpose'] = (
            f"Inspect the {side} side of the explicit {related['kind']} anchor {related['source_anchor_key']} from "
            f"{related['source_symbol']} in {related['source_path']} to "
            f"{related['target_symbol']} in {related['target_path']}. "
            "Check delegation, overrides, guards and counterevidence before assigning responsibility; "
            "this bounded fragment alone does not establish both sides.")[:2000]
    proposal['id'] = hashlib.sha256(json.dumps(proposal, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return proposal


def schedule_hypotheses(files: list[dict], *, limit: int = 8,
                        navigation: list[dict] | None = None,
                        source_requests: list[dict] | None = None,
                        relations: list[dict] | None = None) -> dict:
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError('hypothesis budget must be 1..8')
    groups = {}
    for item in files:
        if item['kind'] != 'source' or not item['symbol_evidence']:
            continue
        group = item['path'].rpartition('/')[0] or '.'
        groups.setdefault(group, []).append(item)
    navigation = navigation or []
    requests = {item['path']:item for item in (source_requests or [])}
    for item in navigation:
        group = item['path'].rpartition('/')[0] or '.'
        groups.setdefault(group, [])
        requests.setdefault(item['path'], item)
    from .investigation_relations import comparison_links
    relation_review = comparison_links(relations or [])
    hypotheses, proposals, secondary = [], [], []
    for group, members in groups.items():
        evidence = [{'path': item['path'], 'blob_id': item['blob_id'],
                     'symbols': item['symbol_evidence']} for item in members]
        deferred = [item for item in navigation if (item['path'].rpartition('/')[0] or '.') == group]
        evidence.extend({'path':item['path'],'blob_id':item['blob_id'],'symbols':[],
                         'anchor_line':item['anchor_line'],'evidence_kind':'indexed_anchor_body_not_read'}
                        for item in deferred)
        fingerprint = hashlib.sha256(json.dumps(evidence, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        hypothesis = {
            'id': hashlib.sha256(group.encode()).hexdigest()[:16],
            'group': group, 'group_basis': 'lexical_path_parent' if members else 'indexed_anchor_not_body',
            'status': 'unconfirmed', 'evidence': evidence,
            'evidence_sha256': fingerprint,
            'counterevidence_status': 'not_checked',
            'next_action': 'inspect_responsibility_and_seek_counterevidence',
            'editable': False,
            'review_tasks': ['verify_implementation_responsibility', 'seek_competing_owner',
                             'check_input_to_output_path', 'identify_missing_evidence'],
        }
        links = [edge for edge in relation_review['edges'] if hypothesis['id'] in
                 (edge['source_group_id'],edge['target_group_id'])]
        if links:
            hypothesis['navigation_comparisons'] = links
            hypothesis['review_tasks'].append('compare_explicit_source_and_target_responsibilities')
        hypotheses.append(hypothesis)
        candidates = [requests[item['path']] for item in members if item['path'] in requests] or deferred
        if candidates and len(hypotheses) <= limit:
            related_paths = {edge[key] for edge in links for key in ('source_path','target_path')}
            candidate = next((c for c in candidates if c['path'] in related_paths), candidates[0])
            primary = _question(hypothesis, candidate, members, links)
            proposals.append(primary)
            # Keep one question per direction first. A same-directory relation must
            # not collapse its other file into an already-inspected directory proxy.
            relation = primary.get('distinguishing_relation')
            if relation:
                other = next((c for c in candidates + deferred if c['path'] != candidate['path']
                              and c['path'] in (relation['source_path'], relation['target_path'])), None)
                if other:
                    secondary.append(_question(hypothesis, other, members, [relation]))
    proposals.extend(secondary[:8 - len(proposals)])
    return {'strategy': 'evidence_and_navigation/v2' if navigation or source_requests else 'evidence_package_order/v1',
            'hypotheses': hypotheses[:limit],
            'deferred_hypothesis_ids': [item['id'] for item in hypotheses[limit:]],
            'query_proposals':proposals,
            'cross_group_relations': ('lexical_links_pending_semantic_review' if any(
                e['source_group_id']!=e['target_group_id'] for e in relation_review['edges']) else 'not_evaluated'),
            'relation_review':relation_review, 'automatic_selection': False}
