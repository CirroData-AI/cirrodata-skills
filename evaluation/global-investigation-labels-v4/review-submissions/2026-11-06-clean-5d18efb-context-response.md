# 可编辑回执：5d18efb 新增上下文补充

请只填写本文件，不修改封存证据包内的表或JSON。
原封存表SHA256：`e776bdb78ef90535bb6336c51e190c2d3edb0c95b70d1740c069c26092910ef1`。
证据包inventory SHA256：`c37912082f9d29e0972603dc4112a4b9ff7b227f2c2b78339304bc3438c02128`。
本回执初始为待审，不是本人批准；原职责批准保持原样，新增字段不得复用旧批准哈希。

# 新增上下文分类补充表（待审，不是批准）

本表只补新上下文，不撤销或重做已有精确源码职责批准；也不表示Doris运行定位成功。
原始工作单SHA256：`d65977818ae8092cb387c21434316d366b3ddc6471b724927c0316717dde72a7`。
请审查者本人核对准确基线源码，在分类/依据栏填写；允许“证据不足”或提出职责修订。
可选分类：相关上下文／只读上下文／无关／需修订职责组／证据不足。
本次先形成待确认扩展payload，之后仍需本人对精确哈希确认，不能沿用旧批准哈希替新字段签名。
没有填写的字段保持待审；不要将Agent代填草案作为本人确认。

本人姓名：gaotianpeng
新增定位／规则参与及预测排名接触情况：没有参与，页没有新增定位/规则
日期：20261107

## issue-51008-distribution-column-length

准确源码基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。
原职责批准payload：`361ae50549b607ea6f8f4f110b4dfad97c8f14d05e5ce6639ec79bcc31826197`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `fe/fe-core/src/main/java/org/apache/doris/alter/Alter.java` | `0414bae1a606c51f37f537c5238761c934d71d7e` | 只读上下文 | `processAlterOlapTable`把ALTER子句交给`schemaChangeHandler.process`（约152–240行），是进入职责文件的调用方；本身不做分布列检查。 |
| `fe/fe-core/src/main/java/org/apache/doris/binlog/BinlogManager.java` | `04a46ff82f97580bb0f886d52d71efd4f3948643` | 无关 | `addModifyTableAddOrDropColumns`（272行）只在light schema change日志回放后记录binlog，发生在缺失检查之后。 |
| `fe/fe-core/src/main/java/org/apache/doris/catalog/InternalSchemaInitializer.java` | `ab04e5dab19179d29a1b7512f76b2cb3a76f649a` | 无关 | `getModifyColumnClauses`只为内部统计表构造ModifyColumnClause，与用户表分布列校验无关。 |
| `fe/fe-core/src/main/java/org/apache/doris/datasource/ExternalCatalog.java` | `9e95d58db007957f85056c20d49079e8b180a148` | 无关 | `modifyColumn`（1601行）转发给外部表metadataOps；本例为内表OLAP，不经过。 |
| `fe/fe-core/src/main/java/org/apache/doris/datasource/iceberg/IcebergMetadataOps.java` | `bf91cc33a0cd711dd20564ca6166809e1aebd4b8` | 无关 | Iceberg外表`modifyColumn`实现，不走SchemaChangeHandler。 |
| `fe/fe-core/src/main/java/org/apache/doris/datasource/operations/ExternalMetadataOps.java` | `5936d8c5c2a3aefb6c3205f463f78ae0d0c333fa` | 无关 | 外表元数据接口的默认`modifyColumn`，不在内表路径上。 |
| `fe/fe-core/src/main/java/org/apache/doris/persist/EditLog.java` | `b80a084c33f2a6770aa056539c98e357baa64b0a` | 无关 | 1124–1130行只回放`replayModifyTableLightSchemaChange`；校验应在写日志前完成，回放不是修复点。 |
| `pytest/sys/test_sys_backup_restore/test_sys_snapshot_restore.py` | `40173efc2056c20ed3b28d3f7b8833d2d4307fa3` | 无关 | 只有对非分布列v3改为varchar(5000)的快照恢复用例，不覆盖分布列长度修改。 |
| `pytest/sys/test_sys_materialized_view_2.py` | `187d7cc50b08200ca23fa5b4ce28ca4d0774c593` | 无关 | 物化视图上的增删列和修改类型用例，未测分布列VARCHAR长度修改。 |
| `regression-test/suites/schema_change_p0/modify_col_type_agg/schema_change_modify_mv_column_type_agg.groovy` | `b4be34c76f6a3589ada0e6219f10c5e06a27efb1` | 无关 | 断言的是"Can not modify column contained by mv"（77–78行），不是分布列检查；可作测试写法参考，但不承担本例职责。 |

