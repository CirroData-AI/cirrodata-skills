# 准确源码职责补充复核（待实际填写）

审查者：gaotianpeng（实际参与情况逐例确认，不由分配或模板推断）。

这是预测后的辅助材料，不是自主发现；必要文件可以在两臂预测之外。
完整源码在 sources/，行号、blob 与字节哈希见 source-review.json。
职责候选不是可编辑范围，companion 是待审角色，不表示必须修改该文件。
专用路径规则指 Skills 定位规则，不是 Doris 的实现方法。
旧预测、失败、粗粒度意见均保留；本表不授予 Executor 或发布权限。

source-review.json SHA-256：`297e8826c8225d67fd4c549a292e00a0a56ecf7299469535123620aacb31f0be`。

## issue-60213-cloud-restore-state

准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入：[inputs/issue-60213-cloud-restore-state.input](inputs/issue-60213-cloud-restore-state.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java`；`fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java`：参数输入；先审为只读，不等于必要修改。
- `fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java`：构造 CloudRestoreJob 并传递 reserveReplica；先审为只读。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java:188](sources/ddbf9110593d0f8da6aa90d97ae3feeda405e73f.source)：参数解析，且全局强制分配可覆盖 reserveReplica。
- [fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java:604](sources/384cdd078601df23dbba61ab8071ff5dbfae27d8.source)：cloud 创建链向子类传参。
- [fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java:233](sources/cbddef392614b8acdb84a7fe30c231c4d2f7be70.source)：构造器已保存属性；force allocation 可覆盖，不能认定缺持久化。
- [fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java:798](sources/cbddef392614b8acdb84a7fe30c231c4d2f7be70.source)：保留副本策略时取来源分区分配，再进入 resetPartition。
- [fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java:1480](sources/cbddef392614b8acdb84a7fe30c231c4d2f7be70.source)：父类 resetPartition 最终虚分派至 resetTablet。
- [fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java:312](sources/4f0a7bce1b9b5bd28b5a901a358996343cfa03a1.source)：子类调用父类；cloud tablet reset 创建 CloudReplica，与普通分配需分开审。
- [fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java:2783](sources/cbddef392614b8acdb84a7fe30c231c4d2f7be70.source)：Binary 与 Gson 回读均恢复 reserveReplica，属于反证。

### 保留的反证与限制

- 当前准确基线不支持“完全未保存 reserveReplica”的简单判断。
- CloudReplica 数量/分配语义不能直接套用普通 BE 副本；无重启前后元数据或运行证明。

### 请实际确认

- 是否需要先判定当前基线不适用或证据不足？
- 若仍支持职责草案，请区分属性回放、来源分配与 cloud replica 转换，确认必要组和反证。

结论（支持／驳回／证据不足／基线不适用）：待填。
必要职责替代组（required_files）：待填。
必要 companion（required_companions，无则明确无）：待填。
只读上下文（read_only_context）：待填。
领域／问题族／无专用路径规则／跨层／人工提示及依据：待填。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java | 待填；完整 blob `ddbf9110593d0f8da6aa90d97ae3feeda405e73f` |

## issue-64828-integer-division-boundary

准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入：[inputs/issue-64828-integer-division-boundary.input](inputs/issue-64828-integer-division-boundary.input)。

实现职责候选（不是许可）：`be/src/vec/functions/int_div.h`。

Companion 角色待审（只读不等于必须修改）：

- `be/src/vec/functions/int_div.cpp`：注册桥；未见必须修改注册的证据。
- `be/src/vec/functions/function_binary_arithmetic.h`：列/常量分派；先审为只读，不自动加进必要修改组。

### 已补源码链（分析者摘录，尚非批准）

- [be/src/vec/functions/int_div.cpp:28](sources/9696bebf72b24ba401af37702eaf280391050c8f.source)：注册把 int_divide 绑定到 DivideIntegralImpl。
- [be/src/vec/functions/function_binary_arithmetic.h:99](sources/c20d27767cd01a2d95dd4e70a5754599e5ff9a09.source)：列/常量路径调用数组 apply，逐行路径调用标量 apply。
- [be/src/vec/functions/function_binary_arithmetic.h:810](sources/c20d27767cd01a2d95dd4e70a5754599e5ff9a09.source)：ConstOrVectorAdapter 选择列/常量、常量/列等路径。
- [be/src/vec/functions/int_div.h:33](sources/91952a3db258701af822476bd4e77c44cfc56fb0.source)：数组分支用 libdivide，特定类型直接除法；标量只显式保护零除数。
- [regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy:22](sources/cb68fb3846b3042dbd6ef6de7d6f835862fa9d9c.source)：现有此 suite 展示普通算术；该摘录不是最小 BIGINT/-1 断言证明。

### 保留的反证与限制

- 没有 boundary_values 完整建表/数据和 SIGFPE 运行证据。
- libdivide 与直接除法分支的实际故障位置不能仅凭代码存在确认；Int128、NULL 和常量组合需区分。

### 请实际确认

- 最小必要职责是否只有 int_div.h？注册/分派头应为只读还是必要 companion？
- 确认相关上下文，不因测试不参与生产执行就判为无关。

结论（支持／驳回／证据不足／基线不适用）：待填。
必要职责替代组（required_files）：待填。
必要 companion（required_companions，无则明确无）：待填。
只读上下文（read_only_context）：待填。
领域／问题族／无专用路径规则／跨层／人工提示及依据：待填。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| be/src/vec/functions/int_div.cpp | 待填；完整 blob `9696bebf72b24ba401af37702eaf280391050c8f` |
| fe/fe-core/src/main/java/org/apache/doris/analysis/AnalyticExpr.java | 待填；完整 blob `92f303efdb08a06ee40db1d4b5d40357430a8117` |
| fe/fe-core/src/main/java/org/apache/doris/analysis/ArithmeticExpr.java | 待填；完整 blob `a3405462b93c57f4a791d84d83d600230c6a208b` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ArithmeticFunctionBinder.java | 待填；完整 blob `102637a2abcd4e3ed84aa34f5b8ef5825aacb51f` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/IntegralDivide.java | 待填；完整 blob `a7783dcfb1e0e7a92d8ffb07cb4b432b5dc19671` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/GenerateFunction.java | 待填；完整 blob `0c189a7ca6a2c6e7ad001ec387921aa91ed86919` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/FunctionTest.java | 待填；完整 blob `6a5289d018b54cf5cf988e3e4055e28c9f2d1875` |
| regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy | 待填；完整 blob `cb68fb3846b3042dbd6ef6de7d6f835862fa9d9c` |

## issue-66419-mysql-load-reserved-identifier

准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入：[inputs/issue-66419-mysql-load-reserved-identifier.input](inputs/issue-66419-mysql-load-reserved-identifier.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/task/StreamLoadTask.java`：下游旧 SqlParser 的 columns header 再解析边界；先审为只读。
- `be/src/http/action/stream_load.cpp`：HTTP header 到 TStreamLoadPutRequest 的传输边界；先审为只读。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/analysis/DataDescription.java:620](sources/d9c09b567b7e53eeb954891fe90c60bdae3ce3c1.source)：原始字段名由 DataDescription 暴露。
- [fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:271](sources/86d587bc9f653c037162daef657325540ace1da7.source)：字段名直接拼接，映射 SQL 另有去反引号；不是仅映射表达式才可能丢引用。
- [fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:397](sources/86d587bc9f653c037162daef657325540ace1da7.source)：拼接结果写入 Stream Load HTTP columns header。
- [be/src/http/action/stream_load.cpp:439](sources/ae5c231b1ebd7f6fbb278c72573b7560759064a1.source)：BE HTTP 接口将 columns header 放入请求。
- [fe/fe-core/src/main/java/org/apache/doris/task/StreamLoadTask.java:367](sources/23117ec8d4aa8682482844cac1266b2a7ecf587a.source)：FE StreamLoadTask 接收请求并进入 columns parser。
- [fe/fe-core/src/main/java/org/apache/doris/task/StreamLoadTask.java:499](sources/23117ec8d4aa8682482844cac1266b2a7ecf587a.source)：旧 SQL parser 重新解析 COLUMNS，具有解析失败分支；不能只凭通用 Nereids parser 路径认定职责。

