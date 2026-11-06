"""Preserve source-only development probes and their failed preparations."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from evaluation.operators.archive_v018_member_navigation import inventory


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def archive(source,target):
    target.mkdir(parents=True,exist_ok=False)
    for old,new in (('probe17-v1','before-final-audit'),('probe17-v2','latest')):
        shutil.copytree(source/old,target/new)
    for path in sorted(source.glob('*.log')):
        destination=target/'logs'/path.name;destination.parent.mkdir(exist_ok=True)
        shutil.copyfile(path,destination)
    for name in ('index31','index41'):
        shutil.copyfile(source/name/'summary.json',target/'logs'/(name+'-unbound-debug-summary.json'))
    document=json.loads((target/'latest/summary.json').read_bytes())
    sources=[];total=0
    for check in document['index_checks']:
        commit=check['baseline_commit'];repo=document['index_bindings'][commit]['repo_dir']
        refs={(r['path'],r['blob_id']) for r in check['protocol_examples']}
        refs.update((t['path'],t['blob_id']) for r in check['protocol_examples'] for t in r['targets'])
        for example in check['build_examples']:
            for chain in example['chains']:
                for edge in chain['edges']:
                    refs.update((edge[side+'_path'],edge[side+'_blob_id']) for side in ('source','target'))
        for path,blob in sorted(refs):
            tree=subprocess.check_output(['git','-C',repo,'ls-tree','-z',commit,'--',path]).split(b'\0')[0]
            assert tree.split(b'\t')[0].split()[-1].decode()==blob
            size=int(subprocess.check_output(['git','-C',repo,'cat-file','-s',blob]))
            assert size<=1048576 and total+size<=8388608
            raw=subprocess.check_output(['git','-C',repo,'cat-file','blob',blob]);total+=len(raw)
            assert len(raw)==size and hashlib.sha1(b'blob '+str(size).encode()+b'\0'+raw).hexdigest()==blob
            destination=target/'navigation-sources'/commit/(blob+'.txt')
            destination.parent.mkdir(parents=True,exist_ok=True)
            if destination.exists():assert destination.read_bytes()==raw
            else:destination.write_bytes(raw)
            sources.append({'baseline_commit':commit,'path':path,'blob_id':blob,
                'archive_path':str(destination.relative_to(target)),'sha256':sha(destination),
                'responsibility_review':'not_evaluated'})
    write(target/'navigation-sources.json',{'source_bytes':total,'files':sources,
        'selection':'lexical_probe_examples_not_issue_responsibility_labels'})
    shutil.copyfile(Path(__file__),target/'archive-operator.py')
    (target/'README.md').write_text(
        '# 协议、构建与片段后续问题：开发态对照\n\n'
        '本包不是干净提交验收、质量指标、独立标签、Doris 运行或发布批准。\n'
        '`latest/` 保留最终开发实现指纹和十七个同输入报告；`before-final-audit/` 保留审查前结果。\n'
        '两版相对 clean-570fb18 的展示路径集合均不变，编辑及 required-tests 权限为空。\n'
        '每版两次真实源码片段循环只形成 inconclusive 调用方解释和已显式选择的后续问题，\n'
        '没有自动执行后续读取，没有自动排除假设或认可职责。\n'
        '协议/构建示例及其完整 Git blob 单独保存；链接计数不是职责正确率或测试覆盖率。\n'
        '4.1 字面构建链示例为零，变量、include-root 和动态派发缺口继续保留。\n'
        '`logs/` 保留旧临时 checkout 缺 Git 元数据导致的 unbound 结果、\n'
        '首次夹具误放忽略目录的失败，以及修正后的测试与门禁输出。旧基线没有被修写。\n\n'
        '便携复核（不跟随报告里的本机路径）：\n\n'
        '```sh\n.venv/bin/python -B -m evaluation.operators.archive_v018_dependency_navigation '
        'consume --path evaluation/evidence/0.18.0/dependency-continuation-development-v1\n```\n')
    write(target/'inventory.json',{'status':'development_not_acceptance','files':[
        {'path':str(p.relative_to(target)),'size_bytes':p.stat().st_size,'sha256':sha(p)}
        for p in sorted(target.rglob('*')) if p.is_file()]})
    return consume(target)


def consume(target):
    count=inventory(target)
    for name in ('before-final-audit','latest'):
        inventory(target/name)
        summary=json.loads((target/name/'summary.json').read_bytes())
        assert summary['status']=='dirty_control_development_not_acceptance'
        assert len(summary['cases'])==17 and len(summary['continuation_cycles'])==2
        assert summary['source_worktrees_unchanged']
        assert not any(summary[k] for k in ('labels_consumed','quality_metrics_calculated',
            'runtime_executed','held_out_claim','automatic_mutation_authorized'))
        for path,digest in summary['product_source_sha256'].items():
            assert sha(target/name/'source-snapshot'/path)==digest
        for row in summary['cases']:
            base=target/name/'workspace/inputs'/row['case_id']
            assert sha(base/'input.yaml')==row['input_sha256'] and sha(base/'source.json')==row['report_sha256']
            contract=target/name/'workspace/runs'/row['case_id']/'repair-cycle-input.json'
            assert sha(contract)==row['contract_sha256']
            report=json.loads((base/'source.json').read_bytes())
            assert report['input_sha256']==row['contract_sha256'] and report['baseline_commit']==row['baseline_commit']
            assert not any(report[k] for k in ('allowed_files','allowed_test_files','required_tests','automatic_mutation_authorized'))
            assert row['permissions_empty'] and row['initial_budget_unchanged']
            assert not row['paths_added'] and not row['paths_removed']
        for cycle in summary['continuation_cycles']:
            assert cycle['source_unchanged'] and not cycle['automatic_execution'] and not cycle['independent_review']
            selected=target/name/'workspace/inputs'/cycle['case_id']/'investigation-proposals'/cycle['continuation_id']
            question=json.loads((selected/'proposal.json').read_bytes())
            assert question['question_kind']=='evidence_driven_relation_countercheck'
            assert question['id']==cycle['continuation_id']
            payload={k:v for k,v in question.items() if k!='id'}
            assert hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()==question['id']
            assert question['discriminating_evidence']['fragment_report_sha256']==cycle['fragment_sha256']
            assert question['continuation_binding']['action_parent_sha256']==cycle['assessment_sha256']
    sources=json.loads((target/'navigation-sources.json').read_bytes())
    for row in sources['files']:
        blob=target/row['archive_path'];assert sha(blob)==row['sha256']
        raw=blob.read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['blob_id']
    return {'status':'development_evidence_reconsumed','files':count,'attempts':17,
        'formal_clean_replay':False,'quality_metrics_calculated':False,'release_ready':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('archive','consume'))
    parser.add_argument('--path',type=Path,required=True)
    parser.add_argument('--source',type=Path)
    args=parser.parse_args()
    result=archive(args.source,args.path) if args.mode=='archive' else consume(args.path)
    print(json.dumps(result,ensure_ascii=False,indent=2))
