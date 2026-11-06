"""Archive real source-query diagnostics separately from issue quality acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from evaluation.operators.archive_v018_member_navigation import inventory


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def archive(source,output,test_log=None):
    test_log=test_log or source/'full-tests.log'
    text=test_log.read_text()
    match=re.search(r'^Ran (\d+) tests in [\d.]+s$',text,re.M)
    assert match and int(match[1])>=796 and re.search(r'^OK$',text,re.M)
    output.mkdir(parents=True,exist_ok=False)
    shutil.copytree(source/'probe17-v1',output/'probe')
    logs=output/'logs';logs.mkdir()
    for path in source.glob('*.log'):shutil.copyfile(path,logs/path.name)
    if test_log.parent!=source:shutil.copyfile(test_log,logs/'final-full-tests.log')
    shutil.copyfile(Path(__file__),output/'archive.py')
    (output/'README.md').write_text('# 路由守卫与明确测试文件：开发态源码诊断\n\n'
        '本包以相同冻结输入重跑17例，另对3.1/4.1的路由守卫和已有测试注册做确定性源码查询。\n'
        '诊断查询由新索引元数据选取，不是独立held-out或新增真实issue评估；不得加到十二例门槛。\n'
        '一个明确文件匹配源码模式，不扩大64文件glob枚举，也不证明它未被排除或实际参与构建。\n'
        'gtest注册、过滤器候选、测试断言、当前部署及编辑授权分开；后三者未批准或执行。\n'
        '独立标签不进入本探针；质量指标未计算，0.18.0仍未就绪。\n'
        '完整Git blob、实现指纹、输入与报告、未审行动、原始日志保留；复核不追随临时路径。\n')
    (output/'inventory.json').write_text(json.dumps({'files':[{'path':str(p.relative_to(output)),
        'size_bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]},indent=2)+'\n')
    return consume(output)


def consume(output):
    count=inventory(output)
    base=output/'probe';inventory(base);inventory(base/'investigation')
    summary=json.loads((base/'summary.json').read_bytes())
    assert summary['status']=='dirty_control_development_not_acceptance'
    assert not any(summary[k] for k in ('labels_consumed','quality_metrics_calculated','runtime_executed',
        'automatic_mutation_authorized','held_out_claim','release_ready'))
    investigations=json.loads((base/'investigation/summary.json').read_bytes())
    assert len(investigations['cases'])==17 and len(investigations['continuation_cycles'])==2
    for path,digest in summary['product_source_sha256'].items():
        assert sha(base/'investigation/source-snapshot'/path)==digest
    for row in investigations['cases']:
        inputs=base/'investigation/workspace/inputs'/row['case_id']
        assert sha(inputs/'source.json')==row['report_sha256'] and sha(inputs/'input.yaml')==row['input_sha256']
        report=json.loads((inputs/'source.json').read_bytes())
        assert not any(report[k] for k in ('allowed_files','allowed_test_files','required_tests','automatic_mutation_authorized'))
        assert row['initial_budget_unchanged'] and row['permissions_empty']
    for baseline in summary['baselines']:
        assert baseline['relation_bytes']<=33554432
        for example in baseline['route_examples']:
            assert not example['runtime_branch_evaluated']
            for edge in example['edges']:
                assert edge['kind']=='http_guard_field_reference' and edge['configuration_status']=='not_evaluated'
                assert not edge['root_cause_confirmed']
            for axes in example['comparison_axes']:
                assert axes['group_basis']=='exact_relation_endpoints_not_directory'
                assert not axes['automatic_selection'] and not axes['independent_review']
        for example in baseline['explicit_file_examples']:
            assert example['actual_execution_and_assertion_coverage']=='not_evaluated'
            for record in example['memberships']:
                assert record['membership_basis']=='single_explicit_file_not_glob_enumeration'
                assert record['configuration_status']==record['test_coverage_status']=='not_evaluated'
                assert all(t['path']==example['explicit_file'] for t in record['targets'])
                assert len(record['registration_anchors'])<=8
                assert all(a['status']=='lexical_registration_not_runtime_or_assertion_coverage'
                           for a in record['registration_anchors'])
    for source in summary['sources']:
        raw=(base/source['source']).read_bytes()
        assert not source['independent_review'] and sha(base/source['source'])==source['sha256']
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==source['blob_id']
    return {'files':count,'cases':17,'route_queries':sum(len(b['route_examples']) for b in summary['baselines']),
        'explicit_file_queries':sum(len(b['explicit_file_examples']) for b in summary['baselines']),
        'quality_metrics_calculated':False,'release_ready':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('archive','consume'))
    parser.add_argument('--source',type=Path);parser.add_argument('--path',type=Path,required=True)
    parser.add_argument('--test-log',type=Path)
    args=parser.parse_args();print(json.dumps(archive(args.source,args.path,args.test_log) if args.mode=='archive' else consume(args.path)))
