"""Archive bounded RPC/build provenance probes; no quality or execution claim."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from evaluation.operators.archive_v018_member_navigation import inventory


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def archive(source,target):
    target.mkdir(parents=True,exist_ok=False)
    for old,new in (('probe17-v1','before-query-continuation'),('probe17-v2','latest')):
        shutil.copytree(source/old,target/new)
    logs=target/'logs';logs.mkdir()
    for path in sorted(source.glob('*.log')):shutil.copyfile(path,logs/path.name)
    metadata=target/'index-metadata';metadata.mkdir()
    for path in sorted(source.glob('index*-v*')):
        if path.is_dir() and (path/'summary.json').is_file():
            shutil.copyfile(path/'summary.json',metadata/(path.name+'.json'))
    summary=json.loads((target/'latest/summary.json').read_bytes())
    refs=set()
    for check in summary['index_checks']:
        commit=check['baseline_commit']
        for key in ('build_examples','rpc_implementation_examples'):
            for example in check[key]:
                for chain in example['chains']:
                    for edge in chain['edges']:
                        refs.update((commit,edge[side+'_path'],edge[side+'_blob_id']) for side in ('source','target'))
    rows=[];total=0
    for commit,path,blob in sorted(refs):
        repo=summary['index_bindings'][commit]['repo_dir']
        tree=subprocess.check_output(['git','-C',repo,'ls-tree','-z',commit,'--',path]).split(b'\0')[0]
        assert tree.split(b'\t')[0].split()[-1].decode()==blob
        size=int(subprocess.check_output(['git','-C',repo,'cat-file','-s',blob]))
        assert size<=1048576 and total+size<=8388608
        raw=subprocess.check_output(['git','-C',repo,'cat-file','blob',blob]);total+=len(raw)
        assert len(raw)==size and hashlib.sha1(b'blob '+str(size).encode()+b'\0'+raw).hexdigest()==blob
        output=target/'navigation-sources'/commit/(blob+'.txt');output.parent.mkdir(parents=True,exist_ok=True)
        if output.exists():assert output.read_bytes()==raw
        else:output.write_bytes(raw)
        rows.append({'baseline_commit':commit,'path':path,'blob_id':blob,
            'archive_path':str(output.relative_to(target)),'sha256':sha(output),'review_status':'not_evaluated'})
    write(target/'navigation-sources.json',{'source_bytes':total,'files':rows,
        'selection':'static_navigation_examples_not_independent_issue_labels'})
    shutil.copyfile(Path(__file__),target/'archive-operator.py')
    (target/'README.md').write_text(
        '# RPC 实现与构建来源：开发态检查\n\n'
        '本包不是干净提交验收、独立质量、实际 CMake 配置、测试覆盖、Doris 运行或发布批准。\n'
        '`before-query-continuation/` 保留首轮，`latest/` 保留后续精确锚点继续查询后的同输入结果。\n'
        '每轮十七例、两次真实源码片段跟进，空权限；本轮与 clean-570fb18 的路径变化单独记录，不自动判为改善。\n'
        'RPC 示例为显式 generic-service / override / 方法正文的词法签名链，不是运行时派发。\n'
        '构建示例保留变量定义、glob 候选、条件与排除，不表示当前平台实际编译或测试这些文件。\n'
        '完整导航示例 Git blob 独立保存；不向预测注入职责标签、旧补丁或人工路径提示。\n'
        '`logs/` 保留开发过程模块放置及 schema 未同步的失败、修正后检查；没有删除旧报告。\n\n'
        '便携复核（只读归档，不跟随报告中的本机临时路径）：\n\n'
        '```sh\n.venv/bin/python -B -m evaluation.operators.archive_v018_rpc_build_provenance '
        'consume --path evaluation/evidence/0.18.0/rpc-build-provenance-development-v1\n```\n')
    write(target/'inventory.json',{'status':'development_not_acceptance','files':[
        {'path':str(path.relative_to(target)),'size_bytes':path.stat().st_size,'sha256':sha(path)}
        for path in sorted(target.rglob('*')) if path.is_file()]})
    return consume(target)


def consume(target):
    count=inventory(target);changes={}
    for name in ('before-query-continuation','latest'):
        base=target/name;inventory(base);summary=json.loads((base/'summary.json').read_bytes())
        assert summary['status']=='dirty_control_development_not_acceptance' and len(summary['cases'])==17
        assert summary['source_worktrees_unchanged'] and len(summary['continuation_cycles'])==2
        assert not any(summary[k] for k in ('labels_consumed','quality_metrics_calculated','runtime_executed',
                                          'held_out_claim','automatic_mutation_authorized'))
        for path,digest in summary['product_source_sha256'].items():assert sha(base/'source-snapshot'/path)==digest
        for row in summary['cases']:
            inputs=base/'workspace/inputs'/row['case_id'];report=json.loads((inputs/'source.json').read_bytes())
            assert sha(inputs/'source.json')==row['report_sha256'] and sha(inputs/'input.yaml')==row['input_sha256']
            contract=base/'workspace/runs'/row['case_id']/'repair-cycle-input.json'
            assert sha(contract)==row['contract_sha256'] and report['input_sha256']==row['contract_sha256']
            assert report['baseline_commit']==row['baseline_commit']
            assert row['permissions_empty'] and row['initial_budget_unchanged']
            assert not any(report[k] for k in ('allowed_files','allowed_test_files','required_tests','automatic_mutation_authorized'))
            assert all(not f['editable'] for f in report['files'])
            expansion=report['relation_binding'].get('navigation_expansion')
            if expansion:
                assert expansion['additional_depth']==1 and 0<=expansion['added_records']<=32
                assert expansion['record_limit']==32 and not expansion['automatic_selection']
        for check in summary['index_checks']:
            assert check['relation_bytes']<=33554432
            assert check['build_examples'] and check['rpc_implementation_examples']
            for key in ('build_examples','rpc_implementation_examples'):
                for example in check[key]:
                    for chain in example['chains']:
                        assert len(chain['edges'])==2 and not chain['root_cause_confirmed'] and not chain['automatic_selection']
                        for edge in chain['edges']:
                            assert edge['basis']=='explicit_index_navigation_not_semantic_ownership'
                            if edge['kind'].startswith('build_'):
                                assert edge['configuration_status']=='not_evaluated'
        for cycle in summary['continuation_cycles']:
            assert cycle['source_unchanged'] and not cycle['automatic_execution'] and not cycle['independent_review']
        changes[name]=[row['case_id'] for row in summary['cases'] if row['paths_added'] or row['paths_removed']]
    source_manifest=json.loads((target/'navigation-sources.json').read_bytes())
    for row in source_manifest['files']:
        source=target/row['archive_path'];raw=source.read_bytes()
        assert sha(source)==row['sha256']
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['blob_id']
        assert row['review_status']=='not_evaluated'
    return {'status':'development_evidence_reconsumed','files':count,'changed_context_cases':changes,
            'formal_clean_replay':False,'quality_metrics_calculated':False,'release_ready':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('archive','consume'));parser.add_argument('--path',type=Path,required=True)
    parser.add_argument('--source',type=Path);args=parser.parse_args()
    print(json.dumps(archive(args.source,args.path) if args.mode=='archive' else consume(args.path),ensure_ascii=False,indent=2))
