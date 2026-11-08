# 0.18.0 集中独立复核回执（本人填写，包外文件）

完整材料：`/Users/kingstar158/workspace/llm-agents/cirrodata-skills/evaluation/global-investigation-labels-v4/review-requests/2026-11-08-clean-98c83ab-consolidated-v1`
整包 inventory SHA256：`87e07822b89da402034df1830cbabc0277de926b5f760eb47d85000f42fc1d7a`

先读准确完整源码；包内路径按字母排列，不给预测排名。不要为了数量选择职责组。
已有批准保留；只补新字段时不得用旧哈希替新 payload 签字。证据不足可原样保留。
草案不是正式标签。填完分类/职责/覆盖后规范化并重算精确 payload，再由本人确认完整哈希。
必要 companion = 必须核对的职责证据，不等于必须修改。无运行证据，不计 Doris 修复/运行定位成功。
原17例分母保留；3例新增历史 development 不冒充 held-out，也不自动达到六领域门槛。

## issue-50939-numeric-date-cast

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：建议支持。
- 新增上下文逐路径分类及源码依据：
  - `be/src/gutil/strings/split.h`：无关。只提供通用字符串切分工具（Split 行 493、Limit 行 427），不参与数值到日期的转换。
  - `be/src/util/binary_cast.hpp`：只读上下文。binary_cast 行 71-77 只做 Int64 与 VecDateTimeValue 的位重解释，不涉及 Decimal scale，不承担职责。
  - `be/src/vec/data_types/convert_field_to_type.cpp`：无关。convert_field_to_typeImpl 行 212-262 处理 Field 常量的类型转换，行 257 只对 UInt64 日期直接赋值，不是 CAST 函数执行路径。
  - `be/src/vec/data_types/data_type_date.cpp`：只读上下文。DataTypeDate::cast_to_date 行 92-96 只截掉时间部分，用于 ConvertImpl 日期间转换；ConvertImplToTimeType 直接调用 VecDateTimeValue::cast_to_date，本文件不需修改。
  - `be/src/vec/exec/format/column_type_convert.h`：无关。ColumnTypeConverter 行 66 起是外表读取的列类型转换器（整数、浮点、字符串等），不处理 SQL 中的 decimal 到 date CAST。
  - `be/src/vec/exec/format/parquet/parquet_column_convert.h`：无关。PhysicalToLogicalConverter 行 164 起负责 Parquet 物理类型到逻辑类型的转换，行 111 的 VecDateTimeValue 只用于时区偏移，与本问题无关。
  - `be/src/vec/functions/function_cast.cpp`：只读上下文。register_function_cast 只注册 FunctionBuilderCast（行 26-28），转换逻辑全部在 function_cast.h。
  - `be/src/vec/functions/function_cast.h`：相关上下文。ConvertImplToTimeType 行 535-623 中行 606 的 from_date_int64(int64_t(vec_from[i])) 对 Decimal 取未除 scale 的原始值，是 1.01 变成 2000-01-01 的直接原因，属于应修改处。
  - `be/src/vec/functions/function_convert_tz.cpp`：无关。register_function_convert_tz 行 26-28 只注册 convert_tz 函数。
  - `be/src/vec/functions/function_convert_tz.h`：无关。FunctionConvertTZ 行 64 起实现时区换算，不涉及数值到日期的 CAST。
  - `be/test/vec/exec/column_type_convert_test.cpp`：无关。测试 ColumnTypeConverter 的整数、浮点、Decimal 转换（TestDecimalConversions 行 308），不覆盖 CAST 函数的 decimal 到 date。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/DateLiteral.java`：无关。旧规划器的 DateLiteral（类在行 74），Nereids 的常量折叠走 nereids literal 包，不经过它。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/LiteralExpr.java`：无关。旧规划器 LiteralExpr 的转换分支（行 175-182）不在 Nereids FoldConstantRuleOnFE 的路径上。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/check/CheckCast.java`：只读上下文。CheckCast.check 行 60 起只判断类型对能否转换，决定合法性，不决定 1.01 的取值。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Cast.java`：相关上下文。Cast.nullable 行 77 对非日期到日期返回 true，BE create_wrapper 因此选择可空的 FunctionConvertFromDatelikeType，是输出 NULL 的前提，属于必须核对的配套证据，不需修改。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/DateTimeExtractAndTransform.java`：无关。实现 from_unixtime 等日期函数的 FE 折叠（fromUnixTime 行 542），不处理 CAST。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/ConvertTz.java`：无关。只是 convert_tz 的函数签名定义（类在行 44）。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteral.java`：相关上下文。parseDateTime 与 normalize（行 148-262、行 316-349）把 "1.01" 规整为无法解析的 "0001-01" 并抛异常，证明 FE 不折叠、错误只在 BE，属于配套核对证据，不需修改。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteral.java`：只读上下文。init 行 197 起解析 datetime 字符串，DATETIME 目标走同一套解析，只作对照。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeV2Literal.java`：只读上下文。构造函数行 42-46 委托 DateTimeLiteral 解析，不承担职责。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateV2Literal.java`：只读上下文。DateV2Literal(String) 行 40-41 只委托 DateLiteral.init，自身没有数值转换逻辑。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java`：相关上下文。checkedCastTo 行 180-208 与 uncheckedCastTo 行 295-305 把数值字面量按字符串构造日期字面量，决定 FE 是否折叠，是 FE/BE 一致性的配套核对点；当前解析失败后回退 BE，不需修改。
  - `fe/fe-core/src/main/java/org/apache/doris/rewrite/EraseRedundantCastExpr.java`：无关。旧改写规则，只消除 datetime 与 datev2 之间的冗余 CAST（行 56-64）。
  - `regression-test/suites/correctness_p0/test_cast_date_decimal.groovy`：相关上下文。现有用例 qt_sql1-sql8 只覆盖字符串到日期的 CAST，是补充 CAST(1.01 AS DATE) 与合法 YYYYMMDD 数值对照用例的现有回归文件。
  - `samples/doris-demo/flink-demo-v1.1/src/main/java/org/apache/doris/demo/flink/converter/DateToStringConverter.java`：无关。Flink 示例中的 Debezium 日期转字符串转换器（类在行 37），不属于内核。
- 必要职责／companion 修订（没有则写无）：
  - 组1 required：`be/src/vec/functions/function_cast.h`
    companion：`be/src/vec/runtime/vdatetime_value.cpp`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteral.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Cast.java`、`regression-test/suites/correctness_p0/test_cast_date_decimal.groovy`
    只读：`be/src/vec/core/call_on_type_index.h`、`be/src/vec/core/types.h`、`be/src/vec/functions/function_cast.cpp`、`fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/check/CheckCast.java`
  - 备选：修改点应在 function_cast.h 的 ConvertImplToTimeType 非 TimeV2 分支（行 604-613）对 Decimal 来源按 scale 处理：小数部分非零置 NULL，否则除以 10^scale 后再调用 from_date_int64。不宜改 vdatetime_value.cpp 的 from_date_int64/standardize_timevalue（行 272-337），因为它们是整数 YYYYMMDD 语义的共享入口，改动会影响合法整数转换；它只作为核对证据。FE 侧当前不折叠该表达式，只有在 FE 修复后开始折叠数值到日期时才需要同步修改 Literal.uncheckedCastTo。
  - 依据：function_cast.h 行 1846-1851 在结果可空且来源非日期类型时选择 FunctionConvertFromDatelikeType，行 1777 经 call_on_index_and_number_data_type（call_on_type_index.h 行 252 起，含 Decimal32..Decimal256）进入 ConvertImplToTimeType；行 606 用 int64_t(vec_from[i]) 取值，而 types.h 行 582 的 Decimal::operator T() 返回未除 scale 的原始整数，1.01（scale 2）变成 101；vdatetime_value.cpp standardize_timevalue 行 289-294 把 101 当作两位年份 000101 补成 2000-01-01，即错误结果。FE 侧 FoldConstantRuleOnFE.visitCast 行 501 调用 Literal.checkedCastTo，行 295-305 用字符串 "1.01" 构造 DateV2Literal；DateLiteral.normalize 行 148 起把它规整为 "0001-01"，ZONE_DATE_FORMATTER（行 347）解析失败抛异常，visitCast 的 catch 返回原 Cast，所以由 BE 求值，错误只在 BE。Cast.nullable 行 77 对非日期到日期返回 true，保证 BE 走可空分支能输出 NULL。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：Agent草稿（非本人确认）：BE scalar/execution，问题族 `decimal_scale_numeric_to_date_cast`，有专用规则，非跨层，assisted。依据：控制面 98c83ab 的 knowledge-map/localization-rules.yaml 有专用规则 be_numeric_date_cast_semantics（行 175-195，关键词 cast+date+decimal/fractional/numeric，候选 function_cast.h/.cpp 与 test_cast_date_decimal.groovy），domain typed_date_conversion 的 symbol_terms 也列出 convertImplToTimeType、from_date_int64、scale，所以不属于无专用规则。FE 折叠失败回退 BE，只需改 BE，不跨层。唯一的必要修改文件 function_cast.h 标为 analyst_added_after_prediction，因此记为 assisted。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：没有运行 Doris，结论来自 3.1 基线源码静态阅读。vdatetime_value.cpp、call_on_type_index.h、types.h、FoldConstantRuleOnFE.java 不在本次新增路径中，是我从基线 clone 补读的。DECIMALV2 字面量与 DOUBLE 来源（int64_t 截断后 1 小于 101 得到 NULL）的行为只做了推断，没有逐类型验证；合法 YYYYMMDD 带零小数（如 20200101.00）的期望值需要回归用例确认。（Agent 未运行 Doris，未看预测排名、报告或修复补丁。）
  - 本例只改 BE，FE 的 Literal、DateLiteral、Cast 算必须核对的 companion。

## issue-51008-distribution-column-length

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：Agent草稿（非本人确认）：建议支持。
- 新增上下文逐路径分类及源码依据：
  - `pytest/lib/palo_client.py`：无关。palo_client.schema_change（行 1221-1290）只拼接 ALTER TABLE ... MODIFY COLUMN 测试 SQL 并等待作业，不含 FE 分布列校验，不揭示职责遗漏。
- 必要职责／companion 修订（没有则写无）：无。已有精确职责批准保持不变，不重签。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：已有覆盖批准保持不变，不重签。
- 本人确认的规范化 payload SHA256：已有批准 `4410308b67dba982611f93e4ee5644540616a239caa72da5d0206bd4ce9f2140` 不能替新增字段签字；并入新增上下文后的 payload 待规范化重算。
- 限制及仍缺证据：未运行；只做静态分类。

