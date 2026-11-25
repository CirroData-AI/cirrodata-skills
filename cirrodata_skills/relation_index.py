"""Lexical registration anchors shared by repository index and investigation.

These are declarations/navigation candidates, never semantic ownership or edit scope.
"""
from __future__ import annotations

import re
import json
from pathlib import Path
from .index_binding import validate_index, RELATION_SCHEMA, IndexBindingError
from .source_clues import TOKENS


RELATION_BYTE_LIMIT = 64 * 1024 * 1024
RELATION_RECORD_LIMIT = 100000
RELATION_LINE_LIMIT = 1024 * 1024


def read_relation_records(path: Path) -> list[dict]:
    """Bound the larger multi-branch metadata, without an unbounded read_text.

    Actual interfaces add records in large 4.x trees. The metadata file budget
    is explicit and separate from unchanged source/read/question budgets.
    """
    if path.stat().st_size > RELATION_BYTE_LIMIT:
        raise IndexBindingError('RELATION_INDEX_BUDGET: relation file exceeds 64 MiB')
    records, total = [], 0
    with path.open('rb') as stream:
        while True:
            line = stream.readline(RELATION_LINE_LIMIT + 1)
            if not line:
                break
            total += len(line)
            if total > RELATION_BYTE_LIMIT or len(line) > RELATION_LINE_LIMIT:
                raise IndexBindingError('RELATION_INDEX_BUDGET: byte or per-record bound exceeded')
            if not line.strip():
                continue
            if len(records) == RELATION_RECORD_LIMIT:
                raise IndexBindingError('RELATION_INDEX_BUDGET: record count exceeds 100000')
            record = json.loads(line)
            if not isinstance(record, dict):
                raise IndexBindingError('RELATION_INDEX_FORMAT: object record required')
            records.append(record)
    return records


def navigation_keys(problem: str) -> list[str]:
    """Literal input anchors only; no issue-specific paths or root-cause hints."""
    routes = re.findall(r'(/api/(?:[A-Za-z0-9_{}:.-]+/)*[A-Za-z0-9_{}:.-]+)', problem)
    grammar = [''.join(match).lower() for match in re.findall(
        r'\b(CREATE|ALTER|DROP|SHOW|TRUNCATE|MODIFY|ADD)\s+(TABLE|DATABASE|VIEW|USER|ROLE|RESOURCE|COLUMN|TRANSACTION)\b', problem, re.I)]
    # LOAD's concrete production may be labelled through a nonterminal rather
    # than named after the SQL words. Keep that literal entry for grammar lookup.
    entries = ['load'] if re.search(r'\bLOAD\s+DATA\b', problem, re.I) else []
    paths = re.findall(r'(?<![\w/.])(?:[\w.-]+/)+[\w.-]+\.(?:cpp|cc|h|hpp|java|groovy|cmake|txt)\b', problem)
    return sorted(set(routes + grammar + entries + paths))[:32]


def discovery_anchor(record: dict) -> bool:
    """Interface implementation is a navigation fact, not extra issue relevance.

    Keep it in relation evidence and exact-read parent/member navigation. An
    independently matched file is not excluded; only this edge's rank donation
    is disabled, so framework markers cannot displace business evidence.
    """
    return not (record['kind'] == 'java_inheritance'
                and record.get('link_basis') == 'explicit_implements')


def route_matches(template: str, actual: str) -> bool:
    """Compare explicit route segments; preserve every matching registration."""
    if not template.startswith('/api/') or not actual.startswith('/api/'):
        return False
    left, right = template.split('/'), actual.split('/')
    return len(left) == len(right) and all(
        a == b or (re.fullmatch(r'\{\w+\}|:\w+', a) is not None and bool(b))
        for a, b in zip(left, right))


