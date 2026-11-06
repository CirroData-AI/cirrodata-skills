"""Create a rank-blind, unsigned reviewer handoff from frozen paired evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def payload_sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def prepare(root, output, repositories):
    control = root / 'control'
    quality_root = root / 'quality'
    quality = json.loads((quality_root / 'quality.json').read_bytes())
    paired = json.loads((quality_root / 'paired-review-work.json').read_bytes())
    consumed = json.loads((quality_root / 'review-consumption.json').read_bytes())
    by_id = {row['case_id']: row for row in consumed['cases']}
    gaps = {row['case_id']: row['gaps'] for row in quality['cases']}
    packet = control / 'evaluation/global-investigation-labels-v4'
    pending_path = packet / 'review-submissions/2026-11-05-source-roles-pending-v2.json'
    pending = json.loads(pending_path.read_bytes())
    approved_ids = {row['case_id'] for row in consumed['cases'] if row['structured_label'] is not None}
    pending_rows = []
    for row in pending['rows']:
        assert payload_sha(row['payload']) == row['payload_sha256'] and row['human_approval'] is None
        if row['case_id'] not in approved_ids:
            pending_rows.append(row)
    output.mkdir(parents=True, exist_ok=False)
    def write(relative, data):
        path = output / relative
        with path.open('x') as handle:
            handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    write('pending-five-source-roles.json', {'format': 'unsigned-review-handoff/v1',
        'status': 'draft', 'reviewer': None, 'human_approval': None,
        'original_pending_sha256': sha(pending_path), 'rows': pending_rows,
        'exact_payload_bytes_semantics_unchanged': True, 'prediction_input': False})
    rows = []
    source_refs = {}
    for case in paired['cases']:
        cid = case['case_id']
        current = by_id[cid]
        context = case['two_arm_context']
        assert context == sorted(context, key=lambda item: item['path'])
        paths = dict((r['path'], r['blob_id']) for r in context)
        for pending_row in pending_rows:
            if pending_row['case_id'] == cid:
                for path, blob in pending_row['payload']['source_blobs'].items():
                    if path in paths:
                        assert paths[path] == blob
                    paths[path] = blob
        for path, blob in sorted(paths.items()):
            repo = repositories[current['baseline_commit']]
            actual = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', current['baseline_commit'] + ':' + path]).decode().strip()
            assert actual == blob
            relative = 'sources/' + blob + '.blob'
            target = output / relative
            if not target.exists():
                content = subprocess.check_output(['git', '-C', str(repo), 'cat-file', 'blob', blob])
                target.parent.mkdir(exist_ok=True)
                with target.open('xb') as handle:
                    handle.write(content)
            source_refs.setdefault(cid, []).append({'path': path, 'blob_id': blob,
                'source': relative, 'size_bytes': target.stat().st_size, 'sha256': sha(target)})
        coverage = {key: current[key] for key in ('case_id', 'baseline_commit', 'input_sha256')}
        coverage.update(summary_sha256=paired['summary_sha256'], domain=None, problem_family=None,
            without_dedicated_path_rule=None, cross_layer=None, assistance=None, basis=None, human_approval=None)
        rows.append({'case_id': cid, 'baseline_commit': current['baseline_commit'],
            'input_sha256': current['input_sha256'], 'existing_reviewer': current['reviewer'],
            'existing_consumption_status': current['consumption_status'],
            'existing_structured_label_verified': cid in approved_ids, 'quality_gaps': gaps[cid],
            'baseline_outcome': case['baseline_outcome'], 'candidate_outcome': case['candidate_outcome'],
            'two_arm_context': context, 'coverage_draft': coverage,
            'new_reviewer': None, 'participated_in_localization': None, 'participated_in_rule_changes': None,
            'saw_prediction_ranking_before_conclusion': None, 'decision': None, 'human_approval': None})
    write('paired-context-and-coverage-drafts.json', {'format': 'unsigned-paired-review-handoff/v1',
        'status': 'draft', 'classification_order': paired['classification_order'], 'cases': rows,
        'human_approval': None, 'quality_metrics_calculated': False, 'prediction_input': False})
    write('source-references.json', {'format': 'exact-git-source-review/v1', 'cases': source_refs,
        'complete_git_blobs': True, 'runtime_executed': False})
    write('binding.json', {'control_commit': json.loads((quality_root / 'provenance.json').read_bytes())['control_commit'],
        'quality_sha256': sha(quality_root / 'quality.json'), 'paired_review_sha256': sha(quality_root / 'paired-review-work.json'),
        'summary_sha256': paired['summary_sha256'], 'baseline_manifest_sha256': paired['baseline_manifest_sha256'],
        'candidate_manifest_sha256': paired['candidate_manifest_sha256'],
        'orchestrator_sha256': sha(Path(__file__)), 'new_human_approvals_created': False,
        'canonical_payload_serialization': 'json.dumps(payload, sort_keys=True, separators=(",", ":")), UTF-8; exclude human_approval',
        'file_hash': 'SHA-256 of exact stored bytes; inventory excludes itself'})
    lines = ['# 0.18.0 独立复核统一入口：3e39b40', '',
        '本包仅是待确认材料，不是批准记录。未收到新的本人确认；所有新增批准字段保持 null。', '',
        '## 先做哪一项', '',
        '请 gaotianpeng 或实际未参与相应定位/规则修改的审查者，先复核下列五例精确源码职责草案。',
        '#66024 已有 kingstar158 的另一份正式单例批准，不需要重复批准旧草案。',
        '待审五例沿用旧 payload，不重写旧结论；若内容不正确或必要 companion 缺失，应修改草案并重算哈希，不要为完成数量而签名。', '',
        '| 案例 | 待审 payload SHA256 |', '| --- | --- |']
    lines.extend('| ' + r['case_id'] + ' | `' + r['payload_sha256'] + '` |' for r in pending_rows)
    lines += ['', '正文在 [五例草案](pending-five-source-roles.json)；完整源码及 path/blob/SHA256 在',
        '[源码索引](source-references.json)。不是源码摘录，也不展示预测排名。', '',
        '## 怎样确认', '',
        '逐例填写下方结论，或提交等价原文。不要只写“已审查”或笼统“批准”。',
        '1. 本人姓名、是否参与该例定位、是否参与规则修改、形成结论前是否看过预测排名。',
        '2. 支持精确 payload／驳回／证据不足／基线不适用；写清依据及限制。',
        '3. 若支持，独立重算并填写完整 payload SHA256。必要 companion 是必须核对的证据，不是可编辑文件。',
        '4. 源码职责支持不等于运行复现或完整两臂定位成功；缺失旧契约保持 unavailable，未运行验证保持未运行。', '',
        '## 两臂评分还需要什么', '',
        '[全部17例上下文与覆盖草案](paired-context-and-coverage-drafts.json)保留原始分母和逐例缺口。',
        '审查者需分类两臂路径并确认领域、问题族、规则覆盖、跨层和自主/辅助；字段暂为 null。',
        '五例旧 payload 的批准不自动覆盖新上下文或覆盖字段；若需扩展分类，另建精确 payload 重新确认。',
        '覆盖字段填写完成后才能生成其规范化 payload 哈希并请本人确认，不能签一个尚为空的哈希。',
        '参与者六例需另外的实际独立复核；改变审查者必须追加正式来源记录，不能只改姓名。',
        '即使五例全部支持，也不自动达到至少12例、六领域各两例、三个规则外问题族和一个跨层问题。',
        '旧契约 unavailable 的案例不能靠补签恢复完整两臂比较；需另有合格冻结资产，不能回填旧预测。', '',
        '## 本人逐例回应（待填写）', '']
    for row in pending_rows:
        lines += ['### ' + row['case_id'], '', '- 审查者：', '- 参与此例定位：', '- 参与规则修改：',
            '- 形成结论前看过预测排名：', '- 结论：', '- 本人核对的精确 payload SHA256：', '- 依据与限制：', '']
    lines += ['## 哈希复核', '', '单例 payload 采用 sort_keys=True、separators=(",", ":") 的紧凑 JSON，UTF-8；',
        '排除 human_approval。文件哈希是原始字节 SHA256，与规范化 payload 哈希不同。',
        '整包 inventory 列每个文件的 size+SHA256；整包绑定摘要为 inventory.json 的原始字节 SHA256，',
        'inventory 不含自身。填写本表前请保留副本；提交填写结果时原 inventory 漂移是预期的，原包仍应保留。', '']
    (output / 'review-form.md').write_text('\n'.join(lines))
    write('inventory.json', {'files': [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size,
        'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return {'files': len(json.loads((output / 'inventory.json').read_bytes())['files']),
        'inventory_sha256': sha(output / 'inventory.json'), 'pending_exact_role_payloads': len(pending_rows),
        'new_approvals': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repo', action='append', required=True)
    args = parser.parse_args()
    repositories = dict(value.split('=', 1) for value in args.repo)
    print(json.dumps(prepare(args.root.resolve(), args.output.resolve(), repositories)))