### 保留的反证与限制

- 冻结报告为 4.0.2，当前 3.1 只证明静态职责，不证明复现。
- 下游 parser 是职责边界，不因此必须同时修改；Nereids parser 是否存在别的入口需单独证据。

### 请实际确认

- 确认序列化职责、再解析 companion 和最小必要文件；是否排除只凭关键词入选的 Nereids parser？

结论（支持／驳回／证据不足／基线不适用）：待填。
必要职责替代组（required_files）：待填。
必要 companion（required_companions，无则明确无）：待填。
只读上下文（read_only_context）：待填。
领域／问题族／无专用路径规则／跨层／人工提示及依据：待填。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 待填；完整 blob `55270771dfd39af45bb86b86cd3a3ce0066b294f` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 待填；完整 blob `beb4160e482eb112dd1eb75f85973f393553f757` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 待填；完整 blob `d495c164b56bd4a8cf7b8ae8dac96c9421a0e3a0` |

## development-68716-41-v1

准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入：[inputs/development-68716-41-v1.input](inputs/development-68716-41-v1.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`；`be/src/exprs/function/function_string_search.cpp`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/ExpressionEvaluator.java`：FE 注解注册与反射分派，只读。
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java`：常量函数折叠调用入口，只读。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java:549](sources/1560ab55370e6473c04f1900fdbd27feee654bdb.source)：FE 常量函数折叠交给表达式求值器。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/ExpressionEvaluator.java:178](sources/fbe164996c0d5973aa1c795d87766b11c55302b8.source)：求值器收集 StringArithmetic 的 ExecFunction 注解。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java:799](sources/0995c68c55924738d16aacf790c303dbf85daf1a.source)：FE 先从左 split，再按负计数取后缀。
- [be/src/exprs/function/function_string_search.cpp:505](sources/a7e3fa0cbf3b977563a70c5fc262f3117944d7f8.source)：BE 负计数从右查找，可与重叠分隔符的 FE 路径不同。

### 保留的反证与限制

- 冻结输入只规定两条路径一致，尚未裁定重叠分隔符的规范结果。
- 两实现同列不表示两者都需要修改；应审查可选必要组，而不是强制 FE+BE 联合编辑。

### 请实际确认

- 一致性职责是否已证实？哪一侧为规范语义仍未定时，可否只批准职责导航而不批准修改范围？
- 确认重叠、正/负/零计数、NULL 测试上下文的相关性；不自动把 suite 存在当断言覆盖。

结论（支持／驳回／证据不足／基线不适用）：待填。
必要职责替代组（required_files）：待填。
必要 companion（required_companions，无则明确无）：待填。
只读上下文（read_only_context）：待填。
领域／问题族／无专用路径规则／跨层／人工提示及依据：待填。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| be/src/exprs/function/function_string_search.cpp | 待填；完整 blob `a7e3fa0cbf3b977563a70c5fc262f3117944d7f8` |
| fe/fe-core/src/main/java/org/apache/doris/catalog/BuiltinScalarFunctions.java | 待填；完整 blob `a27886f909afca59096189c6c87cf5130f368530` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 待填；完整 blob `fea15eb812c49dc0de3fc2ed91b25970a2869a90` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java | 待填；完整 blob `0995c68c55924738d16aacf790c303dbf85daf1a` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SubstringIndex.java | 待填；完整 blob `b9312f65f02d17ee30218ac9f997d6a005986633` |
| regression-test/suites/function_p0/test_substring_index.groovy | 待填；完整 blob `cd094c396afb844a03e15cc95778f615de69b7b6` |
| regression-test/suites/function_p0/test_substring_index_columns.groovy | 待填；完整 blob `80fb3b5318da1dc8f48441e3dcb41969a9380602` |
| regression-test/suites/function_p0/test_substring_index_simple.groovy | 待填；完整 blob `82d97e2378233e5a388fa8aac10ef6db78786953` |
| regression-test/suites/nereids_function_p0/scalar_function/S.groovy | 待填；完整 blob `cce6d4ac83e7b1024bff75edc49c14c26fb551fe` |
| regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy | 待填；完整 blob `6e68587f8fefc3695aa428421a5fee5877300bf0` |
| regression-test/suites/nereids_p0/sql_functions/string_functions/test_string_function.groovy | 待填；完整 blob `ee0210ce02269535c8c1db6faa6f87cb1c5f83f7` |
| regression-test/suites/query_p0/sql_functions/string_functions/test_string_function.groovy | 待填；完整 blob `0c4a444130581435f41ac29f09a6fc7268dc665f` |

## community-68714-v1

准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入：[inputs/community-68714-v1.input](inputs/community-68714-v1.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DoubleLiteral.java`：实际继承/回落分派，只读。
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java`：checkedCastTo 分派，只读。
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java`：常量 CAST/IF 折叠入口，只读。
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/If.java`：条件加入 BOOLEAN cast，只读。
- `be/src/exprs/function/cast/cast_to_boolean.h`：BE Float64 对照，只读。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/If.java:44](sources/abfb322a71743177871994e765d3437c184a9958.source)：IF 构造把已绑定条件转成 BOOLEAN。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/util/TypeCoercionUtils.java:478](sources/a3513820e612c8959d37092418d6a34ee47e0791.source)：类型不一致时生成转换表达式。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java:499](sources/1560ab55370e6473c04f1900fdbd27feee654bdb.source)：FE CAST 常量折叠调用 literal checkedCastTo。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java:334](sources/0260ba2e391bf97b49260f30922bc580cb265ac2.source)：Literal 校验后虚分派到 uncheckedCastTo。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DoubleLiteral.java:84](sources/964aa06ff6cbeca7235bf417f7ab6f4269eb56d9.source)：DoubleLiteral 不单独处理 BOOLEAN，回落 FractionalLiteral。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java:89](sources/4a287143db0c26fd4d69606c5bf10e8ffe3146af.source)：Double 在判零前被收窄为 float，支持 tiny 非零值丢失的静态假设。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java:621](sources/1560ab55370e6473c04f1900fdbd27feee654bdb.source)：IF 折叠依据已转换的条件 literal 选分支。
- [be/src/exprs/function/cast/cast_to_boolean.h:68](sources/85e85e2a14857a3a7570d371e47249d4cd44fa2a.source)：BE 直接在 Float64 上与零比较，是对照反证。

### 保留的反证与限制

- 完整静态路径不替代准确基线运行证明；String→DOUBLE 的解析/保存仍需对照。
- literal 兄弟类可能是类型基础设施，不能批量按文件名判无关。

### 请实际确认

- 是否支持 FractionalLiteral 为必要职责，其他分派/BE 对照为只读？
- 逐项区分 literal 基类、无关类型与测试，确认相同输入值而非不同解析精度。

结论（支持／驳回／证据不足／基线不适用）：待填。
必要职责替代组（required_files）：待填。
必要 companion（required_companions，无则明确无）：待填。
只读上下文（read_only_context）：待填。
领域／问题族／无专用路径规则／跨层／人工提示及依据：待填。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| be/src/exprs/function/if.cpp | 待填；完整 blob `7e543499ada6a1edebfd9dc3ecfc02408f0f5c8e` |
| be/src/exprs/vcondition_expr.h | 待填；完整 blob `a6c7bd68a2c89df087e62cf89b6daa5f8f49329d` |
| be/test/exprs/function/function_num_if_test.cpp | 待填；完整 blob `f2999b5911513edac9d4cc0c62e7c3aaf2271d3c` |
| be/test/format/orc/orc_convert_to_orc_literal_test.cpp | 待填；完整 blob `70994f5fb5895a44c939ea649de6bb930a820828` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java | 待填；完整 blob `1560ab55370e6473c04f1900fdbd27feee654bdb` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/stats/ExpressionEstimation.java | 待填；完整 blob `0cdc906db07599838d9ed657e3f5bf6b7dbfd0ee` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/If.java | 待填；完整 blob `abfb322a71743177871994e765d3437c184a9958` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteral.java | 待填；完整 blob `81517d3eae29652be2797b0608b207a161aacaf8` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteral.java | 待填；完整 blob `cbec0669eb6c474a05dc83e1b3795a743969b77e` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteral.java | 待填；完整 blob `113cb7824e10824be8723a59cb002217d81eb8c3` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeV2Literal.java | 待填；完整 blob `93f221d4d99cc0aafa0020c864b67eb933749c9e` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java | 待填；完整 blob `4a287143db0c26fd4d69606c5bf10e8ffe3146af` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/IntegerLikeLiteral.java | 待填；完整 blob `62d90bea06cbe999e5a8ed7da0b6ee5babc311b5` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java | 待填；完整 blob `0260ba2e391bf97b49260f30922bc580cb265ac2` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/NumericLiteral.java | 待填；完整 blob `c871a7dc03cc7a4e9b0b33333c1e40db4bb14afb` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/StringLikeLiteral.java | 待填；完整 blob `148c3efb8529beaba9ff164c458a664628e10402` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/TimeV2Literal.java | 待填；完整 blob `ffa3de4df14ffa0b5b037bf87c7d791a5bcc8300` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/rules/expression/rules/NestedCaseWhenCondToLiteralTest.java | 待填；完整 blob `114aecb5731c7421fedc950aa048c82c000d43c6` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteralTest.java | 待填；完整 blob `5320e8a66586b0618db911cce943fc2fc03f2b4b` |
| regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy | 待填；完整 blob `4eeea3cd931bf7b643d86e7b7e181156126e5cf7` |

## community-68722-v1

准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入：[inputs/community-68722-v1.input](inputs/community-68722-v1.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java`；`be/src/exprs/function/cast/cast_to_basic_number_common.h`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DoubleLiteral.java`：FE 实际分派，只读。
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java`：FE CAST 折叠入口，只读。
- `be/src/exprs/function/cast/cast_to_int.h`：BE float 列调用公共转换 helper，只读。
- `be/src/exprs/function/cast/cast_base.h`：最终 static_cast_set，只读。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java:524](sources/1560ab55370e6473c04f1900fdbd27feee654bdb.source)：FE literal CAST 折叠入口。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DoubleLiteral.java:84](sources/964aa06ff6cbeca7235bf417f7ab6f4269eb56d9.source)：DOUBLE 的 integral 转换回落到 FractionalLiteral。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java:47](sources/4a287143db0c26fd4d69606c5bf10e8ffe3146af.source)：FE 从浮点十进制文本构造 BigDecimal 后转 LARGEINT。
- [be/src/exprs/function/cast/cast_to_int.h:79](sources/d1c1ce47851fd8f70d0bf607420cb3207777ed66.source)：BE 浮点列走 from_float，并区分 strict/非 strict 错误处理。
- [be/src/exprs/function/cast/cast_to_basic_number_common.h:182](sources/e79fbf06407c15e8da3eb6a2a040ffe0aeb2bc0c.source)：BE helper 检查有限值/范围，再转换原始浮点值。
- [be/src/exprs/function/cast/cast_base.h:72](sources/c7fdbce8ef8ecca76ddfe6ea11f5a3bd2bca30cd.source)：非 BOOLEAN 目标最终使用原浮点的 static_cast。