def guard_query_matches(record: dict, wanted: set[str]) -> list[str]:
    """Do not turn ordinary task words into cross-file member evidence.

    A qualified reference is explicit. An unqualified compound identifier is
    only a lexical clue; plain words (e.g. a verb used as an enum constant)
    remain available through source search rather than boosting every use.
    """
    member = record['referenced_member']
    owner = record.get('target_qualified_name') or ''
    qualified = {owner+'.'+member, owner.rsplit('.',1)[-1]+'.'+member} if owner else set()
    compound = '_' in member or re.search(r'[a-z0-9][A-Z]', member)
    return sorted(wanted & {key.lower() for key in qualified}
                  | (wanted & {record['key']} if compound else set()))


def extract_anchors(path: str, text: str, blob_id: str, *, complete: bool) -> list[dict]:
    code = TOKENS.sub(lambda m: re.sub(r'[^\n]', ' ', m.group()) if m.lastgroup == 'comment' else m.group(), text)
    records = []
    def emit(kind, key, offset, symbol, **extra):
        records.append({'kind': kind, 'key': key if kind in ('http_route','http_member_delegation','http_guard_field_reference') else key.lower(), 'path': path, 'line': code.count('\n', 0, offset)+1,
                        'byte_offset': len(text[:offset].encode('utf-8')),
                        'blob_id': blob_id, 'symbol': symbol, 'confidence': 'lexical', 'source_complete': complete, **extra})
    if path.endswith('.java'):
        from .java_navigation import java_anchors
        for anchor in java_anchors(text):
            fields = dict(anchor)
            kind,key,offset,symbol = (fields.pop(name) for name in ('kind','key','offset','symbol'))
            emit(kind,key,offset,symbol,**fields)
        for m in re.finditer(r'\bscalar\s*\(\s*([\w.]+)\.class\s*,([^)]{1,1000})\)', code):
            for name in re.findall(r'"([a-zA-Z_][\w]*)"', m[2]):
                emit('function_registration', name, m.start(), m[1])
        for m in re.finditer(r'@ExecFunction\s*\(\s*name\s*=\s*"([\w]+)"', code):
            emit('function_fold', m[1], m.start(), m[1])
        for m in re.finditer(r'\bvisit([A-Z]\w*)\s*\(', code):
            emit('grammar_visitor', m[1], m.start(), 'visit'+m[1])
        constants = {m[1]: (m[2], m.start()) for m in re.finditer(r'\bString\s+(\w+)\s*=\s*"([\w.]+)"', code)}
        for symbol, (value, offset) in constants.items():
            # Literal configuration/protocol names are navigation anchors only.
            # Declaration symbols remain distinct from code that consumes them.
            if re.fullmatch(r'[a-z][a-z0-9]*(?:_[a-z0-9]+)+', value):
                emit('named_literal', value, offset, symbol)
        for m in re.finditer(r'@VarAttr\s*\(\s*name\s*=\s*(\w+)', code):
            if m[1] in constants:
                emit('session_variable', constants[m[1]][0], m.start(), m[1])
    if path.endswith(('.cpp', '.h', '.hpp', '.cc')):
        for m in re.finditer(r'\bstatic\s+constexpr\s+(?:auto|(?:const\s+)?char\s*\*)\s+name\s*=\s*"(\w+)"', code):
            emit('function_execution', m[1], m.start(), m[1])
        for m in re.finditer(r'\bregister_handler\s*\(\s*[^,\n]+,\s*"([^"\n]+)"\s*,\s*([\w.>\-]+)', code):
            emit('http_route', m[1], m.start(), m[2])
    if path.endswith('.g4'):
        for m in re.finditer(r'#\s*(\w+)', code):
            emit('grammar_label', m[1], m.start(), m[1])
        # Only straight, labelled alternatives with a leading literal terminal.
        # Predicates/optional leading rules and full grammar semantics stay unknown.
        for m in re.finditer(r'(?m)^[ \t]*[:|]\s*([A-Z][A-Z_]+)\b([^#;]{0,4096})#\s*(\w+)', code):
            second = re.match(r'\s+([A-Z][A-Z_]+)\b', m[2])
            key = m[1] + (second[1] if second else '')
            emit('grammar_entry', key, m.start(), m[3])
    from .literal_dependency_navigation import dependency_anchors
    for anchor in dependency_anchors(path, text):
        fields = dict(anchor)
        kind, key, offset, symbol = (fields.pop(name) for name in ('kind','key','offset','symbol'))
        emit(kind, key, offset, symbol, **fields)
    return sorted(records, key=lambda r: (r['kind'], r['key'], r['line']))


