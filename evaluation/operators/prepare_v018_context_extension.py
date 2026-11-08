"""Prepare unsigned context extensions; never reuse an earlier role approval."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess

from evaluation.operators.archive_v018_business_development import verify_inventory
from evaluation.review_consumption import paths, payload_digest, validate_structured_label


PACK_SHA = 'c37912082f9d29e0972603dc4112a4b9ff7b227f2c2b78339304bc3438c02128'
FORM_SHA = 'e776bdb78ef90535bb6336c51e190c2d3edb0c95b70d1740c069c26092910ef1'
CLASSES = {'相关上下文': 'relevant_context', '只读上下文': 'read_only_context', '无关': 'unrelated'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def parse_response(text, supplement):
    """Require exactly the frozen worklist, not merely a count of filled rows."""
    expected = {r['case_id']: r for r in supplement['cases']}
    result, current = {}, None
    for line in text.splitlines():
        if line.startswith('## '):
            current = line[3:].strip()
            if current not in expected or current in result:
                raise ValueError('unknown or repeated case in context response')
            result[current] = []
        elif line.startswith('| `'):
            cells = [part.strip() for part in line.strip().strip('|').split('|')]
            if current is None or len(cells) != 4:
                raise ValueError('context row must have four unambiguous cells')
            path, blob, classification, basis = cells
            if not re.fullmatch(r'`[^`]+`', path) or not re.fullmatch(r'`[0-9a-f]{40}`', blob):
                raise ValueError('exact path and Git blob required')
            if classification not in CLASSES or not basis:
                raise ValueError('unsupported or incomplete context classification')
            result[current].append({'path': path[1:-1], 'blob_id': blob[1:-1],
                                    'classification': CLASSES[classification], 'basis': basis})
    if set(result) != set(expected):
        raise ValueError('context response case set differs from frozen worklist')
    for cid, rows in result.items():
        actual = {r['path']: r['blob_id'] for r in rows}
        wanted = {r['path']: r['candidate_blob_id'] for r in expected[cid]['new_classification_rows']}
        if len(actual) != len(rows) or actual != wanted:
            raise ValueError('context response path/blob set differs from frozen worklist: ' + cid)
        old_hash = expected[cid]['existing_source_label_approval']['approved_payload_sha256']
        section = text.split('## ' + cid + '\n', 1)[1].split('\n## ', 1)[0]
        if '`' + old_hash + '`' not in section:
            raise ValueError('old role approval hash missing from response')
    return result


def extend_label(old, rows):
    """Keep necessary roles exact; read-only classification cannot authorize edits."""
    payload = copy.deepcopy({k: v for k, v in old.items() if k != 'human_approval'})
    if payload_digest(payload) != old['human_approval']['approved_payload_sha256']:
        raise ValueError('old approved payload drift')
    if len(payload['responsibility_groups']) != 1:
        raise ValueError('read-only placement across alternatives requires a separate explicit review')
    group = payload['responsibility_groups'][0]
    classified = paths(payload['unrelated_paths']) | paths(payload['relevant_context_paths'])
    classified |= paths(group['required_files']) | paths(group['required_companions']) | paths(group['read_only_context'])
    for row in rows:
        path = row['path']
        paths([path])
        if path in classified or row['classification'] not in CLASSES.values():
            raise ValueError('new context collides with approved roles or has unknown classification')
        classified.add(path)
        field = {'unrelated': 'unrelated_paths', 'relevant_context': 'relevant_context_paths'}.get(row['classification'])
        if field:
            payload[field].append(path)
        else:
            group['read_only_context'].append(path)
        payload['source_blobs'][path] = row['blob_id']
    for key in ('unrelated_paths', 'relevant_context_paths'):
        payload[key].sort()
    group['read_only_context'].sort()
    if len(classified) > 128 or set(payload['source_blobs']) != classified:
        raise ValueError('extended context must remain bounded and completely blob-bound')
    return payload


def prepare(root, response, output, repositories, ranking_response):
    pack = root / 'evaluation/evidence/0.18.0/clean-5d18efb-v1'
    if sha(pack / 'inventory.json') != PACK_SHA or sha(pack / 'review/review-form.md') != FORM_SHA:
        raise ValueError('frozen review pack binding drift')
    verify_inventory(pack)
    supplement = read(pack / 'review/context-supplement.json')
    original_path = root / ('evaluation/global-investigation-labels-v4/review-submissions/'
                            '2026-11-06-personal-import-v2/structured-labels.json')
    labels = {r['case_id']: r for r in read(original_path)['cases']}
    raw = response.read_bytes()
    text = raw.decode('utf-8')
    if ('本人姓名：gaotianpeng' not in text or '日期：20261107' not in text
            or '新增定位／规则参与及预测排名接触情况：没有参与，页没有新增定位/规则' not in text):
        raise ValueError('this intake requires the supplied reviewer/date/participation statement')
    parsed = parse_response(text, supplement)
    rows, counts = [], dict.fromkeys(CLASSES.values(), 0)
    for case in supplement['cases']:
        cid = case['case_id']
        old = labels[cid]
        if old['human_approval'] != case['existing_source_label_approval']:
            raise ValueError('old label approval differs from sealed supplement')
        validate_structured_label(old, old, 'gaotianpeng', repositories)
        payload = extend_label(old, parsed[cid])
        repo = repositories[old['baseline_commit']]
        for row in parsed[cid]:
            actual = subprocess.check_output(['git', '-C', str(repo), 'rev-parse',
                                              old['baseline_commit'] + ':' + row['path']]).decode().strip()
            if actual != row['blob_id']:
                raise ValueError('new context blob differs from exact source baseline')
            counts[row['classification']] += 1
        rows.append({'case_id': cid, 'status': 'pending', 'human_approval': None,
            'supersedes_only_after_explicit_exact_approval': old['human_approval']['approved_payload_sha256'],
            'payload': payload, 'payload_sha256': payload_digest(payload),
            'context_classifications': parsed[cid], 'required_roles_unchanged': True,
            'runtime_executed': False, 'approval_authorizes_editing': False})
    output.mkdir(parents=True, exist_ok=False)
    with (output / 'response.original.md').open('xb') as handle:
        handle.write(raw)
    write(output / 'ranking-response.json', {
        'source': 'explicit_user_forwarded_reviewer_reply', 'date': '2026-11-07',
        'reviewer': 'gaotianpeng', 'question': '形成这次新增上下文分类结论前，是否看过预测排名（是／否）？',
        'answer': ranking_response, 'prediction_rankings_viewed_before_conclusion': False if ranking_response == '否' else None,
        'exact_payload_approval': False})
    write(output / 'pending-context-labels.json', {
        'format': 'unsigned-context-extension/v1', 'status': 'pending', 'human_approval': None,
        'prediction_input': False, 'quality_metrics_calculated': False, 'rows': rows})
    write(output / 'binding.json', {
        'control_commit': supplement['control_commit'], 'original_inventory_sha256': PACK_SHA,
        'original_form_sha256': FORM_SHA, 'original_work_sha256': supplement['source_work_sha256'],
        'old_structured_labels_sha256': sha(original_path), 'response_sha256': sha(output / 'response.original.md'),
        'ranking_response_sha256': sha(output / 'ranking-response.json'), 'operator_sha256': sha(Path(__file__)),
        'normalization': 'required roles unchanged; new read-only paths only in sole group.read_only_context; '
                         'relevant paths only in relevant_context_paths; unrelated paths only in unrelated_paths',
        'payload_hash': 'SHA256 of UTF-8 json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True); '
                        'exclude human_approval and wrapper metadata',
        'file_hash': 'SHA256 of exact stored bytes; inventory excludes itself',
        'classification_counts': counts, 'new_human_approvals_created': 0,
        'limitations': ['source responsibility only; no Doris runtime validation',
                        'original unavailable contracts stay unavailable',
                        'not full two-arm localization success or aggregate quality',
                        '68714 narrative says six distribution paths but table contains five; table retained as written',
                        '68714 LiteralExpr fallback paths not exhaustively excluded'],
        'original_approvals_unchanged': True, 'coverage_approvals_unchanged': True})
    lines = ['# 新增上下文精确 payload 本人确认（待填写）', '',
        '原职责/覆盖批准不撤销；这五项是新增分类后的替代草案，未自动正式导入。',
        '请 gaotianpeng 核对 pending-context-labels.json，独立重算每项哈希后填写。',
        '仅批准源码职责和上下文分类，不是运行成功、测试编辑许可或发布批准。',
        '只读不等于必要 companion，相关测试不等于 required test。',
        '原始 unavailable、未运行和旧预测限制保持不变。', '',
        '哈希：UTF-8 json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)，',
        '只含每行 payload，不含 human_approval、包装层 status 或依据。',
        '整包 SHA256 见同目录 inventory.json 的字节摘要；填写本表请使用包外副本，不改封存文件。', '',
        '参与情况来自原回执；预测排名接触补充回复“否”保留在 ranking-response.json。',
        '请同时确认这些声明适用于本次新增分类；不适用时应如实修订，不会因此删除旧记录。', '']
    for row in rows:
        lines += ['## ' + row['case_id'], '', '- 待确认 payload SHA256：`' + row['payload_sha256'] + '`',
                  '- 本人姓名：', '- 本人独立重算的 payload SHA256：', '- 结论（支持精确 payload／驳回／证据不足）：',
                  '- 未参与定位、未参与规则修改、形成结论前未看预测排名（确认或修订）：', '- 限制／修订：', '']
    with (output / 'confirmation-form.md').open('x') as handle:
        handle.write('\n'.join(lines))
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return {'pending_payloads': len(rows), 'classification_counts': counts,
            'inventory_sha256': sha(output / 'inventory.json'), 'new_approvals': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--response', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repo', action='append', required=True)
    parser.add_argument('--ranking-response', choices=['否', '待确认'], required=True)
    args = parser.parse_args()
    repos = {key: Path(value) for key, value in (s.split('=', 1) for s in args.repo)}
    print(json.dumps(prepare(args.root, args.response, args.output, repos, args.ranking_response), ensure_ascii=False))
