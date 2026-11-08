"""Bounded corpus-relative declared-type clues for an unmapped description.

Only names present in the bound index participate. Rarity is a retrieval hint,
not ownership, privilege semantics, runtime dispatch or authorization.
"""
from collections import defaultdict
from pathlib import PurePosixPath
import re

from .sql_problem_features import identifier_parts


NOISE = set('a an the and or as at by for from in into is it not of on to via with '
            'this that these those same only should must can be has have when where '
            'select insert update delete create alter drop show explain if exists '
            'grant revoke before after true false null'.split())


def words(value):
    tokens = identifier_parts(re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1_\2', value))
    return tokens | {t[:-3] + 'y' if t.endswith('ies') else t[:-1]
                     for t in tokens if len(t) > 4 and t.endswith('s') and not t.endswith('ss')}


def sequence(value):
    split = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1_\2', value)
    split = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', split)
    return [t[:-3] + 'y' if len(t) > 4 and t.endswith('ies') else
            t[:-1] if len(t) > 4 and t.endswith('s') and not t.endswith('ss') else t
            for t in re.findall(r'[a-z0-9]+', split.lower())]


def discover_types(rows, features, *, limit=8, max_frequency=48):
    if (type(limit) is not int or type(max_frequency) is not int
            or not 1 <= limit <= 8 or not 1 <= max_frequency <= 48):
        raise ValueError('declared focus requires bounded candidate and frequency limits')
    if (features.get('function_calls') or features.get('direct_terms') or features.get('observed_route')
            or any(r.get('description_focus_match') for r in features['operations'])):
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
    # A rare prose word alone is not an entity anchor. Admit only an explicitly
    # written acronym/compound name or an observed command+object declaration.
    explicit_groups = [words(hint) - NOISE for hint in features.get('description_name_hints', [])]
    explicit_groups = [group for group in explicit_groups if group and group <= focus and
                       1 <= len({r['path'] for r, tokens in declarations if group <= tokens}) <= max_frequency]
    explicit = set().union(set(), *explicit_groups)
    heads = [sequence(' '.join(head)) for head in features.get('statement_heads', [])
             if head[0] != 'create' or 'create' in features.get('focus_terms', [])]
    def compound_matches(head, row):
        tokens = sequence(row['name'])
        return any(tokens[i:i + len(head)] == head for i in range(len(tokens)))
    head_frequencies = {tuple(head): {r['path'] for r, _ in declarations if compound_matches(head, r)}
                        for head in heads if set(head) & focus - NOISE}
    heads = [list(head) for head, paths in head_frequencies.items() if 1 <= len(paths) <= max_frequency]
    anchored = {t for head in heads for t in set(head) & focus - NOISE}
    chosen = sorted((t for t in frequencies if len(t) > 2 and (t in anchored or
                     t in explicit)),
                    key=lambda t: (t not in anchored, len(frequencies[t]), t))[:4]
    candidates = {}
    for row, tokens in declarations:
        # SHOW/EXPLAIN object compounds are only a declared-name clue. CREATE
        # cannot gain this bonus unless the description names that object too.
        compounds = [head for head in heads if compound_matches(head, row) and set(head) & set(chosen)]
        names = [group for group in explicit_groups if group <= tokens]
        matched = set().union(set(), *names) & set(chosen)
        matched |= {t for head in compounds for t in set(head) & set(chosen)}
        if not matched:
            continue
        score = 3 * len(matched) + 8 * bool(compounds)
        name = row['name']
        evidence = {'operation_id': 'unmapped_description_declared_type',
            'operation_tokens': sorted(matched), 'score': score, 'retrieval_priority': 0,
            'indexed_type': name, 'indexed_declarations': [],
            'declared_focus_terms': sorted(matched),
            'focus_term_document_frequency': {t: len(frequencies[t]) for t in sorted(matched)},
            'statement_name_compounds': [sorted(head) for head in compounds],
            'explicit_name_compounds': [sorted(group) for group in names],
            'confidence': 'indexed_type_name_only', 'runtime_dispatch_resolved': False,
            'ownership_verified': False}
        previous = candidates.get(row['path'])
        if previous is None or (-score, name) < (-previous['score'], previous['indexed_type']):
            candidates[row['path']] = evidence
    ordered = sorted(candidates, key=lambda p: (-candidates[p]['score'],
        min(candidates[p]['focus_term_document_frequency'].values()), p))
    # Fair lexical-entity sampling prevents one admitted name from hiding all
    # other competing named directions. This is not semantic hypothesis choice.
    selected = []
    queues = {t: [p for p in ordered if t in candidates[p]['declared_focus_terms']] for t in chosen}
    while len(selected) < limit and any(queues.values()):
        for term in chosen:
            queue = queues[term]
            while queue and queue[0] in selected:
                queue.pop(0)
            if queue and len(selected) < limit:
                selected.append(queue.pop(0))
    return {p: candidates[p] for p in selected}, {
        'status': 'declared_name_candidates_only' if selected else 'no_bounded_declared_name_match',
        'terms': [{'term': t, 'declared_file_frequency': len(frequencies[t]),
                   'anchor': 'observed_statement_compound' if t in anchored else 'explicit_description_name'} for t in chosen],
        'sampling': 'declared_entity_round_robin_not_semantic_resolution',
        'selected': selected, 'candidate_limit': limit, 'term_limit': 4,
        'max_declared_file_frequency': max_frequency, 'candidates_truncated': len(ordered) > limit,
        'source_bytes_read': 0, 'ownership_verified': False, 'automatic_mutation_authorized': False}