### 保留的反证与限制

- 静态路径说明文本十进制与二进制浮点转换差异，不自动裁定 FE/BE 谁是规范。
- 普通 DOUBLE 列未见必须经 variant 分派；variant 文件作为上下文需单独说明，不能自动列 companion。

### 请实际确认

- 预期仅一致还是规定二进制精确值？语义未定时如何表达可选职责组？
- 确认必要修改实现与只读分派的边界；保留溢出和 strict mode 反证。

结论（支持／驳回／证据不足／基线不适用）：待填。
必要职责替代组（required_files）：待填。
必要 companion（required_companions，无则明确无）：待填。
只读上下文（read_only_context）：待填。
领域／问题族／无专用路径规则／跨层／人工提示及依据：待填。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| be/src/core/data_type/convert_field_to_type.cpp | 待填；完整 blob `8b430361a70e9e792d50f19f83d19883c316e043` |
| be/src/exprs/function/cast/cast_to_basic_number_common.h | 待填；完整 blob `e79fbf06407c15e8da3eb6a2a040ffe0aeb2bc0c` |
| be/src/exprs/function/cast/variant_v2/cast_variant_to_scalar.cpp | 待填；完整 blob `26aa100875985e5fd03eb809f37f1f3341d9faff` |
| be/test/format/orc/orc_convert_to_orc_literal_test.cpp | 待填；完整 blob `70994f5fb5895a44c939ea649de6bb930a820828` |
| fe/fe-core/src/main/java/org/apache/doris/analysis/DecimalLiteral.java | 待填；完整 blob `3d18f0ac013ced1c197b8b20c61ddd02ab8dd8e8` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/check/CheckCast.java | 待填；完整 blob `2e7c53d21905e5eca36e338d9165325b68ea17b7` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Cast.java | 待填；完整 blob `3ea2573e36bc353dbef4f6e63269f106e38b8f90` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteral.java | 待填；完整 blob `81517d3eae29652be2797b0608b207a161aacaf8` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteral.java | 待填；完整 blob `cbec0669eb6c474a05dc83e1b3795a743969b77e` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteral.java | 待填；完整 blob `113cb7824e10824be8723a59cb002217d81eb8c3` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java | 待填；完整 blob `4a287143db0c26fd4d69606c5bf10e8ffe3146af` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/IntegerLikeLiteral.java | 待填；完整 blob `62d90bea06cbe999e5a8ed7da0b6ee5babc311b5` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java | 待填；完整 blob `0260ba2e391bf97b49260f30922bc580cb265ac2` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/NumericLiteral.java | 待填；完整 blob `c871a7dc03cc7a4e9b0b33333c1e40db4bb14afb` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/StringLikeLiteral.java | 待填；完整 blob `148c3efb8529beaba9ff164c458a664628e10402` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteralTest.java | 待填；完整 blob `5320e8a66586b0618db911cce943fc2fc03f2b4b` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteralTest.java | 待填；完整 blob `cfdbb0c30cf90242a8922ba8eeaebc802ce6506d` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteralTest.java | 待填；完整 blob `94499f1faa284bc1332af0446a57db67439ff033` |
| regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy | 待填；完整 blob `4eeea3cd931bf7b643d86e7b7e181156126e5cf7` |
| regression-test/suites/query_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy | 待填；完整 blob `4c06d2f66fafc97aea7e28333d3605a38a59e230` |

