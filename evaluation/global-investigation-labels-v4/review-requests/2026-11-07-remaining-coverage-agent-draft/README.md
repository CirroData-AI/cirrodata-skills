# 剩余六例职责/覆盖 Agent 草稿（未签署）

**这是 Agent 草稿，不是批准。** `drafts.json` 中 status=`agent_draft_unsigned`，reviewer=null，
每行 human_approval=null，没有 independence_attested。不修改封存证据包、structured-labels.json 或任何既有批准。

- 控制面：5d18efb；质量基线仍为 0d6317b；summary_sha256 `e5c43e79…6c6c`。
- 所有标签路径和两臂观察路径的 blob 已用 `git ls-tree` 在准确基线（7f5ba43 / 5dbec55）核对；两臂上下文全部分类，无未分类路径。
- 规则外判定使用 5d18efb 的 patch_planner 规则探测（方法同 coverage-v2/operator.py）。
- 有效性只按 top-5 父目录代理逐臂判断 complete_responsibility_hit，未计算整体召回率。
- payload_sha256 = sha256(json.dumps(payload, sort_keys=True, separators=(",",":")))，不含 human_approval。

| 案例 | 领域 | 问题族 | 规则外 | 跨层 | assistance | 基线臂/候选臂命中 | 主要阻塞 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| issue-60213 | storage/recovery | cloud_restore_replay_reserve_replica_state | 否 | 否 | autonomous | 否/否 | 待人工批准；基线臂blocked |
| issue-64828 | BE scalar/execution | integer_division_min_by_minus_one_overflow | 否 | 否 | autonomous | 否/否 | 待人工批准；int_div.h未进入任一臂 |
| development-68716 | BE scalar/execution | substring_index_overlapping_delimiter_fe_be_parity | 否 | 是 | autonomous | 是/否 | 待人工批准；规范语义未定 |
| community-68722 | FE analysis/rewrite | double_to_largeint_literal_column_parity | 是 | 是 | autonomous | 是/是 | 待人工批准；证据不足（FE/BE哪侧为准） |
| community-69062 | storage/recovery | inverted_index_untokenized_embedded_nul_write | 是 | 否 | autonomous | 否/否 | 待人工批准；证据不足；基线臂空上下文 |
| community-66024 | auth/transaction | http_metadata_privilege_filtering | 是 | 否 | unknown | 否/否 | 原始契约unavailable；unknown不可消费；必要companion为测试 |

66024 沿用既有精确批准标签（a55ecc59…），不重新起草；只补覆盖字段草稿，该行不可评分。

**门槛仍未满足**：至少12个合格案例、六领域各2例、3个规则外问题族、1个跨层问题族。
即使上述五例全部获人工批准，也只增加规则外族 68722、69062 两个，且不足12例；没有运行复现，不是发布就绪。
