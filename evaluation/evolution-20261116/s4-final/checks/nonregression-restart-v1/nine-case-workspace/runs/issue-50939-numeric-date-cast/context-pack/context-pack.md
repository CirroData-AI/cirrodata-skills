# Doris Agent Context Pack

- Context pack version: `2026-11-09-v1.32-navigation-ranking-separation`
- Task type: `wrong_result_bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 49573/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-evolution-s4-20261116/nonregression-restart-v1/nine-case-workspace/runs/issue-50939-numeric-date-cast/context-pack/snippets`

## Task

On branch-3.1, casting the fractional numeric value 1.01 to DATE incorrectly returns 2000-01-01. Invalid fractional numeric DATE input should return NULL while valid YYYYMMDD numeric casts remain supported.
SELECT CAST(1.01 AS DATE);
2000-01-01
NULL

## Agent instructions

1. A patch may be proposed, but keep it minimal and validate with the selected tests before PR check.
2. Create or locate a minimal SQL reproduction before selecting a patch location.
3. Compare results with Nereids enabled and disabled.
4. Compare EXPLAIN plans and identify whether the wrong result is caused by FE planning or BE execution.
5. Do not modify optimizer rules until the wrong plan shape is confirmed.
6. Add a SQL regression case under regression-test/suites/ that fails before the fix and passes after it.

## Context budget

- Measurement: `serialized_context_files_json_entries`
- Included files: `11`
- Dropped files: `0`
- Snippet-trimmed files: `0`
- Direct-evidence filter active: `False`; weak context trimmed: `0`

## Evidence gaps

- `changed_files` status=`missing`
  - No changed files were provided. Planning will be conservative.
- `route_or_pr_check` status=`missing`
  - No route/pr-check JSON was provided.
- `selected_tests` status=`missing`
  - No dynamic selected-tests plan was provided.
- `test_execution` status=`missing`
  - No test-execution-report.json was provided.
- `explain_nereids_on` status=`missing`
  - EXPLAIN with Nereids enabled is required.
- `explain_nereids_off` status=`missing`
  - Result/plan comparison with Nereids disabled is required.

## Test-to-production expansion

### Extracted SQL hints / suite signals
- `test_cast_date_decimal`
- `test_cast_to_datetime`
- `test_cast_array_function`
- `test_cast_array_functions_by_literal`
- `test_cast_function`
- `test_cast_string_to_array`

### Active semantic profiles
- `sql_correctness` weight=`high`
- `optimizer_planning` weight=`medium`
- `execution_engine` weight=`low`
- `performance` weight=`low`
- `scalar_function_semantics` weight=`medium`
- `typed_date_conversion` weight=`high`

### Recommended reading order
1. `be/src/vec/functions/function_cast.h`
   - Direct match from SQL/CBO hint; inspect rule semantics before patching.
2. `be/src/vec/functions/function_cast.cpp`
   - Direct match from SQL/CBO hint; inspect rule semantics before patching.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/DatetimeFunctionBinder.java`
   - Likely production code inferred from selected tests and path semantics.
4. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SimplifyDecimalV3Comparison.java`
   - Likely production code inferred from selected tests and path semantics.
5. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/DateFunctionRewrite.java`
   - Likely production code inferred from selected tests and path semantics.
6. `be/src/vec/aggregate_functions/aggregate_function_group_array_intersect.h`
   - Supporting implementation surface; read after direct rule candidates.

### Production candidate layers
#### direct_hint_match
- `be/src/vec/functions/function_cast.h` score=`158.0`
  - production expansion path terms: cast, function, functions | production expansion symbol terms: cast, date, decimal, function | matched production symbols: DateLUTImpl, ColumnDecimal, extract_to_decimal_scale, TimeCast, static_cast_set, constexpr | typed numeric/decimal-to-date conversion maps to the vectorized CAST implementation
- `be/src/vec/functions/function_cast.cpp` score=`143.0`
  - production expansion path terms: cast, function, functions | production expansion symbol terms: cast, function | matched production symbols: register_function_cast | typed numeric/decimal-to-date conversion maps to the vectorized CAST implementation

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/DatetimeFunctionBinder.java` score=`117.0`
  - production expansion path terms: datetime, function | production expansion symbol terms: array, date, datetime, function | matched production symbols: DatetimeFunctionBinder, isDatetimeFunction, isDatetimeArithmeticFunction, bind, processDateAdd, processDateSub | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SimplifyDecimalV3Comparison.java` score=`103.5`
  - production expansion path terms: decimal | production expansion symbol terms: cast, decimal, literal | matched production symbols: SimplifyDecimalV3Comparison, doProcess | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/DateFunctionRewrite.java` score=`102.0`
  - production expansion path terms: date, function | production expansion symbol terms: date, function | matched production symbols: DateFunctionRewrite | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/rollup/ContainDistinctFunctionRollupHandler.java` score=`96.5`
  - production expansion path terms: function | production expansion symbol terms: function | matched production symbols: ContainDistinctFunctionRollupHandler, canRollup, doRollup | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SupportJavaDateFormatter.java` score=`96.0`
  - production expansion path terms: date | production expansion symbol terms: date, function | matched production symbols: SupportJavaDateFormatter, rewriteDateFormat, translateJavaFormatter | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/AggScalarSubQueryToWindowFunction.java` score=`96.0`
  - production expansion path terms: function | production expansion symbol terms: function, literal | matched production symbols: AggScalarSubQueryToWindowFunction, createWindowFunction, visitLiteral | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/CountLiteralRewrite.java` score=`96.0`
  - production expansion path terms: literal | production expansion symbol terms: function, literal | matched production symbols: CountLiteralRewrite, rewriteCountLiteral, isCountLiteral | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/MergePercentileToArray.java` score=`96.0`
  - production expansion path terms: array | production expansion symbol terms: array, function | matched production symbols: MergePercentileToArray, getPercentileArrays, collectFuncMap | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SumLiteralRewrite.java` score=`96.0`
  - production expansion path terms: literal | production expansion symbol terms: function, literal | matched production symbols: SumLiteralRewrite, removeOneSumLiteral, rewriteSumLiteral, constructSum, constructCount | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ArithmeticFunctionBinder.java` score=`88.5`
  - production expansion path terms: function | production expansion symbol terms: function | matched production symbols: ArithmeticFunctionBinder, isBinaryArithmetic, bindBinaryArithmetic | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/VariableToLiteral.java` score=`88.5`
  - production expansion path terms: literal | production expansion symbol terms: literal | matched production symbols: VariableToLiteral | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/WindowFunctionChecker.java` score=`88.5`
  - production expansion path terms: function | production expansion symbol terms: function | matched production symbols: WindowFunctionChecker, checkWindowFunction, checkAndCompleteWindowFrame | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/analysis/DateLiteral.java` score=`70.0`
  - production expansion path terms: date, literal | production expansion symbol terms: cast, date, datetime, literal | matched production symbols: DateLiteral, DateLiteralType, createMinValue, copy, compareLiteral, isDateType | semantic supporting candidate
