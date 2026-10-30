# Doris Agent Context Pack

- Context pack version: `2026-10-27-v1.31-semantic-review-contract`
- Task type: `wrong_result_bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 81208/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-v017-69490-acceptance.Fo3itG/branch-4.0-manifest-replay/runs/issue-51062-modulo-boundary/context-pack/snippets`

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
- Direct-evidence filter active: `True`; weak context trimmed: `23131`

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
- `scalar_function_semantics` weight=`medium`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java`
   - Likely production code inferred from selected tests and path semantics.
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Repeat.java`
   - Likely production code inferred from selected tests and path semantics.
4. `be/src/vec/aggregate_functions/aggregate_function_avg.h`
   - Supporting implementation surface; read after direct rule candidates.
5. `be/src/vec/aggregate_functions/aggregate_function_corr.cpp`
   - Supporting implementation surface; read after direct rule candidates.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java` score=`111.5`
  - production expansion path terms: trees | production expansion symbol terms: catalog, function, functions | matched production symbols: PhysicalStorageLayerAggregate, supportedFunctions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java` score=`104.0`
  - production expansion path terms: trees | production expansion symbol terms: function, functions | matched production symbols: getAggregateFunctions, getAggregateFunctionWithGuardExpr, visitAggregateFunction | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Repeat.java` score=`103.5`
  - production expansion path terms: trees | production expansion symbol terms: expressions, function, functions | matched production symbols: getGroupByExpressions, getCommonGroupingSetExpressions, computeGroupingFunctionsValues, generateVirtualSlotName | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java` score=`103.5`
  - production expansion path terms: trees | production expansion symbol terms: catalog, order, predicates | matched production symbols: LogicalOlapScan, getPartitionPrunablePredicates, withPartitionPrunablePredicates, getScoreOrderKeys, getAnnOrderKeys, withOperativeSlots | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalPartitionTopN.java` score=`103.5`
  - production expansion path terms: trees | production expansion symbol terms: expressions, function, order | matched production symbols: getFunction, getOrderKeys, getExpressions, withPartitionKeysAndOrderKeys | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalOlapScan.java` score=`103.5`
  - production expansion path terms: trees | production expansion symbol terms: catalog, order, predicates | matched production symbols: PhysicalOlapScan, getPartitionPrunablePredicates, getScoreOrderKeys, getAnnOrderKeys, withOperativeSlots | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalPartitionTopN.java` score=`103.5`
  - production expansion path terms: trees | production expansion symbol terms: expressions, function, order | matched production symbols: getFunction, getOrderKeys, getExpressions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateFunctionCommand.java` score=`102.0`
  - production expansion path terms: function, trees | production expansion symbol terms: function, mod | matched production symbols: CreateFunctionCommand, getFunctionBinaryType, analyzeAliasFunction, visitBoundFunction, visitMod, makeFunctionCallExpr | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/use/UseCloudClusterCommand.java` score=`102.0`
  - production expansion path terms: cloud, trees | production expansion symbol terms: catalog, cloud | matched production symbols: UseCloudClusterCommand, getCatalogName, getAuthCatalogName, handleUseCloudClusterCommand | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/NondeterministicFunctionCollector.java` score=`102.0`
  - production expansion path terms: function, trees | production expansion symbol terms: expressions, function | matched production symbols: NondeterministicFunctionCollector, visit | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/rollup/ContainDistinctFunctionRollupHandler.java` score=`96.5`
  - production expansion path terms: function | production expansion symbol terms: function | matched production symbols: ContainDistinctFunctionRollupHandler, canRollup, doRollup | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/DistinctPredicatesRule.java` score=`96.5`
  - production expansion path terms: predicates | production expansion symbol terms: predicates | matched production symbols: DistinctPredicatesRule | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewRule.java` score=`65.5`
  - production expansion symbol terms: catalog, expressions, order, predicates, query_predicates | matched production symbols: rewriteExpression, containsAllWithOrder, predicatesCompensate, getQueryBasedNullRejectCompensationPredicates, getPredicateNullRejectSlots, decideMatchMode | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/AggregateFunction.java` score=`65.0`
  - production expansion path terms: expressions, function, functions, trees | production expansion symbol terms: function, input | matched production symbols: AggregateFunction, withChildren, withDistinctAndChildren, getFunctionParams | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/NotNullableAggregateFunction.java` score=`65.0`
  - production expansion path terms: expressions, function, functions, trees | production expansion symbol terms: function, input | matched production symbols: NotNullableAggregateFunction, resultForEmptyInput | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/NumericArithmetic.java` score=`64.5`
  - production expansion path terms: expressions, functions, numeric, trees | production expansion symbol terms: input, math, numeric | matched production symbols: NumericArithmetic, inputOutOfBound, mathE | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/HighOrderFunction.java` score=`63.0`
  - production expansion path terms: expressions, function, functions, order, trees | production expansion symbol terms: function, order | matched production symbols: HighOrderFunction, getSignatures | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/util/PlanUtils.java` score=`63.0`
  - production expansion symbol terms: catalog, expressions, function, functions, input, predicates | matched production symbols: filter, filterOrSelf, getLogicalScanFromRootPlan, fastGetInputSlots, collect, doCollect | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/ArrayAgg.java` score=`59.0`
  - production expansion path terms: expressions, functions, trees | production expansion symbol terms: function, input | matched production symbols: ArrayAgg, withDistinctAndChildren, getSignatures, resultForEmptyInput | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/BitmapAgg.java` score=`59.0`
  - production expansion path terms: expressions, functions, trees | production expansion symbol terms: function, input | matched production symbols: BitmapAgg, getSignatures, withDistinctAndChildren, resultForEmptyInput | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/BitmapIntersect.java` score=`59.0`
  - production expansion path terms: expressions, functions, trees | production expansion symbol terms: function, input | matched production symbols: BitmapIntersect, getSignatures, resultForEmptyInput | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/BitmapUnion.java` score=`59.0`
  - production expansion path terms: expressions, functions, trees | production expansion symbol terms: function, input | matched production symbols: BitmapUnion, getSignatures, constructRollUp, resultForEmptyInput | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/BitmapUnionCount.java` score=`59.0`
  - production expansion path terms: expressions, functions, trees | production expansion symbol terms: function, input | matched production symbols: BitmapUnionCount, getSignatures, constructRollUp, resultForEmptyInput | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/BitmapUnionInt.java` score=`59.0`
  - production expansion path terms: expressions, functions, trees | production expansion symbol terms: function, input | matched production symbols: BitmapUnionInt, getSignatures, resultForEmptyInput | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/exec/schema_scanner/schema_catalog_meta_cache_stats_scanner.cpp` score=`-71.5`
  - production expansion path terms: catalog | production expansion symbol terms: catalog | matched production symbols: SchemaScanner, SchemaCatalogMetaCacheStatsScanner::start, SchemaCatalogMetaCacheStatsScanner::_get_meta_cache_from_fe | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/schema_scanner/schema_catalog_meta_cache_stats_scanner.h` score=`-71.5`
  - production expansion path terms: catalog | production expansion symbol terms: catalog | matched production symbols: SchemaCatalogMetaCacheStatsScanner | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/tablet_info.h` score=`-70.0`
  - production expansion symbol terms: function, input | matched production symbols: partial_update_input_columns, get_partition_function | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/common/data_gen_functions/vdata_gen_function_inf.h` score=`-65.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: VDataGenFunctionInf | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/common/data_gen_functions/vnumbers_tvf.cpp` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: function | matched production symbols: VDataGenFunctionInf | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/common/data_gen_functions/vnumbers_tvf.h` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: function | matched production symbols: VNumbersTVF | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/distinct_streaming_aggregation_operator.cpp` score=`-69.5`
  - production expansion symbol terms: input | matched production symbols: DistinctStreamingAggOperatorX::need_more_input_data | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/streaming_aggregation_operator.cpp` score=`-69.5`
  - production expansion symbol terms: input | matched production symbols: StreamingAggOperatorX::need_more_input_data | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/table_function_operator.cpp` score=`-64.0`
  - production expansion path terms: function | production expansion symbol terms: function, functions | matched production symbols: TableFunctionLocalState::init, TableFunctionLocalState::_clone_table_function, TableFunctionLocalState::open, TableFunctionLocalState::_find_last_fn_eos_idx, TableFunctionLocalState::_roll_table_functions, TableFunctionLocalState::_is_inner_and_empty | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/pipeline/exec/table_function_operator.h` score=`-71.5`
  - production expansion path terms: function | production expansion symbol terms: function | matched production symbols: TableFunctionOperatorX, TableFunctionLocalState, StatefulOperatorX | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/runtime/descriptors.h` score=`-70.0`
  - production expansion symbol terms: catalog, function | matched production symbols: col_unique_id, jdbc_catalog_id, slots, tuple_descriptors | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/runtime/exec_env.h` score=`-70.0`
  - production expansion symbol terms: function, order | matched production symbols: UserFunctionCache, ready, tracking_memory, get_is_upgrading, user_function_cache | BE runtime/engine candidate lacks runtime/profile/crash evidence

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Repeat.java`
- `be/src/vec/aggregate_functions/aggregate_function_avg.h`
- `be/src/vec/aggregate_functions/aggregate_function_corr.cpp`

