"""Evidence-derived investigation directions, never root-cause or edit authority."""
from __future__ import annotations

import hashlib
import json


def _relation_side(candidate, edge):
    if candidate.get('request', {}).get('schema_version') in (
            'cirrodata.fragment-request/v2', 'cirrodata.fragment-request/v3'):
        return None  # Not an exact byte-offset relation anchor.
    for side in ('source', 'target'):
        if (candidate['path'] != edge[side + '_path']
                or candidate['blob_id'] != edge[side + '_blob_id']):
            continue
        if 'anchor_symbol' in candidate:
            if (candidate['anchor_symbol'] != edge[side + '_symbol']
                    or candidate['anchor_line'] != edge[side + '_line']
                    or (side + '_byte_offset' in edge
                        and candidate['anchor_byte_offset'] != edge[side + '_byte_offset'])):
                continue
        return side
    return None


def _question(hypothesis, candidate, members, links, *, preferred_source=False):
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
    if candidate.get('written_dependency'):
        dependency = candidate['written_dependency']
        proposal.update(question_kind='inspect_written_dependency_target',
            written_dependency=dependency,
            purpose=(f"Already-read {dependency['source_member']} in {dependency['source_path']} "
                     f"writes a reference to {dependency['target_symbol']}. Inspect its exact declared "
                     "type and the conditions selecting this implementation. Seek alternate paths, "
                     f"overloads and counterevidence. Initial target read status: {dependency.get('target_initial_read_status', 'not_read')}; "
                     "the target member is not semantically verified and this is not a necessary-file approval."),
            expected_observations=['exact_target_declaration', 'delegation_or_implementation',
                                   'selection_conditions_and_counterevidence'])
    if candidate.get('indexed_operation'):
        indexed = candidate['indexed_operation']
        proposal.update(question_kind='inspect_deferred_operation_declaration', indexed_operation=indexed,
            purpose=(f"The bound index names {indexed['symbol']} for operation {indexed['operation_id']} "
                     f"with type co-occurrence {', '.join(indexed['type_references'])}. "
                     "The body is deferred, not verified. Read the exact line/blob, check source/target type "
                     "and representation handling, and seek a different implementation or a condition that rules this direction out."),
            expected_observations=['exact_declared_symbol', 'source_and_target_type_contract',
                                   'representation_and_delegation_counterevidence'])
    if candidate.get('deferred_test'):
        proposal.update(question_kind='inspect_deferred_test_candidate', deferred_test=candidate['deferred_test'],
            purpose='Inspect the deferred test at its first matching text occurrence, including literal SQL. '
                    'Check the actual invocation, helper and assertion; a lexical match does not prove coverage. '
                    'Keep missing declarations, overloads and truncated bodies explicit.',
            expected_observations=['literal_query_or_call', 'helper_or_assertion', 'missing_context_or_counterevidence'])
    related = next((edge for edge in links if _relation_side(candidate, edge)), None)
    if related:
        from .investigation_relations import duty_checks
        side = _relation_side(candidate, related)
        proposal['question_kind'] = 'compare_explicit_navigation_sides'
        proposal['relation_side'] = side
        proposal['distinguishing_relation'] = related
        from .relation_distinctions import comparison_axes
        proposal['responsibility_comparison'] = comparison_axes(related)
        proposal['purpose'] = (
            f"Inspect the {side} side of the explicit {related['kind']} anchor {related['source_anchor_key']} from "
            f"{related['source_symbol']} in {related['source_path']} to "
            f"{related['target_symbol']} in {related['target_path']}. "
            "Check " + ', '.join(duty_checks(related['kind'])) + "; "
            "check delegation, overrides, guards and counterevidence before assigning responsibility; "
            "this bounded fragment alone does not establish both sides.")[:2000]
        proposal['expected_observations'] = duty_checks(related['kind'])
    if preferred_source:
        proposal['selection_basis'] = 'source_checked_sql_callable'
    if branch := candidate.get('native_branch'):
        proposal['native_branch'] = branch
        proposal['purpose'] = (
            f"Inspect the written {branch['arm']} branch for argument {branch['argument_index'] + 1} "
            f"({branch['literal']}) at guard {branch['guard']} on line {branch['guard_line']}. "
            'Check how the branch handles the reported input and compare the FE method.'
        )
    proposal['id'] = hashlib.sha256(json.dumps(proposal, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return proposal


def schedule_hypotheses(files: list[dict], *, limit: int = 8,
                        navigation: list[dict] | None = None,
                        source_requests: list[dict] | None = None,
                        written_dependencies: list[dict] | None = None,
                        indexed_operations: list[dict] | None = None,
                        deferred_tests: list[dict] | None = None,
                        relations: list[dict] | None = None,
                        preferred_paths: list[str] | None = None) -> dict:
    if type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError('hypothesis budget must be 1..8')
    groups = {}
    for item in files:
        if item['kind'] != 'source' or not item['symbol_evidence']:
            continue
        group = item['path'].rpartition('/')[0] or '.'
        groups.setdefault(group, []).append(item)
    # A dependency actually found in a read body can seed a more specific
    # question than a whole-directory text hit. Neither is a semantic verdict.
    written_dependencies = written_dependencies or []
    indexed_operations = indexed_operations or []
    targeted = written_dependencies + indexed_operations + (deferred_tests or [])
    navigation = targeted + (navigation or [])
    for item in targeted:
        groups.setdefault(item['path'].rpartition('/')[0] or '.', [])
    if targeted:
        priority = list(dict.fromkeys(item['path'].rpartition('/')[0] or '.' for item in targeted))
        groups = {**{key: groups[key] for key in priority}, **groups}
    requests = {}
    for item in source_requests or []:
        requests.setdefault(item['path'], []).append(item)
    for item in navigation:
        group = item['path'].rpartition('/')[0] or '.'
        groups.setdefault(group, [])
        requests.setdefault(item['path'], []).append(item)
    preferred = {path: index for index, path in enumerate(preferred_paths or []) if path in requests}
    for path in reversed(preferred):
        group = path.rpartition('/')[0] or '.'
        if group in groups:
            groups = {group: groups[group], **groups}
    from .investigation_relations import comparison_links
    relation_review = comparison_links(relations or [])
    hypotheses, proposals, secondary = [], [], []
    for group, members in groups.items():
        evidence = [{'path': item['path'], 'blob_id': item['blob_id'],
                     'symbols': item['symbol_evidence']} for item in members]
        deferred = [item for item in navigation if (item['path'].rpartition('/')[0] or '.') == group]
        evidence.extend({'path':item['path'],'blob_id':item['blob_id'],'symbols':[],
                         'anchor_line':item['anchor_line'],
                         'evidence_kind':item.get('evidence_kind', 'indexed_anchor_body_not_read')}
                        for item in deferred)
        fingerprint = hashlib.sha256(json.dumps(evidence, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        hypothesis = {
            'id': hashlib.sha256(group.encode()).hexdigest()[:16],
            'group': group, 'group_basis': ('lexical_path_parent' if members else
                'written_target_member_binding_unreviewed' if any(
                    item.get('evidence_kind') == 'written_dependency_target_member_not_reviewed' for item in deferred)
                else 'indexed_anchor_not_body'),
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
        written = [r for r in deferred if r.get('written_dependency') or r.get('indexed_operation') or r.get('deferred_test')]
        candidates = written or [request for item in members for request in requests.get(item['path'], [])] or deferred
        member_paths = {item['path'] for item in members}
        preferred_request = next((requests[path][0] for path in preferred if path in member_paths), None)
        if (candidates or preferred_request) and len(hypotheses) <= limit:
            candidate = preferred_request or next((c for c in candidates
                if any(_relation_side(c, edge) for edge in links)), candidates[0])
            primary = _question(hypothesis, candidate, members, links,
                                preferred_source=preferred_request is not None)
            proposals.append(primary)
            if written:
                secondary.extend(_question(hypothesis, other, members, []) for other in written
                                 if other['request'] != candidate['request'])
            # Keep one question per direction first. Neither a directory nor a
            # file is a substitute for inspecting a distinct explicit anchor.
            relation = primary.get('distinguishing_relation')
            if relation:
                other = next((c for c in candidates + deferred if _relation_side(c, relation)
                              and _relation_side(c, relation) != primary['relation_side']
                              and c['request'] != candidate['request']), None)
                if other:
                    secondary.append(_question(hypothesis, other, members, [relation]))
    candidates = proposals + secondary
    # Explicit dependencies discovered in a read body get their own bounded
    # target checks instead of disappearing behind directory-only questions.
    def priority(question):
        if question['path'] in preferred:
            return (0, preferred[question['path']])
        kind_priority = {'inspect_written_dependency_target': 0, 'inspect_deferred_operation_declaration': 1}
        return (1, kind_priority.get(question.get('question_kind'), 2))
    candidates.sort(key=priority)
    proposals = candidates[:8]
    return {'strategy': 'evidence_and_navigation/v2' if navigation or source_requests else 'evidence_package_order/v1',
            'hypotheses': hypotheses[:limit],
            'deferred_hypothesis_ids': [item['id'] for item in hypotheses[limit:]],
            'query_proposals':proposals,
            'question_candidates_truncated': len(candidates) > 8,
            'cross_group_relations': ('lexical_links_pending_semantic_review' if any(
                e['source_group_id']!=e['target_group_id'] for e in relation_review['edges']) else 'not_evaluated'),
            'relation_review':relation_review, 'automatic_selection': False}
