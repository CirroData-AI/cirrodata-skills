# 脚本版本说明

本文档记录 `scripts/` 目录下，当前已经本地验证通过的 Doris/CirroData Repo-level Coding Agent 工作流脚本版本。

该版本表基于当前上传的 `scripts/*.py` 快照整理。

## 当前稳定基线

| 脚本 | 版本 | 作用 | 状态 |
|---|---|---|---|
| `build_history_index.py` | `2026-07-01-v1-history-cochange-index` | 构建 Git 历史共变索引，用于测试推荐。 | 稳定 |
| `build_repo_index.py` | `2026-07-17-v2.11-call-identifier-index` | 构建仓库文件、符号、测试索引；索引源码及嵌入 SQL 中的复合调用标识符。 | 稳定 |
| `case_card.py` | `2026-06-30-v1-case-card-generator` | 从 route、PR、evidence、test 等产物生成可复用经验卡片。 | 稳定 |
| `collect_regression_evidence.py` | `2026-07-03-v1.0.6-suite-dir-selector-placeholders` | 直接通过 `run-regression-test.sh` 执行 top-N Doris Groovy regression 候选，生成复现矩阵和 `evidence.yaml`。 | 稳定 / 主 evidence 路径 |
| `collect_sql_evidence.py` | `2026-07-03-v1.4.4-plan-query-mode-and-diagnostics` | 从 regression case 或 issue SQL 中抽取 SQL，并可通过 mysql client 轻量执行。 | fallback / debug 路径 |
| `commit_planner.py` | `2026-07-20-v1.1-ready-only-approval-token` | 依据 verified 文件集合和哈希生成提交计划；仅 ready 状态签发人工提交 token。 | 稳定 |
| `context_pack.py` | `2026-09-07-v1.18-schema-change-ddl-routing` | 构建聚焦上下文，并将明确的 ALTER/MODIFY 操作限定路由到 FE schema-change 及精确测试。 | 稳定 |
| `doris_agent_cli.py` | `2026-06-30-v1-doris-agent-cli` | 提供本地命令式入口，如 route 和 PR check。 | 稳定 |
| `investigation_note.py` | `2026-07-02-v1.1-investigation-note-autofill` | 将 investigation_only 计划转换成 evidence 收集说明和 todo 模板。 | 稳定 |
| `import_issue_evidence.py` | `2026-09-02-v1.2-localization-input` | 导入扁平证据文件或 `cirrodata.localization-input/v1` 的嵌套 reproduction 字段。 | 稳定 |
| `apply_patch_plan.py` | `2026-09-03-v1.16-required-compound-scope` | 生成保守 Manifest，并把显式 must-cover 类集合保持为不可拆分的原子范围。 | 稳定 |
| `patch_planner.py` | `2026-09-07-v1.12-schema-change-ddl-routing` | 生成 patch plan、执行 evidence gate，并将 ALTER/MODIFY 列校验路由到 FE schema-change/catalog。 | 稳定 |
| `patch_executor.py` | `2026-09-04-v1.6-required-compound-scope` | 在 Manifest、仓库状态和人工 token 约束下应用 patch，并接受已审核的 `required_compound_scope`。 | 稳定 |
| `patch_verifier.py` | `2026-07-20-v1.1-runtime-provenance-bound-verifier` | 复核 patch、runtime 哈希来源和精确测试集合，输出最终 verified/blocked 结论。 | 稳定 |
| `pr_check.py` | `2026-07-02-v3-test-execution-report` | PR readiness checker，已接入 selected test execution report。 | 稳定 |
| `route_request.py` | `2026-06-30-v1-knowledge-map-router` | 将任务、query、diff 路由到 knowledge-map 的模块、风险、测试和文档。 | 稳定 |
| `run_selected_tests.py` | `2026-07-01-v1.2-env-expansion-bash-path-fix` | 执行 selected test plan，并捕获结构化测试执行报告。 | 稳定 |
| `select_tests.py` | `2026-07-01-v2-history-cochange-selector` | 基于 repo index 和历史共变证据推荐 fast / medium / heavy 测试。 | 稳定 |
| `test_runtime_preflight.py` | `2026-07-20-v1.1-minimal-runtime-hash-provenance` | 检查 JDK/测试依赖/健康状态，并按实际 FE/BE patch 范围核对构建与部署产物。 | 稳定 |
| `validate_artifact_contract.py` | `2026-07-20-v1.5-runtime-provenance-profile` | 校验 artifact schema、血缘和阶段 profile；patch-verified 包含 test-runtime report。 | 稳定 |
| `validate_knowledge_map.py` | `2026-06-29-v3-false-positive-fix` | 校验 knowledge-map YAML schema、引用和可选仓库路径。 | 稳定 |

## 推荐工作流状态

### 主 evidence 路径

Doris Groovy regression evidence 的主路径应使用 `collect_regression_evidence.py`。

推荐 runner 命令：

```bash
bash run-regression-test.sh --run -d {suite_dir} -s {suite_name}
```

原因：

- 直接运行 Doris regression framework。
- 保留 suite setup、SQL block、assertion、helper function 和 framework 行为。
- 避免在 Python 中重新实现 Groovy regression DSL。
- 避免因 SQL 抽取缺失 setup 而产生误判。

### SQL 抽取路径

`collect_sql_evidence.py` 只保留为 fallback / debug 工具。

适用场景：

- issue 中直接给出了 SQL 片段；
- 需要快速用 mysql client 做轻量复现；
- 生成最小 SQL evidence skeleton；
- 调试从 regression case 中抽取出来的 SQL candidate。

