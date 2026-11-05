# 0.18.0 结构化角色补充表

状态：待人工填写；不是已批准标签。请另存新文件填写，不覆盖本表、worklist 或旧审查记录。

绑定 worklist SHA-256：`100de57a3de65029c0d3194c4a260ef97213c61e4e56b6d24668a3228fa71bc3`。
对应当前独立支持的 9 例；已有粗粒度意见不重审，以下只补具体角色。当前材料由看过预测的分析者整理，
不是新的盲测。上下文仅按路径排序，不显示预测排名。请以源码职责、反证和适用基线判断，不照抄引用。

填写规则：

- 明确必要文件组及必要 companion；可有替代组，组内角色不能重叠。
- 逐项标注展示上下文为 relevant 或 unrelated；不确定填 unknown，不强迫二选一。
- 必要职责文件可以不在当前上下文中；请补全准确路径，不用“最相似的候选”代替。
- 确认没有 companion 或只读上下文时明确填“无”；空白不是豁免。
- 工具随后在准确干净源码中核对并绑定 blob，形成完整 payload 哈希，再由原审查者确认。
- 此处不授权 Manifest、Candidate、Executor、部署或发布。未知项保留，不计为正确。

准确源码、引用全文及反证见 [原职责包](../../review-packet.json) 与 [worklist.json](worklist.json)。
本表只对应 758b02e 归档的展示上下文，不是最终两臂质量比较的完整上下文全集；
后续预测新增路径或对照臂缺少分类时需要追加，不自动视为无关或相关。

## issue-60213-cloud-restore-state

既有审查者：`gaotianpeng`；准确源码：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

必要职责组（逐组填写准确路径）：待填

必要 companion：待填

只读上下文：待填

补充职责文件/反证/不确定项：待填

源码引用（仅是分析者选材，不是角色答案）：

- `fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java` L612–620
- `fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java` L240–258
- `fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java` L2784–2805
- `fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java` L312–324

| 展示上下文路径 | relevant / unrelated / unknown |
| --- | --- |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java` | 待填 |

本例补充人及明确结论：待填

## issue-64828-integer-division-boundary

既有审查者：`gaotianpeng`；准确源码：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

必要职责组（逐组填写准确路径）：待填

必要 companion：待填

只读上下文：待填

补充职责文件/反证/不确定项：待填

源码引用（仅是分析者选材，不是角色答案）：

- `be/src/vec/functions/int_div.cpp` L30–38
- `be/src/vec/functions/int_div.h` L33–65

| 展示上下文路径 | relevant / unrelated / unknown |
| --- | --- |
| `be/src/vec/functions/int_div.cpp` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/AnalyticExpr.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/ArithmeticExpr.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ArithmeticFunctionBinder.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/IntegralDivide.java` | 待填 |
| `fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/GenerateFunction.java` | 待填 |
| `fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/FunctionTest.java` | 待填 |
| `regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy` | 待填 |

本例补充人及明确结论：待填

## issue-66419-mysql-load-reserved-identifier

既有审查者：`gaotianpeng`；准确源码：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

必要职责组（逐组填写准确路径）：待填

必要 companion：待填

只读上下文：待填

补充职责文件/反证/不确定项：待填

源码引用（仅是分析者选材，不是角色答案）：

- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java` L271–287
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java` L399–403

| 展示上下文路径 | relevant / unrelated / unknown |
| --- | --- |
| `fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java` | 待填 |

本例补充人及明确结论：待填

## development-68716-41-v1

既有审查者：`gaotianpeng`；准确源码：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

必要职责组（逐组填写准确路径）：待填

必要 companion：待填

只读上下文：待填

补充职责文件/反证/不确定项：待填

源码引用（仅是分析者选材，不是角色答案）：

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java` L802–827
- `be/src/exprs/function/function_string_search.cpp` L505–535

| 展示上下文路径 | relevant / unrelated / unknown |
| --- | --- |
| `be/src/exprs/function/function_string_search.cpp` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/catalog/BuiltinScalarFunctions.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SubstringIndex.java` | 待填 |
| `regression-test/suites/function_p0/test_substring_index.groovy` | 待填 |
| `regression-test/suites/function_p0/test_substring_index_columns.groovy` | 待填 |
| `regression-test/suites/function_p0/test_substring_index_simple.groovy` | 待填 |
| `regression-test/suites/nereids_function_p0/scalar_function/S.groovy` | 待填 |
| `regression-test/suites/nereids_p0/sql_functions/string_functions/test_string_function.groovy` | 待填 |
| `regression-test/suites/query_p0/sql_functions/string_functions/test_string_function.groovy` | 待填 |

