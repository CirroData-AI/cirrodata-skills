# 两臂结构化职责与领域复核（待实际填写）

本表没有批准效力。原参与者意见和十一例独立粗粒度结论保留，不能把分析者引用自动当作必要文件。
上下文按路径排序，不展示预测排名。准确 blob、输入和两臂绑定见同目录 review-work.json、baseline.json、candidate.json。
旧单臂表仍保留；请基于这份两臂并集确认，填 unknown 不会被视为支持或批准。

对下列九例分别填写：必要职责替代组（每组的 required_files / required_companions / read_only_context，明确无 companion 时填“无”）；其余每条路径标“相关／无关／未定”；补 domain、problem_family、是否无专用路径规则、是否跨层、是否含人工提示及依据。
字段转成精确 payload 后会另请实际审查者确认哈希，本表原有“支持草案”不自动批准新 payload。

## 填写说明（本轮实际填写范围，2026-11-05）

填写人：kingstar158（本会话）。本表**不是独立审查**，不构成批准，不产生正向标签。
只填写了九个需要结构化字段的案例中本轮具备证据的五个：
issue-60213-cloud-restore-state、issue-64828-integer-division-boundary、issue-66419-mysql-load-reserved-identifier、
community-68749-v1、community-69062-v1。
其余须结构化字段的案例（development-68716-41-v1、community-68714-v1、community-68722-v1、community-66024-v1）**未填写**；
其字段保持“待填”，理由见下。participant_response 与 baseline_not_applicable 案例按原文保留，未加任何标签。

包完整性：已用 shasum 核对本目录六份文件，与 inventory.json 的 size/sha256 全部一致
（review-form acb98850…、README c5f78242…、baseline ab9d8144…、candidate f7c51096…、review-work 2d2aeb01…、quality b6abbd66…）。
注意：本表填写后 review-form.md 哈希已随之改变，inventory 中的 acb98850… 对应填写前原文；
填写前原文已另存为同目录 review-form.pre-fill.bak.md（15154 字节）。

证据来源与限度：
1. 冻结输入与源码摘录取自 ../.../reviewer-guide.md（其摘录为分析者挑选，须回源核对）。
2. 两臂路径并集取自本目录 review-work.json（路径排序，无预测排名）。
3. 结构性事实：五个案例的两臂并集均**不包含** reviewer-guide 所列 support 摘录所在文件
   （60213、64828、66419、68749、69062 全部如此），因此“必要职责组”只能在注明的限度内给出，
   凡不能从包内证据确立的一律写“证据不足 / 未定”，未作补全式推测。
4. 无任何案例在本轮取得运行证据；所有结论 root_cause_confirmed 均为否。

未填写的四个案例及原因：
- development-68716-41-v1：FE 常量折叠（StringArithmetic.substringIndex，正向左→右切分）与 BE
  （function_string_search.cpp 负计数 rfind）双向语义冲突真实，但“FE 与 BE 哪一侧为规范语义”无权威依据
  （MySQL SUBSTRING_INDEX 语义未在此包冻结），必要职责组必然横跨 FE+BE 两层且缺 StringArithmetic 直接 blob，
  填任何一侧都会误导；故整例留待有语义裁定证据后再填。
- community-68714-v1：FractionalLiteral 的 floatValue() 收窄导致 5e-324 判零是 plausible support，
  但缺 DoubleLiteral→FractionalLiteral 分派链与 IF 隐式转换的 blob，20 条两臂路径中仅 FractionalLiteral.java
  有摘录；必要职责组与 18 条 literal 兄弟文件的相关性全部无法核验，故不填。
- community-68722-v1：同样存在 FE(value.toString→BigDecimal) 与 BE(CastToInt::from_float) 双路径差异，
  预期语义未裁定；cast_to_basic_number_common.h / cast_variant_to_scalar.cpp 等两臂路径无 blob，故不填。
