# CirroData Skills 文档

第一次使用，从[安装与快速开始](../README.md#快速开始)进入。升级或回退时，从[按版本查发布说明](releases/README.md)选择与你的安装包相同的标签。

## 处理一个工单

| 我想做什么 | 从哪里开始 |
| --- | --- |
| 准备问题描述、实际结果、预期结果和复现材料 | [问题描述模板](issue-description-template.md) |
| 将工单绑定到工作区和源码版本，查看当前阶段 | [工单操作指南](operator-guide.md) |
| 选取源码片段，或恢复已有只读调查 | [只读调查与恢复](../skills/doris-repair-cycle/references/read-only-investigation.md) |
| 判断候选补丁能否进入验证和本地交付 | [补丁质量与交付契约](candidate-quality-and-delivery-contract.md) |
| 确认某个 Doris 分支、运行环境或 Agent 档位验证到哪一步 | [兼容矩阵](compatibility-matrix.md) · [已验证案例](../examples/case-catalog.yaml) |

## 查版本和验收结果

| 我想核对什么 | 对应记录 |
| --- | --- |
| 已发布版本、各版说明和下载地址 | [发布目录](releases/README.md) |
| v0.18.0 的安装、回退、实际评分与已知缺件 | [发布说明](v0.18.0-release-notes.md) · [正式验收](v0.18.0-release-acceptance.md) |
| v0.18.1 开发候选的安装、工单交接和制品验收 | [准确候选使用说明](https://github.com/CirroData-AI/cirrodata-skills/blob/a32e86048ec3960f00012f718d46979e229fd0d6/docs/v0.18.1-release-notes.md) · [开发 PR #6](https://github.com/CirroData-AI/cirrodata-skills/pull/6) |
| 查某次开发决策、回放、失败记录或审查 | [按版本查工程记录](archive/README.md) |

## 维护与评估

- 变更定位规则或引入案例时，先核对评估用途与证据要求。[定位规则治理](localization-governance.md) · [评估录入](evaluation-intake.md)
- 核对两份安装包的配对调查时，先准备准确的源码树、索引和试用输入。[配对调查预检](prospective-investigation-operator.md)
- 筹备发布时，以待发布版本的说明确定门禁。以下两份手册记录 v0.17.0 的流程，包含该版特定的命令、案例和审批条件。[v0.17.0 发布清单](release-checklist.md) · [v0.17.0 操作手册](release-operator-runbook.md)

每个已发布标签在发布目录维护一个说明入口。新增开发复盘、回放和审查记录放入 `docs/archive/<版本>/`，并登记到工程记录目录。发布校验使用的版本文件继续沿用其约定路径。
