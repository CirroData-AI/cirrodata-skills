# Doris Agent Context Pack

- Context pack version: `2026-10-19-v1.28-bounded-read-only-context`
- Task type: `wrong_result_bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 74911/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-v016-trimming.g9HadO/cohort-before/runs/issue-51062-modulo-boundary/context-pack/snippets`

## Task

On branch-3.1, vectorized modulo raises INVALID_ARGUMENT for the minimum signed INT value divided by minus one. Modulo should return zero instead of inheriting signed division overflow behavior.
SELECT MOD(CAST(-2147483648 AS INT), CAST(-1 AS TINYINT));
Division of minimal signed number by minus one is an undefined behavior.
0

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
- `test_mod`
- `test_order_by_mod`

### Active semantic profiles
- `sql_correctness` weight=`high`
- `optimizer_planning` weight=`medium`
- `arithmetic_semantics` weight=`high`
- `execution_engine` weight=`low`
- `performance` weight=`low`
- `load_ingestion` weight=`medium`
- `scalar_function_semantics` weight=`medium`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java`
   - Likely production code inferred from selected tests and path semantics.
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java`
   - Likely production code inferred from selected tests and path semantics.
4. `be/src/vec/aggregate_functions/aggregate_function_bitmap.h`
   - Supporting implementation surface; read after direct rule candidates.
5. `be/src/vec/aggregate_functions/aggregate_function_bit.cpp`
   - Supporting implementation surface; read after direct rule candidates.
6. `fe/fe-common/src/main/java/org/apache/doris/common/io/ByteBufferNetworkInputStream.java`
   - Supporting implementation surface; read after direct rule candidates.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java` score=`104.0`
  - production expansion path terms: trees | production expansion symbol terms: function, functions | matched production symbols: getAggregateFunctions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java` score=`104.0`
  - production expansion path terms: trees | production expansion symbol terms: expressions, stream | matched production symbols: getGroupByExpressions, getOutputExpressions, getPartitionExpressions, isMaybeUsingStream, getExpressions, withPartitionExpressions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java` score=`104.0`
  - production expansion path terms: trees | production expansion symbol terms: function, functions | matched production symbols: supportedFunctions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewUtils.java` score=`103.5`
  - production expansion path terms: utils | production expansion symbol terms: expressions, function, utils | matched production symbols: MaterializedViewUtils, extractNondeterministicFunction, checkPartition | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalPartitionTopN.java` score=`103.5`
  - production expansion path terms: trees | production expansion symbol terms: expressions, function, order | matched production symbols: getFunction, getOrderKeys, getExpressions, withPartitionKeysAndOrderKeys | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalPartitionTopN.java` score=`103.5`
  - production expansion path terms: trees | production expansion symbol terms: expressions, function, order | matched production symbols: getFunction, getOrderKeys, getExpressions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ArithmeticFunctionBinder.java` score=`102.0`
  - production expansion path terms: arithmetic, function | production expansion symbol terms: arithmetic, function | matched production symbols: ArithmeticFunctionBinder, isBinaryArithmetic, bindBinaryArithmetic | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/insert/InsertUtils.java` score=`102.0`
  - production expansion path terms: trees, utils | production expansion symbol terms: function, utils | matched production symbols: InsertUtils, visitUnboundFunction | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/NondeterministicFunctionCollector.java` score=`102.0`
  - production expansion path terms: function, trees | production expansion symbol terms: expressions, function | matched production symbols: NondeterministicFunctionCollector, visit | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/rollup/ContainDistinctFunctionRollupHandler.java` score=`96.5`
  - production expansion path terms: function | production expansion symbol terms: function | matched production symbols: ContainDistinctFunctionRollupHandler, canRollup, doRollup | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/DistinctPredicatesRule.java` score=`96.5`
  - production expansion path terms: predicates | production expansion symbol terms: predicates | matched production symbols: DistinctPredicatesRule | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalAggregate.java` score=`96.5`
  - production expansion path terms: trees | production expansion symbol terms: expressions | matched production symbols: getGroupByExpressions, getOutputExpressions, getExpressions | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/nereids/util/ExpressionUtils.java` score=`82.5`
  - production expansion path terms: util, utils | production expansion symbol terms: bit, expressions, function, input, numeric, predicates, utils | matched production symbols: ExpressionUtils, optionalAnd, and, optionalOr, or, shuttleExpressionWithLineage | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/util/PlanUtils.java` score=`75.0`
  - production expansion path terms: util, utils | production expansion symbol terms: expressions, function, functions, input, predicates, utils | matched production symbols: PlanUtils, filter, filterOrSelf, fastGetInputSlots, collect, doCollect | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/util/TypeCoercionUtils.java` score=`75.0`
  - production expansion path terms: util, utils | production expansion symbol terms: arithmetic, bit, expected, function, input, utils | matched production symbols: TypeCoercionUtils, implicitCast, implicitCastPrimitive, implicitCastPrimitiveInternal, castIfNotMatchType, matchesType | semantic supporting candidate
- `be/src/vec/aggregate_functions/aggregate_function_bitmap.h` score=`74.0`
  - production expansion path terms: function, functions, vec | production expansion symbol terms: bit, function, stream, vec | matched production symbols: AggregateFunctionBitmapUnionOp, AggregateFunctionBitmapIntersectOp, AggregateFunctionGroupBitmapXorOp, AggregateFunctionBitmapData, write, read | BE aggregate function surface inferred from aggregate semantics
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/mv/SelectMaterializedIndexWithAggregate.java` score=`73.5`
  - production expansion symbol terms: expressions, function, functions, input, predicates | matched production symbols: select, aggFuncsDiff, extractAggFunctionAndReplaceSlot, replaceAggFuncInput, checkPreAggStatus, checkAggregateFunctions | FE Nereids rule/planner semantic supporting surface
