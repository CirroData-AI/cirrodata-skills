# CirroData Agent Workflow Control Plane

`cirrodata-skills` 是面向 CirroData / Apache Doris 数据库内核研发的 Agent 工作流控制面。它不直接承诺自动修复内核问题，而是通过 evidence gate、受控上下文、patch manifest、测试执行、失败分析和审计产物约束 Human/Agent 的修复过程。

## 当前能力

主流程如下：

```text
issue / CI / manual evidence
  -> patch plan
  -> context pack
  -> spec change
  -> patch edit manifest
  -> Candidate Patch Skill (proposal + unified diff)
  -> human-authorized patch executor
  -> selected tests
  -> targeted regression
  -> PR check / failure analysis
  -> agent loop decision
  -> case card / release freeze
```

当前版本是控制面原型，不应被解释为已具备无人值守的数据库内核自动修复能力。任何真实 patch 仍需遵守 manifest 文件范围、测试门禁和人工审核要求。

## Skill 产品入口

默认从 `$doris-repair-cycle` 启动、继续或检查完整修复流程。它负责读取当前 run 状态并编排各阶段，但不绕过人工审批，也不自动编译、部署、提交或推送。

`$doris-candidate-patch` 是第二个公开能力，只负责已经 prepare 的 Candidate 生成阶段，不修改 Doris worktree。

以下旧名称继续保留，作为显式内部阶段或兼容入口，不参与默认隐式触发：

- `$doris-patch-plan`
- `$doris-context-pack`
- `$doris-regression-evidence`

所有 Skill 都按统一优先级定位控制面：已验证的 `CIRRODATA_SKILLS_ROOT`、`cirrodata-skills root`、最后从 `SKILL.md` 向上搜索，并使用 `make -C "$CIRRODATA_SKILLS_ROOT" ...`。因此 Hermes 复制安装和 Codex 链接安装都不依赖操作者恰好位于源码目录。权威产品清单见 `skills/skill-product.yaml`。

更完整的设计和操作说明见：

- `docs/workflow-control-plane-v0.1.md`
- `docs/v0.2-scope-freeze.md`
- `docs/v0.3-scope-freeze-and-implementation-plan.md`
- `docs/v0.4-team-operating-model-and-release-plan.md`
- `docs/operator-guide.md`
- `workflows/`

## 环境要求

- Python 3.10+
- GNU Make
- 本地 CirroData 或 Apache Doris Git checkout
- 执行真实回归测试时所需的 Java、Maven、CMake 等 Doris 构建依赖

创建开发环境：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e '.[dev]'
```

需要 AST 增强索引时安装可选依赖：

```bash
.venv/bin/python -m pip install -e '.[ast]'
```

## 安装发布包

构建完整控制面 wheel（构建解释器需要 pip、setuptools 和 wheel；使用不下载依赖的 PEP 517 构建）：

```bash
make build-release RELEASE_BUILD_PYTHON=python3
make release-manifest PYTHON=.venv/bin/python
make validate-release PYTHON=.venv/bin/python
make release-smoke-test PYTHON=.venv/bin/python
# 或统一执行全部发布门禁
make release-check PYTHON=.venv/bin/python RELEASE_BUILD_PYTHON=python3
# 生成可上传的 archive、checksums 和团队试用结构报告
make release-package PYTHON=.venv/bin/python RELEASE_BUILD_PYTHON=python3
```

wheel 同时包含 Python CLI、Makefile、脚本、Schema、知识库、工作流和 5 个发布 Skill。安装后无需保留源码 checkout：

```bash
python3 -m pip install /path/to/cirrodata_skills-*.whl
cirrodata-skills root
cirrodata-skills validate
cirrodata-skills install-skills --runtime codex
cirrodata-skills make --workspace /path/to/writable-state help
```

安装目录只保存只读控制面资源；`.skill-runs` 和 repo index 写入 `--workspace` 指定的操作者目录。`install-skills` 默认使用 `codex` profile，将 5 个 Skill 链接到 `~/.codex/skills`；可用 `--target` 指定其他目录。

Hermes 使用独立 profile，将 Skill 复制到官方发现目录 `~/.hermes/skills`。复制后的 Skill 通过已安装 CLI 重新定位只读控制面，因此启动 Hermes 的 shell 必须能执行 `cirrodata-skills`：

```bash
cirrodata-skills install-skills --runtime hermes
hermes skills list
# 新会话中显式启动主流程
# /doris-repair-cycle
```

如目标位置已有旧版本，人工核对后增加 `--force`；安装器不会静默覆盖。可用 `--mode symlink` 或 `--mode copy` 显式覆盖 profile 默认模式。Hermes 已通过隔离安装 smoke 和 issue 51062 的完整 branch-3.1 replay；后续版本或新兼容声明仍须按 release gate 保存独立 evidence，不能复用本次 Candidate 输入。

公开修复流程必须先建立显式输入契约。将人工审核过的 issue 文件放入当前 run 专属输入目录，然后执行：

```bash
cirrodata-skills bootstrap \
  --workspace /path/to/cirrodata-workspace \
  --run-id issue-123-hermes-v1-abcdef0 \
  --repo /path/to/clean/doris-worktree \
  --base-ref origin/branch-3.1 \
  --query 'reviewed issue summary' \
  --evidence /path/to/cirrodata-workspace/inputs/issue-123-hermes-v1-abcdef0/issue.md
