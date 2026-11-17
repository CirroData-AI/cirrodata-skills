"""Deferred test reads and helper continuations on the existing fragment ledger."""
import hashlib
import json
import re

from .fragment_requests import MATCH_VERSION
from .test_helper_clues import literal_helper_queries


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def request(path, blob, term):
    return {'schema_version': MATCH_VERSION, 'fragments': [{'path': path, 'blob_id': blob,
        'match_term': term, 'occurrence': 1, 'length': 16384, 'terms': [term]}]}


def deferred_test_requests(paths, matched, calls, tree_blob, *, budget):
    """Use already discovered paths/terms and exact tree metadata; no body IO."""
    if type(budget) is not int or not 0 <= budget <= 8:
        raise ValueError('deferred test metadata budget must be 0..8')
    names = {name.lower() for name in calls if name.isidentifier() and len(name) <= 80}
    rows, lookups = [], 0
    eligible = [(p, sorted(names & {t.lower() for t in matched.get(p, [])}))
                for p in sorted(set(paths)) if p.endswith('.groovy')]
    eligible = [(p, terms) for p, terms in eligible if terms]
    for path, terms in eligible[:budget]:
        lookups += 1
        blob = tree_blob(path)
        if blob:
            rows.append({'path': path, 'blob_id': blob, 'anchor_line': 1,
                'evidence_kind': 'deferred_test_text_not_read',
                'deferred_test': {'matched_call': terms[0], 'body_inspected': False,
                    'locator_basis': 'text_occurrence_including_sql_strings_not_code_anchor'},
                'request': request(path, blob, terms[0])})
    return rows, {'metadata_tree_lookups': lookups, 'metadata_tree_lookup_limit': budget,
        'body_bytes_read': 0, 'candidates_truncated': len(eligible) > budget,
        'required_test_authority': False, 'automatic_execution': False}


def test_fragment_followups(schedule, rows, reports, *, source_sha256,
                            action_parent_sha256, fragment_parent_sha256, catalog=None, selections=()):
    """Only completed, request-bound reads; never inspect full blobs or caches.

    A same-file helper name is a new explicit question, not receiver binding.
    Reconstruct the question from its observed invocation so a later verified
    helper read can be reviewed without mutating the frozen source schedule.
    """
    events = {r['hypothesis_id']: r['events'] for r in rows}
    reviews, questions, helper_questions, seen = [], [], [], set()
    for original in schedule.get('query_proposals', []):
        if not original.get('deferred_test'):
            continue
        wanted = original['fragment_request']['fragments'][0]
        expected = hashlib.sha256((json.dumps(original['fragment_request'], indent=2) + '\n').encode()).hexdigest()
        for event in events.get(original['hypothesis_id'], []):
            report = reports.get(event.get('fragment_report_sha256'))
            if not report or report.get('request_sha256') != expected:
                continue
            for fragment in report['fragments']:
                if (fragment['path'] != original['path'] or fragment['blob_id'] != original['blob_id']
                        or fragment['length'] != wanted['length'] or fragment['terms'] != wanted['terms']):
                    continue
                if hashlib.sha256(fragment['text'].encode()).hexdigest() != fragment['excerpt_sha256']:
                    raise ValueError('test excerpt hash drift')
                key = (original['id'], fragment['excerpt_sha256'])
                if key in seen:
                    continue
                seen.add(key)
                term = original['deferred_test']['matched_call']
                clues = literal_helper_queries(fragment['text'], lambda sql:
                    bool(re.search(r'\b' + re.escape(term) + r'\s*\(', sql, re.I)))
                reviews.append({'question_id': original['id'], 'fragment_report_sha256': event['fragment_report_sha256'],
                    'path': fragment['path'], 'blob_id': fragment['blob_id'], 'offset': fragment['offset'],
                    'excerpt_sha256': fragment['excerpt_sha256'], 'helper_queries': clues,
                    'line_coordinates': 'relative_to_excerpt', 'assertion_semantics': 'not_verified',
                    'defect_coverage': 'unreviewed', 'required_test_authority': False})
                by_helper = {}
                for clue in clues['candidates']:
                    by_helper.setdefault(clue['helper'], []).append({**{k: clue[k] for k in
                        ('query_sha256', 'written_argument_count', 'query_argument_index', 'receiver', 'invocation_form')
                        if k in clue}, 'line': fragment['line_start'] + clue['line'] - 1})
                for helper, invocations in sorted(by_helper.items())[:2]:
                    from .helper_continuations import helper_candidates, declaration_question, filename_targets
                    from .helper_tree_binding import resolve_from_history
                    binding = {'source_report_sha256': source_sha256,
                        'action_parent_sha256': action_parent_sha256,
                        'fragment_parent_sha256': fragment_parent_sha256}
                    targets = helper_candidates(catalog or {}, helper, fragment['path'], invocations)
                    if not targets:
                        receivers = {r.get('receiver') for r in invocations}
                        if len(receivers) == 1:
                            targets = [{**r, 'symbol':helper} for r in
                                       filename_targets(catalog or {}, next(iter(receivers)))]
                    if targets:
                        for target in targets[:4]:
                            q = declaration_question(original, target, invocations,
                                source_path=fragment['path'], source_blob=fragment['blob_id'],
                                event=event, fragment=fragment, binding=binding)
                            helper_questions.append(q)
                            helper_sha = hashlib.sha256((json.dumps(q['fragment_request'], indent=2) + '\n').encode()).hexdigest()
                            completed = resolve_from_history(q, selections) is not q or any(
                                reports.get(e.get('fragment_report_sha256'), {}).get('request_sha256') == helper_sha
                                for e in events.get(original['hypothesis_id'], []))
                            if not completed and len(questions) < 4:
                                questions.append(q)
                        continue
                    q = {k: v for k, v in original.items() if k not in ('id', 'deferred_test')}
                    q.update(question_kind='inspect_fragment_test_helper',
                        continuation_of=original['id'],
                        continuation_binding={'source_report_sha256': source_sha256,
                            'action_parent_sha256': action_parent_sha256,
                            'fragment_parent_sha256': fragment_parent_sha256},
                        discriminating_evidence={'fragment_report_sha256': event['fragment_report_sha256'],
                            'excerpt_sha256': fragment['excerpt_sha256'], 'offset': fragment['offset']},
                        written_dependency={'source_path': fragment['path'], 'source_blob_id': fragment['blob_id'],
                            'source_member': helper, 'target_symbol': helper,
                            'binding': 'same_file_written_helper_name_not_receiver_or_overload_binding',
                            'helper_invocations': invocations[:8]},
                        fragment_request=request(fragment['path'], fragment['blob_id'], helper),
                        purpose=(f"Already-read test text passes matching literal SQL to {helper}. "
                            "Inspect its first same-file written occurrence and seek its declaration, SQL execution, "
                            "comparator and branches. A call, missing/truncated body or another overload is not "
                            "assertion coverage; retain the gap and do not authorize required tests."))
                    q['id'] = digest(q)
                    helper_questions.append(q)
                    helper_sha = hashlib.sha256((json.dumps(q['fragment_request'], indent=2) + '\n').encode()).hexdigest()
                    completed = any(reports.get(e.get('fragment_report_sha256'), {}).get('request_sha256') == helper_sha
                                    for e in events.get(original['hypothesis_id'], []))
                    if not completed and len(questions) < 4:
                        questions.append(q)
    return reviews[:8], questions, helper_questions[:8]
