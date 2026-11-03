# 有界问题与行动恢复：四例开发检查

2026-11-03，使用未提交的工作树执行，控制 HEAD 为 `52fcd2a`，
实际生产源码/契约/脚本指纹见 summary.json。**不是干净提交正式回放，不是质量验收。**
准确 Doris 基线为 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`；只读 Git 对象，不启停服务。

保留原 15 例冻结输入，从原先四项 evidence_required 中分别执行一次生成行动：

| 案例 | 本轮初始调查状态 | 自动问题数 | 行动终态 |
| --- | --- | --- | --- |
| #51008 | evidence_required | 1 | assessed_unreviewed |
| #51168 | evidence_required | 2 | assessed_unreviewed |
| #51188 | clues_found | 2 | assessed_unreviewed |
| #66419 | clues_found | 2 | assessed_unreviewed |

每例只取第一条程序生成的问题，没有向调查输入添加人工根因/路径、审查意见或历史 patch。
选择策略仅用于验证请求衔接，不表示第一条问题是最佳问题或正确职责。
每例三次启动独立 CLI 进程核验“待读 → 待解释 → 待选择”，并保留两个不同父哈希。
片段解释由编排者明确提交 inconclusive，仅说明读到片段与恢复链接有效，没有自动判定根因。
allowed_files / required_tests 始终为空。新增线索不等于职责、最小测试或缺陷覆盖正确。

独立标签未消费、质量指标未计算；参与者意见单独留在 evaluator 审查目录。
原 clean-7e7b6d1-v4 预测和全部旧证据不变。两例状态变化只记作开发导航差异，仍待独立核验。

首次编排错误地使用未提供的包级 `python -m cirrodata_skills` 入口，
失败脚本与输出保留在 orchestration/replay-v1-failed.*；没有通过新增包入口规避错误。
修正编排为既有 `cirrodata_skills.cli` 模块，另建工作区重跑，脚本与输出见 replay-v2.*。
inventory.json 绑定原始 JSON 证据；脚本 SHA-256 另由 summary.json 绑定。
另存每例原始 contract，按报告的 input_sha256 核对，可离线检查准确基线与冻结输入绑定；
临时工作区路径只作原始来源记录，不要求目录仍存在才能核对这些字节。

后续仍需提交后同输入正式对照、独立职责审查及受影响非回退；本材料不授权 Candidate、Executor 或发布。
