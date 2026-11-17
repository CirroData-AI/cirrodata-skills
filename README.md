# CirroData Skills

[![Release](https://img.shields.io/github/v/release/CirroData-AI/cirrodata-skills)](https://github.com/CirroData-AI/cirrodata-skills/releases/latest)
[![CI](https://github.com/CirroData-AI/cirrodata-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/CirroData-AI/cirrodata-skills/actions/workflows/ci.yml)

面向 CirroData / Apache Doris 数据库内核研发的 Agent 修复工作流控制面。

CirroData Skills 将 issue 证据、候选补丁、可编辑文件范围、运行环境、定向测试和提交内容绑定为一条可审计链路。Agent 可以参与分析和生成补丁，但修改 Doris worktree、提交和对外发布始终经过独立人工门禁。

当前稳定版本为 **0.17.0**：证据到受审 Manifest 的闭环。
准确基线的职责、最小范围与 SQL/golden 审查受控衔接到 Manifest 和 Candidate；
增加原生 forward-only golden 顺序及条件执行阻断，保留独立 Executor 审批。
两位发布角色已明确批准准确候选，572 项测试、最终门禁及 Python 3.10–3.14 CI 通过，2026-10-30 正式发布。
本版验收为 #68716 严格 issue_verified 与 #69490 基线不适用阻断，不宣称两例修复、
新的 held-out 泛化、普遍定位精度或整分支资格，也不扩大编辑、部署或提交权限。
详见[发布说明](docs/v0.17.0-release-notes.md)和[发布验收](docs/v0.17.0-release-acceptance.md)。
使用入口见[评估操作说明](docs/evaluation-intake.md)，修复主流程沿用 [0.14.0 操作入口](docs/v0.14.0-operator-guide.md)。

0.18.0 当前为未发布的内部只读实验成果，正式发版条件仍未满足，VERSION保持0.17.0。
最新准确实现`d20e7c7b`通过**1,158项测试**、工程门禁、固定20例对照、`release-check`/`release-package`及安装包新导航与缓存恢复。见[本轮有界改进与准确内部包](evaluation/f345-navigation-20261117/README.md)。这些同名0.17.0构建只作未发布快照验收，不是已发布稳定包；远程Python3.10～3.14 CI与新双角色批准未执行。

首轮保持**8/9**，新增#50939的F1改进及原七例保留。已知无关32/84、未分类4项，保守上界**36/84**低于H1的39/84；精确比例仍待分类。固定20例文件、blob、顺序、断言、假设、目录与物理成本均与P2一致，原预算不增。#50939两份大实现正文仍deferred，8/9不是全部正文、断言覆盖或运行证明。F2原约束下诊断停止未修复；#64803后续读取不追记首轮9/9。

F3～F5现已按冻结范围补强完全限定书写调用、已观察同文件声明、可选Groovy声明定位和条件SQL形参传递，新工具对照实际读到执行helper正文；比较器原文、13项书写分支及成本保留。receiver、重载、JDBC/回调运行和独立缺陷覆盖仍未确认，不授予必要测试或编辑权限。完全未限定跨文件调用、未知导入与复杂动态语义仍是适用边界。

F6已减少导航目录输出42.46%、固定20例报告974,135 B；新实现保留全部收益、出处、身份和截断。[P2历史](evaluation/p2-catalog-efficiency-20261117/README.md)、[F1证据层次](evaluation/f1-cross-file-20261117/README.md)、[F2停止依据](evaluation/f2-first-pass-tests-20261117/README.md)与旧R3包均按准确提交保留，不转移批准或重复收尾。

后续统一按[主计划](docs/v0.18.0-evolution-plan-2026-11-16.md#current-route)和[逐项F/E/R账本](evaluation/improvement-20261117/ledger.json)推进。当前有界开发已结束，不自动重开F2或无限扩展导航。领域、helper覆盖、真实独立使用、规则外有用线索、历史缺项和整体质量证明继续并行；当前没有正式集合整体分数。内部readiness仍blocked，原0.17批准因内容变化失效；不选择正式版或rc1、不实施阈值v2。

五项旧上下文分类和#62746历史三臂评分均已完成，不重复确认；#62746三臂各0/1单列，不用于调参。F1新增四项分类与新增后续执行证据是另批待审材料，准备不等于批准；不读私有标签、不筛第三批、不启动Doris。正式0.18.0仍需原v1整个集合、六领域及独立有效性和准确候选完整发布证据，rc1须另定版本化准入。原4b13e25的0.56失败和各阶段停止记录保留。

> CirroData Skills 不是无人值守的内核自动修复器。它提供的是人工审批、证据约束、结果可审计的修复流程。

九案例及受影响 3.1/4.0/4.1 范围回放已完成；静态回放不等于九例数据库运行。
历史 Cloud blocker accuracy 8/9、索引诊断计数及跨分支许可排列差异继续披露。
见[范围](docs/v0.17.0-scope-freeze.md)、[逐项核销](docs/v0.17.0-plan-audit.md)和
[发布验收](docs/v0.17.0-release-acceptance.md)；上一稳定版 0.16.1 保留供回滚。

它主要解决四件事：把人工确认的问题材料冻结为输入；将问题语义定位到有限源码和测试范围；
在不修改 Doris worktree 的前提下生成候选补丁；在独立授权后执行补丁、定向验证和本地交付。
默认不自动部署、提交、推送或创建上游 PR。

## 模块架构

```mermaid
flowchart TB
    entry["使用入口<br/>Codex / Hermes / Claude Code + Agent Skills"]
    cli["CLI · cirrodata_skills/<br/>问题草稿与绑定 · 任务列表与恢复 · 环境诊断"]
    control["工作流控制面 · Makefile + scripts/<br/>阶段编排 · 状态解析 · 阻断与下一步"]
    entry --> cli --> control

    subgraph repair["受约束的修复链路"]
        direction LR
        locate["定位与范围<br/>Patch Plan · 仓库索引<br/>Context Pack · Spec · Manifest"]
        candidate["Candidate<br/>候选补丁 + Quality Gate<br/>不修改 Doris 工作树"]
        executor["Patch Executor<br/>独立人工审批<br/>仅应用 Manifest 允许的文件"]
        verify["运行验证<br/>环境预检 · 精确回归<br/>同一测试 fail-before / pass-after"]
        delivery["本地交付<br/>issue_verified 后规划提交<br/>独立人工提交审批"]
        locate --> candidate --> executor --> verify --> delivery
    end

    control --> locate
    rules["声明式知识 · knowledge-map/<br/>语义规则 · 分支映射 · 测试策略"] -. "定位与测试依据" .-> locate
    contracts["契约校验 · schemas/ + artifact metadata<br/>RUN_ID · 准确基线 · 父产物哈希 · 严格 profiles"] -. "各阶段校验" .-> control
    workspace[("调用方自有 workspace<br/>冻结输入 · 索引 · 当前 run 产物<br/>审批收据 · 日志与证据包")]
    control -. "读写运行状态；安装目录只读" .-> workspace
    doris[("独立 Doris 工作树与运行环境<br/>源码 / 测试 / FE / BE")]
    doris -. "只读源码与测试证据" .-> locate
    executor -->|获批后应用补丁| doris
    doris -. "部署来源与测试观察" .-> verify
    delivery -->|获批后本地提交| doris
    replay["分支资格与回放 · cirrodata_skills/<br/>基线检查 · 场景准备 · 恢复 · 资格汇总"] -. "复用既有阶段与门禁" .-> control
    evaluation["离线评估与工程门禁 · evaluation/ + tests/<br/>冻结预测 · 隔离标签 · cohort / 非回退检查"] -. "独立评估，不向 Candidate 提供标签" .-> control

    classDef gate fill:#fff4db,stroke:#b7791f,color:#553c10
    classDef storage fill:#edf6ff,stroke:#4676a9,color:#183b56
    classDef support fill:#f3f4f6,stroke:#7b8492,color:#293241
    class executor,delivery gate
    class workspace,doris storage
    class rules,contracts,replay,evaluation support
```

实线表示主流程或获批后的写入，虚线表示证据、配置和校验关系；契约校验贯穿各阶段，
并非只在流程入口执行。Context Pack 和索引线索不能自行扩大 Manifest 编辑权限。
分支资格按准确基线、领域、平台与已有证据分别报告，不代表整个分支都已验证。
产品发布另走 `release-package`、`release-readiness` 和双角色审批，不等同于 Doris 本地交付。

## 快速开始

以下是 0.17.0 推荐路径：安装控制面与 Skill，诊断独立 Doris worktree，建立问题草稿并绑定，
最后让 Agent 从已绑定任务继续。已有自动化仍可直接使用 `bootstrap`，见第 4 步的兼容入口。

### 1. 安装控制面

要求 Python 3.10–3.14、Git 和 GNU Make。执行 Doris 构建与回归时还需要 JDK 17 及对应的 FE/BE 构建环境；macOS smoke 会在未设置 `JAVA_HOME` 时尝试自动发现 JDK 17，并在无法发现时给出环境阻断提示。

从 GitHub Release 安装稳定 wheel：

```bash
python3 -m pip install \
  https://github.com/CirroData-AI/cirrodata-skills/releases/download/v0.17.0/cirrodata_skills-0.17.0-py3-none-any.whl

cirrodata-skills --version
cirrodata-skills validate
```

wheel 已包含 CLI、Makefile、脚本、Schema、知识库、工作流和 5 个发布 Skill；安装后不需要保留本仓库源码。

### 2. 安装 Agent Skill

Codex 默认使用符号链接安装：

```bash
cirrodata-skills install-skills --runtime codex
```

Hermes 使用独立副本安装：

```bash
cirrodata-skills install-skills --runtime hermes
hermes skills list
```

Claude Code 使用其原生 Skill 目录安装独立副本：

```bash
cirrodata-skills install-skills --runtime claude-code
cirrodata-skills doctor --agent-runtime claude-code
```

其他支持目录式 `SKILL.md` 的 Agent，可使用显式目标目录安装标准 Skill：

```bash
cirrodata-skills install-skills \
  --runtime generic \
  --target /path/to/agent/skills

cirrodata-skills doctor \
  --agent-runtime generic \
  --generic-skills-root /path/to/agent/skills
```

`generic` 档位仅复制发布 Skill，不注入 Agent 专属元数据，也不代表 CirroData 已验证该
Agent 的 Skill 发现机制、终端能力或人工门禁交互；这些能力仍需团队在目标 Agent 上确认。

目标目录已有旧版本时，人工确认后增加 `--force`。安装器不会静默覆盖已有 Skill。

### 3. 准备隔离环境并运行诊断

当前 `branch-3.1` 有既有案例资格；4.0.8 / 4.1.4.1 仅有准确基线、领域及平台限定的
观察 run 资格，不代表整分支支持。`main` 未获兼容资格。
`doctor` 成功或 `--base-ref` 能解析，不代表该分支的定位规则与测试已适配。
详见[兼容矩阵](docs/compatibility-matrix.md)。

一个 caller-owned workspace 可以管理多个任务。每个 issue 必须使用唯一 `RUN_ID`，并绑定到
独立、干净的 Doris worktree；不要让两个并行修复任务共享同一个 Doris worktree：

```bash
export CIRRODATA_REPO=/path/to/clean/doris-worktree
export CIRRODATA_WORKSPACE=/path/to/cirrodata-workspace
export RUN_ID=issue-12345-candidate-v1-abcdef0
export BASE_REF=origin/branch-3.1
export JAVA_HOME=/path/to/jdk-17

cirrodata-skills doctor \
  --repo "$CIRRODATA_REPO" \
  --base-ref "$BASE_REF"
```

`doctor` 统一检查：

- 控制面和 Agent Skill 安装状态；
- Python、PyYAML 和 JDK；
- Doris 仓库、base ref、HEAD 和 dirty 状态；
- 可选的 FE/BE 部署产物和 regression framework jar。

结果会明确区分 `product_installation_blocked`、`input_blocked` 和 `environment_blocked`。

### 4. 整理并绑定当前 issue

#### 推荐：问题草稿入口

问题输入入口可减少手工建目录和重复填写仓库参数，同时不自动搜集 issue、
推断缺失事实或放宽人工门禁：

```bash
cirrodata-skills project configure
cirrodata-skills issue draft \
  --issue-ref 'issue-12345' \
  --problem-type wrong_result \
  --validation-purpose real_issue \
  --description '人工审核的问题描述' \
  --reproduction-file /path/to/repro.sql \
  --actual '实际结果' \
  --expected '预期结果' \
  --doris-version '3.1' \
  --bind
cirrodata-skills tasks list
cirrodata-skills tasks resume
cirrodata-skills tasks diagnose
```

0.12.0 草稿用 `--problem-type` 区分错误结果、崩溃、LOAD、性能、功能和环境问题，用
`--validation-purpose` 区分真实问题、历史回放、分支资格、受控场景和 held-out。LOAD、崩溃、
性能或功能输入可重复使用 `--evidence-kind` 声明人工确认过的 SQL、命令、日志、profile 或设计材料。
历史回放和分支资格需要 `baseline_commit`；held-out 输入需要先确认 `frozen_input`。

`--bind` 把完整输入的检查与绑定合为一步；若先存草稿，可用 `issue check` 查看字段与证据缺口，
再用 `issue update --bind` 补齐并绑定。确实无法补齐时，只能通过
`issue bind --allow-incomplete` 明确确认缺失信息；该确认不会绕过下游证据门禁。
这些分类只限定验收声明，不会自动授予执行权限，也不会把历史回放算作独立泛化。新命令复用
上面显式导出的四个变量；变量未设置时相应 CLI 参数仍必填，不会搜索目录猜测。
需要向团队反馈流程问题时，`tasks diagnose` 输出脱敏 JSON：保留分类、缺口数量、阶段、blocker
计数、草稿修订次数和绑定耗时，不包含 issue 正文、issue 编号、仓库路径或附件文件名。
附件须以 `--attachment` 显式指定。恢复任务会重新检查原始证据与仓库绑定；已绑定输入
不可更新，需使用新 `RUN_ID`。项目配置和问题草稿有独立的 v1 Schema，任务列表按最近
更新排列并显示 issue 标识、摘要、阶段和下一步。详见
[0.12.0 范围冻结](docs/v0.12.0-scope-freeze.md)。

#### 兼容：直接使用 bootstrap

已有脚本可以继续把人工审核过的 issue 证据放入当前 run 专属输入目录，并直接调用
`bootstrap`。这条路径与草稿入口生成相同的 `repair-cycle-input` 契约：

可以从[问题描述模板](docs/issue-description-template.md)开始，填写复现、实际结果、预期结果和
版本信息；未知项写“待确认”。单独的 SQL、日志或数据附件分别用额外的 `--evidence` 参数绑定。
完整步骤见[操作指南](docs/operator-guide.md)。

```bash
mkdir -p "$CIRRODATA_WORKSPACE/inputs/$RUN_ID"
# 保存为：$CIRRODATA_WORKSPACE/inputs/$RUN_ID/issue.md

cirrodata-skills bootstrap \
  --workspace "$CIRRODATA_WORKSPACE" \
  --run-id "$RUN_ID" \
  --repo "$CIRRODATA_REPO" \
  --base-ref "$BASE_REF" \
  --query '人工审核过的问题摘要、实际结果和预期结果' \
  --evidence "$CIRRODATA_WORKSPACE/inputs/$RUN_ID/issue.md"
```

`bootstrap` 会拒绝 dirty worktree、`HEAD != BASE_REF`、跨 run evidence、旧 run 隐式复用，
以及控制面、目标仓库和 runtime workspace 混用。两种入口只选一种，不要为同一 `RUN_ID`
重复绑定。

### 5. 在 Agent 中启动流程

Codex：

```text
Use $doris-repair-cycle to continue RUN_ID=<run-id> in <workspace> for <Doris worktree>.
```

Hermes：

```text
/doris-repair-cycle
```

默认公开入口 `$doris-repair-cycle` 负责读取当前 run 并编排既有阶段。它不会自动编译、部署、提交、推送或向社区创建 PR。

### 6. 中断后恢复

优先使用 `cirrodata-skills tasks resume` 恢复任务。需要显式诊断绑定时，或已有脚本
仍使用旧入口时，可先校验原来的输入绑定，再查看当前状态：

```bash
cirrodata-skills bootstrap-check \
  --workspace "$CIRRODATA_WORKSPACE" \
  --run-id "$RUN_ID" \
  --repo "$CIRRODATA_REPO" \
  --base-ref origin/branch-3.1

cirrodata-skills status \
  --workspace "$CIRRODATA_WORKSPACE" \
  --run-id "$RUN_ID"
```

`status` 只读取当前 run 的既有 artifacts，并输出：

- 当前权威阶段和已完成门禁；
- blocker 及其类别；
- 唯一的下一条确定性命令；
- 是否需要 executor 或 commit token；
- 当前是否允许修改 Doris worktree。

`tasks resume` 会执行同样的绑定复核并返回现有状态。操作者执行输出的一条命令后，再次运行
`tasks resume` 或 `status`，不需要记忆内部 Make target。

## 修复链路

```text
reviewed issue evidence
  -> patch plan + repository index
  -> bounded context pack
  -> spec change + patch edit manifest
  -> Candidate Patch Skill (proposal + unified diff)
  -> Candidate Quality Gate
  -> human-reviewed executor token
  -> manifest-constrained patch apply
  -> runtime preflight + exact tests
  -> before/after issue verification
  -> human-reviewed commit token
  -> local delivery closure
```

Candidate 失败时最多允许一次受限 repair。manifest、required tests 和文件权限保持不变；第二次失败进入 terminal 状态，而不是继续扩张修改范围。

## Skill 入口

| Skill | 可见性 | 职责 | 是否修改 Doris worktree |
|---|---|---|---|
| `$doris-repair-cycle` | 公开默认入口 | 启动、恢复和编排完整流程 | 仅在独立 executor 授权后 |
| `$doris-candidate-patch` | 公开阶段入口 | 在当前 run 中生成 proposal 和 unified diff | 否 |
| `$doris-patch-plan` | 兼容入口 | 已绑定 run 的 Patch Plan 阶段 | 否 |
| `$doris-context-pack` | 兼容入口 | Context Pack 阶段 | 否 |
| `$doris-regression-evidence` | 兼容入口 | Regression Evidence 阶段 | 否 |

后三个名称只支持显式调用，不参与默认隐式触发。权威产品清单见 [`skills/skill-product.yaml`](skills/skill-product.yaml)。

## 人工门禁与安全边界

| 阶段 | 自动能力 | 人工授权 |
|---|---|---|
| `doctor` / `status` | 只读诊断和恢复 | 不需要 |
| Candidate | 只写当前 run 的候选产物 | 不需要 |
| Patch Executor | 仅应用 manifest 允许的路径 | 必须审核 executor token |
| Verification | 运行 exact tests 并绑定 before/after | 构建、部署和重启仍由操作者控制 |
| Commit Planner | 只接受 verified paths 和匹配哈希 | 必须审核 commit token |
| Push / tag / upstream PR | 不自动执行 | 始终需要独立人工授权 |

核心约束：

- evidence 不完整时保持 investigation 或 blocked；
- context pack 不能提升 patch permission；
- Candidate 不能修改 Doris worktree；
- patch 只能触及 manifest allowlist；
- runtime 产物必须与源码和部署哈希匹配；
- required tests 通过但缺少 before/after 时只能得到 `contractually_verified`；
- 只有 `issue_verified` 才能进入 commit planning；
- 本地 commit 是默认交付终点，push 和 upstream submission 不是隐含权限。

## 运行目录与审计

安装目录是只读控制面。所有可写状态由操作者通过 `--workspace` 指定：

```text
<workspace>/
  inputs/<run-id>/        reviewed issue inputs
  runs/<run-id>/          current-run artifacts and reports
  repo-index/             repository index
```

结构化产物记录 `run_id`、producer、`schema_version`、仓库状态以及父产物 SHA-256。跨 run artifact、manifest 漂移、目标文件污染或哈希变化都会阻断后续阶段。

## 已验证范围

- Python 3.10、3.11、3.12、3.13、3.14；
- macOS 本地 Doris 回放与 Linux GitHub Actions；
- Codex Skill 链接安装、Hermes 与 Claude Code 原生 Skill 目录复制安装；
- 用户级 `pip --user` 控制面发现和显式 `generic` 目录复制安装；
- Apache Doris `branch-3.1` 真实 issue；
- issue 50939 对统一 `doctor/status`、断点恢复和类型转换定位的盲测验收。

Apache Doris `main`、无人值守 commit/push、云环境完整回归不在兼容承诺内。4.0 和 0.14.0
新增的 4.1 资格均只限已观察 run/基线/平台组合；详见
[`docs/compatibility-matrix.md`](docs/compatibility-matrix.md)。

## 本仓库开发

**0.17.0** 已发布；准确候选双角色批准、最终干净提交的 package/readiness 和六项 CI 通过。
验收材料提交 `2f30a02` 已推送，干净核对 1,427 个归档哈希/Git blob 及严格 verifier 消费通过。
保留历史 Cloud blocker 8/9、诊断计数与跨分支许可排列差异，不把非回退写成全部运行指标满分。
0.16.1 作为上一稳定版供回滚，旧包、旧失败和审批原样保留。
0.16.0 已交付只读调查、SQL 类型转换语义投影、方法体职责线索、支持子集内的 SQL 断言/golden 静态绑定及最小范围/测试审查建议。静态证据不授予编辑权限、不确认缺陷覆盖或运行结果；歧义、检查不全及缺证据仍阻断。
`evaluation review-admission` 在首次结果后追加公开污染、复现及版本适用性审查，
同时保留初始 admission 与当前结论；不重写首次预测，也不产生执行或 held-out 验收权限，见[评估操作说明](docs/evaluation-intake.md)。
当前范围与核销见[0.17.0 范围冻结](docs/v0.17.0-scope-freeze.md)和[原计划审查](docs/v0.17.0-plan-audit.md)；已发布补丁与调查操作见[0.16.1 范围](docs/v0.16.1-scope-freeze.md)、[0.16.0 开发验证](docs/v0.16.0-development-validation.md)。
0.15.0 已交付 `evaluation freeze-input/freeze-prediction/freeze-blocker/mark-development/summary`
和 `replay diagnose`；[操作说明](docs/evaluation-intake.md)、[验收汇总](docs/v0.15.0-acceptance-review.md)
记录其用途和证据。当前没有新增独立 held-out 通过结论。原始定位计划保留在
[0.16.0 开发计划](docs/v0.16.0-development-plan.md)，统一审查恢复体验和完整评估器仍待后续版本。

0.14.0 已交付社区 4.1 适配和回放体验，入口包括 `branch inspect/assess/summary`、
`replay status/configure/advance/explain` 与 `evidence export/verify`。范围见
[0.14.0 范围冻结](docs/v0.14.0-scope-freeze.md)，操作见
[0.14.0 操作入口](docs/v0.14.0-operator-guide.md)。资格按观察 run 报告，不外推整分支支持。

```bash
git clone https://github.com/CirroData-AI/cirrodata-skills.git
cd cirrodata-skills

python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e '.[dev]'

make validate-skills PYTHON=.venv/bin/python
make validate-script-versions PYTHON=.venv/bin/python
make test PYTHON=.venv/bin/python
make evaluate-localization-baseline PYTHON=.venv/bin/python
make evaluate-clue-impact PYTHON=.venv/bin/python
make validate-no-repo PYTHON=.venv/bin/python
```

需要 AST 增强索引时安装 `.[ast]`。发布构建和人工门禁见 [`docs/release-operator-runbook.md`](docs/release-operator-runbook.md)，不在日常 issue 操作中执行。

## 仓库结构

```text
cirrodata_skills/  installable CLI
skills/            Agent-facing Skill instructions
workflows/         workflow contracts
schemas/           artifact schemas and profiles
knowledge-map/     database engineering knowledge
scripts/           deterministic control-plane tools
tests/             automated contract tests
examples/          reviewed case catalog
evaluation/        source-only offline localization inputs, labels and frozen baselines
release/           team-trial plans and release evidence
docs/              design, operator, compatibility and release guides
```

## 文档导航

| 文档 | 用途 |
|---|---|
| [`docs/operator-guide.md`](docs/operator-guide.md) | 日常 issue 操作和阶段说明 |
| [`docs/issue-description-template.md`](docs/issue-description-template.md) | 手工整理问题描述、复现及附件 |
| [`docs/v0.12.0-agent-runtime-replay.md`](docs/v0.12.0-agent-runtime-replay.md) | Hermes/Claude 输入恢复与两次完整修复闭环回放 |
| [`docs/candidate-quality-and-delivery-contract.md`](docs/candidate-quality-and-delivery-contract.md) | Candidate Quality Gate 与本地交付契约 |
| [`docs/compatibility-matrix.md`](docs/compatibility-matrix.md) | 已验证环境和明确不支持范围 |
| [`docs/localization-governance.md`](docs/localization-governance.md) | 声明式定位规则、跨路由回归与 held-out 声明边界 |
| [`examples/case-catalog.yaml`](examples/case-catalog.yaml) | 已审查真实 issue 能力矩阵 |
| [`docs/release-checklist.md`](docs/release-checklist.md) | 发布自动与人工门禁 |
| [`docs/release-operator-runbook.md`](docs/release-operator-runbook.md) | wheel、archive、tag 和 Release 流程 |
| [`CHANGELOG.md`](CHANGELOG.md) | 版本变化 |

历史版本设计记录保留在 `docs/`，用于追溯决策，不作为当前版本的日常操作入口。

## Release

- 发布版本：[`v0.17.0`](https://github.com/CirroData-AI/cirrodata-skills/releases/tag/v0.17.0)，tag 绑定 `2745a48610d5e9d015c7dd817ddb0b26aea3e095`；[发布说明](docs/v0.17.0-release-notes.md)、[发布验收](docs/v0.17.0-release-acceptance.md)。
- 发布声明：受审 Manifest/断言闭环，#68716 严格验证与 #69490 基线不适用阻断；不声明两例修复、新 held-out 或整分支资格。
- 验收证据：[`release/evidence/0.17.0/`](release/evidence/0.17.0/)，准确候选双角色批准，572 项测试及六项 CI 通过，readiness 为 `ready_for_human_release`；六个附件已重新下载并逐字节/哈希核对。
- 上一稳定版 [`v0.16.1`](https://github.com/CirroData-AI/cirrodata-skills/releases/tag/v0.16.1) 保留供回滚，既有分支资格不变。

Release manifest 和 checksums 证明产物完整性，但不构成自动发布或上游提交授权。
