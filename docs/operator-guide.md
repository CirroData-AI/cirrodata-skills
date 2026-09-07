# CirroData Agent Workflow Operator Guide

> 角色定位：这是给研发人员、架构师、Reviewer 和 Agent operator 使用的操作手册。  
> 目标：从 issue evidence 开始，安全地跑 patch-ready flow、post-patch-check、agent patch loop、case card 和 release freeze。

> **v0.5 安装态约定：** 从 wheel 安装后优先使用
> `cirrodata-skills make --workspace /path/to/writable-state <target>`。控制面安装目录保持只读，
> run 和 repo index 写入操作者指定的 workspace。执行前可运行 `cirrodata-skills validate`；
> 支持边界与发布核对项分别见 `docs/compatibility-matrix.md` 和 `docs/release-checklist.md`。

> 用户级 wheel 安装会把控制面数据放入 `site.getuserbase()/share/cirrodata-skills`；CLI 会自动
> 定位该目录，不需要手工设置 `CIRRODATA_SKILLS_ROOT`。发布 smoke 必须覆盖这一布局。

> **其他 Agent 的显式安装：** 对支持目录式 `SKILL.md` 的 Agent，可运行
> `cirrodata-skills install-skills --runtime generic --target /path/to/agent/skills`。
> `generic` 只复制标准 Skill，不注入运行时专属元数据；使用
> `cirrodata-skills doctor --agent-runtime generic --generic-skills-root /path/to/agent/skills`
> 检查安装结果。该档位不等同于目标 Agent 已通过兼容性验证。

> **源码 checkout 路径约定：** 当前 Makefile 默认把每次运行写入 `.skill-runs/runs/<RUN_ID>/`。本文后续出现的 `.skill-runs/<artifact>` 是 v0.1 逻辑路径；执行命令时应使用 `$RUN_DIR/<artifact>`。建议在一次问题处理开始时固定：
>
> ```bash
> export RUN_ID=issue-1234-attempt-1
> export RUN_DIR="$PWD/.skill-runs/runs/$RUN_ID"
> export CIRRODATA_REPO=/Users/kingstar158/workspace/doris/doris
> export BASE_REF=origin/branch-3.1
> ```
>
> 高层 Make workflow 会自动创建 `run-manifest.json` 和 `artifact-inventory.json`。分步执行时先运行 `make init-run`，结束后运行 `make snapshot-run` 和 `make verify-run`。

## 0. 总体原则

不要把这套流程理解成“Agent 自动修 bug”。正确理解是：

```text
Agent 可以辅助分析和生成 patch，但必须受到 evidence gate、manifest、测试、失败分析和人工 review 控制。
```

任何时候，只要出现以下情况，都不能标记为 fully validated：

```text
没有真实 changed files
没有 targeted regression candidates
selected tests 失败
regression environment_missing
failure analyzer 报 failure / blocked
agent patch loop 输出 validation_incomplete / blocked / failed
```

## 1. 如何从 issue evidence 开始

### 1.1 准备 evidence 文件

建议放在：

```text
.skill-runs/manual-evidence/
```

示例：

```bash
mkdir -p .skill-runs/manual-evidence

cat > .skill-runs/manual-evidence/issue-evidence.md <<'EOF'
# Issue Evidence

描述问题现象、版本、配置、触发条件、expected/actual 差异。
EOF

cat > .skill-runs/manual-evidence/repro.sql <<'EOF'
-- 最小复现 SQL
select ...;
EOF

cat > .skill-runs/manual-evidence/expected.txt <<'EOF'
<expected result>
EOF

cat > .skill-runs/manual-evidence/actual.txt <<'EOF'
<actual result>
EOF
```

### 1.2 导入 issue evidence

```bash
make import-issue-evidence \
  ISSUE_EVIDENCE=.skill-runs/manual-evidence/issue-evidence.md \
  REPRO_SQL=.skill-runs/manual-evidence/repro.sql \
  EXPECTED_RESULT=.skill-runs/manual-evidence/expected.txt \
  ACTUAL_RESULT=.skill-runs/manual-evidence/actual.txt
```

检查：

```bash
grep -n "imported_from_issue" -A10 .skill-runs/evidence.yaml
```

如果这里没有 imported evidence，不能进入 patch-ready flow。

### 1.3 记录 issue before/after observation