- `be/src/vec/aggregate_functions/aggregate_function_group_array_intersect.h` score=`66.5`
  - production expansion path terms: array, function, functions | production expansion symbol terms: array, date, function | matched production symbols: NullableNumericOrDateSet, AggregateFunctionGroupArrayIntersectData, value, AggregateFunctionGroupArrayIntersect, AggregateFunctionGroupArrayIntersectGenericData, AggregateFunctionGroupArrayIntersectGeneric | BE aggregate function surface inferred from aggregate semantics
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java` score=`65.5`
  - production expansion symbol terms: array, cast, date, function, literal | matched production symbols: visitTableValuedFunction, visitCurrentDate, visitCast, visitExtract, visitCharFunction, visitCastDataType | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java` score=`65.5`
  - production expansion symbol terms: array, cast, date, function, literal | matched production symbols: visitLiteral, visitCast, safeToCast, visitBoundFunction, visitArray, visitDate | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/visitor/ExpressionVisitor.java` score=`63.0`
  - production expansion symbol terms: array, cast, date, decimal, function, literal | matched production symbols: visitAggregateFunction, visitScalarFunction, visitTableValuedFunction, visitTableGeneratingFunction, visitWindowFunction, visitBoundFunction | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ArrayLiteral.java` score=`62.5`
  - production expansion path terms: array, literal | production expansion symbol terms: array, cast, literal | matched production symbols: ArrayLiteral, compareLiteral, read, convertTo, uncheckedCastTo | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/DecimalLiteral.java` score=`62.5`
  - production expansion path terms: decimal, literal | production expansion symbol terms: cast, decimal, literal | matched production symbols: DecimalLiteral, getBigDecimalPrecision, getBigDecimalScale, init, getValue, compareLiteral | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java` score=`61.5`
  - production expansion path terms: functions | production expansion symbol terms: array, cast, date, decimal, literal | matched production symbols: castStringLikeLiteral, concatVarchar, substringVarcharIntInt, lengthVarchar, lowerVarchar, upperVarchar | semantic supporting candidate
