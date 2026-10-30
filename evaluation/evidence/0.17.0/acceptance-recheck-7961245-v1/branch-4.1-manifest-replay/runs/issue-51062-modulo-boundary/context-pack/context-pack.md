# Doris Agent Context Pack

- Context pack version: `2026-10-27-v1.31-semantic-review-contract`
- Task type: `wrong_result_bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 89494/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-v017-69490-acceptance.Fo3itG/branch-4.1-manifest-replay/runs/issue-51062-modulo-boundary/context-pack/snippets`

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
- Direct-evidence filter active: `True`; weak context trimmed: `25181`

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
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalOlapScan.java`
   - Likely production code inferred from selected tests and path semantics.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java` score=`119.0`
  - production expansion path terms: trees | production expansion symbol terms: catalog, function, functions, scan | matched production symbols: PhysicalStorageLayerAggregate, withPhysicalOlapScan, supportedFunctions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java` score=`109.5`
  - production expansion path terms: scan, trees | production expansion symbol terms: catalog, predicates, scan | matched production symbols: LogicalOlapScan, getPartitionPrunablePredicates, withPartitionPrunablePredicates, withGroupExpression, withSelectedPartitionIds, withMaterializedIndexSelected | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalOlapScan.java` score=`109.5`
  - production expansion path terms: scan, trees | production expansion symbol terms: catalog, predicates, scan | matched production symbols: PhysicalOlapScan, getPartitionPrunablePredicates, withGroupExpression, withPhysicalPropertiesAndStats, withOperativeSlots | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java` score=`104.0`
  - production expansion path terms: trees | production expansion symbol terms: function, functions | matched production symbols: getAggregateFunctions, getAggregateFunctionWithGuardExpr, visitAggregateFunction | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/PushDownVirtualColumnsIntoOlapScan.java` score=`103.5`
  - production expansion path terms: scan | production expansion symbol terms: expressions, function, scan | matched production symbols: PushDownVirtualColumnsIntoOlapScan, pushDown, extractRepeatedSubExpressions, collectSubExpressions, containsIndexPushdownFunction, isIndexPushdownFunction | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Repeat.java` score=`103.5`
  - production expansion path terms: trees | production expansion symbol terms: expressions, function, functions | matched production symbols: getGroupByExpressions, getCommonGroupingSetExpressions, computeGroupingFunctionsValues, generateVirtualSlotName | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalGenerate.java` score=`103.5`
  - production expansion path terms: trees | production expansion symbol terms: expressions, function, input | matched production symbols: getGenerators, getExpressions, getInputSlots, withGenerators | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/GetFormatFunctionBinder.java` score=`102.0`
  - production expansion path terms: format, function | production expansion symbol terms: format, function | matched production symbols: GetFormatFunctionBinder, isGetFormatFunction, bind, parseFormatType, validateFormatType | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateFunctionCommand.java` score=`102.0`
  - production expansion path terms: function, trees | production expansion symbol terms: function, mod | matched production symbols: CreateFunctionCommand, defaultVolatility, analyzeVolatility, getFunctionBinaryType, analyzeAliasFunction, visitBoundFunction | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowFunctionsCommand.java` score=`102.0`
  - production expansion path terms: functions, trees | production expansion symbol terms: function, functions | matched production symbols: ShowFunctionsCommand, getInfo, getResultRowSetByFunctions, getFunctions, handleShowFunctions, buildFunctionType | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowTabletStorageFormatCommand.java` score=`102.0`
  - production expansion path terms: format, trees | production expansion symbol terms: cloud, format | matched production symbols: ShowTabletStorageFormatCommand, checkSupportedInCloudMode | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/use/UseCloudClusterCommand.java` score=`102.0`
  - production expansion path terms: cloud, trees | production expansion symbol terms: catalog, cloud | matched production symbols: UseCloudClusterCommand, getCatalogName, getAuthCatalogName, handleUseCloudClusterCommand | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/nereids/util/PlanUtils.java` score=`70.5`
  - production expansion symbol terms: catalog, expressions, function, functions, input, predicates, scan | matched production symbols: filter, filterOrSelf, getLogicalScanFromRootPlan, fastGetInputSlots, collect, doCollect | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/PushDownAggContext.java` score=`66.0`
  - production expansion symbol terms: expressions, function, functions, input | matched production symbols: hasVolatileFunctions, containsVolatileFunction, getAliasMap, getAggFunctions, forOneBranch, getAggFunctionsInputSlots | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/analysis/Expr.java` score=`65.5`
  - production expansion symbol terms: format, function, input, scan, trees | matched production symbols: getFn, treesToThrift, collectList, setFn, findSrcScanSlot, getStringValueForQuery | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewRule.java` score=`65.5`
  - production expansion symbol terms: catalog, expressions, predicates, query_predicates, scan | matched production symbols: rewriteExpression, visitLogicalOlapScan, predicatesCompensate, getQueryBasedNullRejectCompensationPredicates, getPredicateNullRejectSlots, decideMatchMode | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/AggregateFunction.java` score=`65.0`
  - production expansion path terms: expressions, function, functions, trees | production expansion symbol terms: function, input | matched production symbols: AggregateFunction, withChildren, withDistinctAndChildren, getFunctionParams | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/NotNullableAggregateFunction.java` score=`65.0`
  - production expansion path terms: expressions, function, functions, trees | production expansion symbol terms: function, input | matched production symbols: NotNullableAggregateFunction, resultForEmptyInput | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/NumericArithmetic.java` score=`64.5`
  - production expansion path terms: expressions, functions, numeric, trees | production expansion symbol terms: input, math, numeric | matched production symbols: NumericArithmetic, inputOutOfBound, mathE | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/table/ParquetBloomProbe.java` score=`64.5`
  - production expansion path terms: expressions, functions, parquet, trees | production expansion symbol terms: catalog, function, parquet | matched production symbols: ParquetBloomProbe, customSignature, toCatalogFunction | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/table/ParquetFileMetadata.java` score=`64.5`
  - production expansion path terms: expressions, functions, parquet, trees | production expansion symbol terms: catalog, function, parquet | matched production symbols: ParquetFileMetadata, customSignature, toCatalogFunction | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/table/ParquetKvMetadata.java` score=`64.5`
  - production expansion path terms: expressions, functions, parquet, trees | production expansion symbol terms: catalog, function, parquet | matched production symbols: ParquetKvMetadata, customSignature, toCatalogFunction | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/table/ParquetMeta.java` score=`64.5`
  - production expansion path terms: expressions, functions, parquet, trees | production expansion symbol terms: catalog, function, parquet | matched production symbols: ParquetMeta, customSignature, toCatalogFunction | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/ArrayAgg.java` score=`59.0`
  - production expansion path terms: expressions, functions, trees | production expansion symbol terms: function, input | matched production symbols: ArrayAgg, withDistinctAndChildren, getSignatures, resultForEmptyInput | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/exec/common/data_gen_functions/vdata_gen_function_inf.h` score=`-65.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: VDataGenFunctionInf | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/data_gen_functions/vnumbers_tvf.cpp` score=`-58.0`
  - production expansion path terms: cpp, functions | production expansion symbol terms: function, scan | matched production symbols: VDataGenFunctionInf, VNumbersTVF::set_scan_ranges | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/data_gen_functions/vnumbers_tvf.h` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: function | matched production symbols: VNumbersTVF | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/format_ip.cpp` score=`-73.0`
  - production expansion path terms: cpp, format | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/format_ip.h` score=`-71.5`
  - production expansion path terms: format | production expansion symbol terms: format | matched production symbols: format_ipv6 | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/partition_sort_utils.cpp` score=`-71.5`
  - production expansion path terms: cpp | production expansion symbol terms: input | matched production symbols: PartitionBlocks::append_block_by_selector | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/variant_util.cpp` score=`-71.5`
  - production expansion path terms: cpp | production expansion symbol terms: cpp | matched production symbols: apply, operator | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/connector/jni_connector.h` score=`-62.5`
  - production expansion symbol terms: cpp, predicates, scan | matched production symbols: ScanPredicate, constexpr, write | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/es/es_scan_reader.cpp` score=`-65.5`
  - production expansion path terms: cpp, scan | production expansion symbol terms: scan | matched production symbols: ESScanReader::get_next | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/operator/aggregation_sink_operator.cpp` score=`-71.0`
  - production expansion path terms: cpp | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/operator/aggregation_source_operator.cpp` score=`-71.0`
  - production expansion path terms: cpp | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/operator/analytic_sink_operator.cpp` score=`-71.5`
  - production expansion path terms: cpp | production expansion symbol terms: input | matched production symbols: AnalyticSinkOperatorX::sink_impl, AnalyticSinkOperatorX::_add_input_block | BE runtime/engine candidate lacks runtime/profile/crash evidence

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalOlapScan.java`

### Deferred BE candidates
- None

## Context files

### 1. `be/src/exprs/function/modulo.cpp`
- score: `384.0` bucket=`primary` priority=`high` source=`root-cause+heuristic`
- reason: Declarative production candidate from be_integer_modulo_boundary. | BE execution/vectorized module inferred. | Token overlap: argument, check, cpp, create, division, function, mod, modulo, numeric, overflow | Exact identifier overlap: mod, modulo | Exact identifier overlap: mod (file content) | semantic path term:function | semantic path term:mod | semantic path term:modulo | semantic symbol term:apply,mod,modulo,pmod
- matched terms: `argument`, `check`, `cpp`, `create`, `division`, `function`, `mod`, `modulo`, `numeric`, `overflow`, `result`, `return`
- relevant symbols:
  - `function` `throw_if_division_leads_to_FPE` line=42
  - `function` `constexpr` line=45
  - `class` `FunctionMod` line=56
  - `function` `create` line=63
  - `function` `constexpr` line=125
  - `function` `constexpr` line=204
  - `function` `constexpr` line=262
  - `function` `constexpr` line=317
- snippets:
  - lines 24-60: matched function symbol throw_if_division_leads_to_FPE
  - lines 107-143: matched function symbol constexpr
  - lines 186-222: matched function symbol constexpr

### 2. `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
- score: `340.0` bucket=`tests` priority=`high` source=`rule-test-candidate`
- reason: Executable declarative test candidate from be_integer_modulo_boundary. | Token overlap: functions, groovy, math, math_functions, mod, query, query_p0, regression, regression_test_suites_query_p0_sql_functions_math_functions_test_mod_groovy, sql | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:function | semantic path term:math_functions | semantic path term:mod | semantic path term:query | semantic path term:sql | test context preferred for active semantic profile
- matched terms: `functions`, `groovy`, `math`, `math_functions`, `mod`, `p0`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_math_functions_test_mod_groovy`, `sql`, `sql_functions`
- snippets:
  - lines 4-40: matched task/root-cause token

### 3. `be/test/format_v2/parquet/parquet_scan_test.cpp`
- score: `346.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: Prefer fast BE unit tests before heavier regression. | Token overlap: be_test_format_v2_parquet_parquet_scan_test_cpp, case, comparison, cpp, create, format, format_v2, function, int, mod | Exact identifier overlap: mod | Exact identifier overlap: mod, modulo (file content) | test context preferred for active semantic profile | semantic symbol term:mod,nullable,profile
- matched terms: `be_test_format_v2_parquet_parquet_scan_test_cpp`, `case`, `comparison`, `cpp`, `create`, `format`, `format_v2`, `function`, `int`, `mod`, `parquet`, `parquet_scan_test`
- relevant symbols:
  - `function` `field_projection` line=105
  - `function` `create_null_conjunct` line=684
  - `function` `create_string_null_conjunct` line=707
  - `function` `create_int32_mod_greater_than_conjunct` line=711
  - `function` `create_and_conjunct` line=778
  - `function` `create_int32_direct_greater_conjunct` line=819
  - `function` `wrap_runtime_filter` line=834
  - `function` `expect_fixed_comparison_raw_eligible` line=1055
