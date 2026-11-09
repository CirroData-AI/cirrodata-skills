"""Separate supplementary declaration navigation from generic ranking evidence.

No role here is a responsibility, test-coverage or edit-authorization approval.
"""

NAVIGATION_ONLY = 'navigation_only'
UNSCOPED_DECLARATION_PRODUCER = '2026-11-09-v2.27-bounded-helper-declarations'


def ranking_symbols(rows):
    """Legacy declarations keep their contract; new/unknown roles cannot add score.

    Do not infer relevance from a path, helper spelling, language or issue ID.
    Exact-name navigation keeps the original rows in its separate lookup maps.
    """
    return [row for row in rows if row.get('retrieval_role') is None]


def require_scoped_ranking(binding):
    """Do not silently treat v2.27's mixed tokens as decoupled declarations.

    The old index remains hash-verifiable; only fresh ranking requires rebuild.
    Source facts and already frozen predictions are not invalidated or rewritten.
    """
    if binding.get('producer_version') == UNSCOPED_DECLARATION_PRODUCER:
        from .index_binding import IndexBindingError
        raise IndexBindingError('INDEX_DECLARATION_SCOPE_UNBOUND: v2.27 mixed navigation declarations '
                                'into ranking tokens; rebuild the index before fresh ranking')
