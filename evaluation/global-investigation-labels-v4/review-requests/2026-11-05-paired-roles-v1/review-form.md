# 两臂结构化职责与领域复核（待实际填写）

本表没有批准效力。原参与者意见和十一例独立粗粒度结论保留，不能把分析者引用自动当作必要文件。
上下文按路径排序，不展示预测排名。准确 blob、输入和两臂绑定见同目录 review-work.json、baseline.json、candidate.json。
旧单臂表仍保留；请基于这份两臂并集确认，填 unknown 不会被视为支持或批准。

对下列九例分别填写：必要职责替代组（每组的 required_files / required_companions / read_only_context，明确无 companion 时填“无”）；其余每条路径标“相关／无关／未定”；补 domain、problem_family、是否无专用路径规则、是否跨层、是否含人工提示及依据。
字段转成精确 payload 后会另请实际审查者确认哈希，本表原有“支持草案”不自动批准新 payload。

## issue-50939-numeric-date-cast

现有状态：participant_response；已记录审查者：kingstar158。

本次保留，不自动生成正向标签。参与者案例需另有真实独立复核；基线不适用案例不计为定位成功。

## issue-51008-distribution-column-length

现有状态：participant_response；已记录审查者：kingstar158。

本次保留，不自动生成正向标签。参与者案例需另有真实独立复核；基线不适用案例不计为定位成功。

## issue-51062-modulo-boundary

现有状态：participant_response；已记录审查者：kingstar158。

本次保留，不自动生成正向标签。参与者案例需另有真实独立复核；基线不适用案例不计为定位成功。

## issue-51168-create-view-analysis

现有状态：participant_response；已记录审查者：kingstar158。

本次保留，不自动生成正向标签。参与者案例需另有真实独立复核；基线不适用案例不计为定位成功。

## issue-51188-mysql-local-infile

现有状态：participant_response；已记录审查者：kingstar158。

本次保留，不自动生成正向标签。参与者案例需另有真实独立复核；基线不适用案例不计为定位成功。

## issue-60213-cloud-restore-state

现有状态：structured_label_required；已记录审查者：gaotianpeng。

必要职责组：待填。

必要 companion：待填（无则明确填“无”）。

只读上下文：待填。

领域／问题族：待填。

专用路径规则外／跨层／人工提示情况及依据：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java | 待填 |

实际审查者结论及署名：待填，不预选支持。

## issue-64803-string-split-return

现有状态：participant_response；已记录审查者：kingstar158。

本次保留，不自动生成正向标签。参与者案例需另有真实独立复核；基线不适用案例不计为定位成功。

## issue-64828-integer-division-boundary

现有状态：structured_label_required；已记录审查者：gaotianpeng。

必要职责组：待填。

必要 companion：待填（无则明确填“无”）。

只读上下文：待填。

领域／问题族：待填。

专用路径规则外／跨层／人工提示情况及依据：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| be/src/vec/functions/int_div.cpp | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/analysis/AnalyticExpr.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/analysis/ArithmeticExpr.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ArithmeticFunctionBinder.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/IntegralDivide.java | 待填 |
| fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/GenerateFunction.java | 待填 |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/FunctionTest.java | 待填 |
| regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy | 待填 |

实际审查者结论及署名：待填，不预选支持。

## issue-66419-mysql-load-reserved-identifier

现有状态：structured_label_required；已记录审查者：gaotianpeng。

必要职责组：待填。

必要 companion：待填（无则明确填“无”）。

只读上下文：待填。

领域／问题族：待填。

专用路径规则外／跨层／人工提示情况及依据：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 待填 |

实际审查者结论及署名：待填，不预选支持。

## development-68716-41-v1

现有状态：structured_label_required；已记录审查者：gaotianpeng。

必要职责组：待填。

必要 companion：待填（无则明确填“无”）。

只读上下文：待填。

领域／问题族：待填。

专用路径规则外／跨层／人工提示情况及依据：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| be/src/exprs/function/function_string_search.cpp | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/catalog/BuiltinScalarFunctions.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SubstringIndex.java | 待填 |
| regression-test/suites/function_p0/test_substring_index.groovy | 待填 |
| regression-test/suites/function_p0/test_substring_index_columns.groovy | 待填 |
| regression-test/suites/function_p0/test_substring_index_simple.groovy | 待填 |
| regression-test/suites/nereids_function_p0/scalar_function/S.groovy | 待填 |
| regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy | 待填 |
| regression-test/suites/nereids_p0/sql_functions/string_functions/test_string_function.groovy | 待填 |
| regression-test/suites/query_p0/sql_functions/string_functions/test_string_function.groovy | 待填 |

