"""Helper declaration facts from verified action fragments, never coverage."""
import hashlib

from .helper_call_evidence import inspected_helper_body
from .fragment_requests import LINE_VERSION, MATCH_VERSION
import json


def reviewed_helper_fragments(questions, rows, reports):
    """Reuse only matching completed reads. No source/index IO or new question.

    Positional mappings are conditional on this declaration being the real
    receiver/overload. Branches, assignment aliases and comparator calls are
    written evidence only; not verified flow or required-test authorization.
    """
    events = {row['hypothesis_id']: row['events'] for row in rows}
    output, seen = [], set()
    for question in questions:
        dependency = question.get('written_dependency', {})
        invocations = dependency.get('helper_invocations', [])
        request = question['fragment_request']
        if not invocations or request.get('schema_version') not in (LINE_VERSION, MATCH_VERSION):
            continue
        wanted = request['fragments'][0]
        for event in events.get(question['hypothesis_id'], []):
            report = reports.get(event.get('fragment_report_sha256'))
            if not report:
                continue
            match_mode = request.get('schema_version') == MATCH_VERSION
            if match_mode and report.get('request_sha256') != hashlib.sha256(
                    (json.dumps(request, indent=2) + '\n').encode()).hexdigest():
                continue
            for fragment in report['fragments']:
                if (fragment['path'] != question['path'] or fragment['blob_id'] != question['blob_id']
                        or (not match_mode and fragment.get('line_start') != wanted['line_start'])
                        or fragment['length'] != wanted['length'] or fragment['terms'] != wanted['terms']):
                    continue
                # Reconstructed parent IDs change after each action. Deduplicate
                # identical observed reads/mappings, keeping historical selected IDs.
                key = (event['fragment_report_sha256'], fragment['excerpt_sha256'],
                       json.dumps(request, sort_keys=True), json.dumps(invocations, sort_keys=True))
                if key in seen:
                    continue
                seen.add(key)
                if hashlib.sha256(fragment['text'].encode()).hexdigest() != fragment['excerpt_sha256']:
                    raise ValueError('helper excerpt hash drift')
                symbol = wanted['match_term'] if match_mode else wanted['anchor_symbol']
                locator = fragment.get('locator', {})
                if wanted.get('match_kind') == 'groovy_declaration' and (
                        locator.get('kind') != 'groovy_declaration'
                        or locator.get('header_line') != fragment['line_start']
                        or type(locator.get('symbol_line')) is not int
                        or not fragment['line_start'] <= locator['symbol_line']
                        <= fragment['line_start'] + fragment['text'].count('\n')):
                    raise ValueError('declaration locator metadata differs from exact excerpt')
                symbol_line = (locator['symbol_line'] - fragment['line_start'] + 1
                               if wanted.get('match_kind') == 'groovy_declaration' else 1)
                body = inspected_helper_body(fragment['text'], symbol, symbol_line)
                from .groovy_body_navigation import declaration_facts
                declaration = declaration_facts(fragment['text'], symbol, symbol_line)
                params = body.get('parameters')
                if params is None and declaration.get('formal_parameters') is not None:
                    params = [p['name'] for p in declaration['formal_parameters']]
                mappings = []
                for call in invocations[:8]:
                    index = call.get('query_argument_index')
                    count = call.get('written_argument_count')
                    mapped = (params is not None and type(count) is int and count == len(params)
                              and type(index) is int and 0 <= index < len(params))
                    parameter = params[index] if mapped else None
                    sinks = [sink for sink in body.get('calls', [])
                             if parameter is not None and parameter in sink['argument_parameters']]
                    mappings.append({'source_call': call, 'candidate_parameter': parameter,
                        'written_parameter_sinks': sinks,
                        'written_call_argument_uses': [c for c in declaration.get('calls', [])
                            if parameter is not None and parameter in c['argument_identifiers']],
                        'status': 'conditional_written_position_not_receiver_binding' if mapped else 'unresolved',
                        'runtime_value_flow_verified': False})
                checks = ['verify_receiver_and_overload_before_using_positional_mapping']
                if locator.get('declaration_count', locator.get('candidate_count', 0)) > 1:
                    checks.append('review_other_written_declarations_not_resolved_overloads')
                if body.get('branches'):
                    checks.append('determine_which_written_branch_executes_for_the_frozen_input')
                if body.get('written_result_uses'):
                    checks.append('check_assignment_scope_reassignment_and_actual_comparator_implementation')
                if any('.' in c['written_name'] for c in declaration.get('calls', [])):
                    checks.append('inspect_written_callee_implementation_before_claiming_execution_or_comparison')
                if any(c['symbol'].startswith(('qt_', 'order_qt_')) for c in body.get('calls', [])):
                    checks.append('check_dynamic_tag_and_golden_block_do_not_infer_static_binding')
                if not body.get('calls'):
                    checks.append('written_callees_not_known_test_sinks_inspect_semantics'
                        if declaration.get('status') == 'exact_read_declaration_body'
                        else 'body_missing_or_no_known_sink_inspect_delegation_not_test_coverage')
                output.append({'question_id': event.get('selected_proposal_id'),
                    'selected_proposal_id': event.get('selected_proposal_id'),
                    'review_question_id': question['id'],
                    'selection_identity': 'historical_generated_proposal' if event.get('selected_proposal_id') else 'manual_or_legacy_no_generated_identity',
                    'action_sequence': event['sequence'],
                    'fragment_report_sha256': event['fragment_report_sha256'],
                    'path': fragment['path'], 'blob_id': fragment['blob_id'],
                    'excerpt_sha256': fragment['excerpt_sha256'], 'declaration_line': fragment['line_start'],
                    'declaration_locator': locator,
                    'body_line_coordinates': 'relative_to_excerpt_declaration_line',
                    'body_evidence': body, 'invocation_mapping_candidates': mappings,
                    'written_declaration_evidence': declaration,
                    'discriminating_checks': checks, 'receiver_binding': 'not_verified',
                    'assertion_semantics': 'not_verified', 'golden_binding': False,
                    'required_test_authority': False, 'automatic_execution': False})
                if len(output) == 8:
                    return output
    return output
