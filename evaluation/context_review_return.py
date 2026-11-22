"""Consume independent context judgments without changing frozen predictions."""
from __future__ import annotations

import argparse
import copy
import datetime
import json
from pathlib import Path
import re

from evaluation.investigation_arms import BoundReader
from evaluation.review_batches import fact, payload_digest, receipt_decisions


def validate_reviewed_at_utc(value):
    """Accept the stated UTC date or a full UTC time without inventing precision."""
    try:
        if isinstance(value, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
            datetime.date.fromisoformat(value)
            return
        reviewed = datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
        if reviewed.utcoffset() != datetime.timedelta(0):
            raise ValueError('UTC required')
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError('explicit UTC review date or time required') from exc


def validate_return(request, request_sha256, result):
    """Reuse the delta-review independence contract; never infer an approval."""
    expected = {'format', 'request_sha256', 'reviewer', 'source', 'independence',
                'reviewed_at_utc', 'case_id', 'baseline_commit', 'input_sha256',
                'prediction_commit', 'prediction_sha256', 'human_response', 'items'}
    if not isinstance(result, dict) or set(result) != expected:
        raise ValueError('exact independent context result fields required')
    identity = {'case_id': request['case_id'], 'baseline_commit': request['baseline_commit'],
                'input_sha256': request['input']['sha256']}
    bindings = {**identity, 'format': 'investigation-context-review-return/v1',
                'request_sha256': request_sha256, 'reviewer': request['reviewer'],
                'prediction_commit': request['prediction_commit'],
                'prediction_sha256': request['frozen_prediction']['sha256']}
    if any(result.get(k) != v for k, v in bindings.items()):
        raise ValueError('context result identity or frozen binding drift')
    validate_reviewed_at_utc(result['reviewed_at_utc'])
    expected_items = {r['path']: r for r in request['items']}
    items = result['items']
    if (not isinstance(items, list) or len(items) != len(expected_items)
            or any(not isinstance(r, dict) or set(r) != {'path', 'blob_id', 'classification', 'reason'}
                   for r in items)
            or any(not isinstance(r['path'], str) for r in items)
            or len({r['path'] for r in items}) != len(items)
            or {r['path'] for r in items} != set(expected_items)):
        raise ValueError('exact unique requested context paths required')
    changes, choices, judgments = [], {}, {}
    for row in items:
        if (row['blob_id'] != expected_items[row['path']]['blob_id']
                or row['classification'] not in ('relevant', 'unrelated', 'insufficient')
                or not isinstance(row['reason'], str) or not 1 <= len(row['reason'].strip()) <= 4000):
            raise ValueError('exact blob and explicit classification with source reason required')
        value = {'read_only': row['classification'] == 'relevant',
                 'relevant': row['classification'] == 'relevant',
                 'unrelated': row['classification'] == 'unrelated', 'blob_id': row['blob_id']}
        change = {'fact_id': fact(identity, 'context', row['path'], value)['id'],
                  'before': None, 'after': fact(identity, 'context', row['path'], value)}
        item_id = payload_digest(change)
        changes.append({'item_id': item_id, **change})
        choices[item_id] = 'unknown' if row['classification'] == 'insufficient' else 'approve'
        judgments[row['path']] = row['classification']
    batch = {'batch_sha256': payload_digest(changes), 'changes': changes}
    receipt_decisions({'format': 'review-delta-receipt/v1', 'batch_sha256': batch['batch_sha256'],
        'reviewer': result['reviewer'], 'source': result['source'],
        'independence': result['independence'], 'decisions': choices}, batch)
    return judgments


def recompute_noise(comparison, request, judgments):
    """Apply context truth to every compared arm; source/test scores stay frozen."""
    rows = [r for r in comparison['cases'] if r.get('cohort') == 'original' and r['status'] == 'compared']
    subject = next(r for r in rows if r['case_id'] == request['case_id'])
    if subject['reports_sha256']['r1_scheduling_fix'] != request['frozen_prediction']['sha256']:
        raise ValueError('comparison prediction differs from context request')
    if not set(judgments) <= set(subject['unknown_context']['r1_scheduling_fix']):
        raise ValueError('context return cannot reclassify an existing approved role')
    metrics = copy.deepcopy(comparison['original_metrics'])
    for key, values in metrics.items():
        if values.get('status') == 'role_incompatible':
            continue
        arm, _ = key.split('/', 1)
        unresolved = sum(len(r['unknown_context'][arm]) for r in rows)
        unrelated = sum(r['scores'][key]['unrelated_files'] for r in rows)
        current_unknown = set(subject['unknown_context'][arm])
        for path, judgment in judgments.items():
            if path not in current_unknown or judgment == 'insufficient':
                continue
            unresolved -= 1
            unrelated += judgment == 'unrelated'
        total = values['context_count']
        values.update(known_unrelated=unrelated, unclassified_context_count=unresolved,
            noise_ratio=unrelated / total if total and not unresolved else None,
            noise_ratio_lower_bound=unrelated / total if total else None,
            noise_ratio_upper_bound=(unrelated + unresolved) / total if total else None,
            upper_bound_no_increase=(unrelated + unresolved) * 95 <= 47 * total,
            noise_gate=unrelated * 95 <= 47 * total if not unresolved else 'unconfirmed')
    current = metrics['r1_scheduling_fix/shared_role_bridge']
    acceptance = {**comparison['acceptance'],
        'noise_upper_bound_not_above_S4': (current['known_unrelated'] + current['unclassified_context_count']) * 96
                                         <= 46 * current['context_count'],
        'noise_upper_bound_not_above_4b13e25': current['upper_bound_no_increase']}
    return {'original_metrics': metrics, 'acceptance': acceptance,
            'engineering_progress_passed': all(acceptance.values())}


def consume(root, request_ref, comparison_ref, result_ref=None):
    reader = BoundReader(root)
    request, comparison = reader.read(request_ref), reader.read(comparison_ref)
    # A request is not itself a response, even when its reviewer field is filled.
    input_ref = {**request['input'], 'path': str(Path(request_ref['path']).parent / request['input']['path'])}
    reader.read(input_ref, raw=True)
    prediction = reader.read(request['frozen_prediction'])
    if (prediction['run_id'] != request['case_id'] or prediction['baseline_commit'] != request['baseline_commit']
            or prediction.get('automatic_mutation_authorized') is not False
            or any(prediction.get(k) != [] for k in ('allowed_files', 'allowed_test_files', 'required_tests'))):
        raise ValueError('exact read-only prediction required')
    predicted = {r['path']: r['blob_id'] for r in prediction['files']}
    if (not 1 <= len(request['items']) <= 128 or len({r['path'] for r in request['items']}) != len(request['items'])
            or any(predicted.get(r['path']) != r['blob_id'] for r in request['items'])):
        raise ValueError('requested context must occur exactly in frozen prediction')
    judgments = {}
    result = reader.read(result_ref) if result_ref else None
    if result is not None:
        judgments = validate_return(request, request_ref['sha256'], result)
        response = reader.read(result['human_response'], raw=True)
        if not response.strip():
            raise ValueError('nonempty actual human response required')
    evaluated = recompute_noise(comparison, request, judgments)
    reader.verify()
    return {'format': 'investigation-context-review-consumption/v1',
        'status': 'independent_result_consumed' if result is not None else 'pending_independent_context_review',
        'request': request_ref, 'frozen_comparison': comparison_ref, 'independent_result': result_ref,
        'reviewer': result['reviewer'] if result is not None else None,
        'context_classifications': judgments, **evaluated,
        'predictions_rerun': False, 'responsibility_groups_changed': False,
        'test_evidence_changed': False, 'frozen_results_overwritten': False,
        'identity_basis': 'explicit human export attestation, not a cryptographic signature',
        'release_ready': False, 'prediction_input': False, 'automatic_mutation_authorized': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--request', required=True, help='relative path=SHA256')
    parser.add_argument('--comparison', required=True, help='relative path=SHA256')
    parser.add_argument('--result', help='relative path=SHA256 of an actual independent export')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    def ref(value):
        path, digest = value.rsplit('=', 1)
        return {'path': path, 'sha256': digest}
    result = consume(args.root, ref(args.request), ref(args.comparison), ref(args.result) if args.result else None)
    with args.output.open('x') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({'status': result['status'], 'engineering_progress_passed': result['engineering_progress_passed'],
                      'release_ready': False}))


if __name__ == '__main__':
    main()