- `be/src/vec/aggregate_functions/aggregate_function_bit.cpp` score=`71.0`
  - production expansion path terms: bit, cpp, function, functions, vec | production expansion symbol terms: bit, function | matched production symbols: register_aggregate_function_bit | BE aggregate function surface inferred from aggregate semantics
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/NumericArithmetic.java` score=`70.5`
  - production expansion path terms: arithmetic, expressions, functions, numeric, trees | production expansion symbol terms: arithmetic, input, numeric | matched production symbols: NumericArithmetic, inputOutOfBound, checkOutputBoundary | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/visitor/ExpressionVisitor.java` score=`67.5`
  - production expansion path terms: expressions, trees | production expansion symbol terms: arithmetic, bit, function, mod, order | matched production symbols: visitAggregateFunction, visitScalarFunction, visitTableValuedFunction, visitTableGeneratingFunction, visitWindowFunction, visitBoundFunction | semantic supporting candidate
- `be/src/vec/aggregate_functions/aggregate_function_bitmap_agg.h` score=`66.5`
  - production expansion path terms: function, functions, vec | production expansion symbol terms: bit, function, stream | matched production symbols: AggregateFunctionBitmapAggData, merge, write, read, AggregateFunctionBitmapAgg | BE aggregate function surface inferred from aggregate semantics
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java` score=`66.0`
  - production expansion symbol terms: expressions, function, functions, stream | matched production symbols: normalizeArguments, checkWhetherPushDownMinMax, maybeUsingStreamAgg, getHashAggregatePartitionExpressions, tryConvertToMultiDistinct | FE Nereids rule/planner semantic supporting surface
- `be/src/vec/aggregate_functions/aggregate_function_bit.h` score=`65.0`
  - production expansion path terms: bit, function, functions, vec | production expansion symbol terms: bit, function | matched production symbols: AggregateFunctionBaseData, write, read, get, AggregateFunctionGroupBitOrData, add | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_corr.cpp` score=`65.0`
  - production expansion path terms: cpp, function, functions, vec | production expansion symbol terms: function, functions | matched production symbols: register_aggregate_functions_corr, register_aggregate_functions_corr_welford | BE aggregate function surface inferred from aggregate semantics

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/exec/olap_utils.h` score=`-71.5`
  - production expansion path terms: utils | production expansion symbol terms: function | matched production symbols: to_olap_filter_type | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/tablet_info.h` score=`-70.0`
  - production expansion symbol terms: function, input | matched production symbols: partial_update_input_columns, get_partition_function | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/common/agg_utils.h` score=`-71.0`
  - production expansion path terms: utils | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/common/data_gen_functions/vdata_gen_function_inf.h` score=`-65.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: VDataGenFunctionInf | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/common/data_gen_functions/vnumbers_tvf.cpp` score=`-65.5`
  - production expansion path terms: cpp, functions | production expansion symbol terms: function | matched production symbols: VDataGenFunctionInf | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/common/data_gen_functions/vnumbers_tvf.h` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: function | matched production symbols: VNumbersTVF | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/aggregation_sink_operator.cpp` score=`-71.0`
  - production expansion path terms: cpp | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/aggregation_source_operator.cpp` score=`-71.0`
  - production expansion path terms: cpp | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/analytic_source_operator.cpp` score=`-71.5`
  - production expansion path terms: cpp | production expansion symbol terms: order | matched production symbols: AnalyticLocalState::_update_order_by_range | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/distinct_streaming_aggregation_operator.cpp` score=`-63.5`
  - production expansion path terms: cpp | production expansion symbol terms: input | matched production symbols: DistinctStreamingAggOperatorX::need_more_input_data | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/exchange_sink_operator.cpp` score=`-71.5`
  - production expansion path terms: cpp | production expansion symbol terms: input | matched production symbols: ExchangeSinkLocalState::_send_new_partition_batch | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/hashjoin_probe_operator.cpp` score=`-71.5`
  - production expansion path terms: cpp | production expansion symbol terms: input | matched production symbols: HashJoinProbeOperatorX::need_more_input_data | BE runtime/engine candidate lacks runtime/profile/crash evidence

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java`
- `be/src/vec/aggregate_functions/aggregate_function_bitmap.h`
- `be/src/vec/aggregate_functions/aggregate_function_bit.cpp`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/ByteBufferNetworkInputStream.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/FastByteArrayInputStream.java`

### Deferred BE candidates
- `be/src/vec/aggregate_functions/aggregate_function_reader_first_last.h` score=`59.0`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: function, functions, vec | production expansion symbol terms: function, vec | matched production symbols: CopiedValue, ReaderFunctionFirstData, ReaderFunctionFirstNonNullData, ReaderFunctionLastData, ReaderFunctionLastNonNullData, ReaderFunctionData | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_reader.cpp` score=`57.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: cpp, function, functions, vec | production expansion symbol terms: function | matched production symbols: register_aggregate_function_reader_load, register_aggregate_function_replace_reader_load | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_reader.h` score=`51.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: function, functions, vec | production expansion symbol terms: function | matched production symbols: AggregateFunctionSimpleFactory | BE aggregate function surface inferred from aggregate semantics

## Context files

### 1. `be/src/vec/functions/modulo.cpp`
- score: `353.0` bucket=`primary` priority=`high` source=`root-cause+heuristic`
- reason: Declarative production candidate from be_integer_modulo_boundary. | BE execution/vectorized module inferred. | Token overlap: bevectorized, bevectorized_functions, cpp, division, function, functions, modulo, result, signed, vec | Exact identifier overlap: modulo | Exact identifier overlap: mod (file content) | semantic path term:function | semantic path term:mod | semantic path term:modulo | semantic symbol term:modulo,mod,apply,pmod
- matched terms: `bevectorized`, `bevectorized_functions`, `cpp`, `division`, `function`, `functions`, `modulo`, `result`, `signed`, `vec`
- relevant symbols:
  - `function` `throw_if_division_leads_to_FPE` line=37
  - `function` `constexpr` line=40
  - `struct` `ModuloImpl` line=51
  - `function` `constexpr` line=65
  - `function` `apply` line=76
  - `function` `constexpr` line=80
  - `function` `constexpr` line=110
  - `function` `apply` line=121
- snippets:
  - lines 19-55: matched function symbol throw_if_division_leads_to_FPE
  - lines 58-94: matched function symbol apply
  - lines 103-139: matched function symbol apply

### 2. `be/src/runtime/decimalv2_value.h`
- score: `352.5` bucket=`primary` priority=`high` source=`direct-include-companion`
- reason: Direct repository header included by be/src/vec/functions/modulo.cpp; companion of a high-confidence C/C++ implementation candidate.
- matched terms: `bevectorized`, `bevectorized_functions`, `cpp`, `division`, `function`, `functions`, `modulo`, `result`, `signed`, `vec`
- relevant symbols:
  - `function` `value` line=79
  - `function` `value` line=80
  - `function` `from_olap_decimal` line=94
  - `function` `DecimalV2Value` line=118
  - `function` `int64_t` line=136
  - `function` `int128_t` line=142
  - `function` `bool` line=150
  - `function` `int8_t` line=152
- snippets:
  - lines 61-97: matched function symbol value
  - lines 100-136: matched function symbol DecimalV2Value
  - lines 138-174: matched function symbol int32_t

### 3. `be/src/vec/columns/column_vector.h`
- score: `352.5` bucket=`primary` priority=`high` source=`direct-include-companion`
- reason: Direct repository header included by be/src/vec/functions/modulo.cpp; companion of a high-confidence C/C++ implementation candidate.
- matched terms: `bevectorized`, `bevectorized_functions`, `cpp`, `division`, `function`, `functions`, `modulo`, `result`, `signed`, `vec`
- relevant symbols:
  - `struct` `CompareHelper` line=71
  - `function` `less` line=72
  - `function` `greater` line=73
  - `function` `compare` line=81
  - `struct` `FloatCompareHelper` line=87
  - `function` `less` line=88
  - `function` `greater` line=99
  - `function` `compare` line=110
- snippets:
  - lines 53-89: matched struct symbol CompareHelper
  - lines 92-128: matched function symbol compare
  - lines 164-200: matched function symbol insert_range_of_integer

### 4. `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
- score: `340.0` bucket=`tests` priority=`high` source=`rule-test-candidate`
- reason: Executable declarative test candidate from be_integer_modulo_boundary. | Token overlap: functions, groovy, math, math_functions, mod, query, query_p0, regression, regression_test_suites_query_p0_sql_functions_math_functions_test_mod_groovy, sql | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:function | semantic path term:math_functions | semantic path term:mod | semantic path term:query | semantic path term:sql | test context preferred for active semantic profile
- matched terms: `functions`, `groovy`, `math`, `math_functions`, `mod`, `p0`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_math_functions_test_mod_groovy`, `sql`, `sql_functions`
- snippets:
  - lines 4-40: matched task/root-cause token

### 5. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java`
- score: `282.5` bucket=`supporting` priority=`high` source=`rule-review-context`
- reason: Read-only declarative review context from be_integer_modulo_boundary. | Token overlap: arithmetic, expressions, mod, nereids, trees | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:mod | semantic path term:nereids | semantic symbol term:mod,nullable
- matched terms: `arithmetic`, `expressions`, `fe`, `mod`, `nereids`, `trees`
- relevant symbols:
  - `class` `Mod` line=35
