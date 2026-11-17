"""Bound declaration navigation from completed test/helper reads; no IO or authority."""
import hashlib
import json
from pathlib import PurePosixPath

from .fragment_requests import LINE_VERSION
from .helper_call_evidence import written_parameters


def declaration_catalog(declarations, bound_files):
    """Reuse the already loaded index and exact blobs already bound this pass.

    No new tree lookup, source read or first-pass candidate. Truncation is an
    explicit navigation gap, never a claim that other declarations do not exist.
    """
    blobs = {r['path']: r['blob_id'] for r in bound_files if r['path'].endswith('.groovy')}
    candidates = sorted({(r['path'], r['line'], name, r.get('signature', ''))
        for name, rows in declarations.items() for r in rows
        if r['path'] in blobs and name.isidentifier() and len(name) <= 80
        and type(r.get('line')) is int and r['line'] > 0})
    rows, size = [], 0
    for path, line, name, signature in candidates:
        item = dict(path=path, blob_id=blobs[path], line=line, symbol=name, signature=signature[:300])
        cost = len(json.dumps(item, ensure_ascii=False).encode())
        if len(rows) >= 512 or size + cost > 262144:
            break
        rows.append(item); size += cost
    return dict(declarations=rows, truncated=len(rows) < len(candidates), retained_bytes=size,
        max_declarations=512, max_bytes=262144, source_bytes_read=0, metadata_tree_lookups=0,
        scope='already_tree_bound_groovy_paths_only_not_receiver_resolution',
        required_test_authority=False)


def helper_candidates(catalog, name, source_path, invocations):
    rows = [r for r in catalog.get('declarations', []) if r['symbol'] == name
            and PurePosixPath(r['path']).suffix == PurePosixPath(source_path).suffix]
    counts = {r.get('written_argument_count') for r in invocations}
    retained = []
    for row in rows:
        params = written_parameters(row['signature'])
        if params is None or None in counts or len(params) in counts:
            retained.append(row)
    return retained


def declaration_question(original, target, invocations, *, source_path, source_blob,
                         event, fragment, binding, kind='inspect_fragment_test_helper'):
    q = {k: v for k, v in original.items() if k not in
         ('id', 'deferred_test', 'written_dependency', 'continuation_binding', 'discriminating_evidence')}
    name = target['symbol']
    anchor = original.get('continuation_anchor', {'path': original['path'], 'blob_id': original['blob_id']})
    q.update(path=target['path'], blob_id=target['blob_id'], anchor_line=target['line'],
        question_kind=kind, continuation_of=original['id'], continuation_anchor=anchor,
        continuation_binding=binding,
        discriminating_evidence=dict(fragment_report_sha256=event['fragment_report_sha256'],
            excerpt_sha256=fragment['excerpt_sha256'], offset=fragment['offset']),
        written_dependency=dict(source_path=source_path, source_blob_id=source_blob,
            source_member=name, target_symbol=name, helper_invocations=invocations[:8],
            binding='indexed_declaration_and_observed_call_not_receiver_or_overload_resolution',
            necessary_companion=False),
        fragment_request=dict(schema_version=LINE_VERSION, fragments=[dict(path=target['path'],
            blob_id=target['blob_id'], line_start=target['line'], anchor_symbol=name,
            length=8192, terms=[name])]),
        purpose=f'Inspect indexed declaration {name} for the already-read SQL/helper call. '
            'Check positional arguments, execution, comparator and branches. Receiver, overload, '
            'runtime flow and defect coverage remain unverified; this does not authorize required tests.')
    q['id'] = hashlib.sha256(json.dumps(q, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return q


def helper_delegations(questions, reviews, reports, catalog, binding):
    """One observed argument delegation at a time, capped with existing continuations."""
    output = []
    for review in reviews:
        original = next((q for q in questions if q['id'] == review['review_question_id']), None)
        if original is None:
            continue
        # Only an exact complete body with a conditional SQL formal mapping.
        params = {m['candidate_parameter'] for m in review['invocation_mapping_candidates']
                  if m.get('candidate_parameter') is not None}
        facts = review['written_declaration_evidence']
        if not params or facts.get('status') != 'exact_read_declaration_body':
            continue
        fragment = next(f for f in reports[review['fragment_report_sha256']]['fragments']
                        if f['excerpt_sha256'] == review['excerpt_sha256'])
        for call in facts['calls']:
            if call['symbol'] == original['written_dependency']['target_symbol']:
                continue  # Do not manufacture unbounded recursion questions.
            positions = [i for i, value in enumerate(call['argument_identifiers']) if value in params]
            if not positions:
                continue
            invocations = [dict(line=review['declaration_line'] + call['line'] - 1,
                query_argument_index=i, written_argument_count=call['argument_count'],
                argument_sha256=call['argument_sha256'][i], written_name=call['written_name'],
                written_branch_context=call['written_branch_context'],
                binding='conditional_formal_argument_delegation_not_runtime_flow') for i in positions]
            targets = helper_candidates(catalog, call['symbol'], review['path'], invocations)
            # An explicit receiver is not evidence for another file's class.
            # Preserve such a call as a body fact; do not guess its implementation.
            if '.' in call['written_name']:
                targets = [t for t in targets if t['path'] == review['path']]
            for target in targets[:4]:
                if target['path'] == review['path'] and target['line'] == review['declaration_line']:
                    continue
                output.append(declaration_question(original, target, invocations,
                    source_path=review['path'], source_blob=review['blob_id'],
                    event=review, fragment=fragment, binding=binding,
                    kind='inspect_fragment_helper_delegation'))
            if len(output) >= 8:
                return output[:8]
    return output
