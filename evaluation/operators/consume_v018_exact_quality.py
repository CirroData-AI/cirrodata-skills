"""Reconsume actual approvals against an exact clean candidate; never approve drafts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(root, expected, repositories):
    control = root / 'control'
    def clean():
        assert subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip() == expected
        assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all'])
    clean()
    sys.path.insert(0, str(control))
    os.environ['CIRRODATA_SKILLS_ROOT'] = str(control)
    from evaluation.investigation_quality import evaluate
    from evaluation.review_consumption import consume_reviews
    from evaluation.paired_review import prepare_paired_review
    output = root / 'quality'
    output.mkdir(exist_ok=False)
    def write(path, value):
        with path.open('x') as handle:
            handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    def ref(path):
        return {'path': str(path.relative_to(root)), 'sha256': sha(path)}
    packet = control / 'evaluation/global-investigation-labels-v4'
    approved = packet / 'review-submissions/2026-11-05-66024-kingstar158-approved-v2'
    summary = approved / 'summary-v7.json'
    labels = approved / 'structured-labels.json'
    baseline = json.loads((control / 'evaluation/evidence/0.18.0/clean-570fb18-v1/quality/baseline.json').read_bytes())
    write(output / 'baseline.json', baseline)
    evidence = root / 'investigation/evidence'
    candidate = {'format': 'investigation-evaluation-arm/v1', 'arm': 'candidate', 'cases': {}}
    for cid, previous in baseline['cases'].items():
        candidate['cases'][cid] = {'control_commit': expected, 'input': previous['input'],
            'contract': ref(evidence / (cid + '.contract.json')),
            'report': ref(evidence / (cid + '.report.json')),
            'result': ref(evidence / (cid + '.result.json')), 'outcome': 'report_produced',
            'provenance': {'summary': ref(evidence / 'summary.json'), 'inventory': ref(evidence / 'inventory.json')}}
    write(output / 'candidate.json', candidate)
    consumption = consume_reviews(packet, summary, sha(summary), structured_path=labels,
        structured_sha256=sha(labels), repositories=repositories)
    write(output / 'review-consumption.json', consumption)
    quality = evaluate(root, packet, summary, sha(summary), ref(output / 'baseline.json'),
        ref(output / 'candidate.json'), ref(control / 'evaluation/global-investigation-v1/thresholds-v1.json'),
        ref(control / 'evaluation/global-investigation-v1/input-lock.json'), structured_path=labels,
        structured_sha=sha(labels), repositories=repositories)
    write(output / 'quality.json', quality)
    paired = prepare_paired_review(root, packet, summary, sha(summary),
        ref(output / 'baseline.json'), ref(output / 'candidate.json'))
    write(output / 'paired-review-work.json', paired)
    clean()
    implementations = {str(path.relative_to(control)): sha(path) for path in (
        control / 'evaluation/investigation_quality.py', control / 'evaluation/investigation_arms.py',
        control / 'evaluation/review_consumption.py', control / 'evaluation/paired_review.py')}
    write(output / 'provenance.json', {'control_commit': expected, 'control_worktree_clean': True,
        'orchestrator_sha256': sha(Path(__file__)), 'implementations': implementations,
        'review_summary': ref(summary), 'approved_labels': ref(labels),
        'candidate': ref(output / 'candidate.json'), 'baseline': ref(output / 'baseline.json'),
        'quality': ref(output / 'quality.json'), 'paired_review_work': ref(output / 'paired-review-work.json'),
        'new_human_approvals_created': False, 'prediction_input': False,
        'runtime_executed': False, 'automatic_mutation_authorized': False})
    print(json.dumps({key: quality[key] for key in ('status', 'structured_labels_verified',
        'scored_autonomous_cases', 'scored_assisted_cases', 'quality_metrics_calculated')}, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--expected', required=True)
    parser.add_argument('--repo', action='append', required=True)
    args = parser.parse_args()
    repositories = {}
    for value in args.repo:
        commit, path = value.split('=', 1)
        if commit in repositories:
            raise ValueError('duplicate repository baseline')
        repositories[commit] = Path(path).resolve()
    run(args.root.resolve(), args.expected, repositories)
