# CirroData 操作指南

安装步骤见 [README](../README.md#快速开始)。本指南适用于 wheel 和源码安装；运行状态写入
操作者指定的 workspace。CLI 自动定位控制面，无需设置 `CIRRODATA_SKILLS_ROOT`。

## 1. 确认支持范围并准备问题

`branch-3.1` 有已验收的定位回归集。4.0 和 4.1 的资格限于兼容矩阵中列出的具体提交、环境和场景；Doris `main` 尚无整分支资格。
`doctor` 成功只表示其检查的安装、仓库或环境条件满足要求，不代表目标分支的定位规则、测试与
修复链路已适配。详细边界见 [兼容矩阵](compatibility-matrix.md)。

从 [问题描述模板](issue-description-template.md) 复制内容，填写现象、预期结果和复现步骤。
SQL、日志可放在单独文件中；截图应附上可复制的 SQL 和错误文本。未知信息标记为“待确认”，
不要把猜测填成根因。内部编号注明“内部”，避免与社区 issue 混淆。

## 2. 准备独立目录

0.12.0 入口可先保存一次项目路径与基线，再直接用问题事实生成草稿和绑定输入：

```bash
cirrodata-skills project configure
cirrodata-skills issue draft --problem-type wrong_result --validation-purpose real_issue \
  --description '已审核的问题描述' --reproduction-file /path/to/repro.sql \
  --actual '实际结果' --expected '预期结果' --doris-version '3.1' --bind
cirrodata-skills tasks list
cirrodata-skills tasks resume
cirrodata-skills tasks diagnose
```

`--bind` 只对没有事实或类型化证据缺口的草稿自动绑定；信息不足时可用 `issue check` 查看缺口、
`issue update --bind` 补齐。该入口仍要求干净 checkout；`tasks resume` 重新检查原绑定。
任务列表还显示问题类型和验证用途，避免把历史回放、受控场景或分支资格误报成 held-out。
历史回放和分支资格用 `--evidence-kind baseline_commit` 确认已绑定基线；LOAD、崩溃、性能和功能
问题使用相应 evidence kind 声明人工审阅过的复现命令、日志、profile 或设计材料。任务列表包含
issue 标识、问题摘要、更新时间、阶段和下一步，并按最近更新优先排列；它只
扫描指定 workspace。项目配置和问题草稿均经过版本化 Schema 校验，附件复制失败不会留下
可被误绑定的半成品草稿。上述新命令读取已显式设置的 `CIRRODATA_WORKSPACE`、`RUN_ID`、
`CIRRODATA_REPO` 和 `BASE_REF`；变量缺失时对应参数仍是必填项。
需要协助诊断操作流程时运行 `tasks diagnose`。其 JSON 只包含分类、缺口数量、当前阶段、blocker
计数、草稿修订次数和绑定耗时，不包含问题正文、issue 编号、仓库路径和附件名；对外分享前仍应复核。
以下手工 bootstrap 步骤继续可用，且是已发布 0.10.1 的操作方式。

替换示例路径，选择 HEAD 与基线一致的干净 Doris checkout。有开发修改时另行准备独立 worktree，
保留已有修改。控制面、Doris 仓库和 workspace 应相互独立。

```bash
export CIRRODATA_REPO=/path/to/clean/doris-worktree
export CIRRODATA_WORKSPACE=/path/to/writable/cirrodata-workspace
export RUN_ID=issue-1234-v1
export BASE_REF=origin/branch-3.1
export RUN_DIR="$CIRRODATA_WORKSPACE/runs/$RUN_ID"

cirrodata-skills doctor --repo "$CIRRODATA_REPO" --base-ref "$BASE_REF"
mkdir -p "$CIRRODATA_WORKSPACE/inputs/$RUN_ID"
```

将填写好的模板保存为 `$CIRRODATA_WORKSPACE/inputs/$RUN_ID/issue.md`，本次明确提供的附件也放入
该目录。不要复用其他 run 的证据或历史修复补丁。构建与回归需要 JDK 时，按诊断提示配置真实路径。

## 3. 绑定输入并启动

```bash
cirrodata-skills bootstrap \
  --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID" \
  --repo "$CIRRODATA_REPO" --base-ref "$BASE_REF" \
  --query '已审核的问题摘要，包含实际结果和预期结果' \
  --evidence "$CIRRODATA_WORKSPACE/inputs/$RUN_ID/issue.md"

cirrodata-skills status --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
```

有单独附件时，每个文件增加一次 `--evidence /absolute/path/to/file`。bootstrap 绑定文件哈希；
绑定成功不代表证据完整或允许修改源码。信息不足时按 status 提示调查或补齐。
不要编辑已绑定文件后继续旧预测；保留旧 run，并为变化的输入建立新 run。

Codex 中调用 `$doris-repair-cycle`，Hermes 中调用 `/doris-repair-cycle`，提供 workspace、RUN_ID
和仓库路径。每次只执行 status 返回的下一条命令，再查询 status。阶段命令经
`cirrodata-skills make --workspace ...` 进入控制面，不需要直接调用内部 Python 脚本。

## 4. 中断后恢复

保留原来的 workspace、RUN_ID、仓库和基线，先验证已有绑定：

```bash
cirrodata-skills bootstrap-check \
  --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID" \
  --repo "$CIRRODATA_REPO" --base-ref "$BASE_REF"
cirrodata-skills status --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
```

`status` 是只读入口，显示阶段、阻断原因、报告位置和下一步。绑定检查失败时先处理报告指出的
漂移，不要通过重复 bootstrap 覆盖历史记录。通过后按当前阶段恢复，无需重跑已完成阶段。

## 5. 审核和验证

| 当前情况 | 处理方式 |
|---|---|
| 定位存在歧义 | 审核报告中的候选组，选择一个组，保持可编辑范围受限 |
| Candidate 可以生成 | 按 Manifest 生成 proposal 与 diff，审核修改与 regression test 的对应关系 |
| `review_executor` | 审核文件范围、输入哈希和 token，再授权 apply |
| `repair_once` | 只允许一次执行前修复，保留第一次预测和候选 |
| 环境缺失或部署不匹配 | 修复环境并重新验证绑定，保持环境阻断状态 |
| 编译或执行后测试失败 | 分析失败证据，不能触发自动源码重写 |
| `contractually_verified` | 补齐 issue 验证证据，尚不能认定 issue 已修复 |
| `issue_verified` | 按状态进入提交计划与独立人工审核 |

真实修复验证需要同一 regression test 的 fail-before/pass-after 证据，以及源码、补丁、日志和部署
信息绑定。selected tests 通过或 case card 生成均不能替代该验证。
需要兼容性编译调整时，使用人工审核的 `repository-drift-declaration` 契约，按当前阶段导入；
声明不能覆盖 Candidate 文件或隐瞒其他工作树变化。

默认交付终点为 `committed_local`；push、上游 PR 和产品发布分别按已有授权流程执行。
产品版本发布见 [发布运行手册](release-operator-runbook.md)。

## 6. 反馈问题

提供产品版本、Doris 分支和 commit、RUN_ID、status 输出、失败阶段及明确选取的日志。
先删除密码、token 和敏感数据，不要上传整个 workspace。当前尚无自动脱敏诊断包功能。
独立 held-out 评估应在查看根因分析或修复 PR 前冻结输入与首次预测，并记录已接触的分析材料。
参与路由调整的案例只能作为 development 或修正后 qualification。

## English quick guide

Use the issue template, put explicit evidence under `WORKSPACE/inputs/RUN_ID`, then run `doctor`,
`bootstrap` and `status`. Supply attachments with separate `--evidence` arguments. Resume with
`bootstrap-check` before following the next command from `status`. Doris `branch-3.1` has qualified cases. For 4.0.8 and 4.1.4.1, check whether the specific
revision, platform and scenario match a recorded run in the [compatibility matrix](compatibility-matrix.md).