def resolve_anchors(records: list[dict], *, indexed_files: dict[str, str] | None = None,
                    source_reader=None, navigation_stats=None) -> list[dict]:
    partners = {'function_registration': {'function_fold', 'function_execution'},
                'function_fold': {'function_registration', 'function_execution'},
                'function_execution': {'function_registration', 'function_fold'},
                'grammar_label': {'grammar_visitor'}, 'grammar_visitor': {'grammar_label'},
                'grammar_entry': {'grammar_visitor'}}
    by_key, by_path = {}, {}
    inherited_by_owner = {}
    for record in records:
        by_key.setdefault(record['key'], []).append(record)
        by_path.setdefault(record['path'], []).append(record)
        if record['kind']=='java_inheritance':
            inherited_by_owner.setdefault((record['path'],record['owner_type']),[]).append(record)
    result = []
    from .literal_dependency_navigation import resolve_dependency
    from .cmake_navigation import BuildTargets
    build_targets = BuildTargets(by_path,indexed_files or {})
    from .rpc_implementation_navigation import RpcTargets
    rpc_targets = RpcTargets(by_key,by_path,indexed_files or {})
    from .java_member_navigation import MemberTargets
    member_targets = MemberTargets(source_reader)
    # Reserve useful cross-file reads for explicit handlers before ubiquitous
    # guard uses. Same 64-file/8-MiB ceiling; no issue/path-specific priority.
    member_records = [r for r in records if r['kind'] in
                      ('http_guard_field_reference','http_member_delegation','java_guard_field_reference')]
    order={'http_guard_field_reference':0,'http_member_delegation':1,'java_guard_field_reference':2}
    for record in sorted(member_records, key=lambda r:order[r['kind']]):
        member_targets.targets(record, by_key.get(record['target_key'].lower(),[]))
    continuations = member_targets.continuations(member_records, by_key)
    records = records + continuations
    for record in records:
        kinds = partners.get(record['kind'], set())
        lookup = record['symbol'].lower() if record['kind']=='grammar_entry' else record['key']
        targets = [r for r in by_key.get(lookup,[]) if r['kind'] in kinds] if kinds else []
        literal_targets = resolve_dependency(record, by_path, indexed_files or {})
        if literal_targets is not None:
            targets = literal_targets
        build = build_targets.resolve(record)
        if build is not None:targets = build
        rpc = rpc_targets.resolve(record)
        if rpc is not None:targets = rpc
        if record['kind']=='java_inheritance':
            targets = [r for r in by_key.get(record['target_key'].lower(),[]) if r['kind']=='java_type_definition'
                       and (not record.get('target_qualified_name') or r.get('qualified_name')==record['target_qualified_name'])]
            if not record.get('target_qualified_name') and '.' in record['owner_type']:
                local = record['owner_type'].rpartition('.')[0] + '.' + record['target_key']
                same_package = [r for r in targets if r.get('qualified_name') == local]
                if len(same_package) == 1:
                    targets = same_package
        elif record['kind'] in ('java_guard_field_reference','http_member_delegation',
                                'java_method_guard_reference','java_method_delegation','http_guard_field_reference'):
            targets = member_targets.targets(record, by_key.get(record['target_key'].lower(),[]))
        elif record['kind']=='http_route' and record.get('owner_type'):
            inherited = inherited_by_owner.get((record['path'],record['owner_type']),[])
            targets = [r for edge in inherited for r in by_key.get(edge['target_key'].lower(),[])
                       if r['kind']=='java_type_definition' and (not edge.get('target_qualified_name')
                                                               or r.get('qualified_name')==edge['target_qualified_name'])]
        result.append({**record, 'targets': [{'path': r['path'], 'line': r['line'], 'blob_id': r['blob_id'],
                                             'kind': r['kind'], 'symbol': r['symbol'],
                                             **({'byte_offset':r['byte_offset']} if 'byte_offset' in r else {})} for r in targets],
                       'resolution': 'lexical_candidates' if targets else 'unresolved',
                       'semantic_resolution': 'not_evaluated'})
    from .build_test_navigation import test_source_candidates, TEST_SOURCE_LIMIT
    test_links, test_links_truncated = test_source_candidates(result)
    result.extend(test_links)
    if navigation_stats is not None:
        navigation_stats.update({'target_files_attempted':len(member_targets.cache),
            'target_source_bytes':member_targets.source_bytes, 'target_file_limit':64,
            'target_source_byte_limit':8*1024*1024,'member_declaration_limit':4096,
            'lookup_order':'route_guard_then_http_delegation_then_global_guard',
            'http_body_continuations':len(continuations),
            'http_body_continuation_limit':32,
            'http_body_continuations_truncated':member_targets.continuation_truncated,
            'build_test_source_candidates':len(test_links),
            'build_test_source_candidate_limit':TEST_SOURCE_LIMIT,
            'build_test_source_candidates_truncated':test_links_truncated,
            'runtime_dispatch_resolved':False})
    return result