在补丁应用前后分别保存 JSON；两个文件必须使用相同 `case_id`。before 的成功复现状态为 `reproduced`，after 的修复确认状态为 `resolved`：

```json
{
  "phase": "before",
  "case_id": "issue-1234",
  "status": "reproduced",
  "command": "mysql ... < repro.sql",
  "expected": "original failure is observable",
  "actual": "ERROR ...",
  "evidence_refs": ["before.log"]
}
```

after 文件使用相同字段，把 `phase` 改为 `after`、`status` 改为 `resolved`，并记录修复后的实际结果。执行测试时传入：

```bash
make run-selected-tests \
  ISSUE_REPRODUCTION_BEFORE=/path/to/before.json \
  ISSUE_REPRODUCTION_AFTER=/path/to/after.json
```

只提供其中一个文件会直接失败；两个文件都不提供时允许完成 required tests，但 verifier 只会输出 `contractually_verified`，commit planner 不会签发 token。

## 2. 如何跑 patch-ready-flow

```bash
make cirrodata-patch-ready-flow \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="真实 issue 描述"
```

主要产物：

| 文件 | 用途 |
|---|---|
| `.skill-runs/evidence.yaml` | 原始 evidence |
| `.skill-runs/context-pack/context-pack.json` | 上下文包 |
| `.skill-runs/patch-plan.json` | patch permission 与 plan |
| `.skill-runs/spec-change/spec-change.json` | 变更说明 |
| `.skill-runs/patch-apply/patch-edit-manifest.json` | allowed files / required tests |
| `.skill-runs/agent-patch-loop/patch-instructions.md` | Candidate Patch Skill 的受控输入 |

判断是否允许生成候选 patch：

```bash
python3 scripts/agent_patch_loop.py \
  --output-dir "$RUN_DIR/agent-patch-loop" \
  --force
```

日常启动先运行 `cirrodata-skills doctor --repo ... --base-ref ...`。已有 run 或中断恢复时运行
`cirrodata-skills status --workspace ... --run-id ...`，每次只执行它输出的一条下一命令，再重新查询状态。
只有需要审核 blocker 或 token 时才打开它标识的权威报告。

如果状态进入 Candidate 生成，统一入口会给出 prepare/finalize/repair 动作。Candidate Attempt 必须绑定当前 manifest 与输入哈希，`doris-candidate-patch` Skill 只在当前 run 的 `candidate/` 目录生成 proposal draft 与 unified diff。目标 Doris 工作区在 executor token 被人工审核并实际提供前必须保持不变；旧 run 候选和目标 issue 的历史修复不得作为输入。新 draft 必须显式声明 modification-to-semantic 与 semantic-to-test 对应。输出 `review_executor` 才能继续；输出 `repair_once` 时只允许打开唯一的 attempt #2，禁止直接覆盖候选。repair 准备文件会列出允许处理的失败类别和 blocker code；只能修改 Candidate 两项产物。定位/Manifest、环境、lineage/策略问题以及 executor 后的编译/测试失败均不得触发该 repair。

受控执行统一 diff 时，先运行 `make patch-executor-preflight PATCH_INPUT=/path/to/reviewed.patch RUN_ID=<run-id>`。Executor 必须读取同一 run 中状态为 `ready_for_review` 的 proposal 和 `passed` 的质量报告。人工核对报告中的文件列表、四项绑定哈希和 approval token 后，再运行 `make patch-executor-apply` 并显式传入该 token。token 不匹配、质量报告变化、仓库状态漂移或目标文件已有本地修改时，执行器必须停止；不要通过手工参数绕过这些门禁。

验证并提交后，执行 `make delivery-status ... DELIVERY_STATE=committed_local` 收口。只有确实发生个人 fork 推送时才记录 `pushed_fork`；只有获得独立授权并存在上游 PR 时才记录 `submitted_upstream`。CirroData 不把 push 或社区提交隐含在 commit 动作中。

## 3. 如何跑 post-patch-check

只有当 Doris/CirroData repo 中已经有真实 patch diff 时，才应该跑 post-patch-check。

先确认：

```bash
git -C /path/to/doris diff --name-only origin/branch-3.1...HEAD
```

如果没有输出，post-patch-check 最终应该进入：

```text
validation_incomplete_no_changed_files
```

基础命令：

```bash
make cirrodata-post-patch-check \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="真实 issue 描述"
```

