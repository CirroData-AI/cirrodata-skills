"""Evaluator-only stable approvals and bounded, once-per-batch delta review.

No prediction/control commit is part of a truth subject. An exact source tree
or issue-input change IS a new subject; approvals must never migrate to it.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import re

from evaluation.investigation_arms import BoundReader
from evaluation.review_consumption import payload_digest, validate_source_payload, validate_structured_label, consume_reviews


SUBJECT = ('case_id', 'baseline_commit', 'input_sha256')
COVERAGE = ('domain', 'problem_family', 'without_dedicated_path_rule', 'cross_layer', 'assistance', 'basis')
FLAGS = ('participated_in_localization', 'participated_in_rule_changes',
         'prediction_rankings_viewed_before_conclusion')


def subject(row):
    value = {k: row[k] for k in SUBJECT}
    if (not isinstance(value['case_id'], str) or not re.fullmatch(r'[\w.-]{1,128}', value['case_id'])
            or not re.fullmatch(r'[a-f0-9]{40}', value['baseline_commit'])
            or not re.fullmatch(r'[a-f0-9]{64}', value['input_sha256'])):
        raise ValueError('exact case/input/tree subject required')
    return value


def fact(identity, field, path, value):
    key = {'subject': identity, 'field': field, 'path': path}
    return {'id': payload_digest(key), **key, 'value': copy.deepcopy(value)}


def source_facts(payload):
    identity = subject(payload)
    necessary = {p for g in payload['responsibility_groups']
                 for p in g['required_files'] + g['required_companions']}
    groups = [{'required_files': sorted(g['required_files']),
               'required_companions': sorted(g['required_companions'])}
              for g in payload['responsibility_groups']]
    groups.sort(key=payload_digest)
    rows = [fact(identity, 'responsibilities', None, {'groups': groups,
        'source_blobs': {p: payload['source_blobs'][p] for p in sorted(necessary)}})]
    read_only = {p for g in payload['responsibility_groups'] for p in g['read_only_context']}
    relevant, unrelated = set(payload['relevant_context_paths']), set(payload['unrelated_paths'])
    # Redundant ordinary context on a necessary file adds no new judgment.
    for path in sorted((read_only | relevant | unrelated) - necessary):
        rows.append(fact(identity, 'context', path, {
            'read_only': path in read_only, 'relevant': path in relevant,
            'unrelated': path in unrelated, 'blob_id': payload['source_blobs'][path]}))
    return {r['id']: r for r in rows}


def coverage_facts(payload):
    identity = subject(payload)
    for key in COVERAGE:
        validate_coverage_value(key, payload[key])
    rows = [fact(identity, 'coverage:' + key, None, payload[key]) for key in COVERAGE]
    return {r['id']: r for r in rows}


def validate_coverage_value(key, value):
    from evaluation.investigation_quality import DOMAINS
    valid = ((key == 'domain' and value in DOMAINS)
             or (key == 'assistance' and value in ('autonomous', 'assisted'))
             or (key in ('without_dedicated_path_rule', 'cross_layer') and type(value) is bool)
             or (key in ('problem_family', 'basis') and isinstance(value, str)
                 and 1 <= len(value) <= (128 if key == 'problem_family' else 2000)))
    if not valid:
        raise ValueError('bounded explicit coverage fact required')


def case_review_facts(payload):
    if set(payload) != {*SUBJECT, 'decision'} or payload['decision'] not in (
            'supports_responsibility_draft', 'rejects_responsibility_draft',
            'evidence_insufficient', 'baseline_not_applicable'):
        raise ValueError('explicit bounded case review decision required')
    row = fact(subject(payload), 'case_decision', None, payload['decision'])
    return {row['id']: row}


def category(field):
    return 'coverage' if field.startswith('coverage:') else 'case_review' if field == 'case_decision' else 'source'


def legacy_coverage(row):
    if set(row) != {*SUBJECT, *COVERAGE, 'summary_sha256', 'human_approval'}:
        raise ValueError('legacy coverage fields invalid')
    approval = row['human_approval']
    payload = {k: v for k, v in row.items() if k != 'human_approval'}
    if (not isinstance(approval, dict) or set(approval) != {
            'reviewer', 'independence_attested', 'source', 'approved_payload_sha256'}
            or not approval['reviewer'] or approval['independence_attested'] is not True
            or approval['source'] != 'explicit_human_response'
            or approval['approved_payload_sha256'] != payload_digest(payload)):
        raise ValueError('legacy coverage exact approval required')
    return coverage_facts(payload)


def load_base(reader, references, repositories, depth=0):
    if depth > 32:
        raise ValueError('review approval ancestry budget exceeded')
    facts, proofs = {}, {}
    if not isinstance(references, list) or len(references) > 16:
        raise ValueError('bounded base approval references required')
    for reference in references:
        data = reader.read(reference)
        if data.get('record_type') == 'responsibility_review_submission_effective_summary':
            reviewed = consume_reviews(reader.root, reader.root / reference['path'], reference['sha256'])
            for row in reviewed['cases']:
                if not row['independent_review']:
                    continue
                for key, value in case_review_facts({**subject(row), 'decision': row['decision']}).items():
                    if key in facts and facts[key] != value:
                        raise ValueError('conflicting approved bases require explicit resolution')
                    facts[key] = value
                    proofs.setdefault(key, []).append({'kind': 'legacy_independent_case_review',
                        'artifact': reference, 'reviewer': row['reviewer']})
            continue
        if data.get('format') == 'review-delta-anchor/v1':
            if set(data) != {'format', 'batch', 'receipt'}:
                raise ValueError('approval anchor fields invalid')
            state = consume_batch(reader, data['batch'], repositories, data['receipt'], _depth=depth + 1)
            for key, value in state['approved_facts'].items():
                if key in facts and facts[key] != value:
                    raise ValueError('conflicting approved bases require explicit resolution')
                facts[key] = value
                proofs.setdefault(key, []).extend(state['fact_approval_provenance'][key])
            continue
        if data.get('format') not in ('investigation-structured-labels/v1', 'investigation-quality-coverage/v1'):
            raise ValueError('only explicit legacy source/coverage approvals can seed state')
        for row in data['cases']:
            if data['format'] == 'investigation-structured-labels/v1':
                validate_structured_label(row, subject(row), row['human_approval']['reviewer'], repositories)
                proposed = source_facts(row)
            else:
                proposed = legacy_coverage(row)
            for key, value in proposed.items():
                if key in facts and facts[key] != value:
                    raise ValueError('conflicting approved bases require explicit resolution')
                facts[key] = value
                proofs.setdefault(key, []).append({'kind': 'legacy_exact_approval', 'artifact': reference,
                    'reviewer': row['human_approval']['reviewer'],
                    'approved_payload_sha256': row['human_approval']['approved_payload_sha256']})
    return facts, proofs


def load_proposals(reader, references, repositories):
    facts, subjects = {}, set()
    if not isinstance(references, list) or len(references) > 64:
        raise ValueError('bounded proposal references required')
    for reference in references:
        data = reader.read(reference)
        if data.get('format') == 'review-partial-coverage-proposals/v1':
            partial = {}
            for row in data['facts']:
                if set(row) != {*SUBJECT, 'field', 'value'} or row['field'] not in COVERAGE:
                    raise ValueError('partial coverage cannot smuggle source roles or approval')
                validate_coverage_value(row['field'], row['value'])
                item = fact(subject(row), 'coverage:' + row['field'], None, row['value'])
                if item['id'] in facts or item['id'] in partial:
                    raise ValueError('duplicate partial coverage fact')
                partial[item['id']] = item
            facts.update(partial)
            # A partial proposal does not request removal/reapproval of other
            # already approved coverage fields.
            subjects.update((payload_digest(v['subject']), 'partial:' + v['field']) for v in partial.values())
            continue
        if data.get('format') == 'review-case-proposals/v1':
            rows = [(row, case_review_facts(row)) for row in data['cases']]
        elif data.get('format') == 'review-coverage-proposals/v1':
            rows = [(row, coverage_facts(row)) for row in data['cases']]
        else:
            validate_source_payload(data, subject(data), repositories)
            rows = [(data, source_facts(data))]
        for row, proposed in rows:
            identity = subject(row)
            kind = category(next(iter(proposed.values()))['field'])
            key = (payload_digest(identity), kind)
            if key in subjects:
                raise ValueError('duplicate proposal subject/category')
            subjects.add(key)
            if set(facts) & set(proposed):
                raise ValueError('overlapping proposal facts require explicit resolution')
            facts.update(proposed)
    return facts, subjects


def make_batch(reader, bases, proposals, repositories, _depth=0):
    before, _ = load_base(reader, bases, repositories, _depth)
    after, subjects = load_proposals(reader, proposals, repositories)
    changes = []
    for key in sorted(set(before) | set(after)):
        old, new = before.get(key), after.get(key)
        sample = new or old
        selected_subject = payload_digest(sample['subject'])
        if (not any((selected_subject, kind) in subjects for kind in
                    (category(sample['field']), 'partial:' + sample['field'])) or old == new):
            continue
        item = {'fact_id': key, 'before': old, 'after': new}
        changes.append({'item_id': payload_digest(item), **item})
    if len(changes) > 4096:
        raise ValueError('review delta budget exceeded')
    reader.verify()
    payload = {'format': 'review-delta-batch/v1', 'base_approvals': bases, 'proposals': proposals,
        'changes': changes, 'permission_scope': 'evaluation_labels_only',
        'unknown_is_not_approval': True}
    return {**payload, 'batch_sha256': payload_digest(payload)}


def receipt_decisions(receipt, batch):
    if receipt is None:
        return {}
    required = {'format', 'batch_sha256', 'reviewer', 'source', 'independence', 'decisions'}
    if not required <= set(receipt) or set(receipt) - required - {'response'}:
        raise ValueError('batch receipt fields invalid')
    if (receipt['format'] != 'review-delta-receipt/v1' or receipt['batch_sha256'] != batch['batch_sha256']
            or not isinstance(receipt['reviewer'], str) or not 1 <= len(receipt['reviewer']) <= 128
            or receipt['source'] != 'explicit_human_response'
            or not isinstance(receipt['independence'], dict) or set(receipt['independence']) != set(FLAGS)
            or any(receipt['independence'][key] is not False for key in FLAGS)):
        raise ValueError('exact frozen batch and actual independent human response required')
    choices = receipt['decisions']
    ids = {r['item_id'] for r in batch['changes']}
    if (not isinstance(choices, dict) or not set(choices) <= ids
            or any(v not in ('approve', 'reject', 'unknown') for v in choices.values())):
        raise ValueError('bounded known delta choices required')
    return choices


def render_batch(batch):
    """Derived display: people judge deltas, software binds IDs and hashes."""
    lines = ['# 增量复核批次（仅变化项）', '',
        '既有批准保留，不要求重签。此页不是待填表格，也不会自动批准任何内容。',
        '审查者只需确认本批支持哪些变化；可按案例或变化项说明驳回、证据不足或暂不判断。',
        '系统负责登记精确哈希及选择范围；不需要人工复制 payload 哈希或填写 JSON。',
        '确认只授权评估标签，不授权编辑、执行、运行成功或发布。人工结论仍可被后续证据修正。', '',
        '冻结批次 SHA256：`' + batch['batch_sha256'] + '`。',
        '变化项数量：' + str(len(batch['changes'])) + '；未列出的既有判断无需再次确认。', '']
    by_case = {}
    for item in batch['changes']:
        identity = (item['after'] or item['before'])['subject']
        by_case.setdefault(identity['case_id'], []).append(item)
    for cid, items in sorted(by_case.items()):
        lines += ['## ' + cid, '']
        for item in items:
            sample = item['after'] or item['before']
            lines += ['### ' + sample['field'] + ('：' + sample['path'] if sample['path'] else ''), '',
                '变化项 `' + item['item_id'] + '`；准确基线 `' + sample['subject']['baseline_commit'] + '`。', '']
            for name, value in (('原批准', item['before']), ('待判断', item['after'])):
                lines += [name + '：', '```json',
                          json.dumps(value['value'], ensure_ascii=False, indent=2) if value else 'null', '```', '']
    if not batch['changes']:
        lines += ['无新增或有争议的变化，不需要人工确认。', '']
    return '\n'.join(lines)


def project_sources(facts, repositories):
    by_case, result = {}, {}
    for row in facts.values():
        if row['field'].startswith('coverage:'):
            continue
        by_case.setdefault(payload_digest(row['subject']), []).append(row)
    for rows in by_case.values():
        roles = [r for r in rows if r['field'] == 'responsibilities']
        if not roles:
            continue
        role = roles[0]
        payload = {**role['subject'], 'responsibility_groups': [
            {**g, 'read_only_context': []} for g in role['value']['groups']],
            'source_blobs': copy.deepcopy(role['value']['source_blobs']),
            'relevant_context_paths': [], 'unrelated_paths': []}
        for row in rows:
            if row['field'] != 'context':
                continue
            path, value = row['path'], row['value']
            payload['source_blobs'][path] = value['blob_id']
            if value['read_only']:
                payload['responsibility_groups'][0]['read_only_context'].append(path)
            if value['relevant']:
                payload['relevant_context_paths'].append(path)
            if value['unrelated']:
                payload['unrelated_paths'].append(path)
        validate_source_payload(payload, role['subject'], repositories)
        cid = payload['case_id']
        if cid in result:
            raise ValueError('multiple exact baselines/inputs for one case must be evaluated separately')
        result[cid] = payload
    return result


def consume_batch(reader, batch_ref, repositories, receipt_ref=None, _depth=0):
    batch = reader.read(batch_ref)
    cache = getattr(reader, '_review_batch_cache', None)
    if cache is None:
        cache = reader._review_batch_cache = {}
    cache_key = payload_digest({'batch': batch_ref, 'receipt': receipt_ref,
        'repositories': {k: str(Path(v).resolve()) for k, v in repositories.items()}})
    if cache_key in cache:
        if receipt_ref:
            reader.read(receipt_ref)
        reader.verify()
        project_sources(cache[cache_key]['approved_facts'], repositories)
        return copy.deepcopy(cache[cache_key])
    expected = make_batch(reader, batch['base_approvals'], batch['proposals'], repositories, _depth)
    if batch != expected:
        raise ValueError('frozen batch changed or delta does not match approved base/proposals')
    facts, proofs = load_base(reader, batch['base_approvals'], repositories, _depth)
    receipt = reader.read(receipt_ref) if receipt_ref else None
    decisions = receipt_decisions(receipt, batch)
    if receipt and receipt.get('response'):
        reader.read(receipt['response'], raw=True)
    unknown, rejected, approved = [], [], []
    for item in batch['changes']:
        choice = decisions.get(item['item_id'], 'unknown')
        if choice != 'approve':
            (rejected if choice == 'reject' else unknown).append(item['item_id'])
            continue
        key = item['fact_id']
        if item['after'] is None:
            facts.pop(key, None)
            proofs.pop(key, None)
        else:
            facts[key] = item['after']
            proofs[key] = [{'kind': 'independent_batch_delta', 'batch': batch_ref,
                           'receipt': receipt_ref, 'item_id': item['item_id'],
                           'reviewer': reader.read(receipt_ref)['reviewer']}]
        approved.append(item['item_id'])
    labels = project_sources(facts, repositories)
    coverage = {}
    for row in facts.values():
        if row['field'].startswith('coverage:'):
            key = payload_digest(row['subject'])
            coverage.setdefault(key, {**row['subject']})[row['field'].split(':', 1)[1]] = row['value']
    coverage_rows = [r for r in coverage.values() if set(r) == {*SUBJECT, *COVERAGE}]
    for row in coverage_rows:
        coverage_facts(row)
    if len({r['case_id'] for r in coverage_rows}) != len(coverage_rows):
        raise ValueError('coverage for multiple baselines must be evaluated separately')
    coverage = {r['case_id']: r for r in coverage_rows}
    case_reviews = {}
    for key, row in facts.items():
        if row['field'] != 'case_decision':
            continue
        cid = row['subject']['case_id']
        if cid in case_reviews:
            raise ValueError('case reviews for multiple baselines must be evaluated separately')
        case_reviews[cid] = {**row['subject'], 'decision': row['value'],
                            'reviewer': proofs[key][-1]['reviewer'], 'approval_provenance': proofs[key]}
    unresolved = {cid: [] for cid in labels}
    for item in batch['changes']:
        if item['item_id'] in unknown:
            cid = (item['after'] or item['before'])['subject']['case_id']
            unresolved.setdefault(cid, []).append(item['item_id'])
    reader.verify()
    result = {'format': 'review-delta-consumption/v1', 'batch_sha256': batch['batch_sha256'],
        'labels': labels, 'coverage': coverage, 'case_reviews': case_reviews, 'fact_approval_provenance': proofs,
        'approved_facts': facts,
        'approved_items': approved, 'unknown_items': unknown, 'rejected_items': rejected,
        'unresolved_by_case': unresolved, 'prior_approvals_preserved': True,
        'quality_metrics_calculated': False, 'release_ready': False,
        'prediction_input': False, 'allowed_files': [], 'required_tests': [],
        'automatic_mutation_authorized': False}
    cache[cache_key] = copy.deepcopy(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('freeze', 'consume'))
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--base', action='append', default=[], help='relative path=SHA256')
    parser.add_argument('--proposal', action='append', default=[], help='relative path=SHA256')
    parser.add_argument('--batch', help='relative path=SHA256')
    parser.add_argument('--receipt', help='relative path=SHA256; omit to retain unknown')
    parser.add_argument('--repo', action='append', default=[], help='exact commit=clean checkout')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--report', type=Path, help='derived human-readable differences; no form to fill')
    args = parser.parse_args()
    if args.report and args.mode != 'freeze':
        parser.error('--report is only available for freeze')
    def reference(value):
        path, sha = value.rsplit('=', 1)
        return {'path': path, 'sha256': sha}
    reader = BoundReader(args.root)
    repositories = {k: Path(v) for k, v in (r.split('=', 1) for r in args.repo)}
    if args.mode == 'freeze':
        result = make_batch(reader, [reference(r) for r in args.base],
                            [reference(r) for r in args.proposal], repositories)
    else:
        result = consume_batch(reader, reference(args.batch), repositories,
                               reference(args.receipt) if args.receipt else None)
    with args.output.open('x') as handle:
        handle.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    if args.report:
        with args.report.open('x') as handle:
            handle.write(render_batch(result))
    print(json.dumps({'output': str(args.output), 'batch_sha256': result['batch_sha256'],
                      'new_approval_inferred': False}))


if __name__ == '__main__':
    main()