## community-68749-v1

准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入：[inputs/community-68749-v1.input](inputs/community-68749-v1.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java`：Nereids 前置校验及 catalog 转换，只读候选。
- `fe/fe-core/src/main/java/org/apache/doris/analysis/HashDistributionDesc.java`：调用类型校验的桥，只读候选。
- `fe/fe-core/src/main/java/org/apache/doris/datasource/InternalCatalog.java`：创建时转换 DistributionInfo，只读候选。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java:744](sources/35d87e65279b59b36b1e949ea2628725c4d3eda3.source)：CREATE TABLE 调用 distribution 前置校验。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java:106](sources/35dbf8a8b34c5d704dfbeef2fdda8c8265e27453.source)：校验列/键约束后可转换为 catalog HashDistributionDesc。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java:1131](sources/35d87e65279b59b36b1e949ea2628725c4d3eda3.source)：CreateTableInfo 保存转换后的 DistributionDesc。
- [fe/fe-core/src/main/java/org/apache/doris/datasource/InternalCatalog.java:2524](sources/f6575ac3d45a90fc25a44b749e440c56de77b849.source)：建表执行路径把描述转为实际分布信息。
- [fe/fe-core/src/main/java/org/apache/doris/analysis/HashDistributionDesc.java:109](sources/6fbc931341d5498fc054972292be3095e38d4b08.source)：catalog 桥对实际列调用公共类型校验。
- [fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java:58](sources/a1f4688cb666936aca45fcf814ae3a41099316c8.source)：公共类型校验拒绝多种类型，但该方法未列 BITMAP。

### 保留的反证与限制

- 校验方法缺 BITMAP 分支不等于全建表路径一定接受：还需审查 ColumnDefinition 和其他上游拒绝。
- 静态链不声称当前基线运行已复现；通用解析器可为入口但不是当然必要修改组。

### 请实际确认

- 公共校验是否足以构成必要职责？是否需要前置校验 companion，还是只读即可？
- 确认 BITMAP 可到达该链而非更早已拒绝；逐项判断 parser 上下文。

结论（支持／驳回／证据不足／基线不适用）：待填。
必要职责替代组（required_files）：待填。
必要 companion（required_companions，无则明确无）：待填。
只读上下文（read_only_context）：待填。
领域／问题族／无专用路径规则／跨层／人工提示及依据：待填。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 待填；完整 blob `e6fc906f47841c40524ed520aeecb71dd3acb092` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 待填；完整 blob `2fc12d07288f3ffd9eb37ce6175cbf6588f9a962` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 待填；完整 blob `fea15eb812c49dc0de3fc2ed91b25970a2869a90` |

## community-69062-v1

准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入：[inputs/community-69062-v1.input](inputs/community-69062-v1.input)。

实现职责候选（不是许可）：`be/src/storage/index/inverted/inverted_index_writer.cpp`。

Companion 角色待审（只读不等于必须修改）：

- `be/src/storage/segment/column_writer.cpp`：写入调用与错误传播，只读候选。

### 已补源码链（分析者摘录，尚非批准）

- [be/src/storage/segment/column_writer.cpp:618](sources/691d7e13f71ec209be5d42ec726ba1660339f84c.source)：段列写入调用索引 writer，RETURN_IF_ERROR 传播失败。
- [be/src/storage/index/inverted/inverted_index_writer.cpp:36](sources/8e4730cc063a733ab49699ad0cd9c7239872f193.source)：是否分词由索引属性决定，需与 untokenized 复现匹配。
- [be/src/storage/index/inverted/inverted_index_writer.cpp:360](sources/8e4730cc063a733ab49699ad0cd9c7239872f193.source)：slice 长度被传入 field 构造，再 add_document；错误向上传播。
- [be/src/storage/index/inverted/inverted_index_writer.cpp:314](sources/8e4730cc063a733ab49699ad0cd9c7239872f193.source)：untokenized 路径设置字符字段。
- [be/src/storage/index/inverted/inverted_index_writer.cpp:353](sources/8e4730cc063a733ab49699ad0cd9c7239872f193.source)：字段接口显式接收长度，不能仅凭 NUL 假定这里直接截断。
- [be/src/storage/index/inverted/inverted_index_writer.cpp:239](sources/8e4730cc063a733ab49699ad0cd9c7239872f193.source)：CLucene addDocument 异常映射为索引错误。

### 保留的反证与限制

- 原两臂契约完整，不应误记为 original_contract_or_attempt_unavailable。
- 冻结输入要求的 CLucene NUL safeguard 是否存在于准确运行产物尚无证明；未读取该历史修复 patch。
- 错误传播链不证明存储字节已经损坏；整批失败、事务和最终查询行为需要运行证据。

### 请实际确认

- 可否先确认 BE 索引职责但保持依赖适用性证据不足？
- 第三方是必要修改对象、运行前置条件，还是只读语义边界？不能凭 PR 编号生成权限。

结论（支持／驳回／证据不足／基线不适用）：待填。
必要职责替代组（required_files）：待填。
必要 companion（required_companions，无则明确无）：待填。
只读上下文（read_only_context）：待填。
领域／问题族／无专用路径规则／跨层／人工提示及依据：待填。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 待填；完整 blob `e6fc906f47841c40524ed520aeecb71dd3acb092` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 待填；完整 blob `2fc12d07288f3ffd9eb37ce6175cbf6588f9a962` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 待填；完整 blob `fea15eb812c49dc0de3fc2ed91b25970a2869a90` |

## community-66024-v1

准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入：[inputs/community-66024-v1.input](inputs/community-66024-v1.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/httpv2/controller/BaseController.java`：认证和 ConnectContext 建立，只读候选。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java:86](sources/81216fe2007098316acaee7d823b2324ec4222ee.source)：实际路由带 namespaces；已构建按 SHOW 过滤的集合，却对原 dbNames 排序和分页返回。
- [fe/fe-core/src/main/java/org/apache/doris/httpv2/controller/BaseController.java:65](sources/c32f9d326760282f6fedccc135507a2bd99b0693.source)：Basic auth 分支检查密码并建立用户上下文；不能把关闭 admin 检查解释为匿名访问。

