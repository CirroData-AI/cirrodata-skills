# 0.18.0 补充领域语义资产（非新缺陷）

原 v1/v2 的 17 次尝试与全部预测不变。本目录补充权限撤销、事务回滚两个可重复操作场景，
输入在首次预测之前由 `input-lock.json` 冻结；没有职责路径、人工标签或历史 patch。
旧控制面是干净 `3e39b40ec3c37d869ace945588f36f5889685ed4`，源码基线是
`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。首次契约和报告随开发对照包持久归档。

## 来源与用途

- 权限场景参照既有 `regression-test/suites/auth_p0/test_select_count_auth.groovy`
  （Git blob `859aa5b137270ff0609a0f96fc2a9af69b40776e`）中的权限拒绝／授权正例语义，
  另行明确撤销后的多连接负例；不是声称该 suite 已覆盖本输入全部操作。
- 事务场景参照 `regression-test/suites/insert_p0/transaction/txn_insert.groovy`
  （Git blob `319a20fdaba27da3d82f2f1a5e0f22bf8e5c2d1f`）中的 BEGIN/COMMIT/ROLLBACK 语义。
- 两者均未执行 Doris，不声称现存缺陷、不注入故障，不属于 held-out。
- 临时表／用户、连接角色、预期、操作顺序和清理要求写在各自 reproduction 中。
  示例口令是显式占位符，不是实际凭证；当前只读调查不会创建任何对象。

用途是补充领域调查覆盖和可重复输入，不自动替换旧案例，也不自动计入原“至少12个真实合格案例”
门槛。未来运行需单独授权；职责、companion、上下文与覆盖仍需精确独立复核。
它们不能修复旧 #55729/#66024 原契约不可用的问题，不能用来解除旧质量门禁。

旧控制面首次预测和当前未提交代码对照分别存放，当前对照不是干净提交绑定的正式验收。
