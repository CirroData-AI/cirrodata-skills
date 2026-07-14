# Workflow Acceptance Template / 工作流验收记录模板

> 使用场景：每次完成一次 Agent workflow 验证、真实 issue 验证、patch-ready flow 验收或 post-patch 验证后，都应生成一份验收记录。  
> 推荐由 `make freeze-workflow-release` 自动生成，再由人工补充说明。

## 1. Release 信息

| 字段 | 内容 |
|---|---|
| Release ID | `<YYYY-MM-DD-workflow-vX.Y>` |
| 项目 | `cirrodata-skills` |
| 验收类型 | `workflow_control_plane` / `real_issue_validation` / `post_patch_validation` |
| 日期 | `<YYYY-MM-DD>` |
| 执行人 | `<name>` |
| Doris/CirroData repo | `<repo path>` |
| Base ref | `<origin/branch-3.1>` |
| Query / Issue | `<issue title or validation query>` |

## 2. 验收目标

本次验收目标：

```text
<说明本次是验证控制面、真实 issue、patch-ready flow、还是 post-patch validation。>
```

不要混淆以下两类结论：

```text
控制面验收通过 ≠ 真实 patch fully validated
```

## 3. 输入材料

| 输入 | 路径 | 是否存在 | 说明 |
|---|---|---|---|
| 原始 evidence | `.skill-runs/evidence.yaml` | `<yes/no>` | issue/CI/manual/reproduced evidence |
| context pack | `.skill-runs/context-pack/context-pack.json` | `<yes/no>` | Agent 可读上下文 |
| spec change | `.skill-runs/spec-change/spec-change.json` | `<yes/no>` | 变更意图 |
| patch manifest | `.skill-runs/patch-apply/patch-edit-manifest.json` | `<yes/no>` | allowed files / required tests |
| changed files | `.skill-runs/changed-files.txt` | `<yes/no>` | post-patch diff 输入 |
| targeted regression candidates | `<path>` | `<yes/no>` | 真实 issue 推荐提供 |

## 4. 执行命令

### 4.1 Patch-ready flow

```bash
make cirrodata-patch-ready-flow \
  CIRRODATA_REPO=<repo> \
  BASE_REF=<base-ref> \
  QUERY="<query>"
```

### 4.2 Post-patch check

```bash
make cirrodata-post-patch-check \
  CIRRODATA_REPO=<repo> \
  BASE_REF=<base-ref> \
  QUERY="<query>"
```

如需指定 regression candidates：

```bash
make cirrodata-post-patch-check \
  CIRRODATA_REPO=<repo> \
  BASE_REF=<base-ref> \
  QUERY="<query>" \
  REGRESSION_CANDIDATES_FILE=.skill-runs/manual-evidence/regression-candidates.txt
```

### 4.3 Agent patch loop

```bash
python3 scripts/agent_patch_loop.py \
  --output-dir .skill-runs/agent-patch-loop \
  --force \
  --strict
```

### 4.4 Case card

```bash
make cirrodata-case-card-full \
  CIRRODATA_REPO=<repo> \
  BASE_REF=<base-ref> \
  QUERY="<query>"
```

### 4.5 Freeze release

```bash
make freeze-workflow-release \
  RELEASE_ID=<release-id> \
  CIRRODATA_REPO=<repo> \
  BASE_REF=<base-ref> \
  QUERY="<query>"
```

## 5. 结果摘要

| 检查项 | 状态 | 说明 |
|---|---|---|
| evidence preserved | `<pass/fail>` | 原始 evidence 是否保留 |
| post-patch evidence isolated | `<pass/fail>` | 是否写到 post-patch evidence |
| selected tests | `<passed/failed/not_run>` | selected tests 执行情况 |
| regression evidence | `<passed/no_candidates/environment_missing/failed>` | post-patch regression 结果 |
| PR check | `<ready/needs_human_review/needs_changes/blocked>` | PR readiness |
| failure analysis | `<ok/warning/failure/blocked>` | 失败分析 |
| agent loop status | `<status>` | 最终状态 |
| case card | `<generated/missing>` | 是否归档 |
| release freeze | `<generated/missing>` | 是否固化 |

## 6. Agent loop 状态解释

| 状态 | 解释 | 决策 |
|---|---|---|
| `ready_for_human_or_agent_patch` | pre-patch gate 通过，可以按 manifest 生成/审查 patch | 可继续，但需人工 review |
| `validation_incomplete_no_regression_candidates` | selected tests 可能通过，但没有 regression candidates | 不能 fully validated，需补 regression |
| `validation_incomplete_no_changed_files` | post-patch 检查没有真实 changed files | 不能 fully validated，需真实 diff |
| `validation_failed_needs_analysis` | 测试或 regression 失败 | 停止，先分析 |
| `blocked_no_patch_permission` | patch gate 未通过 | 停止 |
| `blocked_no_allowed_files` | 没有允许修改的文件 | 停止 |
| `blocked_file_scope_conflict` | 文件范围冲突 | 停止 |

## 7. 验收结论

选择一个：

```text
accepted
accepted_with_known_limits
validation_incomplete
rejected
blocked
```

结论说明：

```text
<说明为什么通过、为什么有已知限制、为什么阻塞或拒绝。>
```

## 8. 已知限制

1. `<limit 1>`
2. `<limit 2>`
3. `<limit 3>`

## 9. 下一步动作

1. `<next action 1>`
2. `<next action 2>`
3. `<next action 3>`

## English Summary Template

### Acceptance Goal

`<Describe whether this is a workflow-control-plane validation or a real issue validation.>`

### Final Decision

`<accepted / accepted_with_known_limits / validation_incomplete / rejected / blocked>`

### Key Result

`<Summarize selected tests, regression evidence, failure analysis, agent loop state, and case-card status.>`

### Known Limits

`<List limitations clearly.>`