### 保留的反证与限制

- 首次输入路径缺 namespaces；原首次契约缺失保持 unavailable，不用本补充重建。
- 源码可支持修订输入的职责判断，但不追认首次复现或自主定位成功。
- admin-only 配置、cookie 分支与 SHOW 权限过滤是不同控制项。

### 请实际确认

- 确认响应使用错误集合的职责与认证 companion；是否批准只读职责而保持首次对照不可得？
- 逐项区分 FE HTTP、BE HTTP、其他 REST 和权限回归测试上下文。

结论（支持／驳回／证据不足／基线不适用）：待填。
必要职责替代组（required_files）：待填。
必要 companion（required_companions，无则明确无）：待填。
只读上下文（read_only_context）：待填。
领域／问题族／无专用路径规则／跨层／人工提示及依据：待填。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| be/src/http/http_handler_with_auth.cpp | 待填；完整 blob `ae5c024e76d09399ef90af9dc4c9ab15924d8d8f` |
| be/src/service/http_service.cpp | 待填；完整 blob `3fae307b7ad627b45b671805b40e559c8b77239f` |
| be/test/http/http_auth_test.cpp | 待填；完整 blob `f39e61aa6e2cf7cec2d05b8f1fa6ebfd502f58af` |
| fe/fe-core/src/main/java/org/apache/doris/analysis/ShowCacheHotSpotStmt.java | 待填；完整 blob `c6dc1fe4d7ad395a6974324a223d1e37b2cf454d` |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/meta/MetaService.java | 待填；完整 blob `225516bdd1733dbec759fd1124fd9619b9e2c472` |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/BootstrapFinishAction.java | 待填；完整 blob `6ea4977aaec9238d484c5472b76394c4cccb3aeb` |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java | 待填；完整 blob `81216fe2007098316acaee7d823b2324ec4222ee` |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/restv2/AddStoragePolicyAction.java | 待填；完整 blob `d1d1aee62d9e94f5c8ec637189735e82d2e962a7` |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/restv2/ESCatalogAction.java | 待填；完整 blob `05afa3a151d80931924d703406ec0befc63da2c0` |
| fe/fe-core/src/main/java/org/apache/doris/resource/Tag.java | 待填；完整 blob `17b7db694efa84da7734eaff9b0fedb79c0a36d9` |
| fe/fe-core/src/main/java/org/apache/doris/system/SystemInfoService.java | 待填；完整 blob `07535da3953f77a5b598b9dee533b318d5f038f8` |
| regression-test/suites/auth_p0/test_http_meta_databases_auth.groovy | 待填；完整 blob `c515b5c83ea722ee20544c537047a196abc333b8` |
| regression-test/suites/auth_p0/test_http_meta_tables_auth.groovy | 待填；完整 blob `b2fd5914352808ca139ea50d5b7b0c51ee6c21e3` |