真实 issue 推荐准备 targeted regression candidates：

```text
.skill-runs/manual-evidence/regression-candidates.txt
```

内容示例：

```text
regression-test/suites/nereids_rules_p0/eager_aggregate/push_down_count_distinct_through_join_one_side.groovy
regression-test/suites/nereids_rules_p0/eager_aggregate/push_down_aggr_distinct_through_join_one_side_cust.groovy
```

运行：

```bash
make cirrodata-post-patch-check \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="真实 issue 描述" \
  REGRESSION_CANDIDATES_FILE=.skill-runs/manual-evidence/regression-candidates.txt
```

如果当前 Makefile 尚未支持 `REGRESSION_CANDIDATES_FILE`，可以手动执行：

```bash
python3 scripts/collect_regression_evidence.py \
  --repo-dir /path/to/doris \
  --context-pack "$RUN_DIR/context-pack/context-pack.json" \
  --candidates-file .skill-runs/manual-evidence/regression-candidates.txt \
  --output-dir "$RUN_DIR/post-patch-evidence-candidates" \
  --output-evidence "$RUN_DIR/post-patch-evidence.yaml" \
  --max-candidates 5 \
  --runner-cmd 'bash run-regression-test.sh --run -d {suite_dir} -s {suite_name}' \
  --timeout-sec 1800 \
  --force
```

主要产物：

| 文件 | 用途 |
|---|---|
| `.skill-runs/changed-files.txt` | 本次 diff 文件列表 |
| `.skill-runs/selected-tests.md/json` | 测试选择结果 |
| `.skill-runs/test-runs/test-execution-report.md/json` | selected tests 执行报告 |
| `.skill-runs/post-patch-evidence.yaml` | post-patch regression evidence |
| `.skill-runs/post-patch-evidence-candidates/regression-batch-execution-report.md/json` | regression 运行矩阵 |
| `.skill-runs/pr-check-report.md` | PR readiness |
| `.skill-runs/failure-analysis.md/json` | 失败/验证不完整分析 |
| `.skill-runs/patch-plan.md/json` | post-patch patch plan |

## 4. 如何看 agent_patch_loop 状态

```bash
python3 scripts/agent_patch_loop.py \
  --output-dir "$RUN_DIR/agent-patch-loop" \
  --force \
  --strict
```

| 状态 | 含义 | 操作建议 |
|---|---|---|
| `ready_for_human_or_agent_patch` | pre-patch gate 通过，可按 manifest 生成 patch | 可以继续，但必须人工 review |
| `validation_incomplete_no_regression_candidates` | selected tests 已通过或可用，但没有 regression candidates | 补 targeted regression candidates |
| `validation_incomplete_no_changed_files` | post-patch 阶段没有真实 changed files | 先生成真实 patch diff，或切回 pre-patch plan |
| `validation_failed_needs_analysis` | 测试、regression 或环境失败 | 停止，先看 failure-analysis |
| `blocked_no_patch_permission` | patch gate 不允许 | 停止，补 evidence / tests / changed files |
| `blocked_missing_evidence` | 缺少 evidence | 停止，导入或生成 evidence |
| `blocked_no_allowed_files` | 没有允许修改文件 | 停止，重新生成 manifest |
| `blocked_file_scope_conflict` | 文件范围冲突 | 停止，人工审查 manifest |

当 `patch-edit-manifest.json` 中 `localization.decision` 为 `ambiguous` 时，`allowed_files`
会保持为空。先查看 `patch-apply-plan.md` 中的候选组，再选择一个组重新生成：

```bash
make apply-patch-plan \
  RUN_ID=<run-id> \
  LOCALIZATION_GROUP=<reviewed-group-id>
```

该选择只解除定位歧义，不产生新的 approval token，也不允许合并多个候选组。

可以继续生成/审查 patch 的状态只有：

```text
ready_for_human_or_agent_patch
```

可以继续补验证材料、但不能 fully validated 的状态：

```text
validation_incomplete_no_regression_candidates
validation_incomplete_no_changed_files
```

必须停止的状态：

```text
validation_failed_needs_analysis
blocked_no_patch_permission
blocked_missing_evidence
blocked_no_allowed_files
blocked_file_scope_conflict
```

### 声明兼容性编译调整

