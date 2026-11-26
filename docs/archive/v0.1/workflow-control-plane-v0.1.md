# CirroData Agent Workflow Control Plane v0.1

> 本文记录已冻结的 v0.1 控制面基线。当前开发版已引入 v0.2 run isolation：默认产物目录为 `.skill-runs/runs/<run-id>/`，并新增 `run-manifest.json`、`artifact-inventory.json` 和 repo/artifact 血缘校验。下文 `.skill-runs/...` 路径保留为 v0.1 历史约定。

## 1. 目标定位

`cirrodata-skills` 的目标不是让大模型直接、无限制地修改数据库内核代码，而是为 Doris/CirroData 这类复杂数据库内核研发构建一个 **可审计、可复盘、可门禁控制的 Agent 工作流控制面**。

一句话定义：

```text
cirrodata-skills = 数据库内核研发 Agent 的 workflow / evidence / gate / audit 控制层
```

它解决的问题不是“Agent 会不会写代码”，而是：

```text
Agent 在什么时候可以进入 patch？
Agent 允许改哪些文件？
哪些文件只能读不能改？
需要跑哪些测试？
测试失败如何分类？
验证不完整时如何停止？
每次尝试如何沉淀为 case card？
如何冻结为可验收 release？
```

## 2. v0.1 验收范围

v0.1 验收的是 **控制面闭环**，包括：

```text
issue evidence
  -> patch plan
  -> context pack
  -> spec change
  -> patch manifest
  -> agent patch loop
  -> selected tests
  -> test execution
  -> post-patch regression evidence
  -> PR check
  -> failure analysis
  -> case card
  -> workflow release freeze
```

v0.1 不承诺：

```text
自动修复数据库内核 bug
自动判断 patch 一定正确
自动完成完整 regression validation
自动提交 PR
绕过人工 review
```

## 3. 核心设计原则

### 3.1 Evidence first

所有 patch 行为必须有 evidence 输入：本地 reproduced evidence、imported issue evidence、CI evidence 或 manual evidence。没有 evidence，不进入 patch。Evidence 不等于 patch 正确，只是允许进入后续分析与受控修改。

### 3.2 Pre-patch 与 post-patch 分离

| 阶段 | 目的 | 关键输入 |
|---|---|---|
| `pre_patch` | 判断是否允许进入 patch planning | issue/imported evidence、context、manifest |
| `post_patch` | 判断 patch 后是否验证充分 | changed files、selected tests、test execution、regression evidence |

这避免了早期的死锁：还没 patch 没有 changed_files，但没有 changed_files 又不允许生成 patch instructions。

### 3.3 原始 evidence 与 post-patch evidence 隔离

固定约定：

```text
.skill-runs/evidence.yaml              # 原始 evidence，patch gate 输入
.skill-runs/post-patch-evidence.yaml   # post-patch regression validation 结果
```

post-patch 不能覆盖原始 evidence。

### 3.4 Manifest-based test selection

测试选择优先级：

```text
patch-edit-manifest.required_tests
patch-edit-manifest.allowed_test_files
history co-change evidence
module/query/path signals
fallback guidance
```

低置信 keyword-only 测试不能轻易进入 fast execution，尤其是 `flow`、`patch`、`ready`、`验证`、`流程` 这类流程词。

### 3.5 状态表达要准确

| 状态 | 含义 | 是否可继续 patch |
|---|---|---|
| `ready_for_human_or_agent_patch` | pre-patch gate 通过，可按 manifest 生成/审查 patch | 可以，但必须受控 |
| `validation_incomplete_no_regression_candidates` | selected tests 通过，但没有 regression candidates | 不能标记 fully validated |
| `validation_incomplete_no_changed_files` | post-patch 检查被触发，但没有真实 changed files | 不能标记 fully validated |
| `validation_failed_needs_analysis` | 测试、环境或 regression 存在失败 | 停止，先分析失败 |
| `blocked_no_patch_permission` | patch gate 不允许进入 patch | 停止 |
| `blocked_no_allowed_files` | 没有可编辑文件范围 | 停止 |
| `blocked_file_scope_conflict` | patch 范围冲突 | 停止 |

## 4. 当前 v0.1 验收结论

本轮 `验证 patch-ready flow` 的最终状态是：

```text
validation_incomplete_no_changed_files
```

这说明 selected tests 已通过，failure analyzer 已正确识别 warning / validation incomplete，agent loop 已正确识别没有真实 changed files，case card 已归档最终状态，release freeze 已可生成验收包。

但它也说明没有真实 patch diff、没有 targeted regression candidates，因此不能标记为 fully validated。v0.1 的验收结论应为：

```text
accepted_with_known_limits
```

## 5. 标准产物目录

| 文件 | 用途 |
|---|---|
| `.skill-runs/evidence.yaml` | 原始 evidence，patch gate 输入 |
| `.skill-runs/post-patch-evidence.yaml` | post-patch regression evidence |
| `.skill-runs/context-pack/context-pack.json` | 上下文包 |
| `.skill-runs/patch-plan.json` | patch gate 与 patch plan |
| `.skill-runs/patch-apply/patch-edit-manifest.json` | allowed files / required tests manifest |
| `.skill-runs/selected-tests.json` | 动态测试选择结果 |
| `.skill-runs/test-runs/test-execution-report.json` | selected tests 执行结果 |
| `.skill-runs/pr-check-report.md` | PR readiness report |
| `.skill-runs/failure-analysis.json` | 失败/验证不完整归因 |
| `.skill-runs/agent-patch-loop/loop-state.json` | agent loop 状态 |
| `.skill-runs/case-card.md` | case card markdown |
| `.skill-runs/releases/<release-id>/` | 固化 release 产物 |

## 6. v0.1 到 v0.2 的边界

v0.1 结束标志：控制面能正确识别 patch-ready、post-patch validation incomplete、failure analysis、case card、release freeze。

v0.2 起点：引入真实 Doris/CirroData issue，产生真实 changed files，并运行 targeted regression candidates。

v0.2 验收标准建议：

1. 有真实 issue evidence。
2. 有真实 changed files。
3. selected tests 通过。
4. 至少一个 targeted regression candidate 被执行。
5. failure analyzer 不报 failure。
6. agent patch loop 不停在 `no_changed_files`。
7. case card final decision 能反映真实验证状态。

## English Summary

`CirroData Agent Workflow Control Plane v0.1` validates the control layer for database-kernel agent workflows. It provides evidence gates, patch planning, manifest-based test selection, post-patch validation, failure analysis, agent-loop states, case-card archival, and release freezing.

The v0.1 validation result is `accepted_with_known_limits`. It proves the workflow control plane works, but does not claim that a real kernel bug is fixed or fully regression-validated.