- snippets:
  - lines 17-53: matched class symbol Mod

### 6. `fe/fe-core/src/main/java/org/apache/doris/plsql/functions/FunctionMisc.java`
- score: `279.5` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: function, functions, modulo | Exact identifier overlap: modulo | Exact identifier overlap: mod, modulo (file content) | semantic path term:function | semantic path term:sql | semantic symbol term:modulo,mod
- matched terms: `fe`, `function`, `functions`, `modulo`
- relevant symbols:
  - `class` `FunctionMisc` line=37
  - `method` `register` line=46
  - `method` `modulo` line=246
- snippets:
  - lines 19-55: matched class symbol FunctionMisc
  - lines 228-264: matched method symbol modulo
  - lines 56-92: matched task/root-cause token

### 7. `pytest/qe/palo2/src/test_query_numeric_function.py`
- score: `265.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: function, math, mod, numeric, palo2, pytest, pytest_qe_palo2_src_test_query_numeric_function_py, query, query_numeric_function, test_query_numeric_function | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:function | semantic path term:query | semantic symbol term:mod,pmod
- matched terms: `function`, `math`, `mod`, `numeric`, `palo2`, `py`, `pytest`, `pytest_qe_palo2_src_test_query_numeric_function_py`, `qe`, `query`, `query_numeric_function`, `test_query_numeric_function`
- relevant symbols:
  - `function` `test_query_math_round` line=36
  - `function` `test_query_math_truncate` line=68
  - `function` `test_query_math_abs` line=93
  - `function` `test_query_math_conv` line=108
  - `function` `test_query_math_acos_asin_atan` line=138
  - `function` `test_query_math_bin` line=166
  - `function` `test_query_math_ceil` line=184
  - `function` `test_query_math_floor` line=206
- snippets:
  - lines 18-54: matched function symbol test_query_math_round
  - lines 75-111: matched function symbol test_query_math_abs
  - lines 120-156: matched function symbol test_query_math_acos_asin_atan

### 8. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/visitor/ExpressionVisitor.java`
- score: `258.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: add, arithmetic, bit, case, cast, comparison, expressions, function, int, integer | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:nereids | semantic symbol term:mod
- matched terms: `add`, `arithmetic`, `bit`, `case`, `cast`, `comparison`, `expressions`, `fe`, `function`, `int`, `integer`, `mod`
- relevant symbols:
  - `method` `visitAggregateFunction` line=132
  - `method` `visitScalarFunction` line=141
  - `method` `visitTableValuedFunction` line=146
  - `method` `visitTableGeneratingFunction` line=151
  - `method` `visitWindowFunction` line=156
  - `method` `visitBoundFunction` line=160
  - `method` `visitComparisonPredicate` line=180
  - `method` `visitTinyIntLiteral` line=264
- snippets:
  - lines 114-150: matched method symbol visitAggregateFunction
  - lines 162-198: matched method symbol visitComparisonPredicate
  - lines 246-282: matched method symbol visitTinyIntLiteral

### 9. `fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/ExpectedInputTypesTest.java`
- score: `258.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: add, comparison, expected, expected_input_types_test, expressions, fe_fe_core_src_test_java_org_apache_doris_nereids_trees_expressions_expected_input_types_test_java, input, mod, nereids, test_mod | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:nereids | semantic symbol term:mod
- matched terms: `add`, `comparison`, `expected`, `expected_input_types_test`, `expressions`, `fe`, `fe_fe_core_src_test_java_org_apache_doris_nereids_trees_expressions_expected_input_types_test_java`, `input`, `mod`, `nereids`, `test_mod`, `trees`
- relevant symbols:
  - `class` `ExpectedInputTypesTest` line=41
  - `method` `testComparisonPredicate` line=146
  - `method` `testMod` line=343
  - `method` `testAdd` line=412
