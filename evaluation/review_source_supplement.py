"""Evaluator-only exact-source review supplements. Never predictions or approvals."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def safe_path(value):
    path = PurePosixPath(value)
    if (not value or path.is_absolute() or '..' in path.parts or '\\' in value
            or str(path) != value or value == '.'):
        raise ValueError('unsafe source path')
    return value


class ExactSource:
    def __init__(self, repo, commit):
        self.repo, self.commit, self.cache = Path(repo), commit, {}
        if not re.fullmatch('[0-9a-f]{40}', commit):
            raise ValueError('full baseline commit required')
        self.verify()

    def git(self, *args):
        return subprocess.check_output(
            ['git', '--no-replace-objects', '-C', str(self.repo), *args])

    def verify(self):
        if (self.git('rev-parse', 'HEAD').decode().strip() != self.commit
                or self.git('status', '--porcelain', '--untracked-files=all')):
            raise ValueError('exact clean source checkout required')

    def read(self, path, expected_blob=None):
        safe_path(path)
        if path not in self.cache:
            tree = self.git('ls-tree', '-z', self.commit, '--', path)
            rows = [r for r in tree.split(b'\0') if r]
            if len(rows) != 1:
                raise ValueError('source file missing or ambiguous')
            meta, name = rows[0].split(b'\t', 1)
            mode, kind, blob = meta.decode().split()
            if mode not in ('100644', '100755') or kind != 'blob' or name.decode() != path:
                raise ValueError('source must be a regular exact Git blob')
            if int(self.git('cat-file', '-s', blob)) > 2 * 1024 * 1024:
                raise ValueError('review source exceeds file budget')
            raw = self.git('cat-file', 'blob', blob)
            raw.decode('utf-8')
            self.cache[path] = ({'path': path, 'blob_id': blob, 'size_bytes': len(raw),
                                 'sha256': sha(raw), 'asset': 'sources/' + blob + '.source'}, raw)
        metadata, raw = self.cache[path]
        if expected_blob is not None and metadata['blob_id'] != expected_blob:
            raise ValueError('review context blob drift')
        return metadata, raw

    def cite(self, path, start, end, anchor, claim, kind):
        metadata, raw = self.read(path)
        lines = raw.decode().splitlines(keepends=True)
        if not 1 <= start <= end <= len(lines) or end - start > 100:
            raise ValueError('bounded exact source range required')
        excerpt = ''.join(lines[start - 1:end])
        if not anchor or anchor not in excerpt:
            raise ValueError('source citation anchor missing')
        return {**metadata, 'start_line': start, 'end_line': end,
                'excerpt': excerpt, 'excerpt_sha256': sha(excerpt.encode()),
                'kind': kind, 'analyst_claim': claim,
                'selection': 'post_prediction_analyst_selected_not_autonomous_discovery'}


def build_supplement(*, root, work, packet, submitted, correction, specs, repositories,
                     frozen_inputs, output, control_state=None):
    """Create a new rank-blind source bundle; refuse all pre-existing output paths."""
    root, output = Path(root).resolve(), Path(output)
    if output.exists() or output.is_symlink():
        raise ValueError('new output directory required; historical bundles are immutable')

    def read_bound(relative):
        safe_path(relative)
        path = root / relative
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError('review input must remain inside packet root')
        raw = path.read_bytes()
        return {'path': relative, 'sha256': sha(raw), 'size_bytes': len(raw)}, raw

    bindings = {}
    for name, relative in [('work', work), ('packet', packet), ('submitted', submitted),
                           ('correction', correction)]:
        bindings[name], raw = read_bound(relative)
        if name != 'submitted':
            bindings[name]['document'] = json.loads(raw)
    work_doc = bindings['work']['document']
    packet_doc = bindings['packet']['document']
    correction_doc = bindings['correction']['document']
    if correction_doc['source_submission_sha256'] != bindings['submitted']['sha256']:
        raise ValueError('reviewer correction does not bind submitted bytes')
    work_cases = {r['case_id']: r for r in work_doc['cases']}
    packet_cases = {r['case_id']: r for r in packet_doc['cases']}
    if len(specs) > 17 or len({s['case_id'] for s in specs}) != len(specs):
        raise ValueError('bounded unique existing case selection required')
    readers = {commit: ExactSource(repo, commit) for commit, repo in repositories.items()}
    if any(output.resolve().is_relative_to(reader.repo.resolve()) for reader in readers.values()):
        raise ValueError('review output must not mutate a source checkout')
    rows, input_assets = [], {}
    for spec in specs:
        cid = spec['case_id']
        if not re.fullmatch('[A-Za-z0-9._-]+', cid):
            raise ValueError('safe case identifier required')
        case, previous = packet_cases[cid], work_cases[cid]
        input_path = Path(frozen_inputs[cid])
        if (input_path.is_symlink() or not input_path.resolve().is_relative_to(root.parent)
                or input_path.stat().st_size > 4 * 1024 * 1024):
            raise ValueError('bounded frozen evaluator input required')
        input_raw = input_path.read_bytes()
        if sha(input_raw) != case['input_sha256']:
            raise ValueError('frozen issue input drift')
        input_asset = 'inputs/' + cid + '.input'
        input_assets[input_asset] = input_raw
        reader = readers[case['baseline_commit']]
        for template in ('structured_label_template', 'coverage_template'):
            item = previous.get(template)
            if item is not None and any(item[k] != case[k] for k in ('case_id', 'baseline_commit', 'input_sha256')):
                raise ValueError('work template input/baseline drift')
        contexts = []
        for item in sorted(previous['two_arm_context'], key=lambda value: value['path']):
            source, raw = reader.read(item['path'], item['blob_id'])
            # Show actual declarations and selected problem terms, not scores/rankings.
            pattern = re.compile(spec['context_terms'], re.IGNORECASE)
            matches = [{'line': n, 'text': line[:600]} for n, line in
                       enumerate(raw.decode().splitlines(), 1) if pattern.search(line)][:12]
            contexts.append({**source, 'evidence_matches': matches,
                'classification': None,
                'analyst_note': spec.get('context_notes', {}).get(item['path'],
                    '完整源码已绑定；词项命中或未命中都不等于职责或无关判断，待实际审查。')})
        citations = [reader.cite(*step) for step in spec['chain']]
        candidates = [reader.read(path)[0] for path in spec['responsibilities']]
        companions = [{**reader.read(path)[0], 'analyst_note': note}
                      for path, note in spec['companions'].items()]
        rows.append({'case_id': cid, 'baseline_commit': case['baseline_commit'],
            'input_sha256': case['input_sha256'],
            'frozen_input_asset': input_asset,
            'prior_consumption_status': previous['consumption_status'],
            'comparison_gaps_preserved': previous['comparison_gaps'],
            'candidate_responsibilities': spec['responsibilities'],
            'candidate_sources': candidates,
            'companion_review': spec['companions'], 'companion_sources': companions,
            'duty_chain': citations,
            'counterevidence_and_limits': spec['limits'], 'questions_for_reviewer': spec['questions'],
            'two_arm_context': contexts, 'reviewer_decision': None,
            'structured_label_approval': None, 'coverage_approval': None,
            'runtime_verified': False, 'root_cause_confirmed': False})
    for reader in readers.values():
        reader.verify()
    assets = {metadata['asset']: raw for reader in readers.values()
              for metadata, raw in reader.cache.values()}
    if sum(len(raw) for raw in assets.values()) > 20 * 1024 * 1024:
        raise ValueError('supplement total source budget exceeded')
    for binding in bindings.values():
        binding.pop('document', None)
    result = {'format': 'investigation-source-review-supplement/v1',
        'status': 'analyst_source_evidence_pending_independent_confirmation',
        'bindings': bindings, 'case_count': len(rows),
        'control_state': control_state,
        'formal_clean_control_acceptance': False,
        'context_order': 'path_sorted_union_without_prediction_rankings',
        'reviewer': correction_doc['corrected_reviewer'], 'cases': rows,
        'spec_sha256': sha(json.dumps(specs, sort_keys=True, ensure_ascii=False).encode()),
        'builder_sha256': sha(Path(__file__).read_bytes()),
        'source_worktrees_clean_before_and_after': True,
        'prediction_input': False, 'historical_case_fix_patch_used': False,
        'human_approved': False, 'quality_metrics_calculated': False,
        'allowed_files': [], 'allowed_test_files': [], 'required_tests': [],
        'automatic_mutation_authorized': False, 'release_authorized': False}
    output.mkdir(parents=True, exist_ok=False)

    def write(relative, raw):
        path = output / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as handle:
            handle.write(raw)

    for relative, raw in assets.items():
        write(relative, raw)
    for relative, raw in input_assets.items():
        write(relative, raw)
    write('source-review.json', (json.dumps(result, indent=2, ensure_ascii=False) + '\n').encode())
    form = ['# 准确源码职责补充复核（待实际填写）', '',
        '审查者：gaotianpeng（实际参与情况逐例确认，不由分配或模板推断）。', '',
        '这是预测后的辅助材料，不是自主发现；必要文件可以在两臂预测之外。',
        '完整源码在 sources/，行号、blob 与字节哈希见 source-review.json。',
        '职责候选不是可编辑范围，companion 是待审角色，不表示必须修改该文件。',
        '专用路径规则指 Skills 定位规则，不是 Doris 的实现方法。',
        '旧预测、失败、粗粒度意见均保留；本表不授予 Executor 或发布权限。', '',
        'source-review.json SHA-256：`' + sha((output/'source-review.json').read_bytes()) + '`。', '']
    for row in rows:
        form += ['## ' + row['case_id'], '',
                 '准确基线：`' + row['baseline_commit'] + '`。', '',
                 '冻结输入：[' + row['frozen_input_asset'] + '](' + row['frozen_input_asset'] + ')。', '',
                 '实现职责候选（不是许可）：' + '；'.join('`' + p + '`' for p in row['candidate_responsibilities']) + '。', '',
                 'Companion 角色待审（只读不等于必须修改）：', '']
        form += ['- `' + path + '`：' + note for path, note in row['companion_review'].items()]
        form += ['',
                 '### 已补源码链（分析者摘录，尚非批准）', '']
        for c in row['duty_chain']:
            form.append('- [' + c['path'] + ':' + str(c['start_line']) + '](' + c['asset']
                        + ')：' + c['analyst_claim'])
        form += ['', '### 保留的反证与限制', ''] + ['- ' + s for s in row['counterevidence_and_limits']]
        form += ['', '### 请实际确认', ''] + ['- ' + s for s in row['questions_for_reviewer']]
        form += ['', '结论（支持／驳回／证据不足／基线不适用）：待填。',
            '必要职责替代组（required_files）：待填。',
            '必要 companion（required_companions，无则明确无）：待填。',
            '只读上下文（read_only_context）：待填。',
            '领域／问题族／无专用路径规则／跨层／人工提示及依据：待填。',
            '实际署名及参与定位、规则修改、形成结论前查看预测排名情况：待填。', '',
            '| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |',
            '| --- | --- |']
        form += ['| ' + c['path'] + ' | 待填；完整 blob `' + c['blob_id'] + '` |'
                 for c in row['two_arm_context']]
        form += ['']
    write('review-form.md', ('\n'.join(form) + '\n').encode())
    readme = '''# 准确源码职责补充包（尚待独立确认）

案例清单和数量见 source-review.json；补充已冻结案例的职责证据，不增加原尝试分母。
只补证据，不重跑或改写预测，不新增路由规则，不预先计算质量指标。

- `source-review.json`：逐例冻结输入、职责链、反证、companion 待审理由和上下文完整源码绑定。
- `sources/`：准确基线的完整 Git blob，文件头许可证保留，不依赖本机临时目录才能阅读。
- `inputs/`：原冻结输入的逐字节副本；不替代缺失的旧运行契约。
- `review-form.md`：实际审查者填写的入口，没有预选结论。
- `inventory.json`：填写前全部材料的大小和 SHA-256；填写后的原文需另外归档，不追改原 inventory。

必要职责可以在两臂预测之外；只读分派或语义对照不自动变为 required companion，更不授权修改。
两臂上下文按路径排序，不显示分数或预测排名。词项匹配仅帮助查阅，不是相关性判定。
本材料由看过预测的分析者选取，属于人工辅助；不能计入自主检索命中。
用户已确认最新填写表审查者为 gaotianpeng；本补充仍须由其实际确认，不能代签。

请先核对完整源码、反证及输入适用性，再填写必要替代组、companion（无则明确无）、
上下文逐项相关性及覆盖字段。无法判断可填证据不足，不必被迫给出正向结论。
形成精确 payload 后再确认其哈希；旧“支持草案”和本次署名更正均不替代精确批准。
不新增 Executor、服务启停、编译、部署、提交或发布权限。
'''
    write('README.md', readme.encode())
    files = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size,
              'sha256': sha(p.read_bytes())} for p in sorted(output.rglob('*')) if p.is_file()]
    write('inventory.json', (json.dumps({'status': result['status'], 'files': files,
        'human_approved': False, 'prediction_input': False}, indent=2) + '\n').encode())
    return result