```

bootstrap 拒绝 dirty worktree、`HEAD != BASE_REF`、旧 run、run 输入目录外的 evidence，以及控制面/目标仓库与 runtime workspace 混用。后续统一使用 `cirrodata-skills make --workspace ...`；从权限或环境阻塞恢复时必须先执行 `bootstrap-check`，不得通过搜索其他 `.skill-runs` 补全上下文。

统一操作入口保持只读诊断与显式执行分离：

```bash
cirrodata-skills doctor --repo /path/to/doris --base-ref origin/branch-3.1
cirrodata-skills status --workspace /path/to/cirrodata-workspace --run-id issue-123-v1
```

`doctor` 区分产品安装、输入绑定和可选运行环境问题；`status` 只读取当前 run 的既有 artifacts，
输出权威阶段、已完成门禁、blocker、唯一下一命令、token 要求和当前 worktree 修改权限。
它们不创建核心 artifact，不执行构建、部署、commit 或 push，也不改变 run。

`VERSION` 是产品版本的唯一来源。当前冻结版本为 `0.5.0`，建议 Git tag 为
`v0.5.0`。发布边界见 [兼容矩阵](docs/compatibility-matrix.md)、
[发布检查清单](docs/release-checklist.md)、[Changelog](CHANGELOG.md) 和
[真实案例目录](examples/case-catalog.yaml)。`release-manifest.json` 绑定 wheel 文件名、
大小和 SHA-256；它是产物完整性记录，不是自动发布授权。

`release/team-trial-plan.yaml` 为 0.5.0 建立独立发布门禁，并将 issue 50939 的全新 branch-3.1
盲测绑定为统一入口验收证据。历史案例不作为该 run 的 Candidate 输入，旧版本审批也不会继承。使用
`make team-trial-gate` 和 `make release-readiness` 可重验冻结结论；两项人工审批完成前不得创建 tag。
完整人工流程见 [Release Operator Runbook](docs/release-operator-runbook.md)。

## 快速检查

不依赖 Doris checkout 的基础检查：

```bash
make test PYTHON=.venv/bin/python
make validate-no-repo PYTHON=.venv/bin/python
make validate-skills PYTHON=.venv/bin/python
```

带真实仓库的知识图谱验证：

```bash
make validate \
  PYTHON=.venv/bin/python \
  CIRRODATA_REPO=/path/to/doris
```

查看所有命令：

```bash
make help
```

## 常用工作流

调查尚不具备 patch 条件的问题：

```bash
make cirrodata-investigation-flow \
  PYTHON=.venv/bin/python \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY='问题描述'
```

导入外部证据并生成受控 patch manifest：

```bash
make cirrodata-patch-ready-flow \
  PYTHON=.venv/bin/python \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY='问题描述' \
  ISSUE_EVIDENCE=/path/to/issue.md
