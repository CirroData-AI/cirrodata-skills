"""Bounded explicit Java member navigation, not runtime dispatch/type solving."""
from __future__ import annotations

import re
import hashlib
from pathlib import PurePosixPath


FIELD = re.compile(r'\b(?:(?:public|protected|private|static|final|volatile|transient)\s+)*'
                   r'([\w.]+)\s+(\w+)\s*(?=[;=])')
METHOD = re.compile(r'\b(?:(?:public|protected|private|static|final|synchronized|abstract)\s+)*'
                    r'([\w.<>,?\[\]]+)\s+(\w+)\s*\([^(){};]{0,512}\)\s*'
                    r'(?:throws\s+[\w., ]+)?\s*\{')


def direct_owner(layout, offset):
    owners = [t for t in layout['types'] if t['opening'] < offset < t['end']]
    if not owners:
        return None
    owner = owners[-1]
    if any(owner['opening'] < opening < offset < end for opening,end in layout['ends'].items()):
        return None
    return owner


def qualified_type(name, imports):
    if '.' in name and name.split('.')[0][:1].islower():
        return name
    choices = imports.get(name, [])
    return choices[0] if len(choices) == 1 else None


def fields(layout):
    result = []
    for match in FIELD.finditer(layout['code']):
        owner = direct_owner(layout, match.start())
        if owner:
            result.append((match, owner))
    return result


def member_use_anchors(layout, mappings):
    code, imports = layout['code'], layout['imports']
    result = []
    # Only class-qualified members in conditional guards. No unqualified or
    # wildcard/static-import guessing, getters, or arbitrary reference graph.
    for guard in re.finditer(r'\bif\s*\(([^;{}]{1,512}?)\)', code):
        for ref in re.finditer(r'\b([\w.]+)\.(\w+)\b(?!\s*\()', guard[1]):
            target = qualified_type(ref[1], imports)
            if not target:
                continue
            offset = guard.start(1)+ref.start(2)
            shadowed = '.' not in ref[1] and bool(re.search(
                r'\b[\w.<>\[\]]+\s+'+re.escape(ref[1])+r'\b(?=\s*[,)=;])',code))
            result.append({'kind':'java_guard_field_reference', 'key':ref[2], 'symbol':ref[2],
                'offset':offset, 'target_key':target.rsplit('.',1)[-1],
                'target_qualified_name':None if shadowed else target, 'referenced_member':ref[2],
                'target_gap':'shadowed_type_receiver' if shadowed else '',
                'link_basis':'explicit_class_qualified_guard_not_configuration_semantics'})
            if len(result) == 8:
                result.append({'kind':'java_member_gap','key':ref[2],'symbol':ref[2],
                    'offset':offset,'reason':'guard_reference_limit_incomplete_scan'})
                break
        if len(result) >= 8:
            break
    declared = fields(layout)
    for annotation,owner,method,paths,opening,end in mappings:
        if paths is None or owner['bases'] is None or end is None:
            continue
        body = code[opening+1:end]
        # A route key must retain guards in its own handler, not just calls in
        # another target body. Never infer the configured value or branch taken.
        for guard in re.finditer(r'\bif\s*\(([^;{}]{1,512}?)\)', body):
            for ref in re.finditer(r'\b([\w.]+)\.(\w+)\b(?!\s*\()', guard[1]):
                target = qualified_type(ref[1], imports)
                if not target:
                    continue
                scope = code[annotation.end():opening]+body
                shadowed = '.' not in ref[1] and bool(re.search(
                    r'\b[\w.<>\[\]]+\s+'+re.escape(ref[1])+r'\b(?=\s*[,)=;])',scope))
                for base in owner['bases']:
                    for route in paths:
                        result.append({'kind':'http_guard_field_reference',
                            'key':base.rstrip('/')+'/'+route.lstrip('/'), 'symbol':ref[2],
                            'offset':opening+1+guard.start(1)+ref.start(2),
                            'owner_type':owner['qualified_name'],'handler_symbol':method,
                            'target_key':target.rsplit('.',1)[-1],
                            'target_qualified_name':None if shadowed else target,
                            'referenced_member':ref[2], 'guard_expression':guard[1].strip(),
                            'configuration_status':'not_evaluated',
                            'guard_polarity':('negated_reference' if re.fullmatch(r'\s*!\s*'+re.escape(ref[0])+r'\s*',guard[1])
                                              else 'positive_reference' if guard[1].strip()==ref[0] else 'compound_unknown'),
                            'target_gap':'shadowed_type_receiver' if shadowed else '',
                            'link_basis':'literal_route_handler_guard_not_configured_branch'})
                        if len(result)>=24:
                            result.append({'kind':'java_member_gap','key':method,'symbol':method,
                                'offset':opening,'reason':'member_delegation_limit_incomplete_scan'})
                            return result
        for call in re.finditer(r'(?<![\w.])(this\.)?(\w+)\.(\w+)\s*\(', body):
            named = [(f,o) for f,o in declared if o is owner and f[2] == call[2]]
            target = (qualified_type(named[0][0][1], imports) if len(named)==1 else
                      qualified_type(call[2], imports) if not named and not call[1] else None)
            # Parameters/locals and fluent-call results need type flow; do not
            # index arbitrary receiver words. A declared field with a missing
            # import remains an explicit unresolved reference.
            if not named and target is None and not call[1]:
                continue
            receiver_kind = 'declared_field' if named or call[1] else 'explicit_static_type'
            # A parameter/local can shadow the receiver; do not pretend it is
            # a field unless explicitly written this.receiver.
            scope = code[annotation.end():opening]+body
            shadowed = not call[1] and bool(re.search(
                r'\b[\w.<>\[\]]+\s+'+re.escape(call[2])+r'\b(?=\s*[,)=;])',scope))
            for base in owner['bases']:
                for route in paths:
                    full = base.rstrip('/')+'/'+route.lstrip('/')
                    result.append({'kind':'http_member_delegation', 'key':full, 'symbol':call[3],
                        'offset':opening+1+call.start(3), 'owner_type':owner['qualified_name'],
                        'handler_symbol':method,
                        'receiver_kind':receiver_kind,
                        'target_key':target.rsplit('.',1)[-1] if target else '',
                        'target_qualified_name':None if shadowed else target,
                        'referenced_member':call[3],
                        'link_basis':'explicit_field_or_static_call_declared_type_not_runtime_dispatch',
                        'target_gap':'shadowed_receiver' if shadowed else 'receiver_type_unknown' if not target else ''})
                    if len(result) >= 24:
                        result.append({'kind':'java_member_gap','key':method,'symbol':method,
                            'offset':opening,'reason':'member_delegation_limit_incomplete_scan'})
                        return result
    return result


