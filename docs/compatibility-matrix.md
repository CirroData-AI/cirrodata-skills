# CirroData v0.4.0-rc1 兼容矩阵

本矩阵只声明已经由当前工程或真实 issue 验收支持的组合。

| 维度 | 支持状态 | 说明 |
|---|---|---|
| Python 3.10-3.13 | CI-required | 已配置发布矩阵；正式发布前四个版本必须全部通过 |
| Python 3.14+ | unclaimed | 包元数据未设置上限，但尚不作为发布 CI 兼容承诺 |
| Linux | supported | GitHub Actions 构建、测试与安装态 smoke |
| macOS | supported | 本地 Doris issue 回放和安装态 smoke |
| Codex Skill 标准目录 | supported | 5 个 Skill 均包含 `SKILL.md` 与 `agents/openai.yaml` |
| Hermes Agent Skill 目录 | packaging-supported | `--runtime hermes` 复制 5 个 Skill 到 `~/.hermes/skills`；隔离 wheel smoke 验证发现形态和 CLI 控制面回退，真实 issue 团队试用仍待完成 |
| Apache Doris `branch-3.1` | validated | 跨 issue 验收的唯一 Doris 基线 |
| Apache Doris `main` | unclaimed | 不把 branch-3.1 的证据外推到 main |
| 无云环境的 Cloud issue | environment-limited | 允许 UT，但缺少真实云回归时必须保持 blocked |
| 自动 commit/push/upstream PR | unsupported by design | 始终保留独立人工授权 |

兼容入口 `doris-patch-plan`、`doris-context-pack`、`doris-regression-evidence` 保留原阶段语义，
但不允许隐式触发。升级到 v0.4 不得绕过 manifest、approval token、exact tests、runtime
provenance 或 before/after reproduction 契约。

Codex 使用 `$doris-repair-cycle`，Hermes 使用 `/doris-repair-cycle`。两者必须执行相同的
manifest、hash、runtime、verification 和人工 token 门禁；Agent 自身的命令权限提示不能替代
CirroData 授权契约。