本例结论／需修订之处：只读1、无关9；不需要修订职责组，原批准payload `361ae505…` 不变。新增路径中没有承担分布列检查的文件。限制：未运行Doris。

## issue-51188-mysql-local-infile

准确源码基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。
原职责批准payload：`bbb96e1b9ab57c9dbb6c275f12d82b85bc9c9f11e4a3c7cfe02b7c673295d08b`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `extension/DataX/doriswriter/src/main/java/com/alibaba/datax/plugin/writer/doriswriter/DorisStreamLoadObserver.java` | `2a23a07fac4c776fa94c91aae1db1d4f5ad635ef` | 无关 | DataX外部插件，通过HTTP调用Stream Load，不经过FE MySQL LOAD。 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateRoutineLoadStmt.java` | `b16ef30876048b8077f1618c249731512d75f63a` | 无关 | Routine Load语句解析，与MySQL LOAD DATA LOCAL路径无关。 |
| `fe/fe-core/src/main/java/org/apache/doris/clone/BackendLoadStatistic.java` | `1856d91a716beeebb86c6c67734d508b8b4df286` | 无关 | tablet均衡的负载统计，"Load"只是名称相同。 |
| `fe/fe-core/src/main/java/org/apache/doris/clone/LoadStatisticForTag.java` | `60a0d147917f6f69cc49035434d318a97cbe631e` | 无关 | tablet均衡的负载统计，"Load"只是名称相同。 |
| `fe/fe-core/src/main/java/org/apache/doris/cloud/load/CloudLoadManager.java` | `1ab541bcb29914ecedac7aeb81de90f6ff64e613` | 无关 | 继承LoadManager，只覆写`createLoadJobFromStmt`（Broker/Insert/Copy）；Cloud模式下MySQL LOAD由`MysqlLoadManager.selectBackendForMySqlLoad`经`StreamLoadHandler.selectBackend`选BE，不经过本类。 |
| `fe/fe-core/src/main/java/org/apache/doris/cloud/load/CloudRoutineLoadManager.java` | `399b33e32d476120dd02f465b02be70892ce6602` | 无关 | Cloud Routine Load管理器，不在MySQL LOAD路径上。 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/LoadAction.java` | `5af0f0e4990f7769f5183f082ccb48b5ca289797` | 无关 | FE HTTP `_stream_load`入口；MysqlLoadManager直接对`selectBackendForMySqlLoad`返回的BE地址发HttpPut（346、435–460行），不经过FE LoadAction。 |
| `fe/fe-core/src/main/java/org/apache/doris/task/StreamLoadTask.java` | `23117ec8d4aa8682482844cac1266b2a7ecf587a` | 无关 | 本例是两线程并发调用`MysqlChannel.fetchOnePacket`；StreamLoadTask在BE请求后的列解析（500行）不参与读包竞态。它在#66419中是companion，不能跨例沿用。 |
| `pytest/sys/test_sys_delete_load.py` | `50880afde1c93b4e73b12e778ee5f84f6210c6df` | 无关 | delete/隐藏列导入用例，不涉及LOCAL INFILE或列名引用。 |

