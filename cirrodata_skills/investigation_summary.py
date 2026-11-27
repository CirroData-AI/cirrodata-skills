"""One read-only view of verified text, caller interpretations and open gaps."""
import shlex
from pathlib import PurePosixPath

from .sql_problem_features import identifier_parts


def _selection_evidence(proposal, problem):
    fragment = proposal['fragment_request']['fragments'][0]
    stem = PurePosixPath(fragment['path']).stem
    terms = fragment['terms']
    if proposal.get('selection_basis') == 'source_checked_sql_callable':
        return -1, {
            'basis': 'source_checked_sql_callable', 'terms': terms,
            'reason': 'The inspected source contains the SQL callable declaration or its execution counterpart. '
                      'Compare responsibilities and look for counterevidence.',
        }
    direct = set(problem.get('direct_terms', ()))
    anchors = sorted({term for term in terms if term.lower() in direct})
    if anchors:
        named = any(f'_{term.lower()}_' in f'_{stem.lower()}_' for term in anchors)
        return (0 if named else 1), {
            'basis': 'named_target_and_anchor' if named else 'direct_anchor',
            'terms': anchors,
            'reason': 'The requested anchor matches an identifier from the problem. Check its actual behavior here.',
        }

    target = identifier_parts(' '.join([stem, *terms]))
    for operation in problem.get('operations', ()):
        symbols = target.intersection(operation.get('symbol_tokens', ()))
        context = target.intersection(operation.get('context_tokens', ())) - symbols
        if operation.get('description_focus_match') and symbols and context:
            return 1, {
                'basis': 'operation_and_context', 'terms': sorted(symbols | context),
                'operation': operation['id'],
                'reason': 'The target names both the operation and its context. Check whether this stage handles the reported behavior.',
            }

    return 2, {
        'basis': 'no_direct_problem_anchor', 'terms': [],
        'reason': 'Choose this target when you can name a specific observation that would distinguish the remaining explanations.',
    }