本例补充人及明确结论：待填

## community-68714-v1

既有审查者：`gaotianpeng`；准确源码：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

必要职责组（逐组填写准确路径）：待填

必要 companion：待填

只读上下文：待填

补充职责文件/反证/不确定项：待填

源码引用（仅是分析者选材，不是角色答案）：

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java` L89–104
- `be/src/exprs/function/cast/cast_to_boolean.h` L69–78

| 展示上下文路径 | relevant / unrelated / unknown |
| --- | --- |
| `be/src/exprs/function/if.cpp` | 待填 |
| `be/test/format/orc/orc_convert_to_orc_literal_test.cpp` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/DateLiteral.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/stats/ExpressionEstimation.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/If.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteral.java` | 待填 |
| `fe/fe-core/src/test/java/org/apache/doris/nereids/rules/expression/rules/NestedCaseWhenCondToLiteralTest.java` | 待填 |
| `fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteralTest.java` | 待填 |
| `regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy` | 待填 |
| `regression-test/suites/query_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy` | 待填 |

本例补充人及明确结论：待填

## community-68722-v1

既有审查者：`gaotianpeng`；准确源码：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

必要职责组（逐组填写准确路径）：待填

必要 companion：待填

只读上下文：待填

补充职责文件/反证/不确定项：待填

源码引用（仅是分析者选材，不是角色答案）：

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java` L48–71
- `be/src/exprs/function/cast/cast_to_int.h` L87–95

| 展示上下文路径 | relevant / unrelated / unknown |
| --- | --- |
| `be/src/core/data_type/convert_field_to_type.cpp` | 待填 |
| `be/src/exprs/function/cast/cast_to_basic_number_common.h` | 待填 |
| `be/src/exprs/function/cast/variant_v2/cast_variant_to_scalar.cpp` | 待填 |
| `be/test/format/orc/orc_convert_to_orc_literal_test.cpp` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/DecimalLiteral.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/check/CheckCast.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Cast.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteral.java` | 待填 |
| `fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteralTest.java` | 待填 |
| `regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy` | 待填 |
| `regression-test/suites/query_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy` | 待填 |

本例补充人及明确结论：待填

## community-68749-v1

既有审查者：`gaotianpeng`；准确源码：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

必要职责组（逐组填写准确路径）：待填

必要 companion：待填

只读上下文：待填

补充职责文件/反证/不确定项：待填

源码引用（仅是分析者选材，不是角色答案）：

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java` L75–130
- `fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java` L58–79

| 展示上下文路径 | relevant / unrelated / unknown |
| --- | --- |
| `fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java` | 待填 |

本例补充人及明确结论：待填

## community-69062-v1

既有审查者：`gaotianpeng`；准确源码：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

必要职责组（逐组填写准确路径）：待填

必要 companion：待填

只读上下文：待填

补充职责文件/反证/不确定项：待填

源码引用（仅是分析者选材，不是角色答案）：

- `be/src/storage/index/inverted/inverted_index_writer.cpp` L239–253
- `be/src/storage/index/inverted/inverted_index_writer.cpp` L360–389

| 展示上下文路径 | relevant / unrelated / unknown |
| --- | --- |
| `fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java` | 待填 |

本例补充人及明确结论：待填

## community-66024-v1

既有审查者：`gaotianpeng`；准确源码：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

必要职责组（逐组填写准确路径）：待填

必要 companion：待填

只读上下文：待填

补充职责文件/反证/不确定项：待填

源码引用（仅是分析者选材，不是角色答案）：

- `fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java` L86–93
- `fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java` L108–122

| 展示上下文路径 | relevant / unrelated / unknown |
| --- | --- |
| `be/src/http/http_handler_with_auth.cpp` | 待填 |
| `be/src/service/http_service.cpp` | 待填 |
| `be/test/http/http_auth_test.cpp` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/meta/MetaService.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/BootstrapFinishAction.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/restv2/AddStoragePolicyAction.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/restv2/ESCatalogAction.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/resource/Tag.java` | 待填 |
| `fe/fe-core/src/main/java/org/apache/doris/system/SystemInfoService.java` | 待填 |
| `regression-test/suites/auth_p0/test_http_meta_databases_auth.groovy` | 待填 |

本例补充人及明确结论：待填
