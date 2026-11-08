"""Append provenance corrections without rewriting reviews, predictions or approvals."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from evaluation.operators.archive_v018_business_development import verify_inventory
from evaluation.operators.build_v018_consolidated_review import arm_availability
from evaluation.operators.prepare_v018_consolidated_payloads import FIELDS, PACK_SHA, parse
from evaluation.review_consumption import payload_digest


SUBMISSIONS = 'evaluation/global-investigation-labels-v4/review-submissions/'
PACKET = 'evaluation/global-investigation-labels-v4/review-requests/2026-11-08-clean-98c83ab-consolidated-v1'
PENDING = SUBMISSIONS + '2026-11-08-clean-98c83ab-pending-v4'
RESPONSE = SUBMISSIONS + '2026-11-08-clean-98c83ab-consolidated-response.md'
MAIN = 'evaluation/evidence/0.18.0/clean-98c83ab-v1'
EXT = 'evaluation/evidence/0.18.0/clean-98c83ab-extensions-v1/committed-arms'
OLD_EXT = 'evaluation/evidence/0.18.0/historical-extension-baselines-v1/original-control-arms'
DEPENDENCY = 'evaluation/evidence/0.18.0/auth-and-dependency-source-chains-v2'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ref(root, path):
    return {'path': str(path.relative_to(root)), 'sha256': sha(path)}


def checked_path(root, relative):
    path = root / relative
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('bound path escapes archive')
    return path


def portable_read(archive, bindings, reference):
    matches = [row for row in bindings if row['original_relative_path'] == reference['path']
               and row['sha256'] == reference['sha256']]
    if not matches:
        raise ValueError('bound material missing')
    if len({row['archive_path'] for row in matches}) != 1:
        raise ValueError('ambiguous portable binding')
    path = checked_path(archive, matches[0]['archive_path'])
    if sha(path) != reference['sha256'] or path.stat().st_size != matches[0]['size_bytes']:
        raise ValueError('bound material hash/size drift')
    return path


def input_facts(input_path, contract, result, report, outcome=None):
    """Report reproducible facts; never infer independence or success from absence."""
    input_sha = sha(input_path)
    if result is not None and result['input_sha256'] != input_sha:
        raise ValueError('result/frozen input mismatch')
    if contract is not None and input_sha not in {e['sha256'] for e in contract['evidence']}:
        raise ValueError('contract/frozen input mismatch')
    query = contract['query'] if contract else None
    return {
        'input_sha256': input_sha,
        'query': query,
        'query_source_path_mentions': sorted(set(re.findall(
            r'(?:be|fe|regression-test)/[\w./-]+', query or ''))),
        'source_policy': contract.get('source_policy') if contract else None,
        'labels_consumed_receipt': result.get('labels_consumed') if result else None,
        'result_receipt_present': result is not None,
        'result_outcome': result['outcome'] if result else outcome,
        'report_present': report is not None,
        'assistance': None,
        'human_approval': None,
        'limits': ['No external human conduct inferred from absence of hints in bound inputs.',
                   'Post-prediction evaluator source reading is not predictor input assistance.',
                   'No clue is counted as confirmed root cause or runtime success.'],
    }


def audit(root, output, confirmation):
    packet, pending = root / PACKET, root / PENDING
    response = root / RESPONSE
    if sha(packet / 'inventory.json') != PACK_SHA:
        raise ValueError('consolidated source packet drift')
    for directory in (packet, pending, root / MAIN, root / DEPENDENCY):
        verify_inventory(directory)
    raw = response.read_bytes()
    responses = parse(raw.decode('utf-8'))
    drafts = {r['case_id']: r for r in json.loads((packet / 'review-drafts.json').read_bytes())['cases']}
    proposed = json.loads((pending / 'pending-payloads.json').read_bytes())['cases']
    if set(responses) != set(drafts) or {r['case_id'] for r in proposed} != set(drafts):
        raise ValueError('twenty original review cases must be retained')
    # Reuse exact v4 payloads only when the literal role/classification proposal
    # remains unchanged. Prose, coverage and signatures are separate scopes.
    payloads, response_updates = [], []
    for row in proposed:
        current = responses[row['case_id']]
        for key in ('classifications', 'proposed_groups', 'decision_kind'):
            if current[key] != row[key]:
                raise ValueError('source proposal changed; new normalization required: ' + row['case_id'])
        updates = [k for k in FIELDS if current['literal_fields'][k] != row['literal_fields'][k]]
        if updates:
            response_updates.append({'case_id': row['case_id'], 'changed_literal_fields': updates,
                                     'current_draft_marked_fields': current['draft_marked_fields']})
        if row['proposed_source_payload']:
            path = checked_path(pending, row['proposed_source_payload'])
            payload = json.loads(path.read_bytes())
            digest = payload_digest(payload)
            if digest != row['proposed_source_payload_sha256'] or 'human_approval' in payload:
                raise ValueError('pending source payload drift or approval smuggling')
            payloads.append({'case_id': row['case_id'], 'payload': ref(root, path),
                             'canonical_payload_sha256': digest, 'human_approval': None})
    archive = root / MAIN
    bindings = json.loads((archive / 'quality/portable-bindings.json').read_bytes())['files']
    arms, corrections = {}, []
    for side in ('baseline', 'candidate'):
        manifest_path = archive / ('quality/' + side + '.json')
        manifest = json.loads(manifest_path.read_bytes())
        for cid, arm in manifest['cases'].items():
            material = {kind: portable_read(archive, bindings, arm[kind]) if arm.get(kind) else None
                        for kind in ('input', 'contract', 'result', 'report')}
            values = {k: json.loads(v.read_bytes()) if v else None for k, v in material.items() if k != 'input'}
            receipt_sha = values['result'].get('report_sha256') if values['result'] else None
            if material['report'] and receipt_sha is not None and receipt_sha != sha(material['report']):
                raise ValueError('result/report mismatch')
            facts = input_facts(material['input'], values['contract'], values['result'], values['report'], arm['outcome'])
            facts.update(materials={k: ref(root, p) if p else None for k, p in material.items()},
                         manifest=ref(root, manifest_path), control_commit=arm['control_commit'])
            arms.setdefault(cid, {})[side] = facts
            if side == 'baseline':
                old_flag = drafts[cid]['old_contract_unavailable_preserved']
                availability = arm_availability(arm)
                if old_flag != availability['old_contract_unavailable_preserved']:
                    corrections.append({'case_id': cid, 'sealed_value': old_flag,
                                        **availability, 'baseline_manifest': ref(root, manifest_path),
                                        'contract': facts['materials']['contract'],
                                        'reason': 'sealed handoff incorrectly used report absence as contract absence'})
    for cid, draft in drafts.items():
        if cid in arms:
            continue
        if draft['cohort'] != 'historical_development_extension':
            raise ValueError('unexpected review extension')
        arms[cid] = {}
        for side, base in (('baseline', root / OLD_EXT), ('candidate', root / EXT)):
            material = {'input': base / 'workspace/inputs' / cid / 'input.json',
                        'contract': base / 'workspace/runs' / cid / 'repair-cycle-input.json',
                        'result': base / 'reports' / (cid + '.result.json'),
                        'report': base / 'reports' / (cid + '.json')}
            values = {k: json.loads(p.read_bytes()) for k, p in material.items() if k != 'input'}
            if (values['result']['contract_sha256'] != sha(material['contract']) or
                    values['result']['report_sha256'] != sha(material['report'])):
                raise ValueError('extension contract/report mismatch')
            facts = input_facts(material['input'], values['contract'], values['result'], values['report'])
            facts.update(materials={k: ref(root, p) for k, p in material.items()},
                         control_commit=values['result']['control_commit'])
            arms[cid][side] = facts
    for cid, sides in arms.items():
        if sides['baseline']['input_sha256'] != sides['candidate']['input_sha256']:
            raise ValueError('two-arm frozen input drift')
    dependency_path = root / DEPENDENCY / 'source-chains.json'
    dependency = json.loads(dependency_path.read_bytes())
    dependency_refs = []
    for row in dependency['cases']:
        if not row['case_id'].startswith('community-69062-v1'):
            continue
        for source in row['sources']:
            path = checked_path(root / DEPENDENCY, source['source'])
            if sha(path) != source['sha256'] or path.stat().st_size != source['size_bytes']:
                raise ValueError('dependency source drift')
            dependency_refs.append({**source, 'stored_file': ref(root, path),
                                    'baseline_commit': row['baseline_commit']})
    output.mkdir(parents=True, exist_ok=False)
    with (output / 'response.original.md').open('xb') as handle:
        handle.write(raw)
    report = {'status': 'factual_provenance_appendix_not_approval',
        'sealed_packet_inventory_sha256': PACK_SHA, 'response_sha256': hashlib.sha256(raw).hexdigest(),
        'pending_payload_inventory': ref(root, pending / 'inventory.json'),
        'contract_availability_corrections': corrections, 'prediction_input_audit': arms,
        'source_payloads_reused_without_changes': payloads, 'latest_response_updates': response_updates,
        'dependency_supplement': {'source_chains': ref(root, dependency_path),
            'gitlink': dependency['dependency_gitlink'], 'sources': dependency_refs,
            'root_cause_confirmed': False, 'human_approval': None},
        'new_approved_labels': 0, 'quality_metrics_calculated': False,
        'human_approval': None, 'release_ready': False}
    write(output / 'audit.json', report)
    shutil.copyfile(Path(__file__), output / 'operator.py')
    write(output / 'inventory.json', {'files': [
        {'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
        for p in sorted(output.rglob('*')) if p.is_file()]})
    if response.read_bytes() != raw:
        raise ValueError('review changed during audit; retained unsigned attempt must not be consumed')
    lines = ['# 输入来源与补充源码：集中澄清回执（待本人确认）', '',
        '本文件只补口径，不替代原回执，也不是独立批准。无需重复抄写二十例源码审查。',
        '原审查包、旧预测、旧批准不变；十二个 v4 源码 payload 的内容和哈希不变。',
        '最新原回执 SHA256：`' + report['response_sha256'] + '`。',
        '追加审计：`' + str((output / 'audit.json').relative_to(root)) + '`。', '',
        '## 1. 已核实的契约可用性更正（事实更正，不是人工补造契约）', '',
        '| 案例 | 旧契约缺失 | 旧报告缺失 | 原运行结果 |', '| --- | --- | --- | --- |']
    for row in corrections:
        lines.append('| ' + row['case_id'] + ' | ' + str(row['old_contract_unavailable_preserved']) +
                     ' | ' + str(row['old_report_unavailable_preserved']) + ' | ' + row['old_arm_outcome'] + ' |')
    lines += ['', '报告被阻断不等于契约不可用；#55729/#66024 确实缺少旧契约，仍不得重建或计完整两臂成功。', '',
        '## 2. assistance 口径（请只确认有争议的覆盖字段）', '',
        'assistance 指被评估预测产生前是否输入人工文件/符号提示。预测后为建立标签补查源码，本身不构成 assistance。',
        '存在专用规则属于规则覆盖标签，不能因此把一次没有人工输入的运行改叫 assisted；也不因此变成 held-out。',
        '逐例 audit.json 绑定两臂输入、契约、结果与报告。记录缺少 labels_consumed 时保留 null，不捏造否定证明。',
        '上述材料只能审计冻结运行，不能证明人员在系统外的行为；自动检索漏掉职责仍记原失败，不用人工路径回填预测。', '']
    for cid, row in responses.items():
        text = row['literal_fields'][FIELDS[7]]
        if any(word in text for word in ('analyst_added_after_prediction', '冻结预测后人工补查')):
            lines += ['### ' + cid, '', '- 原覆盖意见（保留）：' + text,
                '- 请核对 candidate 的冻结 query、source_policy 及输入；如确有预测前人工提示，请给出对应输入/时间依据。',
                '- 本人确认的 assistance（autonomous／assisted／证据不足）：',
                '- 本人依据及需修订范围：', '']
    lines += ['## 3. #69062 准确 CLucene 依赖源码已提供，证据不足可保留', '',
        'Doris 4.1 gitlink：`08d45e541fef1e48dc4ab00d2d5fde9569b49ee3`。来源和完整 blob 哈希见 audit.json dependency_supplement。',
        '`Field.cpp` 的显式长度 setValue 在 160–165 行；`SDocumentWriter.cpp` 的嵌入 NUL 拒绝保护在 497–523 行。',
        '这些只补“源码是否可见”的事实，不裁定修改侧，不授权删除安全保护，也不构成运行证明。',
        '- 本人是否已阅读这两份完整 blob：', '- 源码职责结论（继续证据不足／提出待确认修订）：',
        '- 仍缺的输入、规范语义或运行证据：', '',
        '## 4. 精确源码 payload 本人确认（仍使用 v4，不必生成重复包）', '',
        '哈希口径：json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")。',
        '下列仅待确认，不预填 human_approval。确认范围仅限源码职责，未运行，不计 Doris 运行定位或完整修复成功。',
        '覆盖、assistance、条件化职责备选及测试职责口径仍须分别解决；签源码哈希不能自动批准这些字段。', '',
        '| 案例 | 精确 v4 payload SHA256 | 本人结论／姓名／独立复算哈希 |', '| --- | --- | --- |']
    for row in payloads:
        lines.append('| ' + row['case_id'] + ' | `' + row['canonical_payload_sha256'] + '` | |')
    with confirmation.open('x') as handle:
        handle.write('\n'.join(lines).rstrip() + '\n')
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json'),
            'cases_audited': len(arms), 'availability_corrections': len(corrections),
            'source_payloads_reused': len(payloads), 'new_approvals': 0}


def write(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'output', 'confirmation'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.root.resolve(), args.output.resolve(), args.confirmation.resolve())))
