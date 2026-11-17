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

0.18.0 已冻结、尚未发布，停止自动功能扩展。候选 `4b13e25` 的固定工程验收完成，
原独立质量门槛已于 2026-11-13 补齐审查后[评估为未通过](docs/v0.18.0-quality-evaluated-failed-2026-11-13.md)（完整职责命中 0.56，门槛 0.8；存储、权限领域不足），明确不发布、也不自动转 rc1。
详见[最终收尾与发布决策](docs/v0.18.0-final-freeze-2026-11-12.md)，不改变上述稳定版能力声明。
后续仅有[最小范围提案](docs/post-v0.18.0-minimal-scope-proposal.md)：稳定线维护、职责分工和有上限的只读体验试验。试验在启动前阻断、零会话（[记录](docs/post-v0.18.0-six-arm-trial-2026-11-13.md)）；冻结基线已迁出 `/private/tmp` 并经索引哈希重验，不替代原质量验收。

后续工程统一按[0.18.0 工程演进主计划（2026-11-16）](docs/v0.18.0-evolution-plan-2026-11-16.md)推进：
整理当前实现、纠正调度、贯通已有片段读取与测试证据、验证多假设调查，再集中验收。
原两候选实验的 5/9 失败结果保留；新里程碑 S1 已修正主调用测试优先级，固定开发集原九例完整命中为 6/9，原有五例保留（[结果](evaluation/evolution-20261116/s1-priority/README.md)）。
S2 已验证延期测试的片段请求、缓存及恢复，首轮20例文件/顺序/读取量与S1相同；#64803 已读到目标SQL，helper声明/断言语义仍未确认（[结果](evaluation/evolution-20261116/s2-fragments/README.md)）。
S3/S4 已收束：准确快照 `607efc2`，1100项测试、恢复、包内只读调查及本地非回退检查完成；正式质量消费blocked，独立有效性和发布证据不足。已用3/3候选，不自动继续调参；见[最终验收报告](docs/v0.18.0-evolution-final-acceptance-2026-11-16.md)。VERSION和原阈值不变，不发布正式版或rc1。
提交前审查另收紧了领域名称和首轮预算的发布检查；当前提交不自动继承607efc2的发布验收。剩余事项与准入条件见[提交审查与发布状态](docs/v0.18.0-review-and-release-status-2026-11-16.md)。
后续授权的[发布缺项实验](docs/v0.18.0-release-gap-plan-2026-11-16.md)首轮曾按停止条件收束：R0诊断完成，R1候选虽通过1104项测试，但仍6/9且噪声上界47/96未满足起点46/96；未进入第二候选，活动产品保持d5cadfc0。见[本轮结果](evaluation/release-gap-20261116/README.md)。#62746独立导出已核验，三臂均未命中（各0/1），与原九例分开报告；不改阈值、不筛第三批、不自动继续调参。
用户随后明确授权继续修复R1；第二且最后一个候选`8ec7f58`已验证：1106项测试通过，原九例仍6/9，旧六例保留，新增完整命中0，无关上下文上界47/96未满足<=46/96。已知限定类型不匹配的提前过滤有效，但后续正文仍受共享预算限制。本轮2/2候选用完，活动产品已恢复d5cadfc0，不进入R2或自动追加第三候选；见[最终结果](evaluation/release-gap-20261116/README.md)。失败实现和准确提交bundle保留，#62746未用于调参，原不发布结论不变。

最新按用户要求直接修复R1，最终快照`0cbd9286`通过1112项测试与工程门禁，#51168新增完整命中，原九例从6/9增至7/9，旧六例全部保留。修复代码已保留待审查；新增五个上下文尚无独立分类，总未知8个，使噪声上界51/96未通过<=46/96，不能宣布R1整体验收或发布通过。见[修复结果及增量审查材料](evaluation/r1-scheduling-fix-20261116/README.md)。旧两候选的失败不改写，不读#62746私有标签，不重跑验证或改变原阈值。

2026-11-17 已审查 R1 实现并补齐五文件增量分类材料与接收入口；产品行为与通过1112项测试的`0cbd9286`快照一致，不重跑预测。新增接收器校验真实独立回复、原请求/输入/基线/预测及五个blob，并在新文件中对所有冻结对照臂一致重算噪声；20项相关测试通过。独立结论尚未收到，仍为7/9、已知无关43、未知8、上界51/96，不能宣布整体验收或发版通过。明确步骤与源码材料见[五文件分类交接](evaluation/r1-context-review-20261117/README.md)。

2026-11-17 五项独立分类已接收并校验：BindRelation为相关只读上下文，其余四项无关，五项待审已全部完成。完整命中仍7/9；已知无关47、未知3、总96，噪声范围47/96～50/96。下界47/96已超过起点允许上界46/96，因此噪声门禁确定失败，补齐剩余三项分类也不能消除此失败。相同未知观察下，相对S4噪声确定增加4/96（约4.17个百分点）。见[独立结果及当前结论](evaluation/r1-context-review-20261117/returns-gaotianpeng-v1/README.md)；旧预测和职责标签不改写，继续不发版。

2026-11-17 通用上下文选择改进完成，最终快照`0857fd45`通过1126项测试及固定20例对照：原7/9全部保留，已知无关47→39，选中上下文96→84，当前选中未知0，比例39/84（46.43%），通过预定的S4保守上界46/96条件。全部案例实际读取量、必要测试记录和后续假设计划不变。较弱引用转为带blob和计费记录的后续线索，不补位、不产生相关性标签。首轮HTTP回退和修复记录保留，正式发布仍未通过；见[改进结果](evaluation/context-selection-20261117-v1/README.md)。

2026-11-17 按新授权完成 R2 helper／断言证据链，准确快照`203ef415`。相对`5561d71`，固定20例首轮记录与读取成本完全相同，原七个命中保留、噪声仍39/84。#64803后续由已读SQL导航到框架helper准确声明，保留条件形参、查询执行和比较器调用事实；没有手工补路径。源码、缓存、摘录和新进程恢复分别记账，后续进展不追记为首轮8/9，不声明运行或独立覆盖。两个行为快照及缺陷修正完整保留；领域和独立审查并行，五项分类及#62746历史评分不重复确认。见[R2结果、成本与并行审查工作单](evaluation/r2-helper-chain-20261117-v1/README.md)。正式0.18.0仍未满足原v1条件，VERSION保持0.17.0。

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