实际审查者结论及署名：待填，不预选支持。

## development-69490-41-v1

现有状态：baseline_not_applicable；已记录审查者：gaotianpeng。

本次保留，不自动生成正向标签。参与者案例需另有真实独立复核；基线不适用案例不计为定位成功。

## community-68714-v1

现有状态：structured_label_required；已记录审查者：gaotianpeng。

必要职责组：待填。

必要 companion：待填（无则明确填“无”）。

只读上下文：待填。

领域／问题族：待填。

专用路径规则外／跨层／人工提示情况及依据：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| be/src/exprs/function/if.cpp | 待填 |
| be/src/exprs/vcondition_expr.h | 待填 |
| be/test/exprs/function/function_num_if_test.cpp | 待填 |
| be/test/format/orc/orc_convert_to_orc_literal_test.cpp | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/stats/ExpressionEstimation.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/If.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeV2Literal.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/IntegerLikeLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/NumericLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/StringLikeLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/TimeV2Literal.java | 待填 |
| fe/fe-core/src/test/java/org/apache/doris/nereids/rules/expression/rules/NestedCaseWhenCondToLiteralTest.java | 待填 |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteralTest.java | 待填 |
| regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy | 待填 |

实际审查者结论及署名：待填，不预选支持。

## community-68722-v1

现有状态：structured_label_required；已记录审查者：gaotianpeng。

必要职责组：待填。

必要 companion：待填（无则明确填“无”）。

只读上下文：待填。

领域／问题族：待填。

专用路径规则外／跨层／人工提示情况及依据：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| be/src/core/data_type/convert_field_to_type.cpp | 待填 |
| be/src/exprs/function/cast/cast_to_basic_number_common.h | 待填 |
| be/src/exprs/function/cast/variant_v2/cast_variant_to_scalar.cpp | 待填 |
| be/test/format/orc/orc_convert_to_orc_literal_test.cpp | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/analysis/DecimalLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/check/CheckCast.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Cast.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/IntegerLikeLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/NumericLiteral.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/StringLikeLiteral.java | 待填 |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteralTest.java | 待填 |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteralTest.java | 待填 |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteralTest.java | 待填 |
| regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy | 待填 |
| regression-test/suites/query_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy | 待填 |

实际审查者结论及署名：待填，不预选支持。

## community-68749-v1

现有状态：structured_label_required；已记录审查者：gaotianpeng。

必要职责组：待填。

必要 companion：待填（无则明确填“无”）。

只读上下文：待填。

领域／问题族：待填。

专用路径规则外／跨层／人工提示情况及依据：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 待填 |

实际审查者结论及署名：待填，不预选支持。

## community-69062-v1

现有状态：structured_label_required；已记录审查者：gaotianpeng。

必要职责组：待填。

必要 companion：待填（无则明确填“无”）。

只读上下文：待填。

领域／问题族：待填。

专用路径规则外／跨层／人工提示情况及依据：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 待填 |

实际审查者结论及署名：待填，不预选支持。

## community-55729-v1

现有状态：baseline_not_applicable；已记录审查者：gaotianpeng。

本次保留，不自动生成正向标签。参与者案例需另有真实独立复核；基线不适用案例不计为定位成功。

两臂证据限制：original_contract_or_attempt_unavailable、query_mismatch；不据此重建或替换旧预测。

## community-66024-v1

现有状态：structured_label_required；已记录审查者：gaotianpeng。

必要职责组：待填。

必要 companion：待填（无则明确填“无”）。

只读上下文：待填。

领域／问题族：待填。

专用路径规则外／跨层／人工提示情况及依据：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| be/src/http/http_handler_with_auth.cpp | 待填 |
| be/src/service/http_service.cpp | 待填 |
| be/test/http/http_auth_test.cpp | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/analysis/ShowCacheHotSpotStmt.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/meta/MetaService.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/BootstrapFinishAction.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/restv2/AddStoragePolicyAction.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/restv2/ESCatalogAction.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/resource/Tag.java | 待填 |
| fe/fe-core/src/main/java/org/apache/doris/system/SystemInfoService.java | 待填 |
| regression-test/suites/auth_p0/test_http_meta_databases_auth.groovy | 待填 |
| regression-test/suites/auth_p0/test_http_meta_tables_auth.groovy | 待填 |

实际审查者结论及署名：待填，不预选支持。

两臂证据限制：original_contract_or_attempt_unavailable、query_mismatch；不据此重建或替换旧预测。
