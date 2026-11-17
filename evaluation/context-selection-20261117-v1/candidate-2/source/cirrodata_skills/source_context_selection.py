"""Definition-supported display, without declaring references unrelated."""


DECLARATIONS = {'type_definition', 'function_definition', 'type_declaration'}


def select_source_context(selected, *, callable_paths=(), behavior_anchor_paths=()):
    """Refine an already capped display; never read, backfill or change tests.

    Pure references remain valid follow-up clues. When no declaration body is
    available at all, preserve the existing display rather than returning only
    unread metadata or losing the caller's only available evidence.
    """
    explicit_paths = set(callable_paths) | set(behavior_anchor_paths)

    def inspected_declaration(row):
        return (row['kind'] == 'source' and row['inspection_status'] == 'inspected_lexically'
                and any(clue['kind'] in DECLARATIONS for clue in row['symbol_evidence']))

    fallback = not any(inspected_declaration(row) for row in selected)
    kept, deferred = [], []
    for row in selected:
        evidence = row.get('operation_evidence', {})
        indexed_deferred = (row['inspection_status'] == 'deferred_budget'
                            and (evidence.get('indexed_declarations') or evidence.get('indexed_type')))
        if (fallback or row['kind'] != 'source' or inspected_declaration(row)
                or row['path'] in explicit_paths or indexed_deferred):
            kept.append(row)
        else:
            deferred.append({'path': row['path'], 'blob_id': row['blob_id'],
                'inspection_status': row['inspection_status'],
                'status': 'navigation_only_pending_source_review',
                'reason': ('reference_without_matched_declaration' if row['inspection_status'] == 'inspected_lexically'
                           else 'unread_without_bound_declaration'),
                'semantic_relevance': 'unreviewed', 'necessary_file_authority': False})
    return kept, {'policy': 'declaration_supported_display/v1',
        'fallback_no_inspected_declaration': fallback,
        'input_display_count': len(selected), 'selected_display_count': len(kept),
        'deferred': deferred, 'deferred_count': len(deferred),
        'backfilled': False, 'source_bytes_read': 0, 'all_physical_read_costs_retained': True,
        'unrelated_labels_created': False, 'automatic_mutation_authorized': False}
