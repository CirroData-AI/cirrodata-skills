"""Bound declaration navigation from completed test/helper reads; no IO or authority."""
import hashlib
import json
from pathlib import PurePosixPath

from .fragment_requests import LINE_VERSION, MATCH_VERSION
from .helper_call_evidence import written_parameters

FILE_ENCODING = 'path_string_or_bound_record/v2'


def filename_records(catalog):
    """Decode the compact snapshot or legacy dictionaries without any IO."""
    encoding = catalog.get('file_encoding')
    if encoding not in (None, FILE_ENCODING):
        raise ValueError('unsupported helper filename catalog encoding')
    for row in catalog.get('files', []):
        if isinstance(row, str):
            if encoding != FILE_ENCODING:
                raise ValueError('compact helper filenames require explicit encoding')
            yield dict(path=row, type_name=PurePosixPath(row).stem, blob_id=None)
        else:
            yield row


class DeclarationLookup:
    """One verified report's lookup tables, reused only within one feedback call."""
    def __init__(self, catalog):
        self.catalog = catalog
        self._declarations, self._files = None, None

    @property
    def declarations(self):
        if self._declarations is None:
            self._declarations = {}
            for row in self.catalog.get('declarations', []):
                self._declarations.setdefault(row['symbol'], []).append(row)
        return self._declarations

    @property
    def files(self):
        if self._files is None:
            self._files = {}
            for row in filename_records(self.catalog):
                self._files.setdefault(row['type_name'], []).append(row)
        return self._files


def written_type_hints(facts, call, positions):
    """Exact source formal spellings only, never runtime types or alias lookup."""
    types = {p['name']: p['written_type'] for p in facts.get('formal_parameters') or []}
    hints = []
    for position in positions:
        value = types.get(call['argument_identifiers'][position])
        if isinstance(value, str) and len(value) <= 80 and all(p.isidentifier() for p in value.split('.')):
            hints.append({'index': position, 'written_type': value})
    return hints


def declaration_catalog(declarations, bound_files, *, indexed_files=()):
    """Reuse the already loaded index and exact blobs already bound this pass.

    No new tree lookup, source read or first-pass candidate. Truncation is an
    explicit navigation gap, never a claim that other declarations do not exist.
    """
    blobs = {r['path']: r['blob_id'] for r in bound_files if r['path'].endswith('.groovy')}
    candidates = sorted({(r['path'], r['line'], name, r.get('signature', ''))
        for name, rows in declarations.items() for r in rows
        if r['path'] in blobs and name.isidentifier() and len(name) <= 80
        and type(r.get('line')) is int and r['line'] > 0})
    rows, size, admission_bytes = [], 0, 0
    for path, line, name, signature in candidates:
        item = dict(path=path, blob_id=blobs[path], line=line, symbol=name, signature=signature[:300])
        cost = len(json.dumps(item, ensure_ascii=False).encode())
        if len(rows) >= 512 or admission_bytes + cost > 262144:
            break
        rows.append(item); size += cost; admission_bytes += cost
    from .file_roles import file_role
    paths = sorted(set(indexed_files), key=lambda p:(file_role(p) != 'test_framework', p))
    files = []
    for path in paths:
        item = dict(path=path, type_name=PurePosixPath(path).stem, blob_id=blobs.get(path))
        cost = len(json.dumps(item, ensure_ascii=False).encode())
        if len(rows) + len(files) >= 512 or admission_bytes + cost > 262144:
            break
        # The legacy admission cost deliberately preserves exact truncation.
        # Unbound filenames carry no extra type/blob fact: stem and None are
        # losslessly reconstructed. Bound dictionaries retain their exact blob.
        encoded = item if item['blob_id'] is not None else path
        files.append(encoded)
        size += len(json.dumps(encoded, ensure_ascii=False).encode())
        admission_bytes += cost
    return dict(declarations=rows, files=files,
        file_encoding=FILE_ENCODING, admission_bytes=admission_bytes,
        admission_policy='legacy_logical_record_cost/v1',
        truncated=len(rows) < len(candidates) or len(files) < len(paths), retained_bytes=size,
        max_declarations=512, max_bytes=262144, source_bytes_read=0, metadata_tree_lookups=0,
        scope='bound_declarations_and_indexed_groovy_filenames_not_receiver_resolution',
        required_test_authority=False)