```

真实代码修改后的验证：

```bash
make cirrodata-post-patch-check \
  PYTHON=.venv/bin/python \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY='问题描述' \
  REGRESSION_CANDIDATES_FILE=/path/to/regression-candidates.txt
```

## 目录说明

```text
knowledge-map/   versioned database engineering knowledge
skills/          Agent-facing skill instructions
workflows/       workflow contracts
schemas/         artifact contract documentation
scripts/         control-plane tools
tests/           automated tests
examples/        reviewed golden cases
.generated/      generated repository indexes, ignored by Git
.skill-runs/     local workflow artifacts, ignored by Git
```

## 安全边界

- evidence 不完整时保持 investigation/blocked 状态。
- context pack 不能覆盖 patch permission。
- patch 只能修改 manifest 明确允许的文件。
- selected tests 通过不等于完整验证通过。
- 没有真实 diff 或 targeted regression 时不得标记 fully validated。
- 不自动 push、force push、创建 PR 或绕过人工 review。

## 当前演进重点

每次 Make 调用会生成独立 `RUN_ID`，高层工作流的递归步骤共享同一个运行目录：

```bash
make cirrodata-investigation-flow \
  CIRRODATA_REPO=/path/to/doris \
  QUERY='问题描述'
```

产物默认写入：

```text
.skill-runs/runs/<run-id>/
```

其中 `run-manifest.json` 记录 query、repo、HEAD、base SHA 以及 committed/staged/unstaged/untracked 文件；`artifact-inventory.json` 保存运行产物的 SHA-256。继续或检查已有运行时必须显式复用 ID：

```bash
make verify-run \
  RUN_ID=<existing-run-id> \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1
```

工作流结构化产物（evidence、patch plan、context pack、spec change、patch edit manifest、test execution、PR check、failure analysis、agent loop state、case card）都会记录 producer、run ID、父产物 SHA-256 和版本化 `schema_version`。可在快照前单独校验当前已有产物：

```bash
make validate-artifacts RUN_ID=<existing-run-id>
```

也可以按阶段严格检查必需产物：

```bash
make validate-artifacts-strict \
  RUN_ID=<existing-run-id> \
  ARTIFACT_PROFILE=patch-ready
```

可用 profile：`core`、`patch-ready`、`patch-proposed`、`test-runtime-ready`、`patch-executed`、`patch-verified`、`commit-ready`、`post-patch`、`full-chain`。

### 受 manifest 约束的 patch executor

执行器只接受标准 unified diff，并分成不可变审批的两步：

```bash
make patch-executor-preflight \
  RUN_ID=<existing-run-id> \
  CIRRODATA_REPO=/path/to/doris \
  PATCH_INPUT=/path/to/reviewed.patch

make patch-executor-apply \
  RUN_ID=<existing-run-id> \
  CIRRODATA_REPO=/path/to/doris \
  PATCH_INPUT=/path/to/reviewed.patch \
  PATCH_EXECUTOR_APPROVAL_TOKEN=<preflight-token>