不要把它作为执行任意 Doris Groovy regression suite 的主路径。

## Patch gate 策略

当前期望行为：

| Evidence 来源/状态 | Patch 权限 |
|---|---|
| `regression_runner` + `reproduced` | `patch_allowed`，但需要 human review |
| `regression_runner` + `not_reproduced` | `investigation_only` |
| `regression_runner` + `environment_missing` | `investigation_only` |
| `regression_runner` + `reproduced_candidate_failure` | `investigation_only`，除非人工确认 |
| `imported_from_issue` | `patch_allowed`，但需要 human review |
| `pending_execution` / `skipped` / unknown | `investigation_only` |

## 稳定端到端流程

```text
route / pr-check
  -> patch_planner
  -> context_pack
  -> collect_regression_evidence
  -> patch_planner gate
```

预期产物：

```text
.skill-runs/patch-plan.json
.skill-runs/patch-plan.md
.skill-runs/context-pack/context-pack.json
.skill-runs/context-pack/context-pack.md
.skill-runs/evidence-candidates/regression-batch-execution-report.md
.skill-runs/evidence-candidates/regression-batch-execution-report.json
.skill-runs/evidence.yaml
```

## Makefile targets

当前 Makefile 应暴露这些 regression evidence 相关 target：

```bash
make collect-regression-evidence-dry-run \
  DORIS_REPO=/path/to/doris

make collect-regression-evidence \
  DORIS_REPO=/path/to/doris \
  REGRESSION_MAX_CANDIDATES=5

make doris-regression-evidence-flow \
  DORIS_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="修复 Nereids 下 count distinct 查询结果错误"
```

默认 runner：

```makefile
REGRESSION_RUNNER_CMD ?= bash run-regression-test.sh --run -d {suite_dir} -s {suite_name}
```

## 维护规则

1. 每个脚本必须暴露 `VERSION` 或 `SCRIPT_VERSION`。
2. 每次脚本版本变更，都应在同一个提交里更新本文档。
3. Regression evidence 收集应优先使用直接 Groovy runner 执行，而不是 SQL 抽取。
4. `collect_sql_evidence.py` 不应继续膨胀成完整 Groovy DSL 解释器。
5. Patch 自动化不得绕过 `patch_planner.py` 的复现/evidence gate。
6. `.skill-runs/` 和 `.generated/` 下的生成产物应保持 git-ignored。

## 2026-08-01 Candidate 质量与交付收口

| 脚本 | 版本 | 契约 |
|---|---|---|
| `candidate_quality_gate.py` | `2026-08-01-v1-candidate-quality-gate` | 在 executor 授权前绑定根因证据、manifest 范围、逐文件意图、语义测试覆盖、来源策略和候选哈希。 |
| `delivery_status.py` | `2026-08-01-v1-local-first-delivery` | 记录 `committed_local`、`pushed_fork` 或独立授权的 `submitted_upstream`；默认停在本地提交。 |
| `patch_executor.py` | `2026-08-01-v1.3-quality-gate-bound-approval` | 强制要求通过 Candidate Quality Gate，并将其 SHA-256 纳入授权 token。 |
| `patch_proposal.py` | `2026-08-01-v2.1-quality-coverage-contract` | 保留候选草稿显式声明的语义—测试覆盖关系。 |
| `validate_artifact_contract.py` | `2026-08-01-v1.7-quality-and-delivery-contracts` | 校验 Candidate Quality Gate、交付收口产物和对应 profile。 |

## 2026-08-31 Candidate 执行前失败分类与单次修复

| 脚本 | 版本 | 契约 |
|---|---|---|
| `candidate_failure_contract.py` | `2026-08-31-v1-candidate-failure-contract` | 统一 Candidate blocker 类别，仅允许精确的执行前 Candidate 产物缺陷进入修复。 |
| `patch_proposal.py` | `2026-08-31-v3.3-classified-pre-execution-repair` | 输出分类 blocker 和执行前 failure summary。 |
| `candidate_quality_gate.py` | `2026-08-31-v2.2-classified-pre-execution-repair` | 在 executor 授权前区分定位、语义、测试覆盖、patch/编译、环境与契约失败。 |
| `candidate_cycle.py` | `2026-08-31-v1.1-classified-single-pre-execution-repair` | 在 Manifest/tests 不变且类别/code 精确受限时最多开放一次修复；执行后失败不能进入。 |

## 2026-09-01 函数值语义定位

| 脚本 | 版本 | 契约 |
|---|---|---|
| `patch_planner.py` | `2026-09-01-v1.11-function-value-semantics-routing` | 标量/JSON 函数结果和 NULL 语义错误默认路由到 BE 向量化执行；只有明确的分析、绑定、改写或计划证据才进入 FE。 |
| `apply_patch_plan.py` | `2026-09-01-v1.15-compound-diagnostic-localization` | 保留函数名精确回归 peer，识别诊断中的驼峰类型名，并让“计划节点 + 表达式”复合诊断优先匹配最具体类型对应的源码和测试。 |
| `context_pack.py` | `2026-09-01-v1.15-compound-diagnostic-basename` | 对复合 planner 诊断，优先纳入文件名直接命中最具体类型的源码和测试，降低仅因 import 同时出现诊断类型而产生的误选。 |

## 下一步计划脚本

建议后续新增：

| 脚本 | 目的 |
|---|---|
| `import_issue_evidence.py` | 将 issue / CI evidence 转换成标准 `evidence.yaml`。 |
| `agent_patch_loop.py` | 后续受控 patch loop：应用修改、运行 evidence/tests、更新 plan。 |
