"""One bounded continuation across an exact typed index anchor, not a graph walk."""
from __future__ import annotations

import hashlib
import json

KINDS={'build_variable_definition','build_target_declaration','rpc_override_declaration',
       'rpc_method_definition','protocol_rpc_method','java_declared_method'}


def node(record):
    return tuple(record.get(key) for key in ('path','blob_id','symbol','line','byte_offset'))


def identity(record):
    return node(record)+(record['kind'],record['key'],record.get('literal_path'),
        record.get('signature_role'),record.get('referenced_type'),record.get('target_key'),record.get('target_variable'),
        record.get('reference_byte_offset'))


def continue_anchors(records,hits,*,limit=32):
    if type(limit) is not int or not 1<=limit<=32:raise ValueError('navigation continuation limit must be 1..32')
    by_node={}
    for record in records:by_node.setdefault(node(record),[]).append(record)
    seen={identity(record) for record in hits};result=list(hits);added=0;truncated=False
    for parent in hits:
        for target in parent.get('targets',[]):
            if target['kind'] not in KINDS or type(target.get('byte_offset')) is not int:continue
            for record in by_node.get(node(target),[]):
                if record['kind'] in ('build_variable_definition','build_target_declaration'):
                    continue
                key=identity(record)
                if key in seen:continue
                if added==limit:truncated=True;continue
                seen.add(key);added+=1
                raw={k:v for k,v in parent.items() if k not in ('query_matches','match_basis')}
                result.append({**record,'query_matches':parent['query_matches'],
                    'match_basis':'explicit_bound_anchor_continuation',
                    'navigation_parent':{'path':parent['path'],'blob_id':parent['blob_id'],
                        'line':parent['line'],'byte_offset':parent.get('byte_offset'),'symbol':parent['symbol'],
                        'record_sha256':hashlib.sha256(json.dumps(raw,sort_keys=True,separators=(',',':')).encode()).hexdigest()}})
    return result,{'added_records':added,'record_limit':limit,'truncated':truncated,
                  'additional_depth':1,'automatic_selection':False}
