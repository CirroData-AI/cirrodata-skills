# CirroData Skills 版本清单 / Version Inventory

> 基线版本：`CirroData Agent Workflow Control Plane v0.1`  
> 冻结日期：2026-07-14  
> 适用范围：数据库内核研发 Agent 工作流控制面，不代表数据库内核 bug 已自动修复或已完成完整回归验证。

## 1. 当前基线结论

本版本完成的是 **Agent 工作流控制面** 的 v0.1 基线固化，核心能力包括：证据导入、patch gate、context pack、patch manifest、manifest-based test selection、selected test execution、post-patch evidence 隔离、failure analysis、agent loop 状态判断、case card 归档、workflow release freeze。

当前验证用例为 `验证 patch-ready flow`，属于流程验证场景。该场景没有真实 changed files，也没有 targeted regression candidates，因此最终状态应解释为：

```text
validation_incomplete_no_changed_files
```

而不是：

```text
fully_validated
```

## 2. 脚本版本清单

| 脚本 | 当前版本 | 用途 | v0.1 状态 |
|---|---|---|---|
| `scripts/build_history_index.py` | `2026-07-01-v1-history-cochange-index` | 构建历史 co-change 测试映射 | 稳定 |
| `scripts/build_repo_index.py` | `2026-07-17-v2.10-cross-version-doris-test-commands` | 构建 repo 索引并生成跨 Doris 3.1/master 兼容的目录+suite 参数 | 开发中 |
| `scripts/route_request.py` | `2026-06-30-v1-knowledge-map-router` | 根据 query / diff 路由知识图谱 | 稳定 |
| `scripts/context_pack.py` | `2026-08-05-v1.11-short-callable-routing` | 识别 issue 中的精确配置键、字段和函数标识符；保留短 SQL callable，并抑制通用错误码的高权重路由 | 开发中 |
| `scripts/import_issue_evidence.py` | `2026-07-15-v1.1-artifact-lineage` | 导入 issue/CI/manual evidence 并记录输入血缘 | 开发中 |
| `scripts/collect_regression_evidence.py` | `2026-07-15-v1.1-artifact-lineage` | 运行 Doris Groovy regression，生成契约化 evidence/report | 开发中 |
| `scripts/collect_sql_evidence.py` | `2026-07-03-v1.4.4-plan-query-mode-and-diagnostics` | SQL evidence fallback/debug | 保留，不作为主路径 |
| `scripts/patch_planner.py` | `2026-07-22-v1.7-backup-restore-routing` | pre/post patch gate、向量化函数/聚合隔离，以及 Backup/Restore 状态和副本语义路由 | 开发中 |
| `scripts/apply_patch_plan.py` | `2026-08-05-v1.10-short-callable-test-focus` | 聚焦精确标识符测试；短 callable 只保留直接函数单测与最高相关命名 regression，并纳入配套 `.out` | 开发中 |
| `scripts/patch_executor.py` | `2026-08-05-v1.5-final-attempt-aware-quality-contract` | 按 manifest 白名单、仓库指纹、最终 Candidate Attempt/Quality 和审批 token 受控应用 unified diff | 开发中 |
| `scripts/patch_verifier.py` | `2026-08-05-v3-issue-reproduction-contract` | 绑定 execution、runtime、哈希、required tests 与 issue before/after；区分 issue_verified 和 contractually_verified | 开发中 |
| `scripts/patch_proposal.py` | `2026-08-05-v3.1-single-repair-attempt-contract` | 将初始或唯一修订 Attempt、逐文件语义引用、显式测试覆盖与 manifest/candidate patch 对齐 | 开发中 |
| `scripts/candidate_quality_gate.py` | `2026-08-05-v2.1-single-repair-aware-quality-gate` | 校验 Attempt、证据、修改到语义及语义到测试的显式对应，并按剩余预算分类 blocker | 开发中 |
| `scripts/candidate_cycle.py` | `2026-08-05-v1-single-repair-candidate-cycle` | 统一 prepare/finalize/status/repair，保存不可变 attempt 快照并最多开放一次候选修订 | 开发中 |
| `scripts/test_runtime_preflight.py` | `2026-07-17-v1-doris-test-runtime-preflight` | 检查 JDK 17、regression jar、BE health 与简单 SQL，缺失时输出 environment_blocked | 开发中 |
| `scripts/commit_planner.py` | `2026-08-05-v1.2-issue-verified-only` | 仅对 issue_verified 报告校验文件哈希与独占工作区并签发人工提交 token | 开发中 |
| `scripts/select_tests.py` | `2026-07-22-v2.5-manifest-tests-unbounded` | required tests 约束执行集合且不受启发式分层数量上限截断，并使用跨版本兼容的 runner 参数 | 开发中 |
| `scripts/run_selected_tests.py` | `2026-08-11-v3-compiler-first-failure-classification` | 执行 required tests、绑定 issue before/after，并仅凭真实 sanitizer 签名识别 ASAN/TSAN，避免将 ASAN 构建日志中的普通编译错误误判为运行时错误 | 开发中 |
| `scripts/pr_check.py` | `2026-07-15-v3.2-artifact-lineage` | PR readiness 检查并生成结构化血缘 sidecar | 开发中 |
| `scripts/failure_log_analyzer.py` | `2026-08-11-v1.4-compiler-first-classification` | 失败归因并记录扫描输入血缘；将 selected-test 编译摘要提升为 compile failure，并收紧 sanitizer 运行时信号 | 开发中 |
| `scripts/agent_patch_loop.py` | `2026-08-05-v2-candidate-attempt-contract` | 生成绑定不可变 manifest 与输入哈希的 Candidate Attempt 初始状态 | 开发中 |
| `scripts/case_card.py` | `2026-07-15-v1.4-patch-execution-lineage` | 生成包含受控 patch 执行状态的全链路 case card | 开发中 |
| `scripts/freeze_workflow_release.py` | `2026-07-15-v1.1-run-dir-relative-artifacts` | 固化独立 run 目录的 workflow release 产物 | 开发中 |
| `scripts/workflow_smoke_test.py` | `2026-07-15-v1.2-run-lineage-validation` | 校验控制面产物、Git 输入和 run artifact 血缘 | 开发中 |
| `scripts/run_manifest.py` | `2026-07-15-v1-run-manifest-lineage` | 隔离 workflow run，锁定 repo/query 身份并校验产物哈希 | 开发中 |
| `scripts/artifact_metadata.py` | `2026-07-15-v1.1-yaml-lineage` | 为 JSON/YAML 产物附加 run、producer 与父产物哈希 | 开发中 |
| `scripts/validate_artifact_contract.py` | `2026-08-05-v1.8-issue-reproduction-contract` | 校验 test-execution/v2、patch-verification/v3，并要求 patch-verified profile 达到 issue_verified | 开发中 |
| `scripts/spec_change.py` | `2026-07-22-v1.2-task-bound-requirements` | 生成带输入血缘且绑定真实任务类型的 OpenSpec 变更说明，隔离跨领域要求 | 开发中 |
| `scripts/investigation_note.py` | `2026-07-02-v1.1-investigation-note-autofill` | 生成调查记录 | 稳定 |
| `scripts/validate_knowledge_map.py` | `2026-06-29-v3-false-positive-fix` | 验证 knowledge-map | 稳定 |
| `scripts/doris_agent_cli.py` | `2026-06-30-v1-doris-agent-cli` | 早期 CLI 入口 | 保留 |