def declared_members(text):
    from .java_navigation import java_layout
    layout = java_layout(text)
    result = []
    for match,owner in fields(layout):
        if re.search(r'\bstatic\b', match[0]):
            result.append({'kind':'java_static_field_definition','symbol':match[2],
                'owner_type':owner['qualified_name'],'offset':match.start(2)})
    for match in METHOD.finditer(layout['code']):
        owner = direct_owner(layout,match.start())
        if owner and match[1] != 'new':
            result.append({'kind':'java_declared_method','symbol':match[2],
                'owner_type':owner['qualified_name'],'offset':match.start(2),
                'is_static':bool(re.search(r'\bstatic\b',match[0]))})
    return result[:4096]


class MemberTargets:
    """Lazy, bounded target reads; shared declarations are parsed only once."""
    def __init__(self, source_reader):
        self.reader, self.cache, self.source_bytes = source_reader, {}, 0
        self.texts = {}
        self.continuation_truncated = False

    def continuations(self, records, by_key):
        from .java_duty_navigation import body_references, CONTINUATION_LIMIT
        result, seen = [], set()
        # Only directly resolved HTTP targets seed one body hop. Do not expand
        # every declared method, walk recursively, or reread a target blob.
        for record in records:
            if record['kind'] != 'http_member_delegation':
                continue
            targets = self.targets(record, by_key.get(record['target_key'].lower(), []))
            for member in targets:
                key = (member['path'], member['blob_id'], member['offset'])
                if key in seen:
                    continue
                seen.add(key)
                text = self.texts.get(key[:2])
                if text is None:
                    continue
                references, truncated = body_references(text, member)
                self.continuation_truncated |= truncated
                for reference in references:
                    if len(result) == CONTINUATION_LIMIT:
                        self.continuation_truncated = True
                        break
                    offset = reference.pop('offset')
                    result.append({**reference, 'path': member['path'], 'blob_id': member['blob_id'],
                        'byte_offset': len(text[:offset].encode()), 'line': text.count('\n', 0, offset) + 1,
                        'confidence': 'lexical', 'source_complete': True,
                        'discovered_from': {'path': record['path'], 'blob_id': record['blob_id'],
                                            'byte_offset': record['byte_offset']}})
        return result

    def targets(self, record, types):
        if not record.get('target_qualified_name') or record.get('target_gap'):
            return []
        expected_kind = ('java_static_field_definition' if record['kind'] in
                         ('java_guard_field_reference','java_method_guard_reference','http_guard_field_reference')
                         else 'java_declared_method')
        result = []
        for target in types:
            if target.get('qualified_name') != record['target_qualified_name']:
                continue
            path = PurePosixPath(target['path'])
            if (path.is_absolute() or '..' in path.parts or '\\' in target['path']
                    or str(path)!=target['path'] or not re.fullmatch('[0-9a-f]{40}',target['blob_id'])):
                record['target_lookup_gap'] = 'unsafe_declaration_binding'
                continue
            key = (target['path'],target['blob_id'])
            if key not in self.cache:
                if self.reader is None or len(self.cache)>=64 or self.source_bytes>=8*1024*1024:
                    record['target_lookup_gap'] = 'source_reader_missing_or_budget_exhausted'
                    continue
                remaining = 8*1024*1024-self.source_bytes
                text = self.reader(target['path'], remaining)
                if text is None:
                    self.cache[key]=[]
                    record['target_lookup_gap'] = 'bound_source_unavailable'
                    continue
                raw = text.encode()
                # A bounded reader must reject before reading an oversized
                # file. Never silently discard bytes from an invalid reader.
                if len(raw)>remaining:
                    raise ValueError('member source reader exceeded remaining byte budget')
                self.source_bytes += len(raw)
                if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=target['blob_id']:
                    self.cache[key]=[]
                    record['target_lookup_gap'] = 'source_blob_mismatch'
                    continue
                self.texts[key] = text
                self.cache[key] = [{**member, 'path':target['path'],'blob_id':target['blob_id'],
                    'line':text.count('\n',0,member['offset'])+1,
                    'byte_offset':len(text[:member['offset']].encode())}
                    for member in declared_members(text)]
            result.extend(m for m in self.cache[key] if m['kind']==expected_kind
                          and m['owner_type']==record['target_qualified_name']
                          and m['symbol']==record['referenced_member']
                          and (record.get('receiver_kind')!='explicit_static_type' or m.get('is_static')))
        if len(result) > 1:
            record['target_lookup_gap'] = 'multiple_declared_members_not_disambiguated'
        elif not result and not record.get('target_lookup_gap'):
            record['target_lookup_gap'] = 'exact_declared_member_unavailable'
        return result
