"""Append only complete personal approvals; preserve partial responses separately."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import shutil

from evaluation.review_consumption import consume_reviews, payload_digest
from evaluation.investigation_quality import evaluate

ROOT = Path(__file__).resolve().parents[2]
PACKET = ROOT / 'evaluation/global-investigation-labels-v4'
PRIOR = PACKET / 'review-submissions/2026-11-05-66024-kingstar158-approved-v2'
DRAFT = PACKET / 'review-requests/2026-11-06-clean-3e39b40-v1/pending-five-source-roles.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def fields(text, expected):
    """Read personal fields only, never the separate Agent-computed hash line."""
    result = {}
    for section in re.split(r'^### ', text, flags=re.M)[1:]:
        heading = section.splitlines()[0]
        ids = [cid for cid in expected if heading.endswith('：' + cid)]
        if len(ids) != 1 or ids[0] in result:
            raise ValueError('unknown or duplicate response heading')
        def field(name):
            matches = re.findall(r'^- ' + re.escape(name) + r'：(.*)$', section, re.M)
            if len(matches) != 1:
                raise ValueError('missing or duplicate personal field: ' + name)
            return matches[0].strip().strip('`')
        def boolean(value):
            return False if value in ('否', '没有') else True if value in ('是', '有') else None
        row = {'reviewer': field('审查者本人姓名'),
            'participated_in_localization': boolean(field('是否参与此例定位')),
            'participated_in_rule_changes': boolean(field('是否参与规则修改')),
            'prediction_rankings_viewed_before_conclusion': boolean(field('形成结论前是否看过预测排名')),
            'personal_payload_sha256': field('本人核对并确认的完整payload SHA256（仅支持时填写）'),
            'conclusion': field('结论（支持精确payload／驳回／证据不足／基线不适用）'),
            'date': field('确认日期')}
        row['supported'] = row['conclusion'] == 'gaotianpeng确认：支持精确payload（仅源码职责，不计Doris运行定位成功）'
        row['independence_complete'] = row['reviewer'] == 'gaotianpeng' and all(row[k] is False for k in (
            'participated_in_localization', 'participated_in_rule_changes', 'prediction_rankings_viewed_before_conclusion'))
        if row['personal_payload_sha256'] and row['personal_payload_sha256'] != expected[ids[0]]:
            raise ValueError('personal hash differs from exact pending payload')
        row['exact_approval_complete'] = (row['supported'] and row['independence_complete']
            and row['personal_payload_sha256'] == expected[ids[0]])
        result[ids[0]] = row
    if set(result) != set(expected):
        raise ValueError('incomplete response case inventory')
    return result


def accept(response, response_sha, output, repositories, prior_summary=None, summary_name='summary-v8.json'):
    if sha(response) != response_sha:
        raise ValueError('explicit response hash drift')
    pending = read(DRAFT)
    drafts = {r['case_id']: r for r in pending['rows']}
    for row in drafts.values():
        assert payload_digest(row['payload']) == row['payload_sha256'] and row['human_approval'] is None
    parsed = fields(response.read_text(), {cid: r['payload_sha256'] for cid, r in drafts.items()})
    complete = {cid for cid, row in parsed.items() if row['exact_approval_complete']}
    if not complete:
        raise ValueError('no complete exact personal approval; preserve partial response without importing')
    if not re.fullmatch(r'summary-v[1-9][0-9]*\.json', summary_name):
        raise ValueError('versioned summary filename required')
    prior_path = (prior_summary or PRIOR / 'summary-v7.json').resolve()
    if not prior_path.is_relative_to(PACKET.resolve()):
        raise ValueError('prior summary outside evaluator packet')
    prior_dir = prior_path.parent
    prior = read(prior_path)
    old_labels = read(prior_dir / 'structured-labels.json')
    prior_consumption = consume_reviews(PACKET, prior_path, sha(prior_path),
        structured_path=prior_dir / 'structured-labels.json', structured_sha256=sha(prior_dir / 'structured-labels.json'),
        repositories=repositories)
    existing_labels = {label['case_id']: label for label in old_labels['cases']}
    for cid in complete & set(existing_labels):
        expected_label = {**copy.deepcopy(drafts[cid]['payload']), 'human_approval': {
            'reviewer': parsed[cid]['reviewer'], 'independence_attested': True,
            'source': 'explicit_human_response', 'approved_payload_sha256': parsed[cid]['personal_payload_sha256']}}
        if existing_labels[cid] != expected_label:
            raise ValueError('existing exact approval differs; explicit supersession required')
    ready = complete - set(existing_labels)
    old_independent = {r['case_id'] for r in prior_consumption['cases'] if r['independent_review']}
    new_independent = {cid for cid, row in parsed.items() if row['independence_complete'] and row['supported']} - old_independent
    if not ready and not new_independent:
        raise ValueError('no new approval or independent response; do not duplicate historical counts')
    output = output.resolve()
    if not output.is_relative_to(PACKET):
        raise ValueError('output outside evaluator packet')
    output.mkdir(parents=True, exist_ok=False)
    def write(name, data):
        with (output / name).open('x') as handle:
            handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    def ref(path):
        return {'path': str(path.relative_to(PACKET)), 'sha256': sha(path)}
    shutil.copyfile(response, output / 'source-response.md')
    receipt = {'record_type': 'exact_personal_response_partial_import', 'recorded_on': '2026-11-06',
        'source': 'user_confirmed_personal_form_then_updated_file', 'source_response': ref(output / 'source-response.md'),
        'reviewer': 'gaotianpeng', 'parsed_cases': parsed, 'new_exact_payload_approvals': sorted(ready),
        'new_independent_case_responses': sorted(new_independent),
        'previous_exact_approvals_retained_without_recounting': sorted(complete & set(existing_labels)),
        'partial_cases_not_promoted_to_structured_labels': sorted(set(parsed) - complete),
        'previous_records_preserved': True, 'agent_hashes_used_as_personal_approval': False,
        'runtime_verified': False, 'coverage_approved': False,
        'approval_authorizes_editing': False, 'approval_authorizes_release': False}
    write('approval-receipt.json', receipt)
    records = copy.deepcopy(prior['records'])
    for cid in sorted(ready | new_independent):
        row = next(r for r in records if r['case_id'] == cid)
        decision = {'record_type': 'human_responsibility_review', 'recorded_on': parsed[cid]['date'],
            'case_id': cid, 'reviewer': 'gaotianpeng', 'decision': 'supports_responsibility_draft',
            'source': 'explicit_personal_response_file', 'source_submission': ref(output / 'source-response.md')['path'],
            'source_submission_sha256': response_sha, 'packet_sha256': prior['packet_sha256'],
            'supersedes_review_record': row['record'], 'supersedes_review_sha256': row['sha256'],
            'approved_payload_sha256': parsed[cid]['personal_payload_sha256'] if cid in ready else None,
            'approval_receipt': ref(output / 'approval-receipt.json'), 'previous_review_preserved': True,
            'runtime_verified': False, 'metric_eligible': False,
            'limitations': 'Source responsibility only; no Doris runtime, complete paired success, coverage, edit or release approval.',
            'approval_authorizes_editing': False, 'approval_authorizes_release': False}
        name = cid + '.review.json'
        write(name, decision)
        row.update(record=ref(output / name)['path'], sha256=sha(output / name), reviewer='gaotianpeng',
            independent_review=True, human_review_accepted=True, responsibility_draft_independently_approved=True,
            metric_eligible=False, independence_status='explicit_personal_response',
            reviewer_attribution_basis='new_personal_append_only_review',
            metric_eligibility_reason='coverage_and_complete_paired_labels_not_approved')
    attestations = copy.deepcopy(prior['independence_attestations'])
    if new_independent:
        write('new-personal-independence.json', {'record_type': 'human_review_independence_attestation',
            'recorded_on': '2026-11-06', 'reviewer': 'gaotianpeng', 'source': 'explicit_personal_response_file',
            'prior_summary': str(prior_path.relative_to(PACKET)), 'prior_summary_sha256': sha(prior_path),
            'packet_sha256': prior['packet_sha256'], 'affected_case_ids': sorted(new_independent),
            'independence_attested': True, 'participated_in_localization': False,
            'participated_in_rule_changes': False, 'prediction_rankings_viewed_before_conclusion': False,
            'source_response': ref(output / 'source-response.md'), 'runtime_verified': False,
            'approval_authorizes_editing': False, 'approval_authorizes_release': False})
        attestations.append(ref(output / 'new-personal-independence.json'))
    summary = {**copy.deepcopy(prior), 'recorded_on': '2026-11-06',
        'status': ('complete_five_personal_payloads_quality_still_blocked' if set(parsed) == complete
                   else 'partial_personal_import_quality_still_blocked'),
        'source_submission': str((output / 'source-response.md').relative_to(PACKET)),
        'source_submission_sha256': response_sha, 'supersedes_summary': str(prior_path.relative_to(PACKET)),
        'supersedes_summary_sha256': sha(prior_path), 'records': records,
        'independence_attestations': attestations,
        'independently_reviewed_responses': len(old_independent | new_independent),
        'new_case_responses': 0, 'previous_structured_labels_verified': len(old_labels['cases']),
        'new_exact_payload_approvals': len(ready)}
    write(summary_name, summary)
    labels = copy.deepcopy(old_labels['cases'])
    existing = {r['case_id'] for r in labels}
    if existing & ready:
        raise ValueError('do not silently replace an already-approved label')
    for cid in sorted(ready):
        labels.append({**copy.deepcopy(drafts[cid]['payload']), 'human_approval': {
            'reviewer': 'gaotianpeng', 'independence_attested': True,
            'source': 'explicit_human_response', 'approved_payload_sha256': drafts[cid]['payload_sha256']}})
    write('structured-labels.json', {'format': 'investigation-structured-labels/v1',
        'summary_sha256': sha(output / summary_name), 'cases': labels})
    consumption = consume_reviews(PACKET, output / summary_name, sha(output / summary_name),
        structured_path=output / 'structured-labels.json', structured_sha256=sha(output / 'structured-labels.json'), repositories=repositories)
    write('consumption.json', consumption)
    archived = ROOT / 'evaluation/evidence/0.18.0/clean-3e39b40-v1/quality'
    def rebase(value):
        if isinstance(value, list):
            return [rebase(v) for v in value]
        if not isinstance(value, dict):
            return value
        result = {}
        for key, item in value.items():
            if key == 'path':
                if item.startswith('control/'):
                    item = item.removeprefix('control/')
                elif item.startswith('investigation/evidence/'):
                    item = item.replace('investigation/evidence/', 'evaluation/evidence/0.18.0/clean-3e39b40-v1/investigation/', 1)
                else:
                    raise ValueError('unexpected archived arm reference')
                result[key] = item
            else:
                result[key] = rebase(item)
        return result
    for name in ('baseline', 'candidate'):
        write(name + '.json', rebase(read(archived / (name + '.json'))))
    def root_ref(path):
        return {'path': str(path.relative_to(ROOT)), 'sha256': sha(path)}
    # Product evaluator implementation must match the frozen clean replay, not a new algorithm.
    provenance = read(archived / 'provenance.json')
    for relative, expected_sha in provenance['implementations'].items():
        assert sha(ROOT / relative) == expected_sha
    quality = evaluate(ROOT, PACKET, output / summary_name, sha(output / summary_name),
        root_ref(output / 'baseline.json'), root_ref(output / 'candidate.json'),
        root_ref(ROOT / 'evaluation/global-investigation-v1/thresholds-v1.json'),
        root_ref(ROOT / 'evaluation/global-investigation-v1/input-lock.json'),
        structured_path=output / 'structured-labels.json', structured_sha=sha(output / 'structured-labels.json'), repositories=repositories)
    write('quality.json', quality)
    write('provenance.json', {'frozen_candidate_control_commit': provenance['control_commit'],
        'frozen_quality_archive': str(archived.relative_to(ROOT)),
        'previous_approval_summary': ref(prior_path), 'previous_labels': ref(prior_dir / 'structured-labels.json'),
        'evaluator_implementations_unchanged': provenance['implementations'],
        'new_predictions_generated': False, 'human_approvals_entered_predictions': False,
        'coverage_approved': False, 'runtime_executed': False, 'release_ready': False})
    shutil.copyfile(Path(__file__), output / 'operator.py')
    write('inventory.json', {'files': [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size,
        'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return {key: quality[key] for key in ('independent_responses', 'structured_labels_verified',
        'scored_autonomous_cases', 'scored_assisted_cases', 'status', 'quality_metrics_calculated')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--response', type=Path, required=True)
    parser.add_argument('--response-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--prior-summary', type=Path)
    parser.add_argument('--summary-name', default='summary-v8.json')
    parser.add_argument('--repo', action='append', required=True)
    args = parser.parse_args()
    repos = {commit: Path(path) for commit, path in (r.split('=', 1) for r in args.repo)}
    print(json.dumps(accept(args.response, args.response_sha256, args.output, repos, args.prior_summary, args.summary_name)))
