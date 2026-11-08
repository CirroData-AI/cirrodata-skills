"""Freeze only genuinely missing coverage judgments; no source-role reapproval."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from evaluation.investigation_arms import BoundReader
from evaluation.review_batches import make_batch, render_batch


PROPOSALS = {
    'issue-50939-numeric-date-cast': ('BE scalar/execution', 'decimal_scale_numeric_to_date_cast', False, False,
        'BE Decimal原始整数/scale到DATE转换；FE为必要语义对照，当前错误执行点在BE。98c83ab存在be_numeric_date_cast_semantics专用路由。未运行Doris，不表示修复或测试通过。'),
    'issue-51062-modulo-boundary': ('BE scalar/execution', 'integer_modulo_min_signed_by_minus_one', False, False,
        'BE整数最小值余负一边界；必要测试仍保留为companion。98c83ab存在be_integer_modulo_boundary专用路由；不把FE SQL入口当跨层职责。未运行Doris。'),
    'issue-51168-create-view-analysis': ('FE analysis/rewrite', 'create_view_cte_qualifier_rewrite', False, False,
        'FE视图SQL分析、别名/限定名改写与持久化；98c83ab存在create_view_sql_rewrite专用路由。必要parser/binder核对仍是FE内职责链，非FE/BE跨层；未运行Doris。'),
    'issue-64803-string-split-return': ('BE scalar/execution', 'string_split_empty_input_return', False, True,
        '空字符串切分涉及BE向量实现及FE常量折叠的同输入语义对照；已有人工必要companion保留。98c83ab存在be_string_split_return_semantics专用路由；跨层不推导双方都必须修改，未运行Doris。'),
    'historical-auth-61631-v1': ('FE analysis/rewrite', 'cte_privilege_traversal_and_pruning', True, False,
        'CheckPrivileges继承ColumnPruning的CTE producer/consumer遍历与授权链，沿用此前FE analysis/rewrite领域建议，不改为auth凑覆盖。规则表没有CTE授权绕过专用路径规则；通用SQL导航不算专用规则。未验证Ranger部署或实际绕过。'),
    'historical-auth-67345-v1': ('auth/transaction', 'dictionary_metadata_permission_visibility', True, False,
        'SHOW/EXPLAIN DICTIONARY经Command/Executor到DictionaryManager的权限可见性；规则表没有dictionary权限专用路径规则。均为FE内业务/授权链，不作为FE/BE跨层。静态缺调用不代表已排除所有上游授权，未运行Doris。'),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(packet, audit, output, repositories):
    gaps = json.loads(audit.read_bytes())
    rows = {r['case_id']: r for r in gaps['cases'] if r['action'] == 'missing_coverage_only'}
    if set(rows) != set(PROPOSALS):
        raise ValueError('coverage-only set changed; review actual gaps before proposing')
    output.mkdir(parents=True, exist_ok=False)
    proposal = {'format': 'review-partial-coverage-proposals/v1', 'facts': []}
    for cid, row in rows.items():
        if not row['source_roles_already_verified'] or row['reapprove_verified_source_roles']:
            raise ValueError('this batch must not substitute for missing source review')
        values = dict(zip(('domain', 'problem_family', 'without_dedicated_path_rule', 'cross_layer', 'basis'), PROPOSALS[cid]))
        if set(row['missing_coverage_fields']) != set(values):
            raise ValueError('do not ask again for already approved fields')
        for field in row['missing_coverage_fields']:
            proposal['facts'].append({**{k: row[k] for k in ('case_id', 'baseline_commit', 'input_sha256')},
                                      'field': field, 'value': values[field]})
    target = output / 'coverage.proposal.json'
    target.write_text(json.dumps(proposal, ensure_ascii=False, indent=2) + '\n')
    anchor = packet / 'review-submissions/2026-11-08-filled-delta-approved-v1/approved-anchor.json'
    def ref(path):
        return {'path': str(path.relative_to(packet)), 'sha256': sha(path)}
    batch = make_batch(BoundReader(packet), [ref(anchor)], [ref(target)], repositories)
    if (len(batch['changes']) != 30 or any(item['before'] is not None for item in batch['changes']) or
            any(item['after']['field'] == 'coverage:assistance' or
                not item['after']['field'].startswith('coverage:') for item in batch['changes'])):
        raise ValueError('coverage-only delta must contain thirty new judgments, no existing facts')
    (output / 'batch.json').write_text(json.dumps(batch, ensure_ascii=False, indent=2) + '\n')
    (output / 'review-diff.md').write_text(
        '# 仅新增覆盖判断：不重签职责\n\n'
        '状态 pending，human_approval 为 null。下列内容全部是分析者建议，不是本人批准。\n\n'
        '六例源码职责、上下文和自主/辅助事实已批准，不在本批范围。只核对领域、问题族、规则覆盖、跨层及依据；'
        '可以一次确认本批并列出驳回/未知例外，不需手填JSON或逐例抄哈希。'
        '这不是日常修复流程的必填表。支持本批也不会自动达到十二例/六领域门槛。\n\n' + render_batch(batch))
    shutil.copyfile(audit, output / 'coverage-gaps.original.json')
    shutil.copyfile(Path(__file__), output / 'operator.py')
    notes = {'status': 'pending', 'human_approval': None, 'new_approvals': 0,
        'source_role_reapproval_requested': False, 'existing_assistance_approval_reused': True,
        'new_judgments': 30, 'case_count': 6, 'audit_sha256': sha(audit),
        'does_not_resolve_storage_evidence_or_add_second_auth_case': True,
        'quality_metrics_calculated': False, 'release_ready': False}
    (output / 'notes.json').write_text(json.dumps(notes, indent=2) + '\n')
    members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
               for p in sorted(output.rglob('*')) if p.is_file()]
    (output / 'inventory.json').write_text(json.dumps({'files': members}, indent=2) + '\n')
    return {'batch_sha256': batch['batch_sha256'], 'inventory_sha256': sha(output / 'inventory.json'), **notes}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('packet', 'audit', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--repo', action='append', default=[])
    args = parser.parse_args()
    print(json.dumps(prepare(args.packet.resolve(), args.audit.resolve(), args.output.resolve(),
        {k: Path(v) for k, v in (r.split('=', 1) for r in args.repo)})))