### Deferred BE candidates
- `be/src/vec/aggregate_functions/aggregate_function_reader.cpp` score=`45.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: register_aggregate_function_reader_load, register_aggregate_function_replace_reader_load | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_reader.h` score=`45.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: AggregateFunctionSimpleFactory | BE aggregate function surface inferred from aggregate semantics
- `be/src/vec/aggregate_functions/aggregate_function_reader_first_last.h` score=`45.5`
  - Deferred BE runtime/reader/block/runtime_state/vexpr candidate until BE evidence exists. production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: ReaderFunctionFirstData, ReaderFunctionFirstNonNullData, ReaderFunctionLastData, ReaderFunctionLastNonNullData, ReaderFunctionData, FunctionData | BE aggregate function surface inferred from aggregate semantics

## Context files

### 1. `be/src/vec/functions/modulo.cpp`
- score: `384.0` bucket=`primary` priority=`high` source=`root-cause+heuristic`
- reason: Declarative production candidate from be_integer_modulo_boundary. | BE execution/vectorized module inferred. | Token overlap: argument, bevectorized, bevectorized_functions, check, create, division, function, functions, mod, modulo | Exact identifier overlap: mod, modulo | Exact identifier overlap: mod (file content) | semantic path term:function | semantic path term:mod | semantic path term:modulo | semantic symbol term:apply,mod,modulo,pmod
- matched terms: `argument`, `bevectorized`, `bevectorized_functions`, `check`, `create`, `division`, `function`, `functions`, `mod`, `modulo`, `numeric`, `overflow`
- relevant symbols:
  - `function` `throw_if_division_leads_to_FPE` line=41
  - `function` `constexpr` line=44
  - `class` `FunctionMod` line=55
  - `function` `create` line=62
  - `function` `constexpr` line=124
  - `function` `constexpr` line=203
  - `function` `constexpr` line=261
  - `function` `constexpr` line=316
- snippets:
  - lines 23-59: matched function symbol throw_if_division_leads_to_FPE
  - lines 106-142: matched function symbol constexpr
  - lines 185-221: matched function symbol constexpr

### 2. `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
- score: `340.0` bucket=`tests` priority=`high` source=`rule-test-candidate`
- reason: Executable declarative test candidate from be_integer_modulo_boundary. | Token overlap: functions, groovy, math, math_functions, mod, query, query_p0, regression, regression_test_suites_query_p0_sql_functions_math_functions_test_mod_groovy, sql | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:function | semantic path term:math_functions | semantic path term:mod | semantic path term:query | semantic path term:sql | test context preferred for active semantic profile
- matched terms: `functions`, `groovy`, `math`, `math_functions`, `mod`, `p0`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_math_functions_test_mod_groovy`, `sql`, `sql_functions`
- snippets:
  - lines 4-40: matched task/root-cause token

### 3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java`
- score: `280.0` bucket=`supporting` priority=`high` source=`rule-review-context`
- reason: Read-only declarative review context from be_integer_modulo_boundary. | Token overlap: expressions, mod, nereids, trees | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:mod | semantic path term:nereids | semantic symbol term:mod,nullable
- matched terms: `expressions`, `fe`, `mod`, `nereids`, `trees`
- relevant symbols:
  - `class` `Mod` line=35
