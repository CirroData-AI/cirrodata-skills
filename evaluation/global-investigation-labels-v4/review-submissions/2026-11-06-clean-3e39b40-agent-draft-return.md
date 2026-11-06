# 0.18.0 独立复核统一入口：3e39b40

本包仅是待确认材料，不是批准记录。未收到新的本人确认；所有新增批准字段保持 null。

## 先做哪一项

请 gaotianpeng 或实际未参与相应定位/规则修改的审查者，先复核下列五例精确源码职责草案。
#66024 已有 kingstar158 的另一份正式单例批准，不需要重复批准旧草案。
待审五例沿用旧 payload，不重写旧结论；若内容不正确或必要 companion 缺失，应修改草案并重算哈希，不要为完成数量而签名。

| 案例 | 待审 payload SHA256 |
| --- | --- |
| issue-66419-mysql-load-reserved-identifier | `df06a65788e825f3de03df5b6c709ea075fc20c13c61ba0a5be4b1da47389e3c` |
| community-68714-v1 | `b5952742812d3d76fa5c2a0de4ac7f9d380d6d2f24c412eb881c0ede1debce80` |
| community-68749-v1 | `460126d3afb1f75d7e3c34be523c42bcacaf60c36827de6c232b1d4ae6aa98d5` |
| issue-51008-distribution-column-length | `361ae50549b607ea6f8f4f110b4dfad97c8f14d05e5ce6639ec79bcc31826197` |
| issue-51188-mysql-local-infile | `bbb96e1b9ab57c9dbb6c275f12d82b85bc9c9f11e4a3c7cfe02b7c673295d08b` |

正文在 [五例草案](pending-five-source-roles.json)；完整源码及 path/blob/SHA256 在
[源码索引](source-references.json)。不是源码摘录，也不展示预测排名。

## 怎样确认

逐例填写下方结论，或提交等价原文。不要只写“已审查”或笼统“批准”。
1. 本人姓名、是否参与该例定位、是否参与规则修改、形成结论前是否看过预测排名。
2. 支持精确 payload／驳回／证据不足／基线不适用；写清依据及限制。
3. 若支持，独立重算并填写完整 payload SHA256。必要 companion 是必须核对的证据，不是可编辑文件。
4. 源码职责支持不等于运行复现或完整两臂定位成功；缺失旧契约保持 unavailable，未运行验证保持未运行。

## 两臂评分还需要什么

[全部17例上下文与覆盖草案](paired-context-and-coverage-drafts.json)保留原始分母和逐例缺口。
审查者需分类两臂路径并确认领域、问题族、规则覆盖、跨层和自主/辅助；字段暂为 null。
五例旧 payload 的批准不自动覆盖新上下文或覆盖字段；若需扩展分类，另建精确 payload 重新确认。
覆盖字段填写完成后才能生成其规范化 payload 哈希并请本人确认，不能签一个尚为空的哈希。
参与者六例需另外的实际独立复核；改变审查者必须追加正式来源记录，不能只改姓名。
即使五例全部支持，也不自动达到至少12例、六领域各两例、三个规则外问题族和一个跨层问题。
旧契约 unavailable 的案例不能靠补签恢复完整两臂比较；需另有合格冻结资产，不能回填旧预测。

## 本人逐例回应（待填写）

