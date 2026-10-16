# 0.14.0 候选验收证据

本目录保存四项发布场景摘要及两份正式恢复测量结果；SHA256SUMS 绑定所有文件。
更完整的原始绑定报告和审计包保留在独立验证工作区，索引及哈希见
[验收汇总](../../../docs/v0.14.0-acceptance-review.md)。旧版证据与失败尝试不覆盖。

源码/执行资格来自 e07ea9e，BE 闭环来自 a6d73a0，两次恢复来自干净 ff59ce4；后续
候选收敛仅更新版本和发布材料。资格限定准确 4.1.4.1、coupled/macOS ARM64 观察 run。
FE/LOAD 仅 tests_executed，独立 BE 为 repair_closed；不声明整分支、新 held-out、Linux/
Cloud Doris 执行或真实用户生产力。两个恢复对照均属于受控阶段间回放。

审计包为非权威脱敏副本，离线完整性校验不能替代原绑定证据或人工脱敏复核；本目录
摘要不是 Candidate 输入，不包含可复用的审批授权。两份 recovery JSON 不含本机路径。

scenario-01 仅在本版隔离安装 smoke 通过后置为 passed；最终 package 从干净候选重建。
pilot_operator kingstar158、release_owner jijiawei 已于 2026-10-16 明确批准 0.14.0，旧版批准不复用。
