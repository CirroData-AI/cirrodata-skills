# 0.18.0 覆盖标签本人回执（可填写，不是已批准记录）

状态：pending。此前五例源码职责已签署；本次不重复签署源码职责，也不批准发布或Doris运行成功。
请实际审查者核对覆盖分类后，仅填写本人负责的小节；不要由Agent代签。

材料：[覆盖草案与说明](../review-requests/2026-11-06-coverage-v2/README.md)、
[精确覆盖payload](../review-requests/2026-11-06-coverage-v2/coverage-draft.json)、
[规则及来源证据](../review-requests/2026-11-06-coverage-v2/evidence.json)。

本回执固定绑定coverage-draft.json原始文件SHA256：
`928869d6d27a139c9e04d60b19eb41812498d02b0d77b67a5cbe95ea1f2ad3c9`。
summary-v9 SHA256：`e5c43e7993d319231d029432e3cfeca2ff3a10bfed38d08c6b2fe1ac7e4b6c6c`。
单例payload用紧凑JSON（sort_keys=True、separators=(",", ":")、UTF-8、排除human_approval）计算。
若不支持某项，列明案例与修订，不为凑门槛签署。修改草案后须重新生成哈希，不沿用此处旧哈希。

## gaotianpeng：五例覆盖分类

以下是待本人核对的固定范围，不是本人已经批准。支持本节，表示确认下列完整payload，
包括domain、problem_family、without_dedicated_path_rule、cross_layer、assistance及basis。

| 案例 | 主领域 | 规则外 | 跨层 | 冻结首轮方式 | 精确覆盖payload SHA256 |
| --- | --- | --- | --- | --- | --- |
| #68714 | FE analysis/rewrite | 是 | 是 | autonomous | `7e2bae57a0644113572b3199548f8a49bd94d2b317119534443757e39807be29` |
| #68749 | catalog/schema-change | 是 | 否 | autonomous | `aeeb66fc227b6d41c8ca9447ffe5d04a4628b4d9b889353e68e3a0bea7d50e65` |
| #51008 | catalog/schema-change | 否 | 否 | autonomous | `9000a6f07f55ff9e5c5fedb3196753be652ff192cc4e29ff7db6deb3577dece3` |
| #51188 | LOAD/protocol | 否 | 否 | autonomous | `1e2bcd1c1533733fad8144501e44b9679c0bb7e06965ad8d6e32f8d33b62d287` |
| #66419 | LOAD/protocol | 否 | 否 | autonomous | `cf321b8267dcd256268b3a4a2e0dbdca2e1dbf9cdd4144633c929a4002d491e6` |

关键边界：规则外不是完全无规则或held-out；跨层不是双方都要修改；autonomous仅指冻结首轮，
不包括后续辅助源码审查、片段提示或恢复。未运行、版本风险、表属性前提、替代组取舍及静态推断限制保留。

请本人填写以下三行即可，不必重新复制五个哈希；本人明确支持本节就绑定上方固定哈希及案例范围。

- 本人姓名：gaotianpeng
- 本人结论（支持本节所列五例精确覆盖payload／部分支持并逐例说明／驳回／需修改）：支持本节所列五例精确覆盖payload
- 日期、例外或修订意见：2026-11-06

## #66024不再请求无效补签

#66024保留已有源码职责批准，但旧契约unavailable，无法确认原始两臂自主/辅助属性。
因此v2不生成其覆盖payload，不请求kingstar158签署，不把它填入auth领域成功门槛。
v1未批准提案原样保留，不能将其assistance草案当作已确认事实。

## 后续消费

保存本文件并向会话提供路径或本人原文。由严格消费器验证后追加正式覆盖批准，不改冻结草案和旧结果。
当前正式获批覆盖为0，不预先计算精度。即使五例覆盖获批，也不自动满足整版12例、六领域等门槛。
