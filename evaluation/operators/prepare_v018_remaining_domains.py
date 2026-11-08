"""Source-only remaining-domain handoff; unsigned agent proposals are not labels."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess

from evaluation.review_consumption import paths, payload_digest


QUESTIONS = {
    'issue-60213-cloud-restore-state': [
        '旧独立结论仍为证据不足，不因新Agent草案改为支持。',
        '对比父类回读与Cloud子类gsonPostProcess未调用super的虚分派；不能只看父类函数就排除子类回放缺失。',
        '另查resetTabletForRestore忽略replicaAlloc是否是Cloud固有分配语义；不得与restart现象直接画等号。',
        '缺重启前后元数据和实际回放类型，两个竞争解释均需反证。'],
    'issue-64828-integer-division-boundary': [
        '旧独立结论为可达性静态支持，但未实测SIGFPE；保持证据不足，允许只支持源码职责而不称根因。',
        '分别核对scalar、vector-constant及nullable适配，不把其中一路自动推广到所有输入类型。'],
    'development-68716-41-v1': [
        '冻结输入未裁定自重叠分隔符规范语义，不自动要求FE+BE共同修改。',
        '若只能支持A/B可选职责组，请明确哪组在何种语义下成立；不要为提高召回率选组。'],
    'community-68722-v1': [
        'FE十进制文本与BE二进制真值各自自洽；一致性要求不能自动决定修改侧。',
        '优先明确语义约束或保留条件化替代组；未决时继续证据不足。'],
    'community-69062-v1': [
        'setValue(ptr,len)显式带长度，不可在该层断言NUL被截断。',
        '区分索引调用方职责与CLucene内部缺陷，缺依赖实现或复现应留痕，不虚构唯一修改点。'],
    'community-66024-v1': [
        '已有源码职责批准不重签；旧契约unavailable不能靠覆盖批准恢复两臂可评分。',
        '本例只核对覆盖草案，不代表auth/transaction领域已有两个合格真实案例。'],
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    with path.open('x') as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def prepare(root, draft, output, repositories):
    source = json.loads(draft.read_bytes())
    if source.get('status') != 'agent_draft_unsigned' or source.get('reviewer') is not None:
        raise ValueError('unsigned source proposals required')
    if {row['case_id'] for row in source['cases']} != set(QUESTIONS):
        raise ValueError('remaining-domain proposal set drift')
    for baseline, repo in repositories.items():
        if (subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD']).decode().strip() != baseline
                or subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain', '--untracked-files=all'])):
            raise ValueError('exact clean source baseline required')
    inputs = {}
    for asset in ('global-investigation-v1', 'global-investigation-v2'):
        directory = root / 'evaluation' / asset
        for row in json.loads((directory / 'input-lock.json').read_bytes())['cases']:
            inputs[row['case_id']] = (row, directory / row['input'])
    output.mkdir(parents=True, exist_ok=False)
    (output / 'sources').mkdir()
    (output / 'inputs').mkdir()
    rows, references, normalization = [], [], []
    approved = json.loads((root / ('evaluation/global-investigation-labels-v4/review-submissions/'
        '2026-11-06-personal-import-v2/structured-labels.json')).read_bytes())
    approved = {row['case_id']: row for row in approved['cases']}
    for row in source['cases']:
        cid = row['case_id']
        pending = copy.deepcopy(row['structured_label'])
        if pending is not None and pending.get('payload') is None:
            if pending.get('payload_sha256') is not None or pending.get('human_approval') is not None:
                raise ValueError('empty source proposal cannot carry a signature')
            pending = None
        coverage = row['coverage']
        if coverage['human_approval'] is not None or payload_digest(coverage['payload']) != coverage['payload_sha256']:
            raise ValueError('unsigned coverage payload drift')
        if pending is not None:
            if pending['human_approval'] is not None or payload_digest(pending['payload']) != pending['payload_sha256']:
                raise ValueError('unsigned source proposal drift')
            payload = pending['payload']
        else:
            payload = {k: v for k, v in approved[cid].items() if k != 'human_approval'}
        case, input_path = inputs[cid]
        if (case['sha256'] != sha(input_path) or row['input_sha256'] != case['sha256']
                or payload['baseline_commit'] != case['baseline_commit']):
            raise ValueError('frozen input/baseline drift')
        with (output / 'inputs' / (cid + '.yaml')).open('xb') as handle:
            handle.write(input_path.read_bytes())
        necessary, context = set(), paths(payload['relevant_context_paths']) | paths(payload['unrelated_paths'])
        for group in payload['responsibility_groups']:
            necessary |= paths(group['required_files']) | paths(group['required_companions'])
            context |= paths(group['read_only_context'])
        if set(payload['source_blobs']) - (necessary | context):
            raise ValueError('unclassified source blob in proposal')
        old_payload_sha = payload_digest(payload)
        for path in sorted((necessary | context) - set(payload['source_blobs'])):
            tree = subprocess.check_output(['git', '-C', str(repositories[case['baseline_commit']]),
                'ls-tree', '-z', case['baseline_commit'], '--', path]).split(b'\0')[0]
            metadata, separator, name = tree.partition(b'\t')
            fields = metadata.split()
            if not separator or name.decode() != path or len(fields) != 3 or fields[1] != b'blob':
                raise ValueError('unbound proposal path absent from exact baseline: ' + path)
            payload['source_blobs'][path] = fields[2].decode()
            normalization.append({'case_id': cid, 'path': path, 'blob_id': fields[2].decode(),
                'method': 'exact_baseline_git_ls_tree', 'roles_changed': False})
        if pending is not None:
            pending['original_agent_payload_sha256'] = old_payload_sha
            pending['payload_sha256'] = payload_digest(payload)
            pending['status'] = 'pending_after_exact_blob_binding_not_human_approved'
        for path, blob in sorted(payload['source_blobs'].items()):
            repo = repositories[case['baseline_commit']]
            actual = subprocess.check_output(['git', '-C', str(repo), 'rev-parse',
                case['baseline_commit'] + ':' + path]).decode().strip()
            if actual != blob:
                raise ValueError('proposal path/blob drift')
            relative = 'sources/' + blob + '.blob'
            target = output / relative
            if not target.exists():
                with target.open('xb') as handle:
                    handle.write(subprocess.check_output(['git', '-C', str(repo), 'cat-file', 'blob', blob]))
            references.append({'case_id': cid, 'path': path, 'blob_id': blob, 'source': relative,
                               'size_bytes': target.stat().st_size, 'sha256': sha(target)})
        rows.append({'case_id': cid, 'status': 'pending_independent_review', 'human_approval': None,
                     'source_role_proposal': pending, 'coverage_proposal': coverage,
                     'existing_source_approval_preserved': approved.get(cid, {}).get('human_approval'),
                     'review_questions': QUESTIONS[cid], 'runtime_executed': False})
    write(output / 'pending.json', {'format': 'remaining-domain-source-handoff/v1', 'status': 'pending',
        'cases': rows, 'human_approval': None, 'quality_metrics_calculated': False,
        'prediction_rankings_included': False, 'prediction_input': False, 'release_ready': False})
    write(output / 'source-references.json', {'complete_git_blobs': True, 'rows': references})
    prior = root / ('evaluation/global-investigation-labels-v4/review-requests/'
                    '2026-11-05-source-chains-v1/review-form.md')
    with (output / 'prior-source-review.original.md').open('xb') as handle:
        handle.write(prior.read_bytes())
    write(output / 'binding.json', {'agent_draft_sha256': sha(draft), 'prior_source_review_sha256': sha(prior),
        'control_commit': source['control_commit'], 'summary_sha256': source['summary_sha256'],
        'operator_sha256': sha(Path(__file__)), 'new_human_approvals_created': 0,
        'all_prior_evidence_insufficient_decisions_preserved': True,
        'draft_sufficiency_is_agent_opinion_not_human_approval': True,
        'agent_validity_scores_and_prediction_rankings_not_imported': True,
        'missing_blob_bindings_added_from_exact_tree': normalization,
        'payload_hash': 'SHA256 UTF-8 json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)',
        'coverage_limitations': ['no newly approved domain counts',
            'participant-only 50939/51062/51168/64803 still need independent source review',
            'auth cases with unavailable original contracts cannot satisfy two-arm real-case coverage',
            'two supplemental auth/transaction scenarios are not real-defect quota replacements']})
    lines = ['# 其余领域独立源码复核（待填写）', '',
        '只读材料：pending.json、inputs/、sources/及source-references.json；不展示预测排名。',
        'Agent草案的“sufficient”不是人工结论，旧“证据不足”原文完整保留；不要求审查者支持草案。',
        '必要companion是必须核对的证据，不是必须修改的文件。没有运行Doris，不计运行定位成功。',
        '若内容需要修订，先填修订建议，再生成新精确payload，不能签旧哈希批准修改后的内容。',
        '正式批准前需本人对精确source-role及coverage payload分别确认。未填写不算批准。', '']
    for row in rows:
        lines += ['## ' + row['case_id'], ''] + ['- 待查：' + q for q in row['review_questions']]
        pending = row['source_role_proposal']
        lines += ['', '- 待审职责payload SHA256：' + ('`' + pending['payload_sha256'] + '`' if pending else '已有批准保持不变，不重签'),
            '- 待审覆盖payload SHA256：`' + row['coverage_proposal']['payload_sha256'] + '`',
            '- 本人姓名：', '- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：',
            '- 源码职责结论（支持精确payload／驳回／证据不足／基线不适用）：',
            '- 本人核对的职责payload SHA256：', '- 覆盖标签结论及本人核对的payload SHA256：',
            '- 依据／反证／必要修订／未运行等限制：', '']
    with (output / 'review-form.md').open('x') as handle:
        handle.write('\n'.join(lines))
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size,
        'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return {'cases': len(rows), 'source_refs': len(references), 'new_approvals': 0,
            'inventory_sha256': sha(output / 'inventory.json')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--draft', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repo', action='append', required=True)
    args = parser.parse_args()
    repos = {key: Path(value) for key, value in (s.split('=', 1) for s in args.repo)}
    print(json.dumps(prepare(args.root, args.draft, args.output, repos)))
