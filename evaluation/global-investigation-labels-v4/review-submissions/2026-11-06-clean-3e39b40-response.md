# 0.18.0 独立复核回执（可填写）

状态：pending，尚无本人批准。本文件是可填写回执，不是正式结构化标签。
请实际审查者本人填写，不由Agent扮演gaotianpeng或代签。

冻结材料：[统一审查包](../review-requests/2026-11-06-clean-3e39b40-v1/review-form.md)
及[五例精确payload](../review-requests/2026-11-06-clean-3e39b40-v1/pending-five-source-roles.json)。
原审查包inventory SHA256：`8a254d4196e8bb00f8c73ba746718717d9a61c43b04a56b77a3c768ea928e430`。
请只填写本回执，不修改冻结包、pending payload、human_approval或structured-labels.json。

2026-11-06 已收到[Agent代核草稿](2026-11-06-clean-3e39b40-agent-draft-return.md)，
按[归档核对记录](2026-11-06-clean-3e39b40-agent-draft-audit.json)保留，尚无gaotianpeng本人签署。
请本人在下方追加实际回应；不要删除旧草稿中的代核说明，也不要仅改名将其变成本人记录。
若沿用旧草案，请逐例确认精确哈希及参与情况；若修订职责，先生成新payload再确认新哈希。

## 填写要求

每例分别写明参与情况，不默认所有案例均独立。可支持精确payload、驳回、证据不足或基线不适用。
如支持，请本人阅读源码、核对职责和完整哈希后填写；若草案有误，写出修订，不批准有误的旧哈希。
必要companion是必须核对的证据，不是编辑许可。源码职责支持不等于Doris运行验证或完整两臂定位成功。

哈希口径：`json.dumps(payload, sort_keys=True, separators=(",", ":"))`，UTF-8，排除human_approval。
以下“待核对”哈希不是本人已经批准；本人确认栏保持空白，等实际审查后填写。

## Agent 代核草稿说明（待本人确认）

2026-11-06 由 Claude（Agent）按用户要求，把统一审查包中代核草稿的结论、重算哈希、依据与限制誊入下方各例。
这些内容不是 gaotianpeng 本人回应，也不构成 human_approval。
- 审查者本人姓名、三项参与情况、确认日期留空，由本人填写。
- “本人核对并确认的完整payload SHA256”也留空。Agent 重算的哈希单列为“Agent重算”行，本人核对后再填入确认栏。
- 本人认可时，请把各例“结论”“依据”中的“Agent代核草稿，待本人确认”改为本人表述并签名；不认可的请直接改写或驳回。

Agent 核对范围：独立重算五个规范化 payload SHA256，均与“待核对”值一致。
每例 source_blobs 恰好覆盖全部标注路径，并与基线 git tree 逐一一致（mode 100644）：
- 3.1：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`
- 4.1：`5dbec55b399c2c4323f565bb2c6745cacb574416`

Agent 只读了 pending payload、案例输入和 Doris 基线源码，未查看预测排名或历史修复补丁，也未运行 Doris。

### #66419：issue-66419-mysql-load-reserved-identifier

待核对payload SHA256：`df06a65788e825f3de03df5b6c709ea075fc20c13c61ba0a5be4b1da47389e3c`

- 审查者本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：gaotianpeng确认：支持精确payload（仅源码职责，不计Doris运行定位成功）
- Agent重算payload SHA256（非本人确认）：`df06a65788e825f3de03df5b6c709ea075fc20c13c61ba0a5be4b1da47389e3c`
- 本人核对并确认的完整payload SHA256（仅支持时填写）：df06a65788e825f3de03df5b6c709ea075fc20c13c61ba0a5be4b1da47389e3c
- 依据、修订建议及限制：gaotianpeng确认。
  - 依据：`MysqlLoadManager.getColumns` 把 `desc.getFileFieldNames()` 原样用逗号拼接，映射表达式还执行 ``replaceAll("`", "")``，再写入 Stream Load 的 `columns` header。随后 `StreamLoadTask.setColumnToColumnExpr` 用旧版 `SqlParser` 解析 `COLUMNS (id,execute,name)`，未加引号的保留字 `execute` 解析失败。直接 Stream Load 时用户自带反引号，所以能通过。
  - 职责判断：required 为 MysqlLoadManager（丢失引号的一侧），companion 为 StreamLoadTask（必须核对的解析消费方）。stream_load.cpp、DataDescription 只读。三个 Nereids 解析器路径无关，因为 LOAD 列表本身已解析成功，失败发生在 header 再解析阶段。
  - 限制：输入报错来自 4.0.2，3.1 上的错误形态可能不同，且 3.1 未运行复现。本例有专用规则，属规则内开发队列案例，不计入规则外或 held-out。
