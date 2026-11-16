# Doris Agent Context Pack

- Context pack version: `2026-11-09-v1.32-navigation-ranking-separation`
- Task type: `crash_or_memory_bugfix`
- Risk level: `high`
- Patch permission: **investigation_only**
- Context files: 11
- Context payload budget: 70816/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-evolution-s4-20261116/nonregression-restart-v1/nine-case-workspace/runs/issue-64828-integer-division-boundary/context-pack/snippets`

## Task

int_divide of the minimum BIGINT table value by minus one causes the BE to exit with SIGFPE.
SELECT int_divide(min_bigint_column, -1) FROM boundary_values;
BE SIGFPE
exceptional row returns NULL, ordinary rows remain correct, and BE stays healthy

## Agent instructions

1. Do not generate or apply a code patch yet. Use this context to collect missing evidence and narrow the root cause.
2. Collect the top user-code stack frame from ASan/TSan/GDB before patching.
3. Prefer a minimal unit test or reproduction command that triggers the crash.
4. Inspect lifetime, ownership, cancellation, and thread-safety boundaries around the top frame.

## Context budget

- Measurement: `serialized_context_files_json_entries`
- Included files: `11`
- Dropped files: `0`
- Snippet-trimmed files: `0`
- Direct-evidence filter active: `True`; weak context trimmed: `18583`

## Evidence gaps

- `changed_files` status=`missing`
  - No changed files were provided. Planning will be conservative.
- `route_or_pr_check` status=`missing`
  - No route/pr-check JSON was provided.
- `selected_tests` status=`missing`
  - No dynamic selected-tests plan was provided.
- `test_execution` status=`missing`
  - No test-execution-report.json was provided.
- `crash_stack_or_sanitizer` status=`missing`
  - Crash tasks require sanitizer log, core stack, or top user frame.

## Test-to-production expansion

### Extracted SQL hints / suite signals
- `test_arith_functions`

### Active semantic profiles
- `sql_correctness` weight=`medium`
- `optimizer_planning` weight=`medium`
- `execution_engine` weight=`high`
- `crash_memory` weight=`high`
- `performance` weight=`low`
- `sql_analysis` weight=`high`
- `scalar_function_semantics` weight=`medium`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
   - Likely production code inferred from selected tests and path semantics.
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/FillUpMissingSlots.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalGenerate.java`
   - Likely production code inferred from selected tests and path semantics.
4. `be/src/vec/aggregate_functions/aggregate_function_corr.cpp`
   - Supporting implementation surface; read after direct rule candidates.
5. `be/src/vec/aggregate_functions/aggregate_function_min_max.h`
   - Supporting implementation surface; read after direct rule candidates.
6. `be/src/vec/functions/array/function_array_aggregation.cpp`
   - Supporting implementation surface; read after direct rule candidates.
7. `be/src/vec/functions/array/function_array_distinct.cpp`
   - Supporting implementation surface; read after direct rule candidates.