def summarize(status, feedback, guidance, *, workspace, run_id, source_path, source_sha256, latest=None):
    resume = status['fragment_resume']
    resolution = status.get('last_resolution') or {}
    rows = feedback.get('hypotheses', [])
    facts = list(feedback.get('read_facts', []))
    if latest is not None and not any(f['fragment_report_sha256'] == resume['parent_sha256'] for f in facts):
        facts.extend({'fragment_report_sha256': resume['parent_sha256'], 'length':len(f['text'].encode()),
            'requested_length':f['length'], **{k: f[k] for k in
            ('path', 'blob_id', 'offset', 'line_start', 'excerpt_sha256', 'symbols')}}
            for f in latest['fragments'])
    disposition = resolution.get('disposition')
    if status['pending']:
        state, reason = 'awaiting_action_resolution', 'Complete or terminate the pending action before selecting another.'
    elif disposition:
        state, reason = disposition + '_by_caller', resolution['terminate_reason']
    elif resume['status'] == 'budget_exhausted':
        state, reason = 'budget_exhausted', 'Preserve charged reads and existing evidence; do not reset this run.'
    elif any(r['counts']['supports'] and r['counts']['refutes'] for r in rows):
        state, reason = 'conflicting_caller_interpretations', 'Keep both interpretations and seek independent review.'
    elif any(r['counts']['supports'] for r in rows):
        state, reason = 'caller_support_requires_counterevidence', 'Caller support is not an approved root cause.'
    elif any(r['counts']['refutes'] for r in rows):
        state, reason = 'caller_refutation_requires_review', 'Caller refutation is not an automatic semantic rejection.'
    elif rows and any(r['events'] for r in rows):
        state, reason = 'insufficient_evidence', 'Completed reads have not resolved responsibility.'
    else:
        state, reason = 'not_investigated', 'Select a bounded generated question or stop with a specific reason.'
    gaps = []
    for row in feedback.get('written_helper_reviews', []):
        missing = row['body_evidence'].get('status') not in (
            'local_written_body_not_assertion_proof', 'inspected_written_body_not_assertion_proof')
        missing = missing and row.get('written_declaration_evidence', {}).get('status') != 'exact_read_declaration_body'
        gaps.append({'kind': 'helper_declaration_or_semantics_unresolved', 'path': row['path'],
            'fragment_report_sha256': row['fragment_report_sha256'], 'excerpt_sha256': row['excerpt_sha256'],
            'reason': ('exact_declaration_read_semantics_unresolved' if not missing
                else row['body_evidence'].get('status', 'unknown')),
            'stop_reason': ('No unique helper declaration in the verified excerpt; stop this direction until an exact target is supplied.'
                if missing else 'Written parameters and sinks do not verify receiver, overload, comparator or runtime coverage.'),
            'selected_proposal_id': row.get('selected_proposal_id'),
            'declaration_line': row['declaration_line'],
            'written_calls': row.get('written_declaration_evidence', {}).get('calls', []),
            'calls_truncated': row.get('written_declaration_evidence', {}).get('calls_truncated'),
            'control_branches_truncated': row.get('written_declaration_evidence', {}).get('control_branches_truncated'),
            'declaration_locator': row.get('declaration_locator', {}),
            'invocation_mapping_candidates': row.get('invocation_mapping_candidates', []),
            'call_line_coordinates': 'relative_to_excerpt_declaration_line',
            'runtime_value_flow_verified': False, 'required_test_authority': False})
    for row in feedback.get('written_dependency_reviews', []):
        gaps.append({'kind': 'dependency_reachability_unverified', 'path': row['path'],
            'fragment_report_sha256': row['fragment_report_sha256'], 'excerpt_sha256': row['excerpt_sha256'],
            'reason': 'Written declaration is not authorization, lifecycle or runtime dispatch proof.',
            'stop_reason': 'Frozen-input guards, actual caller and read/write keys require evidence before assigning responsibility.'})
    choices = []
    if not status['pending'] and not disposition and resume['status'] != 'budget_exhausted':
        ranked_choices = []
        for q in feedback.get('next_requests', []):
            command = ['cirrodata-skills', 'replay', 'investigation-proposal', '--workspace', str(workspace),
                '--run-id', run_id, '--source-report', str(source_path), '--source-sha256', source_sha256,
                '--proposal-id', q['id']]
            strength, evidence = _selection_evidence(q, feedback.get('problem_features', {}))
            ranked_choices.append((strength, {'proposal_id': q['id'], 'hypothesis_id': q['hypothesis_id'],
                'purpose': q['purpose'], 'fragment_request': q['fragment_request'],
                'selection_evidence': evidence,
                'requires_tree_binding':q.get('requires_tree_binding', False),
                'prepare_command': shlex.join(command), 'automatic_execution': False}))
        choices = [q for _, q in sorted(ranked_choices, key=lambda item: item[0])]
    for context in feedback.get('source_context', []):
        if context['inspection_status'] != 'inspected_lexically':
            matching=[q['proposal_id'] for q in choices
                      if q['fragment_request']['fragments'][0]['path']==context['path']]
            gaps.append({'kind':'initial_body_not_read','path':context['path'],
                'blob_id':context['blob_id'],'next_proposal_ids':matching,
                'reason':context['inspection_status'],
                'stop_reason':None if matching else 'No exact generated request remains; stop this direction pending a bounded source address.'})
    return {'schema_version': 'cirrodata.investigation-summary/v1', 'state': state, 'reason': reason,
        'source_binding':feedback['source_binding'],
        'source_report_sha256': source_sha256,
        'source_context': feedback.get('source_context', []),
        'read_facts': facts, 'fact_interpretation': 'hash_bound_text_not_runtime_or_semantic_truth',
        'caller_interpretations': rows, 'gaps': gaps, 'next_requests': choices,
        'stop_reason': reason if disposition or resume['status'] == 'budget_exhausted' or not choices else None,
        'cost': {k: resume[k] for k in ('completed_rounds', 'charged_read_bytes',
            'charged_cache_read_bytes', 'unreported_read_bytes', 'remaining_read_bytes')},
        'read_only': True, 'independent_review': False, 'root_cause_confirmed': False,
        'allowed_files': [], 'required_tests': [], 'automatic_mutation_authorized': False}