- `be/src/vec/aggregate_functions/aggregate_function_collect.h` score=`60.5`
  - production expansion path terms: function, functions | production expansion symbol terms: array, decimal, function | matched production symbols: AggregateFunctionCollectSetData, AggregateFunctionCollectListData, merge, AggregateFunctionArrayAggData, constexpr, AggregateFunctionCollect | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_min_max.h` score=`60.5`
  - production expansion path terms: function, functions | production expansion symbol terms: decimal, function, functions | matched production symbols: ColumnDecimal, SingleValueDataDecimal, AggregateFunctionMaxData, AggregateFunctionMinData, AggregateFunctionAnyData, AggregateFunctionsSingleValue | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_topn.h` score=`60.5`
  - production expansion path terms: function, functions | production expansion symbol terms: array, decimal, function | matched production symbols: ColumnDecimal, AggregateFunctionTopNData, merge, AggregateFunctionTopNImplInt, AggregateFunctionTopNImplIntInt, AggregateFunctionTopNImplArray | BE aggregate function surface inferred from aggregate semantics
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/DateTimeExtractAndTransform.java` score=`60.0`
  - production expansion path terms: date, functions | production expansion symbol terms: date, datetime, decimal, literal | matched production symbols: DateTimeExtractAndTransform, dateV2, year, quarter, month, day | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/exec/olap_common.h` score=`-70.0`
  - production expansion symbol terms: cast, date | matched production symbols: cast_to_string, constexpr | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/common/data_gen_functions/vdata_gen_function_inf.h` score=`-65.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: VDataGenFunctionInf | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/common/data_gen_functions/vnumbers_tvf.cpp` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: function | matched production symbols: VDataGenFunctionInf | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/common/data_gen_functions/vnumbers_tvf.h` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: function | matched production symbols: VNumbersTVF | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/multi_cast_data_stream_sink.cpp` score=`-71.5`
  - production expansion path terms: cast | production expansion symbol terms: cast | matched production symbols: MultiCastDataStreamSinkLocalState::name_suffix, MultiCastDataStreamSinkOperatorX::create_shared_state | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/multi_cast_data_stream_sink.h` score=`-71.5`
  - production expansion path terms: cast | production expansion symbol terms: cast | matched production symbols: MultiCastDataStreamSinkOperatorX, MultiCastDataStreamSinkLocalState, DataSinkOperatorX, sink_node | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/multi_cast_data_stream_source.cpp` score=`-71.5`
  - production expansion path terms: cast | production expansion symbol terms: cast | matched production symbols: MultiCastDataStreamSourceLocalState::init, MultiCastDataStreamSourceLocalState::open, MultiCastDataStreamSourceLocalState::close | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/multi_cast_data_stream_source.h` score=`-71.5`
  - production expansion path terms: cast | production expansion symbol terms: cast | matched production symbols: MultiCastDataStreamer, MultiCastDataStreamerSourceOperatorX, MultiCastDataStreamSourceLocalState | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/multi_cast_data_streamer.cpp` score=`-71.5`
  - production expansion path terms: cast | production expansion symbol terms: cast | matched production symbols: MultiCastDataStreamer::pull, MultiCastDataStreamer::_copy_block, MultiCastDataStreamer::_wait_copy_block, MultiCastDataStreamer::push, MultiCastDataStreamer::_set_ready_for_read, MultiCastDataStreamer::_block_reading | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/multi_cast_data_streamer.h` score=`-71.5`
  - production expansion path terms: cast | production expansion symbol terms: cast | matched production symbols: MultiCastBlock, MultiCastDataStreamer | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/operator.cpp` score=`-70.0`
  - production expansion symbol terms: cast, function | matched production symbols: StatefulOperatorX, PipelineXSinkLocalState, PipelineXLocalState | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/table_function_operator.cpp` score=`-64.0`
  - production expansion path terms: function | production expansion symbol terms: function, functions | matched production symbols: TableFunctionLocalState::init, TableFunctionLocalState::open, TableFunctionLocalState::_find_last_fn_eos_idx, TableFunctionLocalState::_roll_table_functions, TableFunctionLocalState::_is_inner_and_empty, TableFunctionLocalState::process_next_child_row | BE runtime/engine candidate lacks runtime/profile/crash evidence

### Inferred production candidates selected for context
- `be/src/vec/functions/function_cast.h`
- `be/src/vec/functions/function_cast.cpp`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/DatetimeFunctionBinder.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/SimplifyDecimalV3Comparison.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/DateFunctionRewrite.java`
- `be/src/vec/aggregate_functions/aggregate_function_group_array_intersect.h`
- `be/src/vec/aggregate_functions/aggregate_function_collect.h`

### Deferred BE candidates
- `be/src/vec/aggregate_functions/aggregate_function_reader.cpp` score=`45.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: register_aggregate_function_reader_load, register_aggregate_function_replace_reader_load | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_reader.h` score=`45.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: AggregateFunctionSimpleFactory | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_reader_first_last.h` score=`45.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: ReaderFunctionFirstData, ReaderFunctionFirstNonNullData, ReaderFunctionLastData, ReaderFunctionLastNonNullData, ReaderFunctionData, AggregateFunctionTemplate | BE aggregate function surface inferred from aggregate semantics

## Context files

### 1. `be/src/vec/functions/function_cast.h`
- score: `367.0` bucket=`primary` priority=`high` source=`root-cause+rule-review-context+test-to-production-expansion`
- reason: Declarative production candidate from be_numeric_date_cast_semantics. | Read-only declarative review context from be_numeric_date_cast_semantics. | direct_hint_match. Inferred from selected tests / SQL hints. production expansion path terms: cast, function, functions | production expansion symbol terms: cast, date, decimal, function | matched production symbols: DateLUTImpl, ColumnDecimal, extract_to_decimal_scale, TimeCast, static_cast_set, constexpr | typed numeric/decimal-to-date conversion maps to the vectorized CAST implementation | Token overlap: cast, date, decimal, function, functions, result | semantic path term:cast | semantic path term:function | semantic path term:function_cast | semantic path token group:cast,function | semantic symbol term:ColumnDecimal,convertImplToTimeType,execute,scale
- matched terms: `cast`, `date`, `decimal`, `function`, `functions`, `result`
- relevant symbols:
  - `class` `DateLUTImpl` line=96
  - `class` `ColumnDecimal` line=100
  - `function` `extract_to_decimal_scale` line=104
  - `struct` `TimeCast` line=127
  - `function` `static_cast_set` line=256
  - `function` `constexpr` line=277
  - `function` `constexpr` line=291
  - `function` `constexpr` line=303
- snippets:
  - lines 78-114: matched class symbol DateLUTImpl
  - lines 238-274: matched function symbol static_cast_set
  - lines 285-321: matched function symbol constexpr