## 3. 关键 Makefile targets

| Target | 用途 |
|---|---|
| `make cirrodata-patch-ready-flow` | 从 evidence/context/spec/manifest 生成 patch-ready 状态 |
| `make cirrodata-post-patch-check` | post-patch 检查：select tests、run tests、post evidence、pr check、patch plan、failure analysis |
| `make collect-post-patch-regression-evidence` | 生成 `.skill-runs/post-patch-evidence.yaml`，不覆盖原始 evidence |
| `make cirrodata-pr-check` | 生成 PR readiness report |
| `make failure-log-analyzer` | 生成 failure analysis |
| `make cirrodata-case-card-full` | 生成完整 case card，记录最终状态 |
| `make freeze-workflow-release` | 固化 release 目录、manifest、验收记录和压缩包 |

## 4. v0.1 已验证状态

| 能力 | 验收结果 | 说明 |
|---|---|---|
| imported evidence 保留 | 通过 | `.skill-runs/evidence.yaml` 不再被 post-patch evidence 覆盖 |
| post-patch evidence 隔离 | 通过 | 写入 `.skill-runs/post-patch-evidence.yaml` |
| manifest-based test selection | 通过 | `select_tests.py v2.4` 将 required tests 作为权威集合并生成跨 Doris 版本兼容的精确 runner 参数 |
| selected test execution | 通过 | FE/Nereids selected tests 可执行并通过 |
| PR check manifest-aware | 通过 | `pr_check.py v3.1` 支持 patch manifest |
| failure analyzer pass-aware | 通过 | passed tests 不再被误判为 failure |
| stale log filter | 通过 | 旧日志不再污染判断 |
| no regression candidates | 通过 | 识别为 validation incomplete，不当作 source failure |
| agent loop state | 通过 | 能识别 no candidates / no changed files |
| case card final decision | 通过 | 能归档 post-patch validation 和 agent loop status |
| workflow release freeze | 通过 | 生成 release manifest / acceptance / tar.gz |

## 5. 已知限制

1. v0.1 验证的是控制面，不是某个真实数据库内核 bugfix。
2. 当前验证场景没有真实 changed files，因此 post-patch validation 不能标记 fully validated。
3. 当前验证场景没有 targeted regression candidates，因此 regression validation 不完整。
4. 真实 patch 仍然需要人工审查和至少一个 targeted regression evidence。
5. Agent 不应绕过 `allowed_files`、`allowed_test_files`、`forbidden_files` 和 human review gate。

## 6. 下一版本建议

| 版本 | 目标 |
|---|---|
| v0.2 | 真实 issue + 真实 patch diff + targeted regression 验收 |
| v0.3 | failure-driven patch refinement |
| v0.4 | 团队使用规范、案例库和知识沉淀 |
| v1.0 | Human-approved database kernel agent workflow |

## English Summary

This baseline freezes `CirroData Agent Workflow Control Plane v0.1`. It validates the workflow control layer: evidence gates, patch planning, manifest-based test selection, post-patch evidence isolation, failure analysis, agent loop states, case-card archival, and release freezing.

It does **not** claim that a real Doris/CirroData kernel bug has been automatically fixed or fully regression-validated. The latest validation run intentionally ends at `validation_incomplete_no_changed_files` because no real patch diff and no targeted regression candidates were present.
