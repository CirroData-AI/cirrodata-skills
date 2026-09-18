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
9. `regression_test_policy=modify_existing/create_new` 时，Candidate 必须实际修改对应
   Groovy suite；仅声明覆盖或运行未修改的测试不能替代防复发用例。

Manifest 通过 `REGRESSION_TEST_ACTION` 明确测试动作：

- `modify_existing`：修改已有 Groovy suite；
- `create_new`：预授权一个尚不存在的 `regression-test/suites/**/*.groovy`；声明式规则要求
  golden output 时，同时授权并要求配对的 `regression-test/data/**/*.out`；
- `not_required`：必须同时提供不少于 20 个字符的理由、reviewer 和带时区的审核时间；
- 自动路径只读取 `localization-rules/v2` 的 `regression_authoring` 声明。没有声明或无法唯一选择
  已有 suite 时保持 `required` 并阻塞，不得自动转为 `not_required`。

新 producer 只写 `cirrodata.patch-edit-manifest/v2`；消费者兼容读取 v1，但 v1 不获得 v2 的
regression authoring 完整性声明。

最终验证把 required tests 和绑定的 issue before/after reproduction 组合为生命周期证据。同一个
Groovy regression test、同一命令、同一 base revision 和同一 Candidate patch 必须形成
fail-before/pass-after；两次执行日志、日志哈希和观察记录都必须进入 test-execution 的父 artifact
链。单测通过不能替代 Manifest 声明的 regression-test 修改。

每个 blocker 还必须归入一个结构化类别：

- `localization_error`：定位、Manifest 范围或根因证据不成立；
- `semantic_incomplete`：修改意图、语义项或对应关系不完整；
- `test_coverage_missing`：required tests 或语义—测试覆盖缺失；
- `patch_apply_or_compile_issue`：patch 不能应用，或后续编译阶段失败；
- `environment_issue`：工具链、依赖或运行环境阻塞；
- `contract_or_policy_violation`：lineage、哈希、attempt、来源策略或其他契约违规。

质量报告中的 `failure_summary.phase` 固定为 `pre_execution`。只有 executor 前发现、且仅需重写 `candidate.patch` 或 `patch-proposal-input.json` 的语义、测试覆盖或 patch apply 问题，才允许消耗唯一一次 `repair_once`。定位/范围问题、环境问题、契约/策略问题，以及 executor 后出现的编译或测试失败都不能进入该 repair；后者必须进入 verification 和 failure analysis。attempt #2 仍失败时直接 `exhausted` 或 terminal。

只有 `status=passed` 且 `decision.executor_allowed=true` 才能生成 executor token。token 绑定质量报告本身，因此质量结论或任一父产物变化后必须重新审核。

## 交付状态

`delivery-status/delivery-status.json` 使用三个互斥状态：

- `committed_local`：默认终点；已验证提交只存在于本地交付流程中。
- `pushed_fork`：明确确认已推送个人 fork，但未提交上游社区。
- `submitted_upstream`：已获得独立授权且存在上游 PR。

commit 不隐含 push，push 不隐含社区提交。`submitted_upstream` 必须提供远端、分支、PR 地址和独立人工授权；否则收口报告为 `blocked`。

## 64828 收口

`issue-64828-candidate-v1-7f5ba43` 已通过 Candidate Quality Gate。其真实交付状态记录为 `pushed_fork`，`submitted_to_upstream=false`；没有向 `apache/doris` 创建社区提交或 PR。后续 run 默认在 `committed_local` 停止。
