"""Append exact context approvals, retaining old roles, coverage and predictions."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import shutil

from evaluation.operators.archive_v018_business_development import verify_inventory
from evaluation.review_consumption import consume_reviews, payload_digest, validate_structured_label
from evaluation.investigation_quality import evaluate


ROOT = Path(__file__).resolve().parents[2]
PACKET = ROOT / 'evaluation/global-investigation-labels-v4'
PENDING = PACKET / 'review-submissions/2026-11-07-context-extension-pending-v1'
PRIOR = PACKET / 'review-submissions/2026-11-06-personal-import-v2'
QUESTION = ('五例新增上下文已规范化为待确认 payload。请 gaotianpeng 在包外回执 '
    'evaluation/global-investigation-labels-v4/review-submissions/2026-11-07-context-extension-response.md '
    '逐例核对新哈希并填写结论；不需要重做旧职责审查，原批准保留。')

# These are literal human form answers, not product routing or inferred approval.
# Their descriptive wording requires the separate explicit user confirmation.
DESCRIPTIVE_ANSWERS = {
    'issue-51008-distribution-column-length': '职责与 companion 未变；新增10项：只读1（Alter.java）、无关9；共14个 source_blobs。',
    'issue-51188-mysql-local-infile': '职责与 companion 未变；新增9项均无关；共15个 source_blobs。',
    'issue-66419-mysql-load-reserved-identifier': '职责与 companion 未变；新增9项均无关；共16个 source_blobs。',
    'community-68714-v1': '职责与 companion 未变；新增7项均无关；共30个 source_blobs。',
    'community-68749-v1': '职责与 companion 未变；新增8项：相关1（jsonb groovy）、只读1（DistributionDesc）、无关6；共16个 source_blobs。',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def parse_personal_response(text, pending, user_confirmation):
    if user_confirmation != '确认':
        raise ValueError('explicit confirmation of this filled form required')
    expected = {row['case_id']: row for row in pending['rows']}
    if set(expected) != set(DESCRIPTIVE_ANSWERS):
        raise ValueError('exact five-case context extension required')
    parsed = {}
    for section in re.split(r'^## ', text, flags=re.M)[1:]:
        cid = section.splitlines()[0].strip()
        if cid not in expected or cid in parsed:
            raise ValueError('unknown or duplicate personal response case')
        def field(name):
            values = re.findall(r'^- ' + re.escape(name) + r'：(.*)$', section, re.M)
            if len(values) != 1:
                raise ValueError('unique personal field required: ' + name)
            return values[0].strip().strip('`')
        reviewer = field('本人姓名')
        digest = field('本人独立重算的 payload SHA256')
        conclusion = field('结论（支持精确 payload／驳回／证据不足）')
        attestation = field('参与及排名声明（确认或修订）')
        if (reviewer != 'gaotianpeng' or digest != expected[cid]['payload_sha256']
                or conclusion not in ('支持精确 payload', '支持精确payload', DESCRIPTIVE_ANSWERS[cid])
                or attestation != '确认'):
            raise ValueError('personal hash/conclusion/independence confirmation incomplete: ' + cid)
        parsed[cid] = {'reviewer': reviewer, 'personal_payload_sha256': digest,
            'literal_conclusion': conclusion, 'participation_and_ranking_statement': attestation,
            'limitations_or_changes': field('限制／修订'),
            'approval_basis': 'filled_personal_fields_and_explicit_user_confirmation',
            'agent_note_used_as_approval': False}
    if set(parsed) != set(expected):
        raise ValueError('all five personal response sections required')
    return parsed


def rebase_arm(value):
    if isinstance(value, list):
        return [rebase_arm(item) for item in value]
    if not isinstance(value, dict):
        return value
    if set(value) == {'path', 'sha256'}:
        relative = value['path']
        if relative.startswith('control/evaluation/'):
            relative = relative.removeprefix('control/')
        elif relative.startswith('investigation/evidence/'):
            relative = relative.replace('investigation/evidence/',
                'evaluation/evidence/0.18.0/clean-5d18efb-v1/investigation/', 1)
        else:
            raise ValueError('unexpected archived arm reference: ' + relative)
        if sha(ROOT / relative) != value['sha256']:
            raise ValueError('archived prediction bytes changed during prefix-only rebase')
        return {**value, 'path': relative}
    return {key: rebase_arm(item) for key, item in value.items()}


def accept(response, expected_response_sha, output, repositories, user_confirmation):
    if sha(response) != expected_response_sha:
        raise ValueError('filled response bytes drift')
    if sha(PENDING / 'inventory.json') != '99ddcf891da979a3ac8c7b699d82f324e14ebd92e8fce4dac1b4d13174146792':
        raise ValueError('pending extension binding drift')
    verify_inventory(PENDING)
    pending = read(PENDING / 'pending-context-labels.json')
    if pending['human_approval'] is not None or pending['status'] != 'pending':
        raise ValueError('original pending packet must remain unsigned')
    parsed = parse_personal_response(response.read_text(), pending, user_confirmation)
    binding = read(PENDING / 'binding.json')
    if sha(PRIOR / 'structured-labels.json') != binding['old_structured_labels_sha256']:
        raise ValueError('old label file binding drift')
    summary = PRIOR / 'summary-v9.json'
    labels = read(PRIOR / 'structured-labels.json')
    before = consume_reviews(PACKET, summary, sha(summary), structured_path=PRIOR / 'structured-labels.json',
        structured_sha256=sha(PRIOR / 'structured-labels.json'), repositories=repositories)
    indexed = {label['case_id']: label for label in labels['cases']}
    replacements, supersessions = {}, []
    for row in pending['rows']:
        cid = row['case_id']
        old = indexed[cid]
        payload = copy.deepcopy(row['payload'])
        if (row['human_approval'] is not None or payload_digest(payload) != row['payload_sha256']
                or row['supersedes_only_after_explicit_exact_approval'] != old['human_approval']['approved_payload_sha256']):
            raise ValueError('context extension predecessor or payload drift')
        if len(payload['responsibility_groups']) != len(old['responsibility_groups']):
            raise ValueError('context extension cannot change responsibility alternatives')
        for group, previous in zip(payload['responsibility_groups'], old['responsibility_groups']):
            for key in ('required_files', 'required_companions'):
                if group[key] != previous[key]:
                    raise ValueError('necessary roles changed under context-only approval')
            if not set(previous['read_only_context']) <= set(group['read_only_context']):
                raise ValueError('old read-only classification removed')
        for key in ('relevant_context_paths', 'unrelated_paths'):
            if not set(old[key]) <= set(payload[key]):
                raise ValueError('old context classification removed')
        for key in ('case_id', 'baseline_commit', 'input_sha256'):
            if old[key] != payload[key]:
                raise ValueError('approved case identity drift')
        new = {**payload, 'human_approval': {'reviewer': 'gaotianpeng', 'independence_attested': True,
            'source': 'explicit_human_response', 'approved_payload_sha256': parsed[cid]['personal_payload_sha256']}}
        validate_structured_label(new, old, 'gaotianpeng', repositories)
        replacements[cid] = new
        supersessions.append({'case_id': cid, 'old_approval': old['human_approval'],
                              'new_approval': new['human_approval'], 'source_roles_unchanged': True})
    output = output.resolve()
    if not output.is_relative_to(PACKET.resolve()):
        raise ValueError('append-only output must remain inside evaluator packet')
    output.mkdir(parents=True, exist_ok=False)
    def write(name, value):
        with (output / name).open('x') as handle:
            handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    def ref(path):
        return {'path': str(path.resolve().relative_to(ROOT)), 'sha256': sha(path)}
    shutil.copyfile(response, output / 'source-response.md')
    write('confirmation.json', {'recorded_on': '2026-11-08', 'source': 'explicit_user_question_reply',
        'question': QUESTION, 'answer': user_confirmation, 'scope': 'filled_five_case_exact_context_payloads',
        'agent_note_is_not_personal_signature': True, 'runtime_approval': False, 'release_approval': False})
    write('approval-receipt.json', {'record_type': 'exact_context_extension_approval',
        'recorded_on': '2026-11-08', 'response': ref(output / 'source-response.md'),
        'explicit_confirmation': ref(output / 'confirmation.json'), 'parsed_personal_fields': parsed,
        'pending_inventory': ref(PENDING / 'inventory.json'), 'prior_summary': ref(summary),
        'prior_labels': ref(PRIOR / 'structured-labels.json'), 'supersessions': supersessions,
        'new_independent_case_responses': 0, 'new_source_role_labels': 0, 'extended_context_payloads': 5,
        'existing_coverage_unchanged': True, 'runtime_verified': False, 'approval_authorizes_editing': False,
        'approval_authorizes_release': False})
    write('structured-labels.json', {**labels, 'cases': [replacements.get(row['case_id'], row) for row in labels['cases']]})
    consumed = consume_reviews(PACKET, summary, sha(summary), structured_path=output / 'structured-labels.json',
        structured_sha256=sha(output / 'structured-labels.json'), repositories=repositories)
    if (consumed['independent_responses'] != before['independent_responses']
            or consumed['structured_labels_verified'] != before['structured_labels_verified']):
        raise ValueError('context-only extension cannot inflate source review counts')
    write('consumption.json', consumed)
    archived = ROOT / 'evaluation/evidence/0.18.0/clean-5d18efb-v1/quality'
    for name in ('baseline', 'candidate'):
        write(name + '.json', rebase_arm(read(archived / (name + '.json'))))
    implementations = read(archived / 'provenance.json')['evaluator_implementations']
    for relative, expected in implementations.items():
        if sha(ROOT / relative) != expected:
            raise ValueError('evaluator differs from frozen exact-control implementation')
    coverage = PACKET / 'review-submissions/2026-11-06-coverage-approved-v1/coverage.json'
    quality = evaluate(ROOT, PACKET, summary, sha(summary), ref(output / 'baseline.json'), ref(output / 'candidate.json'),
        ref(ROOT / 'evaluation/global-investigation-v1/thresholds-v1.json'),
        ref(ROOT / 'evaluation/global-investigation-v1/input-lock.json'), structured_path=output / 'structured-labels.json',
        structured_sha=sha(output / 'structured-labels.json'), coverage_ref=ref(coverage), repositories=repositories)
    write('quality.json', quality)
    if sha(response) != expected_response_sha:
        raise ValueError('filled response changed during import')
    write('provenance.json', {'frozen_prediction_control_commit': '5d18efb224fcf1652fc15809dafbe90a014e0886',
        'original_quality_archive': str(archived.relative_to(ROOT)), 'summary': ref(summary), 'coverage': ref(coverage),
        'evaluator_implementations_unchanged': implementations, 'operator_sha256': sha(Path(__file__)),
        'new_predictions_generated': False, 'historical_predictions_unchanged': True,
        'context_labels_used_during_prediction': False, 'new_source_roles_or_coverage_approved': False,
        'formal_new_development_code_acceptance': False, 'runtime_executed': False, 'release_ready': False})
    shutil.copyfile(Path(__file__), output / 'operator.py')
    write('inventory.json', {'files': [{'path': str(path.relative_to(output)), 'size_bytes': path.stat().st_size,
        'sha256': sha(path)} for path in sorted(output.rglob('*')) if path.is_file()]})
    return {key: quality[key] for key in ('status', 'independent_responses', 'structured_labels_verified',
        'scored_autonomous_cases', 'scored_assisted_cases', 'quality_metrics_calculated')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--response', type=Path, required=True)
    parser.add_argument('--response-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--user-confirmation', choices=['确认'], required=True)
    parser.add_argument('--repo', action='append', required=True)
    args = parser.parse_args()
    repos = {commit: Path(path) for commit, path in (row.split('=', 1) for row in args.repo)}
    print(json.dumps(accept(args.response, args.response_sha256, args.output, repos, args.user_confirmation)))