8. `be/src/vec/functions/function_agg_state.h`
   - Supporting implementation surface; read after direct rule candidates.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java` score=`111.0`
  - production expansion path terms: analysis | production expansion symbol terms: analysis, expressions, function, generate | matched production symbols: BindExpression, bindGenerate, visitAggregateFunction, visitUnboundFunction, adjustProjectionAggNullable, bindTableValuedFunction | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/FillUpMissingSlots.java` score=`111.0`
  - production expansion path terms: analysis | production expansion symbol terms: analysis, function, functions, generate | matched production symbols: FillUpMissingSlots, checkWhetherNestedAggregateFunctionsExist, generateAliasForNewOutputSlots | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalGenerate.java` score=`109.5`
  - production expansion path terms: generate, trees | production expansion symbol terms: expressions, function, generate | matched production symbols: LogicalGenerate, getGenerators, withChildren, getExpressions, withGenerators, withGroupExpression | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalGenerate.java` score=`109.5`
  - production expansion path terms: generate, trees | production expansion symbol terms: expressions, function, generate | matched production symbols: PhysicalGenerate, getGenerators, getExpressions, withChildren, withGroupExpression, withPhysicalPropertiesAndStats | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java` score=`104.0`
  - production expansion path terms: trees | production expansion symbol terms: function, functions | matched production symbols: getAggregateFunctions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java` score=`104.0`
  - production expansion path terms: trees | production expansion symbol terms: function, functions | matched production symbols: supportedFunctions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java` score=`103.5`
  - production expansion path terms: analysis | production expansion symbol terms: analysis, function, generate | matched production symbols: BindRelation, needGenerateLogicalAggForRandomDistAggTable, generateAggFunction | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Repeat.java` score=`103.5`
  - production expansion path terms: trees | production expansion symbol terms: expressions, function, generate | matched production symbols: getGroupByExpressions, generateVirtualGroupingIdSlot, generateVirtualSlotByFunction, getCommonGroupingSetExpressions, generateVirtualSlotName | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/NormalizeGenerate.java` score=`102.0`
  - production expansion path terms: analysis, generate | production expansion symbol terms: analysis, generate | matched production symbols: NormalizeGenerate | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/NondeterministicFunctionCollector.java` score=`102.0`
  - production expansion path terms: function, trees | production expansion symbol terms: expressions, function | matched production symbols: NondeterministicFunctionCollector, visit | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/AdjustAggregateNullableForEmptySet.java` score=`96.5`
  - production expansion path terms: analysis | production expansion symbol terms: function | matched production symbols: FunctionReplacer, visitNullableAggregateFunction | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/EliminateDistinctConstant.java` score=`96.5`
  - production expansion path terms: analysis | production expansion symbol terms: analysis | matched production symbols: EliminateDistinctConstant | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/mv/SelectMaterializedIndexWithAggregate.java` score=`66.0`
  - production expansion symbol terms: expressions, function, functions, generate | matched production symbols: aggFuncsDiff, extractAggFunctionAndReplaceSlot, replaceAggFuncInput, checkAggregateFunctions, AggregateFunctionChecker, check | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ExpressionFunctions.java` score=`62.5`
  - production expansion path terms: analysis, functions | production expansion symbol terms: analysis, function, functions | matched production symbols: ExpressionFunctions, getFunction, registerFunctions, invoke, createInvokeArgs, createVariableLengthArgs | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java` score=`58.5`
  - production expansion symbol terms: expressions, function, functions | matched production symbols: normalizeArguments, checkWhetherPushDownMinMax, getHashAggregatePartitionExpressions, tryConvertToMultiDistinct | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/AggregateFunction.java` score=`57.5`
  - production expansion path terms: expressions, function, functions, trees | production expansion symbol terms: function | matched production symbols: AggregateFunction, withChildren, withDistinctAndChildren | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/BitmapFunction.java` score=`57.5`
  - production expansion path terms: expressions, function, functions, trees | production expansion symbol terms: function | matched production symbols: BitmapFunction | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/HllFunction.java` score=`57.5`
  - production expansion path terms: expressions, function, functions, trees | production expansion symbol terms: function | matched production symbols: HllFunction | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/NotNullableAggregateFunction.java` score=`57.5`
  - production expansion path terms: expressions, function, functions, trees | production expansion symbol terms: function | matched production symbols: NotNullableAggregateFunction | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/NullableAggregateFunction.java` score=`57.5`
  - production expansion path terms: expressions, function, functions, trees | production expansion symbol terms: function | matched production symbols: NullableAggregateFunction, withAlwaysNullable | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/OrthogonalBitmapFunction.java` score=`57.5`
  - production expansion path terms: expressions, function, functions, trees | production expansion symbol terms: function | matched production symbols: OrthogonalBitmapFunction, getSignatures | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/SequenceFunction.java` score=`57.5`
  - production expansion path terms: expressions, function, functions, trees | production expansion symbol terms: function | matched production symbols: SequenceFunction | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/StdDevOrVarianceFunction.java` score=`57.5`
  - production expansion path terms: expressions, function, functions, trees | production expansion symbol terms: function | matched production symbols: StdDevOrVarianceFunction | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/AggregateInfo.java` score=`57.0`
  - production expansion path terms: analysis | production expansion symbol terms: analysis, function | matched production symbols: validateGroupingExprs, isSetUsingSetForDistinct, estimateIfUsingSetForDistinct, estimateIfContainsMultiDistinct, getMaterializedAggregateExprs | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/vec/aggregate_functions/aggregate_function_approx_count_distinct.cpp` score=`-9.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: register_aggregate_function_approx_count_distinct | approx_count_distinct downgraded because task asks for exact count distinct | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_approx_count_distinct.h` score=`-9.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: AggregateFunctionApproxCountDistinctData, merge, AggregateFunctionApproxCountDistinct | approx_count_distinct downgraded because task asks for exact count distinct | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_approx_top.h` score=`-9.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: AggregateFunctionApproxTop | approx_count_distinct downgraded because task asks for exact count distinct | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_approx_top_k.cpp` score=`-9.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: register_aggregate_function_approx_top_k | approx_count_distinct downgraded because task asks for exact count distinct | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_approx_top_k.h` score=`-9.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: AggregateFunctionTopKGenericData, AggregateFunctionApproxTopK | approx_count_distinct downgraded because task asks for exact count distinct | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_approx_top_sum.cpp` score=`-9.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: register_aggregate_function_approx_top_sum | approx_count_distinct downgraded because task asks for exact count distinct | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_approx_top_sum.h` score=`-9.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: AggregateFunctionTopKGenericData, AggregateFunctionApproxTopSum | approx_count_distinct downgraded because task asks for exact count distinct | BE aggregate function surface inferred from aggregate semantics
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/ApproxTopK.java` score=`-3.5`
  - production expansion path terms: expressions, functions, trees | production expansion symbol terms: function | matched production symbols: ApproxTopK, withAlwaysNullable, getSignatures | approx_count_distinct downgraded because task asks for exact count distinct | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/ApproxTopSum.java` score=`-3.5`
  - production expansion path terms: expressions, functions, trees | production expansion symbol terms: function | matched production symbols: ApproxTopSum, withAlwaysNullable, getSignatures | approx_count_distinct downgraded because task asks for exact count distinct | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/PercentileApprox.java` score=`-3.5`
  - production expansion path terms: expressions, functions, trees | production expansion symbol terms: function | matched production symbols: PercentileApprox, getSignatures | approx_count_distinct downgraded because task asks for exact count distinct | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/PercentileApproxWeighted.java` score=`-3.5`
  - production expansion path terms: expressions, functions, trees | production expansion symbol terms: function | matched production symbols: PercentileApproxWeighted, getSignatures | approx_count_distinct downgraded because task asks for exact count distinct | semantic supporting candidate

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/FillUpMissingSlots.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalGenerate.java`
- `be/src/vec/aggregate_functions/aggregate_function_corr.cpp`
- `be/src/vec/aggregate_functions/aggregate_function_min_max.h`
- `be/src/vec/functions/array/function_array_aggregation.cpp`
- `be/src/vec/functions/array/function_array_distinct.cpp`
- `be/src/vec/functions/function_agg_state.h`
- `be/src/exprs/math_functions.cpp`
- `be/src/exprs/math_functions.h`
- `be/src/pipeline/exec/table_function_operator.cpp`
- `be/src/vec/functions/functions_multi_string_search.cpp`

### Deferred BE candidates
- None

## Context files

### 1. `regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy`
- score: `380.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL correctness tasks require minimal SQL regression case. | Executable declarative test candidate from be_integer_division_boundary. | Token overlap: arith, arith_functions, functions, groovy, int_divide, nereids, nereids_p0, regression, regression_test_suites_nereids_p0_sql_functions_test_arith_functions_groovy, sql | Exact identifier overlap: int_divide | Exact identifier overlap: int_divide (file content) | semantic path term:function | semantic path term:nereids | semantic path term:sql | test context preferred for active semantic profile
- matched terms: `arith`, `arith_functions`, `functions`, `groovy`, `int_divide`, `nereids`, `nereids_p0`, `p0`, `regression`, `regression_test_suites_nereids_p0_sql_functions_test_arith_functions_groovy`, `sql`, `sql_functions`
- snippets:
  - lines 14-36: matched task/root-cause token