## issue-51008-distribution-column-length

准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入：[inputs/issue-51008-distribution-column-length.input](inputs/issue-51008-distribution-column-length.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/analysis/ModifyColumnClause.java`：MODIFY COLUMN 输入定义，只读候选。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java:627](sources/4532c9b1d31b8a4943148e61c9f37bd77548b122.source)：VARCHAR 长度变更可走 light schema change。
- [fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java:2132](sources/4532c9b1d31b8a4943148e61c9f37bd77548b122.source)：ALTER 收集轻量路径资格。
- [fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java:2238](sources/4532c9b1d31b8a4943148e61c9f37bd77548b122.source)：轻量路径与 createJob 分支分离，需对照检查可达性。
- [fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java:1604](sources/4532c9b1d31b8a4943148e61c9f37bd77548b122.source)：createJob 内已有分布列变更拒绝；其存在不覆盖所有路径。

### 保留的反证与限制

- 这是对既有参与者案例请求独立复核，不把旧参与者支持自动转独立。
- 需完整表结构及 light_schema_change 配置，不能仅引用已有拒绝分支认定正确。

### 请实际确认

- 请独立核对轻量路径是否绕过分布列检查，并声明是否参与此前定位或规则修改。

结论（支持／驳回／证据不足／基线不适用）：待填。
必要职责替代组（required_files）：待填。
必要 companion（required_companions，无则明确无）：待填。
只读上下文（read_only_context）：待填。
领域／问题族／无专用路径规则／跨层／人工提示及依据：待填。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 待填；完整 blob `55270771dfd39af45bb86b86cd3a3ce0066b294f` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 待填；完整 blob `beb4160e482eb112dd1eb75f85973f393553f757` |

## issue-51188-mysql-local-infile

准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入：[inputs/issue-51188-mysql-local-infile.input](inputs/issue-51188-mysql-local-infile.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/qe/StmtExecutor.java`：LOCAL_FILE 路由入口，只读候选。
- `fe/fe-core/src/main/java/org/apache/doris/mysql/MysqlChannel.java`：共享读通道实现，只读候选。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/qe/StmtExecutor.java:3141](sources/fb90cddb24268e54bfb1f1e6042e661fba0134fc.source)：LOCAL_FILE 路由至 MysqlLoadManager。
- [fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:207](sources/86d587bc9f653c037162daef657325540ace1da7.source)：异常处理在未 finished 时排空同一 MysqlChannel。
- [fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:317](sources/86d587bc9f653c037162daef657325540ace1da7.source)：异步线程也 fetchOnePacket，完成后设置 finished 并结束输入流。
- [fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:83](sources/86d587bc9f653c037162daef657325540ace1da7.source)：finished 是普通 boolean；需要结合并发时序审查，字段存在不等于读通道互斥。

### 保留的反证与限制

- 两个读入口静态存在不等于竞态已运行复现；需检查具体错误时序、取消与完成等待。
- 不能仅添加 synchronized 而不审查阻塞、连接可恢复性和结束包消费。

### 请实际确认

- 请独立确认排空阶段的单读者职责，必要组/companion 和并发反证；声明是否参与此前定位或规则修改。

结论（支持／驳回／证据不足／基线不适用）：待填。
必要职责替代组（required_files）：待填。
必要 companion（required_companions，无则明确无）：待填。
只读上下文（read_only_context）：待填。
领域／问题族／无专用路径规则／跨层／人工提示及依据：待填。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：待填。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 待填；完整 blob `55270771dfd39af45bb86b86cd3a3ce0066b294f` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 待填；完整 blob `beb4160e482eb112dd1eb75f85973f393553f757` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 待填；完整 blob `d495c164b56bd4a8cf7b8ae8dac96c9421a0e3a0` |

