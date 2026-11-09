"""Exact protobuf generic-service/C++ signature navigation, never dispatch proof."""
from __future__ import annotations

import re

from .source_clues import TOKENS


def cpp_code(text):
    raw=re.compile(r'\b(?:u8|u|U|L)?R"([^\s()\\]{0,16})\([\s\S]*?\)\1"')
    text=raw.sub(lambda m:re.sub(r'[^\n]',' ',m.group()),text)
    return TOKENS.sub(lambda m:re.sub(r'[^\n]',' ',m.group()),text)


def qualify(name,namespace):
    if name.startswith('::'):return name[2:].replace('::','.')
    return '.'.join([namespace,name.replace('::','.')]) if namespace else name.replace('::','.')


def signature(arguments,namespace,code):
    """Only the explicit four-pointer generic-service shape; no alias inference."""
    values=arguments.split(',')
    if len(values)!=4:return None
    types=[]
    for value in values:
        match=re.fullmatch(r'\s*(const\s+)?((?:::)?\w+(?:::\w+)*)\s*\*\s*(?:\w+)?\s*',value)
        if not match:return None
        name=match[2];short=name.split('::')[-1]
        if '::' not in name and re.search(
                r'\busing\s+(?:'+re.escape(short)+r'\s*=|[\w:]+::'+re.escape(short)+r'\s*;)'
                r'|\btypedef\s+[^;{}]*\b'+re.escape(short)+r'\s*;',code):
            return None
        framework=name.lstrip(':') in ('google::protobuf::RpcController','google::protobuf::Closure')
        types.append((bool(match[1]),name.lstrip(':').replace('::','.') if framework else qualify(name,namespace)))
    if (types[0]!=(False,'google.protobuf.RpcController') or types[3]!=(False,'google.protobuf.Closure')
            or not types[1][0] or types[2][0]):return None
    return types[1][1],types[2][1]


def cpp_rpc_anchors(text):
    code=cpp_code(text);stack=[];ends={};parents={}
    for offset,char in enumerate(code):
        if char=='{':
            parents[offset]=stack[-1] if stack else None;stack.append(offset)
        elif char=='}' and stack:ends[stack.pop()]=offset
    scopes={}
    for match in re.finditer(r'\bnamespace(?:\s+([A-Za-z_]\w*(?:::\w+)*))?\s*\{',code):
        scopes[match.end()-1]=('namespace',match[1],None)
    for match in re.finditer(r'\bclass\s+(\w+)\s*(?:final\s*)?:\s*public\s+((?:::)?\w+(?:::\w+)*)\s*\{',code):
        scopes[match.end()-1]=('class',match[1],match[2])

    def context(offset):
        containing=[opening for opening,end in ends.items() if opening<offset<end]
        if not containing:return '',None
        opening=max(containing);chain=[]
        while opening is not None:
            if opening not in scopes:return None,None
            chain.append(scopes[opening]);opening=parents[opening]
        chain.reverse()
        if any(kind=='namespace' and name is None for kind,name,_ in chain):return None,None
        namespace='.'.join(name.replace('::','.') for kind,name,_ in chain if kind=='namespace')
        classes=[scope for scope in chain if scope[0]=='class']
        if len(classes)>1:return None,None
        return namespace,classes[0] if classes else None

    records=[]
    for match in re.finditer(r'\bvoid\s+(\w+)\s*\(([^(){}]{1,2048})\)\s*(?:override\s*(?:final\s*)?|final\s+override\s*);',code):
        namespace,owner=context(match.start())
        if namespace is None or owner is None:continue
        types=signature(match[2],namespace,code)
        if not types:continue
        if re.search(r'\busing\s+(?:'+re.escape(owner[2])+r'\s*=|[\w:]+::'+re.escape(owner[2])+r'\s*;)',code):continue
        records.append({'kind':'rpc_override_declaration','key':match[1],'symbol':match[1],
            'offset':match.start(),'owner_type':qualify(owner[1],namespace),
            'service_type':qualify(owner[2],namespace),'request_type':types[0],'response_type':types[1],
            'link_basis':'explicit_generic_service_override_signature_not_runtime_dispatch'})
    for match in re.finditer(r'\bvoid\s+((?:::)?\w+(?:::\w+)+)\s*\(([^(){}]{1,2048})\)\s*\{',code):
        namespace,owner=context(match.start())
        if namespace is None or owner is not None or match.end()-1 not in ends:continue
        types=signature(match[2],namespace,code)
        if not types:continue
        receiver,_,method=match[1].rpartition('::')
        records.append({'kind':'rpc_method_definition','key':method,'symbol':method,'offset':match.start(),
            'owner_type':qualify(receiver,namespace),'request_type':types[0],'response_type':types[1],
            'link_basis':'explicit_qualified_method_body_signature_not_runtime_dispatch'})
    return records


class RpcTargets:
    def __init__(self,by_key,by_path,files):
        self.by_key=by_key;self.by_path=by_path;self.files=files;self.signatures={}

    def protocol_signature(self,record):
        key=(record['path'],record['byte_offset'])
        if key not in self.signatures:
            from .literal_dependency_navigation import resolve_dependency
            names=[]
            for field in ('request_type','response_type'):
                targets=resolve_dependency({**record,'kind':'protocol_type_reference',
                    'referenced_type':record[field]},self.by_path,self.files)
                # Equal qualified spellings are not a unique declaration.
                # Retain ambiguity rather than collapsing separate source anchors.
                if len(targets)!=1:self.signatures[key]=None;return None
                qualified={target['qualified_name'] for target in targets}
                if len(qualified)!=1:self.signatures[key]=None;return None
                names.append(qualified.pop())
            self.signatures[key]=tuple(names)
        return self.signatures[key]

    def resolve(self,record):
        kind=record['kind']
        if kind not in ('protocol_rpc_method','rpc_override_declaration','rpc_method_definition'):return None
        candidates=self.by_key.get(record['key'],[])
        def same_signature(other):
            return (record['request_type'],record['response_type'])==(other['request_type'],other['response_type'])
        if kind=='protocol_rpc_method':
            signature=self.protocol_signature(record)
            if signature is None:
                record['target_gap']='protocol_signature_missing_or_ambiguous';return []
            return [r for r in candidates if r['kind']=='rpc_override_declaration'
                    and r['symbol']==record['symbol'] and r['service_type']==record['service_type']
                    and (r['request_type'],r['response_type'])==signature]
        if kind=='rpc_override_declaration':
            return [r for r in candidates if r['symbol']==record['symbol'] and (
                r['kind']=='rpc_method_definition' and r['owner_type']==record['owner_type'] and same_signature(r)
                or r['kind']=='protocol_rpc_method' and r['service_type']==record['service_type']
                and self.protocol_signature(r)==(record['request_type'],record['response_type']))]
        return [r for r in candidates if r['kind']=='rpc_override_declaration'
                and r['symbol']==record['symbol'] and r['owner_type']==record['owner_type'] and same_signature(r)]