### 2. `be/src/vec/functions/int_div.h`
- score: `95.0` bucket=`primary` priority=`high` source=`root-cause+heuristic`
- reason: Declarative production candidate from be_integer_division_boundary. | BE execution/vectorized module inferred. | Token overlap: bevectorized, bevectorized_functions, divide, function, functions, int | semantic path term:function
- matched terms: `bevectorized`, `bevectorized_functions`, `divide`, `function`, `functions`, `int`
- relevant symbols:
  - `struct` `DivideIntegralImpl` line=33
  - `function` `apply` line=38
- snippets:
  - lines 15-51: matched struct symbol DivideIntegralImpl

### 3. `fe/fe-core/src/main/java/org/apache/doris/analysis/ArithmeticExpr.java`
- score: `254.5` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: analysis, arithmetic, code, function, int, int_divide, integer, sql, table | Exact identifier overlap: int_divide | Exact identifier overlap: int_divide (file content) | semantic path term:analysis | semantic symbol term:analyze
- matched terms: `analysis`, `arithmetic`, `code`, `fe`, `function`, `int`, `int_divide`, `integer`, `sql`, `table`
- relevant symbols:
  - `class` `ArithmeticExpr` line=50
  - `method` `initBuiltins` line=110
  - `method` `toSqlImpl` line=266
  - `method` `toSqlImpl` line=275
  - `method` `castIfHaveSameType` line=337
  - `method` `castUpperInteger` line=346
  - `method` `analyzeNoneDecimalOp` line=364
  - `method` `convertIntToDecimalV3Type` line=422
- snippets:
  - lines 32-68: matched class symbol ArithmeticExpr
  - lines 92-128: matched method symbol initBuiltins
  - lines 248-284: matched method symbol toSqlImpl

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
- score: `199.0` bucket=`primary` priority=`high` source=`test-to-production-expansion`
- reason: test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: analysis | production expansion symbol terms: analysis, expressions, function, generate | matched production symbols: BindExpression, bindGenerate, visitAggregateFunction, visitUnboundFunction, adjustProjectionAggNullable, bindTableValuedFunction | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: analysis, check, expressions, function, generate, nereids, one, plan, process, row | semantic path term:analysis | semantic path term:bind | semantic path term:nereids | semantic symbol term:analyze,bind,nullable,plan,rewrite,sink,slot
- matched terms: `analysis`, `check`, `expressions`, `fe`, `function`, `generate`, `nereids`, `one`, `plan`, `process`, `row`, `rules`
- relevant symbols:
  - `class` `BindExpression` line=133
  - `method` `buildRules` line=137
  - `method` `condition` line=149
  - `method` `bindResultSink` line=217
  - `method` `bindSubqueryAlias` line=237
  - `method` `bindGenerate` line=241
  - `method` `bindOneRowRelation` line=339
  - `method` `bindInlineTable` line=349
- snippets:
  - lines 115-151: matched class symbol BindExpression
  - lines 199-235: matched method symbol bindResultSink
  - lines 321-357: matched method symbol bindOneRowRelation

