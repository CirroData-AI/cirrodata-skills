"""Development-only reconsumption of frozen arms and an unsigned delta batch."""
import argparse
import hashlib
import json
from pathlib import Path

from evaluation.investigation_quality import evaluate
from evaluation.review_consumption import consume_reviews


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(root, replay, output, repositories, accepted=False):
    packet = root / 'evaluation/global-investigation-labels-v4'
    summary = packet / 'review-submissions/2026-11-06-personal-import-v2/summary-v9.json'
    handoff = packet / ('review-submissions/2026-11-08-filled-delta-approved-v1' if accepted
                        else 'review-submissions/2026-11-08-incremental-review-v2')
    batch = handoff / 'batch.json'
    def packet_ref(path):
        return {'path': str(path.relative_to(packet)), 'sha256': sha(path)}
    def ref(path):
        return {'path': str(path.relative_to(replay)), 'sha256': sha(path)}
    arguments = {'repositories': repositories, 'review_batch_ref': packet_ref(batch)}
    if accepted:
        arguments['review_receipt_ref'] = packet_ref(handoff / 'receipt.json')
    consumed = consume_reviews(packet, summary, sha(summary), **arguments)
    quality = evaluate(replay, packet, summary, sha(summary),
        ref(replay / 'quality/baseline.json'), ref(replay / 'quality/candidate.json'),
        ref(replay / 'control/evaluation/global-investigation-v1/thresholds-v1.json'),
        ref(replay / 'control/evaluation/global-investigation-v1/input-lock.json'), **arguments)
    if (quality['status'] != 'blocked' or quality['quality_metrics_calculated']
            or quality['structured_labels_verified'] != (10 if accepted else 6)
            or quality['independent_responses'] != (17 if accepted else 13)
            or (not accepted and consumed['delta_review']['approved_items'])):
        raise ValueError('unsigned batch must preserve old approvals and missing quality, not promote itself')
    output.mkdir(parents=True, exist_ok=False)
    for name, value in (('consumption.json', consumed), ('quality.json', quality), ('scope.json', {
            'status': 'dirty_control_development_check_not_commit_bound_acceptance',
            'prediction_reports_regenerated': False, 'new_approvals': 0,
            'prior_labels_retained': 6, 'prior_independent_responses_retained': 13,
            'existing_explicit_confirmations_consumed': accepted,
            'original_cohort_source_labels': quality['structured_labels_verified'],
            'original_cohort_independent_responses': quality['independent_responses'],
            'source_input_or_doris_mutation': False, 'release_ready': False})):
        with (output / name).open('x') as handle:
            handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: quality[k] for k in ('status', 'structured_labels_verified',
        'independent_responses', 'scored_autonomous_cases', 'quality_metrics_calculated')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'replay', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--repo', action='append', required=True)
    parser.add_argument('--accepted', action='store_true')
    args = parser.parse_args()
    repos = {k: Path(v) for k, v in (r.split('=', 1) for r in args.repo)}
    check(args.root.resolve(), args.replay.resolve(), args.output.resolve(), repos, args.accepted)
