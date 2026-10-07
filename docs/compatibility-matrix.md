# CirroData v0.12.0 兼容矩阵

本矩阵只声明已经由当前工程或真实 issue 验收支持的组合。

| 维度 | 支持状态 | 说明 |
|---|---|---|
| Python 3.10-3.14 | CI-required | 已配置发布矩阵；正式发布前五个版本必须全部通过 |
| Python 3.15+ | unclaimed | 包元数据未设置上限，但尚不作为发布 CI 兼容承诺 |
| Linux | supported | GitHub Actions 构建、测试与安装态 smoke |
| macOS | supported | 本地 Doris issue 回放和安装态 smoke |
| Codex Skill 标准目录 | supported | 5 个 Skill 均包含 `SKILL.md` 与 `agents/openai.yaml` |
| Hermes Agent Skill 目录 | validated | `--runtime hermes` 注入 terminal/file/skills 前置条件并复制 5 个 Skill；隔离 wheel smoke、显式 bootstrap、CLI 控制面回退及 issue 51062 的完整 branch-3.1 replay 已通过 |
| Claude Code Skill 目录 | validated | `--runtime claude-code` 复制 5 个标准 Skill 到 `~/.claude/skills`；安装、发现、doctor、输入绑定、恢复及环境阻断回放已通过，不外推未验证的 Agent 工具权限 |
| 用户级 wheel 安装 | validated | `pip --user` 数据布局由 `site.getuserbase()/share/cirrodata-skills` 自动发现；定向单测与真实临时用户目录安装均已通过 |
| Generic Skill 目录 | packaging-supported | `--runtime generic` 要求显式 `--target` 并复制 5 个标准 Skill；不注入运行时元数据，也不声明目标 Agent 的发现、工具或审批交互兼容性 |
| 统一 `doctor`/`status` 入口 | validated | Codex 与 Hermes 使用同一只读诊断和恢复入口；issue 50939 盲测验证了 blocker 分类、断点恢复和唯一下一命令 |
| Apache Doris `branch-3.1` | qualified | 九案例 development/regression cohort 覆盖六个定位领域且非回退门禁通过；#51204 与 cot/cosec 仅为修正后 qualification，不声明新的 held-out 泛化通过 |
| Apache Doris `main` | unclaimed | 不把 branch-3.1 的证据外推到 main |
| Apache Doris 4.0 / 4.1 | unclaimed | 当前声明式定位规则限定 branch-3.1；尚未完成这些版本的路径、符号、required tests 和真实执行适配验收 |
| 无云环境的 Cloud issue | environment-limited | 允许 UT，但缺少真实云回归时必须保持 blocked |
| 自动 commit/push/upstream PR | unsupported by design | 始终保留独立人工授权 |

兼容入口 `doris-patch-plan`、`doris-context-pack`、`doris-regression-evidence` 保留原阶段语义，
但不允许隐式触发。升级到 v0.12.0 不得绕过 manifest、approval token、exact tests、runtime
provenance 或 before/after reproduction 契约。

`--base-ref` 指定仓库中可解析的 Git 基线，并不授予该分支兼容资格。`doctor` 的安装和仓库检查
成功也不表示定位规则适用。源码分支、准确 commit 与运行中的 FE/BE 版本需要分别记录；
4.0/4.1 不能通过将逻辑目标分支伪装成 `branch-3.1` 来复用其资格声明。

Codex 使用 `$doris-repair-cycle`，Hermes 使用 `/doris-repair-cycle`。两者必须执行相同的
manifest、hash、runtime、verification 和人工 token 门禁；Agent 自身的命令权限提示不能替代
CirroData 授权契约。

0.12.0 沿用九案例定位非回退门禁，增加分类化问题草稿、证据缺口和声明边界提示、脱敏诊断，
并以内部 #51062 与 #51001 完成两次历史修复闭环。两次闭环只证明工作流资格，不属于新的
held-out 证据；详见 `docs/v0.12.0-scope-freeze.md`。本次不新增分支或 held-out 泛化声明。
三名真实使用者、五次实际任务是 0.12.x 发布后采用度量，不属于分支兼容资格证明。

Hermes 或其他 Agent 的公开 repair cycle 必须从 `repair-cycle-input.json` 开始。该契约只允许显式
worktree、当前 run 输入目录、当前 run 输出目录和控制面根目录；缺少输入、dirty worktree、跨 run
evidence 或权限恢复后未重新绑定时均不得开始索引或 Candidate 生成。
