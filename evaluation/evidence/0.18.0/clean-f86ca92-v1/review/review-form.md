# 新增上下文分类补充表（待审，不是批准）

本表只补新上下文，不撤销或重做已有精确源码职责批准；也不表示Doris运行定位成功。
原始工作单SHA256：`9e8c5170eefcab83af9dcd77715893133ccc2561cb9e7f0a16f7529d870e365b`。
请审查者本人核对准确基线源码，在分类/依据栏填写；允许“证据不足”或提出职责修订。
可选分类：相关上下文／只读上下文／无关／需修订职责组／证据不足。
本次先形成待确认扩展payload，之后仍需本人对精确哈希确认，不能沿用旧批准哈希替新字段签名。
没有填写的字段保持待审；不要将Agent代填草案作为本人确认。

本人姓名：
新增定位／规则参与及预测排名接触情况：
日期：

## issue-51008-distribution-column-length

准确源码基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。
原职责批准payload：`4410308b67dba982611f93e4ee5644540616a239caa72da5d0206bd4ce9f2140`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `pytest/lib/palo_client.py` | `3a7034fef5175373dfc925bd2bd30c8b826c0547` | 待审 | 待填 |

本例结论／需修订之处：

## issue-51188-mysql-local-infile

准确源码基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。
原职责批准payload：`585d3dcb5384b21598f1f80cf8ca70a560b0c4ef4d6797a87392123868c574df`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/LoadColumnsInfo.java` | `26fc24578230396832135d60a394a89a760e671f` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/UnifiedLoadStmt.java` | `996a3334b4daf94b34a897e5fe6b54a1d577c39b` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/common/proc/LoadProcDir.java` | `8201c0176e07760629d6ccc6424937f84bc60b65` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/load/LoadExprTransformUtils.java` | `e8498b0aff7fd332634cbfbdc4d4d29556ae0352` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManager.java` | `c35e898ad05b33bd897503339e21a3387bce388d` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManagerAdapter.java` | `4191f4d5dddeb8750ed21c71ded8d86d035b6758` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BulkLoadDataDesc.java` | `7d87d878fb8f90d5d81ab803ac0f7980109179fc` | 待审 | 待填 |

本例结论／需修订之处：

## issue-66419-mysql-load-reserved-identifier

准确源码基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。
原职责批准payload：`d5952d4522fb361343403cb39d2ef754d3c96bc10e0448d98eca864702182697`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/LoadColumnsInfo.java` | `26fc24578230396832135d60a394a89a760e671f` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/UnifiedLoadStmt.java` | `996a3334b4daf94b34a897e5fe6b54a1d577c39b` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/common/proc/LoadProcDir.java` | `8201c0176e07760629d6ccc6424937f84bc60b65` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/load/LoadExprTransformUtils.java` | `e8498b0aff7fd332634cbfbdc4d4d29556ae0352` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManager.java` | `c35e898ad05b33bd897503339e21a3387bce388d` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManagerAdapter.java` | `4191f4d5dddeb8750ed21c71ded8d86d035b6758` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BulkLoadDataDesc.java` | `7d87d878fb8f90d5d81ab803ac0f7980109179fc` | 待审 | 待填 |

本例结论／需修订之处：

## community-68714-v1

准确源码基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。
原职责批准payload：`d8ee6e3dc5a4f9e642d9f922febf28c2428c91b6f70dbb2fe1720559b1847e0b`（保持不变）。

| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |
| --- | --- | --- | --- |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnBE.java` | `fb88caa081b6c5b3caafdf349d33af45289d73f3` | 待审 | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SimplifyInPredicate.java` | `b66db8e66f0d03b3d3b4c95c382410eb6d299c50` | 待审 | 待填 |
| `regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_cast.groovy` | `d8e04a11afd4d1bfdfd4b74904c2c95e823e1d4e` | 待审 | 待填 |

本例结论／需修订之处：

