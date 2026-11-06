"""Append exact personal coverage approval and score unchanged frozen arms."""
import argparse
import copy
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import shutil

from evaluation.investigation_quality import evaluate, validate_coverage
from evaluation.operators.archive_v018_member_navigation import inventory
from evaluation.review_consumption import consume_reviews, payload_digest

ROOT = Path(__file__).resolve().parents[2]
PACKET = ROOT / 'evaluation/global-investigation-labels-v4'
SOURCE = PACKET / 'review-submissions/2026-11-06-personal-import-v2'
DRAFT = PACKET / 'review-requests/2026-11-06-coverage-v2'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def personal_reply(text, binding, summary_sha):
    def field(name):
        values = re.findall(r'^- ' + re.escape(name) + r'：(.*)$', text, re.M)
        if len(values) != 1 or not values[0].strip():
            raise ValueError('complete single personal field required: ' + name)
        return values[0].strip()
    reviewer = field('本人姓名')
    decision = field('本人结论（支持本节所列五例精确覆盖payload／部分支持并逐例说明／驳回／需修改）')
    signed_on = field('日期、例外或修订意见')
    if reviewer != 'gaotianpeng' or decision != '支持本节所列五例精确覆盖payload':
        raise ValueError('this importer accepts only the explicit five-case personal confirmation; partial or revised judgments need separate review')
    date.fromisoformat(signed_on)
    for digest in (binding['draft_sha256'], summary_sha, *binding['payload_hashes'].values()):
        if text.count(digest) != 1:
            raise ValueError('response exact draft, summary or payload hash binding missing/ambiguous')
    return {'reviewer': reviewer, 'decision': decision, 'signed_on': signed_on}


def accept(response, response_sha, output, repositories):
    if sha(response) != response_sha:
        raise ValueError('personal response hash drift')
    inventory(DRAFT)
    binding = read(DRAFT / 'binding.json')
    summary_path = SOURCE / 'summary-v9.json'
    summary_sha = sha(summary_path)
    draft = read(DRAFT / 'coverage-draft.json')
    assert sha(DRAFT / 'coverage-draft.json') == binding['draft_sha256']
    assert draft['summary_sha256'] == summary_sha and len(draft['cases']) == 5
    reply = personal_reply(response.read_text(), binding, summary_sha)
    consumption = consume_reviews(PACKET, summary_path, summary_sha,
        structured_path=SOURCE / 'structured-labels.json', structured_sha256=sha(SOURCE / 'structured-labels.json'),
        repositories=repositories)
    reviews = {r['case_id']: r for r in consumption['cases']}
    coverage = copy.deepcopy(draft)
    for row in coverage['cases']:
        cid = row['case_id']
        assert row['human_approval'] is None
        digest = payload_digest({k: v for k, v in row.items() if k != 'human_approval'})
        if digest != binding['payload_hashes'][cid]:
            raise ValueError('coverage payload differs from personally approved material')
        if reviews[cid]['reviewer'] != reply['reviewer'] or not reviews[cid]['independent_review']:
            raise ValueError('coverage approval does not match actual independently reviewed source roles')
        row['human_approval'] = {'reviewer': reply['reviewer'], 'independence_attested': True,
            'source': 'explicit_human_response', 'approved_payload_sha256': digest}
    validate_coverage(coverage, summary_sha, reviews)
    output = output.resolve()
    if not output.is_relative_to(PACKET.resolve()):
        raise ValueError('output outside evaluator packet')
    output.mkdir(parents=True, exist_ok=False)
    def write(name, value):
        with (output / name).open('x') as handle:
            handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    def ref(path):
        return {'path': str(path.relative_to(ROOT)), 'sha256': sha(path)}
    shutil.copyfile(response, output / 'source-response.md')
    write('approval-receipt.json', {'record_type': 'exact_five_case_personal_coverage_approval',
        **reply, 'source': 'user_confirmed_filled_personal_response_file',
        'source_response': ref(output / 'source-response.md'), 'source_response_sha256': response_sha,
        'draft': ref(DRAFT / 'coverage-draft.json'), 'draft_binding': ref(DRAFT / 'binding.json'),
        'summary': ref(summary_path), 'approved_case_ids': sorted(binding['payload_hashes']),
        'approved_payload_sha256': binding['payload_hashes'],
        'existing_personal_independence': 'exact source review summary-v9; no new attestation invented',
        'source_role_labels_modified': False, 'new_source_role_approvals': 0,
        'other_cases_approved': False, 'runtime_verified': False,
        'approval_authorizes_editing': False, 'approval_authorizes_release': False})
    write('coverage.json', coverage)
    write('coverage-consumption.json', {'summary_sha256': summary_sha,
        'approved_coverage_cases': sorted(validate_coverage(coverage, summary_sha, reviews)),
        'coverage_sha256': sha(output / 'coverage.json'), 'prediction_input': False})
    provenance = read(SOURCE / 'provenance.json')
    for path, expected_sha in provenance['evaluator_implementations_unchanged'].items():
        if sha(ROOT / path) != expected_sha:
            raise ValueError('frozen evaluator implementation changed')
    quality = evaluate(ROOT, PACKET, summary_path, summary_sha,
        ref(SOURCE / 'baseline.json'), ref(SOURCE / 'candidate.json'),
        ref(ROOT / 'evaluation/global-investigation-v1/thresholds-v1.json'),
        ref(ROOT / 'evaluation/global-investigation-v1/input-lock.json'),
        structured_path=SOURCE / 'structured-labels.json', structured_sha=sha(SOURCE / 'structured-labels.json'),
        coverage_ref=ref(output / 'coverage.json'), repositories=repositories)
    write('quality.json', quality)
    write('provenance.json', {'source_approval_summary': ref(summary_path),
        'source_role_labels': ref(SOURCE / 'structured-labels.json'),
        'baseline': ref(SOURCE / 'baseline.json'), 'candidate': ref(SOURCE / 'candidate.json'),
        'thresholds': ref(ROOT / 'evaluation/global-investigation-v1/thresholds-v1.json'),
        'evaluator_implementation_sha256': provenance['evaluator_implementations_unchanged'],
        'frozen_candidate_control_commit': provenance['frozen_candidate_control_commit'],
        'new_predictions_generated': False, 'old_quality_or_approvals_overwritten': False,
        'labels_entered_prediction_inputs': False, 'runtime_executed': False, 'release_ready': False})
    shutil.copyfile(Path(__file__), output / 'operator.py')
    write('inventory.json', {'files': [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size,
        'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return {key: quality[key] for key in ('independent_responses', 'structured_labels_verified',
        'scored_autonomous_cases', 'scored_assisted_cases', 'domain_counts', 'status', 'quality_metrics_calculated')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--response', type=Path, required=True)
    parser.add_argument('--response-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repo', action='append', required=True)
    args = parser.parse_args()
    repos = {commit: Path(path) for commit, path in (r.split('=', 1) for r in args.repo)}
    print(json.dumps(accept(args.response, args.response_sha256, args.output, repos), ensure_ascii=False))
