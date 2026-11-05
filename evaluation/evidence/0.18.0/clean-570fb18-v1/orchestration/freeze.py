"""Freeze completed clean-control source replays without approving quality."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(root,*args):
    return subprocess.check_output(['git','--no-replace-objects','-C',str(root),*args]).decode().strip()


def prepare_review(root, target):
    """Rank-blind changed-context supplement; never manufacture role labels."""
    target.mkdir(parents=True,exist_ok=False)
    control=root/'control'
    comparison_path=root/'investigation/evidence/comparison.json'
    comparison=json.loads(comparison_path.read_bytes())
    work_path=root/'quality/review-work.json';work=json.loads(work_path.read_bytes())
    changed={c['case_id'] for c in comparison['cases']
             if c['added_display_paths'] or c['removed_display_paths']}
    sources=target/'sources';sources.mkdir()
    inputs=target/'inputs';inputs.mkdir()
    cases=[]
    form=['# 新干净提交：只读上下文补充复核（待实际本人确认）','',
          '这是分析者准备的辅助材料，不是独立结论。按路径排序，不显示预测分数/排名。',
          '不重用旧批准，不把表头姓名或代填工作视为本人签署；未知可填证据不足。',
          '本次补充不能修复旧契约 unavailable，也不单独满足十二例/六领域门槛。','',
          '实际审查者：____；是否参与相应定位/规则修改：____；形成结论前是否看过排名：____','']
    for case in work['cases']:
        cid=case['case_id']
        if cid not in changed:continue
        contract_path=root/'investigation/evidence'/(cid+'.contract.json')
        contract=json.loads(contract_path.read_bytes());repo=Path(contract['repository']['path'])
        baseline=contract['repository']['base_sha']
        assert git(repo,'rev-parse','HEAD')==baseline and not git(repo,'status','--porcelain')
        raw=Path(contract['evidence'][0]['path'])
        assert sha(raw)==contract['evidence'][0]['sha256']
        shutil.copyfile(raw,inputs/(cid+'.yaml'))
        rows=[]
        form.extend([f'## {cid}','',f'准确源码基线：`{baseline}`；原始对照状态：{case["baseline_outcome"]}。',
                     '', '逐项确认职责证据／必要 companion／只读相关／无关／证据不足，并给出源码理由。','',
                     '| 路径 | 角色/相关性 | 理由 |','| --- | --- | --- |'])
        for entry in sorted(case['two_arm_context'],key=lambda r:r['path']):
            blob=git(repo,'rev-parse',baseline+':'+entry['path']);assert blob==entry['blob_id']
            raw_source=subprocess.check_output(['git','--no-replace-objects','-C',str(repo),'cat-file','blob',blob])
            assert hashlib.sha1(b'blob '+str(len(raw_source)).encode()+b'\0'+raw_source).hexdigest()==blob
            path=sources/(blob+'.source')
            if path.exists():assert path.read_bytes()==raw_source
            else:path.write_bytes(raw_source)
            rows.append({'path':entry['path'],'blob_id':blob,'source':str(path.relative_to(target)),
                         'source_sha256':sha(path),'classification':None})
            form.append(f'| `{entry["path"]}` | 待填写 | 待填写 |')
        cases.append({'case_id':cid,'baseline_commit':baseline,'input_sha256':sha(inputs/(cid+'.yaml')),
            'baseline_outcome':case['baseline_outcome'],'context':rows,'human_approval':None})
        form.extend(['','必要职责替代组（可在候选之外）：____',
                     '必要 companion（无则明确无；不代表可修改）：____',
                     '结论：支持／驳回／证据不足／基线不适用：____',
                     '本人确认范围及原文日期：____',''])
    assert len(cases)==len(changed)
    data={'format':'pending_changed_context_review/v1','control_commit':comparison['control_commit'],
          'comparison_sha256':sha(comparison_path),'review_work_sha256':sha(work_path),
          'classification_order':'path_sorted_not_prediction_rank','cases':cases,
          'structured_labels_approved':False,'quality_metrics_calculated':False,
          'automatic_mutation_authorized':False,'release_ready':False}
    (target/'source-review.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    (target/'review-form.md').write_text('\n'.join(form))
    (target/'README.md').write_text('# 当前上下文补充\n\n'
        '请由真实独立审查者填写 review-form.md。填写后归档新原文，不追改初始 inventory。\n'
        'source-review.json 绑定准确源码完整 blob 与冻结输入；没有预选标签。\n'
        '只覆盖当前相对 e1687df 展示路径变化的案例。其他待审职责/领域仍以既有表为准，\n'
        '六例 pending-v2 payload 的实际本人确认依然待完成，不要求重复或自动转移批准。\n'
        '这是补充材料，不能直接作为正式标签或 Manifest 编辑许可。\n')
    (target/'inventory.json').write_text(json.dumps({'files':[{'path':str(p.relative_to(target)),
        'size_bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(target.rglob('*')) if p.is_file()]},indent=2)+'\n')
    return {'review_cases':len(cases),'approved_labels':0}


def freeze(root, output):
    control=root/'control';commit=git(control,'rev-parse','HEAD')
    assert not git(control,'status','--porcelain','--untracked-files=all')
    for phase in ('investigation','recovery','non-regression','quality'):
        receipt=json.loads((root/(phase+'-orchestration.json')).read_bytes())
        assert receipt['control_commit']==commit and receipt['control_worktree_clean']
        assert all(r['returncode']==0 for r in receipt['entries'])
    quality=json.loads((root/'quality/quality.json').read_bytes())
    assert quality['status']=='blocked' and quality['structured_labels_verified']==0
    assert not quality['quality_metrics_calculated'] and quality['original_metrics'] is None
    tests=(root/'engineering-tests.log').read_text()
    count=re.search(r'^Ran (\d+) tests in [0-9.]+s$',tests,re.M)
    assert count and re.search(r'^OK$',tests,re.M)
    output.mkdir(parents=True,exist_ok=False)
    for phase in ('investigation','recovery','non-regression'):
        shutil.copytree(root/phase/'evidence',output/phase)
    shutil.copytree(root/'investigation/workspace',output/'investigation/workspace')
    shutil.copytree(root/'non-regression/nine-case-workspace',output/'nine-case-workspace',
                    ignore=shutil.ignore_patterns('repo-index'))
    index=output/'nine-case-workspace/repo-index';index.mkdir()
    shutil.copyfile(root/'non-regression/nine-case-workspace/repo-index/summary.json',index/'summary.json')
    shutil.copytree(root/'quality',output/'quality')
    shutil.copytree(root/'recovery/drift-workspace',output/'recovery/drift-workspace')
    for name in ('drift.py','drift-original-input.txt','controlled-drift.json'):
        shutil.copyfile(root/'recovery'/name,output/'recovery'/name)
    review=output/'review';review.mkdir()
    shutil.copyfile(root/'quality/review-consumption.json',review/'consumption.json')
    orchestration=output/'orchestration';orchestration.mkdir()
    for path in sorted(root.glob('*-orchestration.json')):
        shutil.copyfile(path,orchestration/path.name)
    for phase in ('investigation','recovery','non-regression','quality'):
        for path in sorted((root/phase).glob('*.log')):
            shutil.copyfile(path,orchestration/(phase+'-'+path.name))
    shutil.copyfile(Path(__file__),orchestration/'freeze.py')
    shutil.copyfile(control/'evaluation/operators/replay_v018_clean_members.py',orchestration/'replay-adapter.py')
    engineering=output/'engineering';engineering.mkdir()
    for name,target in (('engineering-tests.log','full-test.log'),('engineering-gates.log','gates.log')):
        shutil.copyfile(root/name,engineering/target)
    previous=control/'evaluation/evidence/0.18.0/clean-e1687df-v1/reconsume.py'
    text=previous.read_text()
    replacements=[('e1687df6831ae62c56c1058acbdd302693182251',commit),
                  ('cea00d731769497beb62074000bffdd2da279ecb','e1687df6831ae62c56c1058acbdd302693182251'),
                  ('clean-cea00d7-v1','clean-e1687df-v1'),('Ran 718 tests',f'Ran {count[1]} tests')]
    for old,new in replacements:
        assert old in text;text=text.replace(old,new)
    (output/'reconsume.py').write_text(text)
    acceptance={'control_commit':commit,'control_worktree_clean':True,'test_count':int(count[1]),
        'quality_acceptance':'blocked_pending_human_labels_and_coverage','structured_labels_verified':0,
        'quality_metrics_calculated':False,'runtime_executed':False,'held_out_claim':False,
        'release_ready':False,'automatic_mutation_authorized':False,
        'reconsume_adapter_source_sha256':sha(previous),'reconsume_literal_replacements':replacements}
    (output/'acceptance.json').write_text(json.dumps(acceptance,indent=2)+'\n')
    (output/'README.md').write_text(
        '# 干净提交：显式成员导航回放\n\n'
        f'准确控制提交 `{commit}`；执行前后隔离 checkout 干净。\n'
        '17 例同输入调查、4 次未审行动循环、两次真实源码恢复（一次主动中断）、\n'
        '受控输入漂移拒收、九案例 repository replay 与三分支六项选择非回退分别归档。\n'
        f'本地 {count[1]} 项测试通过；不是多 Python CI 或 Doris 运行声明。\n'
        '新增关系、上下文变化不等于正确职责；实际标签仍缺，质量消费 blocked。\n'
        '既有 11 例独立回应及零结构化批准不因重跑增加。\n'
        '恢复含人工源码提示和自有死子进程锁的留痕人工处理，不宣称自动清锁或自主发现。\n'
        '历史 Cloud blocker accuracy 8/9 保留；未运行编译、部署、SQL、服务或 Doris 提交。\n\n'
        'inventory.json 绑定全部归档字节；内层 inventory 保留原较窄范围。\n'
        '不重复归档大体积索引；准确基线、索引摘要/数据哈希与编排脚本保留，重跑需重建索引。\n'
        '检查入口：仓库根执行 `.venv/bin/python -B '+str(output/'reconsume.py')+'`。\n'
        '仅按归档字节复核，不追随原临时路径；需要已提交 clean-e1687df-v1 作为比较依据。\n'
        '本版保持 development，不授予编辑、发布或替代独立人审。\n')
    inventory={'control_commit':commit,'files':[{'path':str(p.relative_to(output)),
        'size_bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]}
    (output/'inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
    assert not git(control,'status','--porcelain','--untracked-files=all')
    return acceptance


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--review-output',type=Path)
    args=parser.parse_args();result=freeze(args.root,args.output)
    if args.review_output:result['pending_review']=prepare_review(args.root,args.review_output)
    print(json.dumps(result))