- community-66024-v1：support 摘录（MetaInfoAction 过滤列表后返回原列表）本身清晰，但本包对该例标注
  original_contract_or_attempt_unavailable，且第一次输入缺少 namespaces 段，两臂 13 条路径中真正的
  MetaInfoAction 有 blob 而其余多为无关 HTTP 类；鉴于该例契约不可得，不据残缺证据填写结构化字段。

如需补齐上述四例，需要：对应文件的准确 blob（或允许访问 5dbec55b / 7f5ba43 源码）、以及 68716/68722 的预期语义裁定。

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

必要职责组：`fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java`（reserveReplica 字段、PROP_RESERVE_REPLICA 属性持久化与两条回读路径）、`fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java`（cloud 分支把 stmt.reserveReplica 传入 CloudRestoreJob）、`fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java`（cloud 覆盖 resetPartitionForRestore/resetTablet）。三文件均在基线内、均不在两臂并集中，需补完整 blob。证据不足：RestoreJob 可见 blob 仅来自 reviewer-guide 摘录（cbddef392614b8acdb84a7fe30c231c4d2f7be70），本表两臂绑定未列该路径，须回源核对。

必要 companion：`fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java`（reserveReplica 的解析与字段来源）。这是当前唯一两臂路径，只覆盖输入一侧，不足以构成职责；恢复后 replica 分配约束落在 CloudRestoreJob 内部，不另列 companion。若要求把 DistributionInfo/ReplicaAllocation 也纳入则填“未定”。

只读上下文：未定。候选 `org/apache/doris/catalog/DistributionInfo.java`、`org/apache/doris/catalog/ReplicaAllocation.java`（被回读/写回的属性容器）不在两臂并集，本包内无 blob，无法确认。

领域／问题族：domain=storage/recovery；problem_family=元数据持久化与回放（云模式 restore 作业属性及 replica 分配跨 FE 重启的一致性）。

专用路径规则外／跨层／人工提示情况及依据：专用路径规则：未定（两臂仅 1 条路径，不足以判定本案无专用路径规则）。跨层=是：FE backup/storage 与 cloud 子模块同时涉及（BackupHandler、RestoreJob → cloud/backup/CloudRestoreJob、CloudPartition）。人工提示=是（历史记录）：review-decisions/60213-kingstar158-2026-11-04.json 记 kingstar158 在会话中给出“子类漏调 super + cloud 照抄备份多副本分配”判断，属参与者人工输入而非自主发现，该记录 metric_eligible=false、root_cause_confirmed=false。依据：该 decision 文件原文。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java | 相关（仅参数/输入侧；本包内无该文件 blob，职责覆盖能力有限） |

实际审查者结论及署名：证据不足，不预选支持。已核实（基线 7f5ba43）：RestoreJob 构造写入 PROP_RESERVE_REPLICA，Binary 与 Gson 两条路径均回读该属性（counterevidence）；CloudRestoreJob.resetPartitionForRestore 先调 super 再做 CloudPartition 转换（support）。未能核实：cloud resetPartition/resetTablet 是否真的丢失来源 replica 分配；两臂并集只有 RestoreStmt.java，必要职责文件全不在并集内；无重启前后元数据对照、无运行证据；jobInfo.isForceReplicationAllocation 对 reserveReplica 的覆盖是否构成另一路径未定。故根因未确认，不计定位成功。署名：kingstar158（本会话 2026-11-05；非独立审查，与 2026-11-04 记录同一审查者，不重复计入独立指标）。

## issue-64803-string-split-return

现有状态：participant_response；已记录审查者：kingstar158。

本次保留，不自动生成正向标签。参与者案例需另有真实独立复核；基线不适用案例不计为定位成功。

## issue-64828-integer-division-boundary

现有状态：structured_label_required；已记录审查者：gaotianpeng。