## issue-51062-modulo-boundary

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：建议支持。
- 新增上下文逐路径分类及源码依据：
  - `be/src/gutil/strings/split.h`：无关。该文件第 8-17 行起为 strings::Split 字符串切分 API，与整数取模无关。
  - `be/src/util/pretty_printer.h`：无关。PrettyPrinter::mod（第 244-249 行）只是格式化输出时的辅助取模，不在 SQL mod 函数执行链上。
  - `be/src/vec/exec/format/column_type_convert.cpp`：无关。ColumnTypeConverter::get_converter（第 371 行）处理外表读取时的列类型转换，与 mod 求值无关。
  - `be/src/vec/exec/format/column_type_convert.h`：无关。第 171、396 行 numeric_limits::min 判断用于文件格式整数窄化转换的溢出检查，不是取模边界。
  - `be/src/vec/exec/format/parquet/parquet_column_convert.cpp`：无关。PhysicalToLogicalConverter::get_converter（第 239 行）负责 Parquet 物理类型到逻辑类型转换，与 mod 无关。
  - `be/src/vec/exec/format/parquet/parquet_column_convert.h`：无关。第 584、610 行的 % 用于时间戳微秒拆分，属于 Parquet 转换，不是 SQL 取模。
  - `be/src/vec/functions/modulo.cpp`：相关上下文。throw_if_division_leads_to_FPE（第 37-47 行）对最小有符号数 % -1 抛出输入中的报错，ModuloImpl::apply 第 68、83 行调用它，是应修改的职责文件。
  - `be/test/vec/exec/column_type_convert_test.cpp`：无关。TestIntegerNarrowingConversions（第 114 行）等测试的是列类型转换的最小值保持，不涉及取模。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/AnalyticExpr.java`：无关。NTILE 改写（第 294-296 行）用 MOD(count, bucketNum) 计算桶，参数不会是最小有符号数与 -1。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/ArithmeticExpr.java`：只读上下文。旧优化器 analyzeImpl 中 case MOD（第 377-383、528-539 行）只决定 decimal/浮点的类型提升，整数 mod 不改变语义，不承担职责。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/IntLiteral.java`：无关。第 43-49 行只定义各整数类型的取值范围常量，不参与取模结果计算。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/LargeIntLiteral.java`：无关。旧优化器 LargeIntLiteral 构造与 createMinValue（第 52-120 行）只处理 LARGEINT 字面量，与本例 INT/TINYINT 取模无关。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/LiteralExpr.java`：无关。LiteralExpr.create（第 57 行）等是旧优化器字面量工厂，不涉及 mod 求值。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/NumericLiteralExpr.java`：无关。31 行的抽象基类（第 23 行）没有任何算术逻辑。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SimplifyCastRule.java`：只读上下文。simplifyCast（第 64-93 行）会折叠复现 SQL 中对字面量的 CAST，处在调用链上但只消除冗余 cast，不决定取模结果。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/BigIntLiteral.java`：无关。BigIntLiteral 只封装 long 值（第 34-60 行），不参与取模。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/IntegerLikeLiteral.java`：无关。getIntValue/getLongValue（第 33-41 行）只是取值访问器。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/LargeIntLiteral.java`：无关。第 41 行只做 LARGEINT 取值范围校验，与本例类型无关。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java`：无关。第 182-205 行是字符串字面量转换时的范围检查，不在 mod 执行链上。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/SmallIntLiteral.java`：无关。SmallIntLiteral 只封装 short 值，复现 SQL 不涉及 SMALLINT。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/TinyIntLiteral.java`：无关。TinyIntLiteral（第 34-60 行）只承载 -1 的 byte 值，取模语义由 BE 决定。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/visitor/ExpressionVisitor.java`：只读上下文。visitMod（第 392 行）只是通用访问者分派入口，不包含求值逻辑。
  - `fe/fe-core/src/main/java/org/apache/doris/rewrite/RewriteImplicitCastRule.java`：无关。apply（第 45-59 行）只改写旧优化器中谓词左侧的隐式 cast，与取模无关。
  - `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`：相关上下文。第 37-48 行断言 mod/pmod(最小有符号数,-1) 抛出 "Division of minimal signed number by minus one"，修复后必须改为期望 0，是必要的边界断言。
