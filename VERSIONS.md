# CirroData Skills 版本清单 / Version Inventory

> 产品候选版本：`CirroData Skills v0.4.0-rc3`
> 更新日期：2026-08-21
> 适用范围：数据库内核研发 Agent 工作流控制面，不代表数据库内核 bug 已自动修复或已完成完整回归验证。

## 1. 当前基线结论

`VERSION` 是产品版本的唯一来源；wheel metadata、CLI 和 release manifest 必须与其一致。
脚本中的日期版本是 artifact producer 契约版本，独立于产品 SemVer，不用于决定发布包版本。

v0.4.0-rc3 候选在 rc2 的稳定路由基础上增加 Context/Manifest 共享的语义操作符定位契约。
它不扩大 Candidate、executor、runtime、commit、push 或 upstream submission 权限。

## 2. 脚本版本清单

| 脚本 | 当前版本 | 用途 | 状态 |
|---|---|---|---|
| `scripts/build_history_index.py` | `2026-07-01-v1-history-cochange-index` | 构建历史 co-change 测试映射 | 稳定 |
| `scripts/build_repo_index.py` | `2026-07-17-v2.10-cross-version-doris-test-commands` | 构建 repo 索引并生成跨 Doris 3.1/master 兼容的目录+suite 参数 | 开发中 |
| `scripts/route_request.py` | `2026-06-30-v1-knowledge-map-router` | 根据 query / diff 路由知识图谱 | 稳定 |
| `scripts/context_pack.py` | `2026-08-21-v1.12-semantic-operator-routing` | 识别精确标识符和受控语义操作符别名，并抑制通用错误码与数值边界常量的高权重路由 | 开发中 |
| `scripts/import_issue_evidence.py` | `2026-07-15-v1.1-artifact-lineage` | 导入 issue/CI/manual evidence 并记录输入血缘 | 开发中 |
| `scripts/collect_regression_evidence.py` | `2026-07-15-v1.1-artifact-lineage` | 运行 Doris Groovy regression，生成契约化 evidence/report | 开发中 |
| `scripts/collect_sql_evidence.py` | `2026-07-03-v1.4.4-plan-query-mode-and-diagnostics` | SQL evidence fallback/debug | 保留，不作为主路径 |
| `scripts/patch_planner.py` | `2026-08-20-v1.10-explicit-performance-routing` | pre/post patch gate，并仅在显式性能信号存在时进入 performance regression 路由 | 开发中 |
| `scripts/apply_patch_plan.py` | `2026-08-21-v1.11-semantic-operator-manifest` | 与 Context 共享操作符别名，长语义命名优先并将跨层短名降为 review context | 开发中 |
| `scripts/patch_executor.py` | `2026-08-05-v1.5-final-attempt-aware-quality-contract` | 按 manifest 白名单、仓库指纹、最终 Candidate Attempt/Quality 和审批 token 受控应用 unified diff | 开发中 |
| `scripts/patch_verifier.py` | `2026-08-05-v3-issue-reproduction-contract` | 绑定 execution、runtime、哈希、required tests 与 issue before/after；区分 issue_verified 和 contractually_verified | 开发中 |
| `scripts/patch_proposal.py` | `2026-08-20-v3.2-repairable-apply-check` | 对齐 Candidate Attempt，并允许纯 patch apply/whitespace 失败使用唯一一次受限修订 | 开发中 |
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
| `scripts/validate_skill_product.py` | `2026-08-14-v2-runtime-neutral-locator` | 校验公开与兼容 Skill 产品结构及跨 runtime 控制面定位契约 | 候选发布门禁 |
| `scripts/build_release_manifest.py` | `2026-08-14-v1-product-release-manifest` | 生成绑定 wheel 的版本、大小和 SHA-256 清单 | 候选发布门禁 |
| `scripts/validate_release_bundle.py` | `2026-08-14-v2-versioned-release-bundle-contract` | 校验 bundle 内容、版本一致性和 release manifest | 候选发布门禁 |
| `scripts/smoke_installed_release.py` | `2026-08-14-v5-hermes-isolated-bootstrap` | 隔离安装并验证 CLI、Hermes toolset 元数据、显式 bootstrap、Codex/Hermes Skill 与外部 workspace | 候选发布门禁 |
| `scripts/release_archive.py` | `2026-08-14-v1-deterministic-release-archive` | 生成并校验确定性 release archive 与 checksums | 候选发布门禁 |
| `scripts/validate_team_trial.py` | `2026-08-14-v1-team-trial-gate` | 校验四场景团队试用证据与双人批准 | 人工发布门禁 |
| `scripts/release_readiness.py` | `2026-08-14-v1-human-release-readiness` | 绑定 archive、试用、干净提交并生成人工发布就绪报告 | 人工发布门禁 |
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
| `make release-check` | 构建 wheel，生成 SHA-256 manifest，并执行结构、测试与安装态门禁 |

## 4. 产品版本与证据状态

| 产品版本 | 状态 | 结论 |
|---|---|---|
| v0.1 | completed | 控制面基线与 artifact lineage |
| v0.2 | accepted with known limits | 真实 issue、真实 patch、exact tests 与 environment blocked |
| v0.3 | accepted with known limits | Candidate Attempt、单次受限 repair、before/after reproduction contract |
| v0.4.0-rc1 | release candidate | Skill 产品统一、可安装 bundle 与发布治理 |
| v0.4.0-rc2 | release candidate | 显式性能路由与可修复 patch apply Quality Gate 分类 |
| v0.4.0-rc3 | release candidate | Context/Manifest 共享语义操作符定位与最小 editable scope |

真实 issue 能力矩阵与限制见 `docs/v0.2-cross-issue-acceptance.md`、
`docs/v0.3-scope-freeze-and-implementation-plan.md` 和 `examples/case-catalog.yaml`。

## 5. v0.4.0-rc3 已知限制

1. Candidate 仍需显式触发 Coding Agent，候选补丁不允许读取历史修复。
2. 构建、部署、重启、commit、push 和 upstream submission 不自动执行。
3. `contractually_verified` 不能替代绑定 before/after evidence 的 issue verification。
4. Doris `branch-3.1` 是唯一已声明的真实 issue 验收基线；不外推到 `main`。
5. Cloud 环境不可用时必须保留 `environment_blocked`，不能由本地 UT 替代。

## 6. 后续方向

Batch 4 的工具与契约已经实现；真实团队试用仍为 pending。rc3 的语义别名表保持窄范围，
未覆盖的自然语言操作符仍应安全回退到 `investigation_only`。试用通过并由人工发布候选后，
观察团队使用稳定性，再评估 v1.0 Human-approved database kernel agent workflow。

## English Summary

`VERSION` is the single product-version source for the `CirroData Skills v0.4.0-rc3` candidate.
Producer versions embedded in scripts remain independent artifact-contract identifiers. This release
candidate packages the frozen human-approved repair control plane as a discoverable, installable,
and verifiable Skill product; it does not authorize unattended kernel changes or external delivery.
