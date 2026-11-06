"""Propose coverage from frozen inputs and rule provenance, never approve it."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import yaml

from evaluation.review_consumption import payload_digest
from scripts import patch_planner

ROOT = Path(__file__).resolve().parents[2]
PACKET = ROOT / 'evaluation/global-investigation-labels-v4'
APPROVED = PACKET / 'review-submissions/2026-11-06-personal-import-v2'
BASELINE = '0d6317bfff5cca18b2976a8a799b19dca196087a'
CANDIDATE = '3e39b40ec3c37d869ace945588f36f5889685ed4'
PROPOSALS = {
    'issue-51008-distribution-column-length': ('catalog/schema-change', 'light_schema_change_distribution_key_validation', False,
        'FE轻量MODIFY COLUMN分流绕过分布列校验；职责为SchemaChangeHandler。表属性前提未运行核实，主领域不因SQL入口改为FE analysis。'),
    'issue-51188-mysql-local-infile': ('LOAD/protocol', 'local_infile_packet_reader_ownership', False,
        'LOCAL INFILE收包与失败排空涉及同一MySQL通道的读取所有权；主职责在FE load/protocol。未排除其他断开原因，不把单FE协议竞态推定为FE/BE联合职责。'),
    'issue-66419-mysql-load-reserved-identifier': ('LOAD/protocol', 'local_load_identifier_quoting_transport', False,
        'FE把SQL列标识符转换为columns请求头，再由StreamLoadTask解析，必要职责均在FE。BE只读对照不等于跨FE/BE职责；4.0.2报错与3.1源码适用性及未运行限制保留。'),
    'community-68714-v1': ('FE analysis/rewrite', 'fractional_literal_boolean_underflow_parity', True,
        '极小DOUBLE的FE常量折叠与BE列执行真值语义不同；主职责是FE FractionalLiteral，BE cast作为明确的跨层对照。跨层不表示双方都要修改，也不是运行通过。'),
    'community-68749-v1': ('catalog/schema-change', 'hash_distribution_unsupported_type_validation', False,
        'CREATE TABLE的分布键类型校验属于catalog/DDL职责；HashDistributionInfo与HashDistributionDesc为已批准职责。Nereids替代方案取舍保留，不把同FE调用链当作跨层案例。'),
    'community-66024-v1': ('auth/transaction', 'http_metadata_privilege_filtering', False,
        '已认证非管理员的HTTP数据库枚举未按SHOW权限过滤，主领域为auth而非通用HTTP。职责在FE；原始契约unavailable、未运行、不计完整两臂成功限制不变。'),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def prepare(output):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    def write(name, value):
        with (output / name).open('x') as handle:
            handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    def ref(path):
        return {'path': str(path.relative_to(ROOT)), 'sha256': sha(path)}
    # Matching is used only for evaluator coverage review after predictions freeze.
    # Pin both controls so a new matcher/rule cannot silently change the classification.
    rules_sources = {}
    for relative in ('knowledge-map/localization-rules.yaml', 'knowledge-map/branch-overlays.yaml',
            'scripts/patch_planner.py', 'scripts/localization_rules.py', 'cirrodata_skills/sql_problem_features.py'):
        raw = subprocess.check_output(['git', '-C', str(ROOT), 'show', BASELINE + ':' + relative])
        candidate_raw = subprocess.check_output(['git', '-C', str(ROOT), 'show', CANDIDATE + ':' + relative])
        if raw != candidate_raw or raw != (ROOT / relative).read_bytes():
            raise ValueError('coverage matcher/rule changed: explicit separate audit required')
        target = output / 'rule-snapshot' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as handle:
            handle.write(raw)
        rules_sources[relative] = {'baseline_control': BASELINE, 'candidate_control': CANDIDATE,
            'same_bytes': True, 'sha256': sha(target), 'snapshot': str(target.relative_to(output))}
    summary_path = APPROVED / 'summary-v9.json'
    summary_sha = sha(summary_path)
    labels = read(APPROVED / 'structured-labels.json')
    consumed = read(APPROVED / 'consumption.json')
    by_id = {r['case_id']: r for r in consumed['cases']}
    candidate = read(APPROVED / 'candidate.json')
    quality = read(APPROVED / 'quality.json')
    quality_rows = {r['case_id']: r for r in quality['cases']}
    rows, details, excluded = [], [], []
    for label in labels['cases']:
        cid = label['case_id']
        domain, family, cross_layer, basis = PROPOSALS[cid]
        structural_gaps = [gap for gap in quality_rows[cid]['gaps'] if gap in
            ('original_contract_or_attempt_unavailable', 'baseline_not_applicable_retained')]
        if structural_gaps:
            excluded.append({'case_id': cid, 'source_role_approval_preserved': True,
                'domain_proposal_not_approved': domain, 'structural_gaps': structural_gaps,
                'assistance': 'unconfirmed_for_unavailable_original_arm',
                'coverage_payload_generated': False, 'additional_signature_requested': False})
            continue
        arm = candidate['cases'][cid]
        input_path = ROOT / arm['input']['path']
        assert sha(input_path) == label['input_sha256'] == arm['input']['sha256']
        input_data = yaml.safe_load(input_path.read_bytes())
        repro = input_data['reproduction']
        sql = repro.get('sql') or ''
        behavior = {k: repro[k] for k in ('operation', 'actual', 'expected', 'error', 'stacktrace', 'response') if k in repro}
        problem = input_data['description'] + '\n' + sql + '\n' + json.dumps(behavior, ensure_ascii=False, sort_keys=True)
        branch = 'branch-4.1' if label['baseline_commit'].startswith('5dbec55') else 'branch-3.1'
        rules = patch_planner.load_rule_map(patch_planner.LOCALIZATION_RULES, target_branch=branch,
            source_commit=label['baseline_commit'])
        modules = patch_planner.infer_modules(problem, [])
        matches = patch_planner.matching_semantic_rules(rules, input_data['task_type'], modules, problem, sql or None)
        applicable = [r for r in matches if branch in r['applies_to_branches']]
        dedicated = [r for r in applicable if r['production_candidates'] and not r.get('match', {}).get('fallback')]
        necessary = {p for group in label['responsibility_groups'] for p in group['required_files'] + group['required_companions']}
        # A concrete rule for a different responsibility must not prove this case covered.
        owners = [r for r in dedicated if necessary & {p['path'] for p in r['production_candidates']}]
        if dedicated and not owners:
            raise ValueError('concrete matching rule responsibility unresolved; do not guess rule-uncovered')
        contract = read(ROOT / arm['contract']['path'])
        assert contract['source_policy'] == {'filesystem_discovery_allowed': False, 'prior_run_used': False,
            'prior_candidate_used': False, 'historical_fix_used': False}
        assert contract['query'] == input_data['description']
        assert len(contract['evidence']) == 1 and contract['evidence'][0]['sha256'] == label['input_sha256']
        row = {key: label[key] for key in ('case_id', 'baseline_commit', 'input_sha256')}
        row.update(summary_sha256=summary_sha, domain=domain, problem_family=family,
            without_dedicated_path_rule=not bool(owners), cross_layer=cross_layer, assistance='autonomous',
            basis=basis + ' 自主仅指冻结首轮输入/单轮预算，无人工源码提示；不包含后续辅助片段、恢复或职责审查。',
            human_approval=None)
        rows.append(row)
        details.append({'case_id': cid, 'reviewer_required': by_id[cid]['reviewer'],
            'payload_sha256': payload_digest({k: v for k, v in row.items() if k != 'human_approval'}),
            'input': ref(input_path), 'contract': arm['contract'], 'source_role_payload_sha256': label['human_approval']['approved_payload_sha256'],
            'rule_probe_text_sha256': hashlib.sha256(problem.encode()).hexdigest(), 'rule_probe_modules': modules,
            'rule_probe_policy': 'description + original SQL + selected behavior; post-prediction evaluator audit, not a new planning prediction',
            'semantic_matches': [{'id': r['id'], 'branch_applicable': branch in r['applies_to_branches'],
                'production_paths': [p['path'] for p in r['production_candidates']]} for r in matches],
            'applicable_dedicated_path_rules': [r['id'] for r in owners],
            'cross_layer_rubric': 'Explicit FE-folding versus BE-row semantic boundary; not every same-FE caller/callee or read-only BE neighbor.',
            'assistance_basis': {'scope': 'original frozen initial arms only', 'contract_source_policy': contract['source_policy'],
                'orchestrator': ref(ROOT / 'evaluation/evidence/0.18.0/clean-3e39b40-v1/investigation/replay.py'),
                'post_prediction_manual_review_not_used_as_input': True, 'assisted_recovery_is_separate': True},
            'remaining_actual_quality_gaps': quality_rows[cid]['gaps'],
            'analyst_proposal_not_independent_approval': True})
    rows.sort(key=lambda row: row['case_id'])
    details.sort(key=lambda row: row['case_id'])
    write('coverage-draft.json', {'format': 'investigation-quality-coverage/v1', 'summary_sha256': summary_sha, 'cases': rows})
    write('evidence.json', {'format': 'coverage-review-evidence/v1', 'status': 'pending_independent_confirmation',
        'review_summary': ref(summary_path), 'source_labels': ref(APPROVED / 'structured-labels.json'),
        'rules': rules_sources, 'cases': details, 'excluded_approved_source_roles': excluded,
        'metrics_calculated': False, 'prediction_input': False,
        'allowed_files': [], 'automatic_mutation_authorized': False})
    packet = read(PACKET / 'review-packet.json')
    proposals = {row['case_id']: row for row in rows}
    asset_rows = []
    for original in packet['cases']:
        cid = original['case_id']
        q = quality_rows[cid]
        domain = proposals[cid]['domain'] if cid in proposals else original['provisional_primary_domain']
        disqualifiers = [gap for gap in q['gaps'] if gap in ('original_contract_or_attempt_unavailable', 'baseline_not_applicable_retained')]
        asset_rows.append({'case_id': cid, 'domain_proposal_not_approved': domain,
            'structural_comparison_available_not_correctness': not disqualifiers, 'structural_disqualifiers': disqualifiers,
            'actual_quality_gaps': q['gaps']})
    upper = Counter(row['domain_proposal_not_approved'] for row in asset_rows if row['structural_comparison_available_not_correctness'])
    proposal_upper = Counter(row['domain'] for row in rows if not any(gap in quality_rows[row['case_id']]['gaps'] for gap in
        ('original_contract_or_attempt_unavailable', 'baseline_not_applicable_retained')))
    write('readiness-gap-analysis.json', {'format': 'coverage-asset-gap-analysis/v1', 'attempts': 17,
        'actual': {'independent_responses': quality['independent_responses'], 'structured_labels_verified': quality['structured_labels_verified'],
            'scored_cases': 0, 'approved_coverage_cases': 0, 'quality_status': quality['status'], 'quality_metrics_calculated': False},
        'thresholds': ref(ROOT / 'evaluation/global-investigation-v1/thresholds-v1.json'),
        'frozen_thresholds_unchanged': True, 'asset_domain_proposals': asset_rows,
        'provisional_structural_upper_bounds_not_passes': dict(upper),
        'draft_coverage_if_later_approved_structural_upper_bounds_not_passes': dict(proposal_upper),
        'auth_transaction_structurally_comparable': upper.get('auth/transaction', 0),
        'minimum_additional_auth_transaction_assets': max(0, 2 - upper.get('auth/transaction', 0)),
        'no_counterfactual_correctness_scores_computed': True, 'overall_release_ready': False})
    write('binding.json', {'draft_sha256': sha(output / 'coverage-draft.json'),
        'draft_bundle_canonical_sha256': payload_digest(read(output / 'coverage-draft.json')),
        'payload_hashes': {r['case_id']: r['payload_sha256'] for r in details},
        'canonical_payload_hash': 'json.dumps(payload_without_human_approval, sort_keys=True, separators=(",", ":")), UTF-8',
        'human_approval_fields_are_all_null': True, 'new_approvals_created': 0,
        'source_only_no_runtime_or_held_out_claim': True, 'operator_sha256': sha(Path(__file__))})
    lines = ['# 0.18.0 覆盖标签待确认材料', '',
        '本包是分析草案，不是新的本人批准。五例源码职责已签署，不需要重复签同一源码payload。',
        '此处只确认领域、问题族、适用专用路径规则、跨层与自主/辅助；不改变定位结果或原始输入。', '',
        '| 案例 | 主领域建议 | 问题族 | 专用路径规则外 | 跨层 | 首轮方式 |', '| --- | --- | --- | --- | --- | --- |']
    for row in rows:
        lines.append('| ' + ' | '.join([row['case_id'], row['domain'], row['problem_family'],
            str(row['without_dedicated_path_rule']), str(row['cross_layer']), row['assistance']]) + ' |')
    lines += ['', '完整值见coverage-draft.json；逐例完整payload SHA256及原始规则/输入绑定见binding.json和evidence.json。',
        '规则外仅指准确分支上没有适用、匹配且拥有该职责文件的专用生产路径规则；并非完全无规则，也不是held-out。',
        'autonomous仅指冻结首轮输入，无人工源码提示；之后的辅助职责审查/恢复不能混入该组。',
        '#68714跨层是FE折叠与BE列执行的明确语义对照，不意味着双方均需修改。',
        '#66024旧契约unavailable，不能确认原始两臂自主/辅助属性；本包不为它生成覆盖payload或再请求签字。', '',
        '## 本人如何回应', '',
        '请gaotianpeng复核其中五例。可支持、驳回或提出修订。',
        '只需在包外的coverage-response.md填写本人结论；不重复复制源码哈希、不改human_approval。',
        '整体支持时明确列出的草案文件哈希及所负责的案例，即可绑定其中完整覆盖payload；不默认其他审查者批准。',
        '若修改任何字段或basis，须生成新草案与哈希后再本人确认；旧批准不静默迁移到新summary。', '',
        '## 总体门槛', '',
        '当前仍13独立回应/6源码标签/0已批准覆盖/0可评分，质量blocked/null。',
        '即使五份草案全部获批，也最多五例，分布为FE1、LOAD2、catalog2。',
        '现有auth两例均无法作完整两臂成功比较，至少还需两例可比较的auth/transaction资产。',
        'BE/storage等领域的职责、上下文及覆盖仍待补齐；不能用BE多例替代缺失领域。',
        '至少12个合格案例、六领域各两例、三个规则外问题族、一个跨层问题及质量阈值均不变。',
        '这里不计算未获批准的召回率或无关上下文比例，也不使用假设性批准伪造指标。', '']
    (output / 'README.md').write_text('\n'.join(lines))
    shutil.copyfile(Path(__file__), output / 'operator.py')
    write('inventory.json', {'files': [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size,
        'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return {'draft_cases': len(rows), 'new_approvals': 0, 'inventory_sha256': sha(output / 'inventory.json'),
        'draft_sha256': sha(output / 'coverage-draft.json'), 'structural_upper_bounds': dict(upper)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.output), ensure_ascii=False))