- snippets:
  - lines 17-53: matched class symbol Mod

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateFunctionCommand.java`
- score: `280.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: add, argument, check, create, function, int, mod, nereids, one, plan | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:function | semantic path term:nereids | semantic symbol term:analyze,mod,plan,rewrite,translate
- matched terms: `add`, `argument`, `check`, `create`, `fe`, `function`, `int`, `mod`, `nereids`, `no`, `one`, `plan`
- relevant symbols:
  - `class` `CreateFunctionCommand` line=123
  - `method` `accept` line=236
  - `method` `computeObjectChecksum` line=372
  - `method` `checkAndReturnDefaultJavaUdfUrl` line=401
  - `method` `checkUdafClass` line=572
  - `class` `to` line=657
  - `method` `checkMethodNonStaticAndPublic` line=662
  - `method` `checkArgumentCount` line=674
- snippets:
  - lines 105-141: matched class symbol CreateFunctionCommand
  - lines 218-254: matched method symbol accept
  - lines 354-390: matched method symbol computeObjectChecksum

### 5. `fe/fe-core/src/main/java/org/apache/doris/plsql/functions/FunctionMisc.java`
- score: `279.5` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: function, functions, modulo | Exact identifier overlap: modulo | Exact identifier overlap: mod, modulo (file content) | semantic path term:function | semantic path term:sql | semantic symbol term:mod,modulo
- matched terms: `fe`, `function`, `functions`, `modulo`
- relevant symbols:
  - `class` `FunctionMisc` line=37
  - `method` `register` line=46
  - `method` `modulo` line=246
