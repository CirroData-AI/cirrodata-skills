# 新增上下文分类补充表（待审，不是批准）

本表只补新上下文，不撤销或重做已有精确源码职责批准；也不表示Doris运行定位成功。
原始工作单SHA256：`d65977818ae8092cb387c21434316d366b3ddc6471b724927c0316717dde72a7`。
请审查者本人核对准确基线源码，在分类/依据栏填写；允许“证据不足”或提出职责修订。
可选分类：相关上下文／只读上下文／无关／需修订职责组／证据不足。
本次先形成待确认扩展payload，之后仍需本人对精确哈希确认，不能沿用旧批准哈希替新字段签名。
没有填写的字段保持待审；不要将Agent代填草案作为本人确认。

本人姓名：
新增定位／规则参与及预测排名接触情况：
日期：

## issue-51008-distribution-column-length

准确源码基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。
原职责批准payload：`361ae50549b607ea6f8f4f110b4dfad97c8f14d05e5ce6639ec79bcc31826197`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `fe/fe-core/src/main/java/org/apache/doris/alter/Alter.java` | `0414bae1a606c51f37f537c5238761c934d71d7e` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/binlog/BinlogManager.java` | `04a46ff82f97580bb0f886d52d71efd4f3948643` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/catalog/InternalSchemaInitializer.java` | `ab04e5dab19179d29a1b7512f76b2cb3a76f649a` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/datasource/ExternalCatalog.java` | `9e95d58db007957f85056c20d49079e8b180a148` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/datasource/iceberg/IcebergMetadataOps.java` | `bf91cc33a0cd711dd20564ca6166809e1aebd4b8` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/datasource/operations/ExternalMetadataOps.java` | `5936d8c5c2a3aefb6c3205f463f78ae0d0c333fa` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/persist/EditLog.java` | `b80a084c33f2a6770aa056539c98e357baa64b0a` | 待审 | 待填 |
| `pytest/sys/test_sys_backup_restore/test_sys_snapshot_restore.py` | `40173efc2056c20ed3b28d3f7b8833d2d4307fa3` | 待审 | 待填 |
| `pytest/sys/test_sys_materialized_view_2.py` | `187d7cc50b08200ca23fa5b4ce28ca4d0774c593` | 待审 | 待填 |
| `regression-test/suites/schema_change_p0/modify_col_type_agg/schema_change_modify_mv_column_type_agg.groovy` | `b4be34c76f6a3589ada0e6219f10c5e06a27efb1` | 待审 | 待填 |

本例结论／需修订之处：

## issue-51188-mysql-local-infile

准确源码基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。
原职责批准payload：`bbb96e1b9ab57c9dbb6c275f12d82b85bc9c9f11e4a3c7cfe02b7c673295d08b`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `extension/DataX/doriswriter/src/main/java/com/alibaba/datax/plugin/writer/doriswriter/DorisStreamLoadObserver.java` | `2a23a07fac4c776fa94c91aae1db1d4f5ad635ef` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateRoutineLoadStmt.java` | `b16ef30876048b8077f1618c249731512d75f63a` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/clone/BackendLoadStatistic.java` | `1856d91a716beeebb86c6c67734d508b8b4df286` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/clone/LoadStatisticForTag.java` | `60a0d147917f6f69cc49035434d318a97cbe631e` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/cloud/load/CloudLoadManager.java` | `1ab541bcb29914ecedac7aeb81de90f6ff64e613` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/cloud/load/CloudRoutineLoadManager.java` | `399b33e32d476120dd02f465b02be70892ce6602` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/LoadAction.java` | `5af0f0e4990f7769f5183f082ccb48b5ca289797` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/task/StreamLoadTask.java` | `23117ec8d4aa8682482844cac1266b2a7ecf587a` | 待审 | 待填 |
| `pytest/sys/test_sys_delete_load.py` | `50880afde1c93b4e73b12e778ee5f84f6210c6df` | 待审 | 待填 |

本例结论／需修订之处：

## issue-66419-mysql-load-reserved-identifier

准确源码基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。
原职责批准payload：`df06a65788e825f3de03df5b6c709ea075fc20c13c61ba0a5be4b1da47389e3c`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `extension/DataX/doriswriter/src/main/java/com/alibaba/datax/plugin/writer/doriswriter/DorisStreamLoadObserver.java` | `2a23a07fac4c776fa94c91aae1db1d4f5ad635ef` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateRoutineLoadStmt.java` | `b16ef30876048b8077f1618c249731512d75f63a` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/clone/BackendLoadStatistic.java` | `1856d91a716beeebb86c6c67734d508b8b4df286` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/clone/LoadStatisticForTag.java` | `60a0d147917f6f69cc49035434d318a97cbe631e` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/cloud/load/CloudLoadManager.java` | `1ab541bcb29914ecedac7aeb81de90f6ff64e613` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/cloud/load/CloudRoutineLoadManager.java` | `399b33e32d476120dd02f465b02be70892ce6602` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/LoadAction.java` | `5af0f0e4990f7769f5183f082ccb48b5ca289797` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/mysql/MysqlChannel.java` | `27a057817085263d284ae9b17f41bad56878c74c` | 待审 | 待填 |
| `pytest/sys/test_sys_delete_load.py` | `50880afde1c93b4e73b12e778ee5f84f6210c6df` | 待审 | 待填 |

本例结论／需修订之处：

## community-68714-v1

准确源码基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。
原职责批准payload：`b5952742812d3d76fa5c2a0de4ac7f9d380d6d2f24c412eb881c0ede1debce80`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/DistributionDesc.java` | `83205deef2fdffb5a4a95d83ce5d8f5bf943bf19` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/HashDistributionDesc.java` | `6fbc931341d5498fc054972292be3095e38d4b08` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/LiteralExpr.java` | `8091ffd280342ab81bb3e75f484c13a1462e8f17` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/RandomDistributionDesc.java` | `4ffc24fdb19a2c52f75156e4731f2f71cafb307e` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java` | `a1f4688cb666936aca45fcf814ae3a41099316c8` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java` | `35dbf8a8b34c5d704dfbeef2fdda8c8265e27453` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/types/BooleanType.java` | `708801a883f32bdf9ce25184a959daf92bf8442e` | 待审 | 待填 |

本例结论／需修订之处：

## community-68749-v1

准确源码基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。
原职责批准payload：`460126d3afb1f75d7e3c34be523c42bcacaf60c36827de6c232b1d4ae6aa98d5`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `be/src/exec/sink/vrow_distribution.cpp` | `460467d74e1c1bb170a57c23d11cdbd7c97f28b7` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/DistributionDesc.java` | `83205deef2fdffb5a4a95d83ce5d8f5bf943bf19` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/RandomDistributionDesc.java` | `4ffc24fdb19a2c52f75156e4731f2f71cafb307e` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/catalog/OlapTable.java` | `5aa46f8a57b10a9f32a32fbc5323098e0e3b5d58` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/catalog/TableIf.java` | `ef9a823fd01e3199c19cf47d2d432355a2099f36` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/datasource/CatalogIf.java` | `6a08bfab63a5ab22d1849c57f8999850022eb1b8` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/datasource/hive/HMSExternalTable.java` | `a727d4386f774ac30e72e2389fac5eb660d27373` | 待审 | 待填 |
| `regression-test/suites/jsonb_p0/test_jsonb_distribution_column.groovy` | `e26616e0d4050253aeb00226de0a93a7a48e6227` | 待审 | 待填 |

本例结论／需修订之处：