def query_relations(repo: Path, index: Path, baseline: str, keys: list[str], *,
                    qualified_type_paths: dict | None = None,
                    literal_includes: dict | None = None) -> tuple[list[dict], dict]:
    binding = validate_index(repo, index, baseline)
    # Old bytes remain verifiable and frozen reports stay readable. Fresh
    # navigation must not consume the old generic-bound-as-parent extraction.
    version = re.search(r'-v(\d+)\.(\d+)-', binding.get('producer_version', ''))
    if version and tuple(map(int, version.groups())) < (2, 29):
        raise IndexBindingError('RELATION_JAVA_SUPERTYPE_REBUILD_REQUIRED: old extractor can confuse '
                                'generic bounds with supertype clauses; rebuild with v2.29 or newer')
    if binding['schema_version'] != RELATION_SCHEMA:
        raise IndexBindingError('RELATION_INDEX_MISSING: rebuild the shared index with relation extraction')
    path = index / 'relations.jsonl'
    wanted = {key if key.startswith('/api/') else key.lower() for key in keys}
    records = read_relation_records(path)
    qualified_types = {}
    for item in records:
        if item['kind'] == 'java_type_definition':
            qualified_types.setdefault(item.get('qualified_name'), set()).add(item['path'])
    hits = []
    for record in records:
        if record['kind'] == 'inspection_gap':
            continue
        if record['kind'] == 'java_inheritance' and not record.get('target_qualified_name') and '.' in record['owner_type']:
            local = record['owner_type'].rpartition('.')[0] + '.' + record['target_key']
            choices = qualified_types.get(local, set())
            if len(choices) == 1:
                record = {**record, 'targets': [t for t in record['targets'] if t['path'] in choices]}
        exact = (guard_query_matches(record, wanted) if record['kind'] in
                 ('java_guard_field_reference','java_method_guard_reference')
                 else sorted(key for key in wanted if key == record['key']))
        grammar = sorted(key for key in wanted if record['kind'] in ('grammar_label','grammar_visitor')
                         and record['key'] in (key+'clause', key+'statement'))
        routes = sorted(key for key in wanted if record['kind'] in
                        ('http_route','http_member_delegation','http_guard_field_reference') and route_matches(record['key'], key))
        referenced = []
        if record['kind'] in ('build_target_reference','build_test_reference'):
            referenced = sorted(wanted & {record['target_key'].lower()})
        elif record['kind']=='protocol_type_reference':
            referenced = sorted(wanted & {record['referenced_type'].lstrip('.').lower()})
        elif record['kind']=='build_variable_reference':
            referenced = sorted(wanted & {record['target_variable'].lower()})
        if exact or routes or grammar or referenced:
            hits.append({**record, 'query_matches': exact or routes or grammar or referenced,
                         'match_basis': 'exact_anchor' if exact else
                                        ('literal_route_template' if routes else
                                         ('grammar_suffix_anchor' if grammar else 'explicit_reference_target'))})
    from .relation_query_navigation import continue_anchors
    hits, expansion = continue_anchors(records,hits)
    from .build_source_membership import explicit_memberships
    memberships, membership_truncated = explicit_memberships(repo,index,baseline,records,keys,
        limit=32-expansion['added_records'])
    hits.extend(memberships)
    expansion['added_records'] += len(memberships)
    expansion['truncated'] |= membership_truncated
    after = validate_index(repo, index, baseline)
    if after != binding:
        raise IndexBindingError('RELATION_INDEX_DRIFT: index changed during query')
    if qualified_type_paths is not None:
        # Reuse the already-read, hash-bound relation metadata. Missing or
        # incomplete declarations remain unknown, never a negative type proof.
        catalog = {}
        for item in records:
            if (item['kind'] == 'java_type_definition' and item.get('source_complete') is True
                    and item.get('qualified_name')):
                catalog.setdefault(item['qualified_name'], set()).add(item['path'])
        qualified_type_paths.clear()
        qualified_type_paths.update(catalog)
    if literal_includes is not None:
        literal_includes.clear()
        for item in records:
            if item['kind'] == 'source_include' and item.get('source_complete') is True:
                literal_includes.setdefault(item['path'], []).append(item)
    return hits, {'binding_schema': RELATION_SCHEMA,
                  'navigation_expansion':expansion,
                  'relations_sha256': binding['index_files_sha256']['relations.jsonl'],
                  'inspection_gaps': sum(r['kind'] == 'inspection_gap' for r in records),
                  'navigation_gaps':sum(r['kind'] in ('java_mapping_gap','java_member_gap','build_mapping_gap','protocol_mapping_gap') or bool(r.get('target_gap'))
                                        or bool(r.get('target_lookup_gap')) for r in records)}


