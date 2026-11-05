"""Archive/reconsume development member-navigation probes, never acceptance."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2)+'\n')


def archive(source, target):
    target.mkdir(parents=True, exist_ok=False)
    for name, destination in (('probe17-v4','latest'), ('probe17-v3','rejected-broad-member')):
        shutil.copytree(source/name, target/destination)
    history=target/'history'; history.mkdir()
    for filename in ('summary.json',):
        shutil.copyfile(source/'probe17-v2'/filename, history/('probe17-v2-'+filename))
    for path in sorted(source.glob('*-source-v1.py')):
        shutil.copyfile(path, history/path.name)
    for path in sorted(source.glob('*-v1.py')):
        if not (history/path.name).exists():
            shutil.copyfile(path, history/path.name)
    logs=target/'logs'; logs.mkdir()
    for path in sorted(source.glob('*.log')):
        shutil.copyfile(path, logs/path.name)
    indices=target/'index-metadata';indices.mkdir()
    counts=[]
    for name in ('index41','index31-v2','index41-v2','index31-v4','index41-v4'):
        index=source/name
        shutil.copyfile(index/'summary.json', indices/(name+'.summary.json'))
        records=[json.loads(line) for line in (index/'relations.jsonl').read_text().splitlines()]
        selected=[r for r in records if r['kind'] in ('java_guard_field_reference','http_member_delegation')]
        counts.append({'index':name,'relation_bytes':(index/'relations.jsonl').stat().st_size,
            'relation_sha256':sha(index/'relations.jsonl'),
            'records_by_kind':dict(Counter(r['kind'] for r in selected)),
            'with_targets_by_kind':dict(Counter(r['kind'] for r in selected if r['targets'])),
            'navigation_counts_not_correctness':True})
    write(target/'index-counts.json', counts)
    shutil.copyfile(Path(__file__),target/'archive-operator.py')
    shutil.copyfile(ROOT/'tests/test_java_member_navigation.py',target/'test-source.py')
    (target/'README.md').write_text(
        '# 显式 Java 成员导航：开发态对照\n\n'
        '本包不是干净提交验收、独立标签、质量指标、Doris 运行或发布批准。\n'
        '`latest/` 保存同输入 v4；`rejected-broad-member/` 保存泛词引入成员线索的 v3；\n'
        '`history/` 保留 v2 摘要与初版构建源码。v2 全报告未重复收录。\n'
        '两个完整 probe 各自 inventory 校验原始字节；外层 inventory 校验全部归档。\n'
        '准确 3.1/4.1 索引只收录摘要、绑定与计数，不含大体积索引数据。\n'
        '复核源码和报告不依赖临时目录存活；重新执行仍需准备准确源码并重建索引。\n\n'
        '复核入口（仓库根）：\n\n'
        '```sh\n.venv/bin/python -B -m evaluation.operators.archive_v018_member_navigation '
        'consume --path evaluation/evidence/0.18.0/member-navigation-development-v1\n```\n')
    write(target/'inventory.json', {'status':'development_only_not_acceptance','files':[
        {'path':str(p.relative_to(target)),'size_bytes':p.stat().st_size,'sha256':sha(p)}
        for p in sorted(target.rglob('*')) if p.is_file()]})
    return consume(target)


def inventory(path):
    document=json.loads((path/'inventory.json').read_bytes())
    files=list(path.rglob('*'))
    assert not any(p.is_symlink() for p in files)
    actual={str(p.relative_to(path)) for p in files if p.is_file() and p!=path/'inventory.json'}
    assert actual=={r['path'] for r in document['files']} and len(actual)==len(document['files'])
    for item in document['files']:
        member=path/item['path']
        assert member.resolve().is_relative_to(path.resolve())
        assert member.stat().st_size==item['size_bytes'] and sha(member)==item['sha256']
    return len(actual)


def consume(path):
    count=inventory(path)
    changes={}
    for name in ('latest','rejected-broad-member'):
        base=path/name;inventory(base)
        summary=json.loads((base/'summary.json').read_bytes())
        assert summary['status']=='dirty_control_development_probe_not_formal_acceptance'
        assert summary['source_worktrees_unchanged'] and len(summary['cases'])==17
        assert len({c['case_id'] for c in summary['cases']})==17
        assert not any(summary[k] for k in ('labels_consumed','quality_metrics_calculated',
            'runtime_executed','held_out_claim','automatic_mutation_authorized'))
        for source, digest in summary['product_source_sha256'].items():
            assert sha(base/'source-snapshot'/source)==digest
        for case in summary['cases']:
            cid=case['case_id'];report=base/'reports'/(cid+'.json')
            contract=base/'workspace/runs'/cid/'repair-cycle-input.json'
            assert sha(report)==case['new_report_sha256'] and sha(contract)==case['new_contract_sha256']
            assert sha(base/'workspace/inputs'/cid/'input.yaml')==case['input_sha256']
            value=json.loads(report.read_bytes())
            assert not any(value[k] for k in ('allowed_files','allowed_test_files','required_tests','automatic_mutation_authorized'))
            assert all(not f['editable'] for f in value['files'])
            assert case['initial_budget_unchanged'] and case['permissions_empty']
            assert len(value['budget']['hypothesis_schedule']['query_proposals'])<=8
        changes[name]=[c['case_id'] for c in summary['cases'] if c['paths_added'] or c['paths_removed']]
    return {'status':'development_bytes_reconsumed','files':count,'changed_context_cases':changes,
            'quality_acceptance':False,'formal_clean_replay':False,'release_ready':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command', required=True)
    create=sub.add_parser('archive');create.add_argument('--source',type=Path,required=True)
    create.add_argument('--output',type=Path,required=True)
    check=sub.add_parser('consume');check.add_argument('--path',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(archive(args.source,args.output) if args.command=='archive' else consume(args.path)))
