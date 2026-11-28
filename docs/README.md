# CirroData Skills 文档

第一次使用，从[安装与快速开始](../README.md#快速开始)进入。升级或回退时，从[按版本查发布说明](releases/README.md)选择与你的安装包相同的标签。

## 处理一个工单

| 我想做什么 | 从哪里开始 |
| --- | --- |
| 准备问题描述、实际结果、预期结果和复现材料 | [问题描述模板](issue-description-template.md) |
| 将工单绑定到工作区和源码版本，查看当前阶段 | [工单操作指南](operator-guide.md) |
| 选取源码片段，或恢复已有只读调查 | [只读调查与恢复](../skills/doris-repair-cycle/references/read-only-investigation.md) |
| 为调查中新发现的生产文件提议修改范围 | [范围提案与独立审查](v0.19.0-scope-review.md) |
| 判断候选补丁能否进入验证和本地交付 | [补丁质量与交付契约](candidate-quality-and-delivery-contract.md) |
| 确认某个 Doris 分支、运行环境或 Agent 档位验证到哪一步 | [兼容矩阵](compatibility-matrix.md) · [已验证案例](../examples/case-catalog.yaml) |

## 查版本和验收结果

| 我想核对什么 | 对应记录 |
| --- | --- |
| 已发布版本、各版说明和下载地址 | [发布目录](releases/README.md) |
| v0.19.2 候选的验证与调查交接 | [候选说明](v0.19.2-release-notes.md) |
| v0.19.1 已发布修订的下载和使用范围 | [正式版说明](v0.19.1-release-notes.md) |
| v0.19.0 的安装、回退与实际 Doris 回归 | [发布说明](v0.19.0-release-notes.md) · [正式验收](v0.19.0-release-acceptance.md) |
| v0.18.0 的安装、回退、实际评分与已知缺件 | [发布说明](v0.18.0-release-notes.md) · [正式验收](v0.18.0-release-acceptance.md) |
| v0.18.1 稳定版的安装、工单交接、回退和签回 | [发布说明](v0.18.1-release-notes.md) · [正式验收](v0.18.1-release-acceptance.md) |
| 查某次开发决策、回放、失败记录或审查 | [按版本查工程记录](archive/README.md) |

## 维护与评估

- 修改控制面之前，可先核对 CLI、运行工作区、Doris 工作树和各阶段的读写关系。[模块架构](architecture.md)
- 变更定位规则或引入案例时，先核对评估用途与证据要求。[定位规则治理](localization-governance.md) · [评估录入](evaluation-intake.md)
- 核对两份安装包的配对调查时，先准备准确的源码树、索引和试用输入。[配对调查预检](prospective-investigation-operator.md)
- 筹备发布时，以待发布版本的说明确定门禁。以下两份手册记录 v0.17.0 的流程，包含该版特定的命令、案例和审批条件。[v0.17.0 发布清单](release-checklist.md) · [v0.17.0 操作手册](release-operator-runbook.md)

## 版本文档放在哪里

| 文档用途 | 归档位置 |
| --- | --- |
| 用户升级时需要的变化、限制与回退说明 | 每个已发布标签在[发布目录](releases/README.md)登记一份正文。归档后的路径为 `docs/releases/<标签>.md` |
| 计划、冻结范围、基线与开发验证 | `docs/archive/<版本>/development/` |
| 独立评审、样本筛选与计划核销 | `docs/archive/<版本>/reviews/` |
| 正式验收与验收汇总 | `docs/archive/<版本>/acceptance/` |
| 仅适用于当时版本的操作指南 | `docs/archive/<版本>/guides/` |

v0.14.0、v0.15.0 和 v0.16.0 已按此结构归档。[工程记录索引](archive/README.md)收录各版的分类和标题。当前版本按发布校验要求保留工作路径。归档历史版本时同步更新发布目录、工程索引、文内链接和操作文档清单。冻结证据依赖旧路径、原始字节或行号时保留兼容入口。