### 2. `be/src/vec/functions/function_cast.cpp`
- score: `343.5` bucket=`primary` priority=`high` source=`root-cause+rule-review-context+test-to-production-expansion`
- reason: Declarative production candidate from be_numeric_date_cast_semantics. | Read-only declarative review context from be_numeric_date_cast_semantics. | direct_hint_match. Inferred from selected tests / SQL hints. production expansion path terms: cast, function, functions | production expansion symbol terms: cast, function | matched production symbols: register_function_cast | typed numeric/decimal-to-date conversion maps to the vectorized CAST implementation | Token overlap: cast, function, functions | semantic path term:cast | semantic path term:function | semantic path term:function_cast | semantic path token group:cast,function
- matched terms: `cast`, `function`, `functions`
- relevant symbols:
  - `function` `register_function_cast` line=25
- snippets:
  - lines 7-28: matched function symbol register_function_cast

### 3. `be/src/vec/functions/simple_function_factory.h`
- score: `343.0` bucket=`primary` priority=`high` source=`direct-include-companion`
- reason: Direct repository header included by be/src/vec/functions/function_cast.cpp; companion of a high-confidence C/C++ implementation candidate.
- matched terms: `cast`, `function`, `functions`
- relevant symbols:
  - `class` `SimpleFunctionFactory` line=33
  - `class` `SimpleFunctionFactory` line=115
  - `function` `register_function` line=128
  - `class` `Function` line=143
  - `function` `register_function` line=144
  - `function` `constexpr` line=145
  - `class` `Function` line=152
  - `function` `register_function` line=153
- snippets:
  - lines 15-51: matched class symbol SimpleFunctionFactory
  - lines 97-133: matched class symbol SimpleFunctionFactory
  - lines 134-170: matched class symbol Function

### 4. `regression-test/suites/correctness_p0/test_cast_date_decimal.groovy`
- score: `235.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL correctness tasks require minimal SQL regression case. | Executable declarative test candidate from be_numeric_date_cast_semantics. | Token overlap: cast, cast_date_decimal, correctness, correctness_p0, date, decimal, groovy, regression, regression_test_suites_correctness_p0_test_cast_date_decimal_groovy, suites | semantic path term:cast | semantic path term:date | semantic path term:decimal | semantic path token group:cast,date,decimal | test context preferred for active semantic profile
- matched terms: `cast`, `cast_date_decimal`, `correctness`, `correctness_p0`, `date`, `decimal`, `groovy`, `p0`, `regression`, `regression_test_suites_correctness_p0_test_cast_date_decimal_groovy`, `suites`, `test_cast_date_decimal`
- snippets:
  - lines 14-36: matched task/root-cause token

### 5. `regression-test/suites/query_p0/sql_functions/cast_function/test_cast_to_datetime.groovy`
- score: `201.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: cast, cast_function, cast_to_datetime, datetime, function, functions, groovy, query, query_p0, regression | semantic path term:cast | semantic path term:date | semantic path term:datetime | semantic path term:function | semantic path term:query | semantic path term:sql | semantic path token group:cast,function | test context preferred for active semantic profile
- matched terms: `cast`, `cast_function`, `cast_to_datetime`, `datetime`, `function`, `functions`, `groovy`, `p0`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_cast_function_test_cast_to_datetime_groovy`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 38-74: matched task/root-cause token

### 6. `regression-test/suites/query_p0/sql_functions/cast_function/test_nullable_functions.groovy`
- score: `195.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: cast, cast_function, function, functions, groovy, query, query_p0, regression, sql, sql_functions | semantic path term:cast | semantic path term:function | semantic path term:nullable | semantic path term:query | semantic path term:sql | semantic path token group:cast,function | test context preferred for active semantic profile
- matched terms: `cast`, `cast_function`, `function`, `functions`, `groovy`, `p0`, `query`, `query_p0`, `regression`, `sql`, `sql_functions`, `suites`
- snippets:
  - lines 5-41: matched task/root-cause token

### 7. `regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_function.groovy`
- score: `189.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: array, cast, cast_array_function, cast_function, function, functions, groovy, nereids, nereids_p0, regression | semantic path term:cast | semantic path term:function | semantic path term:nereids | semantic path term:sql | semantic path token group:cast,function | test context preferred for active semantic profile
- matched terms: `array`, `cast`, `cast_array_function`, `cast_function`, `function`, `functions`, `groovy`, `nereids`, `nereids_p0`, `p0`, `regression`, `regression_test_suites_nereids_p0_sql_functions_cast_function_test_cast_array_function_groovy`
- snippets:
  - lines 14-36: matched task/root-cause token

### 8. `regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy`
- score: `189.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: array, cast, cast_array_functions_by_literal, cast_function, function, functions, groovy, literal, nereids, nereids_p0 | semantic path term:cast | semantic path term:function | semantic path term:nereids | semantic path term:sql | semantic path token group:cast,function | test context preferred for active semantic profile
- matched terms: `array`, `cast`, `cast_array_functions_by_literal`, `cast_function`, `function`, `functions`, `groovy`, `literal`, `nereids`, `nereids_p0`, `p0`, `regression`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 40-76: matched task/root-cause token

