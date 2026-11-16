"""Written Java duties from verified completed reads; never role approval."""
import hashlib

from .fragment_requests import LINE_VERSION
from .groovy_body_navigation import declaration_facts


def reviewed_dependency_fragments(questions, rows, reports):
    events = {row['hypothesis_id']: row['events'] for row in rows}
    result, seen = [], set()
    for question in questions:
        request = question['fragment_request']
        dependency = question.get('written_dependency', {})
        if (not question['path'].endswith('.java') or not dependency
                or request.get('schema_version') != LINE_VERSION):
            continue
        wanted = request['fragments'][0]
        for event in events.get(question['hypothesis_id'], []):
            report = reports.get(event.get('fragment_report_sha256'))
            if not report:
                continue
            for fragment in report['fragments']:
                if any(fragment.get(k) != v for k, v in {
                        'path': question['path'], 'blob_id': question['blob_id'],
                        'line_start': wanted['line_start'], 'length': wanted['length'],
                        'terms': wanted['terms']}.items()):
                    continue
                key = (question['id'], event['fragment_report_sha256'])
                if key in seen:
                    continue
                seen.add(key)
                if hashlib.sha256(fragment['text'].encode()).hexdigest() != fragment['excerpt_sha256']:
                    raise ValueError('dependency excerpt hash drift')
                body = declaration_facts(fragment['text'], wanted['anchor_symbol'], 1, language='.java')
                state = dependency.get('state_relation_evidence', {})
                expected = state.get('target_access', {}).get('body_sha256')
                match = (body.get('status') == 'exact_read_declaration_body'
                         and isinstance(expected, str) and expected == body.get('body_sha256'))
                checks = ['verify_written_receiver_and_actual_caller_before_assigning_responsibility']
                questions = [{'kind': 'guard_input_countercheck',
                    'condition_line': region['condition_line'],
                    'condition_sha256': region['condition_sha256'],
                    'identifiers': region['condition_identifiers'], 'arm': region['arm'],
                    'question': 'Determine frozen-input values and whether this written arm is reached; inspect early-return and alternate paths.',
                    'runtime_answer': 'unknown'} for region in body.get('written_branch_regions', [])[:4]]
                if body.get('written_branch_regions') or body.get('written_branch_gaps'):
                    checks.append('determine_guard_inputs_and_early_return_paths_for_the_frozen_reproduction')
                if state:
                    checks.extend(['compare_source_read_and_target_write_keys_not_just_the_declared_field',
                        'verify_callers_and_authorization_before_promoting_a_lifecycle_companion'])
                    access = state.get('source_access', {})
                    target = state.get('target_access', {})
                    call_line = target.get('call_line')
                    relative_line = (call_line - wanted['line_start'] + 1
                                     if type(call_line) is int else None)
                    call_candidates = [c for c in body.get('calls', [])
                        if c['written_name'].removeprefix('this.') == target.get('field', '') + '.' + target.get('member', '')
                        and c['line'] == relative_line]
                    written_call = call_candidates[0] if match and len(call_candidates) == 1 else None
                    questions.append({'kind': 'state_key_and_guard_countercheck',
                        'source_method': access.get('method'), 'source_member': access.get('member'),
                        'target_method': target.get('method'), 'target_member': target.get('member'),
                        'field': target.get('field'), 'target_written_call': written_call,
                        'question': 'Compare actual read/write key provenance and guard inputs; shared field alone does not prove the same object lifecycle or authorization.',
                        'runtime_answer': 'unknown'})
                result.append({'question_id': event.get('selected_proposal_id'),
                    'selected_proposal_id':event.get('selected_proposal_id'), 'review_question_id':question['id'],
                    'fragment_report_sha256': event['fragment_report_sha256'],
                    'action_sequence': event['sequence'], 'path': fragment['path'], 'blob_id': fragment['blob_id'],
                    'excerpt_sha256': fragment['excerpt_sha256'], 'declaration_line': wanted['line_start'],
                    'body_coordinates': 'relative_to_excerpt_declaration_line', 'written_method_evidence': body,
                    'state_target_body_sha256': expected, 'state_target_body_matches_written_edge': match,
                    'source_target_keys_verified': False, 'authorization_reachability_verified': False,
                    'runtime_dispatch_verified': False, 'necessary_companion': False,
                    'discriminating_checks': checks, 'required_test_authority': False,
                    'evidence_driven_questions': questions[:5],
                    'automatic_execution': False})
                if len(result) == 8:
                    return result
    return result