- 必要职责／companion 修订（没有则写无）：无
  - 组1 required：`be/src/vec/functions/modulo.cpp`、`regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
    companion：`be/test/vec/function/function_arithmetic_test.cpp`、`be/src/vec/data_types/number_traits.h`
    只读：`be/src/vec/functions/function_binary_arithmetic.h`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/Pmod.java`
  - 备选：条件化备选：若决定 pmod 保持抛错语义，只修改 ModuloImpl 两个整数 apply 分支（modulo.cpp 第 68、83 行），PModuloImpl（第 113、128 行）保留，并相应只改 test_mod.groovy 第 38-43 行的 mod 断言；若 pmod 同样应返回 0，则两个 Impl 都改为对 b==-1 直接返回 0 而非调用 throw_if_division_leads_to_FPE。number_traits.h 的 ResultOfModulo（第 185 行）仅用于核对 INT%TINYINT 的实际分派类型为 Int32/Int8，使 numeric_limits<A>::min() 判定在第 41 行命中，不需要修改。
  - 依据：modulo.cpp 第 37-47 行 throw_if_division_leads_to_FPE 在 b==-1 且 a==numeric_limits<A>::min() 时抛 INVALID_ARGUMENT，ModuloImpl::apply 向量路径第 68 行与标量路径第 83 行、PModuloImpl 第 113/128 行都调用它，报错文案与输入 actual 完全一致；期望改为返回 0，所以修改点在 modulo.cpp。test_mod.groovy 第 37-48 行明确断言该异常，修复后必然失败，属必须修改的边界断言。function_arithmetic_test.cpp 第 34 行已有 mod 单测，可作为类型化边界单测的落点，属必须核对的 companion 而非必然修改。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：BE scalar/execution，问题族 `integer_modulo_min_signed_by_minus_one`，有专用规则，非跨层，assisted。依据：控制面 98c83ab 的 localization-rules.yaml 规则 be_integer_modulo_boundary（第 156-175 行）直接把 modulo/pmod/mod( 路由到 be/src/vec/functions/modulo.cpp 和 test_mod.groovy，branch-overlays.yaml 第 7 行为 branch-3.1 继承该规则，所以存在专用规则。修改只在 BE 标量函数内，FE 没有整数 mod 的常量折叠实现（NumericArithmetic 只有 fmod 浮点版本），因此不跨层。两条必要职责路径 modulo.cpp 与 test_mod.groovy 在 source-references 中都标记 analyst_added_after_prediction=true，所以记为 assisted。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：仅静态阅读，未运行 Doris；未确认 pmod 是否应同步改为返回 0，这是语义决策，需人工确定；未核对 Nereids 对 mod(INT,TINYINT) 是否先把参数统一为 INT，但两种分派下第 41 行判定都会命中。本草稿不是批准。
  - 把 test_mod.groovy 列为 required_files。修复后该断言必然失败，但测试不是缺陷职责，建议改列 companion。

## issue-51168-create-view-analysis

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：建议支持。
- 新增上下文逐路径分类及源码依据：
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateViewStmt.java`：只读上下文。CreateViewStmt.setInlineViewDef（行 111-113）只接收已重写的 SQL 并持久化，不参与限定符生成。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/Env.java`：只读上下文。Env 的 DDL 打印（行 3918-3927）仅输出 view.getInlineViewDef() 供 SHOW CREATE VIEW 对照，不生成重写内容。
  - `fe/fe-core/src/main/java/org/apache/doris/common/FeNameFormat.java`：无关。FeNameFormat 只做名称格式校验（如行 116-117 checkColumnNamePrefix），与视图 SQL 重写和 slot 限定符无关。
  - `fe/fe-core/src/main/java/org/apache/doris/common/util/Util.java`：无关。common/util/Util 是通用工具（行 181 executeCommand、行 260 getSchemaSignatureString），不在 CREATE VIEW 重写链上。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`：需修订职责组。LogicalPlanBuilderForCreateView.visitAliasQuery（行 80-95）、withTableAlias（行 137-147）、visitColumnReference（行 203-207）登记 CTE 名、表别名与列引用的替换位置，是必须核对的同伴。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`：需修订职责组。BindExpression.bindProject（行 677-687）在星号展开时用 toSqlWithBackquote（行 1124-1127）按 slot 限定名写替换串，需核对展开出的限定符是否为外层别名。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateViewCommand.java`：只读上下文。CreateViewCommand.run（行 39 起）只调用 createViewInfo 的 init/validate/translate 流程，不含重写逻辑。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`：需修订职责组。BaseViewInfo.PlanSlotFinder/SlotDealer.visitSlot（行 299-407）按 slot.getQualifier() 回填持久化 SQL，是本组修改点。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateViewInfo.java`：只读上下文。CreateViewInfo.init（行 57-68）调用 analyzeAndFillRewriteSqlMap，translateToLegacyStmt（行 76-88）调用 rewriteSql 并 setInlineViewDef，是调用链上的编排。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalPlan.java`：无关。LogicalPlan 只是 57 行的接口定义，不含视图重写或限定符逻辑。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/util/Utils.java`：只读上下文。Utils.qualifiedNameWithBackquote（行 143-159）只按传入限定符拼接反引号名，错误限定符来自调用方。
  - `fe/fe-core/src/main/java/org/apache/doris/qe/ConnectContext.java`：无关。ConnectContext.getStatementContext（行 1004）只是访问器，不影响替换内容。
- 必要职责／companion 修订（没有则写无）：无
  - 组1 required：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
    companion：`fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
    只读：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateViewInfo.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/util/Utils.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalSubQueryAlias.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/StatementContext.java`
  - 备选：条件化备选：若最小复现证明错误替换串来自 SELECT * 展开而非逐 slot 回填，则修改点改为 BindExpression.bindProject（行 677-687 用 toSqlWithBackquote 写星号替换串），BaseViewInfo 降为必须核对；若根因是 CTE 名/表别名的位置登记，则修改点为 LogicalPlanBuilderForCreateView.visitAliasQuery/withTableAlias（行 80-95、137-147）。
  - 依据：BaseViewInfo.analyzeAndFillRewriteSqlMap（行 103-118）在分析后用 PlanSlotFinder 遍历计划，SlotDealer.visitSlot（行 403-407）按 slot 的 indexInSql 写入 slot.getQualifier() 限定名，StatementContext.addIndexInSqlToString 是 TreeMap.put，后写覆盖先写。基线 LogicalSubQueryAlias.computeOutput（行 97-108）用 withQualifier 换上别名限定符但保留原 indexInSqlString，AnalyzeCTE.analyzeCte（行 88-110）对 CTE 体使用完整 Analyzer。由此推断：带原 SQL 位置的 slot 一旦以别名/外层限定符出现在被遍历的表达式中，就会把内层列持久化为外层限定名。该推断与输入现象一致但未复现，所以修改点暂定为视图 SQL 回填逻辑 BaseViewInfo。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：Agent草稿（非本人确认）：FE analysis/rewrite，问题族 `create_view_cte_qualifier_rewrite`，有专用规则，非跨层，assisted。依据：控制面 98c83ab localization-rules.yaml 的 create_view_sql_rewrite 规则（branch-3.1）直接列出 BaseViewInfo、BindExpression、LogicalPlanBuilderForCreateView；三者都是冻结预测后人工补查路径，职责依赖它们，故为 assisted。仅 FE Nereids 分析，非跨层。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：未运行复现，未取得 SHOW CREATE VIEW 输出；上述机制是静态推断，确切触发 SQL 形状（CTE 内表别名、子查询别名或星号展开）未确认，因此保留条件化备选组。
  - 机制未复现，保留星号展开（BindExpression.bindProject）与别名登记（LogicalPlanBuilderForCreateView）两个条件化备选组。

## issue-51188-mysql-local-infile

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：建议支持。
- 新增上下文逐路径分类及源码依据：
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/LoadColumnsInfo.java`：无关。LoadColumnsInfo.toSql（行 63-75）拼接 COLUMNS 子句，但基线中除自身外没有 new LoadColumnsInfo 调用，不在 MySQL LOAD 链上。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/UnifiedLoadStmt.java`：只读上下文。UnifiedLoadStmt.buildMysqlLoadStmt（行 45-48）只把 DataDescription 包装成 LoadStmt，是入口编排，不承担职责。
  - `fe/fe-core/src/main/java/org/apache/doris/common/proc/LoadProcDir.java`：无关。LoadProcDir.fetchResult/analyzeColumn（行 61、117）服务 SHOW LOAD 展示，与 MySQL LOAD 执行无关。
  - `fe/fe-core/src/main/java/org/apache/doris/load/LoadExprTransformUtils.java`：无关。LoadExprTransformUtils.initColumns（行 131-140）用于 broker/stream load 列规划，与 LOCAL INFILE 收包和连接所有权无关。
  - `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManager.java`：只读上下文。LoadManager.getMysqlLoadManager（行 158-160）只返回 MysqlLoadManager 实例。
  - `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManagerAdapter.java`：只读上下文。LoadManagerAdapter.submitLoadFromInsertStmt（行 42-58）在 MYSQL_LOAD 分支转调 executeMySqlLoadJobFromStmt，是调用链上的转发。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BulkLoadDataDesc.java`：无关。BulkLoadDataDesc 服务 Nereids LoadCommand；isMysqlLoad（行 89）在基线 nereids 中无设置点，toSql（行 271-298）不进入 MySQL LOAD 链。
- 必要职责／companion 修订（没有则写无）：无。已有精确职责批准保持不变，不重签。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：已有覆盖批准保持不变，不重签。
- 本人确认的规范化 payload SHA256：已有批准 `585d3dcb5384b21598f1f80cf8ca70a560b0c4ef4d6797a87392123868c574df` 不能替新增字段签字；并入新增上下文后的 payload 待规范化重算。
- 限制及仍缺证据：新增路径均不读取 MySQL 通道，不揭示对 MysqlLoadManager/MysqlChannel 的职责遗漏。未运行。
## issue-60213-cloud-restore-state

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：证据不足。
- 新增上下文逐路径分类及源码依据：
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java`：只读上下文。RestoreStmt.analyzeProperties（行 179-230）只解析 reserve_replica 等属性和云模式 storage vault，getStorageVaultName（行 147）向作业传参；它不参与 CloudRestoreJob 的序列化或重放，不揭示职责遗漏。
- 必要职责／companion 修订（没有则写无）：
  - 不给出唯一职责组。
  - 备选：保留已有本人“证据不足”结论：CloudRestoreJob.gsonPostProcess 未调用 super 有静态支持，但缺少重启前后元数据对比。
  - 依据：本次不重审职责，只分类新增路径。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：storage/recovery，问题族 `cloud_restore_job_state_replay`，有专用规则，非跨层，autonomous。依据：沿用先前建议并核对：98c83ab localization-rules.yaml 的 backup_restore_state_and_replica_semantics 规则直接列出 CloudRestoreJob.java，故有专用规则；仅 FE 元数据持久化，非跨层；新增路径非人工补查。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：缺重启前后元数据和重放证据，职责结论保持 insufficient；未运行。

## issue-64803-string-split-return

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：支持。
- 新增上下文逐路径分类及源码依据：
  - `be/src/vec/functions/function_string.h`：相关上下文。FunctionSplitByString::_execute_constant_delimiter 行 2275-2278 与 _execute_vector 行 2331-2334 对空源串只 push offset、不插入元素，导致 []；_execute_constant_src_string 行 2373 起对空串已输出一个元素，可作对照。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/BuiltinScalarFunctions.java`：只读上下文。行 897 只把 SplitByString 注册为 split_by_string，不含返回语义。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`：相关上下文。splitByString 行 719-736 中行 721-723 对空 first 返回空 ArrayLiteral，是 FE 常量折叠给出 [] 的位置；行 731 的 split(..., -1) 对非空分隔符本可得到 ['']。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SplitByString.java`：只读上下文。类声明行 38-39 只定义签名与 PropagateNullable，不决定空串的元素个数。
  - `fe_plugins/sparksql-converter/src/main/java/org/apache/doris/plugin/dialect/spark/SparkSql3FnCallTransformers.java`：无关。行 64 只把 Spark 方言的 split 映射到 split_by_string，不在复现路径上。
  - `regression-test/suites/function_p0/test_array_map.groovy`：无关。行 162-164 对非空 bt 元素做 split_by_string(x, '-')，不测试空源串。
  - `regression-test/suites/load_p0/stream_load/test_array_with_func_load.groovy`：无关。行 39 在 stream load 列映射中使用 split_by_string(tmp,'|')，不覆盖空串返回值。
  - `regression-test/suites/mv_p0/test_dup_mv_expr_priority/test_dup_mv_expr_priority.groovy`：无关。行 37-46 测试物化视图表达式改写中的 element_at(split_by_string(...))，与空串语义无关。
  - `regression-test/suites/mysql_fulltext_array_contains/load.groovy`：无关。行 128-202 只在导入列映射中使用 split_by_string。
  - `regression-test/suites/nereids_p0/system/test_query_sys.groovy`：无关。行 61 的 random(1,array_size(split_by_string(...))) 结果本身随机，不校验空串语义。
  - `regression-test/suites/query_p0/sql_functions/array_functions/sql/q04.sql`：无关。行 70-72 用 arrays_overlap 匹配 '23'、'22'、'35'，多出的空字符串元素不改变结果。
  - `regression-test/suites/query_p0/sql_functions/string_functions/test_split_by_string.groovy`：相关上下文。行 24、37 直接测试 split_by_string('',',')，行 65-66 插入空串加逗号的表数据并在行 76 逐行调用，修复后需同步更新期望输出。
- 必要职责／companion 修订（没有则写无）：
  - 组1 required：`be/src/vec/functions/function_string.h`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`
    companion：`regression-test/suites/query_p0/sql_functions/string_functions/test_split_by_string.groovy`、`regression-test/data/query_p0/sql_functions/string_functions/test_split_by_string.out`、`regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy`
    只读：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SplitByString.java`、`fe/fe-core/src/main/java/org/apache/doris/catalog/BuiltinScalarFunctions.java`
  - 备选：BE 内部按分隔符形态分三条路径。常量分隔符 _execute_constant_delimiter（行 2257-2312，str_ref.size==0 分支行 2275-2278）是复现 SQL 实际走的路径，必须修改。逐行分隔符 _execute_vector（行 2314-2359，行 2331-2334）有相同的空串跳过，修复只影响表列加非空逐行分隔符的情形，是否一并修改应由一致性用例决定，不能预设。常量源串 _execute_constant_src_string（行 2361-2412）对空串和非空分隔符已经输出一个空元素，只需核对，不需修改。空分隔符加空串（split_by_string('','')）的期望值本 issue 未给出，修复应只针对非空分隔符，split_empty_delimiter 对空串本就不产生元素。
  - 依据：复现 SQL 两个参数都是常量：FE 的 StringArithmetic.splitByString（@ExecFunction 行 719-736）在行 721-723 遇到空输入直接返回空 ArrayLiteral，常量折叠得到 []。关闭折叠时 BE 的 FunctionSplitByString::execute_impl 行 2238 因 right_const 进入 _execute_constant_delimiter，行 2275-2278 对空串只推进 offset、不插入元素，同样得到 []。两层都需改为输出一个空字符串元素，因此 FE 与 BE 各有一个必改文件。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：Agent草稿（非本人确认）：BE scalar/execution，问题族 `string_split_empty_input_return`，有专用规则，跨层，assisted。依据：控制面 98c83ab 的 knowledge-map/localization-rules.yaml 有专用规则 be_string_split_return_semantics（行 119-138，关键词 split_by_string，候选正是 function_string.h 与 StringArithmetic.java），所以不属于无专用规则。FE 常量折叠与 BE 向量执行都返回 []，需要两层一起修改，属于跨层。两个必改文件都标为 analyst_added_after_prediction，因此记为 assisted。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：没有运行 Doris。test_split_by_string.out 与 fold_constant_string_arithmatic.groovy（基线行 887 已有 split_by_string('',',')）不在本次新增路径中，是我在基线 clone 中确认存在的。split_by_string('','') 与逐行分隔符路径的期望语义没有 issue 依据，草稿只把它们列为条件化核对项。
  - 待本人裁定：split_by_string('','') 的期望值和 20200101.00 这类带零小数日期数值在 issue 中没有依据，只作待核对项。

## issue-64828-integer-division-boundary

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：证据不足。
- 新增上下文逐路径分类及源码依据：
  - `be/src/vec/functions/int_div.cpp`：只读上下文。第 33 行把 FunctionIntDiv 定义为 FunctionBinaryArithmetic<DivideIntegralImpl,...> 并在第 35-37 行注册，只是分派入口，计算逻辑在 int_div.h。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/AnalyticExpr.java`：无关。NTILE 改写（第 294、313、318 行）用 INT_DIVIDE 计算 count/bucketNum，不会出现最小值除以 -1。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/ArithmeticExpr.java`：只读上下文。旧优化器 case INT_DIVIDE（第 384-387、541-545 行）只把非定点参数提升为 BIGINT，决定参数类型但不处理边界。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ArithmeticFunctionBinder.java`：只读上下文。FUNCTION_TO_EXPRESSION 第 51 行把 int_divide 绑定为 IntegralDivide，处于调用链上但不承担职责。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/IntegralDivide.java`：只读上下文。IntegralDivide 实现 AlwaysNullable（第 34 行），FE 已声明结果可为 NULL，与期望一致，无需修改。
  - `fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/GenerateFunction.java`：无关。第 160 行 identicalSignatureFunctions 只是测试代码生成器中的函数名列表。
  - `fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/FunctionTest.java`：无关。第 105-115 行只列举运算符名（含 int_divide），不覆盖边界语义。
  - `regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy`：相关上下文。第 28 行只测 int_divide(1,1)，第 51 行表列用例被注释，是规则指定的回归落点但目前没有最小值除以 -1 的断言。
- 必要职责／companion 修订（没有则写无）：
  - 组1 required：`be/src/vec/functions/int_div.h`
    companion：`regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy`
    只读：`be/src/vec/functions/int_div.cpp`、`be/src/vec/functions/function_binary_arithmetic.h`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/IntegralDivide.java`
  - 备选：该组只是对 int_div.h 的静态职责建议，不选为批准。保留已有本人结论：根因证据不足。
  - 依据：int_div.h 中 DivideIntegralImpl 标量 apply（第 61-63 行）执行 a / (b + is_null)，最小 BIGINT / -1 可能触发 SIGFPE；向量 apply 在常量除数时走 libdivide::divider<A>（第 48-50 行），-1 可能回绕而非崩溃。两条路径哪条对应复现查询未实测，所以根因证据不足。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：Agent草稿（非本人确认）：BE scalar/execution，问题族 `integer_division_min_signed_by_minus_one`，有专用规则，非跨层，autonomous。依据：沿用先前建议并已核对：控制面 98c83ab localization-rules.yaml 规则 be_integer_division_boundary（第 139-155 行）以 int_divide/sigfpe 等关键词直接路由到 be/src/vec/functions/int_div.h，因此存在专用规则；修改限于 BE 标量函数，不跨层；8 条路径在 source-references 中均非 analyst_added_after_prediction，记为 autonomous。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：保留已有本人"证据不足"结论，未实测标量路径与 libdivide 路径的实际行为；int_div.h 不在本次新增路径中，只作静态建议。本草稿不是批准。

## issue-66419-mysql-load-reserved-identifier

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：支持。
- 新增上下文逐路径分类及源码依据：
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/LoadColumnsInfo.java`：无关。LoadColumnsInfo.toSql（行 63-75）拼接 COLUMNS 子句，但基线中除自身外没有 new LoadColumnsInfo 调用，不在 MySQL LOAD 链上。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/UnifiedLoadStmt.java`：只读上下文。UnifiedLoadStmt.buildMysqlLoadStmt（行 45-48）只把 DataDescription 包装成 LoadStmt，是入口编排，不承担职责。
  - `fe/fe-core/src/main/java/org/apache/doris/common/proc/LoadProcDir.java`：无关。LoadProcDir.fetchResult/analyzeColumn（行 61、117）服务 SHOW LOAD 展示，与 MySQL LOAD 执行无关。
  - `fe/fe-core/src/main/java/org/apache/doris/load/LoadExprTransformUtils.java`：只读上下文。LoadExprTransformUtils.initColumns（行 131-140）处理已解析的列描述，位于 columns 请求头解析之后，不决定标识符引号。
  - `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManager.java`：只读上下文。LoadManager.getMysqlLoadManager（行 158-160）只返回 MysqlLoadManager 实例。
  - `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManagerAdapter.java`：只读上下文。LoadManagerAdapter.submitLoadFromInsertStmt（行 42-58）在 MYSQL_LOAD 分支转调 executeMySqlLoadJobFromStmt，是调用链上的转发。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BulkLoadDataDesc.java`：无关。BulkLoadDataDesc 服务 Nereids LoadCommand；isMysqlLoad（行 89）在基线 nereids 中无设置点，toSql（行 271-298）不进入 MySQL LOAD 链。
- 必要职责／companion 修订（没有则写无）：无。已有精确职责批准保持不变，不重签。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：：已有覆盖批准保持不变，不重签。
- 本人确认的规范化 payload SHA256：已有批准 `d5952d4522fb361343403cb39d2ef754d3c96bc10e0448d98eca864702182697` 不能替新增字段签字；并入新增上下文后的 payload 待规范化重算。
- 限制及仍缺证据：MySQL LOAD 的 columns 头由 MysqlLoadManager.getColumns（基线行 271-286，Joiner 直接拼接 fileFieldNames）生成，新增路径不揭示职责遗漏。未运行。

## development-68716-41-v1

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：证据不足。
- 新增上下文逐路径分类及源码依据：
  - `be/src/exec/sink/vrow_distribution.cpp`：无关。VRowDistribution::_get_tablet_ids（第261行）等只做导入行到分区/tablet的路由，与本例问题无关，仅因复现DDL含DISTRIBUTED BY被检索到。
  - `be/src/exprs/function/function_string_search.cpp`：相关上下文。FunctionSubstringIndex（第379行）负数count分支用substr.rfind(delimiter_str, offset)并以offset-1继续（第505-535行，rfind在第521行），允许分隔符重叠匹配，'aaa','aa',-1得到空串；这是条件化B组（改BE）的候选文件。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/DistributionDesc.java`：无关。DistributionDesc只有分桶数与autoBucket的构造和读写（第36-53行），与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/HashDistributionDesc.java`：无关。HashDistributionDesc.analyze（第55行）与toDistributionInfo（第109行）校验并转换建表哈希分布列，与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/RandomDistributionDesc.java`：无关。RandomDistributionDesc.analyze（第41行）只处理随机分桶描述，与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/BuiltinScalarFunctions.java`：只读上下文。第1095行只把SubstringIndex注册为substring_index，在调用链上但不承担语义。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/DistributionInfo.java`：无关。DistributionInfo是分布信息抽象基类，只有getType/getBucketNum/toSql/equals等（第44-118行），与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java`：无关。HashDistributionInfo.checkDistributionColumnType（第58行起）只校验分布列类型，与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/OlapTable.java`：无关。OlapTable中与分布相关的只有rebuildDistributionInfo（第564行）等元数据维护，与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/TableIf.java`：无关。TableIf是表元数据接口，检索命中的autoAnalyzeEnabled（第650行）等与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/datasource/CatalogIf.java`：无关。CatalogIf是Catalog接口，命中的enableAutoAnalyze（第189行）与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/datasource/hive/HMSExternalTable.java`：无关。HMSExternalTable.isDistributionColumn/getDistributionColumnNames（第1020-1026行）只服务Hive外表分布元数据，与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`：相关上下文。StringArithmetic.substringIndex（第802-828行）用first.split(Pattern.quote(chr), -1)左起不重叠切分，'aaa'按'aa'得到['','a']，-1返回'a'；这是条件化A组（改FE）的候选文件。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SubstringIndex.java`：只读上下文。SubstringIndex只声明签名与PropagateNullable（第38-44行），不含求值逻辑。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java`：无关。DistributionDescriptor.validate（第75行）只校验Nereids建表分布描述，与本例问题无关。
  - `regression-test/suites/function_p0/test_substring_index.groovy`：相关上下文。表驱动用例在第83行以列参数调用substring_index(str, delimiter, count)，含负count行，但没有自重叠分隔符；是补列执行回归的候选位置。
  - `regression-test/suites/function_p0/test_substring_index_columns.groovy`：相关上下文。第51、69-70行以列参数测试正负count；控制面branch-overlays.yaml第40行把它列为substring_index的测试候选。
  - `regression-test/suites/function_p0/test_substring_index_simple.groovy`：只读上下文。第22-34行只有字面量qt_sql，分隔符'|'/'XYZ'不自重叠，不覆盖本例且不区分FE/BE路径。
  - `regression-test/suites/nereids_function_p0/scalar_function/S.groovy`：只读上下文。第259-262行只测count=2、分隔符为空格，不涉及负count或重叠。
  - `regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy`：相关上下文。第1371-1385行testFoldConst覆盖substring_index的FE/BE折叠一致性（含负count），缺自重叠分隔符；是补FE/BE一致性回归的候选位置。
  - `regression-test/suites/nereids_p0/sql_functions/string_functions/test_string_function.groovy`：只读上下文。第172-179行只测'hello world'按空格及'prefix__string2'的正count，不覆盖负count重叠。
  - `regression-test/suites/query_p0/sql_functions/string_functions/test_string_function.groovy`：只读上下文。第329-336行与nereids版相同，仅普通分隔符用例，不覆盖本例。
- 必要职责／companion 修订（没有则写无）：Agent草稿（非本人确认）：
  - 不给出唯一职责组。
  - 备选：保留已有证据不足结论：条件化A组改FE StringArithmetic.substringIndex（split左起不重叠），条件化B组改BE function_string_search.cpp FunctionSubstringIndex（rfind允许重叠）；规范语义未定，不选组。
  - 依据：FE第806行split与BE第521行rfind对'aaa','aa',-1分别给出'a'与''，源码确认分歧存在，但基线内无可判定哪一侧为规范语义的契约。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：Agent草稿（非本人确认）：BE scalar/execution，问题族 `substring_index_overlapping_delimiter_fold_parity`，有专用规则，跨层，autonomous。依据：98c83ab localization-rules.yaml第79-100行fe_string_scalar_folding_consistency（branch-4.1，sql_functions含substring_index）把本问题族直接路由到StringArithmetic.java，属有专用规则；规则domain为scalar_function_semantics，并说明BE对照不自动要求改BE，故沿用BE scalar/execution，但若定为A组，FE analysis/rewrite同样成立。FE与BE实现分歧构成跨层。冻结输入即含两侧语义差异，无补查路径，记autonomous。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：未运行Doris，规范语义（MySQL式重叠与否）未经契约确认；分类不选组。22条新增路径中12条分布/元数据路径仅因复现DDL被检索。
  - 规则 fe_string_scalar_folding_consistency（localization-rules.yaml 79–100 行）只路由到 FE StringArithmetic，若选 A 组则领域应为 FE analysis/rewrite。BE 的 substring_index rfind 在第 521 行（FunctionSubstringIndex 起于第 379 行）；旧回执引用的 333–360 行位于 FunctionSplitPart（208–378 行），是另一个函数，旧依据的行号需本人修订。

## development-69490-41-v1

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：基线不适用。
- 新增上下文逐路径分类及源码依据：
  - `be/src/cloud/cloud_meta_mgr.cpp`：无关。基线不适用，本条仅作背景记录：BE Cloud 元数据 RPC 代码，第487-495行 RpcRateLimitCtx/apply_rate_limit 的 limit 是 RPC 限流，与 FE 子查询 LIMIT 语义无关。
  - `be/src/exprs/function/array/function_array_apply.cpp`：无关。基线不适用，本条仅作背景记录：第57行 FunctionArrayApply 是 BE 数组函数 array_apply 的 execute_impl（第75行），与 Nereids 相关子查询的 Apply 计划节点同名不同义。
  - `cloud/src/meta-service/meta_service_rate_limit_helper.cpp`：无关。基线不适用，本条仅作背景记录：Meta Service 限流辅助代码，第57行 limit_bytes 为内存/速率限制，与 SQL LIMIT 无关。
  - `fe/fe-core/src/main/java/org/apache/doris/datasource/FileQueryScanNode.java`：无关。基线不适用，本条仅作背景记录：第600-603行 getLimit() 只用于外表扫描的 adaptivePipelineTaskSerialReadOnLimit 判断，不参与子查询分析或 Apply 改写。
  - `fe/fe-core/src/main/java/org/apache/doris/mtmv/MTMVRelatedPartitionDescSyncLimitGenerator.java`：无关。基线不适用，本条仅作背景记录：第47行 apply() 与第51行 getSyncLimit() 处理物化视图分区同步上限，与子查询 LIMIT 无关。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/jobs/cascades/ApplyRuleJob.java`：无关。基线不适用，本条仅作背景记录：第45行 ApplyRuleJob 是 Cascades 通用规则执行作业（第58行构造），不承载任何子查询 LIMIT 语义。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/SubqueryToApply.java`：只读上下文。基线不适用，本条仅作背景记录：addApply（第386行）在第430行读取 limitOneIsEliminated 并在第465行构造 LogicalApply，位于子查询调用链下游；基线上 LIMIT 0/OFFSET/根 LIMIT 已在 SubExprAnalyzer 第93-98、117、223-229行先行折叠或拒绝。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/EliminateLimitUnderApply.java`：只读上下文。基线不适用，本条仅作背景记录：build() 第34-43行对相关 Apply 去掉右侧 LogicalLimit，是报告现象的潜在机制；但基线 SubExprAnalyzer 已阻止带 LIMIT 的相关 EXISTS/IN 到达此处，只作背景。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/EliminateSortUnderApply.java`：只读上下文。基线不适用，本条仅作背景记录：buildRules() 第36-51行去掉 Apply 右侧 Sort，与 ORDER BY LIMIT 相关；基线上根为 LIMIT 的相关 IN 已在 checkRootIsLimit 被拒绝，只作背景。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/PullUpCorrelatedFilterUnderApplyAggregateProject.java`：无关。基线不适用，本条仅作背景记录：第72-76行只匹配 Apply 下的 Aggregate/Filter 结构以上拉相关过滤，不涉及 Limit 节点。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/UnCorrelatedApplyAggregateFilter.java`：无关。基线不适用，本条仅作背景记录：第72-76行只匹配 Apply->Aggregate->Filter 模式，不涉及 Limit/Offset。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/UnCorrelatedApplyFilter.java`：无关。基线不适用，本条仅作背景记录：第55行只匹配相关 Apply 下的 LogicalFilter 并上拉相关谓词，不处理 Limit。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/UnCorrelatedApplyProjectFilter.java`：无关。基线不适用，本条仅作背景记录：第64行只匹配 Apply->Project->Filter，不处理 Limit。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/batch/ApplyToJoin.java`：只读上下文。基线不适用，本条仅作背景记录：第33-37行仅把 Scalar/In/ExistsApplyToJoin 组成批规则，是 Apply 转 Join 的下游入口，本身无 LIMIT 逻辑。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowCommand.java`：无关。基线不适用，本条仅作背景记录：第42行 ShowCommand 是 SHOW 命令基类（第53行 run），与子查询无关。
  - `fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/SubqueryToApplyTest.java`：无关。基线不适用，本条仅作背景记录：第46-47行仅有 testAddNvlAggregate，测试标量子查询补 nvl 聚合，不覆盖 LIMIT/OFFSET。
  - `fe/fe-core/src/test/java/org/apache/doris/nereids/rules/rewrite/UnCorrelatedApplyFilterTest.java`：无关。基线不适用，本条仅作背景记录：第43-56行 testCorrelatedFilter/testComplexFilter 的 EXISTS 子查询不含 LIMIT/OFFSET/ORDER BY，不覆盖本问题。
- 必要职责／companion 修订（没有则写无）：
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：Agent草稿（非本人确认）：无（暂定 FE analysis/rewrite，仅作背景），问题族、规则覆盖、跨层、assistance 均不填。依据：基线不适用，本例不计入可评分覆盖；仅保留 provisional domain FE analysis/rewrite 作背景，其余字段置 null。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：结论来自对基线源码的静态阅读，未运行 Doris；未查看预测排名、报告或上游修复补丁。若 ORDER BY 分析后在 LIMIT 上方插入 Project 使根不是 LogicalLimit，IN 情形是否仍被拒绝未经运行确认，但 EXISTS LIMIT 0 与 OFFSET 两条已足以说明输入行为与基线不符。新增路径分类只作背景记录，不构成职责组。

## community-68714-v1

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：支持。
- 新增上下文逐路径分类及源码依据：
  - `fe/fe-core/src/main/java/org/apache/doris/datasource/lance/source/LancePredicateConverter.java`：无关。LancePredicateConverter在第262行起把BoolLiteral等转换为Lance外表谓词，与内表DOUBLE->BOOLEAN折叠无关。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnBE.java`：只读上下文。collectConst（第205行）与shouldSkipFold（第230-250行）只决定是否把常量交BE折叠，不跳过也不改写DOUBLE->BOOLEAN语义；与已批准的FoldConstantRuleOnFE同为调用链上下文，不揭示职责遗漏。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SimplifyInPredicate.java`：无关。simplify（第52-57行）只改写DateV2/DateTimeV2的IN谓词，复现中没有IN。
- 必要职责／companion 修订（没有则写无）：无。已有精确职责批准保持不变，不重签。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：已有覆盖批准保持不变，不重签。
- 本人确认的规范化 payload SHA256：已有批准 `d8ee6e3dc5a4f9e642d9f922febf28c2428c91b6f70dbb2fe1720559b1847e0b` 不能替新增字段签字；并入新增上下文后的 payload 待规范化重算。
- 限制及仍缺证据：新增3条路径都不揭示职责遗漏；未运行Doris。

## community-68722-v1

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：证据不足。
- 新增上下文逐路径分类及源码依据：
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/LiteralExpr.java`：无关。旧analysis层LiteralExpr.create（第69行）按字符串构造LargeIntLiteral，Nereids折叠路径不经过它。
  - `fe/fe-core/src/main/java/org/apache/doris/datasource/lance/source/LancePredicateConverter.java`：无关。LancePredicateConverter（第74行起）把字面量转换为Lance外表谓词，与内表CAST折叠无关。
  - `fe/fe-core/src/main/java/org/apache/doris/datasource/trinoconnector/source/TrinoConnectorPredicateConverter.java`：无关。第263-276行把LiteralExpr转换为Trino谓词值，只服务外表下推。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnBE.java`：只读上下文。collectConst（第205行）跳过已是字面量的表达式，shouldSkipFold（第230行）不跳过DOUBLE->LARGEINT CAST；它决定常量交给BE折叠还是留在FE，在调用链上但不承担转换语义。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SimplifyComparisonPredicate.java`：无关。第140-160行只在比较谓词中按类型极值收窄CAST，复现SQL不含比较。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SimplifyInPredicate.java`：无关。simplify（第52-57行）只处理DateV2/DateTimeV2的IN谓词。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteral.java`：无关。uncheckedCastTo（第106-147行）处理BOOLEAN源值，与DOUBLE源无关。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteral.java`：无关。uncheckedCastTo（第602-630行）处理DATE源值转LARGEINT，与DOUBLE源无关。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteral.java`：无关。uncheckedCastTo（第395-427行）处理DATETIME源值，与DOUBLE源无关。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DoubleLiteral.java`：相关上下文。DoubleLiteral.uncheckedCastTo（第86-110行）对整数目标类型不处理，交给super即FractionalLiteral；getBigDecimalValue（第66-67行）同样走String.valueOf十进制文本，是A组须核对的伴随证据。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java`：相关上下文。FractionalLiteral.uncheckedCastTo（第43-70行）用new BigDecimal(value.toString())按十进制最短文本得到恰好10^38，再在第69-70行构造LargeIntLiteral，与BE按二进制真值得到99999999999999997748809823456034029568分歧；是条件化A组（改FE）的候选文件。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/IntegerLikeLiteral.java`：无关。uncheckedCastTo（第55-107行）处理整数源值。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java`：只读上下文。checkedCastTo在第194-196行用LargeIntType极值做范围检查，再调用deprecatingUncheckedCastTo分派到子类；在调用链上但不决定数值。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/NumericLiteral.java`：无关。NumericLiteral只承担compareTo等（第48-60行），不参与CAST数值转换。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/StringLikeLiteral.java`：无关。uncheckedCastTo（第127-198行）处理字符串源值；复现中'1e38'是DOUBLE字面量而非字符串CAST。
  - `fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteralTest.java`：无关。testUncheckedCast（第39-54行）只测BOOLEAN源转换。
  - `fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteralTest.java`：无关。DateLiteralTest（第39行起）测试DATE字面量，不覆盖DOUBLE->LARGEINT。
  - `fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteralTest.java`：无关。DateTimeLiteralTest（第41行起）测试DATETIME字面量，不覆盖本例。
- 必要职责／companion 修订（没有则写无）：无
  - 不给出唯一职责组。
  - 备选：保留已有证据不足结论：FE FractionalLiteral按十进制文本转换与BE cast_to_basic_number_common.h按二进制真值转换分歧，修改侧未定，不选组。
  - 依据：FractionalLiteral第56行new BigDecimal(value.toString())确认FE十进制语义；新增路径未提供决定哪侧为规范的契约。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：Agent草稿（非本人确认）：FE analysis/rewrite，问题族 `double_to_largeint_literal_column_parity`，规则外，跨层，autonomous。依据：98c83ab localization-rules.yaml中数值CAST规则be_numeric_date_cast_semantics仅适用branch-3.1且针对日期，knowledge-map中无FractionalLiteral或DOUBLE->LARGEINT的路由，属规则外。FE字面量与BE列转换分歧构成跨层。冻结输入即含两侧差异，无补查路径，记autonomous。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：未运行Doris；BE cast_to_basic_number_common.h不在本次新增路径中，未重读；修改侧未定。
  
## community-68749-v1

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：、支持。
- 新增上下文逐路径分类及源码依据：
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/DistributionInfo.java`：只读上下文。DistributionInfo是HashDistributionInfo的抽象基类，只有getType/getBucketNum/toDistributionDesc/toSql/equals（第44-118行），不含类型校验；已批准的checkDistributionColumnType位于子类HashDistributionInfo第58行，不揭示职责遗漏。
- 必要职责／companion 修订（没有则写无）：无。已有精确职责批准保持不变，不重签。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：已有覆盖批准保持不变，不重签。
- 本人确认的规范化 payload SHA256：、已有批准 `6f1720608db4959d66ff9a7ca99ff78b9b3650a71d001f51544af4286eb5e5cd` 不能替新增字段签字；并入新增上下文后的 payload 待规范化重算。
- 限制及仍缺证据：新增1条路径不揭示职责遗漏；未运行Doris。

## community-69062-v1

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：证据不足。
- 新增上下文逐路径分类及源码依据：
  - `be/src/exec/sink/vrow_distribution.cpp`：无关。VRowDistribution::_get_tablet_ids（第261行）等只做导入行到分区/tablet的路由，与本例问题无关，仅因复现DDL含DISTRIBUTED BY被检索到。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/DistributionDesc.java`：无关。DistributionDesc只有分桶数与autoBucket的构造和读写（第36-53行），与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/HashDistributionDesc.java`：无关。HashDistributionDesc.analyze（第55行）与toDistributionInfo（第109行）校验并转换建表哈希分布列，与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/RandomDistributionDesc.java`：无关。RandomDistributionDesc.analyze（第41行）只处理随机分桶描述，与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/DistributionInfo.java`：无关。DistributionInfo是分布信息抽象基类，只有getType/getBucketNum/toSql/equals等（第44-118行），与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java`：无关。HashDistributionInfo.checkDistributionColumnType（第58行起）只校验分布列类型，与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/OlapTable.java`：无关。OlapTable中与分布相关的只有rebuildDistributionInfo（第564行）等元数据维护，与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/RandomDistributionInfo.java`：无关。RandomDistributionInfo只有构造、toDistributionDesc（第42行）与equals（第64行），与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/datasource/CatalogIf.java`：无关。CatalogIf是Catalog接口，命中的enableAutoAnalyze（第189行）与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/datasource/hive/HMSExternalTable.java`：无关。HMSExternalTable.isDistributionColumn/getDistributionColumnNames（第1020-1026行）只服务Hive外表分布元数据，与本例问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java`：无关。DistributionDescriptor.validate（第75行）只校验Nereids建表分布描述，与本例问题无关。
- 必要职责／companion 修订（没有则写无）：无
  - 不给出唯一职责组。
  - 备选：保留已有证据不足结论：inverted_index_writer.cpp的setValue显式带长度传入，NUL拒绝发生在CLucene内部；CLucene为submodule，基线源码不可见，且未复现，无法确定修改侧。
  - 依据：新增路径全部是建表分布与元数据代码，没有倒排索引写入或CLucene证据，不改变原结论。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：Agent草稿（非本人确认）：storage/recovery，问题族 `inverted_index_embedded_nul_string_load`，规则外，非跨层，autonomous。依据：98c83ab knowledge-map中未检索到inverted_index_writer、CLucene或NUL字节相关路由规则，属规则外。问题在BE存储层倒排索引写入内部，不跨FE/BE。新增路径未用于职责，沿用autonomous。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：CLucene源码不可见；未复现Stream Load；11条新增路径均因复现DDL的DISTRIBUTED BY被检索，全部无关。

## community-55729-v1

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：议基线不适用。
- 新增上下文逐路径分类及源码依据：
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/LoadStmt.java`：无关。基线不适用，本条仅作背景记录：第86行 LoadStmt 及第148行 LabelName 只处理 LOAD 语句的导入标签解析，不参与 SHOW TRANSACTION 的标签查找。
  - `fe/fe-core/src/main/java/org/apache/doris/clone/PartitionRebalancer.java`：无关。基线不适用，本条仅作背景记录：第61行 PartitionRebalancer 是副本均衡调度，第152-225行的 null 判断与事务标签无关。
  - `fe/fe-core/src/main/java/org/apache/doris/common/util/ListUtil.java`：无关。基线不适用，本条仅作背景记录：第51行 splitBySize、第72行 checkPartitionKeyListsMatch 是通用列表/分区工具，不涉及事务。
  - `fe/fe-core/src/main/java/org/apache/doris/datasource/iceberg/source/IcebergScanNode.java`：无关。基线不适用，本条仅作背景记录：第91行 IcebergScanNode 为外表扫描节点，第225-231行处理分区值，与 SHOW TRANSACTION 无关。
  - `fe/fe-core/src/main/java/org/apache/doris/journal/bdbje/BDBJournalCursor.java`：无关。基线不适用，本条仅作背景记录：第37行 BDBJournalCursor 读取 BDB 日志，第51-68行 null 处理属日志游标，与事务标签查找无关。
  - `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadManager.java`：无关。基线不适用，本条仅作背景记录：第241、932行只向 GlobalTransactionMgr 注册例行导入回调，不经过 getTransactionId 标签查询路径。
  - `fe/fe-core/src/main/java/org/apache/doris/mysql/MysqlProto.java`：无关。基线不适用，本条仅作背景记录：第40行 MysqlProto 处理 MySQL 握手与认证（第49行用户名判空），与事务查询无关。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/util/ResponsibilityChain.java`：无关。基线不适用，本条仅作背景记录：第39行 ResponsibilityChain 是 Nereids 通用链式计算工具（第58行 assertNotNull），不参与 SHOW TRANSACTION。
  - `fe/fe-core/src/main/java/org/apache/doris/persist/gson/RuntimeTypeAdapterFactory.java`：无关。基线不适用，本条仅作背景记录：第181行 RuntimeTypeAdapterFactory 是 Gson 多态序列化适配器，第234行 label 指类型标签而非事务标签。
  - `fe/fe-core/src/main/java/org/apache/doris/qe/JournalObservable.java`：无关。基线不适用，本条仅作背景记录：第27行 JournalObservable 的 waitOn（第53行）等待日志回放版本，与事务标签查找无关。
  - `fe/fe-core/src/main/java/org/apache/doris/qe/cache/CacheAnalyzer.java`：无关。基线不适用，本条仅作背景记录：第84行 CacheAnalyzer 负责 SQL 结果缓存分析，第171、265行的 null 处理属缓存表，不涉及事务。
  - `fe/fe-core/src/test/java/org/apache/doris/common/GenericPoolTest.java`：无关。基线不适用，本条仅作背景记录：第78行 GenericPoolTest 测试 Thrift 连接池（第287、322行 @Test），与 SHOW TRANSACTION 无关。
- 必要职责／companion 修订（没有则写无）：无。基线不适用，不给职责组。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：无（暂定 auth/transaction，仅作背景），问题族、规则覆盖、跨层、assistance 均不填。依据：基线不适用，本例不计入可评分覆盖；仅保留 provisional domain auth/transaction 作背景，其余字段置 null。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：结论来自对基线源码的静态阅读，未运行 Doris；Cloud 路径中 getLabelState 若抛出非 UserException 的运行时异常是否可能产生 NPE 未经运行确认。未查看预测排名、报告或上游修复补丁。新增 12 条路径均与问题无关，只作背景记录。

## community-66024-v1

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：支持。
- 新增上下文逐路径分类及源码依据：
  - `fe/fe-core/src/main/java/org/apache/doris/cloud/CacheHotspotManager.java`：无关。CacheHotspotManager 是云模式热点与 warm up 守护进程（行 86 类定义、行 305 getClusterTopNHotPartitions），不处理 /api/meta 数据库列表或权限过滤。
  - `samples/doris-demo/doris-source-demo/src/main/java/org/apache/doris/sdk/DorisReaderExample.java`：无关。DorisReaderExample.getQueryPlan（行 87-92）是示例客户端调用 /api/{db}/{table}/_query_plan，不属于 FE 端点实现。
- 必要职责／companion 修订（没有则写无）：无。已有精确职责批准保持不变，不重签。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：auth/transaction，问题族 `http_meta_database_privilege_filter`，规则外，非跨层，assistance 未定。依据：沿用先前建议：98c83ab knowledge-map 中检索不到把 MetaInfoAction 或 /api/meta 权限过滤路由到职责文件的规则，故为规则外；职责仅在 FE HTTP 端点与回归测试，非跨层。assistance 旧契约为 unavailable，现有材料无法判断首轮是否自主得到 MetaInfoAction，评分器不接受 unknown，故写 null 待人工补证。
- 本人确认的规范化 payload SHA256：已有批准 `a55ecc593fd25541237b681c51bed00270d9fcf53bdb5233a16e0c996bc6de81` 不能替新增字段签字；并入新增上下文后的 payload 待规范化重算。
- 限制及仍缺证据：覆盖未获批；assistance 证据不足；未运行。
  - assistance 无法判断（旧契约 unavailable），评分器不接受 unknown，覆盖即使批准也不能消费。

## historical-auth-61631-v1

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：支持。
- 新增上下文逐路径分类及源码依据：
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/UserIdentity.java`：只读上下文。UserIdentity（49 行）只提供 getQualifiedUser（108 行）等身份值，被 Ranger 请求构造引用，不参与 CTE 检查分派。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/authorizer/ranger/doris/RangerDorisAccessController.java`：相关上下文。checkColsPriv（218-236 行）在无表级权限时逐列调用 checkColPrivInternal（238-243 行）并抛 AuthorizationException，说明 Ranger 授权实现本身会拒绝，只要被调用；属必须核对的授权实现，不是修改点。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/authorizer/ranger/doris/RangerDorisPlugin.java`：只读上下文。RangerDorisPlugin（23-30 行）只是 RangerBasePlugin 的构造包装，被 checkPrivilegeByPlugin（88-97 行）调用，不承担职责。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/authorizer/ranger/doris/RangerDorisResource.java`：只读上下文。RangerDorisResource（22-27 行起）只定义 catalog/database/table/column 资源键，供 checkColPrivInternal 构造请求，与绕过无关。
  - `fe/fe-core/src/main/java/org/apache/doris/cluster/ClusterNamespace.java`：只读上下文。getNameFromFullName（35 行）只在 RangerDorisAccessController 179/240 行规范化库名，处于授权调用链但不影响是否被调用。
  - `fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/AccessControllerManager.java`：相关上下文。checkColumnsPriv（241-262 行）在 isSkipAuth 之外按 getAccessControllerOrDefault（117 行）分派到 checkColsPriv，是 UserAuthentication 到 Ranger 的必经授权分派，需核对但基线行为正确。
  - `fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/PrivBitSet.java`：只读上下文。PrivBitSet（36-54 行）只是权限位集合，被 checkPrivilege（110-120 行）用于去重，不涉及 CTE 检查路径。
  - `fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/RangerDorisAccessControllerFactory.java`：只读上下文。factoryIdentifier 返回 "ranger-doris"（26-27 行），createAccessController（31-32 行）创建控制器，只说明 access_controller_type=ranger-doris 如何装载，不承担职责。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/CTEContext.java`：只读上下文。CTEContext（37-99 行）只在分析期登记 CTE 名称与 analyzedPlan，无权限逻辑，改写期的检查分派不经过它。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/jobs/executor/Rewriter.java`：相关上下文。495 行在 CTE 子树 job 列表中安装 CheckPrivileges，887-889 行由 RewriteCteChildren 对 outer/producer 分别执行该列表，是绕过发生的调度依据；需核对，不一定修改。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/processor/pre/PullUpSubqueryAliasToCTE.java`：无关。visitLogicalSubQueryAlias（62-72 行）只在子查询带 Leading hint 时上提为 CTE（findLeadingHintIgnoreSortAndLimit），复现 SQL 无此 hint，与本问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/AnalyzeCTE.java`：只读上下文。build（54-86 行）与 analyzeCte（91-117 行）在分析期生成 LogicalCTEProducer 和 LogicalCTEAnchor，形成被改写的计划形状，但不做权限检查。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/UserAuthentication.java`：相关上下文。checkPermission（39-69 行）在列集合非空时调用 accessManager.checkColumnsPriv（67 行），是 CheckPrivileges.checkColumnPrivileges 的唯一授权入口，需核对但基线逻辑正确。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/ExpressionRewrite.java`：无关。LogicalCteConsumerRewrite（450-470 行）只改写 consumer 与 producer 的 slot 映射，与权限检查无关。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/CheckPrivileges.java`：需修订职责组。rewriteRoot 57 行在 isPrivChecked 为真时直接返回、62 行置位，而 RewriteCteChildren 先改写只含 consumer 的 outer，visitLogicalRelation（83-89 行）对非 LogicalCatalogRelation 的 consumer 不检查，因此 producer 中的 restricted_table 从未被检查；应作为职责文件。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/ColumnPruning.java`：相关上下文。CheckPrivileges 继承的 visitLogicalCTEProducer（286-288 行）、visitLogicalCTEConsumer（291-293 行）和 pruneChildren（470-511 行）决定访问分派与 requiredSlotsIds，必须核对继承行为，但不是首选修改点。
- 必要职责／companion 修订（没有则写无）：
  - 组1 required：`fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/CheckPrivileges.java`
    companion：`fe/fe-core/src/main/java/org/apache/doris/nereids/jobs/executor/Rewriter.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/RewriteCteChildren.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/ColumnPruning.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/UserAuthentication.java`、`fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/AccessControllerManager.java`、`fe/fe-core/src/main/java/org/apache/doris/catalog/authorizer/ranger/doris/RangerDorisAccessController.java`
    只读：`fe/fe-core/src/main/java/org/apache/doris/nereids/StatementContext.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/CascadesContext.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/CTEInline.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/AnalyzeCTE.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/CTEContext.java`、`fe/fe-core/src/main/java/org/apache/doris/analysis/UserIdentity.java`、`fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/PrivBitSet.java`、`fe/fe-core/src/main/java/org/apache/doris/catalog/authorizer/ranger/doris/RangerDorisResource.java`、`fe/fe-core/src/main/java/org/apache/doris/catalog/authorizer/ranger/doris/RangerDorisPlugin.java`、`fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/RangerDorisAccessControllerFactory.java`、`fe/fe-core/src/main/java/org/apache/doris/cluster/ClusterNamespace.java`
  - 备选：首选修改点是 CheckPrivileges.rewriteRoot（57-62 行）的“每语句只检查一次”标志：它在 consumer 侧子树检查后置位，导致随后 producer 子树的检查被跳过。条件化备选：若修复改为由 CTE 分派层保证 producer 也被检查（例如在 RewriteCteChildren.visitLogicalCTEAnchor/visitLogicalCTEProducer 或在 CheckPrivileges 中覆写 visitLogicalCTEConsumer 下钻 producer），则 RewriteCteChildren.java（不在本次 16 条路径内）可能进入 required_files；把 privChecked 标志按 CTE 子树区分则可能涉及 StatementContext.java。这些备选仅为静态推断，未被源码之外的证据确认。授权实现层（UserAuthentication/AccessControllerManager/RangerDorisAccessController）在基线上按列正确拒绝，不应作为修改点。
  - 依据：基线 e909629：Rewriter.java 495 行在 CTE_CHILDREN_REWRITE_JOBS_BEFORE_SUB_PATH_PUSH_DOWN 中安装 CheckPrivileges，887-889 行由 RewriteCteChildren 对 CTE 子树执行这些 job。复现 SQL 中 base 被 b1、b2 引用两次；SessionVariable 2307/2310 行 inlineCTEReferencedThreshold=1、enableCTEMaterialize=true，CTEInline 81-84 行在 consumers.size()>1 时不内联，于是保留 CTEAnchor/Producer/Consumer。RewriteCteChildren.visitLogicalCTEAnchor（81-116 行）先在新子树上下文中改写 outer（child(1)，只含 LogicalCTEConsumer），再于 114 行改写 producer；CascadesContext.newSubtreeContext（216-219 行）共享同一个 StatementContext。CheckPrivileges.rewriteRoot 57 行检查 isPrivChecked、62 行置位：outer 子树中 restricted_table 只以 LogicalCTEConsumer 出现，而 CheckPrivileges.visitLogicalRelation（83-89 行）只对 LogicalCatalogRelation 检查，consumer 不触发检查；随后 producer 子树（真正扫描 restricted_table）进入 rewriteRoot 时 57 行直接返回，列权限从未检查。直接 SELECT 不经 CTE，CheckPrivileges 正常调用 checkColumnPrivileges（113-126 行）→ UserAuthentication.checkPermission（39-69 行，67 行 checkColumnsPriv）→ AccessControllerManager.checkColumnsPriv（241-262 行）→ RangerDorisAccessController.checkColsPriv（218-236 行逐列抛 AuthorizationException），所以被拒绝，与 issue 现象一致。ColumnPruning 是父类：visitLogicalCTEProducer（286-288 行 skipPruneThis）、visitLogicalCTEConsumer（291-293 行）和 pruneChildren（470-511 行）决定 CheckPrivileges 的分派与 requiredSlotsIds，需核对但不需修改。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：Agent草稿（非本人确认）：FE analysis/rewrite，问题族 `cte_rewrite_privilege_check_skipped`，规则外，非跨层，assisted。依据：领域按源码判为 FE analysis/rewrite，而非预期的 auth/transaction：缺陷位于 Nereids 改写期 CheckPrivileges 与 CTE 子树分派，授权实现层在被调用时会正确拒绝；若评审更看重问题表象（权限绕过），可改记为 auth/transaction。控制面 98c83ab 的 router.yaml route_auth_privilege 只把 mysql/privilege/** 作为路径，localization-rules.yaml auth_privilege 的 production_roots 只有 mysql/privilege/、analysis/、catalog/，investigation-semantics.yaml privilege_change 只针对 grant/revoke，均不覆盖 nereids/rules/rewrite/，故无专用路径规则。必需修改只在 FE 改写层一处，授权层只是 companion，所以 cross_layer 记为 false。CheckPrivileges、Rewriter、ColumnPruning、UserAuthentication、AccessControllerManager、RangerDorisAccessController 均为冻结预测后人工补查，职责依赖它们，所以 assistance=assisted。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：这是静态源码推断，没有运行 Doris，也没有部署 Ranger，不证明运行期确实绕过；列权限跳过的结论依赖 inlineCTEReferencedThreshold=1、enableCTEMaterialize=true 这两个默认值，以及 RewriteCteChildren 先 outer 后 producer 的顺序。RewriteCteChildren.java、StatementContext.java、CascadesContext.java、CTEInline.java、SessionVariable.java 是在基线 e909629 上用 git show 补读的，不在本次 16 条路径内。DefaultPlanRewriter 对 LogicalCTEConsumer 的默认访问实现没有逐行核对。未查看任何预测、报告或上游修复补丁。本草稿不是人工批准。
  -源码职责落在 Nereids 改写规则，按源码领域为 FE analysis/rewrite，不是预期的 auth/transaction；若按缺陷后果归类可改记 auth/transaction。

## historical-auth-67345-v1

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：支持。
- 新增上下文逐路径分类及源码依据：
  - `fe/fe-common/src/main/java/org/apache/doris/common/PatternMatcher.java`：只读上下文。match（50 行）只被 ShowDictionariesCommand.doRun 81 行用于 LIKE 名称过滤，处于调用链但与授权无关。
  - `fe/fe-connector/fe-connector-hms/src/main/java/org/apache/hadoop/hive/metastore/HiveMetaStoreClient.java`：无关。HiveMetaStoreClient（307 行）是 HMS 连接客户端，全文没有任何 dictionary 引用，与内部字典的授权无关。
  - `fe/fe-core/src/main/java/org/apache/doris/dictionary/Dictionary.java`：只读上下文。Dictionary extends Table（59 行），getSourceQualifiedName（183 行）和 getDicColumns（170 行）是两个命令输出的泄露内容，但自身不做授权。
  - `fe/fe-core/src/main/java/org/apache/doris/dictionary/DictionaryManager.java`：相关上下文。getDictionaries（319-327 行）与 getDictionary（334-345 行）不做授权；createDictionary（164-180 行）只检查同名字典，不检查同名表。需核对：拒绝同名的修复可能落在这里，但不能确认它必须修改。
  - `fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/Auth.java`：相关上下文。Auth.checkTblPriv（395 行）是默认控制器按 ctl/db/tbl 判定的入口，没有字典对象类型；这解释了为什么表上的授权会匹配同名字典，需核对但不应修改。
  - `fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/Role.java`：只读上下文。Role.checkTblPriv（418-431 行）按 global/catalog/db/tbl 层级匹配，并在 SHOW 时接受任一列权限，没有字典命名空间；它只是 Auth 的下层实现，属于只读上下文。
  - `fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/RoleManager.java`：无关。RoleManager 只负责角色的增删合并（getRole 72 行、addOrMergeRole 76 行、dropRole 91 行），全文没有 dictionary 引用，不在本问题调用链上。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java`：只读上下文。visitShowDictionaries（9753-9768 行）与 visitDescribeDictionary（9801-9816 行）只解析名称并构造命令，不承担授权职责。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ExplainDictionaryCommand.java`：需修订职责组。doRun（65-82 行）直接调用 getDictionary 并输出字典列定义，没有任何 AccessManager 检查，应进入职责组。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowCommand.java`：相关上下文。run（54-63 行）直接调用 doRun 并发送结果集，没有统一授权钩子；它是排除“上游另有授权”时必须核对的父类。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowDictionariesCommand.java`：需修订职责组。doRun（71-103 行）列出当前库全部字典及源表，只做名称过滤（81 行），没有逐字典授权过滤，应进入职责组。
  - `fe/fe-core/src/main/java/org/apache/doris/qe/ConnectContext.java`：只读上下文。getDatabase（973 行）为两个命令提供默认库，getCurrentUserIdentity（724 行）提供授权身份，自身不承担检查。
  - `fe/fe-core/src/main/java/org/apache/doris/qe/StmtExecutor.java`：相关上下文。executeByNereids 在 867-868 行只调用 verifyCommandSupported 和 run，没有统一授权；这是确认授权必须由命令自身完成的上游证据。
- 必要职责／companion 修订（没有则写无）：
  - 组1 required：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowDictionariesCommand.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ExplainDictionaryCommand.java`
    companion：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowCommand.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/Command.java`、`fe/fe-core/src/main/java/org/apache/doris/qe/StmtExecutor.java`、`fe/fe-core/src/main/java/org/apache/doris/dictionary/DictionaryManager.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateDictionaryCommand.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/DropDictionaryCommand.java`、`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateDictionaryInfo.java`、`fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/Auth.java`
    只读：`fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java`、`fe/fe-core/src/main/java/org/apache/doris/dictionary/Dictionary.java`、`fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/Role.java`、`fe/fe-core/src/main/java/org/apache/doris/common/PatternMatcher.java`、`fe/fe-core/src/main/java/org/apache/doris/qe/ConnectContext.java`
  - 备选：两个命令的覆盖不同：ShowDictionariesCommand.doRun 枚举当前库全部字典，需要按字典逐项过滤；ExplainDictionaryCommand.doRun 只针对单个指定字典，需要一次拒绝。条件化补充：基线中字典权限沿用表命名空间（CreateDictionaryCommand.checkAuth 与 DropDictionaryCommand.run 都对 dictName 调用 checkTblPriv），Role.checkTblPriv 无法区分同名的表和字典，因此只在两个命令里补 checkTblPriv 时，表 foo 上的 SELECT 仍会对字典 foo 生效，issue 中的同名场景没有修复。若修复选择“拒绝同名”，DictionaryManager.createDictionary（164-180 行，只检查已有字典）或 CreateDictionaryInfo.validateAndSet（120 行起）可能需要修改，建表一侧（未核对）也可能需要反向检查。源码只能确定两个命令缺少检查；要不要同时拒绝同名、改在哪一层，证据不足。
  - 依据：基线 4a9956e：LogicalPlanBuilder.visitShowDictionaries（9753-9768 行）与 visitDescribeDictionary（9801-9816 行）只构造命令，不做授权。StmtExecutor.executeByNereids 在 867-868 行只调用 verifyCommandSupported 和 run，Command.verifyCommandSupported（125-129 行）只做云模式检查，所以上游没有统一授权。ShowCommand.run（54-63 行）直接调用 doRun 并发送结果，也不做授权。ShowDictionariesCommand.doRun（71-103 行）从 DictionaryManager.getDictionaries(ctx.getDatabase())（319-327 行）取当前库全部字典，只做 PatternMatcher 名称过滤（81 行），然后输出名称与源表（93-94 行）。ExplainDictionaryCommand.doRun（65-82 行）用 getDictionary（334-345 行）取字典并输出列定义。这两条链上都没有 AccessManager 调用。同包的 CreateDictionaryCommand（98-107 行）与 DropDictionaryCommand（70-71 行）已对字典名执行 checkTblPriv，这说明两个读命令遗漏了检查，也说明字典与表共用同一权限命名空间。DictionaryManager 的 getter 不做授权是本层事实，按约定授权放在命令层，manager 是必须核对的 companion，不一定要修改。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：Agent草稿（非本人确认）：auth/transaction，问题族 `dictionary_command_missing_privilege_check`，规则外，非跨层，assisted。依据：按源码确认领域为 auth/transaction：缺陷是 SHOW/EXPLAIN DICTIONARY 命令缺少对象授权，并且字典与表共用权限命名空间。控制面 98c83ab 的 router.yaml route_auth_privilege 只匹配 mysql/privilege/**，localization-rules.yaml auth_privilege 的 production_roots 为 mysql/privilege/、analysis/、catalog/，都不覆盖 nereids/trees/plans/commands/ 或 dictionary/，故无专用路径规则。必需修改限于 FE 命令层两个文件，所以 cross_layer=false；若评审要求同时在 DictionaryManager 拒绝同名，则会跨到 manager 层。ShowDictionariesCommand、ExplainDictionaryCommand、ShowCommand、StmtExecutor、DictionaryManager、LogicalPlanBuilder 均为冻结预测后人工补查，职责依赖它们，所以 assistance=assisted；本次材料不足以区分哪些入口或 typed receiver 由自主检索发现。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：这是静态源码推断，没有运行 Doris。只能确认 visitor、StmtExecutor、ShowCommand、两个 doRun 和 DictionaryManager getter 这一层都没有授权调用，不能证明不存在其他运行期拦截（例如代理转发路径），也没有核对 FORWARD_NO_SYNC 转发到 master 后的执行路径。拒绝同名与独立授权哪一种是期望修复，源码无法判定；建表一侧对同名字典的检查也没有核对。Command.java、CreateDictionaryCommand.java、DropDictionaryCommand.java、CreateDictionaryInfo.java、PrivPredicate.java 是在基线 4a9956e 上用 git show 补读的，不在本次 13 条路径内。未查看任何预测、报告或上游修复补丁。
  - 字典与表共用权限命名空间（Create/DropDictionaryCommand 用 checkTblPriv），同名表权限仍会作用于字典；修法放在命令、DictionaryManager 还是 CreateDictionaryInfo，源码不能裁定，这一子问题证据不足。

## historical-storage-68715-v1

- 本人姓名：gaotianpeng
- 是否参与此例定位：否
- 是否参与规则修改：否
- 形成结论前是否看过预测排名：否
- 结论（支持精确payload／驳回／证据不足／基线不适用）：证据不足。
- 新增上下文逐路径分类及源码依据：
  - `be/benchmark/binary_cast_benchmark.hpp`：无关。old_binary_cast（第30行）与 BM_BinaryCast_UI64_to_DateTimeV2（第93行）只是整数/日期位转换基准，不涉及索引键编码。
  - `be/src/core/data_type/convert_field_to_type.cpp`：只读上下文。dispatch（第53行，TYPE_FLOAT/TYPE_DOUBLE 分支第100-104行）只按类型分派 Field，可能参与把查询常量转成 DOUBLE Field，但不决定 -0.0 与 +0.0 的索引排序。
  - `be/src/exprs/function/cast/cast_to_basic_number_common.h`：只读上下文。CastToFloat::from_string（第302-305行）负责复现中 CAST('-0.0' AS DOUBLE) 产生负零，属于数据准备链路；负零本身是正确结果，不是缺陷所在。
  - `be/src/exprs/function/cast/cast_to_date.h`：无关。CastToImpl（第49行）是字符串到日期类类型转换，与浮点索引比较无关。
  - `be/src/exprs/function/cast/cast_to_date_or_datetime_impl.hpp`：无关。CastToDateOrDatetime（第88行）处理日期解析与零日期（第410行起），与本问题无关。
  - `be/src/exprs/function/cast/cast_to_datetimev2_impl.hpp`：无关。CastToDatetimeV2::from_integer/from_float（第93、110行）转换到 DATETIMEV2，与浮点索引键编码无关。
  - `be/src/exprs/function/cast/cast_to_datev2_impl.hpp`：无关。CastToDateV2::from_float（第65-79行）转换到 DATEV2，与本问题无关。
  - `be/src/exprs/function/cast/cast_to_float.h`：无关。CastToImpl（第29-33行）要求源类型为数值，复现走的是字符串到 DOUBLE，不经此路径，也不影响索引比较。
  - `be/src/exprs/function/cast/cast_to_int.h`：无关。CastToImpl（第53行）与 CastToInt::from_float（第87行）是转整数，与本问题无关。
  - `be/src/exprs/function/cast/function_cast_float.cpp`：只读上下文。create_float_wrapper（第24、57行）只为目标浮点类型选择转换实现，位于数据准备链路，不承担索引语义。
  - `be/src/storage/index/inverted/inverted_index_reader.cpp`：需修订职责组。BkdIndexReader::construct_bkd_query_value（第669-690行）对 EQUAL/LESS/GREATER 查询只用 encode_bkd_field_ascending 编码单个查询值作为闭区间端点，try_query（第810行）同样只编码一个值；查询 0 时只命中 +0.0 编码，与普通比较 -0.0 == 0.0 不一致，应进入职责组（查询侧备选）。
  - `be/src/storage/index/inverted/inverted_index_writer.cpp`：相关上下文。InvertedIndexColumnWriter::add_value（第567-579行）用 _value_key_coder->full_encode_ascending 原样编码列值写入 BKD，-0.0 以独立键入库；它是必须核对的写入侧 companion，但单独修改写入侧既不能覆盖已有段也不能处理负零查询常量。
  - `be/src/storage/key_coder.cpp`：只读上下文。KeyCoderResolver 构造（第89-90行 add_mapping FLOAT/DOUBLE）与 get_key_coder 只注册和查找编码器，不含编码逻辑。
  - `be/src/storage/key_coder.h`：需修订职责组。KeyCoderTraitsForFloat::full_encode_ascending（第372-382行）注释写明 -0.0 < 0.0，float_to_int_bits（第408-419行）只归一化 NaN、保留负零符号位，sortable_float_bits（第422行）使两者编码不同；这是根因所在的编码定义，应进入职责组（编码器侧备选）。
  - `be/test/exprs/function/cast/cast_to_decimal128_from_double.cpp`：无关。test_to_decimal128_from_double（第21-40行）测试 DOUBLE 到 Decimal128 转换，与索引无关。
  - `fe/fe-catalog/src/main/java/org/apache/doris/analysis/LiteralExpr.java`：无关。LiteralExpr.compareLiteral（第50行）是旧分析器分区裁剪用比较，不在 Nereids 浮点索引谓词路径上。
  - `fe/fe-catalog/src/main/java/org/apache/doris/analysis/StringLiteral.java`：无关。旧分析器 StringLiteral 构造（第40行）与本问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/DistributionDesc.java`：无关。DistributionDesc（第31-48行）只描述分桶数，与浮点比较无关。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/HashDistributionDesc.java`：无关。HashDistributionDesc 的 analyze 校验（第55-58行）是建表分桶检查，与本问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/analysis/RandomDistributionDesc.java`：无关。RandomDistributionDesc.analyze（第40-42行）是随机分桶校验，与本问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java`：无关。HashDistributionInfo 构造（第44-49行）保存分桶列元数据，与本问题无关。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DoubleLiteral.java`：只读上下文。DoubleLiteral(double)（第58行）与 toSql（第132行）承载并显示常量值，属于显示/常量表示，不决定 BE 索引排序。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java`：只读上下文。FractionalLiteral.uncheckedCastTo（第43行起）是 FE 常量折叠转换，处于查询常量准备链路，不影响 BE BKD 编码。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java`：只读上下文。Literal.of（第85行）按 Java 类型构造字面量，只是常量构造入口，不承担职责。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/StringLikeLiteral.java`：只读上下文。StringLikeLiteral.uncheckedCastTo（第127行，第231行 Double.parseDouble）折叠 CAST('-0.0' AS DOUBLE) 并保留负零，这是正确的准备步骤，不是缺陷。
  - `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/StringLiteral.java`：只读上下文。StringLiteral 构造（第33-34行）只是字符串常量，经 StringLikeLiteral 折叠，自身不承担职责。
- 必要职责／companion 修订（没有则写无）：
  - 组1 required：`be/src/storage/index/inverted/inverted_index_reader.cpp`
    companion：`be/src/storage/key_coder.h`、`be/src/storage/index/inverted/inverted_index_writer.cpp`、`be/src/storage/index/bkd_field_encoding.cpp`
    只读：`be/src/storage/key_coder.cpp`
  - 组2 required：`be/src/storage/key_coder.h`
    companion：`be/src/storage/index/inverted/inverted_index_reader.cpp`、`be/src/storage/index/inverted/inverted_index_writer.cpp`、`be/src/storage/key_coder.cpp`、`be/src/storage/index/indexed_column_writer.cpp`、`be/src/storage/index/indexed_column_reader.cpp`、`be/src/storage/index/snii/snii_bkd_index_writer.cpp`、`be/src/storage/key/row_key_encoder.cpp`、`be/src/storage/row_cursor.cpp`
    只读：`be/src/storage/index/bkd_field_encoding.cpp`
  - 备选：两组为条件化备选，不能同时成立为唯一答案。查询侧组：在 construct_bkd_query_value/try_query（或共享的 bkd_field_encoding.cpp 的 encode_bkd_field_ascending，第24行起，不在本例路径列表中）把零值查询扩成 [-0.0,+0.0] 编码区间；因负零与正零在可排序编码中相邻，这能同时覆盖已写入的旧段，写入侧只作 companion。编码器侧组：在 KeyCoderTraitsForFloat::float_to_int_bits 把 -0.0 归一为 +0.0，写入与查询自动一致，但 get_key_coder 还被 indexed_column_writer.cpp 第78行、indexed_column_reader.cpp 第74行等使用，会改变已持久化键的字节含义，需核对兼容性。写入侧单独修改不足以修复（旧段与负零查询常量仍不一致），因此写入侧在两组中都是 companion 而非必须修改。源码不足以判定实际修复选了哪一侧，故不给唯一职责组。 补充：基线中 full_encode_ascending 还被 SNII 原生 BKD 写入 snii_bkd_index_writer.cpp 第96行、行键编码 row_key_encoder.cpp 第131行、row_cursor.cpp 第130-138行使用，编码器侧修改的影响面因此覆盖短键/行键与 SNII 索引，兼容风险更大；查询侧方案需同步覆盖 SNII 原生读取器（它也经 bkd_field_encoding.h 的 encode_bkd_field_ascending 编码查询值）。
  - 依据：输入指出索引开启时 v=0 与 v>=0 漏掉负零行、v<0 与 v!=0 多出负零行，说明索引排序把 -0.0 视为严格小于 +0.0。key_coder.h 第373行注释与 float_to_int_bits（第408-419行）证实编码保留负零符号位；inverted_index_writer.cpp add_value 第578行与 inverted_index_reader.cpp construct_bkd_query_value 第669-686行两侧都用同一 get_key_coder(_type)，因此两侧本身一致，缺陷是编码排序语义与普通浮点比较语义不同，而不是写读两侧编码器不匹配。这是源码职责推断，未经运行确认。
- 领域／问题族／规则覆盖／跨层／自主或辅助及依据：storage/recovery，问题族 `float_signed_zero_index_ordering_mismatch`，规则外，非跨层，assisted。依据：职责文件 key_coder.h 与 inverted_index_reader.cpp 均为 analyst_added_after_prediction=true 的冻结预测后人工补查路径，冻结预测的自主路径集中在 CAST、FE 字面量与分桶文件，未自主找到职责，原失败不改写，故为 assisted。在 98c83ab 的 knowledge-map/ 中检索 key_coder、inverted_index_reader/writer、bkd、negative_zero 等无命中，未见把本问题族路由到职责文件的专用规则。职责只在 BE 存储索引层，FE 与 CAST 只是准备链路，不跨层。
- 本人确认的规范化 payload SHA256：待生成
- 限制及仍缺证据：这是 Agent 源码草稿，不是任何人的批准，也未运行 Doris 确认。未查看基线之后的上游修复，无法判定修复落在查询侧、编码器侧还是 bkd_field_encoding.cpp。未核对 SNII 原生 BKD 读取器与 InvertedIndexQueryCache 键是否需要同步。NaN 与负零的其他比较路径（如 zone map、短键索引）不在本次范围。 未逐一核对 row_key_encoder.cpp、row_cursor.cpp 与 SNII 读取器在负零上的行为。（Agent 未运行 Doris，未看预测排名、报告或修复补丁。）
  - 查询侧与编码侧两组都与源码相符。编码侧共用 full_encode_ascending，会改变 short key、row key 和 SNII 索引已落盘的字节含义；查询侧还须覆盖 SNII-native reader。不为召回选组。