- snippets:
  - lines 87-123: matched function symbol field_projection
  - lines 666-702: matched function symbol create_null_conjunct
  - lines 760-796: matched function symbol create_and_conjunct

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateFunctionCommand.java`
- score: `284.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: add, argument, check, create, function, int, mod, nereids, one, plan | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:function | semantic path term:nereids | semantic symbol term:analyze,mod,plan,rewrite,translate,validate
- matched terms: `add`, `argument`, `check`, `create`, `fe`, `function`, `int`, `mod`, `nereids`, `no`, `one`, `plan`
- relevant symbols:
  - `class` `CreateFunctionCommand` line=128
  - `method` `accept` line=251
  - `method` `defaultVolatility` line=386
  - `method` `analyzeVolatility` line=390
  - `method` `checkUdfSupportedTypes` line=421
  - `method` `checkUdfSupportedType` line=432
  - `method` `computeObjectChecksum` line=462
  - `method` `checkAndReturnDefaultJavaUdfUrl` line=491
- snippets:
  - lines 110-146: matched class symbol CreateFunctionCommand
  - lines 233-269: matched method symbol accept
  - lines 368-404: matched method symbol defaultVolatility

### 5. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java`
- score: `280.0` bucket=`supporting` priority=`high` source=`rule-review-context`
- reason: Read-only declarative review context from be_integer_modulo_boundary. | Token overlap: expressions, mod, nereids, trees | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:mod | semantic path term:nereids | semantic symbol term:mod,nullable
- matched terms: `expressions`, `fe`, `mod`, `nereids`, `trees`
- relevant symbols:
  - `class` `Mod` line=35