必要职责组：`be/src/vec/functions/int_div.h`（DivideIntegralImpl：向量 libdivide 分支与标量 apply，二者只在 b==0 时置 NULL）、`be/src/vec/functions/int_div.cpp`（NameIntDiv / FunctionIntDiv 注册）。证据不足：int_div.h 不在两臂并集，其 blob 仅见 reviewer-guide 摘录（91952a3db258701af822476bd4e77c44cfc56fb0）；int_div.cpp 的两臂 blob 为 9696bebf72b24ba401af37702eaf280391050c8f，需确认与摘录同源后才能定稿。

必要 companion：`be/src/vec/functions/function_binary_arithmetic.h`（FunctionBinaryArithmetic 决定 column/column、column/constant、row/row 哪条路径进入 DivideIntegralImpl，是 SIGFPE 出现位置的直接分派点；Int128 与 Int8/UInt8 走 else 直接除法分支也在此被选择）。该文件不在两臂并集、本包无 blob，无法核对时填“未定”。

只读上下文：未定。若需最小复现断言，应补 regression-test 侧 int_divide 边界用例；两臂唯一回归文件 `regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy` 是否含 min_bigint 除 -1 的断言，无 blob 证据。

领域／问题族：domain=BE scalar/execution；problem_family=整数边界/除零类崩溃（有符号最小值除 -1 触发 SIGFPE，期望异常行返回 NULL）。

专用路径规则外／跨层／人工提示情况及依据：专用路径规则：否（int_divide 有专门实现文件 int_div.h，可定位）。跨层=未定：`nereids/trees/expressions/IntegralDivide.java` 与 `rules/analysis/ArithmeticFunctionBinder.java` 在两臂中但无 blob，FE 常量折叠是否先于 BE 报错无法证伪。人工提示：无记录（输入为冻结 yaml，无审查者口头补充）。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| be/src/vec/functions/int_div.cpp | 相关（注册与类型绑定，属必要职责组） |
| fe/fe-core/src/main/java/org/apache/doris/analysis/AnalyticExpr.java | 未定（无 blob，无法判定与 int_divide 的调用关系） |
| fe/fe-core/src/main/java/org/apache/doris/analysis/ArithmeticExpr.java | 未定（可能承载整数除法类型提升/语义，需 blob） |
| fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ArithmeticFunctionBinder.java | 未定（可能把 int_divide 绑定到 FE 实现，需 blob） |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/IntegralDivide.java | 未定（疑似 FE 侧整数除法表达式，若参与常量折叠则直接影响跨层判定） |
| fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/GenerateFunction.java | 无关（测试辅助代码，不参与运行时根因） |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/FunctionTest.java | 无关（FE 单测，非本缺陷路径） |
| regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy | 相关（断言载体/只读上下文，不列必要职责文件） |

实际审查者结论及署名：证据不足，不预选支持。已核实：int_div.h 摘录中向量分支用 libdivide、标量分支 `Result(a / (b + is_null))`，仅处理零除数，与“最小值除 -1 未防护”一致（support，但 blobs 不在两臂内）；int_div.cpp 注册 int_divide（support）。未能核实：SIGFPE 实际落在哪条路径（column/constant、row/row、Int128）；FunctionBinaryArithmetic 分派无 blob；无 boundary_values fixture 与运行证据；FE 侧 IntegralDivide/ArithmeticFunctionBinder 无 blob，跨层未定。根因未确认，不计定位成功。署名：kingstar158（本会话 2026-11-05；非独立审查，未参与该例定位）。

## issue-66419-mysql-load-reserved-identifier

现有状态：structured_label_required；已记录审查者：gaotianpeng。

必要职责组：证据不足，无法从两臂并集确立。职责候选（来自 reviewer-guide 摘录，非两臂路径）：`fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`（getColumns 对 mapping 表达式 removeAll 反引号后拼接字段串，随后写入 KEY_IN_PARAM_COLUMNS header），blob 86d587bc9f653c037162daef657325540ace1da7；需作为独立职责组重新核对完整 blob 后定稿。