### 9. `regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_function.groovy`
- score: `189.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: cast, cast_function, function, functions, groovy, nereids, nereids_p0, regression, regression_test_suites_nereids_p0_sql_functions_cast_function_test_cast_function_groovy, sql | semantic path term:cast | semantic path term:function | semantic path term:nereids | semantic path term:sql | semantic path token group:cast,function | test context preferred for active semantic profile
- matched terms: `cast`, `cast_function`, `function`, `functions`, `groovy`, `nereids`, `nereids_p0`, `p0`, `regression`, `regression_test_suites_nereids_p0_sql_functions_cast_function_test_cast_function_groovy`, `sql`, `sql_functions`
- snippets:
  - lines 14-35: matched task/root-cause token

### 10. `regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_string_to_array.groovy`
- score: `189.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: array, cast, cast_function, cast_string_to_array, function, functions, groovy, nereids, nereids_p0, regression | semantic path term:cast | semantic path term:function | semantic path term:nereids | semantic path term:sql | semantic path token group:cast,function | test context preferred for active semantic profile
- matched terms: `array`, `cast`, `cast_function`, `cast_string_to_array`, `function`, `functions`, `groovy`, `nereids`, `nereids_p0`, `p0`, `regression`, `regression_test_suites_nereids_p0_sql_functions_cast_function_test_cast_string_to_array_groovy`
- snippets:
  - lines 14-36: matched task/root-cause token

### 11. `regression-test/suites/query_p0/sql_functions/cast_function/test_cast_array_function.groovy`
- score: `189.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: array, cast, cast_array_function, cast_function, function, functions, groovy, query, query_p0, regression | semantic path term:cast | semantic path term:function | semantic path term:query | semantic path term:sql | semantic path token group:cast,function | test context preferred for active semantic profile
- matched terms: `array`, `cast`, `cast_array_function`, `cast_function`, `function`, `functions`, `groovy`, `p0`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_cast_function_test_cast_array_function_groovy`
- snippets:
  - lines 14-36: matched task/root-cause token

## Inline snippets

### 1. `be/src/vec/functions/function_cast.h`
Lines 78-114: matched class symbol DateLUTImpl
```text
   78: #include "vec/data_types/data_type_ipv4.h"
   79: #include "vec/data_types/data_type_ipv6.h"
   80: #include "vec/data_types/data_type_jsonb.h"
   81: #include "vec/data_types/data_type_map.h"
   82: #include "vec/data_types/data_type_nullable.h"
   83: #include "vec/data_types/data_type_number.h"
   84: #include "vec/data_types/data_type_object.h"
   85: #include "vec/data_types/data_type_string.h"
   86: #include "vec/data_types/data_type_struct.h"
   87: #include "vec/data_types/data_type_time.h"
   88: #include "vec/data_types/data_type_time_v2.h"
   89: #include "vec/data_types/serde/data_type_serde.h"
   90: #include "vec/functions/function.h"
   91: #include "vec/functions/function_helpers.h"
   92: #include "vec/io/reader_buffer.h"
   93: #include "vec/runtime/time_value.h"
   94: #include "vec/runtime/vdatetime_value.h"
   95: 
   96: class DateLUTImpl;
   97: 
   98: namespace doris::vectorized {
   99: template <typename T>
  100: class ColumnDecimal;
  101: /** Type conversion functions.
  102:   * toType - conversion in "natural way";
  103:   */
  104: inline UInt32 extract_to_decimal_scale(const ColumnWithTypeAndName& named_column) {
  105:     const auto* arg_type = named_column.type.get();
  106:     bool ok = check_and_get_data_type<DataTypeUInt64>(arg_type) ||
  107:               check_and_get_data_type<DataTypeUInt32>(arg_type) ||
  108:               check_and_get_data_type<DataTypeUInt16>(arg_type) ||
  109:               check_and_get_data_type<DataTypeUInt8>(arg_type);
  110:     if (!ok) {
  111:         throw doris::Exception(ErrorCode::INVALID_ARGUMENT, "Illegal type of toDecimal() scale {}",
  112:                                named_column.type->get_name());
  113:     }
  114: 
```
Lines 238-274: matched function symbol static_cast_set
```text
  238:         return true;
  239:     }
  240: };
  241: 
  242: /** Conversion of number types to each other, enums to numbers, dates and datetimes to numbers and back: done by straight assignment.
  243:   *  (Date is represented internally as number of days from some day; DateTime - as unix timestamp)
  244:   */
  245: template <typename FromDataType, typename ToDataType, typename Name>
  246: struct ConvertImpl {
  247:     using FromFieldType = typename FromDataType::FieldType;
  248:     using ToFieldType = typename ToDataType::FieldType;
  249: 
  250:     // `static_cast_set` is introduced to wrap `static_cast` and handle special cases.
  251:     // Doris uses `uint8` to represent boolean values internally.
  252:     // Directly `static_cast` to `uint8` can result in non-0/1 values,
  253:     // To address this, `static_cast_set` performs an additional check:
  254:     //  For `uint8` types, it explicitly uses `static_cast<bool>` to ensure
  255:     //  the result is either 0 or 1.
  256:     static void static_cast_set(ToFieldType& to, const FromFieldType& from) {
  257:         // uint8_t now use as boolean in doris
  258:         if constexpr (std::is_same_v<uint8_t, ToFieldType>) {
  259:             to = static_cast<bool>(from);
  260:         } else {
  261:             to = static_cast<ToFieldType>(from);
  262:         }
  263:     }
  264: 
  265:     template <typename Additions = void*>
  266:     static Status execute(FunctionContext* context, Block& block, const ColumnNumbers& arguments,
  267:                           size_t result, size_t input_rows_count,
  268:                           Additions additions = Additions()) {
  269:         const ColumnWithTypeAndName& named_from = block.get_by_position(arguments[0]);
  270: 
  271:         using ColVecFrom =
  272:                 std::conditional_t<IsDecimalNumber<FromFieldType>, ColumnDecimal<FromFieldType>,
  273:                                    ColumnVector<FromFieldType>>;
  274:         using ColVecTo = std::conditional_t<IsDecimalNumber<ToFieldType>,
```