```

approval token 同时绑定 patch、`patch-proposal.json`、`candidate-quality-report.json` 和 `patch-edit-manifest.json` 的 SHA-256。执行器还会核对 run manifest 的仓库状态指纹、拒绝脏目标文件、越权路径、未通过质量门禁的候选、符号链接、路径穿越、删除/重命名、二进制 patch 和文件模式修改。成功后写入 `patch-execution/patch-execution-report.json`、`applied.patch` 和用于 `git apply -R` 的 `rollback.patch`。

状态为 `applied` 的 canonical execution report 是不可覆盖的审计记录；即使传入 `--force`，重复预检或执行也会被拒绝。开始新一轮前必须先归档或显式清理旧的 `patch-execution` 产物。

补丁应用后运行 `make patch-executor-verify-flow RUN_ID=<run-id> CIRRODATA_REPO=/path/to/worktree INDEX_DIR=/path/to/index RUNTIME_ROOT=/path/to/deployed/output ISSUE_REPRODUCTION_BEFORE=/path/to/before.json ISSUE_REPRODUCTION_AFTER=/path/to/after.json`。该流程只执行 manifest 的 `required_tests`，并把两个 reproduction observation 作为现有 test-execution artifact 的父输入绑定。test-runtime report 会按真实 patch paths 检查相关 FE/BE 构建产物与部署产物的 SHA-256 和最小 freshness；随后 `patch_verifier.py` 复核 runtime report、execution report、应用后文件哈希、仓库状态、精确测试集合和 before/after 行为。required tests 通过但未提供 reproduction 时只能得到 `contractually_verified`；只有 `issue_verified` 才能通过 `patch-verified` 严格 profile。

Candidate Patch 阶段由 `doris-candidate-patch` Skill 执行：manifest 会从源码和测试正文识别 issue 明确命名的复合标识符（包括函数、配置键和 camelCase 字段），据此聚焦 required tests，并自动把已选 Groovy suite 的现存 `.out` 加入可编辑测试产物。Planner 对 Backup/Restore 类问题同时约束状态持久化、metadata replay 和副本恢复上下文。操作者通过单一入口 `make candidate-cycle CANDIDATE_CYCLE_ACTION=prepare|finalize|repair|status` 推进流程。prepare 固化绑定不可变 manifest 和输入哈希的 Attempt；Coding Agent 只在当前 run 的 `candidate/` 目录生成 proposal draft 与 unified diff。finalize 校验显式 modification-to-semantic-to-test 对应并输出 `review_executor`、`repair_once` 或 `terminal_blocked`。只有 `repair_once` 可归档 attempt #1 并打开唯一的 attempt #2；manifest、required tests 和文件权限保持不变，第二次失败成为 `exhausted` 或 terminal。历史 v0.2 artifact 仍可读取，但新候选不得依赖推导式 coverage，任何 blocked 状态都不得进入 executor。

Executor 必须同时读取状态为 `ready_for_review` 的 proposal 和状态为 `passed` 的 Candidate Quality Gate。approval token 同时绑定 `patch-edit-manifest.json`、`patch-proposal.json`、`candidate-quality-report.json` 和 `candidate.patch` 的 SHA-256，任一文件变化都会使旧 token 失效。测试前运行 `make test-runtime-preflight`；JDK 17、worktree regression jar、BE health 或简单 SQL 任一必需项失败时输出 `environment_blocked`。此时 verifier 可保留已执行且属于 manifest 的合法测试子集，并明确列出未执行项；额外或重复测试仍属于契约违规并输出 `blocked`。补丁达到 `issue_verified` 后，`commit-plan-preflight` 才可能在工作区恰好包含 verified paths 且哈希一致、plan 状态为 `ready` 时生成 commit token；`contractually_verified` 和 blocked plan 均不签发 token，`commit-plan-execute` 仍要求人工提供有效 token。提交后用 `make delivery-status DELIVERY_STATE=committed_local` 收口；本地提交是默认终点，`pushed_fork` 和 `submitted_upstream` 必须显式记录，社区提交还要求独立人工授权。

v0.2 已按 `accepted_with_known_limits` 冻结；Candidate Quality Gate 和 delivery closure 作为 v0.2.1 安全加固基线。v0.3 只建设 Candidate Attempt、单次受限 repair、issue reproduction 结论绑定和一次最新链路真实验收，不自动编译/部署/提交/推送，也不增加单案例路由。详见 [v0.3 scope freeze and implementation plan](docs/v0.3-scope-freeze-and-implementation-plan.md)。

高层工作流会自动执行该校验；发现字段缺失、未知 schema、父产物哈希变化或跨 run 父产物时会失败，避免把混杂运行的产物固化进快照。即使某个可选输入不存在，Make 也会把本次 run 下的预期路径显式传给脚本，禁止脚本回退读取旧版 `.skill-runs/` 产物。

手工分步执行时，先固定一个 ID，并在所有命令中复用：

```bash
export RUN_ID=issue-1234-attempt-1
make init-run WORKFLOW_NAME=investigation CIRRODATA_REPO=/path/to/doris QUERY='问题描述'
make cirrodata-patch-plan CIRRODATA_REPO=/path/to/doris QUERY='问题描述'
make snapshot-run
make verify-run CIRRODATA_REPO=/path/to/doris
```