### 5. `fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/GenerateFunction.java`
- score: `184.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: analysis, check, code, collect, fe_fe_core_src_test_java_org_apache_doris_nereids_rules_analysis_generate_function_java, function, functions, generate, generate_function, int | Exact identifier overlap: int_divide (file content) | semantic path term:analysis | semantic path term:function | semantic path term:nereids | semantic symbol term:nullable,source
- matched terms: `analysis`, `check`, `code`, `collect`, `fe`, `fe_fe_core_src_test_java_org_apache_doris_nereids_rules_analysis_generate_function_java`, `function`, `functions`, `generate`, `generate_function`, `int`, `integer`
- relevant symbols:
  - `class` `GenerateFunction` line=98
  - `method` `isIdenticalSignature` line=256
  - `method` `isNullOrIdenticalSignature` line=260
  - `method` `isImplicitlyCastableSignature` line=264
  - `method` `isArrayFunction` line=268
  - `method` `generate` line=275
  - `method` `generateFunctionsFile` line=304
  - `method` `generateBuiltinFunctionsFile` line=322
- snippets:
  - lines 80-116: matched class symbol GenerateFunction
  - lines 238-274: matched method symbol isIdenticalSignature
  - lines 286-322: matched method symbol generateFunctionsFile

### 6. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/IntegralDivide.java`
- score: `182.5` bucket=`supporting` priority=`high` source=`rule-review-context`
- reason: Read-only declarative review context from be_integer_division_boundary. | Token overlap: arithmetic, divide, expressions, nereids, trees | Exact identifier overlap: int_divide (file content) | semantic path term:nereids | semantic symbol term:nullable
- matched terms: `arithmetic`, `divide`, `expressions`, `fe`, `nereids`, `trees`
- relevant symbols:
  - `class` `IntegralDivide` line=34
- snippets:
  - lines 16-52: matched class symbol IntegralDivide

### 7. `be/src/vec/functions/int_div.cpp`
- score: `178.5` bucket=`supporting` priority=`high` source=`heuristic`
- reason: BE execution/vectorized module inferred. | Token overlap: bevectorized, bevectorized_functions, function, functions, int | Exact identifier overlap: int_divide (file content) | semantic path term:function
- matched terms: `bevectorized`, `bevectorized_functions`, `function`, `functions`, `int`
- relevant symbols:
  - `struct` `NameIntDiv` line=30
  - `function` `register_function_int_div` line=35
- snippets:
  - lines 12-39: matched struct symbol NameIntDiv

### 8. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/FillUpMissingSlots.java`
- score: `177.5` bucket=`primary` priority=`high` source=`test-to-production-expansion`
- reason: test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: analysis | production expansion symbol terms: analysis, function, functions, generate | matched production symbols: FillUpMissingSlots, checkWhetherNestedAggregateFunctionsExist, generateAliasForNewOutputSlots | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: analysis, check, function, functions, generate, nereids, plan, process, rules | semantic path term:analysis | semantic path term:nereids | semantic symbol term:plan,slot,source
- matched terms: `analysis`, `check`, `fe`, `function`, `functions`, `generate`, `nereids`, `plan`, `process`, `rules`
- relevant symbols:
  - `class` `FillUpMissingSlots` line=61
  - `method` `buildRules` line=63
  - `method` `checkWhetherNestedAggregateFunctionsExist` line=378
  - `method` `generateAliasForNewOutputSlots` line=384
  - `interface` `PlanGenerator` line=400
  - `method` `createPlan` line=404
  - `method` `checkSort` line=423
  - `method` `processDistinctProjectWithAggregate` line=450
- snippets:
  - lines 43-79: matched class symbol FillUpMissingSlots
  - lines 360-396: matched method symbol checkWhetherNestedAggregateFunctionsExist
  - lines 405-441: matched method symbol checkSort

### 9. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ArithmeticFunctionBinder.java`
- score: `172.5` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: analysis, arithmetic, function, nereids, rules | Exact identifier overlap: int_divide (file content) | semantic path term:analysis | semantic path term:bind | semantic path term:function | semantic path term:nereids | semantic symbol term:bind
- matched terms: `analysis`, `arithmetic`, `fe`, `function`, `nereids`, `rules`
- relevant symbols:
  - `class` `ArithmeticFunctionBinder` line=41
  - `method` `isBinaryArithmetic` line=59
  - `method` `bindBinaryArithmetic` line=63
- snippets:
  - lines 23-59: matched class symbol ArithmeticFunctionBinder

### 10. `fe/fe-core/src/main/java/org/apache/doris/analysis/AnalyticExpr.java`
- score: `168.5` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: analysis, boundary, check, code, function, int, min, sql, table | Exact identifier overlap: int_divide (file content) | semantic path term:analysis | semantic symbol term:analyze,rewrite
- matched terms: `analysis`, `boundary`, `check`, `code`, `fe`, `function`, `int`, `min`, `sql`, `table`
- relevant symbols:
  - `method` `getFnCall` line=136
  - `method` `hashCode` line=161
  - `method` `isAnalyticFn` line=216
  - `method` `isAggregateFn` line=221
  - `method` `isOffsetFn` line=229
  - `method` `isMinMax` line=237
  - `method` `isRankingFn` line=245
  - `method` `isHllAggFn` line=256
- snippets:
  - lines 118-154: matched method symbol getFnCall
  - lines 198-234: matched method symbol isAnalyticFn
  - lines 238-274: matched method symbol isHllAggFn

