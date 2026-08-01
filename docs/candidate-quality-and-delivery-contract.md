# Candidate Quality Gate 与本地交付状态契约

## 目标

Candidate Patch 不再因为“patch 可应用且路径合法”就自动进入执行阶段。finalize 必须生成独立质量报告，提交后必须生成明确的交付状态报告，使候选质量、人工授权和外部交付成为三个互不混淆的阶段。

## Candidate Quality Gate

`candidate-quality/candidate-quality-report.json` 检查：

1. proposal 与当前 run lineage 有效；
2. patch 路径与 manifest、proposal 精确对应；
3. 根因判断具体，并同时引用当前 run 证据和 manifest 范围内源码；
4. 每个修改文件都有明确意图；
5. before、after、invariant 形成完整语义契约；
6. 关键语义映射到 manifest 的精确测试并说明覆盖理由；
7. 未使用历史修复或其他 run 的候选补丁；
8. proposal、manifest 与 patch 哈希保持绑定。

只有 `status=passed` 且 `decision.executor_allowed=true` 才能生成 executor token。token 绑定质量报告本身，因此质量结论或任一父产物变化后必须重新审核。

## 交付状态

`delivery-status/delivery-status.json` 使用三个互斥状态：

- `committed_local`：默认终点；已验证提交只存在于本地交付流程中。
- `pushed_fork`：明确确认已推送个人 fork，但未提交上游社区。
- `submitted_upstream`：已获得独立授权且存在上游 PR。

commit 不隐含 push，push 不隐含社区提交。`submitted_upstream` 必须提供远端、分支、PR 地址和独立人工授权；否则收口报告为 `blocked`。

## 64828 收口

`issue-64828-candidate-v1-7f5ba43` 已通过 Candidate Quality Gate。其真实交付状态记录为 `pushed_fork`，`submitted_to_upstream=false`；没有向 `apache/doris` 创建社区提交或 PR。后续 run 默认在 `committed_local` 停止。
