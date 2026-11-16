"""Versioned retrieval scoring, separate from test coverage or edit authority."""
import re

from evaluation.review_consumption import paths

PROTOCOL_V2 = {
    'format': 'investigation-scoring-protocol/v2',
    'frozen_thresholds_sha256': '12752260572ee8ae0d9cbaba0420d692e078ab6451e358f66c3284695e0d24c6',
    'source_top_k': 5,
    'source_ranking': 'unchanged_report_order_parent_proxies',
    'necessary_test_evidence': 'same_frozen_report_exact_test_or_bound_golden',
    'complete_hit': 'same_alternative_source_and_all_necessary_test_evidence',
    'budgets': 'unchanged_two_arm_query_and_initial_report_budgets',
    'coverage_claim': 'retrieval_only_no_assertion_or_runtime_claim',
    'reason': 'V1 source-only selection cannot represent necessary test companions; preserve all roles and require joint completeness.',
}


def is_test_path(path):
    return bool(re.search(r'(^|/)(test|tests|regression-test)(/|$)', path)
                or path.endswith(('.groovy', '.sql', '.out')))


def bound_test_evidence(selected):
    """Project only exact static bindings already present in the frozen report.

    No source lookup, path synthesis, runtime coverage, or extra search budget.
    Missing/ambiguous golden traces stay absent and therefore cannot make a hit.
    """
    evidence = {}
    for item in selected:
        if item['kind'] != 'test':
            continue
        if item['path'] in evidence and evidence[item['path']] != item['blob_id']:
            raise ValueError('conflicting frozen test blobs')
        evidence[item['path']] = item['blob_id']
        assertions = item.get('sql_assertion_evidence', [])
        if not isinstance(assertions, list) or len(assertions) > 128:
            raise ValueError('bounded frozen assertion traces required')
        for assertion in assertions:
            golden = assertion.get('golden', {})
            if golden.get('status') != 'bound_static' or assertion.get('tag_unique_in_source') is not True:
                continue
            if (not is_test_path(golden.get('path', '')) or
                    not re.fullmatch(r'[a-f0-9]{40}', golden.get('blob_id', '')) or
                    not re.fullmatch(r'[a-f0-9]{64}', golden.get('block_sha256', '')) or
                    not re.fullmatch(r'[a-f0-9]{64}', assertion.get('query_sha256', '')) or
                    type(golden.get('block_line')) is not int or golden['block_line'] < 1):
                raise ValueError('exact static golden trace required')
            path, blob = golden['path'], golden['blob_id']
            paths([path])
            if path in evidence and evidence[path] != blob:
                raise ValueError('conflicting frozen golden blobs')
            evidence[path] = blob
    return [{'path': path, 'blob_id': blob} for path, blob in sorted(evidence.items())]


def validate_protocol(reader, ref):
    data = reader.read(ref)
    if data != PROTOCOL_V2:
        raise ValueError('exact versioned scoring policy required; thresholds and top-5 cannot change')
    return data


def score_separated(label, arm, top_k, *, role_classifier=None):
    classify_test = is_test_path if role_classifier is None else role_classifier
    if top_k != 5:
        raise ValueError('frozen source top-5 required')
    ranked = []
    selected = set()
    test_paths = set()
    approved_blobs = label['source_blobs']
    for item in arm['context']:
        path = item['path']
        if path in approved_blobs and item['blob_id'] != approved_blobs[path]:
            raise ValueError('retrieved source differs from approved blob')
        if item['kind'] == 'source':
            if classify_test(path):
                raise ValueError('test path cannot be scored as a production source')
            parent = path.rpartition('/')[0] or '.'
            if parent not in ranked:
                ranked.append(parent)
            if parent in ranked[:top_k]:
                selected.add(path)
        else:
            if not classify_test(path):
                raise ValueError('test kind requires a test path')
            test_paths.add(path)
    for item in arm.get('test_evidence', []):
        path = item['path']
        if path in approved_blobs and item['blob_id'] != approved_blobs[path]:
            raise ValueError('retrieved test evidence differs from approved blob')
        if not classify_test(path):
            raise ValueError('non-test path cannot enter the test evidence channel')
        test_paths.add(path)
    alternatives = []
    for group in label['responsibility_groups']:
        necessary = set(group['required_files'] + group['required_companions'])
        tests = {p for p in necessary if classify_test(p)}
        sources = necessary - tests
        if not sources:
            raise ValueError('a responsibility alternative requires production source')
        source_hit, test_hit = sources <= selected, tests <= test_paths
        alternatives.append({'source_complete': source_hit, 'necessary_test_evidence_complete': test_hit,
            'complete': source_hit and test_hit, 'necessary_source_paths': sorted(sources),
            'necessary_test_paths': sorted(tests), 'missing_source_paths': sorted(sources - selected),
            'missing_test_evidence_paths': sorted(tests - test_paths),
            'necessary_path_recall': len(necessary & (selected | test_paths)) / len(necessary)})
    return {'complete_responsibility_hit': any(a['complete'] for a in alternatives),
        'source_responsibility_hit': any(a['source_complete'] for a in alternatives),
        'necessary_test_evidence_hit': any(a['necessary_test_evidence_complete'] for a in alternatives),
        'alternatives': alternatives, 'ranked_groups': ranked[:top_k],
        'necessary_path_recall': max(a['necessary_path_recall'] for a in alternatives),
        'unrelated_files': sum(i['path'] in set(label['unrelated_paths']) for i in arm['context']),
        'context_files': len(arm['context']), 'assertion_coverage': 'not_evaluated',
        'required_test_authority': False, 'runtime_verified': False}
