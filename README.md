# CirroData Skills

[![Release](https://img.shields.io/github/v/release/CirroData-AI/cirrodata-skills)](https://github.com/CirroData-AI/cirrodata-skills/releases/latest)
[![CI](https://github.com/CirroData-AI/cirrodata-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/CirroData-AI/cirrodata-skills/actions/workflows/ci.yml)

CirroData Skills 帮助 CirroData / Apache Doris 内核开发者处理工单。给 Agent 一份核实过的问题描述和对应版本的源码，它可以查找相关实现和测试、生成候选补丁，并记录每一步使用的证据。

当前稳定版本为 **0.19.0**，2026-11-27 发布。只读调查发现新的修改职责后，可在原工单提交范围提案，经独立审查后进入修复流程。团队下载、安装或回退请使用[稳定版发布说明](docs/v0.19.0-release-notes.md)。

第一次使用可从[快速开始](#快速开始)进入。接手已有工单见[恢复任务](#恢复任务)，评估分支适用性见[已验证范围](#已验证范围)。历史版本见[版本目录](docs/releases/README.md)。

## 快速开始

### 1. 安装并检查版本

准备 Python 3.10–3.14、Git 和 GNU Make。在 wheel 所在目录创建并激活独立环境。

```bash
python3 -m venv .venv-cirrodata
. .venv-cirrodata/bin/activate
```

从正式 Release 下载 wheel 并核对校验值。[v0.19.0 Release](https://github.com/CirroData-AI/cirrodata-skills/releases/tag/v0.19.0) · [安装与回退](docs/v0.19.0-release-notes.md)

```bash
python3 -m pip install ./cirrodata_skills-0.19.0-py3-none-any.whl

cirrodata-skills --version
cirrodata-skills validate
```

安装成功后，`--version` 显示产品版本，`validate` 校验包内的五个 Skill。安装包内含 CLI、脚本和工作流，可直接用于下一步的 Skill 安装。

### 2. 安装到使用的 Agent

只执行与你的 Agent 匹配的一行。已有同名 Skill 时，先核对目标目录和版本，确认替换后再加 `--force`。

| Agent | 安装命令 | 安装方式 |
| --- | --- | --- |
| Codex | `cirrodata-skills install-skills --runtime codex` | 链接到当前安装包 |
| Hermes | `cirrodata-skills install-skills --runtime hermes` | 复制到 Hermes 的 Skill 目录 |
| Claude Code | `cirrodata-skills install-skills --runtime claude-code` | 复制到 Claude Code 的 Skill 目录 |
| 其他支持 `SKILL.md` 的 Agent | `cirrodata-skills install-skills --runtime generic --target /path/to/agent/skills` | 复制到显式指定的目录，由团队在该 Agent 内确认能发现并调用 Skill |

### 3. 绑定一张工单

准备干净的 Doris 工作树，将 HEAD 对齐用于验证的基线。工单数据放在独立、可持久保存的工作区。一个工作区可管理多个任务，每次绑定使用唯一的 `RUN_ID`，并行修复各用独立工作树。

```bash
export CIRRODATA_REPO=/path/to/clean/doris-worktree
export CIRRODATA_WORKSPACE=/path/to/cirrodata-workspace
export BASE_REF=origin/branch-3.1
export RUN_ID=issue-12345-v1
```

完整环境诊断会检查 JDK 17。将下列路径换成实际安装位置，使 `JAVA_HOME` 和命令行的 `java` 指向同一版本。如果上一步选了 generic，在诊断命令末尾加上 `--agent-runtime generic --generic-skills-root /path/to/agent/skills`。

```bash
export JAVA_HOME=/path/to/jdk-17
export PATH="$JAVA_HOME/bin:$PATH"
cirrodata-skills doctor --repo "$CIRRODATA_REPO" --base-ref "$BASE_REF"
```

新工作区先用 `project configure` 保存源码路径和基线。已有配置的工作区从 `issue draft` 开始。以下以聚合查询少返回一组为例。把示例编号、SQL 文件、观察结果和 Doris 版本换成工单事实。其他日志或数据文件可逐一用 `--attachment` 附上。[问题描述模板](docs/issue-description-template.md)

```bash
cirrodata-skills project configure
cirrodata-skills issue draft \
  --issue-ref 'issue-12345' --problem-type wrong_result --validation-purpose real_issue \
  --description '聚合查询少返回一组' --reproduction-file /path/to/repro.sql \
  --actual '只返回 A 组' --expected '输入中 A、B 两组都应返回' \
  --doris-version '3.1.1' --bind
cirrodata-skills tasks resume
```

绑定成功后会看到 `Repair-cycle input ready`。首次恢复可能同时显示 `inputs_bound` 和 `input_blocked`。若提示尚未选择工作流，表示材料已绑定，下一步由操作者选择调查或补丁准备。此时 `next_command` 可以为空，可按下一节让 Agent 先做只读调查。

若草稿尚未绑定，用 `issue check` 查看缺项，通过 `issue update --bind` 补齐。已有自动化可沿用 `bootstrap` 直接绑定审核过的输入。[工单操作指南](docs/operator-guide.md)

### 4. 让 Agent 接手

在 Codex 中调用 `$doris-repair-cycle`，在 Hermes 中调用 `/doris-repair-cycle`。把工作区、RUN_ID 和 Doris 工作树的实际值一并交给 Agent。

> 使用 doris-repair-cycle 接手工单 issue-12345-v1。工作区在〔工作区路径〕，Doris 工作树在〔源码路径〕。先做只读调查，列出相关源码和测试位置，并指出还缺哪些证据。

只需定位问题时，先绑定输入、源码版本和索引，再生成首轮调查报告。继续读源码或交接调查时，保留原报告及其 SHA-256。报告中的片段能支持或排除具体解释，运行时根因仍需实测。[只读调查与恢复](skills/doris-repair-cycle/references/read-only-investigation.md)

## 恢复任务

在新终端重新激活安装环境，并设好原工作区路径。`tasks list --handoff` 列出该工作区的工单和可复制的恢复命令。选中一项后，把示例编号换成列表中的 RUN_ID。

```bash
cirrodata-skills tasks list --workspace "$CIRRODATA_WORKSPACE" --handoff
cirrodata-skills tasks resume --workspace "$CIRRODATA_WORKSPACE" --run-id issue-12345-v1
```

恢复时会复核已绑定的源码和输入。若发现漂移，先按输出核对原材料。需要反馈流程问题时，`tasks diagnose` 提供阶段、阻断计数等脱敏摘要。原始输入保存在 `inputs/<RUN_ID>/`，运行报告和审批记录在 `runs/<RUN_ID>/`。[恢复与诊断](docs/operator-guide.md#4-中断后恢复)

## 修复链路

| 阶段 | 产物及进入下一步的条件 |
| --- | --- |
| 定位与规划 | 从绑定证据、源码和索引生成 Patch Plan、Context Pack 和 Manifest。Manifest 列出候选可改的文件及必须执行的测试。 |
| 范围提案 | 调查发现确有修改职责的新文件时，可在原工单提出范围。独立审批后，原生入口将获审文件和断言写入该工单的 Manifest。[范围审查](docs/v0.19.0-scope-review.md) |
| 生成候选 | Agent 在本次运行目录写入补丁和修改说明。符合条件的执行前质量问题限修订一次。 |
| 应用与验证 | 操作者审核并授权 Patch Executor 后，才可把补丁应用到 Doris 工作树。定向测试通过但缺少修复前后对照时，状态为 `contractually_verified`。 |
| 本地交付 | 同一回归测试在修复前失败、修复后通过，且验证证据与此次补丁和运行环境匹配，才可确认 `issue_verified`。本地提交需另行审批，推送和上游 PR 也各需授权。 |

默认入口 `doris-repair-cycle` 编排上述流程。`doris-candidate-patch` 可单独生成候选。已绑定的旧流程仍可显式调用 `doris-patch-plan`、`doris-context-pack`、`doris-regression-evidence`。[Skill 清单](skills/skill-product.yaml) · [质量与交付契约](docs/candidate-quality-and-delivery-contract.md)

## 已验证范围

| 要判断什么 | 已有证据 |
| --- | --- |
| Doris 分支 | `branch-3.1` 有真实案例及六域定位回归。4.0.8、4.1.4.1 的结论限于记录中的提交、平台与场景。Doris `main` 尚无兼容资格。[兼容矩阵](docs/compatibility-matrix.md) |
| 运行环境 | Linux CI 覆盖 Python 3.10–3.14、打包与安装检查。macOS 有本地 Doris 回放记录。具体运行环境和案例见[案例目录](examples/case-catalog.yaml)。 |
| v0.19.0 范围审查与实际回归 | 三类已知工单的提案通过独立审核。FE #68716 与 BE #68715 在准确基线取得修前失败、修后通过，并达到 `issue_verified`。固定九例首轮完整命中 8/9。[正式验收](docs/v0.19.0-release-acceptance.md) |
| v0.18.0 定位效果 | 冻结的 20 例中有 12 例可独立配对评分。固定原九例首轮完整命中 8/9。存储／恢复和权限／事务各仅 1 例可评分。#66024 缺少历史配对证据，该例定位质量仍未验证。[正式验收](docs/v0.18.0-release-acceptance.md) |

## 本仓库开发

在控制面源码仓库根目录运行以下命令。需要 AST 增强索引时，可一并安装 `ast` 可选依赖。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
make validate-skills PYTHON=.venv/bin/python
make test PYTHON=.venv/bin/python
make evaluate-localization-non-regression PYTHON=.venv/bin/python
```

| 修改内容 | 到哪里看 |
| --- | --- |
| CLI 与流程编排 | [CLI 实现](https://github.com/CirroData-AI/cirrodata-skills/tree/main/cirrodata_skills) · [阶段脚本](scripts/) · [工作流说明](workflows/) |
| Skill、定位规则与产物格式 | [Skill 指令](skills/) · [领域规则](knowledge-map/) · [产物 Schema](schemas/) |
| 测试与离线评估 | [自动化测试](https://github.com/CirroData-AI/cirrodata-skills/tree/main/tests) · [评估目录](https://github.com/CirroData-AI/cirrodata-skills/tree/main/evaluation) · [定位规则治理](docs/localization-governance.md) |
| 发布和历史决策 | [发布证据](release/) · [版本变更](CHANGELOG.md) · [按版本查工程记录](docs/archive/README.md) |

[模块架构](docs/architecture.md)展示 CLI、工作区、Doris 工作树和离线评估之间的数据流。日常操作和各版说明见[文档首页](docs/README.md)。