### 2. `be/src/vec/functions/function_cast.cpp`
Lines 7-28: matched function symbol register_function_cast
```text
    7: // with the License.  You may obtain a copy of the License at
    8: //
    9: //   http://www.apache.org/licenses/LICENSE-2.0
   10: //
   11: // Unless required by applicable law or agreed to in writing,
   12: // software distributed under the License is distributed on an
   13: // "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: // This file is copied from
   18: // https://github.com/ClickHouse/ClickHouse/blob/master/src/Functions/FunctionsConversion.h
   19: // and modified by Doris
   20: #include "vec/functions/function_cast.h"
   21: 
   22: #include "vec/functions/simple_function_factory.h"
   23: 
   24: namespace doris::vectorized {
   25: void register_function_cast(SimpleFunctionFactory& factory) {
   26:     factory.register_function<FunctionBuilderCast>();
   27: }
   28: } // namespace doris::vectorized
```

### 3. `be/src/vec/functions/simple_function_factory.h`
Lines 15-51: matched class symbol SimpleFunctionFactory
```text
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: // This file is copied from
   18: // https://github.com/ClickHouse/ClickHouse/blob/master/src/Functions/registerFunctions.h
   19: // and modified by Doris
   20: 
   21: #pragma once
   22: 
   23: #include <mutex>
   24: #include <string>
   25: 
   26: #include "agent/be_exec_version_manager.h"
   27: #include "vec/functions/function.h"
   28: 
   29: namespace doris::vectorized {
   30: 
   31: constexpr auto DECIMAL256_FUNCTION_SUFFIX {"_decimal256"};
   32: 
   33: class SimpleFunctionFactory;
   34: 
   35: void register_function_size(SimpleFunctionFactory& factory);
   36: void register_function_comparison(SimpleFunctionFactory& factory);
   37: void register_function_comparison_eq_for_null(SimpleFunctionFactory& factory);
   38: void register_function_hll(SimpleFunctionFactory& factory);
   39: void register_function_logical(SimpleFunctionFactory& factory);
   40: void register_function_case(SimpleFunctionFactory& factory);
   41: void register_function_cast(SimpleFunctionFactory& factory);
   42: void register_function_encode_varchar(SimpleFunctionFactory& factory);
   43: void register_function_conv(SimpleFunctionFactory& factory);
   44: void register_function_decode_as_varchar(SimpleFunctionFactory& factory);
   45: void register_function_plus(SimpleFunctionFactory& factory);
   46: void register_function_minus(SimpleFunctionFactory& factory);
   47: void register_function_multiply(SimpleFunctionFactory& factory);
   48: void register_function_divide(SimpleFunctionFactory& factory);
   49: void register_function_int_div(SimpleFunctionFactory& factory);
   50: void register_function_bit(SimpleFunctionFactory& factory);
   51: void register_function_bit_count(SimpleFunctionFactory& factory);
```
Lines 97-133: matched class symbol SimpleFunctionFactory
```text
   97: void register_function_variant_element(SimpleFunctionFactory& factory);
   98: void register_function_geo(SimpleFunctionFactory& factory);
   99: void register_function_multi_string_position(SimpleFunctionFactory& factory);
  100: void register_function_multi_string_search(SimpleFunctionFactory& factory);
  101: void register_function_width_bucket(SimpleFunctionFactory& factory);
  102: void register_function_ignore(SimpleFunctionFactory& factory);
  103: void register_function_encryption(SimpleFunctionFactory& factory);
  104: void register_function_regexp_extract(SimpleFunctionFactory& factory);
  105: void register_function_hex_variadic(SimpleFunctionFactory& factory);
  106: void register_function_match(SimpleFunctionFactory& factory);
  107: void register_function_tokenize(SimpleFunctionFactory& factory);
  108: void register_function_url(SimpleFunctionFactory& factory);
  109: void register_function_ip(SimpleFunctionFactory& factory);
  110: void register_function_multi_match(SimpleFunctionFactory& factory);
  111: void register_function_assert_true(SimpleFunctionFactory& factory);
  112: void register_function_split_by_regexp(SimpleFunctionFactory& factory);
  113: void register_function_variant_type(SimpleFunctionFactory& factory);
  114: 
  115: class SimpleFunctionFactory {
  116:     using Creator = std::function<FunctionBuilderPtr()>;
  117:     using FunctionCreators = phmap::flat_hash_map<std::string, Creator>;
  118:     using FunctionIsVariadic = phmap::flat_hash_set<std::string>;
  119:     /// @TEMPORARY: for be_exec_version=5.
  120:     /// whenever change this, please make sure old functions was all cleared. otherwise the version now-1 will think it should do replacement
  121:     /// which actually should be done by now-2 version.
  122:     constexpr static int NEWEST_VERSION_FUNCTION_SUBSTITUTE = 5;
  123: 
  124:     /// @TEMPORARY: for be_exec_version=8.
  125:     constexpr static int NEWEST_VERSION_EXPLODE_MULTI_PARAM = 8;
  126: 
  127: public:
  128:     void register_function(const std::string& name, const Creator& ptr) {
  129:         DataTypes types = ptr()->get_variadic_argument_types();
  130:         // types.empty() means function is not variadic
  131:         if (!types.empty()) {
  132:             function_variadic_set.insert(name);
  133:         }
```