- snippets:
  - lines 23-59: matched class symbol ExpectedInputTypesTest
  - lines 128-164: matched method symbol testComparisonPredicate
  - lines 325-361: matched method symbol testMod

### 10. `pytest/qe/palo2/src/test_query_predicates.py`
- score: `256.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: case, function, mod, palo2, predicates, pytest, pytest_qe_palo2_src_test_query_predicates_py, query, query_predicates, test_query_predicates | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:query | semantic symbol term:mod
- matched terms: `case`, `function`, `mod`, `palo2`, `predicates`, `py`, `pytest`, `pytest_qe_palo2_src_test_query_predicates_py`, `qe`, `query`, `query_predicates`, `test_query_predicates`
- relevant symbols:
  - `function` `test_query_between` line=36
  - `function` `test_query_cmp` line=81
  - `function` `test_query_in` line=168
  - `function` `test_query_like` line=255
  - `function` `test_query_operate` line=326
  - `function` `test_query_reg` line=406
  - `function` `test_query_not_reg` line=438
  - `function` `test_query_and_or_xor_mod` line=462
- snippets:
  - lines 18-54: matched function symbol test_query_between
  - lines 63-99: matched function symbol test_query_cmp
  - lines 150-186: matched function symbol test_query_in

### 11. `regression-test/suites/correctness_p0/test_orderby_mod.groovy`
- score: `253.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: correctness, correctness_p0, groovy, mod, orderby, orderby_mod, regression, regression_test_suites_correctness_p0_test_orderby_mod_groovy, suites, test_orderby_mod | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:mod
- matched terms: `correctness`, `correctness_p0`, `groovy`, `mod`, `orderby`, `orderby_mod`, `p0`, `regression`, `regression_test_suites_correctness_p0_test_orderby_mod_groovy`, `suites`, `test_orderby_mod`
- snippets:
  - lines 7-40: matched task/root-cause token

## Inline snippets