### 11. `fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/FunctionTest.java`
- score: `159.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: expressions, fe_fe_core_src_test_java_org_apache_doris_nereids_trees_expressions_function_test_java, function, function_test, nereids, trees | Exact identifier overlap: int_divide (file content) | semantic path term:function | semantic path term:nereids
- matched terms: `expressions`, `fe`, `fe_fe_core_src_test_java_org_apache_doris_nereids_trees_expressions_function_test_java`, `function`, `function_test`, `nereids`, `trees`
- relevant symbols:
  - `class` `FunctionTest` line=43
- snippets:
  - lines 25-61: matched class symbol FunctionTest
  - lines 64-100: matched task/root-cause token
  - lines 119-155: matched task/root-cause token

## Inline snippets

### 1. `regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_arith_functions") {
   19:     sql "SET enable_nereids_planner=true"
   20:     sql "SET enable_fallback_to_original_planner=false"
   21:     sql "use nereids_test_query_db"
   22: 
   23:     test {
   24:         sql 'select add(1, 1), subtract(1, 1), multiply(2, 2), divide(3.0, 2.0), mod(3.0, 1.3)'
   25:         result([[2, 0, 4, 1.50000, 0.4]])
   26:     }
   27:     test {
   28:         sql 'select int_divide(1, 1), bitand(1, 1), bitor(2, 2), bitxor(3.0, 2.0), bitnot(3.0)'
   29:         result([[1, 1, 2, 1L, -4L]])
   30:     }
   31:     test {
   32:         sql 'select add(k1, k2) + subtract(k2, k3) + multiply(k3, k4), cast(divide(k4, k3) + mod(k4, k3) as bigint) from test order by k1 limit 1'
   33:         result([[11022916880, 11902L]])
   34:     }
   35: 
   36:     sql """
```

### 2. `be/src/vec/functions/int_div.h`
Lines 15-51: matched struct symbol DivideIntegralImpl
```text
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: // This file is copied from
   18: // https://github.com/ClickHouse/ClickHouse/blob/master/src/Functions/IntDiv.h
   19: // and modified by Doris
   20: 
   21: #pragma once
   22: 
   23: #include <libdivide.h>
   24: #include <string.h>
   25: 
   26: #include "vec/columns/column_vector.h"
   27: #include "vec/core/types.h"
   28: #include "vec/data_types/number_traits.h"
   29: 
   30: namespace doris::vectorized {
   31: 
   32: template <typename A, typename B>
   33: struct DivideIntegralImpl {
   34:     using ResultType = typename NumberTraits::ResultOfIntegerDivision<A, B>::Type;
   35:     using Traits = NumberTraits::BinaryOperatorTraits<A, B>;
   36: 
   37:     template <typename Result = ResultType>
   38:     static void apply(const typename Traits::ArrayA& a, B b,
   39:                       typename ColumnVector<Result>::Container& c,
   40:                       typename Traits::ArrayNull& null_map) {
   41:         size_t size = c.size();
   42:         UInt8 is_null = b == 0;
   43:         memset(null_map.data(), is_null, size);
   44: 
   45:         if (!is_null) {
   46:             if constexpr (!std::is_floating_point_v<A> && !std::is_same_v<A, Int128> &&
   47:                           !std::is_same_v<A, Int8> && !std::is_same_v<A, UInt8>) {
   48:                 const auto divider = libdivide::divider<A>(A(b));
   49:                 for (size_t i = 0; i < size; i++) {
   50:                     c[i] = a[i] / divider;
   51:                 }
```

### 3. `fe/fe-core/src/main/java/org/apache/doris/analysis/ArithmeticExpr.java`
Lines 32-68: matched class symbol ArithmeticExpr
```text
   32: import org.apache.doris.common.AnalysisException;
   33: import org.apache.doris.common.Config;
   34: import org.apache.doris.common.io.Text;
   35: import org.apache.doris.qe.ConnectContext;
   36: import org.apache.doris.qe.SessionVariable;
   37: import org.apache.doris.thrift.TExprNode;
   38: import org.apache.doris.thrift.TExprNodeType;
   39: import org.apache.doris.thrift.TExprOpcode;
   40: 
   41: import com.google.common.base.Preconditions;
   42: import com.google.common.collect.Lists;
   43: import com.google.gson.annotations.SerializedName;
   44: 
   45: import java.io.DataInput;
   46: import java.io.IOException;
   47: import java.util.List;
   48: import java.util.Objects;
   49: 
   50: public class ArithmeticExpr extends Expr {
   51: 
   52:     enum OperatorPosition {
   53:         BINARY_INFIX,
   54:         UNARY_PREFIX,
   55:         UNARY_POSTFIX,
   56:     }
   57: 
   58:     public enum Operator {
   59:         MULTIPLY("*", "multiply", OperatorPosition.BINARY_INFIX, TExprOpcode.MULTIPLY),
   60:         DIVIDE("/", "divide", OperatorPosition.BINARY_INFIX, TExprOpcode.DIVIDE),
   61:         MOD("%", "mod", OperatorPosition.BINARY_INFIX, TExprOpcode.MOD),
   62:         INT_DIVIDE("DIV", "int_divide", OperatorPosition.BINARY_INFIX, TExprOpcode.INT_DIVIDE),
   63:         ADD("+", "add", OperatorPosition.BINARY_INFIX, TExprOpcode.ADD),
   64:         SUBTRACT("-", "subtract", OperatorPosition.BINARY_INFIX, TExprOpcode.SUBTRACT),
   65:         BITAND("&", "bitand", OperatorPosition.BINARY_INFIX, TExprOpcode.BITAND),
   66:         BITOR("|", "bitor", OperatorPosition.BINARY_INFIX, TExprOpcode.BITOR),
   67:         BITXOR("^", "bitxor", OperatorPosition.BINARY_INFIX, TExprOpcode.BITXOR),
   68:         BITNOT("~", "bitnot", OperatorPosition.UNARY_PREFIX, TExprOpcode.BITNOT),
```
Lines 92-128: matched method symbol initBuiltins
```text
   92:         public OperatorPosition getPos() {
   93:             return pos;
   94:         }
   95: 
   96:         public TExprOpcode getOpcode() {
   97:             return opcode;
   98:         }
   99: 
  100:         public boolean isUnary() {
  101:             return pos == OperatorPosition.UNARY_PREFIX
  102:                     || pos == OperatorPosition.UNARY_POSTFIX;
  103:         }
  104: 
  105:         public boolean isBinary() {
  106:             return pos == OperatorPosition.BINARY_INFIX;
  107:         }
  108:     }
  109: 
  110:     public static void initBuiltins(FunctionSet functionSet) {
  111:         // init vec build function
  112:         for (int i = 0; i < Type.getNumericTypes().size(); i++) {
  113:             Type t1 = Type.getNumericTypes().get(i);
  114:             for (int j = 0; j < Type.getNumericTypes().size(); j++) {
  115:                 Type t2 = Type.getNumericTypes().get(j);
  116: 
  117:                 // For old planner, set enableDecimal256 to false to keep the original behaviour
  118:                 Type retType = Type.getNextNumType(Type.getAssignmentCompatibleType(t1, t2, false, false));
  119:                 NullableMode mode = retType.isDecimalV3() ? NullableMode.CUSTOM : NullableMode.DEPEND_ON_ARGUMENT;
  120:                 functionSet.addBuiltin(ScalarFunction.createBuiltinOperator(
  121:                         Operator.MULTIPLY.getName(), Lists.newArrayList(t1, t2), retType, mode));
  122:                 functionSet.addBuiltin(ScalarFunction.createBuiltinOperator(
  123:                         Operator.ADD.getName(), Lists.newArrayList(t1, t2), retType, mode));
  124:                 functionSet.addBuiltin(ScalarFunction.createBuiltinOperator(
  125:                         Operator.SUBTRACT.getName(), Lists.newArrayList(t1, t2), retType, mode));
  126:             }
  127:         }
  128: 
```

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
Lines 115-151: matched class symbol BindExpression
```text
  115: import org.apache.logging.log4j.LogManager;
  116: import org.apache.logging.log4j.Logger;
  117: import org.jetbrains.annotations.NotNull;
  118: 
  119: import java.util.ArrayList;
  120: import java.util.Collection;
  121: import java.util.List;
  122: import java.util.Map;
  123: import java.util.Optional;
  124: import java.util.Set;
  125: import java.util.function.Consumer;
  126: import java.util.function.Supplier;
  127: import java.util.stream.Collectors;
  128: 
  129: /**
  130:  * BindSlotReference.
  131:  */
  132: @SuppressWarnings("OptionalUsedAsFieldOrParameterType")
  133: public class BindExpression implements AnalysisRuleFactory {
  134:     public static final Logger LOG = LogManager.getLogger(NereidsPlanner.class);
  135: 
  136:     @Override
  137:     public List<Rule> buildRules() {
  138:         /*
  139:          * some rules not only depends on the condition Plan::canBind, for example,
  140:          * BINDING_FILTER_SLOT need transform 'filter(unix_timestamp() > 100)' to
  141:          * 'filter(unix_timestamp() > cast(100 as int))'. there is no any unbound expression
  142:          * in the filter, so the Plan::canBind return false.
  143:          *
  144:          * we need `isAppliedRule` to judge whether a plan is applied to a rule, so need convert
  145:          * the normal rule to `AppliedAwareRule` to read and write the mutable state.
  146:          */
  147:         AppliedAwareRuleCondition ruleCondition = new AppliedAwareRuleCondition() {
  148:             @Override
  149:             protected boolean condition(Rule rule, Plan plan) {
  150:                 if (!rule.getPattern().matchRoot(plan)) {
  151:                     return false;
```
Lines 199-235: matched method symbol bindResultSink
```text
  199:                 // bind callback if not bound or **not run into bind callback yet**.
  200:                 logicalSetOperation().when(LogicalSetOperation::canBind).then(this::bindSetOperation)
  201:             ),
  202:             RuleType.BINDING_GENERATE_SLOT.build(
  203:                 logicalGenerate().when(AbstractPlan::canBind).thenApply(this::bindGenerate)
  204:             ),
  205:             RuleType.BINDING_UNBOUND_TVF_RELATION_FUNCTION.build(
  206:                 unboundTVFRelation().thenApply(this::bindTableValuedFunction)
  207:             ),
  208:             RuleType.BINDING_SUBQUERY_ALIAS_SLOT.build(
  209:                 logicalSubQueryAlias().thenApply(this::bindSubqueryAlias)
  210:             ),
  211:             RuleType.BINDING_RESULT_SINK.build(
  212:                 unboundResultSink().thenApply(this::bindResultSink)
  213:             )
  214:         ).stream().map(ruleCondition).collect(ImmutableList.toImmutableList());
  215:     }
  216: 
  217:     private LogicalResultSink<Plan> bindResultSink(MatchingContext<UnboundResultSink<Plan>> ctx) {
  218:         LogicalSink<Plan> sink = ctx.root;
  219:         if (ctx.connectContext.getState().isQuery()) {
  220:             List<NamedExpression> outputExprs = sink.child().getOutput().stream()
  221:                     .map(NamedExpression.class::cast)
  222:                     .collect(ImmutableList.toImmutableList());
  223:             return new LogicalResultSink<>(outputExprs, sink.child());
  224:         }
  225:         // Should infer column name for expression when query command
  226:         final ImmutableListMultimap.Builder<ExprId, Integer> exprIdToIndexMapBuilder =
  227:                 ImmutableListMultimap.builder();
  228:         List<Slot> childOutput = sink.child().getOutput();
  229:         for (int index = 0; index < childOutput.size(); index++) {
  230:             exprIdToIndexMapBuilder.put(childOutput.get(index).getExprId(), index);
  231:         }
  232:         InferPlanOutputAlias aliasInfer = new InferPlanOutputAlias(childOutput);
  233:         List<NamedExpression> output = aliasInfer.infer(sink.child(), exprIdToIndexMapBuilder.build());
  234:         return new LogicalResultSink<>(output, sink.child());
  235:     }
```

### 5. `fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/GenerateFunction.java`
Lines 80-116: matched class symbol GenerateFunction
```text
   80: import java.io.IOException;
   81: import java.lang.reflect.Field;
   82: import java.lang.reflect.Modifier;
   83: import java.nio.charset.StandardCharsets;
   84: import java.util.Arrays;
   85: import java.util.Collection;
   86: import java.util.Collections;
   87: import java.util.Comparator;
   88: import java.util.Iterator;
   89: import java.util.List;
   90: import java.util.Map;
   91: import java.util.Map.Entry;
   92: import java.util.Optional;
   93: import java.util.Set;
   94: import java.util.TreeMap;
   95: import java.util.function.Supplier;
   96: import java.util.stream.Collectors;
   97: 
   98: public class GenerateFunction {
   99: 
  100:     static final Set<String> unaryArithmeticOperators = Arrays.stream(ArithmeticExpr.Operator.values())
  101:             .filter(ArithmeticExpr.Operator::isUnary)
  102:             .map(Operator::getName)
  103:             .collect(Collectors.toSet());
  104: 
  105:     static final Set<String> binaryArithmeticOperators = Arrays.stream(ArithmeticExpr.Operator.values())
  106:             .filter(ArithmeticExpr.Operator::isBinary)
  107:             .map(Operator::getName)
  108:             .collect(Collectors.toSet());
  109: 
  110:     static final Set<String> binaryComparisonOperators = Arrays.stream(BinaryPredicate.Operator.values())
  111:             .map(BinaryPredicate.Operator::getName)
  112:             .collect(Collectors.toSet());
  113: 
  114:     static final Set<String> binaryCompoundPredicateOperators = ImmutableSet.of("and", "or");
  115: 
  116:     static final Set<String> unaryCompoundPredicateOperators = ImmutableSet.of("not");
```
Lines 238-274: matched method symbol isIdenticalSignature
```text
  238:             new ImmutableSortedSet.Builder(String.CASE_INSENSITIVE_ORDER)
  239:                     .add("min").add("max").add("lead").add("lag")
  240:                     .add("first_value").add("last_value").add("abs")
  241:                     .add("positive").add("negative").build();
  242: 
  243:     private static final ImmutableSet<String> DECIMAL_WIDER_TYPE_SET =
  244:             new ImmutableSortedSet.Builder(String.CASE_INSENSITIVE_ORDER)
  245:                     .add("sum").add("avg").add("multi_distinct_sum").build();
  246: 
  247:     private static final Set<String> onlyUsedInAnalyticFunction = ImmutableSet.of(
  248:             "lag", "lead", "dense_rank", "rank", "row_number", "first_value", "last_value", "first_value_rewrite",
  249:             "ntile"
  250:     );
  251: 
  252:     private static final Set<String> distinctFunctions = ImmutableSet.of(
  253:             "approx_count_distinct", "multi_distinct_count", "multi_distinct_sum", "sum_distinct"
  254:     );
  255: 
  256:     static boolean isIdenticalSignature(String functionName) {
  257:         return functionName.startsWith("castto") || identicalSignatureFunctions.contains(functionName);
  258:     }
  259: 
  260:     static boolean isNullOrIdenticalSignature(String functionName) {
  261:         return nullOrIdenticalSignatureFunctions.contains(functionName);
  262:     }
  263: 
  264:     static boolean isImplicitlyCastableSignature(String functionName) {
  265:         return implicitlyCastableSignatureFunctions.contains(functionName);
  266:     }
  267: 
  268:     static boolean isArrayFunction(Function function) {
  269:         return function.getReturnType().isArrayType() || Arrays.stream(function.getArgs()).anyMatch(Type::isArrayType);
  270:     }
  271: 
  272:     @Test
  273:     @Disabled
  274:     @Developing
```

### 6. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/IntegralDivide.java`
Lines 16-52: matched class symbol IntegralDivide
```text
   16: // under the License.
   17: 
   18: package org.apache.doris.nereids.trees.expressions;
   19: 
   20: import org.apache.doris.analysis.ArithmeticExpr.Operator;
   21: import org.apache.doris.nereids.exceptions.UnboundException;
   22: import org.apache.doris.nereids.trees.expressions.functions.AlwaysNullable;
   23: import org.apache.doris.nereids.trees.expressions.functions.PropagateNullLiteral;
   24: import org.apache.doris.nereids.trees.expressions.visitor.ExpressionVisitor;
   25: 
   26: import com.google.common.base.Preconditions;
   27: import com.google.common.collect.ImmutableList;
   28: 
   29: import java.util.List;
   30: 
   31: /**
   32:  * A DIV B
   33:  */
   34: public class IntegralDivide extends BinaryArithmetic implements AlwaysNullable, PropagateNullLiteral {
   35: 
   36:     public IntegralDivide(Expression left, Expression right) {
   37:         super(ImmutableList.of(left, right), Operator.INT_DIVIDE);
   38:     }
   39: 
   40:     private IntegralDivide(List<Expression> children) {
   41:         super(children, Operator.INT_DIVIDE);
   42:     }
   43: 
   44:     @Override
   45:     public <R, C> R accept(ExpressionVisitor<R, C> visitor, C context) {
   46:         return visitor.visitIntegralDivide(this, context);
   47:     }
   48: 
   49:     // Divide is implemented as a scalar function which return type is always nullable.
   50:     @Override
   51:     public boolean nullable() throws UnboundException {
   52:         return true;
```

### 7. `be/src/vec/functions/int_div.cpp`
Lines 12-39: matched struct symbol NameIntDiv
```text
   12: // software distributed under the License is distributed on an
   13: // "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: // This file is copied from
   18: // https://github.com/ClickHouse/ClickHouse/blob/master/src/Functions/IntDiv.cpp
   19: // and modified by Doris
   20: 
   21: #include "vec/functions/int_div.h"
   22: 
   23: #include <utility>
   24: 
   25: #include "vec/functions/function_binary_arithmetic.h"
   26: #include "vec/functions/simple_function_factory.h"
   27: 
   28: namespace doris::vectorized {
   29: 
   30: struct NameIntDiv {
   31:     static constexpr auto name = "int_divide";
   32: };
   33: using FunctionIntDiv = FunctionBinaryArithmetic<DivideIntegralImpl, NameIntDiv, true>;
   34: 
   35: void register_function_int_div(SimpleFunctionFactory& factory) {
   36:     factory.register_function<FunctionIntDiv>();
   37: }
   38: 
   39: } // namespace doris::vectorized
```

### 8. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/FillUpMissingSlots.java`
Lines 43-79: matched class symbol FillUpMissingSlots
```text
   43: import com.google.common.collect.Lists;
   44: import com.google.common.collect.Maps;
   45: import com.google.common.collect.Sets;
   46: import com.google.common.collect.Streams;
   47: 
   48: import java.util.List;
   49: import java.util.Map;
   50: import java.util.Optional;
   51: import java.util.Set;
   52: import java.util.stream.Collectors;
   53: 
   54: /**
   55:  * Resolve having clause to the aggregation/repeat.
   56:  * need Top to Down to traverse plan,
   57:  * because we need to process FILL_UP_SORT_HAVING_AGGREGATE before FILL_UP_HAVING_AGGREGATE.
   58:  * be aware that when filling up the missing slots, we should exclude outer query's correlated slots.
   59:  * because these correlated slots belong to outer query, so should not try to find them in child node.
   60:  */
   61: public class FillUpMissingSlots implements AnalysisRuleFactory {
   62:     @Override
   63:     public List<Rule> buildRules() {
   64:         return ImmutableList.of(
   65:             RuleType.FILL_UP_SORT_PROJECT.build(
   66:                 logicalSort(logicalProject())
   67:                     .thenApply(ctx -> {
   68:                         LogicalSort<LogicalProject<Plan>> sort = ctx.root;
   69:                         Optional<Scope> outerScope = ctx.cascadesContext.getOuterScope();
   70:                         LogicalProject<Plan> project = sort.child();
   71:                         Set<Slot> projectOutputSet = project.getOutputSet();
   72:                         Set<Slot> notExistedInProject = sort.getOrderKeys().stream()
   73:                                 .map(OrderKey::getExpr)
   74:                                 .map(Expression::getInputSlots)
   75:                                 .flatMap(Set::stream)
   76:                                 .filter(s -> !projectOutputSet.contains(s)
   77:                                         && (!outerScope.isPresent() || !outerScope.get()
   78:                                                 .getCorrelatedSlots().contains(s)))
   79:                                 .collect(Collectors.toSet());
```
Lines 360-396: matched method symbol checkWhetherNestedAggregateFunctionsExist
```text
  360:         }
  361: 
  362:         /**
  363:          * Check whether the two expressions are equivalent.
  364:          * @param source The expression in aggregation.
  365:          * @param expression The expression used to compared to the one in aggregation.
  366:          * @return true if the expressions are equivalent.
  367:          */
  368:         private boolean isEquivalent(Expression source, Expression expression) {
  369:             if (source.equals(expression)) {
  370:                 return true;
  371:             } else if (source instanceof Alias) {
  372:                 Alias alias = (Alias) source;
  373:                 return alias.toSlot().equals(expression) || alias.child().equals(expression);
  374:             }
  375:             return false;
  376:         }
  377: 
  378:         private boolean checkWhetherNestedAggregateFunctionsExist(AggregateFunction aggregateFunction) {
  379:             return aggregateFunction.children()
  380:                     .stream()
  381:                     .anyMatch(child -> child.anyMatch(AggregateFunction.class::isInstance));
  382:         }
  383: 
  384:         private void generateAliasForNewOutputSlots(Expression expression) {
  385:             Expression replacedExpr = ExpressionUtils.replace(expression, outputSubstitutionMap);
  386:             Alias alias = new Alias(replacedExpr);
  387:             newOutputSlots.add(alias);
  388:             substitution.put(expression, alias.toSlot());
  389:         }
  390: 
  391:         public Map<Expression, Slot> getSubstitution() {
  392:             return substitution;
  393:         }
  394: 
  395:         public List<NamedExpression> getNewOutputSlots() {
  396:             return newOutputSlots;
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