- snippets:
  - lines 17-53: matched class symbol Mod

### 6. `fe/fe-core/src/main/java/org/apache/doris/plsql/functions/FunctionMisc.java`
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

### 8. `fe/fe-core/src/test/java/org/apache/doris/cloud/catalog/CloudColocatePlacementTest.java`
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

### 9. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/visitor/ExpressionVisitor.java`
- score: `258.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: add, case, cast, comparison, expressions, function, int, integer, mod, nereids | Exact identifier overlap: mod | Exact identifier overlap: mod (file content) | semantic path term:nereids | semantic symbol term:mod
- matched terms: `add`, `case`, `cast`, `comparison`, `expressions`, `fe`, `function`, `int`, `integer`, `mod`, `nereids`, `trees`
- relevant symbols:
  - `method` `visitAggregateFunction` line=139
  - `method` `visitScalarFunction` line=148
  - `method` `visitTableValuedFunction` line=157
  - `method` `visitTableGeneratingFunction` line=162
  - `method` `visitWindowFunction` line=167
  - `method` `visitBoundFunction` line=171
  - `method` `visitComparisonPredicate` line=195
  - `method` `visitTinyIntLiteral` line=287
- snippets:
  - lines 121-157: matched method symbol visitAggregateFunction
  - lines 177-213: matched method symbol visitComparisonPredicate
  - lines 269-305: matched method symbol visitTinyIntLiteral

### 10. `fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/ExpectedInputTypesTest.java`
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

### 11. `pytest/qe/palo2/src/test_query_predicates.py`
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

## Inline snippets

### 1. `be/src/exprs/function/modulo.cpp`
Lines 24-60: matched function symbol throw_if_division_leads_to_FPE
```text
   24: #include <memory>
   25: #include <utility>
   26: 
   27: #include "core/column/column_decimal.h"
   28: #include "core/column/column_vector.h"
   29: #include "core/data_type/data_type_decimal.h"
   30: #include "core/data_type/data_type_number.h"
   31: #include "core/data_type/number_traits.h"
   32: #include "core/data_type/primitive_type.h"
   33: #include "core/types.h"
   34: #include "core/value/decimalv2_value.h"
   35: #include "exprs/function/cast_type_to_either.h"
   36: #include "exprs/function/fmod_fast.h"
   37: #include "exprs/function/simple_function_factory.h"
   38: 
   39: namespace doris {
   40: 
   41: template <typename A, typename B>
   42: inline void throw_if_division_leads_to_FPE(A a, B b) {
   43:     // http://avva.livejournal.com/2548306.html
   44:     // (-9223372036854775808 % -1) will cause coredump directly, so check this case to throw exception, or maybe could return 0 as result
   45:     if constexpr (IsSignedV<A> && IsSignedV<B>) {
   46:         if (b == -1 && a == std::numeric_limits<A>::min()) {
   47:             throw Exception(ErrorCode::INVALID_ARGUMENT,
   48:                             "Division of minimal signed number by minus one is an undefined "
   49:                             "behavior, {} % {}. ",
   50:                             a, b);
   51:         }
   52:     }
   53: }
   54: 
   55: template <typename Impl>
   56: class FunctionMod : public IFunction {
   57:     static constexpr bool result_is_decimal = Impl::result_is_decimal;
   58:     mutable bool need_replace_null_data_to_default_ = false;
   59: 
   60: public:
```
Lines 107-143: matched function symbol constexpr
```text
  107:             column_result = vector_vector(column_left, column_right, type_left, type_right,
  108:                                           res_data_type, context->check_overflow_for_decimal());
  109:         }
  110:         block.replace_by_position(result, std::move(column_result));
  111:         return Status::OK();
  112:     }
  113: 
  114: private:
  115:     ColumnPtr constant_constant(ColumnPtr column_left, ColumnPtr column_right,
  116:                                 const typename Impl::DataTypeA* type_left,
  117:                                 const typename Impl::DataTypeB* type_right,
  118:                                 DataTypePtr res_data_type, bool check_overflow_for_decimal) const {
  119:         const auto* column_left_ptr = assert_cast<const ColumnConst*>(column_left.get());
  120:         const auto* column_right_ptr = assert_cast<const ColumnConst*>(column_right.get());
  121:         DCHECK(column_left_ptr != nullptr && column_right_ptr != nullptr);
  122: 
  123:         ColumnPtr column_result = nullptr;
  124: 
  125:         if constexpr (result_is_decimal) {
  126:             if constexpr (Impl::DataTypeA::PType == TYPE_DECIMALV2) {
  127:                 if (!cast_type_to_either<DataTypeDecimalV2>(
  128:                             remove_nullable(res_data_type).get(), [&](const auto& type_result) {
  129:                                 auto max_and_multiplier = Impl::get_max_and_multiplier(
  130:                                         type_left, type_right, type_result);
  131: 
  132:                                 typename PrimitiveTypeTraits<Impl::DataTypeA::PType>::CppType
  133:                                         left_tmp;
  134:                                 auto left_src =
  135:                                         column_left_ptr
  136:                                                 ->template get_value<Impl::DataTypeA::PType>();
  137:                                 std::memcpy(&left_tmp, &left_src, sizeof(left_src));
  138:                                 typename PrimitiveTypeTraits<Impl::DataTypeB::PType>::CppType
  139:                                         right_tmp;
  140:                                 auto right_src =
  141:                                         column_right_ptr
  142:                                                 ->template get_value<Impl::DataTypeB::PType>();
  143:                                 std::memcpy(&right_tmp, &right_src, sizeof(right_src));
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

### 3. `be/test/format_v2/parquet/parquet_scan_test.cpp`
Lines 87-123: matched function symbol field_projection
```text
   87: TEST(ParquetScanTypeCompatibilityTest, IgnoresOnlyNestedNullability) {
   88:     const auto int_type = std::make_shared<DataTypeInt32>();
   89:     const auto string_type = std::make_shared<DataTypeString>();
   90:     const auto reader_type = std::make_shared<DataTypeStruct>(
   91:             DataTypes {make_nullable(int_type), make_nullable(string_type)},
   92:             Strings {"field", "another_field"});
   93:     const auto block_type = make_nullable(std::make_shared<DataTypeStruct>(
   94:             DataTypes {int_type, string_type}, Strings {"field", "another_field"}));
   95: 
   96:     EXPECT_TRUE(format::parquet::detail::types_equal_ignoring_nested_nullability(reader_type,
   97:                                                                                  block_type));
   98: 
   99:     const auto incompatible_type = make_nullable(std::make_shared<DataTypeStruct>(
  100:             DataTypes {int_type, int_type}, Strings {"field", "another_field"}));
  101:     EXPECT_FALSE(format::parquet::detail::types_equal_ignoring_nested_nullability(
  102:             reader_type, incompatible_type));
  103: }
  104: 
  105: format::LocalColumnIndex field_projection(int32_t column_id) {
  106:     return format::LocalColumnIndex {.index = column_id};
  107: }
  108: 
  109: const ColumnInt32& int32_data_column(const IColumn& column) {
  110:     if (const auto* nullable_column = check_and_get_column<ColumnNullable>(&column)) {
  111:         return assert_cast<const ColumnInt32&>(nullable_column->get_nested_column());
  112:     }
  113:     return assert_cast<const ColumnInt32&>(column);
  114: }
  115: 
  116: const ColumnInt64& int64_data_column(const IColumn& column) {
  117:     if (const auto* nullable_column = check_and_get_column<ColumnNullable>(&column)) {
  118:         return assert_cast<const ColumnInt64&>(nullable_column->get_nested_column());
  119:     }
  120:     return assert_cast<const ColumnInt64&>(column);
  121: }
  122: 
  123: const ColumnString& string_data_column(const IColumn& column) {
```
Lines 666-702: matched function symbol create_null_conjunct
```text
  666:     const auto result_type = make_nullable(std::make_shared<DataTypeUInt8>());
  667:     TExprNode node;
  668:     node.__set_node_type(TExprNodeType::IN_PRED);
  669:     node.__set_type(result_type->to_thrift());
  670:     node.__set_num_children(static_cast<int16_t>(values.size() + 1));
  671:     node.__set_is_nullable(true);
  672:     TInPredicate in_predicate;
  673:     in_predicate.__set_is_not_in(is_not_in);
  674:     node.__set_in_predicate(in_predicate);
  675:     auto root = VInPredicate::create_shared(node);
  676:     root->add_child(VSlotRef::create_shared(column_id, column_id, -1, make_nullable(data_type),
  677:                                             "floating_key"));
  678:     for (const auto& value : values) {
  679:         root->add_child(VLiteral::create_shared(data_type, value));
  680:     }
  681:     return VExprContext::create_shared(std::move(root));
  682: }
  683: 
  684: VExprContextSPtr create_null_conjunct(int column_id, const DataTypePtr& data_type, bool is_null) {
  685:     const auto nullable_type = make_nullable(remove_nullable(data_type));
  686:     const auto result_type = std::make_shared<DataTypeUInt8>();
  687:     const std::string function_name = is_null ? "is_null_pred" : "is_not_null_pred";
  688:     TFunctionName fn_name;
  689:     fn_name.__set_function_name(function_name);
  690:     TFunction fn;
  691:     fn.__set_name(fn_name);
  692:     fn.__set_binary_type(TFunctionBinaryType::BUILTIN);
  693:     fn.__set_arg_types({nullable_type->to_thrift()});
  694:     fn.__set_ret_type(result_type->to_thrift());
  695:     fn.__set_has_var_args(false);
  696:     TExprNode node;
  697:     node.__set_node_type(TExprNodeType::FUNCTION_CALL);
  698:     node.__set_type(result_type->to_thrift());
  699:     node.__set_fn(fn);
  700:     node.__set_num_children(1);
  701:     node.__set_is_nullable(false);
  702:     auto root = VectorizedFnCall::create_shared(node);
```

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateFunctionCommand.java`
Lines 110-146: matched class symbol CreateFunctionCommand
```text
  110: import java.net.MalformedURLException;
  111: import java.net.URL;
  112: import java.net.URLClassLoader;
  113: import java.security.MessageDigest;
  114: import java.security.NoSuchAlgorithmException;
  115: import java.util.ArrayList;
  116: import java.util.Arrays;
  117: import java.util.HashMap;
  118: import java.util.HashSet;
  119: import java.util.List;
  120: import java.util.Map;
  121: import java.util.Set;
  122: import java.util.regex.Pattern;
  123: import java.util.stream.Collectors;
  124: 
  125: /**
  126:  * create a alias or user defined function
  127:  */
  128: public class CreateFunctionCommand extends Command implements ForwardWithSync {
  129:     @Deprecated
  130:     public static final String OBJECT_FILE_KEY = "object_file";
  131:     public static final String FILE_KEY = "file";
  132:     public static final String SYMBOL_KEY = "symbol";
  133:     public static final String PREPARE_SYMBOL_KEY = "prepare_fn";
  134:     public static final String CLOSE_SYMBOL_KEY = "close_fn";
  135:     public static final String MD5_CHECKSUM = "md5";
  136:     public static final String INIT_KEY = "init_fn";
  137:     public static final String UPDATE_KEY = "update_fn";
  138:     public static final String MERGE_KEY = "merge_fn";
  139:     public static final String SERIALIZE_KEY = "serialize_fn";
  140:     public static final String FINALIZE_KEY = "finalize_fn";
  141:     public static final String GET_VALUE_KEY = "get_value_fn";
  142:     public static final String REMOVE_KEY = "remove_fn";
  143:     public static final String BINARY_TYPE = "type";
  144:     public static final String EVAL_METHOD_KEY = "evaluate";
  145:     public static final String CREATE_METHOD_NAME = "create";
  146:     public static final String DESTROY_METHOD_NAME = "destroy";
```
Lines 233-269: matched method symbol accept
```text
  233:                 dbName = ctx.getDatabase();
  234:                 functionName.setDb(dbName);
  235:             }
  236:             Database db = Env.getCurrentInternalCatalog().getDbOrDdlException(dbName);
  237:             db.addFunction(function, ifNotExists);
  238:             if (function.isUDTFunction()) {
  239:                 // all of the table function in doris will have two function
  240:                 // one is the noraml, and another is outer, the different of them is deal with
  241:                 // empty: whether need to insert NULL result value
  242:                 Function outerFunction = function.clone();
  243:                 FunctionName name = outerFunction.getFunctionName();
  244:                 name.setFn(name.getFunction() + "_outer");
  245:                 db.addFunction(outerFunction, ifNotExists);
  246:             }
  247:         }
  248:     }
  249: 
  250:     @Override
  251:     public <R, C> R accept(PlanVisitor<R, C> visitor, C context) {
  252:         return visitor.visitCreateFunctionCommand(this, context);
  253:     }
  254: 
  255:     @Override
  256:     public StmtType stmtType() {
  257:         return StmtType.CREATE;
  258:     }
  259: 
  260:     private void analyze(ConnectContext ctx) throws Exception {
  261:         // https://github.com/apache/doris/issues/17810
  262:         // this error report in P0 test, so we suspect that it is related to concurrency
  263:         // add this change to test it.
  264:         if (Config.use_fuzzy_session_variable) {
  265:             synchronized (CreateFunctionCommand.class) {
  266:                 analyzeCommon(ctx);
  267:                 // check
  268:                 if (isAggregate) {
  269:                     analyzeUdaf();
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

### 8. `fe/fe-core/src/test/java/org/apache/doris/cloud/catalog/CloudColocatePlacementTest.java`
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

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