- 确认日期：2026-11-06

### #68714：community-68714-v1

待核对payload SHA256：`b5952742812d3d76fa5c2a0de4ac7f9d380d6d2f24c412eb881c0ede1debce80`

- 审查者本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：没有
- 结论（支持精确payload／驳回／证据不足／基线不适用）：gaotianpeng确认：支持精确payload（仅源码职责，不计Doris运行定位成功）
- Agent重算payload SHA256（非本人确认）：`b5952742812d3d76fa5c2a0de4ac7f9d380d6d2f24c412eb881c0ede1debce80`
- 本人核对并确认的完整payload SHA256（仅支持时填写）：b5952742812d3d76fa5c2a0de4ac7f9d380d6d2f24c412eb881c0ede1debce80
- 依据、修订建议及限制：gaotianpeng确认。
  - 依据：`FractionalLiteral.uncheckedCastTo` 转 BOOLEAN 时，对 Float/Double 使用 `((Number) value).floatValue() == 0`。`5e-324` 转 float 下溢为 0，常量因此折叠为 FALSE；列值走 BE cast，结果为 true。
  - 职责判断：`DoubleLiteral.uncheckedCastTo` 无 BOOLEAN 分支，会落到父类，所以 DoubleLiteral 作为必须核对的 companion。Literal、FoldConstantRuleOnFE、If、TypeCoercionUtils、cast_to_boolean.h 只读，其中 cast_to_boolean.h 是 BE 对照语义。其余 relevant 与 unrelated 分类未见错误。
  - 限制：未运行。`IF(...)` 与比较谓词是否全部经同一折叠路径，未逐一跟踪。跨层性质属覆盖字段，不在本 payload 内确认。
- 确认日期：2026-11-06

### #68749：community-68749-v1

待核对payload SHA256：`460126d3afb1f75d7e3c34be523c42bcacaf60c36827de6c232b1d4ae6aa98d5`

- 审查者本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：没有
- 结论（支持精确payload／驳回／证据不足／基线不适用）：gaotianpeng确认：支持精确payload（仅源码职责，不计Doris运行定位成功）
- Agent重算payload SHA256（非本人确认）：`460126d3afb1f75d7e3c34be523c42bcacaf60c36827de6c232b1d4ae6aa98d5`
- 本人核对并确认的完整payload SHA256（仅支持时填写）：460126d3afb1f75d7e3c34be523c42bcacaf60c36827de6c232b1d4ae6aa98d5
- 依据、修订建议及限制：gaotianpeng确认。
  - 依据：`HashDistributionInfo.checkDistributionColumnType` 拒绝 Array/Map/Struct/Jsonb/Variant/浮点，但不拒绝 Bitmap/HLL/Quantile。它的唯一调用点是 `HashDistributionDesc.toDistributionInfo`，InternalCatalog（1606、2531 行）、Env、DynamicPartitionScheduler 都经过该调用点。
  - 职责判断：required 为 HashDistributionInfo，companion 为 HashDistributionDesc。DistributionDescriptor、CreateTableInfo、InternalCatalog 只读，三个解析器路径无关。
  - 限制：只在 Nereids 的 `DistributionDescriptor.validate` 中补检查也能挡住本例 SQL，但会遗漏其他调用路径，所以未列为替代职责组。这一取舍是判断，不是运行证据。未运行。
- 确认日期：2026-11-06