本例结论／需修订之处：9项均无关；不需要修订职责组，原批准payload `bbb96e1b…` 不变。候选在"Load"关键词上过度匹配：负载统计、Routine Load、DataX、HTTP入口都被选中。

## issue-66419-mysql-load-reserved-identifier

准确源码基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。
原职责批准payload：`df06a65788e825f3de03df5b6c709ea075fc20c13c61ba0a5be4b1da47389e3c`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `extension/DataX/doriswriter/src/main/java/com/alibaba/datax/plugin/writer/doriswriter/DorisStreamLoadObserver.java` | `2a23a07fac4c776fa94c91aae1db1d4f5ad635ef` | 无关 | DataX外部插件，通过HTTP调用Stream Load，不经过FE MySQL LOAD。 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateRoutineLoadStmt.java` | `b16ef30876048b8077f1618c249731512d75f63a` | 无关 | Routine Load语句解析，与MySQL LOAD DATA LOCAL路径无关。 |
| `fe/fe-core/src/main/java/org/apache/doris/clone/BackendLoadStatistic.java` | `1856d91a716beeebb86c6c67734d508b8b4df286` | 无关 | tablet均衡的负载统计，"Load"只是名称相同。 |
| `fe/fe-core/src/main/java/org/apache/doris/clone/LoadStatisticForTag.java` | `60a0d147917f6f69cc49035434d318a97cbe631e` | 无关 | tablet均衡的负载统计，"Load"只是名称相同。 |
| `fe/fe-core/src/main/java/org/apache/doris/cloud/load/CloudLoadManager.java` | `1ab541bcb29914ecedac7aeb81de90f6ff64e613` | 无关 | 继承LoadManager，只覆写`createLoadJobFromStmt`（Broker/Insert/Copy）；Cloud模式下MySQL LOAD由`MysqlLoadManager.selectBackendForMySqlLoad`经`StreamLoadHandler.selectBackend`选BE，不经过本类。 |
| `fe/fe-core/src/main/java/org/apache/doris/cloud/load/CloudRoutineLoadManager.java` | `399b33e32d476120dd02f465b02be70892ce6602` | 无关 | Cloud Routine Load管理器，不在MySQL LOAD路径上。 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/LoadAction.java` | `5af0f0e4990f7769f5183f082ccb48b5ca289797` | 无关 | FE HTTP `_stream_load`入口；MysqlLoadManager直接对`selectBackendForMySqlLoad`返回的BE地址发HttpPut（346、435–460行），不经过FE LoadAction。 |
| `fe/fe-core/src/main/java/org/apache/doris/mysql/MysqlChannel.java` | `27a057817085263d284ae9b17f41bad56878c74c` | 无关 | MySQL包读写（300行`fetchOnePacket`），只搬运文件字节，不生成或解析`columns` header。它在#51188中是companion，不能跨例沿用。 |
| `pytest/sys/test_sys_delete_load.py` | `50880afde1c93b4e73b12e778ee5f84f6210c6df` | 无关 | delete/隐藏列导入用例，不涉及LOCAL INFILE或列名引用。 |

本例结论／需修订之处：9项均无关；不需要修订职责组，原批准payload `df06a657…` 不变。限制同#51188，候选在"Load"关键词上过度匹配。

## community-68714-v1