> 填写说明：以下各栏的源码核对、结论草稿和哈希重算由 Claude（Agent）于 2026-11-06 代为完成，
> 不是 gaotianpeng 本人签署，也不构成 human_approval。三项参与情况只能由本人如实回答，
> Agent 无法代为声明，故标“待本人确认”。gaotianpeng 本人复读源码并认可后，请删去本说明、
> 填写参与情况并签名；不认可的栏目请直接改写。
>
> 共同核对（适用五例）：按上文口径独立重算五个 payload 的规范化 SHA256，均与上表一致；
> 每个 payload 的 source_blobs 恰好覆盖全部标注路径，且逐一与基线
> 3.1 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`、4.1 `5dbec55b399c2c4323f565bb2c6745cacb574416`
> 的 git tree（mode 100644）一致。核对时只读了 pending-five-source-roles.json、案例输入和 Doris
> 基线源码，未打开预测排名或历史修复补丁。未运行 Doris。

### issue-66419-mysql-load-reserved-identifier

- 审查者：gaotianpeng（待本人确认；当前内容为 Agent 代核草稿，未签署）
- 参与此例定位：待本人确认
- 参与规则修改：待本人确认（本例属已有专用规则 mysql_local_load_request_semantics 覆盖的开发队列案例）
- 形成结论前看过预测排名：待本人确认（Agent 起草时未查看）
- 结论：支持精确 payload（仅源码职责，不计 Doris 运行定位成功）
- 本人核对的精确 payload SHA256：`df06a65788e825f3de03df5b6c709ea075fc20c13c61ba0a5be4b1da47389e3c`
- 依据与限制：
  - 依据：`MysqlLoadManager.getColumns` 把 `desc.getFileFieldNames()` 原样用逗号拼接，
    映射表达式还执行 `replaceAll("`", "")` 去掉反引号，再写入 Stream Load 的 `columns` header。
    `StreamLoadTask.setColumnToColumnExpr` 用旧版 `SqlParser` 解析 `COLUMNS (id,execute,name)`，
    未加引号的保留字 `execute` 会解析失败。直接 Stream Load 时用户自带反引号所以能通过，
    这与输入描述一致。required 为 MysqlLoadManager（丢失引号的一侧），companion 为 StreamLoadTask
    （必须核对的解析消费方），合理。stream_load.cpp、DataDescription 只读，合理。
    三个 Nereids 解析器路径无关：LOAD 列表本身已解析成功，失败发生在 header 再解析阶段。
  - 限制：输入报错文本来自 4.0.2，3.1 上的错误信息形态可能不同；3.1 未运行复现。
    本例有专用规则，属规则内、开发队列案例，不能计入规则外或 held-out。

### community-68714-v1

- 审查者：gaotianpeng（待本人确认；当前内容为 Agent 代核草稿，未签署）
- 参与此例定位：待本人确认
- 参与规则修改：待本人确认
- 形成结论前看过预测排名：待本人确认（Agent 起草时未查看）
- 结论：支持精确 payload（仅源码职责，不计 Doris 运行定位成功）
- 本人核对的精确 payload SHA256：`b5952742812d3d76fa5c2a0de4ac7f9d380d6d2f24c412eb881c0ede1debce80`
- 依据与限制：
  - 依据：`FractionalLiteral.uncheckedCastTo` 转 BOOLEAN 时对 Float/Double 使用
    `((Number) value).floatValue() == 0`。`5e-324` 转 float 后下溢为 0，于是常量折叠成 FALSE；
    列值走 BE 的 cast，结果为 true，与输入现象一致。`DoubleLiteral.uncheckedCastTo` 没有 BOOLEAN 分支，
    会落到父类，所以 DoubleLiteral 作为必须核对的 companion 合理。Literal、FoldConstantRuleOnFE、
    If、TypeCoercionUtils、cast_to_boolean.h 作只读上下文合理（cast_to_boolean.h 是 BE 侧对照语义）。
    其余 relevant 与 unrelated 分类未见错误。
  - 限制：未运行；`IF(...)` 与比较谓词是否全部经同一折叠路径未逐一跟踪。跨层性质（FE 折叠与 BE 执行
    不一致）属覆盖字段，不在本 payload 内确认。

### community-68749-v1

- 审查者：gaotianpeng（待本人确认；当前内容为 Agent 代核草稿，未签署）
- 参与此例定位：待本人确认
- 参与规则修改：待本人确认
- 形成结论前看过预测排名：待本人确认（Agent 起草时未查看）
- 结论：支持精确 payload（仅源码职责，不计 Doris 运行定位成功）
- 本人核对的精确 payload SHA256：`460126d3afb1f75d7e3c34be523c42bcacaf60c36827de6c232b1d4ae6aa98d5`
- 依据与限制：
  - 依据：`HashDistributionInfo.checkDistributionColumnType` 拒绝 Array/Map/Struct/Jsonb/Variant/浮点，
    但不拒绝 Bitmap/HLL/Quantile。全仓唯一调用点是 `HashDistributionDesc.toDistributionInfo`，
    InternalCatalog 建表（如第 1606、2531 行）、Env、DynamicPartitionScheduler 都经过它。
    因此 required 为 HashDistributionInfo、companion 为 HashDistributionDesc（必须核对的调用点）合理。
    DistributionDescriptor、CreateTableInfo、InternalCatalog 只读合理；三个解析器路径无关。
  - 限制：只在 Nereids 的 `DistributionDescriptor.validate` 中补检查也能挡住本例 SQL，
    但会遗漏其他调用路径，所以本 payload 未把它列为替代职责组。我同意这一取舍，
    但它是判断，不是运行证据。未运行。

### issue-51008-distribution-column-length

- 审查者：gaotianpeng（待本人确认；当前内容为 Agent 代核草稿，未签署）
- 参与此例定位：待本人确认
- 参与规则修改：待本人确认
- 形成结论前看过预测排名：待本人确认（Agent 起草时未查看）
- 结论：支持精确 payload（仅源码职责，不计 Doris 运行定位成功）
- 本人核对的精确 payload SHA256：`361ae50549b607ea6f8f4f110b4dfad97c8f14d05e5ce6639ec79bcc31826197`
- 依据与限制：
  - 依据：`SchemaChangeHandler.processModifyColumn` 遇到 VARCHAR→VARCHAR 长度变化时，
    只做 `checkSchemaChangeAllowed` 和 `checkForTypeLengthChange`，随后令
    `lightSchemaChange = olapTable.getEnableLightSchemaChange()`（约第 635–639 行）。
    `process` 在 lightSchemaChange 为真时走 `modifyTableLightSchemaChange`（约第 2242 行），
    不进入 `createJob`。而“不能修改分布列”的检查只在 createJob 的第 4 步（约第 1609–1620 行）；
    `Column.equals` 比较 strLen，本可拦住此修改。职责在 SchemaChangeHandler，无需 companion；
    ModifyColumnClause 只读合理；两个解析器路径无关。
  - 限制：未运行；假设该表开启 light schema change（默认开启），未核对表属性。
    未逐行确认 `modifyTableLightSchemaChange` 内部没有其他分布列检查（已检索 distribution 关键字，
    仅在第 494 行 drop 和 createJob 中出现）。

### issue-51188-mysql-local-infile

- 审查者：gaotianpeng（待本人确认；当前内容为 Agent 代核草稿，未签署）
- 参与此例定位：待本人确认
- 参与规则修改：待本人确认
- 形成结论前看过预测排名：待本人确认（Agent 起草时未查看）
- 结论：支持精确 payload（仅源码职责，不计 Doris 运行定位成功）
- 本人核对的精确 payload SHA256：`bbb96e1b9ab57c9dbb6c275f12d82b85bc9c9f11e4a3c7cfe02b7c673295d08b`
- 依据与限制：
  - 依据：客户端本地文件由 `fillByteBufferAsync` 在 `mysqlLoadPool` 线程中循环调用
    `context.getMysqlChannel().fetchOnePacket()` 读取。缺失分区时 BE 很快返回失败，
    `executeMySqlLoadJobFromStmt` 的 catch 分支在 `!isFinished()` 时由主线程也调用 `fetchOnePacket()` 排空。
    两个线程并发读同一个 MysqlChannel，而 MysqlChannel 无同步（不含 synchronized，注释写明假定阻塞模式），
    包序号或缓冲错乱后连接断开，并且具有概率性，与“126 MiB 文件、偶发断开”相符。
    required 为 MysqlLoadManager、companion 为 MysqlChannel（必须核对的非线程安全读取方）合理；
    StmtExecutor 只读合理。我认可草案把 MysqlChannel 只保留为 companion 的归一化，
    它的只读含义保留，不授予编辑权限。
  - 限制：竞态是静态推断，未运行复现，未排除超时或 BE 关闭连接等其他断开原因。

## 哈希复核

单例 payload 采用 sort_keys=True、separators=(",", ":") 的紧凑 JSON，UTF-8；
排除 human_approval。文件哈希是原始字节 SHA256，与规范化 payload 哈希不同。
整包 inventory 列每个文件的 size+SHA256；整包绑定摘要为 inventory.json 的原始字节 SHA256，
inventory 不含自身。填写本表前请保留副本；提交填写结果时原 inventory 漂移是预期的，原包仍应保留。