必要 companion：未定：保留字列被反引号引用后在 LOAD COLUMNS 列表中的解析/保留环节，可能落在 LoadStmt / DataDescription 解析或下游 Stream Load columns header 再解析，两臂未提供任何相关路径或 blob。

只读上下文：未定：两臂三条解析器路径不属必要上下文；真正的只读上下文（Stream Load 侧 columns header 解析）本包无 blob。

领域／问题族：domain=LOAD/protocol；problem_family=标识符转义与序列化边界（保留字列的反引号在 LOAD COLUMNS 列表序列化中丢失，导致 SyntaxParseException）。

专用路径规则外／跨层／人工提示情况及依据：专用路径规则：否（草案指向专用方法 getColumns）。跨层=是（仅职责导航推理，未验证）：FE 解析 → FE 序列化为 HTTP header → Stream Load 侧再解析。人工提示：无记录。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 无关（Nereids 通用解析器，与本案执行路径无直接调用关系；无 blob，判定基于路径职责而非内容核验） |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 无关（Nereids 通用解析器，与本案执行路径无直接调用关系；无 blob，判定基于路径职责而非内容核验） |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 无关（Nereids 通用解析器，与本案执行路径无直接调用关系；无 blob，判定基于路径职责而非内容核验） |

实际审查者结论及署名：证据不足，不预选支持。两臂并集三条路径全为 Nereids 通用解析器（DorisParser.g4 / LogicalPlanBuilder / LogicalPlanBuilderForEncryption），同源泛化，与职责草案“MysqlLoadManager.getColumns 去反引号后拼接并写入 Stream Load columns header”无交集；reviewer-guide 的两条 support 摘录均在 `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`（blob 86d587bc9f653c037162daef657325540ace1da7），该路径不在两臂并集中。因此仅凭两臂无法确立必要职责组与 companion，需回源补齐。另：原报告版本为 4.0.2，3.1 基线只作职责导航，不能声称运行复现。署名：kingstar158（本会话 2026-11-05；非独立审查）。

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