### 1. `be/src/vec/functions/modulo.cpp`
Lines 19-55: matched function symbol throw_if_division_leads_to_FPE
```text
   19: // and modified by Doris
   20: 
   21: #include <string.h>
   22: 
   23: #include <cmath>
   24: #include <memory>
   25: #include <utility>
   26: 
   27: #include "runtime/decimalv2_value.h"
   28: #include "vec/columns/column_vector.h"
   29: #include "vec/core/types.h"
   30: #include "vec/data_types/number_traits.h"
   31: #include "vec/functions/function_binary_arithmetic.h"
   32: #include "vec/functions/simple_function_factory.h"
   33: 
   34: namespace doris::vectorized {
   35: 
   36: template <typename A, typename B>
   37: inline void throw_if_division_leads_to_FPE(A a, B b) {
   38:     // http://avva.livejournal.com/2548306.html
   39:     // (-9223372036854775808 % -1) will cause coredump directly, so check this case to throw exception, or maybe could return 0 as result
   40:     if constexpr (std::is_signed_v<A> && std::is_signed_v<B>) {
   41:         if (b == -1 && a == std::numeric_limits<A>::min()) {
   42:             throw Exception(ErrorCode::INVALID_ARGUMENT,
   43:                             "Division of minimal signed number by minus one is an undefined "
   44:                             "behavior, {} % {}. ",
   45:                             a, b);
   46:         }
   47:     }
   48: }
   49: 
   50: template <typename A, typename B>
   51: struct ModuloImpl {
   52:     using ResultType = typename NumberTraits::ResultOfModulo<A, B>::Type;
   53:     using Traits = NumberTraits::BinaryOperatorTraits<A, B>;
   54: 
   55:     template <typename Result = ResultType>
```
Lines 58-94: matched function symbol apply
```text
   58:                       typename Traits::ArrayNull& null_map) {
   59:         size_t size = c.size();
   60:         UInt8 is_null = b == 0;
   61:         memset(null_map.data(), is_null, sizeof(UInt8) * size);
   62: 
   63:         if (!is_null) {
   64:             for (size_t i = 0; i < size; i++) {
   65:                 if constexpr (std::is_floating_point_v<ResultType>) {
   66:                     c[i] = std::fmod((double)a[i], (double)b);
   67:                 } else {
   68:                     throw_if_division_leads_to_FPE(a[i], b);
   69:                     c[i] = a[i] % b;
   70:                 }
   71:             }
   72:         }
   73:     }
   74: 
   75:     template <typename Result = ResultType>
   76:     static inline Result apply(A a, B b, UInt8& is_null) {
   77:         is_null = b == 0;
   78:         b += is_null;
   79: 
   80:         if constexpr (std::is_floating_point_v<Result>) {
   81:             return std::fmod((double)a, (double)b);
   82:         } else {
   83:             throw_if_division_leads_to_FPE(a, b);
   84:             return a % b;
   85:         }
   86:     }
   87: 
   88:     template <typename Result = DecimalV2Value>
   89:     static inline DecimalV2Value apply(DecimalV2Value a, DecimalV2Value b, UInt8& is_null) {
   90:         is_null = b == DecimalV2Value(0);
   91:         return a % (b + DecimalV2Value(is_null));
   92:     }
   93: };
   94: 
```

### 2. `be/src/runtime/decimalv2_value.h`
Lines 61-97: matched function symbol value
```text
   61:     static constexpr int32_t PRECISION = 27;
   62:     static constexpr int32_t SCALE = 9;
   63:     static constexpr int32_t SCALE_TRIM_ARRAY[SCALE + 1] = {
   64:             1000000000, 100000000, 10000000, 1000000, 100000, 10000, 1000, 100, 10, 1};
   65:     static constexpr uint32_t ONE_BILLION = 1000000000;
   66:     static constexpr int64_t MAX_INT_VALUE = 999999999999999999;
   67:     static constexpr int32_t MAX_FRAC_VALUE = 999999999;
   68:     static constexpr int64_t MAX_INT64 = 9223372036854775807ll;
   69:     // In sqrt, the integer part and the decimal part of the square root to be solved separately are
   70:     // multiplied by the PRECISION/2 power of 10, so that they can be placed in an int128_t variable
   71:     static const int128_t SQRT_MOLECULAR_MAGNIFICATION;
   72:     // sqrt(ONE_BILLION) * pow(10, PRECISION/2 - SCALE), it is used to calculate SCALE of the sqrt result
   73:     static const int128_t SQRT_DENOMINATOR;
   74: 
   75:     static const int128_t MAX_DECIMAL_VALUE =
   76:             static_cast<int128_t>(MAX_INT64) * ONE_BILLION + MAX_FRAC_VALUE;
   77: 
   78:     DecimalV2Value() = default;
   79:     const int128_t& value() const { return _value; }
   80:     int128_t& value() { return _value; }
   81: 
   82:     DecimalV2Value(const std::string& decimal_str) {
   83:         parse_from_str(decimal_str.c_str(), decimal_str.size());
   84:     }
   85: 
   86:     DecimalV2Value(const std::string_view& decimal_str) {
   87:         parse_from_str(decimal_str.data(), decimal_str.size());
   88:     }
   89:     // Construct from olap engine
   90:     DecimalV2Value(int64_t int_value, int64_t frac_value) {
   91:         from_olap_decimal(int_value, frac_value);
   92:     }
   93: 
   94:     bool from_olap_decimal(int64_t int_value, int64_t frac_value) {
   95:         bool success = true;
   96:         bool is_negative = (int_value < 0 || frac_value < 0);
   97:         if (is_negative) {
```
Lines 100-136: matched function symbol DecimalV2Value
```text
  100:         }
  101: 
  102:         //if (int_value > MAX_INT_VALUE) {
  103:         //    int_value = MAX_INT_VALUE;
  104:         //    success = false;
  105:         //}
  106: 
  107:         if (frac_value > MAX_FRAC_VALUE) {
  108:             frac_value = MAX_FRAC_VALUE;
  109:             success = false;
  110:         }
  111: 
  112:         _value = static_cast<int128_t>(int_value) * ONE_BILLION + frac_value;
  113:         if (is_negative) _value = -_value;
  114: 
  115:         return success;
  116:     }
  117: 
  118:     explicit DecimalV2Value(int128_t int_value) { _value = int_value; }
  119: 
  120:     void set_value(int128_t value) { _value = value; }
  121: 
  122:     DecimalV2Value& assign_from_float(const float float_value) {
  123:         _value = static_cast<int128_t>(float_value * ONE_BILLION);
  124:         return *this;
  125:     }
  126: 
  127:     DecimalV2Value& assign_from_double(const double double_value) {
  128:         _value = static_cast<int128_t>(double_value * ONE_BILLION);
  129:         return *this;
  130:     }
  131: 
  132:     // These cast functions are needed in "functions.cc", which is generated by python script.
  133:     // e.g. "ComputeFunctions::Cast_DecimalV2Value_double()"
  134:     // Discard the scale part
  135:     // ATTN: invoker must make sure no OVERFLOW
  136:     operator int64_t() const { return static_cast<int64_t>(_value / ONE_BILLION); }
```

