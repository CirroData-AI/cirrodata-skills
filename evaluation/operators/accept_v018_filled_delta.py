"""Translate actual exact signatures into equivalent delta choices, never new scope."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from evaluation.investigation_arms import BoundReader
from evaluation.operators.archive_v018_business_development import verify_inventory
from evaluation.operators.prepare_v018_consolidated_payloads import parse, FIELDS
from evaluation.review_batches import (FLAGS, make_batch, consume_batch, render_batch,
                                      source_facts, payload_digest)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def parse_confirmations(text):
    signed, assistance = {}, {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if not line.startswith('| ') or len(cells) != 3 or not re.fullmatch(r'[\w.-]+', cells[0]):
            continue
        last = cells[2]
        if (not re.match(r'^支持(?:[（(·\s]|$)', last)
                or not re.search(r'\bgaotianpeng\b', last)
                or any(token in last for token in ('Agent', '未签署', '代核', '待本人', '非本人'))):
            continue
        hashes = re.findall(r'\b[a-f0-9]{64}\b', last)
        if len(hashes) != 1 or cells[0] in signed:
            raise ValueError('unique exact personal source signature required')
        signed[cells[0]] = hashes[0]
    for match in re.finditer(r'^### ([\w.-]+)\s*\n(.*?)(?=^### |^## |\Z)', text, re.M | re.S):
        value = re.search(r'^- 本人确认的 assistance（autonomous／assisted／证据不足）：([^\n]+)', match[2], re.M)
        if value and value[1].strip() in ('autonomous', 'assisted'):
            assistance[match[1]] = value[1].strip()
    return signed, assistance


def accept(packet, output, repositories):
    sub = packet / 'review-submissions'
    response = sub / '2026-11-08-clean-98c83ab-focused-confirmation.md'
    raw = response.read_bytes()
    signed, assistance = parse_confirmations(raw.decode())
    if len(signed) != 12 or len(assistance) != 7:
        raise ValueError('actual twelve source and seven assistance confirmations required')
    unified = sub / '2026-11-08-clean-98c83ab-consolidated-response.md'
    responses = parse(unified.read_text())
    frozen = sub / '2026-11-08-incremental-review-v2'
    verify_inventory(frozen)
    previous = json.loads((frozen / 'batch.json').read_bytes())
    pending = sub / '2026-11-08-clean-98c83ab-pending-v4'
    verify_inventory(pending)
    def ref(path):
        return {'path': str(path.relative_to(packet)), 'sha256': sha(path)}
    proposals, approved_facts, subjects, signature_evidence = [], {}, {}, []
    for cid, digest in signed.items():
        fields = responses[cid]['literal_fields']
        if fields[FIELDS[0]] != 'gaotianpeng' or any(fields[FIELDS[i]].strip() != '否' for i in (1, 2, 3)):
            raise ValueError('actual per-case independent assertions required')
        path = pending / 'payloads' / (cid + '.source.json')
        payload = json.loads(path.read_bytes())
        if payload_digest(payload) != digest:
            path = sub / '2026-11-08-clean-98c83ab-focused-confirmation-revisions' / (cid + '.source.json')
            payload = json.loads(path.read_bytes())
        if payload_digest(payload) != digest or payload['case_id'] != cid:
            raise ValueError('personal exact hash does not match original or explicit revised source')
        proposals.append(ref(path))
        approved_facts.update(source_facts(payload))
        subjects[cid] = {k: payload[k] for k in ('case_id', 'baseline_commit', 'input_sha256')}
        signature_evidence.append({'case_id': cid, 'canonical_payload_sha256': digest, 'payload': ref(path)})
    drafts = {r['case_id']: r for r in json.loads((packet /
        'review-requests/2026-11-08-clean-98c83ab-consolidated-v1/review-drafts.json').read_bytes())['cases']}
    partial = []
    for cid, value in assistance.items():
        fields = responses[cid]['literal_fields']
        if fields[FIELDS[0]] != 'gaotianpeng' or any(fields[FIELDS[i]].strip() != '否' for i in (1, 2, 3)):
            raise ValueError('actual independent assertions required for each confirmed field')
        identity = {k: drafts[cid][k] for k in ('case_id', 'baseline_commit', 'input_sha256')}
        partial.append({**identity, 'field': 'assistance', 'value': value})
    output.mkdir(parents=True, exist_ok=False)
    with (output / 'response.original.md').open('xb') as handle:
        handle.write(raw)
    write(output / 'partial-coverage.proposal.json', {'format': 'review-partial-coverage-proposals/v1', 'facts': partial})
    proposals += [ref(frozen / 'case-decisions.proposal.json'), ref(output / 'partial-coverage.proposal.json')]
    batch = make_batch(BoundReader(packet), previous['base_approvals'], proposals, repositories)
    write(output / 'batch.json', batch)
    choices = {}
    mapping = []
    for item in batch['changes']:
        value = item['after']
        if value is None:
            continue
        cid, field = value['subject']['case_id'], value['field']
        if field == 'case_decision':
            accepted = cid in signed and value['value'] == 'supports_responsibility_draft'
        elif field == 'coverage:assistance':
            accepted = cid in assistance and value['value'] == assistance[cid]
        else:
            accepted = approved_facts.get(item['fact_id']) == value
        if accepted:
            choices[item['item_id']] = 'approve'
            mapping.append({'item_id': item['item_id'], 'case_id': cid, 'field': field,
                'basis': 'exact_source_signature' if not field.startswith('coverage:') else 'explicit_field_confirmation'})
    receipt = {'format': 'review-delta-receipt/v1', 'batch_sha256': batch['batch_sha256'],
        'reviewer': 'gaotianpeng', 'source': 'explicit_human_response',
        'independence': dict.fromkeys(FLAGS, False), 'decisions': choices,
        'response': ref(output / 'response.original.md')}
    write(output / 'receipt.json', receipt)
    state = consume_batch(BoundReader(packet), ref(output / 'batch.json'), repositories, ref(output / 'receipt.json'))
    write(output / 'consumption.json', state)
    write(output / 'approved-anchor.json', {'format': 'review-delta-anchor/v1',
        'batch': ref(output / 'batch.json'), 'receipt': ref(output / 'receipt.json')})
    write(output / 'approval-mapping.json', {'exact_source_signatures': signature_evidence,
        'delta_mapping': mapping, 'unconfirmed_changes_not_approved': state['unknown_items'],
        'clucene_positive_label_created': False, 'full_coverage_inferred_from_assistance': False})
    with (output / 'review-diff.md').open('x') as handle:
        handle.write(render_batch(batch))
    shutil.copyfile(Path(__file__), output / 'operator.py')
    if response.read_bytes() != raw:
        raise ValueError('response changed during acceptance')
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.iterdir()) if p.is_file()]})
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json'),
        'exact_source_signatures': len(signed), 'explicit_assistance_fields': len(assistance),
        'approved_delta_items': len(state['approved_items']), 'unknown_delta_items': len(state['unknown_items']),
        'source_labels': len(state['labels']), 'complete_coverage_labels': len(state['coverage']),
        'quality_pass_inferred': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repo', action='append', required=True)
    args = parser.parse_args()
    repos = {k: Path(v) for k, v in (r.split('=', 1) for r in args.repo)}
    print(json.dumps(accept(args.packet.resolve(), args.output.resolve(), repos)))