准确源码基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。
原职责批准payload：`b5952742812d3d76fa5c2a0de4ac7f9d380d6d2f24c412eb881c0ede1debce80`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/DistributionDesc.java` | `83205deef2fdffb5a4a95d83ce5d8f5bf943bf19` | 无关 | 建表分布描述；本例是常量BOOLEAN折叠，与分布无关。 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/HashDistributionDesc.java` | `6fbc931341d5498fc054972292be3095e38d4b08` | 无关 | HASH分布描述，与常量折叠无关。 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/LiteralExpr.java` | `8091ffd280342ab81bb3e75f484c13a1462e8f17` | 无关 | 旧优化器按字符串构造字面量（52–80行FLOAT/DOUBLE→FloatLiteral）；Nereids折叠路径在`FractionalLiteral.uncheckedCastTo`（89行`isBooleanType`分支），不调用这里。限制：未逐一排除旧优化器回退路径。 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/RandomDistributionDesc.java` | `4ffc24fdb19a2c52f75156e4731f2f71cafb307e` | 无关 | RANDOM分布描述，与本例无关。 |
| `fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java` | `a1f4688cb666936aca45fcf814ae3a41099316c8` | 无关 | 分布列类型检查，属于#68749，不在本例路径上。 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java` | `35dbf8a8b34c5d704dfbeef2fdda8c8265e27453` | 无关 | Nereids建表分布校验，与常量折叠无关。 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/types/BooleanType.java` | `708801a883f32bdf9ce25184a959daf92bf8442e` | 无关 | 只是目标类型单例（27行），被`targetType.isBooleanType()`引用，不含转换逻辑。 |

本例结论／需修订之处：7项均无关；不需要修订职责组，原批准payload `b5952742…` 不变。其中6项是"distribution"类路径，疑与#68749的检索词混入有关，未核实原因。限制：LiteralExpr未逐一排除旧优化器回退。

## community-68749-v1

准确源码基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。
原职责批准payload：`460126d3afb1f75d7e3c34be523c42bcacaf60c36827de6c232b1d4ae6aa98d5`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `be/src/exec/sink/vrow_distribution.cpp` | `460467d74e1c1bb170a57c23d11cdbd7c97f28b7` | 无关 | BE写入时的分区和行分发（49–92行）；本例缺的是FE建表时的类型拒绝，BE不需要改。 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/DistributionDesc.java` | `83205deef2fdffb5a4a95d83ce5d8f5bf943bf19` | 只读上下文 | `toDistributionInfo`（65行）是基类多态入口，经它分派到companion `HashDistributionDesc`；本身不做类型检查。 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/RandomDistributionDesc.java` | `4ffc24fdb19a2c52f75156e4731f2f71cafb307e` | 无关 | RANDOM分布的`toDistributionInfo`（61行）不涉及分布列类型；本例是HASH分布。 |
| `fe/fe-core/src/main/java/org/apache/doris/catalog/OlapTable.java` | `5aa46f8a57b10a9f32a32fbc5323098e0e3b5d58` | 无关 | 只是建表后读取分布列（`getDistributionColumnNames`等，569、1260行），不负责建表校验。 |
| `fe/fe-core/src/main/java/org/apache/doris/catalog/TableIf.java` | `ef9a823fd01e3199c19cf47d2d432355a2099f36` | 无关 | `isDistributionColumn`等默认方法（634–642行），只是查询接口。 |
| `fe/fe-core/src/main/java/org/apache/doris/datasource/CatalogIf.java` | `6a08bfab63a5ab22d1849c57f8999850022eb1b8` | 无关 | 只声明`createTable`接口（200行），实际校验在InternalCatalog→HashDistributionDesc。 |
| `fe/fe-core/src/main/java/org/apache/doris/datasource/hive/HMSExternalTable.java` | `a727d4386f774ac30e72e2389fac5eb660d27373` | 无关 | Hive外表的分布列查询（1020–1026行），不在内表建表路径上。 |
| `regression-test/suites/jsonb_p0/test_jsonb_distribution_column.groovy` | `e26616e0d4050253aeb00226de0a93a7a48e6227` | 相关上下文 | 断言JSONB/Variant分布列被拒（27–44行），是同一检查已有的回归用例，补Bitmap/HLL/Quantile断言的自然位置；只是测试，不是职责或编辑许可。 |

本例结论／需修订之处：相关1、只读1、无关6；不需要修订职责组，原批准payload `460126d3…` 不变。groovy用例只作相关上下文，不扩展为必需测试。