### 4. `regression-test/suites/correctness_p0/test_cast_date_decimal.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_cast_date_decimal") {
   19:     qt_sql1 """
   20:         select cast('2020-02-02' as date ) between cast('2020-02-02' as date ) and cast('2020-02-02' as date ) + 1.0;
   21:     """
   22: 
   23:     qt_sql2 """
   24:         select cast('2024-12-12' as date);
   25:     """
   26: 
   27:     qt_sql3 """
   28:         select cast('2024.12.12' as date);
   29:     """
   30: 
   31:     qt_sql4 """
   32:         select cast('24.12.12' as date);
   33:     """
   34: 
   35:     qt_sql5 """
   36:         select cast('123.123' as date);
```

### 5. `regression-test/suites/query_p0/sql_functions/cast_function/test_cast_to_datetime.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_cast_to_datetime", "nonConcurrent") {
   19:     // cast string of invalid datetime to datetime
   20:     qt_cast_string_to_datetime_invalid0 """ select cast("627492340" as datetime); """
   21:     qt_cast_string_to_datetime_invalid1 """ select cast("" as datetime); """
   22:     qt_cast_string_to_datetime_invalid2 """ select cast("1" as datetime); """
   23:     qt_cast_string_to_datetime_invalid3 """ select cast("a" as datetime); """
   24:     qt_cast_string_to_datetime_invalid4 """ select cast("null" as datetime); """
   25:     qt_cast_string_to_datetime_invalid5 """ select cast(null as datetime); """
   26: 
   27:     sql """ drop table if exists test_cast_to_datetime1; """
   28:     sql """ drop table if exists test_cast_to_datetime2; """
   29:     sql """ 
   30:         create table test_cast_to_datetime1 (k1 int, k2 date) distributed by hash(k1) properties("replication_num"="1");
   31:     """
   32:     sql """
   33:         create table test_cast_to_datetime2 (k1 int, k2 date) distributed by hash(k1) properties("replication_num"="1");
   34:     """
   35:     sql """ insert into test_cast_to_datetime2 values(1, null); """
   36:     sql """ set enable_insert_strict=true; """
```
Lines 38-74: matched task/root-cause token
```text
   38:         insert into test_cast_to_datetime1 select k1, cast(cast(k2 as char) as date) from test_cast_to_datetime2;
   39:     """
   40:     qt_select_cast_date1 """ select * from  test_cast_to_datetime1; """
   41: 
   42:     sql """ drop table if exists test_cast_to_datetime1; """
   43:     sql """ drop table if exists test_cast_to_datetime2; """
   44:     sql """
   45:         create table test_cast_to_datetime1 (k1 int, k2 datetime) distributed by hash(k1) properties("replication_num"="1");
   46:     """
   47:     sql """
   48:         create table test_cast_to_datetime2 (k1 int, k2 datetime) distributed by hash(k1) properties("replication_num"="1");
   49:     """
   50:     sql """ insert into test_cast_to_datetime2 values(1, null); """
   51:     sql """
   52:         insert into test_cast_to_datetime1 select k1, cast(cast(k2 as char) as datetime) from test_cast_to_datetime2;
   53:     """
   54:     qt_select_cast_date2 """ select * from  test_cast_to_datetime1; """
   55: 
   56:     sql """ ADMIN SET FRONTEND CONFIG ("enable_date_conversion" = "false"); """
   57:     sql """ ADMIN SET FRONTEND CONFIG ("disable_datev1" = "false"); """
   58: 
   59:     sql """ drop table if exists test_cast_to_datetime1; """
   60:     sql """ drop table if exists test_cast_to_datetime2; """
   61:     sql """
   62:         create table test_cast_to_datetime1 (k1 int, k2 date) distributed by hash(k1) properties("replication_num"="1");
   63:     """
   64:     sql """
   65:         create table test_cast_to_datetime2 (k1 int, k2 date) distributed by hash(k1) properties("replication_num"="1");
   66:     """
   67:     sql """ insert into test_cast_to_datetime2 values(1, null); """
   68:     sql """ set enable_insert_strict=true; """
   69:     sql """
   70:         insert into test_cast_to_datetime1 select k1, cast(cast(k2 as char) as date) from test_cast_to_datetime2;
   71:     """
   72:     qt_select_cast_date3 """ select * from  test_cast_to_datetime1; """
   73: 
   74:     sql """ drop table if exists test_cast_to_datetime1; """