### 3. `be/src/vec/columns/column_vector.h`
Lines 53-89: matched struct symbol CompareHelper
```text
   53: 
   54: class SipHash;
   55: 
   56: namespace doris {
   57: namespace vectorized {
   58: class Arena;
   59: class ColumnSorter;
   60: } // namespace vectorized
   61: } // namespace doris
   62: 
   63: namespace doris::vectorized {
   64: 
   65: /** Stuff for comparing numbers.
   66:   * Integer values are compared as usual.
   67:   * Floating-point numbers are compared this way that NaNs always end up at the end
   68:   *  (if you don't do this, the sort would not work at all).
   69:   */
   70: template <typename T>
   71: struct CompareHelper {
   72:     static bool less(T a, T b, int /*nan_direction_hint*/) { return a < b; }
   73:     static bool greater(T a, T b, int /*nan_direction_hint*/) { return a > b; }
   74: 
   75:     /** Compares two numbers. Returns a number less than zero, equal to zero, or greater than zero if a < b, a == b, a > b, respectively.
   76:       * If one of the values is NaN, then
   77:       * - if nan_direction_hint == -1 - NaN are considered less than all numbers;
   78:       * - if nan_direction_hint == 1 - NaN are considered to be larger than all numbers;
   79:       * Essentially: nan_direction_hint == -1 says that the comparison is for sorting in descending order.
   80:       */
   81:     static int compare(T a, T b, int /*nan_direction_hint*/) {
   82:         return a > b ? 1 : (a < b ? -1 : 0);
   83:     }
   84: };
   85: 
   86: template <typename T>
   87: struct FloatCompareHelper {
   88:     static bool less(T a, T b, int nan_direction_hint) {
   89:         bool isnan_a = std::isnan(a);
```
Lines 92-128: matched function symbol compare
```text
   92:         if (isnan_a && isnan_b) return false;
   93:         if (isnan_a) return nan_direction_hint < 0;
   94:         if (isnan_b) return nan_direction_hint > 0;
   95: 
   96:         return a < b;
   97:     }
   98: 
   99:     static bool greater(T a, T b, int nan_direction_hint) {
  100:         bool isnan_a = std::isnan(a);
  101:         bool isnan_b = std::isnan(b);
  102: 
  103:         if (isnan_a && isnan_b) return false;
  104:         if (isnan_a) return nan_direction_hint > 0;
  105:         if (isnan_b) return nan_direction_hint < 0;
  106: 
  107:         return a > b;
  108:     }
  109: 
  110:     static int compare(T a, T b, int nan_direction_hint) {
  111:         bool isnan_a = std::isnan(a);
  112:         bool isnan_b = std::isnan(b);
  113:         if (UNLIKELY(isnan_a || isnan_b)) {
  114:             if (isnan_a && isnan_b) return 0;
  115: 
  116:             return isnan_a ? nan_direction_hint : -nan_direction_hint;
  117:         }
  118: 
  119:         return (T(0) < (a - b)) - ((a - b) < T(0));
  120:     }
  121: };
  122: 
  123: template <>
  124: struct CompareHelper<Float32> : public FloatCompareHelper<Float32> {};
  125: template <>
  126: struct CompareHelper<Float64> : public FloatCompareHelper<Float64> {};
  127: 
  128: /** A template for columns that use a simple array to store.
```

### 4. `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
Lines 4-40: matched task/root-cause token
```text
    4: // regarding copyright ownership.  The ASF licenses this file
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
   18: suite("test_mod") {
   19:     def tableName = "test_mod"
   20:     sql "set enable_fold_constant_by_be = false;"
   21:     sql """DROP TABLE IF EXISTS `test_mod`"""
   22:     sql """ CREATE TABLE `test_mod` (
   23:         `k1` int NULL COMMENT "用户id",
   24:         `k2` bigint COMMENT "数据灌入日期时间",
   25:         `k3` int COMMENT "数据灌入日期时间")
   26:         DUPLICATE KEY(`k1`) DISTRIBUTED BY HASH(`k1`)
   27:         PROPERTIES ( "replication_num" = "1" ); """
   28: 
   29:     sql """ insert into `test_mod` values(1,2,3); """
   30:     sql """ insert into `test_mod` values(-2147483648,4,-1); """
   31:     sql """ insert into `test_mod` values(5,-9223372036854775808,-1); """
   32: 
   33:     qt_sql """
   34:         SELECT * from test_mod order by 1;
   35:     """
   36: 
   37:     test {
   38:         sql "select mod(-2147483648,-1); "
   39:         exception "Division of minimal signed number by minus one is an undefined"
   40:     }
```

### 5. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java`
Lines 17-53: matched class symbol Mod
```text
   17: 
   18: package org.apache.doris.nereids.trees.expressions;
   19: 
   20: import org.apache.doris.analysis.ArithmeticExpr.Operator;
   21: import org.apache.doris.nereids.exceptions.UnboundException;
   22: import org.apache.doris.nereids.trees.expressions.functions.AlwaysNullable;
   23: import org.apache.doris.nereids.trees.expressions.functions.PropagateNullLiteral;
   24: import org.apache.doris.nereids.trees.expressions.visitor.ExpressionVisitor;
   25: import org.apache.doris.nereids.types.DecimalV3Type;
   26: 
   27: import com.google.common.base.Preconditions;
   28: import com.google.common.collect.ImmutableList;
   29: 
   30: import java.util.List;
   31: 
   32: /**
   33:  * Mod Expression.
   34:  */
   35: public class Mod extends BinaryArithmetic implements AlwaysNullable, PropagateNullLiteral {
   36: 
   37:     public Mod(Expression left, Expression right) {
   38:         super(ImmutableList.of(left, right), Operator.MOD);
   39:     }
   40: 
   41:     private Mod(List<Expression> children) {
   42:         super(children, Operator.MOD);
   43:     }
   44: 
   45:     @Override
   46:     public Expression withChildren(List<Expression> children) {
   47:         Preconditions.checkArgument(children.size() == 2);
   48:         return new Mod(children);
   49:     }
   50: 
   51:     @Override
   52:     public DecimalV3Type getDataTypeForDecimalV3(DecimalV3Type t1, DecimalV3Type t2) {
   53:         int targetScale = Math.max(t1.getScale(), t2.getScale());
```

