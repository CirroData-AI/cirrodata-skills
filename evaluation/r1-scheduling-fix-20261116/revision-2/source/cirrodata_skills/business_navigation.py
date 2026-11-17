"""Bounded declared-symbol navigation, never method ownership or runtime dispatch."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .index_binding import validate_index, IndexBindingError
from .source_clues import TOKENS
from .sql_problem_features import identifier_parts
from .symbol_roles import ranking_symbols, require_scoped_ranking
from .file_roles import is_test_path as test_path


def parts(value):
    tokens = identifier_parts(value)
    return tokens | {t[:-1] for t in tokens if len(t) > 4 and t.endswith('s') and not t.endswith('ss')}


def sample_entry_targets(ordered, limit=4):
    """Preserve explicit focus, then span written targets rather than a prefix.

    Sampling changes inspection opportunity only. The same four-target cap,
    qualified-type verification and unresolved dispatch semantics still apply.
    """
    def span(rows, slots):
        if slots <= 0:
            return []
        if len(rows) <= slots:
            return rows
        if slots == 1:
            return rows[:1]
        return [rows[i * (len(rows) - 1) // (slots - 1)] for i in range(slots)]
    selected = []
    for focused in (True, False):
        rows = [r for r in ordered if r['focus_match'] == focused]
        for priority in sorted({r.get('navigation_priority', 0) for r in rows}):
            group = [r for r in rows if r.get('navigation_priority', 0) == priority]
            selected.extend(span(group, limit - len(selected)))
    return selected


class BusinessSymbols:
    """Read one already-bound metadata file; source reads keep their old budget."""
    def __init__(self, repo: Path, index: Path, baseline: str, features: dict):
        binding = validate_index(repo, index, baseline)
        require_scoped_ranking(binding)
        self.index_binding = binding
        self.qualified_type_paths = {}
        path = index / 'symbols.jsonl'
        if path.stat().st_size > 64 * 1024 * 1024:
            raise IndexBindingError('BUSINESS_SYMBOL_BUDGET: symbol metadata exceeds 64 MiB')
        self.binding = binding['index_files_sha256']['symbols.jsonl']
        self.features = features
        self.classes, self.getters, self.candidates = {}, {}, {}
        self.declared_functions = {}
        self.declarations_by_path = {}
        self.accessors = []
        rows = [json.loads(line) for line in path.read_text().splitlines() if line]
        self.bytes = path.stat().st_size
        self.truncated = False
        for row in rows:
            if row['kind'] in ('function', 'method', 'class', 'struct', 'interface'):
                self.declarations_by_path.setdefault(row['path'], []).append(row)
            if row['kind'] in ('function', 'method'):
                self.declared_functions.setdefault(row['name'], []).append(row)
            if row['kind'] in ('class', 'interface'):
                self.classes.setdefault(row['name'], []).append(row)
            elif row['kind'] in ('function', 'method') and row['path'].endswith('.java'):
                if row['name'].startswith(('get', 'set')) and not test_path(row['path']):
                    self.accessors.append(row)
                # Only a written zero-argument getter return type. The caller's
                # receiver and imported/overridden type are still unproven.
                match = re.search(r'\b([A-Z][\w.]*)\s+' + re.escape(row['name']) + r'\s*\(\s*\)', row.get('signature', ''))
                if match and row['name'].startswith('get'):
                    self.getters.setdefault(row['name'], []).append((row, match[1].rsplit('.', 1)[-1]))
        types = set(features['conversion_target_types'])
        focus = parts(' '.join(features.get('focus_terms', [])))
        for row in ranking_symbols(rows):
            if row['kind'] not in ('function', 'method') or test_path(row['path']):
                continue
            name = row['name'].rsplit('::', 1)[-1]
            method = parts(name)
            stem = parts(Path(row['path']).stem)
            for operation in features['operations']:
                tokens = set(operation['symbol_tokens'])
                matched = method & tokens
                if not matched or (operation.get('require_all_symbols') and not tokens <= method):
                    continue
                context = stem & set(operation.get('retrieval_context_tokens', operation['context_tokens']))
                operation_context = set(operation.get('retrieval_context_tokens', operation['context_tokens']))
                qualifiers = (stem | method) & operation_context - matched
                # A domain word shared by method and class is not a subtype or
                # protocol qualifier (e.g. executeLoad on a LoadStatistic).
                # Names remain review candidates only with another explicit
                # class/method qualifier; no path or issue-ID exclusions.
                if (not operation.get('require_all_symbols') and matched <= operation_context
                        and not qualifiers and not stem & types):
                    continue
                # A one-word LOAD/getColumns match is useful only with semantic
                # class context. Explicit multi-word method names stand alone.
                if len(tokens) > 1 and not operation.get('require_all_symbols') and not (context or qualifiers) and not stem & types:
                    continue
                score = 2 * len(matched) + 2 * len(context | qualifiers) + 3 * len(stem & types)
                if focus & (tokens | set(operation.get('retrieval_context_tokens', operation['context_tokens']))):
                    score += 8
                if name.startswith(('visit', 'parse')):
                    score = max(1, score - 4)
                evidence = {'operation_id': operation['id'], 'operation_tokens': operation['symbol_tokens'],
                    'type_references': sorted(stem & types), 'filename_context': sorted(context),
                    'filename_operation': sorted(stem & tokens), 'score': score,
                    'retrieval_priority': operation.get('retrieval_priority', 0),
                    'declaration_context_qualifiers': sorted(qualifiers),
                    'confidence': 'indexed_method_name_only',
                    'indexed_declarations': [{'symbol': name, 'line': row['line'],
                        'extraction_method': row['extraction_method']}],
                    'runtime_dispatch_resolved': False}
                old = self.candidates.get(row['path'])
                if old is None or (evidence['retrieval_priority'], -score) < (old['retrieval_priority'], -old['score']):
                    self.candidates[row['path']] = evidence
                elif (old['score'] == score and old['retrieval_priority'] == evidence['retrieval_priority']
                      and old['operation_id'] == evidence['operation_id'] and len(old['indexed_declarations']) < 6):
                    old['indexed_declarations'].extend(evidence['indexed_declarations'])
        from .declared_focus_navigation import discover_types
        focused, self.focus_navigation = discover_types(ranking_symbols(rows), features)
        self.unfocused_setup_demotions = []
        if focused:
            setup = {r['id'] for r in features['operations'] if r.get('statement_kinds') == ['create']
                     and not r.get('description_focus_match')}
            for evidence in self.candidates.values():
                if evidence['operation_id'] in setup:
                    evidence['retrieval_priority'] = 1
                    evidence['statement_role_hint'] = 'possible_setup_behind_description_declarations'
            self.unfocused_setup_demotions = sorted(setup)
            for path, evidence in focused.items():
                old = self.candidates.get(path)
                if old is None or (evidence['retrieval_priority'], -evidence['score']) < (old['retrieval_priority'], -old['score']):
                    self.candidates[path] = evidence
        ordered = sorted(self.candidates, key=lambda p: (self.candidates[p]['retrieval_priority'], -self.candidates[p]['score'], p))
        self.truncated = len(ordered) > 32
        self.candidates = {p: self.candidates[p] for p in ordered[:32]}
        self.type_keys = sorted({row['name'] for rows in self.classes.values() for row in rows
            if row.get('retrieval_role') is None and not test_path(row['path'])
            and parts(row['name']) & types and 'literal' in parts(row['name'])})[:12]
        if focused:
            self.type_keys = list(dict.fromkeys([e['indexed_type'] for e in focused.values()] + self.type_keys))[:12]
        # Only class names discovered in bound metadata, never generated paths.
        self.roles = {token for operation in features['operations'] for token in
            operation['symbol_tokens'] + operation.get('retrieval_context_tokens', operation['context_tokens'])}

    def inheritance_candidates(self, anchors):
        """Retain typed child/parent declarations, not proven override dispatch."""
        conversion = [r for r in self.features['operations'] if r['id'] == 'type_conversion']
        if not conversion:
            return {}
        operation = conversion[0]
        result = {}
        from .relation_index import discovery_anchor
        for anchor in anchors:
            if (anchor['kind'] != 'java_inheritance' or anchor['symbol'] not in self.type_keys
                    or not discovery_anchor(anchor)):
                continue
            for target in [anchor, *anchor['targets']]:
                if test_path(target['path']):
                    continue
                result[target['path']] = {'operation_id': operation['id'],
                    'operation_tokens': operation['symbol_tokens'], 'score': 16,
                    'retrieval_priority': operation.get('retrieval_priority', 0),
                    'indexed_declarations': [], 'indexed_type': target['symbol'],
                    'inheritance_origin': {'path': anchor['path'], 'symbol': anchor['symbol'],
                        'line': anchor['line'], 'resolution': anchor['resolution']},
                    'confidence': 'declared_inheritance_candidate', 'runtime_dispatch_resolved': False}
        return dict(list(sorted(result.items()))[:12])

    def entry_companions(self, text, source_path, candidate=None):
        from .java_entry_navigation import entry_evidence
        candidate = candidate if candidate is not None else self.candidates.get(source_path, {})
        if (candidate.get('operation_id') != 'unmapped_description_declared_type'
                or not candidate.get('indexed_type')):
            return {'methods': [], 'receivers': [], 'gaps': []}, [], False
        origin = candidate.get('companion_origin', {})
        explicit_focus = (not candidate.get('statement_name_compounds') and candidate.get('explicit_name_compounds')
                          and not origin)
        if not candidate.get('statement_name_compounds') and not explicit_focus and origin.get('confidence') not in (
                'written_receiver_type_candidate', 'declared_parent_type_candidate'):
            return {'methods': [], 'receivers': [], 'gaps': ['no_statement_entry_or_typed_parent_seed']}, [], False
        requested = origin.get('referenced_members', [origin['referenced_member']]
                               if origin.get('referenced_member') else [])
        evidence = entry_evidence(text, candidate['indexed_type'], member_names=requested,
            include_overrides=origin.get('confidence') != 'written_receiver_type_candidate',
            override_focus_terms=candidate.get('declared_focus_terms', []) if explicit_focus else (),
            returned_member_requests=origin.get('returned_member_requests', {}),
            member_arities=origin.get('referenced_member_arities'))
        from .java_written_types import signature_users
        users, users_truncated = signature_users(
            (row for table in (self.declared_functions, self.classes) for values in table.values() for row in values),
            candidate['indexed_type'], source_path)
        # Reverse users are explicit questions only. Simple signature names do
        # not establish imports, implementation ownership or an editable sibling.
        evidence['signature_user_candidates'] = users
        evidence['signature_user_candidates_truncated'] = users_truncated
        if users_truncated:
            evidence['gaps'].append('signature_user_candidate_limit')
        if explicit_focus:
            evidence['entry_seed_basis'] = 'explicit_description_type_and_override_body_identifier_not_dispatch'
        result, thrown, indexed_rejections = [], [], []
        focus = set(candidate.get('declared_focus_terms', []))
        for receiver in [*evidence['parents'], *evidence['receivers'], *evidence.get('inherited_parent_candidates', [])]:
            for target in self.classes.get(receiver['target_type'], []):
                if (target.get('language') != 'java' or target['path'] == source_path
                        or test_path(target['path'])):
                    continue
                known = getattr(self, 'qualified_type_paths', {}).get(receiver['target_qualified_name'])
                if known is not None and target['path'] not in known:
                    indexed_rejections.append({'path': target['path'], 'symbol': receiver['target_type'],
                        'expected_qualified_name': receiver['target_qualified_name'],
                        'status': 'indexed_qualified_declaration_in_other_file_not_semantic_counterevidence',
                        'body_read': False, 'necessary_companion': False})
                    continue
                record = {'path': target['path'], 'symbol': receiver['target_type'],
                    'target_line': target['line'], 'source_method': receiver.get('source_method', candidate['indexed_type']),
                    'source_line': receiver['line'],
                    'referenced_member': receiver.get('member', ''),
                    'referenced_members': receiver.get('referenced_members', [receiver['member']] if 'member' in receiver else []),
                    'returned_member_requests': receiver.get('returned_member_requests', {}),
                    'referenced_member_arities': receiver.get('referenced_member_arities', {}),
                    **({'explicit_super_calls': receiver['explicit_super_calls']}
                       if receiver.get('explicit_super_calls') else {}),
                    **({'inherited_call_candidates': receiver['inherited_call_candidates']}
                       if receiver.get('inherited_call_candidates') else {}),
                    'receiver_binding': receiver.get('receiver_binding', 'declared_parent_type'),
                    **({'receiver_binding_evidence': receiver['receiver_binding_evidence']}
                       if receiver.get('receiver_binding_evidence') else {}),
                    'expected_qualified_name': receiver['target_qualified_name'],
                    'confidence': 'written_receiver_type_candidate' if 'member' in receiver else 'declared_parent_type_candidate',
                    'receiver_and_override_resolution': 'not_evaluated',
                    'target_body_and_import_match': 'review_required',
                    'necessary_companion': False,
                    'focus_match': bool(parts(receiver['target_type']) & focus)}
                if 'member' not in receiver and not receiver.get('explicit_super_calls'):
                    # Inheritance alone adds a follow-up candidate, not a
                    # written call into the parent. Missing local members keep
                    # this candidate eligible, without resolving ownership.
                    record['passive_parent_candidate'] = True
                record['navigation_priority'] = (1 if record.get('passive_parent_candidate') else
                    2 if record.get('receiver_binding_evidence', [record['receiver_binding']])
                         == ['explicit_imported_type'] else 0)
                if receiver.get('deferred_reason') in ('inherited_member_ownership_not_resolved',
                                                       'interface_declaration_not_business_implementation'):
                    record['deferred_reason'] = receiver['deferred_reason']
                    thrown.append(record)
                elif receiver.get('construction_role') == 'thrown_value':
                    # A written throw dependency is retained, but does not
                    # automatically compete with business members as initial
                    # responsibility context. Exact diagnostic routes are
                    # independent and are not removed by this scheduling rule.
                    record['deferred_reason'] = 'thrown_constructor_not_business_target'
                    thrown.append(record)
                else:
                    result.append(record)
        # Multiple calls to the same type must not silently keep only the last
        # member (e.g. initialize then translate). Keep the exact written names,
        # and retain the existing bounded candidate/body limits downstream.
        unique, member_truncated = {}, False
        for record in result:
            key = (record['path'], record['symbol'], record['expected_qualified_name'])
            if key not in unique:
                unique[key] = record
                continue
            previous = unique[key]
            previous['navigation_priority'] = min(previous['navigation_priority'], record['navigation_priority'])
            if previous['navigation_priority'] == 0:
                previous.pop('passive_parent_candidate', None)
            bindings = set(previous.get('receiver_binding_evidence', [previous['receiver_binding']]))
            bindings.update(record.get('receiver_binding_evidence', [record['receiver_binding']]))
            if len(bindings) > 1:
                previous['receiver_binding_evidence'] = sorted(bindings)
            prior_members = set(previous['referenced_members'])
            members = sorted(set(previous['referenced_members']) | set(record['referenced_members']))
            member_truncated |= len(members) > 8
            previous['referenced_members'] = members[:8]
            overlap = set(previous['referenced_member_arities']) & set(record['referenced_member_arities'])
            # Missing count evidence for a repeated member must not become an
            # exact count merely because another call happened to be simple.
            for name in list(previous['referenced_member_arities']):
                if name in record['referenced_members'] and name not in overlap:
                    previous['referenced_member_arities'].pop(name)
            for name, values in record['referenced_member_arities'].items():
                if name not in previous['referenced_members']:
                    continue
                if name not in prior_members:
                    previous['referenced_member_arities'][name] = values
                elif name in previous['referenced_member_arities']:
                    counts = sorted(set(previous['referenced_member_arities'][name]) | set(values))
                    member_truncated |= len(counts) > 8
                    if len(counts) > 8:
                        previous['referenced_member_arities'].pop(name)
                    else:
                        previous['referenced_member_arities'][name] = counts
            requests = previous['returned_member_requests']
            for name, next_members in record['returned_member_requests'].items():
                merged = sorted(set(requests.get(name, [])) | set(next_members))
                member_truncated |= len(merged) > 8 or len(requests) == 8 and name not in requests
                if name in requests or len(requests) < 8:
                    requests[name] = merged[:8]
            previous['source_line'] = min(previous['source_line'], record['source_line'])
        ordered = sorted(unique.values(), key=lambda r: (not r['focus_match'], r['source_line'], r['path']))
        selected = sample_entry_targets(ordered)
        evidence['indexed_qualified_type_rejections'] = indexed_rejections[:16]
        evidence['indexed_qualified_type_rejections_truncated'] = len(indexed_rejections) > 16
        evidence['companion_selection_policy'] = 'explicit_focus_then_navigation_priority_and_written_span/v2'
        deferred = [r for r in ordered if r not in selected] + sorted(thrown, key=lambda r: (r['source_line'], r['path']))
        if deferred:
            evidence['deferred_type_candidates'] = deferred[:12]
            evidence['deferred_type_candidates_status'] = 'metadata_only_not_body_inspected_not_necessary_companions'
        if any(r.get('deferred_reason') == 'thrown_constructor_not_business_target' for r in thrown):
            evidence['gaps'].append('thrown_constructor_dependencies_deferred_not_semantic_exclusion')
        if any(r.get('deferred_reason') == 'inherited_member_ownership_not_resolved' for r in thrown):
            evidence['gaps'].append('inherited_member_ownership_deferred_not_dispatch_proof')
        if any(r.get('deferred_reason') == 'interface_declaration_not_business_implementation' for r in thrown):
            evidence['gaps'].append('interface_declarations_deferred_not_business_implementation')
        return evidence, selected, len(ordered) > 4 or member_truncated or len(deferred) > 12

    def accessor_companions(self, text, source_path):
        """Compare declared producer/consumer names; never assert data flow."""
        code = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)
        calls = set(re.findall(r'\b(get[A-Z]\w*)\s*\(', code))
        producers = [r for r in self.accessors if r['path'] == source_path and r['name'] in calls]
        result = []
        for producer in producers:
            for operation in self.features['operations']:
                producer_terms = {t[:-1] if len(t) > 4 and t.endswith('s') and not t.endswith('ss') else t
                    for t in identifier_parts(producer['name'])} - {'get'}
                # An operation/domain word alone (getLoadHost, getLoadJob...)
                # is not a shared field. Restrict this comparison to simple
                # accessors of semantic fields, retaining richer names as unknown.
                nouns = producer_terms & (set(operation['symbol_tokens']) - set(operation.get('retrieval_context_tokens', [])))
                if not nouns or not producer_terms <= nouns:
                    continue
                for target in self.accessors:
                    if target['path'] == source_path or not target['name'].startswith('set'):
                        continue
                    if not nouns <= parts(target['name']):
                        continue
                    context = parts(Path(target['path']).stem) & set(operation.get('retrieval_context_tokens', []))
                    if not context:
                        continue
                    result.append({'path': target['path'], 'symbol': target['name'],
                        'getter': producer['name'], 'declaration_path': producer['path'],
                        'declaration_line': producer['line'], 'target_line': target['line'],
                        'shared_semantic_tokens': sorted(nouns), 'filename_context': sorted(context),
                        'confidence': 'lexical_accessor_pair_candidate',
                        'data_flow_verified': False, 'receiver_and_override_resolution': 'not_evaluated'})
        ordered = sorted(result, key=lambda r: (r['path'], r['symbol'], r['getter']))
        return ordered[:4], len(ordered) > 4

    def getter_companions(self, text: str, source_path: str):
        code = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()), text)
        result = []
        calls = sorted(set(re.findall(r'\.\s*(get[A-Z]\w*)\s*\(\s*\)', code)))
        for call in calls:
            for declaration, returned in self.getters.get(call, []):
                if not parts(returned) & self.roles:
                    continue
                for target in self.classes.get(returned, []):
                    if target['path'] == source_path:
                        continue
                    result.append({'path': target['path'], 'symbol': returned,
                        'getter': call, 'declaration_path': declaration['path'], 'declaration_line': declaration['line'],
                        'target_line': target['line'], 'confidence': 'declared_getter_return_candidate',
                        'receiver_and_override_resolution': 'not_evaluated'})
        ordered = sorted(result, key=lambda r: (r['path'], r['getter'], r['declaration_path']))
        return ordered[:4], len(ordered) > 4

    def stats(self):
        return {'symbols_sha256': self.binding, 'metadata_bytes': self.bytes, 'metadata_byte_limit': 64 * 1024 * 1024,
            'candidate_limit': 44, 'method_candidate_limit': 32, 'inheritance_candidate_limit': 12,
            'candidates_truncated': self.truncated, 'type_keys': self.type_keys,
            'unmapped_description_navigation': self.focus_navigation,
            'unfocused_create_operations_demoted_not_excluded': self.unfocused_setup_demotions,
            'source_bytes_read_by_metadata_query': 0, 'runtime_dispatch_resolved': False,
            'automatic_mutation_authorized': False}
