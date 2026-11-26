# CirroData v0.17.0 兼容矩阵

本矩阵只声明已经由当前工程或真实 issue 验收支持的组合。0.17.0 于 2026-10-30
发布；572 项发布测试、五版本与打包 CI、最终 package/readiness 及准确候选新双角色批准通过。
571 项开发测试、九案例及受影响三分支 Manifest 非回退通过；不扩大下表既有资格。
见[本版门禁](v0.17.0-release-acceptance.md)与[原计划核销](v0.17.0-plan-audit.md)。

0.17.0 新增受审职责/断言计划的 Manifest 与 Candidate 衔接、golden 顺序/条件执行静态阻断。
准确 4.1 coupled/macOS ARM64 上 #68716 完成单 FE 类增量编译与严格 issue_verified；
不是完整 Maven 重建、Doris 提交交付或 FE 整领域 repair_closed。#69490 原 wrong-result
不适用于该基线，保留正确阻断，不把不支持功能记成 environment_blocked。
下表既有观察资格不因本版自动升级；不宣称新的 held-out 或整分支资格。

0.16.1 只修复契约与一致性：clean 1671c70 FE/BE Context Pack/Manifest、530 项测试和既有
非回退门禁通过；不新增运行、平台或分支资格，不将静态回放写成新的定向数据库回归。
新绑定流程要求重建 legacy 索引、重新取得候选绑定审批。解释列表排序修复不改旧版失败记录。

0.16.0 增加独立只读源码调查及人工审核后的 narrowing-only 衔接，不扩大下表运行资格。
clean 99a172c 的九案例静态回放和三分支六组结构化源码选择通过；历史 FE/BE 修复沿用
原 a636bf3 运行绑定。说明列表顺序不保证跨进程字节一致，不影响这些结构化结论。
不声明新的 held-out、通用定位精度或整分支资格。见 [0.16.0 发布验收](archive/v0.16.0/acceptance/v0.16.0-release-acceptance.md)。

0.15.0 的评估治理与只读诊断已完成开发验收并发布，不改变下表的运行资格。
新问题在 4.0/4.1 缺少已审核语义映射时仍会阻断，不能把观察 run 资格理解成任意 issue
均可定位、修改和执行。详见 [0.15.0 验收边界](archive/v0.15.0/acceptance/v0.15.0-acceptance-review.md)。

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
| Apache Doris 4.0.8 | observed-run qualified | 准确 bc8ea1ba 发布树三领域源码/Manifest 回放通过；BE scalar 和历史 FE analysis 闭环四级通过，仅限记录的 coupled/macOS ARM 观察 run，不代表整域/整分支支持 |
| Apache Doris 4.1.4.1 | observed-run qualified | 准确 5dbec55b 发布树 FE analysis、BE scalar、基础 MYSQL LOAD 的 Manifest 与精确官方回归通过；独立 BE modulo run 达到 repair_closed，仅限 coupled/macOS ARM64；FE/LOAD 不声明 4.1 修复闭环 |
| 无云环境的 Cloud issue | environment-limited | 允许 UT，但缺少真实云回归时必须保持 blocked |
| 自动 commit/push/upstream PR | unsupported by design | 始终保留独立人工授权 |

兼容入口 `doris-patch-plan`、`doris-context-pack`、`doris-regression-evidence` 保留原阶段语义，
但不允许隐式触发。升级到 v0.17.0 不得绕过 manifest、approval token、exact tests、runtime
provenance 或 before/after reproduction 契约。

`--base-ref` 指定仓库中可解析的 Git 基线，并不授予该分支兼容资格。`doctor` 的安装和仓库检查
成功也不表示定位规则适用。源码分支、准确 commit 与运行中的 FE/BE 版本需要分别记录；
4.0/4.1 不能通过将逻辑目标分支伪装成 `branch-3.1` 来复用其资格声明。

Codex 使用 `$doris-repair-cycle`，Hermes 使用 `/doris-repair-cycle`。两者必须执行相同的
manifest、hash、runtime、verification 和人工 token 门禁；Agent 自身的命令权限提示不能替代
CirroData 授权契约。

0.13.0 沿用九案例非回退门禁，新增领域限定的 4.0 观察资格与 4.1 源码盘点。
FE 历史 f8a40ad9 基线已证明属于声明发布祖先；FE/BE 真实 fail-before/pass-after 与
strict run-closed 通过。基础 LOAD 只声明源码/Manifest 回放与记录的语义场景，不能把四套
runner 汇总通过解释为三个领域均有严格 tests_executed。见 `docs/v0.13.0-branch-inventory.md`。
不新增 held-out 泛化、Cloud 或 Linux 执行声明；平台可检查与真实执行资格严格区分。

0.14.0 在以上 0.13.0 记录基础上增加准确 4.1 发布基线的四套官方回归，以及独立 BE
历史闭环和两个提交绑定的受控阶段恢复。实际范围见
[0.14.0 验收汇总](archive/v0.14.0/acceptance/v0.14.0-acceptance-review.md)，不能将旧版 4.1 inventory-only 记录
重写为当时已有执行资格，也不把本版单个 BE 闭环外推至 FE/LOAD。

Hermes 或其他 Agent 的公开 repair cycle 必须从 `repair-cycle-input.json` 开始。该契约只允许显式
worktree、当前 run 输入目录、当前 run 输出目录和控制面根目录；缺少输入、dirty worktree、跨 run
evidence 或权限恢复后未重新绑定时均不得开始索引或 Candidate 生成。