def anchor_navigation(hits: list[dict], eligible_paths: list[str], *, inspected: bool = False) -> list[dict]:
    """Keep distinct literal anchors, even two symbols in the same source blob.

    Metadata only: this neither reads a blob nor interprets a relation. The
    existing eight-question/fragment execution budgets remain authoritative.
    """
    eligible = set(eligible_paths)
    result, seen = [], set()
    anchors = [anchor for hit in hits for anchor in [hit,*hit.get('targets',[])]]
    for hit in anchors:
        symbol = hit.get('symbol', '')
        offset = hit.get('byte_offset')
        line = hit.get('line')
        key = (hit['path'], hit['blob_id'], symbol, line, offset)
        if (hit['path'] not in eligible or key in seen or type(offset) is not int
                or offset < 0 or type(line) is not int or line < 1
                or not symbol.isidentifier() or len(symbol) > 80):
            continue
        seen.add(key)
        result.append({'path':hit['path'], 'blob_id':hit['blob_id'], 'anchor_line':line,
                       'anchor_symbol':symbol, 'anchor_byte_offset':offset,
                       'request':{'fragments':[{'path':hit['path'], 'offset':offset,
                                               'length':4096, 'terms':[symbol]}]},
                       'reason':'indexed_anchor_in_inspected_source' if inspected else 'indexed_anchor_in_deferred_source',
                       'review_required':True,
                       'automatic_execution':False, 'root_cause_confirmed':False})
        if len(result) == 8:
            break
    return result


def deferred_navigation(hits: list[dict], deferred_paths: list[str]) -> list[dict]:
    """Compatibility entry for anchors whose bodies were not initially read."""
    return anchor_navigation(hits, deferred_paths)
