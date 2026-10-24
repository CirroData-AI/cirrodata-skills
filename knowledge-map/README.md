# 知识库的实际消费边界

2026-10-13 审查：下列分类依据代码读取和字段消费，不把“随 wheel 打包”或“通过 YAML 校验”视为运行时规则已生效。

| 文件 | 实际用途 / 消费方 |
|---|---|
| `localization-rules.yaml` | `patch_planner.py`、`context_pack.py` 的共享定位、编辑范围与 required-tests 契约 |
| `investigation-semantics.yaml` | `replay investigate` 消费通用 SQL 类型/调用排除项和调查操作 token；当前开发补充路径无关的子查询 LIMIT/排序组合，只影响只读调查，不生成 Manifest 编辑许可或 required-tests |
| `branch-capabilities.yaml`、`branch-overlays.yaml` | `qualification.py` 与 `localization_rules.py` 的精确基线、分支检查和源码/测试差异选择 |
| `modules.yaml`、`files.yaml`、`development-patterns.yaml`、`test-map.yaml`、`docs-map.yaml`、`risk-map.yaml`、`review-rules.yaml`、`router.yaml` | `route_request.py` 消费记录形成路由建议；`pr_check.py` 另消费 router 和 patterns。建议不等于 Manifest 编辑许可 |
| `directories.yaml` | 目录参考资料；校验器检查记录和路径。路由器虽加载此文件，但没有直接消费其记录计算路由；输出目录主要来自其他映射 |
| `commands.yaml` | 命令参考及跨文件引用校验；不是 CLI/Makefile 的命令分派表，修改它不会增加可执行入口 |
| `pr-checklist.yaml` | 人工检查清单及 review-rule 引用校验；PR checker 加载它，但未逐条执行 checklist |
| `validation-rules.yaml` | 校验设计参考；实际执行逻辑在 `validate_knowledge_map.py`，不是读取此文件生成全部校验器 |
| `case-card-template.yaml` | 人工案例模板；`case_card.py` 自行构造产物，不按此模板动态生成 |
| `release-policy.yaml` | 人工治理参考及发布包必需文件；实际发布判定由 release/readiness、team-trial 和归档校验脚本执行 |

后六类保留为已发布参考资产，不宣称自动执行。删除或迁移需同步修改 required-files、
router/commands 的交叉引用和发布包契约；仅搜索不到生产函数直接调用，不足以判定可安全删除。
原 `domain-skills/` 空占位文件已经不在 Git 跟踪清单中；本地残留 `.DS_Store` 不属于产品资产。

分支差异只通过版本化 overlay 生效。上述旧参考文件中的 branch-3.1 描述不构成 4.0/4.1
资格证明，也不能覆盖 `branch-capabilities.yaml`、实际部署证据或严格门禁。
