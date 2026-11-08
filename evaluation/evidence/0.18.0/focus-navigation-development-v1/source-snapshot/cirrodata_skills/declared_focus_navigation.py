"""Bounded corpus-relative declared-type clues for an unmapped description.

Only names present in the bound index participate. Rarity is a retrieval hint,
not ownership, privilege semantics, runtime dispatch or authorization.
"""
from collections import defaultdict
from pathlib import PurePosixPath

from .sql_problem_features import identifier_parts


NOISE = set('a an the and or as at by for from in into is it not of on to via with '
            'this that these those same only should must can be has have when where '
            'select insert update delete create alter drop show explain if exists '
            'before after true false null'.split())


def words(value):
    tokens = identifier_parts(value)
    return tokens | {t[:-3] + 'y' if t.endswith('ies') else t[:-1]
                     for t in tokens if len(t) > 4 and t.endswith('s') and not t.endswith('ss')}


def discover_types(rows, features, *, limit=8, max_frequency=48):
    if not 1 <= limit <= 8 or not 1 <= max_frequency <= 48:
        raise ValueError('declared focus requires bounded candidate and frequency limits')
    if features.get('function_calls') or any(r.get('description_focus_match') for r in features['operations']):
        return {}, {'status': 'not_needed_named_call_or_focused_operation', 'selected': []}
    focus = words(' '.join(features.get('focus_terms', []))) - NOISE
    declarations = []
    frequencies = defaultdict(set)
    for row in rows:
        path = row['path']
        if row['kind'] not in ('class', 'interface') or (
                {'test', 'tests'} & set(PurePosixPath(path).parts)
                or path.endswith(('Test.java', '.groovy', '.sql'))):
            continue
        tokens = words(row['name'])
        declarations.append((row, tokens))
        for token in tokens & focus:
            frequencies[token].add(path)
    chosen = sorted((t for t in frequencies if len(t) > 2 and 1 <= len(frequencies[t]) <= max_frequency),
                    key=lambda t: (len(frequencies[t]), t))[:4]
    heads = [words(' '.join(head)) for head in features.get('statement_heads', [])]
    candidates = {}
    for row, tokens in declarations:
        matched = tokens & set(chosen)
        if not matched:
            continue
        # SHOW/EXPLAIN object compounds are only a declared-name clue. CREATE
        # cannot gain this bonus unless the description names that object too.
        compounds = [head for head in heads if head <= tokens and head & matched]
        score = 3 * len(matched) + 8 * bool(compounds)
        name = row['name']
        evidence = {'operation_id': 'unmapped_description_declared_type',
            'operation_tokens': sorted(matched), 'score': score, 'retrieval_priority': 0,
            'indexed_type': name, 'indexed_declarations': [],
            'declared_focus_terms': sorted(matched),
            'focus_term_document_frequency': {t: len(frequencies[t]) for t in sorted(matched)},
            'statement_name_compounds': [sorted(head) for head in compounds],
            'confidence': 'indexed_type_name_only', 'runtime_dispatch_resolved': False,
            'ownership_verified': False}
        previous = candidates.get(row['path'])
        if previous is None or (-score, name) < (-previous['score'], previous['indexed_type']):
            candidates[row['path']] = evidence
    ordered = sorted(candidates, key=lambda p: (-candidates[p]['score'],
        min(candidates[p]['focus_term_document_frequency'].values()), p))
    selected = ordered[:limit]
    return {p: candidates[p] for p in selected}, {
        'status': 'declared_name_candidates_only' if selected else 'no_bounded_declared_name_match',
        'terms': [{'term': t, 'declared_file_frequency': len(frequencies[t])} for t in chosen],
        'selected': selected, 'candidate_limit': limit, 'term_limit': 4,
        'max_declared_file_frequency': max_frequency, 'candidates_truncated': len(ordered) > limit,
        'source_bytes_read': 0, 'ownership_verified': False, 'automatic_mutation_authorized': False}
