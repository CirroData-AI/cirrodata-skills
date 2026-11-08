"""Replace repeated forms with a frozen delta display; do not infer approval."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from evaluation.investigation_arms import BoundReader
from evaluation.operators.archive_v018_business_development import verify_inventory
from evaluation.operators.prepare_v018_consolidated_payloads import FIELDS, parse
from evaluation.review_batches import consume_batch, make_batch, render_batch


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def prepare(packet, output, repositories):
    sub = packet / 'review-submissions'
    pending = sub / '2026-11-08-clean-98c83ab-pending-v4'
    verify_inventory(pending)
    response = sub / '2026-11-08-clean-98c83ab-consolidated-response.md'
    raw = response.read_bytes()
    current = parse(raw.decode())
    rows = json.loads((pending / 'pending-payloads.json').read_bytes())['cases']
    def ref(path):
        return {'path': str(path.relative_to(packet)), 'sha256': sha(path)}
    bases = [ref(sub / '2026-11-08-context-approved-v1/structured-labels.json'),
             ref(sub / '2026-11-06-coverage-approved-v1/coverage.json'),
             ref(sub / '2026-11-06-personal-import-v2/summary-v9.json')]
    proposals, notes = [], []
    decisions = []
    for row in rows:
        cid = row['case_id']
        if cid not in current:
            raise ValueError('original review case disappeared')
        for key in ('classifications', 'proposed_groups', 'decision_kind'):
            if current[cid][key] != row[key]:
                raise ValueError('source proposal changed since v4; normalize only that change first')
        if row['proposed_source_payload']:
            proposals.append(ref(pending / row['proposed_source_payload']))
        draft_path = packet / 'review-requests/2026-11-08-clean-98c83ab-consolidated-v1/review-drafts.json'
        draft = next(r for r in json.loads(draft_path.read_bytes())['cases'] if r['case_id'] == cid)
        decision = {'supports_proposal': 'supports_responsibility_draft',
                    'rejects_proposal': 'rejects_responsibility_draft',
                    'evidence_insufficient': 'evidence_insufficient',
                    'baseline_not_applicable': 'baseline_not_applicable'}[current[cid]['decision_kind']]
        decisions.append({**{k: draft[k] for k in ('case_id', 'baseline_commit', 'input_sha256')},
                          'decision': decision})
        notes.append({'case_id': cid, 'decision_retained': current[cid]['decision_kind'],
            'coverage_prose_not_approved_or_auto_parsed': current[cid]['literal_fields'][FIELDS[7]],
            'limitations_retained': current[cid]['literal_fields'][FIELDS[9]],
            'prior_warnings_not_automatic_rejection': row['gaps'],
            'human_approval': None})
    output.mkdir(parents=True, exist_ok=False)
    write(output / 'case-decisions.proposal.json', {'format': 'review-case-proposals/v1', 'cases': decisions})
    proposals.append(ref(output / 'case-decisions.proposal.json'))
    batch = make_batch(BoundReader(packet), bases, proposals, repositories)
    write(output / 'batch.json', batch)
    state = consume_batch(BoundReader(packet), ref(output / 'batch.json'), repositories)
    write(output / 'pending-consumption.json', state)
    write(output / 'notes.json', {'status': 'retained_judgments_not_new_approvals', 'cases': notes,
        'coverage_proposals_generated': False, 'insufficient_promoted_to_positive': False})
    shutil.copyfile(Path(__file__), output / 'operator.py')
    with (output / 'response.original.md').open('xb') as handle:
        handle.write(raw)
    extra = ['\n## 本批保留的限制\n',
        '只审真正变化，不重复审六例既有职责及五例既有覆盖。未确认变化保持 unknown；其余开发不依赖本批批准。',
        '六项证据不足、两项基线不适用不转成正面标签；新领域尚未达标，不因流程改善声称质量通过。',
        '覆盖原文尚有 assistance 口径争议，不从中文自动生成覆盖批准或重分领域；现有五例覆盖照旧保留。',
        '#51062 同时存在 required 与建议改列 companion 的意见；该新职责判断应保留未知，直到语义明确。',
        '必要测试角色与 source-only top-5 的协议冲突仍保留；不会删测试来计算有利指标。',
        '详见 notes.json 的原文限制。旧 pending/确认表只作历史保留，不再要求逐张填写。\n']
    with (output / 'review-diff.md').open('x') as handle:
        handle.write(render_batch(batch) + '\n'.join(extra))
    write(output / 'binding.json', {'format': 'incremental-review-handoff/v1',
        'batch_sha256': batch['batch_sha256'], 'base_approvals': bases,
        'pending_v4_inventory': ref(pending / 'inventory.json'), 'response_sha256': hashlib.sha256(raw).hexdigest(),
        'source_labels_retained': len(state['labels']), 'coverage_labels_retained': len(state['coverage']),
        'changed_judgments': len(batch['changes']), 'new_approvals': 0,
        'prediction_input': False, 'quality_metrics_calculated': False, 'release_ready': False})
    if response.read_bytes() != raw:
        raise ValueError('human response changed during preparation')
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.iterdir()) if p.is_file()]})
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json'),
            'batch_sha256': batch['batch_sha256'], 'changed_judgments': len(batch['changes']),
            'old_source_labels_retained': len(state['labels']), 'old_coverage_labels_retained': len(state['coverage']),
            'new_approvals': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repo', action='append', required=True)
    args = parser.parse_args()
    repositories = {k: Path(v) for k, v in (r.split('=', 1) for r in args.repo)}
    print(json.dumps(prepare(args.packet.resolve(), args.output.resolve(), repositories)))
