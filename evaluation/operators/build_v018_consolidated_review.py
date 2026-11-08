"""One rank-blind, exact-source handoff; missing human decisions stay missing."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from evaluation.operators.archive_v018_business_development import verify_inventory


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def digest(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def arm_availability(arm):
    """A blocked report is not a missing input contract (or vice versa)."""
    return {
        'old_contract_unavailable_preserved': arm.get('contract') is None,
        'old_report_unavailable_preserved': arm.get('report') is None,
        'old_arm_outcome': arm['outcome'],
    }


JAVA = 'fe/fe-core/src/main/java/org/apache/doris/'
AUTH_HINTS = {
    'historical-auth-61631-v1': {
        'paths': [JAVA + p for p in (
            'nereids/rules/rewrite/CheckPrivileges.java', 'nereids/rules/rewrite/ColumnPruning.java',
            'nereids/rules/analysis/UserAuthentication.java', 'mysql/privilege/AccessControllerManager.java',
            'catalog/authorizer/ranger/doris/RangerDorisAccessController.java',
            'nereids/jobs/executor/Rewriter.java')],
        'questions': [
            '核对 Rewriter 安装 CheckPrivileges、继承 ColumnPruning 的 CTE producer/consumer 访问分派。',
            '核对 checkColumnPrivileges → UserAuthentication.checkPermission → checkColumnsPriv → checkColsPriv。',
            '区分职责修改点、必须核对的继承/授权实现和普通上下文；静态链不证明 Ranger 实际部署或运行绕过。',
            '自动检索尚未完整找到 CheckPrivileges；这些是冻结预测后的人工补查，不计自主发现。']},
    'historical-auth-67345-v1': {
        'paths': [JAVA + p for p in (
            'nereids/trees/plans/commands/ExplainDictionaryCommand.java',
            'nereids/trees/plans/commands/ShowDictionariesCommand.java',
            'nereids/trees/plans/commands/ShowCommand.java', 'dictionary/DictionaryManager.java',
            'qe/StmtExecutor.java', 'nereids/parser/LogicalPlanBuilder.java')],
        'questions': [
            '核对 SQL visitor → Command.run/ShowCommand.run → 两个 doRun → DictionaryManager。',
            '入口与 manager 层缺少权限调用仅是本层证据；仍须检查上游是否另有统一授权，不把缺调用当完整运行证明。',
            '必要 companion 是必须核对的证据，不表示这些生产文件都应修改；保留两个命令的覆盖差异。',
            '分开记录自主入口/typed receiver 发现和人工补充的 parent/executor 调查。']},
}

SOURCE_HINTS = {**AUTH_HINTS,
    'historical-storage-68715-v1': {
        'paths': ['be/src/storage/key_coder.h', 'be/src/storage/key_coder.cpp',
                  'be/src/storage/index/inverted/inverted_index_writer.cpp',
                  'be/src/storage/index/inverted/inverted_index_reader.cpp'],
        'questions': ['人工补查：编码注释明确区分 -0.0 与 +0.0；核对 writer 与 query 两侧 key coder。',
                      '冻结预测被 CAST/COUNT 准备及显示表达式带偏，未自主找到这些文件；原失败不改写。',
                      '普通浮点比较与索引排序语义应区分；这只是源码职责待审，不是运行确认。']},
    'issue-50939-numeric-date-cast': {
        'paths': ['be/src/vec/functions/function_cast.h', 'be/src/vec/functions/function_cast.cpp',
                  'regression-test/suites/correctness_p0/test_cast_date_decimal.groovy'],
        'questions': ['旧参与者线索：decimal 存储整数与 scale 的日期转换；请真实独立核对，不继承参与者批准。']},
    'issue-51062-modulo-boundary': {
        'paths': ['be/src/vec/functions/modulo.cpp', 'regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy'],
        'questions': ['旧参与者线索：最小有符号数余 -1；区分实际类型分派、必要边界断言和非必要 companion。']},
    'issue-64803-string-split-return': {
        'paths': ['be/src/vec/functions/function_string.h',
                  JAVA + 'nereids/trees/expressions/functions/executable/StringArithmetic.java'],
        'questions': ['旧参与者线索：空字符串元素与 array offset；常量和逐行分隔符分开核对，不能预设两侧都必须修改。']},
    'issue-51168-create-view-analysis': {
        'paths': [JAVA + 'nereids/trees/plans/commands/info/BaseViewInfo.java',
                  JAVA + 'nereids/rules/analysis/BindExpression.java',
                  JAVA + 'nereids/parser/LogicalPlanBuilderForCreateView.java'],
        'questions': ['旧参与者线索：视图 SQL 重写将别名当真表持久化；区分修改点、必要核对路径及普通上下文。']},
}


def build(root, replay, output, response, repositories, extensions):
    control = replay / 'control'
    commit = subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip()
    if subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all']):
        raise ValueError('clean committed control required before reviewer handoff')
    if response.resolve().is_relative_to(output.resolve()):
        raise ValueError('human response must remain outside the sealed packet')
    if json.loads((replay / 'quality/provenance.json').read_bytes())['control_commit'] != commit:
        raise ValueError('quality/control commit mismatch')
    labels_path = root / ('evaluation/global-investigation-labels-v4/review-submissions/'
        '2026-11-08-context-approved-v1/structured-labels.json')
    approved = {r['case_id']: r for r in json.loads(labels_path.read_bytes())['cases']}
    coverage_path = root / ('evaluation/global-investigation-labels-v4/review-submissions/'
        '2026-11-06-coverage-approved-v1/coverage.json')
    coverage = {r['case_id']: r for r in json.loads(coverage_path.read_bytes())['cases']}
    baseline = json.loads((replay / 'quality/baseline.json').read_bytes())['cases']
    output.mkdir(parents=True, exist_ok=False)
    (output / 'sources').mkdir()
    (output / 'inputs').mkdir()
    contexts, source_refs = [], {}
    cases = []
    for cid, arm in baseline.items():
        old = json.loads((replay / arm['report']['path']).read_bytes()) if arm.get('report') else None
        new_path = replay / 'investigation/evidence' / (cid + '.report.json')
        current = json.loads(new_path.read_bytes())
        source = replay / arm['input']['path']
        if sha(source) != arm['input']['sha256']:
            raise ValueError('original frozen input drift')
        cases.append((cid, source, old, current, new_path, 'original_seventeen_attempts',
                      arm_availability(arm)))
    if len(cases) != 17:
        raise ValueError('original denominator must remain seventeen')
    for cid, source, old_path, current_path in extensions:
        old_contract = old_path.parent.parent / 'workspace/runs' / cid / 'repair-cycle-input.json'
        old_result = json.loads(old_path.with_suffix('.result.json').read_bytes())
        if not old_contract.is_file() or sha(old_contract) != old_result['contract_sha256']:
            raise ValueError('extension old contract binding mismatch')
        result = json.loads(current_path.with_suffix('.result.json').read_bytes())
        if (result['control_commit'] != commit or not result['control_worktree_clean']
                or result['input_sha256'] != sha(source) or result['report_sha256'] != sha(current_path)
                or result['outcome'] != 'report_produced'):
            raise ValueError('extension identity or committed-control evidence mismatch')
        cases.append((cid, source, json.loads(old_path.read_bytes()),
                      json.loads(current_path.read_bytes()), current_path, 'historical_development_extension',
                      arm_availability({'contract': {'sha256': sha(old_contract)},
                                        'report': {'sha256': sha(old_path)},
                                        'outcome': old_result['outcome']})))
    if len({r[0] for r in cases}) != len(cases):
        raise ValueError('duplicate case in consolidated review')
    for cid, source, old, current, current_path, cohort, availability in cases:
        baseline_commit = current['baseline_commit']
        repo = repositories[baseline_commit]
        if subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD']).decode().strip() != baseline_commit:
            raise ValueError('source baseline mismatch')
        if subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain', '--untracked-files=all']):
            raise ValueError('source checkout must remain clean')
        existing = approved.get(cid)
        if existing and digest({k: v for k, v in existing.items() if k != 'human_approval'}) != existing[
                'human_approval']['approved_payload_sha256']:
            raise ValueError('prior exact source approval digest mismatch')
        known = existing.get('source_blobs', {}) if existing else {}
        paths = set(known) | {r['path'] for r in current['files']}
        paths |= {r['path'] for r in old['files']} if old else set()
        hints = SOURCE_HINTS.get(cid, {'paths': [], 'questions': []})
        # Hints are explicitly after prediction; none enter producer inputs.
        paths |= set(hints['paths'])
        payload = {k: copy.deepcopy(v) for k, v in existing.items() if k != 'human_approval'} if existing else None
        refs = []
        for path in sorted(paths):
            raw = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', baseline_commit + ':' + path]).decode().strip()
            if path in known and known[path] != raw:
                raise ValueError('approved source blob differs from exact tree')
            content = subprocess.check_output(['git', '-C', str(repo), 'cat-file', 'blob', raw])
            target = output / 'sources' / (raw + '.blob')
            if not target.exists():
                with target.open('xb') as handle:
                    handle.write(content)
            refs.append({'path': path, 'blob_id': raw, 'source': str(target.relative_to(output)),
                         'size_bytes': len(content), 'sha256': sha(target),
                         'analyst_added_after_prediction': path in hints['paths']})
        source_refs[cid] = refs
        target = output / 'inputs' / (cid + source.suffix)
        shutil.copyfile(source, target)
        contexts.append({'case_id': cid, 'cohort': cohort, 'baseline_commit': baseline_commit,
            'input_sha256': sha(source), 'current_report_sha256': sha(current_path),
            **availability,
            'two_arm_context_paths_sorted_not_ranked': sorted(paths),
            'existing_exact_label_preserved': copy.deepcopy(existing),
            'existing_exact_coverage_preserved': copy.deepcopy(coverage.get(cid)),
            'draft_source_payload': payload, 'draft_source_payload_sha256': digest(payload) if payload else None,
            'new_context_classifications': [{'path': p, 'classification': None, 'basis': None}
                                            for p in sorted(paths - set(known))],
            'analyst_questions_not_approved_roles': hints['questions'],
            'coverage_draft': {k: None for k in ('domain', 'problem_family', 'without_dedicated_path_rule',
                                                'cross_layer', 'assistance', 'basis')},
            'reviewer': None, 'participated_in_localization': None, 'participated_in_rule_changes': None,
            'saw_prediction_ranking_before_conclusion': None, 'decision': None,
            'status': 'pending', 'human_approval': None, 'runtime_verified': False})
    write(output / 'review-drafts.json', {'status': 'pending_not_labels', 'control_commit': commit,
        'cases': contexts, 'human_approval': None, 'prediction_input': False})
    write(output / 'source-references.json', {'complete_git_blobs': True, 'cases': source_refs})
    write(output / 'binding.json', {'control_commit': commit, 'original_attempts': 17,
        'historical_development_extensions': len(extensions), 'prior_labels_sha256': sha(labels_path),
        'quality_report_sha256': sha(replay / 'quality/quality.json'),
        'canonical_payload_serialization': 'json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8"); exclude human_approval',
        'file_sha256': 'exact stored bytes; inventory excludes itself',
        'new_approval_created': False, 'source_support_is_not_runtime_success': True,
        'old_unavailable_contract_not_reconstructed': True, 'release_ready': False})
    shutil.copyfile(Path(__file__), output / 'operator.py')
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)}
        for p in sorted(output.rglob('*')) if p.is_file()]})
    lines = ['# 0.18.0 集中独立复核回执（本人填写，包外文件）', '',
        '完整材料：`' + str(output) + '`', '整包 inventory SHA256：`' + sha(output / 'inventory.json') + '`', '',
        '先读准确完整源码；包内路径按字母排列，不给预测排名。不要为了数量选择职责组。',
        '已有批准保留；只补新字段时不得用旧哈希替新 payload 签字。证据不足可原样保留。',
        '草案不是正式标签。填完分类/职责/覆盖后规范化并重算精确 payload，再由本人确认完整哈希。',
        '必要 companion = 必须核对的职责证据，不等于必须修改。无运行证据，不计 Doris 修复/运行定位成功。',
        '原17例分母保留；3例新增历史 development 不冒充 held-out，也不自动达到六领域门槛。', '']
    for row in contexts:
        lines += ['## ' + row['case_id'], '', '- 本人姓名：', '- 是否参与此例定位：', '- 是否参与规则修改：',
            '- 形成结论前是否看过预测排名：', '- 结论（支持精确payload／驳回／证据不足／基线不适用）：',
            '- 新增上下文逐路径分类及源码依据：', '- 必要职责／companion 修订（没有则写无）：',
            '- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：', '- 本人确认的规范化 payload SHA256：',
            '- 限制及仍缺证据：', '']
    with response.open('x') as handle:
        handle.write('\n'.join(lines).rstrip() + '\n')
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json'),
            'response': str(response), 'new_approvals': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'replay', 'output', 'response'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--repo', action='append', required=True)
    parser.add_argument('--extension', action='append', default=[], help='case,input,old-report,new-report')
    args = parser.parse_args()
    repos = {k: Path(v).resolve() for k, v in (r.split('=', 1) for r in args.repo)}
    extensions = [(parts[0], *(Path(v).resolve() for v in parts[1:]))
                  for parts in (r.split(',') for r in args.extension)]
    print(json.dumps(build(args.root.resolve(), args.replay.resolve(), args.output.resolve(),
                           args.response.resolve(), repos, extensions)))
