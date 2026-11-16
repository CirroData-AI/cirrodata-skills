"""Finalize repository documentation after archived S4 decision, without product changes."""
from pathlib import Path
import datetime,json,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
d=json.loads((HERE/'decision.json').read_text())
nr=d['repository_nonregression']['status']
report=f'''# 0.18.0 工程演进最终验收（S4）

日期：2026-11-16。结论：**可作内部实验性只读调查构建；证据不足，不发布正式版或rc1。** 本里程碑S0–S4收束，3/3个行为候选已用完，不再自动追加优化。

准确实现：`607efc2ecb09b4bd8073aac07a96b0e6995dd2fb`，tree `{d['candidate_tree']}`。S4未改产品行为。VERSION保持0.17.0；本地wheel是准确快照的内部验证产物，不能作为公开稳定版0.17.0分发。原4b13e25质量失败及旧两候选失败均保留。

## 验收结果

| 项目 | 结果与边界 |
| --- | --- |
| 工程进展 | 固定20例保留；原九例6/9，新增#51062，旧五例保留；相对0d6317b的0/9和4b13e25的5/9均有改进 |
| 无关上下文 | 43个已知无关、3个未知，共96个；上界46/96=0.4792，低于47/95=0.4947。精确值仍待独立分类 |
| 首轮成本 | 原九例读取2327196字节，旧4b13e25为2250246字节；预算不变，首轮与后续片段分列，未将读到大文件追记为首轮命中 |
| 单元与打包 | S3准确提交1100项通过；S4 make release-package再执行1100项通过（344.026秒），wheel、manifest、archive校验和安装smoke完成 |
| 恢复与绑定 | 两条真实源码链重启/受控中断恢复通过；缓存重复请求零新增源码读取；输入漂移拒绝，历史不变 |
| 下游非回退 | 九案例仓库回放及3.1/4.0/4.1六个FE/BE选择对照：{nr}。历史Cloud阻断8/9保留；静态比较不等于数据库运行 |
| 安装后调查 | 在源码目录之外使用wheel CLI；#64803延期测试→片段→helper→缓存→新进程恢复→只读summary通过；已装产品文件哈希与准确快照一致；evaluation未打包 |
| 调查有效性 | 三个本地确定性任务终态为证据不足、证据不足、调用者判断基线不适用；未执行独立Agent体验对照，不证明已排除竞争解释 |
| 正式质量 | 原v1门槛消费为blocked，10例可评分；#51008三项上下文未分类，#66024缺原始尝试/覆盖批准，完整原队列指标不可计算。存储0例，领域/有用线索不足 |
| #62746 | 最终一次预测已冻结，锁定输入、commit/tree及构建局限保留；未读私有标签，独立评分未回传，不宣称迁移成功 |
| 发布接线 | 本地readiness拒绝沿用旧批准；0.18正式版/rc缺失质量证明均拒绝。未执行远端CI及Python多版本矩阵，无新双角色批准 |

## 完成与剩余项

C1调度一致性已修复；C2精确读取、缓存和恢复已贯通。C3已读调用、静态断言与必要测试审查阶段分开，#64803 helper声明及断言语义仍未确认。C4事实/解释/缺项/下一请求已组织，但有效性未独立验证。C5在安装包中可用。C6独立领域和质量证据不足；下游严格对照的诊断计数差异单列于`diagnostic-difference-review.json`，不能宣称所有诊断完全相同。C7本地工程接线完成，正式候选CI、完整质量及新批准未完成，不能核销正式发布。

下一步仅是消费已冻结材料的独立审查：[交接说明](../evaluation/evolution-20261116/s4-final/REVIEW.md)，包括#62746一次评分、三项上下文分类、调查有用性判断。开发方不读取答案，不重签既有适用性，不筛第三批案例，不自动开第四候选。#62968等待准确构建与复现；#65741保留公开回归定位。即使收到评分也须按原门槛重新判断，不能自动发布。

## 可追溯材料

[准确候选与源码快照](../evaluation/evolution-20261116/s3-summary/candidate.json)、[逐例对照与成本](../evaluation/evolution-20261116/s3-summary/comparison.json)、[S3三个任务](../evaluation/evolution-20261116/s3-summary/task-observations.json)、[S4决策](../evaluation/evolution-20261116/s4-final/decision.json)、[正式质量消费](../evaluation/evolution-20261116/s4-final/quality/quality.json)、[总账](../evaluation/evolution-20261116/ledger.json)。

桌面更新中断、旧审查receipt适配错误、smoke脚本入口/空stdout处理错误均保留；更正只涉及验证脚本，没有第四个行为候选。完整重跑和中断输出分别存档，不能将重复执行计为新案例。S3旧debug文件的pending由其decision及准确测试日志核销，不修改已封存文件。
'''
(ROOT/'docs/v0.18.0-evolution-final-acceptance-2026-11-16.md').write_text(report)
(HERE/'README.md').write_text('# S4 最终验收\n\n内部实验性只读快照，正式质量证据不足，不发布。\n\n详见[最终报告](../../../docs/v0.18.0-evolution-final-acceptance-2026-11-16.md)、[决策](decision.json)和[独立审查交接](REVIEW.md)。准确实现607efc2；已用3/3个行为候选，无新行为改动。历史失败、桌面中断及验证脚本错误均保留。\n')
p=ROOT/'README.md';s=p.read_text();needle='独立质量与运行证据分别核销，迁移验证不再作为开发前置，原不发布结论和阈值不变。';s=s.replace(needle,'S3/S4 已收束：准确快照 `607efc2`，1100项测试、恢复、包内只读调查及本地非回退检查完成；正式质量消费blocked，独立有效性和发布证据不足。已用3/3候选，不自动继续调参；见[最终验收报告](docs/v0.18.0-evolution-final-acceptance-2026-11-16.md)。VERSION和原阈值不变，不发布正式版或rc1。');p.write_text(s)
p=ROOT/'CLAUDE.md';s=p.read_text();old='后续按 S0–S4 顺序和[新里程碑总账](evaluation/evolution-20261116/ledger.json)执行；已用2/3个新里程碑行为候选，S3尚未启动，不从历史 closeout 自动追加任务。';s=s.replace(old,'S3/S4已收束，准确快照 `607efc2`：1100项测试、恢复、安装包调查及本地非回退验证完成；正式质量blocked，独立使用有效性未验证。已用3/3候选，停止本轮行为开发，不自动追加closeout；见[最终验收](docs/v0.18.0-evolution-final-acceptance-2026-11-16.md)与[总账](evaluation/evolution-20261116/ledger.json)。仅处理冻结材料的独立审查，不撤销不发布结论。');p.write_text(s)
p=ROOT/'docs/v0.18.0-evolution-plan-2026-11-16.md';s=p.read_text().replace('状态：S0/S1 已执行，S2读取与恢复链已验证，helper语义仍未解；S3尚未启动，不修改发布门槛。','状态：S0–S4已收束，3/3候选已用完；内部只读实验快照可用，独立质量证据不足，不发布。见[最终验收](v0.18.0-evolution-final-acceptance-2026-11-16.md)。不修改发布门槛。');s=s.replace('已用新里程碑2/3候选，后续是S3的事实/假设/缺口组织与三个固定任务，不能在本批结果后无限补helper；S3还需明确区分当前状态重建的问题ID与历史已选提案ID。','S3已完成事实/解释/缺口摘要及历史选择ID区分，三个本地任务未核销独立有效性；S4集中验收后停止本轮行为开发。');p.write_text(s)
p=ROOT/'CHANGELOG.md';s=p.read_text().replace('## Unreleased\n','## Unreleased\n\n- Complete the bounded 0.18 engineering milestone at `607efc2`: primary-test priority, exact deferred-test/helper reads, cached recovery, non-authorizing investigation summaries and release quality binding. Fixed development progress is 6/9 with the original five retained; 1100 tests, recovery and installed-wheel investigation pass; downstream core selections remain unchanged, with diagnostic differences retained for review. Formal quality remains blocked; independent effectiveness, coverage and release evidence are incomplete. Keep VERSION at 0.17.0, preserve prior failures, and stop at 3/3 behavior candidates; no release or rc1.\n',1);p.write_text(s)
ledger=json.loads((HERE.parent/'ledger.json').read_text());now=datetime.datetime.now(datetime.timezone.utc)
locked=datetime.datetime.fromisoformat(json.loads((HERE/'protocol.json').read_text())['locked_utc'])
s3_locked=datetime.datetime.fromisoformat(json.loads((HERE.parent/'s3-summary/protocol.json').read_text())['locked_utc'])
s3_seconds=(locked-s3_locked).total_seconds();s4_seconds=(now-locked).total_seconds()
total=ledger['s2_timing']['milestone_active_seconds_conservative_upper_bound']+s3_seconds+s4_seconds
ledger.update(stage='S4',status='closed_internal_experimental_no_release',result='s4-final/decision.json',verification_completed_utc=now.isoformat(),release_ready=False)
ledger['stages']['S4']='complete concentrated verification; formal quality blocked; internal snapshot only, no release'
ledger['timing_note']='Elapsed stage upper bounds include waiting/restarts; no claim that parallel command times add to active hours.'
ledger['final_timing']={'S3_conservative_seconds':s3_seconds,'S4_conservative_seconds':s4_seconds,'milestone_conservative_seconds':total,'S3_within_8h':s3_seconds<28800,'S4_within_8h':s4_seconds<28800,'milestone_within_40h':total<144000}
(HERE.parent/'ledger.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n')
assert s3_seconds<28800 and s4_seconds<28800 and total<144000
(HERE/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(HERE))+'\n' for p in sorted(HERE.rglob('*')) if p.is_file() and p.name!='SHA256SUMS'))
print('Final documentation and S4 archive sealed')
