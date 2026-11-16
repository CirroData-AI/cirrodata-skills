"""Assertion-bound display clues, never required-test or coverage authority."""


def select_clues(files, max_files):
    sources = [r for r in files if r['kind'] == 'source']
    priority = min((r.get('operation_evidence', {}).get('retrieval_priority', 0) for r in sources), default=0)
    symbols = {c['term'].lower() for r in sources for c in r['symbol_evidence']
               if c['kind'] in ('function_definition', 'type_definition')
               and r.get('operation_evidence', {}).get('retrieval_priority', 0) == priority}
    admitted, deferred = [], []
    for row in files:
        if row['kind'] != 'test':
            admitted.append(row)
            continue
        native = sorted({c['term'] for c in row['symbol_evidence']
                         if c['kind'] == 'assertion_reference' and c['term'].lower() in symbols})
        bound = [r for r in row.get('sql_assertion_evidence', []) if r['golden']['status'] == 'bound_static']
        links = [link for link in row.get('static_assertion_links', [])
                 if link.get('status') == 'static_assertion_link'
                 and (link['kind'] == 'literal_expected_error_assertion' or link.get('term') in symbols)]
        reasons = []
        if row.get('operation_evidence', {}).get('retrieval_priority', 0) > priority:
            reasons.append('lower_priority_preparation_operation')
        if not native and not bound and not links:
            reasons.append('no_source_symbol_assertion_or_bound_sql_golden')
        assessment = {'status': 'deferred_assertion_evidence_required' if reasons else 'pending_assertion_review',
            'reasons': reasons, 'source_symbol_assertions': native, 'static_sql_bindings': len(bound),
            'defect_coverage': 'unreviewed', 'required_test_authority': False}
        row['test_clue_assessment'] = assessment
        if reasons:
            deferred.append({'path': row['path'], 'blob_id': row['blob_id'], **assessment})
        else:
            admitted.append(row)
    selected = admitted[:max_files]
    tests = [r for r in admitted if r['kind'] == 'test']
    if max_files >= 2 and tests and not any(r['kind'] == 'test' for r in selected):
        selected = selected[:max_files - 1] + tests[:1]
    # Keep at most two newly body-linked assertion tests in the display budget.
    # This is review-only evidence, independent of the required-test channel.
    linked = [r for r in admitted if r['kind'] == 'test' and r.get('static_assertion_links')][:2]
    for row in linked:
        if max_files < 3 or row in selected:
            continue
        for offset in range(len(selected) - 1, 0, -1):
            if selected[offset] not in linked:
                selected[offset] = row
                break
    return selected, deferred