### 6. `fe/fe-core/src/main/java/org/apache/doris/plsql/functions/FunctionMisc.java`
Lines 19-55: matched class symbol FunctionMisc
```text
   19: // and modified by Doris
   20: 
   21: package org.apache.doris.plsql.functions;
   22: 
   23: import org.apache.doris.common.AnalysisException;
   24: import org.apache.doris.nereids.PLParser.Expr_func_paramsContext;
   25: import org.apache.doris.nereids.PLParser.Expr_spec_funcContext;
   26: import org.apache.doris.plsql.Conn;
   27: import org.apache.doris.plsql.Exec;
   28: import org.apache.doris.plsql.Var;
   29: import org.apache.doris.plsql.exception.QueryException;
   30: import org.apache.doris.plsql.executor.QueryExecutor;
   31: import org.apache.doris.plsql.executor.QueryResult;
   32: 
   33: import java.util.ArrayList;
   34: import java.util.HashMap;
   35: import java.util.Map;
   36: 
   37: public class FunctionMisc extends BuiltinFunctions {
   38:     public FunctionMisc(Exec e, QueryExecutor queryExecutor) {
   39:         super(e, queryExecutor);
   40:     }
   41: 
   42:     /**
   43:      * Register functions
   44:      */
   45:     @Override
   46:     public void register(BuiltinFunctions f) {
   47:         f.map.put("COALESCE", this::nvl);
   48:         f.map.put("DECODE", this::decode);
   49:         f.map.put("NVL", this::nvl);
   50:         f.map.put("NVL2", this::nvl2);
   51:         f.map.put("PART_COUNT_BY", this::partCountBy);
   52:         f.map.put("MOD", this::modulo);
   53: 
   54:         f.specMap.put("ACTIVITY_COUNT", this::activityCount);
   55:         f.specMap.put("CAST", this::cast);
```
Lines 228-264: matched method symbol modulo
```text
  228:         QueryResult query = queryExecutor.executeQuery(sql.toString(), ctx);
  229:         if (query.error()) {
  230:             evalNullClose(query);
  231:             return;
  232:         }
  233:         int result = 0;
  234:         try {
  235:             while (query.next()) {
  236:                 result++;
  237:             }
  238:         } catch (Exception e) {
  239:             evalNullClose(query);
  240:             return;
  241:         }
  242:         evalInt(result);
  243:         query.close();
  244:     }
  245: 
  246:     public void modulo(Expr_func_paramsContext ctx) {
  247:         if (ctx.func_param().size() == 2) {
  248:             int a = evalPop(ctx.func_param(0).expr()).intValue();
  249:             int b = evalPop(ctx.func_param(1).expr()).intValue();
  250:             evalInt(a % b);
  251:         } else {
  252:             evalNull();
  253:         }
  254:     }
  255: 
  256:     /**
  257:      * PART_COUNT_BY function
  258:      */
  259:     public void partCountBy(Expr_func_paramsContext ctx) {
  260:         int cnt = ctx.func_param().size();
  261:         if (cnt < 1 || exec.getOffline()) {
  262:             return;
  263:         }
  264:         String tabname = evalPop(ctx.func_param(0).expr()).toString();
```

