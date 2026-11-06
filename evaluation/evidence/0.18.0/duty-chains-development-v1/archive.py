"""Preserve two development arms and full source blobs; no role labels inferred."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from evaluation.operators.archive_v018_member_navigation import inventory


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def archive(source, output):
    output.mkdir(parents=True, exist_ok=False)
    for old, new in (('probe17-v1', 'before-business-calls'), ('probe17-v2', 'latest')):
        shutil.copytree(source / old, output / new)
    logs = output / 'logs'
    logs.mkdir()
    for path in source.glob('*.log'):
        shutil.copyfile(path, logs / path.name)
    sources = output / 'sources'
    sources.mkdir()
    summary = json.loads((output / 'latest/summary.json').read_bytes())
    refs = set()
    for check in summary['index_checks']:
        for records in check['duty_examples'].values():
            for record in records:
                for ref in [record, *record['targets'], record.get('discovered_from', {})]:
                    if ref.get('path') and ref.get('blob_id'):
                        refs.add((check['baseline_commit'], ref['path'], ref['blob_id']))
    rows = []
    total = 0
    for commit, path, blob in sorted(refs):
        repo = summary['index_bindings'][commit]['repo_dir']
        tree = subprocess.check_output(['git', '-C', repo, 'ls-tree', '-z', commit, '--', path]).split(b'\0')[0]
        assert tree.split(b'\t')[0].split()[-1].decode() == blob
        size = int(subprocess.check_output(['git', '-C', repo, 'cat-file', '-s', blob]))
        assert size <= 1048576 and total + size <= 8388608
        raw = subprocess.check_output(['git', '-C', repo, 'cat-file', 'blob', blob])
        total += len(raw)
        target = sources / (blob + '.source')
        if target.exists():
            assert target.read_bytes() == raw
        else:
            target.write_bytes(raw)
        rows.append({'baseline_commit': commit, 'path': path, 'blob_id': blob,
            'source': str(target.relative_to(output)), 'sha256': sha(target), 'review_status': 'not_evaluated'})
    write(output / 'source-blobs.json', {'source_bytes': total, 'files': rows})
    shutil.copyfile(Path(__file__), output / 'archive.py')
    (output / 'README.md').write_text('# 有界职责链：开发比较\n\n'
        'before-business-calls 保留只追返回表达式的版本，latest 保留赋值／独立显式调用扩展后的版本。\n'
        '每轮17个相同冻结输入、两次未审片段跟进，与干净6e08091比较，权限为空。\n'
        '第一轮索引早于缺失成员诊断补充，仅作阶段结果；最终索引从冻结开发实现重建。\n'
        '完整准确 Git blob 仅供复核，来源关系不等于职责成立、测试覆盖或运行派发。\n'
        '未读独立标签，不计算正确性指标；不替代新干净提交或发布验收。\n'
        '失败专项检查与修正后的结果并存于 logs；不修改既有预测或批准。\n')
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return consume(output)


def consume(output):
    count = inventory(output)
    changes = {}
    for name in ('before-business-calls', 'latest'):
        base = output / name
        inventory(base)
        summary = json.loads((base / 'summary.json').read_bytes())
        assert summary['status'] == 'dirty_control_development_not_acceptance'
        assert len(summary['cases']) == 17 and len(summary['continuation_cycles']) == 2
        assert not any(summary[k] for k in ('labels_consumed', 'quality_metrics_calculated',
            'runtime_executed', 'held_out_claim', 'automatic_mutation_authorized'))
        for path, digest in summary['product_source_sha256'].items():
            assert sha(base / 'source-snapshot' / path) == digest
        for row in summary['cases']:
            source = base / 'workspace/inputs' / row['case_id']
            report = json.loads((source / 'source.json').read_bytes())
            assert sha(source / 'source.json') == row['report_sha256']
            assert sha(source / 'input.yaml') == row['input_sha256']
            assert not any(report[k] for k in ('allowed_files', 'allowed_test_files',
                                             'required_tests', 'automatic_mutation_authorized'))
            assert row['permissions_empty'] and row['initial_budget_unchanged']
        for check in summary['index_checks']:
            assert check['relation_bytes'] <= 33554432
            for records in check['duty_examples'].values():
                for record in records:
                    assert record['semantic_resolution'] == 'not_evaluated'
                    if record['kind'] == 'build_test_source_candidate':
                        assert record['configuration_status'] == record['test_coverage_status'] == 'not_evaluated'
        changes[name] = [r['case_id'] for r in summary['cases'] if r['paths_added'] or r['paths_removed']]
    for row in json.loads((output / 'source-blobs.json').read_bytes())['files']:
        raw = (output / row['source']).read_bytes()
        assert sha(output / row['source']) == row['sha256'] and row['review_status'] == 'not_evaluated'
        assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == row['blob_id']
    return {'files': count, 'changed_context_cases': changes, 'quality_metrics_calculated': False, 'release_ready': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('archive', 'consume'))
    parser.add_argument('--path', type=Path, required=True)
    parser.add_argument('--source', type=Path)
    args = parser.parse_args()
    print(json.dumps(archive(args.source, args.path) if args.mode == 'archive' else consume(args.path)))