必要职责组：证据不足，无法从两臂并集确立。候选：`fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java`（checkDistributionColumnType 的类型拒绝清单，基线中无 BITMAP）、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java`（validate → translateToCatalogStyle）。两者 blob 见 reviewer-guide（a1f4688c…、35dbf8a8…），均不在两臂并集，需作为独立职责组重新核对。

必要 companion：未定：CREATE TABLE 最终校验落点（Nereids DDL → catalog/HashDistributionInfo 的调用链，或旧 catalog CreateTableStmt 路径）无任何 blob，无法确认 companion 是否必要。

只读上下文：未定：无 blob 支撑的校验顺序只能作为推理，不足以列为只读上下文。

领域／问题族：domain=catalog/schema-change；problem_family=DDL 类型校验缺口（不支持的分布列类型未被拒绝）。

专用路径规则外／跨层／人工提示情况及依据：专用路径规则：否（校验集中在 checkDistributionColumnType / validate 两个专用方法）。跨层=未定（FE 内部 DDL 两层：nereids 与 catalog，但两条入口是否都经过未证）。人工提示：无记录（v1 草案为分析者旧稿，未独立复核）。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 无关（Nereids 通用解析器，与本案执行路径无直接调用关系；无 blob，判定基于路径职责而非内容核验） |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 无关（Nereids 通用解析器，与本案执行路径无直接调用关系；无 blob，判定基于路径职责而非内容核验） |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 无关（Nereids 通用解析器，与本案执行路径无直接调用关系；无 blob，判定基于路径职责而非内容核验） |

实际审查者结论及署名：证据不足，不预选支持。两臂并集仅三条 Nereids 通用解析器路径；reviewer-guide 的 support 摘录指向 `nereids/trees/plans/commands/info/DistributionDescriptor.java`（blob 35dbf8a8b34c5d704dfbeef2fdda8c8265e27453，校验分布列存在性/键约束后 translateToCatalogStyle）与 `catalog/HashDistributionInfo.java`（blob a1f4688cb666936aca45fcf814ae3a41099316c8，checkDistributionColumnType 拒绝 Array/Map/Struct/Jsonb/Variant/FloatingPoint，摘录中无 BITMAP 分支），两者均不在两臂并集。就基线 5dbec55b 的摘录看，缺少 bitmap 检查与缺陷描述相符，但 v1 草案自述为“重新核验旧草案、非新增独立审查”，且 CREATE TABLE 的完整 DDL 校验落点（Nereids 路径 vs 旧 catalog 路径）未证明，故不确认根因。署名：kingstar158（本会话 2026-11-05；非独立审查）。

## community-69062-v1

现有状态：structured_label_required；已记录审查者：gaotianpeng。

必要职责组：证据不足，无法从两臂并集确立。候选：`be/src/storage/index/inverted/inverted_index_writer.cpp`（add_document 捕获 CLuceneError → INVERTED_INDEX_CLUCENE_ERROR；add_values 的 slice 分发与 ignore_above/empty 分支），blob 8e4730cc063a733ab49699ad0cd9c7239872f193；不在两臂并集，需重新核对完整 blob。

必要 companion：未定：嵌入 NUL 的拒绝保护可能落在 CLucene 侧（doris-thirdparty#368）而非 BE；BE 侧 JSON Stream Load 字符串入参到倒排索引写入之间的封装层也无 blob，无法确认 companion。

只读上下文：未定：JSON Stream Load 写入链路两臂未提供，无法列只读上下文。

领域／问题族：domain=storage/recovery（按冻结草案）；problem_family=索引写入失败与字节保真（嵌入 NUL 字节使整批 Stream Load 失败）。问题族归属存疑：按团队分类更接近 BE storage/index，本表不擅自改域，类别判定填“未定”。

专用路径规则外／跨层／人工提示情况及依据：专用路径规则：否（草案指向明确倒排索引写入文件）。跨层=未定（LOAD → BE storage/index → 第三方 CLucene，第三方版本未知）。人工提示：无记录。

| 两臂上下文路径（非排名） | 相关／无关／未定 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 无关（Nereids 通用解析器，与本案执行路径无直接调用关系；无 blob，判定基于路径职责而非内容核验） |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 无关（Nereids 通用解析器，与本案执行路径无直接调用关系；无 blob，判定基于路径职责而非内容核验） |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 无关（Nereids 通用解析器，与本案执行路径无直接调用关系；无 blob，判定基于路径职责而非内容核验） |

实际审查者结论及署名：证据不足，不预选支持。两臂并集仅三条 Nereids 通用解析器路径，与职责草案（BE 倒排索引写入遇嵌入 NUL 触发 CLuceneError、整批 Stream Load 失败）无交集。真实 support 摘录位于 `be/src/storage/index/inverted/inverted_index_writer.cpp`（blob 8e4730cc063a733ab49699ad0cd9c7239872f193）：add_document 捕获 CLuceneError 并返回 INVERTED_INDEX_CLUCENE_ERROR；add_values 对 slice 走 new_inverted_index_field/add_document；该文件不在两臂并集。关键前置条件亦未满足：输入要求 doris-thirdparty#368 的嵌入 NUL 拒绝保护存在，而第三方版本/代码在本包内无任何证据（两臂证据限制 original_contract_or_attempt_unavailable），故即使报错路径成立也无法判定缺陷归属在 BE、CLucene 还是二者组合。署名：kingstar158（本会话 2026-11-05；非独立审查）。

## community-55729-v1

现有状态：baseline_not_applicable；已记录审查者：gaotianpeng。

本次保留，不自动生成正向标签。参与者案例需另有真实独立复核；基线不适用案例不计为定位成功。

两臂证据限制：original_contract_or_attempt_unavailable；不据此重建或替换旧预测。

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

两臂证据限制：original_contract_or_attempt_unavailable；不据此重建或替换旧预测。
