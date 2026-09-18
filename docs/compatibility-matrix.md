# CirroData v0.9.0 兼容矩阵

本矩阵只声明已经由当前工程或真实 issue 验收支持的组合。

| 维度 | 支持状态 | 说明 |
|---|---|---|
| Python 3.10-3.14 | CI-required | 已配置发布矩阵；正式发布前五个版本必须全部通过 |
| Python 3.15+ | unclaimed | 包元数据未设置上限，但尚不作为发布 CI 兼容承诺 |
| Linux | supported | GitHub Actions 构建、测试与安装态 smoke |
| macOS | supported | 本地 Doris issue 回放和安装态 smoke |
| Codex Skill 标准目录 | supported | 5 个 Skill 均包含 `SKILL.md` 与 `agents/openai.yaml` |
| Hermes Agent Skill 目录 | validated | `--runtime hermes` 注入 terminal/file/skills 前置条件并复制 5 个 Skill；隔离 wheel smoke、显式 bootstrap、CLI 控制面回退及 issue 51062 的完整 branch-3.1 replay 已通过 |
| Claude Code Skill 目录 | packaging-supported | `--runtime claude-code` 复制 5 个标准 Skill 到 `~/.claude/skills`；安装、发现与 doctor 纳入产品测试，不外推 Agent 特有工具权限 |
| 用户级 wheel 安装 | validated | `pip --user` 数据布局由 `site.getuserbase()/share/cirrodata-skills` 自动发现；定向单测与真实临时用户目录安装均已通过 |
| Generic Skill 目录 | packaging-supported | `--runtime generic` 要求显式 `--target` 并复制 5 个标准 Skill；不注入运行时元数据，也不声明目标 Agent 的发现、工具或审批交互兼容性 |
| 统一 `doctor`/`status` 入口 | validated | Codex 与 Hermes 使用同一只读诊断和恢复入口；issue 50939 盲测验证了 blocker 分类、断点恢复和唯一下一命令 |
| Apache Doris `branch-3.1` | qualified | 声明式定位架构通过七个 regression/development 案例资格验证；不声明新的 held-out 泛化通过 |
| Apache Doris `main` | unclaimed | 不把 branch-3.1 的证据外推到 main |
| 无云环境的 Cloud issue | environment-limited | 允许 UT，但缺少真实云回归时必须保持 blocked |
| 自动 commit/push/upstream PR | unsupported by design | 始终保留独立人工授权 |

兼容入口 `doris-patch-plan`、`doris-context-pack`、`doris-regression-evidence` 保留原阶段语义，
但不允许隐式触发。升级到 v0.9 不得绕过 manifest、approval token、exact tests、runtime
provenance 或 before/after reproduction 契约。

Codex 使用 `$doris-repair-cycle`，Hermes 使用 `/doris-repair-cycle`。两者必须执行相同的
manifest、hash、runtime、verification 和人工 token 门禁；Agent 自身的命令权限提示不能替代
CirroData 授权契约。

0.9.0 保持 0.8.1 的兼容与可观测性能力，并将 regression authoring 升级为 Manifest v2、
Candidate 和 Verifier 的一等契约。已有 suite 的 #51062 与新 suite 的内部 #51001 均完成
同一测试 fail-before/pass-after 回放。这不是新的 held-out 泛化声明；详见
`docs/v0.9.0-regression-authoring-replay.md`。

Hermes 或其他 Agent 的公开 repair cycle 必须从 `repair-cycle-input.json` 开始。该契约只允许显式
worktree、当前 run 输入目录、当前 run 输出目录和控制面根目录；缺少输入、dirty worktree、跨 run
evidence 或权限恢复后未重新绑定时均不得开始索引或 Candidate 生成。