- snippets:
  - lines 19-55: matched class symbol FunctionMisc
  - lines 228-264: matched method symbol modulo
  - lines 56-92: matched task/root-cause token

### 6. `pytest/qe/palo2/src/test_query_numeric_function.py`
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

### 7. `fe/fe-core/src/test/java/org/apache/doris/cloud/catalog/CloudColocatePlacementTest.java`
- score: `260.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: add, catalog, changed, cloud, cloud_colocate_placement_test, colocate, create, fe_fe_core_src_test_java_org_apache_doris_cloud_catalog_cloud_colocate_placement_test_java, int, invalid | Exact identifier overlap: modulo | Exact identifier overlap: modulo (file content) | semantic symbol term:mod,modulo,validate
- matched terms: `add`, `catalog`, `changed`, `cloud`, `cloud_colocate_placement_test`, `colocate`, `create`, `fe`, `fe_fe_core_src_test_java_org_apache_doris_cloud_catalog_cloud_colocate_placement_test_java`, `int`, `invalid`, `modulo`
- relevant symbols:
  - `class` `CloudColocatePlacementTest` line=39
  - `method` `testAddAndRemoveOneBackendMovesFarFewerBucketsThanModulo` line=48
  - `method` `testCachePlacementSameForSameBackendSetInDifferentOrder` line=106
  - `method` `testHrwPlacementRejectsInvalidBucketIdxForTest` line=136
  - `method` `testDeadGraceHrwPlacementRejectsInvalidBucketIdx` line=147
  - `method` `testConfigOffUsesLegacyModuloResult` line=160
  - `method` `range` line=173
  - `method` `changedBucketsByHrw` line=181
- snippets:
  - lines 21-57: matched class symbol CloudColocatePlacementTest
  - lines 88-124: matched method symbol testCachePlacementSameForSameBackendSetInDifferentOrder
  - lines 129-165: matched method symbol testDeadGraceHrwPlacementRejectsInvalidBucketIdx

### 8. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/visitor/ExpressionVisitor.java`
- score: `258.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: add, case, cast, comparison, expressions, function, int, integer, mod, nereids | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:nereids | semantic symbol term:mod
- matched terms: `add`, `case`, `cast`, `comparison`, `expressions`, `fe`, `function`, `int`, `integer`, `mod`, `nereids`, `trees`
- relevant symbols:
  - `method` `visitAggregateFunction` line=138
  - `method` `visitScalarFunction` line=147
  - `method` `visitTableValuedFunction` line=156
  - `method` `visitTableGeneratingFunction` line=161
  - `method` `visitWindowFunction` line=166
  - `method` `visitBoundFunction` line=170
  - `method` `visitComparisonPredicate` line=194
  - `method` `visitTinyIntLiteral` line=282
- snippets:
  - lines 120-156: matched method symbol visitAggregateFunction
  - lines 176-212: matched method symbol visitComparisonPredicate
  - lines 264-300: matched method symbol visitTinyIntLiteral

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
Lines 23-59: matched function symbol throw_if_division_leads_to_FPE
```text
   23: #include <cmath>
   24: #include <memory>
   25: #include <utility>
   26: 
   27: #include "runtime/decimalv2_value.h"
   28: #include "runtime/primitive_type.h"
   29: #include "vec/columns/column_decimal.h"
   30: #include "vec/columns/column_vector.h"
   31: #include "vec/core/types.h"
   32: #include "vec/data_types/data_type_decimal.h"
   33: #include "vec/data_types/data_type_number.h"
   34: #include "vec/data_types/number_traits.h"
   35: #include "vec/functions/cast_type_to_either.h"
   36: #include "vec/functions/simple_function_factory.h"
   37: 
   38: namespace doris::vectorized {
   39: 
   40: template <typename A, typename B>
   41: inline void throw_if_division_leads_to_FPE(A a, B b) {
   42:     // http://avva.livejournal.com/2548306.html
   43:     // (-9223372036854775808 % -1) will cause coredump directly, so check this case to throw exception, or maybe could return 0 as result
   44:     if constexpr (IsSignedV<A> && IsSignedV<B>) {
   45:         if (b == -1 && a == std::numeric_limits<A>::min()) {
   46:             throw Exception(ErrorCode::INVALID_ARGUMENT,
   47:                             "Division of minimal signed number by minus one is an undefined "
   48:                             "behavior, {} % {}. ",
   49:                             a, b);
   50:         }
   51:     }
   52: }
   53: 
   54: template <typename Impl>
   55: class FunctionMod : public IFunction {
   56:     static constexpr bool result_is_decimal = Impl::result_is_decimal;
   57:     mutable bool need_replace_null_data_to_default_ = false;
   58: 
   59: public:
```
Lines 106-142: matched function symbol constexpr
```text
  106:             column_result = vector_vector(column_left, column_right, type_left, type_right,
  107:                                           res_data_type, context->check_overflow_for_decimal());
  108:         }
  109:         block.replace_by_position(result, std::move(column_result));
  110:         return Status::OK();
  111:     }
  112: 
  113: private:
  114:     ColumnPtr constant_constant(ColumnPtr column_left, ColumnPtr column_right,
  115:                                 const typename Impl::DataTypeA* type_left,
  116:                                 const typename Impl::DataTypeB* type_right,
  117:                                 DataTypePtr res_data_type, bool check_overflow_for_decimal) const {
  118:         const auto* column_left_ptr = assert_cast<const ColumnConst*>(column_left.get());
  119:         const auto* column_right_ptr = assert_cast<const ColumnConst*>(column_right.get());
  120:         DCHECK(column_left_ptr != nullptr && column_right_ptr != nullptr);
  121: 
  122:         ColumnPtr column_result = nullptr;
  123: 
  124:         if constexpr (result_is_decimal) {
  125:             if constexpr (Impl::DataTypeA::PType == TYPE_DECIMALV2) {
  126:                 if (!cast_type_to_either<DataTypeDecimalV2>(
  127:                             remove_nullable(res_data_type).get(), [&](const auto& type_result) {
  128:                                 auto max_and_multiplier = Impl::get_max_and_multiplier(
  129:                                         type_left, type_right, type_result);
  130: 
  131:                                 typename PrimitiveTypeTraits<Impl::DataTypeA::PType>::CppType
  132:                                         left_tmp;
  133:                                 auto left_src =
  134:                                         column_left_ptr
  135:                                                 ->template get_value<Impl::DataTypeA::PType>();
  136:                                 std::memcpy(&left_tmp, &left_src, sizeof(left_src));
  137:                                 typename PrimitiveTypeTraits<Impl::DataTypeB::PType>::CppType
  138:                                         right_tmp;
  139:                                 auto right_src =
  140:                                         column_right_ptr
  141:                                                 ->template get_value<Impl::DataTypeB::PType>();
  142:                                 std::memcpy(&right_tmp, &right_src, sizeof(right_src));
```

### 2. `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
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
   38:         sql "select mod(-9223372036854775808,-1); "
   39:         exception "Division of minimal signed number by minus one is an undefined"
   40:     }
```

### 3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java`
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
   35: public class Mod extends BinaryArithmetic implements AlwaysNullable, PropagateNullLiteral, NeedSessionVarGuard {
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

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateFunctionCommand.java`
Lines 105-141: matched class symbol CreateFunctionCommand
```text
  105: import java.lang.reflect.Parameter;
  106: import java.net.MalformedURLException;
  107: import java.net.URL;
  108: import java.net.URLClassLoader;
  109: import java.security.MessageDigest;
  110: import java.security.NoSuchAlgorithmException;
  111: import java.util.ArrayList;
  112: import java.util.Arrays;
  113: import java.util.HashMap;
  114: import java.util.HashSet;
  115: import java.util.List;
  116: import java.util.Map;
  117: import java.util.Set;
  118: import java.util.stream.Collectors;
  119: 
  120: /**
  121:  * create a alias or user defined function
  122:  */
  123: public class CreateFunctionCommand extends Command implements ForwardWithSync {
  124:     @Deprecated
  125:     public static final String OBJECT_FILE_KEY = "object_file";
  126:     public static final String FILE_KEY = "file";
  127:     public static final String SYMBOL_KEY = "symbol";
  128:     public static final String PREPARE_SYMBOL_KEY = "prepare_fn";
  129:     public static final String CLOSE_SYMBOL_KEY = "close_fn";
  130:     public static final String MD5_CHECKSUM = "md5";
  131:     public static final String INIT_KEY = "init_fn";
  132:     public static final String UPDATE_KEY = "update_fn";
  133:     public static final String MERGE_KEY = "merge_fn";
  134:     public static final String SERIALIZE_KEY = "serialize_fn";
  135:     public static final String FINALIZE_KEY = "finalize_fn";
  136:     public static final String GET_VALUE_KEY = "get_value_fn";
  137:     public static final String REMOVE_KEY = "remove_fn";
  138:     public static final String BINARY_TYPE = "type";
  139:     public static final String EVAL_METHOD_KEY = "evaluate";
  140:     public static final String CREATE_METHOD_NAME = "create";
  141:     public static final String DESTROY_METHOD_NAME = "destroy";
```
Lines 218-254: matched method symbol accept
```text
  218:                 dbName = ctx.getDatabase();
  219:                 functionName.setDb(dbName);
  220:             }
  221:             Database db = Env.getCurrentInternalCatalog().getDbOrDdlException(dbName);
  222:             db.addFunction(function, ifNotExists);
  223:             if (function.isUDTFunction()) {
  224:                 // all of the table function in doris will have two function
  225:                 // one is the noraml, and another is outer, the different of them is deal with
  226:                 // empty: whether need to insert NULL result value
  227:                 Function outerFunction = function.clone();
  228:                 FunctionName name = outerFunction.getFunctionName();
  229:                 name.setFn(name.getFunction() + "_outer");
  230:                 db.addFunction(outerFunction, ifNotExists);
  231:             }
  232:         }
  233:     }
  234: 
  235:     @Override
  236:     public <R, C> R accept(PlanVisitor<R, C> visitor, C context) {
  237:         return visitor.visitCreateFunctionCommand(this, context);
  238:     }
  239: 
  240:     @Override
  241:     public StmtType stmtType() {
  242:         return StmtType.CREATE;
  243:     }
  244: 
  245:     private void analyze(ConnectContext ctx) throws Exception {
  246:         // https://github.com/apache/doris/issues/17810
  247:         // this error report in P0 test, so we suspect that it is related to concurrency
  248:         // add this change to test it.
  249:         if (Config.use_fuzzy_session_variable) {
  250:             synchronized (CreateFunctionCommand.class) {
  251:                 analyzeCommon(ctx);
  252:                 // check
  253:                 if (isAggregate) {
  254:                     analyzeUdaf();
```

### 5. `fe/fe-core/src/main/java/org/apache/doris/plsql/functions/FunctionMisc.java`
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

### 6. `pytest/qe/palo2/src/test_query_numeric_function.py`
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

### 7. `fe/fe-core/src/test/java/org/apache/doris/cloud/catalog/CloudColocatePlacementTest.java`
Lines 21-57: matched class symbol CloudColocatePlacementTest
```text
   21: import org.apache.doris.catalog.Replica.ReplicaState;
   22: import org.apache.doris.cloud.system.CloudSystemInfoService;
   23: import org.apache.doris.common.Config;
   24: import org.apache.doris.system.Backend;
   25: 
   26: import com.google.common.hash.HashCode;
   27: import com.google.common.hash.Hashing;
   28: import org.junit.jupiter.api.AfterEach;
   29: import org.junit.jupiter.api.Assertions;
   30: import org.junit.jupiter.api.Test;
   31: import org.mockito.Mockito;
   32: 
   33: import java.lang.reflect.InvocationTargetException;
   34: import java.lang.reflect.Method;
   35: import java.util.ArrayList;
   36: import java.util.Arrays;
   37: import java.util.List;
   38: 
   39: public class CloudColocatePlacementTest {
   40:     private final boolean oldEnableCloudColocateConsistentHash = Config.enable_cloud_colocate_consistent_hash;
   41: 
   42:     @AfterEach
   43:     public void tearDown() {
   44:         Config.enable_cloud_colocate_consistent_hash = oldEnableCloudColocateConsistentHash;
   45:     }
   46: 
   47:     @Test
   48:     public void testAddAndRemoveOneBackendMovesFarFewerBucketsThanModulo() {
   49:         long groupId = 100L;
   50:         int bucketNum = 4096;
   51:         long[] originalBeIds = range(1, 16);
   52:         long[] addedBeIds = range(1, 17);
   53:         long[] removedBeIds = range(1, 15);
   54: 
   55:         int hrwAddMoved = changedBucketsByHrw(groupId, bucketNum, originalBeIds, addedBeIds);
   56:         int hrwRemoveMoved = changedBucketsByHrw(groupId, bucketNum, originalBeIds, removedBeIds);
   57:         int moduloAddMoved = changedBucketsByModulo(groupId, bucketNum, originalBeIds, addedBeIds);
```
Lines 88-124: matched method symbol testCachePlacementSameForSameBackendSetInDifferentOrder
```text
   88:         for (int idx = 0; idx < bucketNum; idx++) {
   89:             long original = infoService.getCloudColocateHrwBeIdForTest(groupId, "cluster0",
   90:                     originalBeIds, idx, bucketNum);
   91:             long cached = infoService.getCloudColocateHrwBeIdForTest(groupId, "cluster0",
   92:                     originalBeIds, idx, bucketNum);
   93:             long afterAdd = infoService.getCloudColocateHrwBeIdForTest(groupId, "cluster0",
   94:                     addedBeIds, idx, bucketNum);
   95:             Assertions.assertEquals(original, cached);
   96:             if (original != afterAdd) {
   97:                 changed++;
   98:             }
   99:         }
  100: 
  101:         Assertions.assertTrue(changed > 0, "Changing BE set should invalidate cached placement");
  102:         Assertions.assertTrue(changed < bucketNum / 2, "HRW should not rebuild as modulo-style reshuffle");
  103:     }
  104: 
  105:     @Test
  106:     public void testCachePlacementSameForSameBackendSetInDifferentOrder() {
  107:         CloudSystemInfoService infoService = new CloudSystemInfoService();
  108:         GroupId groupId = new GroupId(1L, 100L);
  109:         List<Long> originalBeIds = Arrays.asList(1L, 2L, 3L);
  110:         List<Long> reorderedBeIds = Arrays.asList(3L, 1L, 2L);
  111:         int bucketNum = 128;
  112: 
  113:         for (int idx = 0; idx < bucketNum; idx++) {
  114:             long original = infoService.getCloudColocateHrwBeIdForTest(groupId, "cluster0",
  115:                     originalBeIds, idx, bucketNum);
  116:             long reordered = infoService.getCloudColocateHrwBeIdForTest(groupId, "cluster0",
  117:                     reorderedBeIds, idx, bucketNum);
  118:             Assertions.assertEquals(original, reordered);
  119:         }
  120:     }
  121: 
  122:     @Test
  123:     public void testCacheEvictedByClusterId() {
  124:         CloudSystemInfoService infoService = new CloudSystemInfoService();
```

### 8. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/visitor/ExpressionVisitor.java`
Lines 120-156: matched method symbol visitAggregateFunction
```text
  120: import org.apache.doris.nereids.trees.expressions.literal.StructLiteral;
  121: import org.apache.doris.nereids.trees.expressions.literal.TimeV2Literal;
  122: import org.apache.doris.nereids.trees.expressions.literal.TimestampTzLiteral;
  123: import org.apache.doris.nereids.trees.expressions.literal.TinyIntLiteral;
  124: import org.apache.doris.nereids.trees.expressions.literal.VarBinaryLiteral;
  125: import org.apache.doris.nereids.trees.expressions.literal.VarcharLiteral;
  126: 
  127: /**
  128:  * Use the visitor to visit expression and forward to unified method(visitExpression).
  129:  */
  130: public abstract class ExpressionVisitor<R, C>
  131:         implements ScalarFunctionVisitor<R, C>, AggregateFunctionVisitor<R, C>,
  132:         TableValuedFunctionVisitor<R, C>, TableGeneratingFunctionVisitor<R, C>,
  133:         WindowFunctionVisitor<R, C> {
  134: 
  135:     public abstract R visit(Expression expr, C context);
  136: 
  137:     @Override
  138:     public R visitAggregateFunction(AggregateFunction aggregateFunction, C context) {
  139:         return visitBoundFunction(aggregateFunction, context);
  140:     }
  141: 
  142:     public R visitLambda(Lambda lambda, C context) {
  143:         return visit(lambda, context);
  144:     }
  145: 
  146:     @Override
  147:     public R visitScalarFunction(ScalarFunction scalarFunction, C context) {
  148:         return visitBoundFunction(scalarFunction, context);
  149:     }
  150: 
  151:     public R visitSearchExpression(SearchExpression searchExpression, C context) {
  152:         return visit(searchExpression, context);
  153:     }
  154: 
  155:     @Override
  156:     public R visitTableValuedFunction(TableValuedFunction tableValuedFunction, C context) {
```
Lines 176-212: matched method symbol visitComparisonPredicate
```text
  176:     }
  177: 
  178:     public R visitSessionVarGuardExpr(SessionVarGuardExpr sessionVarGuardExpr, C context) {
  179:         return visit(sessionVarGuardExpr, context);
  180:     }
  181: 
  182:     public R visitAlias(Alias alias, C context) {
  183:         return visitNamedExpression(alias, context);
  184:     }
  185: 
  186:     public R visitBinaryOperator(BinaryOperator binaryOperator, C context) {
  187:         return visit(binaryOperator, context);
  188:     }
  189: 
  190:     public R visitUnaryOperator(UnaryOperator unaryOperator, C context) {
  191:         return visit(unaryOperator, context);
  192:     }
  193: 
  194:     public R visitComparisonPredicate(ComparisonPredicate cp, C context) {
  195:         return visitBinaryOperator(cp, context);
  196:     }
  197: 
  198:     public R visitEqualTo(EqualTo equalTo, C context) {
  199:         return visitComparisonPredicate(equalTo, context);
  200:     }
  201: 
  202:     public R visitGreaterThan(GreaterThan greaterThan, C context) {
  203:         return visitComparisonPredicate(greaterThan, context);
  204:     }
  205: 
  206:     public R visitGreaterThanEqual(GreaterThanEqual greaterThanEqual, C context) {
  207:         return visitComparisonPredicate(greaterThanEqual, context);
  208:     }
  209: 
  210:     public R visitLessThan(LessThan lessThan, C context) {
  211:         return visitComparisonPredicate(lessThan, context);
  212:     }
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
