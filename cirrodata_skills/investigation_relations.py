"""Explicit source links for hypothesis comparison, never ownership decisions."""
from __future__ import annotations

import hashlib


def group_id(path: str) -> str:
    group = path.rpartition('/')[0] or '.'
    return hashlib.sha256(group.encode()).hexdigest()[:16]


def comparison_links(relations: list[dict], *, limit: int = 32) -> dict:
    edges = {}
    unresolved = []
    for source in relations:
        if source.get('resolution') == 'unresolved':
            unresolved.append({'path':source['path'],'blob_id':source['blob_id'],
                               'kind':source['kind'],'symbol':source['symbol']})
        for target in source.get('targets', []):
            identity = (source['path'],source['blob_id'],source['symbol'],source['kind'],source.get('key',''),
                        source['line'], source.get('byte_offset', -1),
                        target['path'],target['blob_id'],target['symbol'],target['line'],target.get('byte_offset', -1))
            edges[identity] = {
                'kind':source['kind'], 'source_anchor_key':source.get('key',''),
                'source_path':source['path'],'source_blob_id':source['blob_id'],
                'source_symbol':source['symbol'],'source_line':source['line'],
                'target_path':target['path'],'target_blob_id':target['blob_id'],
                'target_symbol':target['symbol'],'target_line':target['line'],
                **({'source_byte_offset':source['byte_offset']} if 'byte_offset' in source else {}),
                **({'target_byte_offset':target['byte_offset']} if 'byte_offset' in target else {}),
                'source_group_id':group_id(source['path']),'target_group_id':group_id(target['path']),
                'basis':'explicit_index_navigation_not_semantic_ownership',
                'root_cause_confirmed':False}
    ordered = [edges[key] for key in sorted(edges)]
    return {'status':'review_required' if ordered or unresolved else 'no_explicit_links',
            'edges':ordered[:limit],'edges_truncated':len(ordered)>limit,'edge_limit':limit,
            'unresolved':unresolved[:limit],'unresolved_truncated':len(unresolved)>limit,
            'automatic_selection':False}