def helper_candidates(catalog, name, source_path, invocations):
    candidates = (catalog.declarations.get(name, []) if isinstance(catalog, DeclarationLookup)
                  else (r for r in catalog.get('declarations', []) if r['symbol'] == name))
    rows = [r for r in candidates
            if PurePosixPath(r['path']).suffix == PurePosixPath(source_path).suffix]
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
         ('id', 'deferred_test', 'written_dependency', 'continuation_binding', 'discriminating_evidence',
          'unbound_proposal', 'binding_metadata', 'requires_tree_binding')}
    name = target['symbol']
    anchor = original.get('continuation_anchor', {'path': original['path'], 'blob_id': original['blob_id']})
    q.update(path=target['path'], blob_id=target['blob_id'], anchor_line=target.get('line', 1),
        question_kind=kind, continuation_of=original['id'], continuation_anchor=anchor,
        continuation_binding=binding,
        discriminating_evidence=dict(fragment_report_sha256=event['fragment_report_sha256'],
            excerpt_sha256=fragment['excerpt_sha256'], offset=fragment['offset']),
        written_dependency=dict(source_path=source_path, source_blob_id=source_blob,
            source_member=name, target_symbol=name, helper_invocations=invocations[:8],
            binding='indexed_declaration_and_observed_call_not_receiver_or_overload_resolution',
            necessary_companion=False),
        fragment_request=dict(schema_version=LINE_VERSION, fragments=[dict(path=target['path'],
            blob_id=target['blob_id'], line_start=target.get('line', 1), anchor_symbol=name,
            length=8192, terms=[name])]),
        purpose=f'Inspect indexed declaration {name} for the already-read SQL/helper call. '
            'Check positional arguments, execution, comparator and branches. Receiver, overload, '
            'runtime flow and defect coverage remain unverified; this does not authorize required tests.')
    if 'line' not in target:
        q['fragment_request'] = dict(schema_version=MATCH_VERSION, fragments=[dict(
            path=target['path'], blob_id=target['blob_id'], match_term=name, occurrence=1,
            match_kind='groovy_declaration', length=8192, terms=[name])])
        if target.get('parameter_hints'):
            q['fragment_request']['fragments'][0]['parameter_hints'] = target['parameter_hints']
            q['written_dependency']['written_parameter_type_hints'] = target['parameter_hints']
        q['written_dependency']['binding'] = 'observed_qualifier_and_indexed_filename_candidate_not_type_resolution'
        q['written_dependency']['filename_candidate_count'] = target.get('filename_candidate_count', 1)
        q['written_dependency']['filename_candidates_truncated'] = target.get('filename_candidates_truncated', False)
        q['purpose'] = (f'Inspect the first written declaration of {name} in a filename/same-file candidate. '
            'Prepare the exact tree/blob before reading. Missing/ambiguous declaration, receiver, '
            'overload, result scope, execution and comparison semantics remain unverified.')
        if target.get('same_file_candidate'):
            q['written_dependency']['binding'] = 'observed_bare_symbol_same_file_candidate_not_dispatch'
        if target.get('written_qualifier'):
            q['written_dependency']['written_qualifier'] = target['written_qualifier']
            q['written_dependency']['qualifier_resolution'] = 'not_verified'
    if target.get('same_file_candidate'):
        q['written_dependency']['binding'] = 'observed_same_excerpt_declaration_candidate_not_dispatch'
        q['purpose'] = ('Inspect the same-file declaration header observed in the verified excerpt. '
                        'Written ownership, execution and defect coverage remain unverified.')
    if target['blob_id'] is None:
        q['requires_tree_binding'] = True
    q['id'] = hashlib.sha256(json.dumps(q, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return q


def filename_targets(catalog, qualifier):
    if not isinstance(qualifier, str):
        return []
    parts = qualifier.split('.')
    if (not 1 <= len(parts) <= 7 or any(not p.isidentifier() for p in parts)
            or not parts[-1][0].isupper() or parts[0] in ('this', 'super')):
        return []
    name = parts[-1]
    rows = (catalog.files.get(name, []) if isinstance(catalog, DeclarationLookup)
            else [r for r in filename_records(catalog) if r['type_name'] == name])
    return [{**r, 'filename_candidate_count':len(rows), 'filename_candidates_truncated':len(rows)>4,
             **({'written_qualifier': qualifier} if len(parts) > 1 else {})} for r in rows]


def helper_callees(questions, reviews, reports, catalog, binding):
    """Observed class-like names only; no name-based comparator semantics."""
    output, seen = [], {}
    for review in reviews:
        original = next((q for q in questions if q['id'] == review['review_question_id']), None)
        facts = review['written_declaration_evidence']
        if original is None or facts.get('status') != 'exact_read_declaration_body':
            continue
        fragment = next(f for f in reports[review['fragment_report_sha256']]['fragments']
                        if f['excerpt_sha256'] == review['excerpt_sha256'])
        parameters = {m['candidate_parameter'] for m in review['invocation_mapping_candidates']
                      if m.get('candidate_parameter') is not None}
        for call in facts['calls']:
            qualifier, dot, _ = call['written_name'].rpartition('.')
            if not dot:
                continue
            for file in filename_targets(catalog, qualifier)[:4]:
                key = (file['path'], call['symbol'])
                priority = 0 if call.get('later_condition_lines') else 1
                if file['path'] == review['path'] or key in seen and seen[key] <= priority:
                    continue
                seen[key] = priority
                positions = [i for i, value in enumerate(call['argument_identifiers']) if value in parameters]
                invocations = [dict(written_name=call['written_name'],
                    line=review['declaration_line']+call['line']-1,
                    written_argument_count=call['argument_count'], query_argument_index=position,
                    argument_sha256=call['argument_sha256'],
                    written_result_identifier=call.get('written_result_identifier'),
                    later_condition_lines=call.get('later_condition_lines', []),
                    binding=('conditional_written_formal_forwarding_not_runtime_flow' if position is not None
                             else 'written_callee_not_SQL_value_flow_or_comparator_proof'))
                    for position in (positions or [None])][:8]
                q = declaration_question(original, {**file, 'symbol':call['symbol'],
                    'parameter_hints':written_type_hints(facts, call, positions)}, invocations,
                    source_path=review['path'], source_blob=review['blob_id'], event=review,
                    fragment=fragment, binding=binding, kind='inspect_fragment_helper_callee')
                q['written_dependency']['source_member'] = facts['symbol']
                q['written_dependency']['source_declaration_line'] = review['declaration_line']
                q['written_dependency']['source_body_sha256'] = facts['body_sha256']
                q['navigation_priority'] = priority
                q['priority_basis'] = 'written_result_identifier_in_later_condition_not_verified_value_flow'
                q['id'] = hashlib.sha256(json.dumps({k:v for k,v in q.items() if k!='id'},
                    sort_keys=True,separators=(',', ':')).encode()).hexdigest()
                output = [old for old in output if (old['path'], old['written_dependency']['target_symbol']) != key]
                output.append(q)
    return sorted(output, key=lambda q:(q['navigation_priority'],q['path'],q['anchor_line'],q['id']))[:8]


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
            elif not targets:
                from .groovy_body_navigation import declaration_locations
                targets = []
                for header in declaration_locations(fragment['text'], call['symbol'])[:4]:
                    first = fragment['text'].count('\n', 0, header['header_start']) + 1
                    symbol_line = fragment['text'].count('\n', 0, header['symbol_start']) + 1
                    if first == symbol_line:
                        targets.append(dict(path=review['path'], blob_id=review['blob_id'],
                            symbol=call['symbol'], line=review['declaration_line']+symbol_line-1,
                            same_file_candidate=True))
            for target in targets[:4]:
                if target['path'] == review['path'] and target.get('line') == review['declaration_line']:
                    continue
                output.append(declaration_question(original, target, invocations,
                    source_path=review['path'], source_blob=review['blob_id'],
                    event=review, fragment=fragment, binding=binding,
                    kind='inspect_fragment_helper_delegation'))
            if len(output) >= 8:
                return output[:8]
    return output