### #51008：issue-51008-distribution-column-length

待核对payload SHA256：`361ae50549b607ea6f8f4f110b4dfad97c8f14d05e5ce6639ec79bcc31826197`

- 审查者本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：没有
- 结论（支持精确payload／驳回／证据不足／基线不适用）：gaotianpeng确认：支持精确payload（仅源码职责，不计Doris运行定位成功）
- Agent重算payload SHA256（非本人确认）：`361ae50549b607ea6f8f4f110b4dfad97c8f14d05e5ce6639ec79bcc31826197`
- 本人核对并确认的完整payload SHA256（仅支持时填写）：361ae50549b607ea6f8f4f110b4dfad97c8f14d05e5ce6639ec79bcc31826197
- 依据、修订建议及限制：gaotianpeng确认。
  - 依据：`SchemaChangeHandler.processModifyColumn` 遇到 VARCHAR→VARCHAR 长度变化时，只调用 `checkSchemaChangeAllowed` 与 `checkForTypeLengthChange`，随后 `lightSchemaChange = olapTable.getEnableLightSchemaChange()`（约 635–639 行）。`process` 在 lightSchemaChange 为真时走 `modifyTableLightSchemaChange`（约 2242 行），不进入 `createJob`。“不能修改分布列”的检查只在 createJob 第 4 步（约 1609–1620 行）；`Column.equals` 比较 strLen，本可拦住此修改。
  - 职责判断：职责在 SchemaChangeHandler，无需 companion。ModifyColumnClause 只读，两个解析器路径无关。
  - 限制：未运行。假设该表开启 light schema change（默认开启），未核对表属性。在 SchemaChangeHandler 中检索 distribution 关键字，只在 494 行（drop）与 createJob 中出现，未逐行审阅 `modifyTableLightSchemaChange`。
- 确认日期：2026-11-06

### #51188：issue-51188-mysql-local-infile

待核对payload SHA256：`bbb96e1b9ab57c9dbb6c275f12d82b85bc9c9f11e4a3c7cfe02b7c673295d08b`

- 审查者本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：gaotianpeng确认：支持精确payload（仅源码职责，不计Doris运行定位成功）
- Agent重算payload SHA256（非本人确认）：`bbb96e1b9ab57c9dbb6c275f12d82b85bc9c9f11e4a3c7cfe02b7c673295d08b`
- 本人核对并确认的完整payload SHA256（仅支持时填写）：bbb96e1b9ab57c9dbb6c275f12d82b85bc9c9f11e4a3c7cfe02b7c673295d08b
- 依据、修订建议及限制：gaotianpeng确认。
  - 依据：客户端本地文件由 `fillByteBufferAsync` 在 `mysqlLoadPool` 线程中循环调用 `context.getMysqlChannel().fetchOnePacket()` 读取。缺失分区时 BE 很快返回失败，`executeMySqlLoadJobFromStmt` 的 catch 分支在 `!isFinished()` 时由主线程也调用 `fetchOnePacket()` 排空。两线程因此并发读同一个 MysqlChannel，而 MysqlChannel 没有同步（不含 synchronized，注释写明假定阻塞模式），这与“大文件、偶发断开”相符。
  - 职责判断：required 为 MysqlLoadManager，companion 为 MysqlChannel（必须核对的非线程安全读取方），StmtExecutor 只读。草稿认可把 MysqlChannel 仅保留为 companion 的归一化：只读含义保留，不授予编辑权限。
  - 限制：竞态是静态推断，未运行复现，也未排除超时或 BE 关闭连接等其他断开原因。
- 确认日期：2026-11-06

## 不随本回执自动批准的事项

#66024已存在另一份精确批准，不重复签署。新两臂上下文、领域、问题族、规则覆盖、跨层、
自主/辅助分类仍需另外核对精确payload。本回执不自动满足12例／六领域等完整门槛。
旧契约unavailable、未运行验证、不计完整两臂定位成功等限制保留。

填写后向当前会话提供本文件路径或本人逐例原文；由严格消费器验证后追加正式记录，不覆盖旧记录。