### 7. `pytest/qe/palo2/src/test_query_numeric_function.py`
Lines 18-54: matched function symbol test_query_math_round
```text
   18: # under the License.
   19: 
   20: import sys
   21: sys.path.append("../lib/")
   22: from palo_qe_client import QueryBase
   23: 
   24: table_name = "test"
   25: join_name = "baseall"
   26: 
   27: 
   28: def setup_module():
   29:     """
   30:     init config
   31:     """
   32:     global runner
   33:     runner = QueryBase()
   34:     
   35:     
   36: def test_query_math_round():
   37:     """
   38:     {
   39:     "title": "test_query_numeric_function.test_query_math_round",
   40:     "describe": "test for math function round",
   41:     "tag": "function,p0"
   42:     }
   43:     """
   44:     """
   45:     test for math function round
   46:     """
   47:     line = "select round(k1, -1), round(k2, -1), round(k3, -1), k3, round(k5, -1), round(k8, -1), round(k9, -1) " \
   48:            "from %s where abs(k1%%10) != 5 and abs(k2%%10) != 5 and abs(k3%%10) != 5 and " \
   49:            "abs(abs(k5%%10) - 5) > 0.01 order by k1, k2, k3, k4" % (table_name)
   50:     runner.check(line)
   51:     line = "select round(k1), round(k2), round(k3), round(k5), round(k8), round(k9) \
   52:     		     from %s where abs(k1*10%%10) != 5 and abs(k2*10%%10) != 5 and abs(k3*10%%10) != 5 and abs(abs(k5*10%%10) - 5) > 0.01 \
   53: 		     order by k1, k2, k3, k4" % (table_name)
   54:     runner.check(line)
```
Lines 75-111: matched function symbol test_query_math_abs
```text
   75:     """
   76:     """
   77:     test for math function truncate
   78:     """
   79:     line = "select truncate(k1, -1), truncate(k2, -1), truncate(k3, -1), k3, truncate(k5, -1), truncate(k8, -1), truncate(k9, -1) \
   80:                  from %s where abs(k1%%10) != 5 and abs(k2%%10) != 5 and abs(k3%%10) != 5 and abs(abs(k5%%10) - 5) > 0.01 \
   81:              order by k1, k2, k3, k4" % (table_name)
   82:     runner.check(line)
   83:     line = "select truncate(k1, 0), truncate(k2, 0), truncate(k3, 0), truncate(k5, 0), truncate(k8, 0), truncate(k9, 0) \
   84:                  from %s where abs(k1*10%%10) != 5 and abs(k2*10%%10) != 5 and abs(k3*10%%10) != 5 and abs(abs(k5*10%%10) - 5) > 0.01 \
   85:              order by k1, k2, k3, k4" % (table_name)
   86:     runner.check(line)
   87:     line = "select truncate(k1, 1), truncate(k2, 1), truncate(k3, 1), truncate(k5, 1), truncate(k8, 1), truncate(k9, 1) \
   88:                  from %s where abs(k1*100%%10) != 5 and abs(k2*100%%10) != 5 and abs(k3*100%%10) != 5 and abs(abs(k5*100%%10) - 5) > 0.01 \
   89:              order by k1, k2, k3, k4" % (table_name)
   90:     runner.check(line)
   91: 
   92: 
   93: def test_query_math_abs():
   94:     """
   95:     {
   96:     "title": "test_query_numeric_function.test_query_math_abs",
   97:     "describe": "test for math function abs",
   98:     "tag": "function,p0"
   99:     }
  100:     """
  101:     """
  102:     test for math function abs
  103:     """
  104:     line = "select k1, abs(k2), abs(k5), abs(k8), abs(k9) from %s order by k1, k2, k3, k4" % (table_name)
  105:     runner.check(line)
  106: 
  107:     
  108: def test_query_math_conv():
  109:     """
  110:     {
  111:     "title": "test_query_numeric_function.test_query_math_conv",
```

### 8. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/visitor/ExpressionVisitor.java`
Lines 114-150: matched method symbol visitAggregateFunction
```text
  114: import org.apache.doris.nereids.trees.expressions.literal.NullLiteral;
  115: import org.apache.doris.nereids.trees.expressions.literal.SmallIntLiteral;
  116: import org.apache.doris.nereids.trees.expressions.literal.StringLiteral;
  117: import org.apache.doris.nereids.trees.expressions.literal.StructLiteral;
  118: import org.apache.doris.nereids.trees.expressions.literal.TinyIntLiteral;
  119: import org.apache.doris.nereids.trees.expressions.literal.VarcharLiteral;
  120: 
  121: /**
  122:  * Use the visitor to visit expression and forward to unified method(visitExpression).
  123:  */
  124: public abstract class ExpressionVisitor<R, C>
  125:         implements ScalarFunctionVisitor<R, C>, AggregateFunctionVisitor<R, C>,
  126:         TableValuedFunctionVisitor<R, C>, TableGeneratingFunctionVisitor<R, C>,
  127:         WindowFunctionVisitor<R, C> {
  128: 
  129:     public abstract R visit(Expression expr, C context);
  130: 
  131:     @Override
  132:     public R visitAggregateFunction(AggregateFunction aggregateFunction, C context) {
  133:         return visitBoundFunction(aggregateFunction, context);
  134:     }
  135: 
  136:     public R visitLambda(Lambda lambda, C context) {
  137:         return visit(lambda, context);
  138:     }
  139: 
  140:     @Override
  141:     public R visitScalarFunction(ScalarFunction scalarFunction, C context) {
  142:         return visitBoundFunction(scalarFunction, context);
  143:     }
  144: 
  145:     @Override
  146:     public R visitTableValuedFunction(TableValuedFunction tableValuedFunction, C context) {
  147:         return visitBoundFunction(tableValuedFunction, context);
  148:     }
  149: 
  150:     @Override
```
Lines 162-198: matched method symbol visitComparisonPredicate
```text
  162:     }
  163: 
  164:     public R visitAggregateExpression(AggregateExpression aggregateExpression, C context) {
  165:         return visit(aggregateExpression, context);
  166:     }
  167: 
  168:     public R visitAlias(Alias alias, C context) {
  169:         return visitNamedExpression(alias, context);
  170:     }
  171: 
  172:     public R visitBinaryOperator(BinaryOperator binaryOperator, C context) {
  173:         return visit(binaryOperator, context);
  174:     }
  175: 
  176:     public R visitUnaryOperator(UnaryOperator unaryOperator, C context) {
  177:         return visit(unaryOperator, context);
  178:     }
  179: 
  180:     public R visitComparisonPredicate(ComparisonPredicate cp, C context) {
  181:         return visitBinaryOperator(cp, context);
  182:     }
  183: 
  184:     public R visitEqualTo(EqualTo equalTo, C context) {
  185:         return visitComparisonPredicate(equalTo, context);
  186:     }
  187: 
  188:     public R visitGreaterThan(GreaterThan greaterThan, C context) {
  189:         return visitComparisonPredicate(greaterThan, context);
  190:     }
  191: 
  192:     public R visitGreaterThanEqual(GreaterThanEqual greaterThanEqual, C context) {
  193:         return visitComparisonPredicate(greaterThanEqual, context);
  194:     }
  195: 
  196:     public R visitLessThan(LessThan lessThan, C context) {
  197:         return visitComparisonPredicate(lessThan, context);
  198:     }
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