如果定向验证必须保留一个不属于 Candidate 的本地兼容性编译调整，可由人工创建
`cirrodata.repository-drift-declaration/v1` JSON，并通过
`REPOSITORY_DRIFT_DECLARATION=/absolute/path/declaration.json make patch-verifier` 导入。每个条目必须绑定
文件路径、Executor 时的 SHA-256、当前 SHA-256、原因和 reviewer。声明不能覆盖 Candidate patch 文件，
也不能掩盖任何未声明的 worktree 变化；不满足任一条件时仍输出 `repository_drifted`。

## 5. 如何生成 case card

```bash
make cirrodata-case-card-full \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="真实 issue 描述"
```

检查重点：

```bash
grep -n "Final decision\|Post-patch validation\|Agent patch loop status\|Tests run" -A12 .skill-runs/case-card.md
```

重点看：`Final decision`、`Selected tests status`、`Failure analysis status`、`Agent patch loop status`、`Tests run`、`Regression candidates matrix`。

case card 是归档材料，不是继续 patch 的依据。继续 patch 以 `agent_patch_loop.py` 当前状态为准。

## 6. 如何 freeze release

```bash
make freeze-workflow-release \
  RELEASE_ID=2026-07-14-workflow-v0.1 \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="真实 issue 描述"
```

产物：

```text
.skill-runs/releases/<RELEASE_ID>/
  workflow-acceptance.md
  release-manifest.json
  script-versions.md
  source-sha256.txt
  case-card.md
  case-card.yaml
  selected-tests.md
  selected-tests.json
  test-execution-report.md
  test-execution-report.json
  pr-check-report.md
  patch-plan.md
  patch-plan.json
  failure-analysis.md
  failure-analysis.json
  loop-state.json
  agent-next-actions.md
  post-patch-evidence.yaml
  post-patch-regression-report.md
  post-patch-regression-report.json

.skill-runs/releases/<RELEASE_ID>.tar.gz
.skill-runs/releases/<RELEASE_ID>.tar.gz.sha256
```

查看验收结果：

```bash
cat .skill-runs/releases/<RELEASE_ID>/workflow-acceptance.md
cat .skill-runs/releases/<RELEASE_ID>/release-manifest.json
```

## 7. 常见问题

### 7.1 为什么 selected tests passed，但 final decision 不是 passed？

因为 selected tests 只是部分验证。真实数据库内核 wrong-result / planner / BE 执行问题通常还需要 regression evidence。没有 regression candidates 时，状态应是 `validation_incomplete_no_regression_candidates`。

### 7.2 为什么没有 changed files 会阻塞 post-patch？

post-patch validation 的前提是已经有 patch diff。没有 changed files，系统无法判断 patch 是否真的被验证。此时状态应是 `validation_incomplete_no_changed_files`。

### 7.3 environment_missing 能不能继续 patch？

不能直接据此继续 patch。应先判断是本地 Doris regression 环境问题，还是测试确实暴露了外部依赖问题。

### 7.4 no_candidates 是失败吗？

不是 source failure，但表示验证不完整。不能标记 fully validated。

### 7.5 case card 里有 warning，是否表示失败？

不一定。要看 warning 类型。如果是 `validation incomplete`，说明还需要补验证材料；如果是 selected test failure 或 real regression failure，则必须停止分析。

## English Quick Guide

### Start from issue evidence

Prepare `issue-evidence.md`, `repro.sql`, `expected.txt`, and `actual.txt`, then run `make import-issue-evidence`.

### Run patch-ready flow

```bash
make cirrodata-patch-ready-flow CIRRODATA_REPO=<repo> BASE_REF=<base> QUERY="<issue>"
```

### Run post-patch check

Only run it after a real patch diff exists:

```bash
make cirrodata-post-patch-check CIRRODATA_REPO=<repo> BASE_REF=<base> QUERY="<issue>"
```

### Check agent loop state

```bash
python3 scripts/agent_patch_loop.py --output-dir "$RUN_DIR/agent-patch-loop" --force --strict
```

Continue only when the state is `ready_for_human_or_agent_patch`. Do not mark a patch fully validated if the state is `validation_incomplete_no_regression_candidates` or `validation_incomplete_no_changed_files`.

### Freeze release

```bash
make freeze-workflow-release RELEASE_ID=<release-id> CIRRODATA_REPO=<repo> BASE_REF=<base> QUERY="<issue>"
```