```

### 6. `regression-test/suites/query_p0/sql_functions/cast_function/test_nullable_functions.groovy`
Lines 5-41: matched task/root-cause token
```text
    5: // to you under the Apache License, Version 2.0 (the
    6: // "License"); you may not use this file except in compliance
    7: // with the License.  You may obtain a copy of the License at
    8: //
    9: //   http://www.apache.org/licenses/LICENSE-2.0
   10: //
   11: // Unless required by applicable law or agreed to in writing,
   12: // software distributed under the License is distributed on an
   13: // "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_nullable_functions", "query") {
   19:     def tableName = "test_nullable_functions"
   20: 
   21:     sql """DROP TABLE IF EXISTS ${tableName}"""
   22:     sql """
   23:             CREATE TABLE IF NOT EXISTS ${tableName} (
   24:               `k1` int(11) NULL COMMENT "",
   25:               `k2` ARRAY<int(11)> NULL COMMENT "",
   26:               `k3` ARRAY<VARCHAR(11)> NULL COMMENT "",
   27:               `k4` ARRAY<decimal(27,9)> NOT NULL COMMENT "",
   28:               `k5` int(11) NOT NULL,
   29:               `k6` int(11) NULL
   30:             ) ENGINE=OLAP
   31:             DUPLICATE KEY(`k1`)
   32:             DISTRIBUTED BY HASH(`k1`) BUCKETS 1
   33:             PROPERTIES (
   34:                 "replication_allocation" = "tag.location.default: 1",
   35:                 "storage_format" = "V2"
   36:             )
   37:         """
   38:     sql """ INSERT INTO ${tableName} VALUES(1, [1, 2, 3], ["a", "b", "c"], [1.3, 2.14], 1, 1) """
   39:     sql """ INSERT INTO ${tableName} VALUES(2, [], [], [1.3, 2.14], 2, 2) """
   40:     sql """ INSERT INTO ${tableName} VALUES(3, [1, 2, 3], [], [1.3, 2.14], 3, 3) """
   41:     sql """ INSERT INTO ${tableName} VALUES(4, [], ["a", "b", "c"], [1.3, 2.14], 4, null) """
```

### 7. `regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_function.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_cast_array_function", "query") {
   19:     sql "SET enable_nereids_planner=true"
   20:     sql "SET enable_fallback_to_original_planner=false"
   21:     def tableName = "tbl_test_cast_array_function"
   22:     // array functions only supported in vectorized engine
   23: 
   24:     sql """DROP TABLE IF EXISTS ${tableName}"""
   25:     sql """
   26:             CREATE TABLE IF NOT EXISTS ${tableName} (
   27:               `k1` int(11) NULL COMMENT "",
   28:               `k2` ARRAY<int(11)> NOT NULL COMMENT "",
   29:               `k3` ARRAY<VARCHAR(20)> NULL COMMENT "",
   30:               `k4` ARRAY<decimal(27,9)> NULL COMMENT ""
   31:             ) ENGINE=OLAP
   32:             DUPLICATE KEY(`k1`)
   33:             DISTRIBUTED BY HASH(`k1`) BUCKETS 1
   34:             PROPERTIES (
   35:             "replication_allocation" = "tag.location.default: 1",
   36:             "storage_format" = "V2"
```

### 8. `regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_cast_array_functions_by_literal") {
   19:     sql "SET enable_nereids_planner=true"
   20:     sql "SET enable_fallback_to_original_planner=false"
   21:     // array functions only supported in vectorized engine
   22:     test {
   23:         // char to int is ok
   24:         sql "select cast(cast('1' as char) as int)"
   25: 
   26:         // check return 1 rows
   27:         rowNum 1
   28: 
   29:         result(
   30:             [[1]]
   31:         )
   32:     }
   33: 
   34:     //  ========== cast scalar to array===========
   35:     // string/varchar/char is allowed to convert to array
   36:     // Nereids does't support array function
```
Lines 40-76: matched task/root-cause token
```text
   40:     // Nereids does't support array function
   41:     // qt_sql3 "select cast(cast('x' as varchar) as array<int>)"
   42:     // Nereids does't support array function
   43:     // qt_sql4 "select cast('[1,2,3]' as array<int>)"
   44:     // Nereids does't support array function
   45:     // qt_sql5 "select cast('[]' as array<int>)"
   46:     // Nereids does't support array function
   47:     // qt_sql6 """select cast('["a", "b", "c"]' as array<int>)"""
   48:     // Nereids does't support array function
   49:     // qt_sql7 """select cast('["a", "b", "c"]' as array<string>)"""
   50: 
   51:     // Nereids does't support array function
   52:     // test {
   53:     //     sql "select cast(NULL as array<int>)"
   54:     //     // check exception message contains
   55:     //     exception "errCode = 2,"
   56:     // }
   57: 
   58:     // Nereids does't support array function
   59:     // test {
   60:     //     sql "select cast(1 as array<int>)"
   61:     //     // check exception message contains
   62:     //     exception "errCode = 2,"
   63:     // }
   64: 
   65:     // Nereids does't support array function
   66:     // test {
   67:     //     sql "select cast(999.999 as array<double>)"
   68:     //     // check exception message contains
   69:     //     exception "errCode = 2,"
   70:     // }
   71: 
   72:     // Nereids does't support array function
   73:     // test {
   74:     //     sql "select cast(cast(999.999 as double) as array<double>)"
   75:     //     // check exception message contains
   76:     //     exception "errCode = 2,"
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
