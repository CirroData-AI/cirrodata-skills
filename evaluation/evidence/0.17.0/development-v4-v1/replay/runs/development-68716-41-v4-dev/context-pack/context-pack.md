# Doris Agent Context Pack

- Context pack version: `2026-10-27-v1.31-semantic-review-contract`
- Task type: `wrong_result_bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 71678/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-v017-v4-development.SCk75s/replay/runs/development-68716-41-v4-dev/context-pack/snippets`

## Task

substring_index with negative count and a self-overlapping delimiter returns different values for literal and column arguments in FE constant folding versus BE execution. 4.1.4 (reported); static replay targets exact 4.1.4.1 source commit; runtime applicability unconfirmed CREATE TABLE t(id INT, s1 STRING, s2 STRING)   DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES('replication_num' = '1'); INSERT INTO t VALUES (1, 'aaa', 'aa');  SET enable_sql_cache = false; SELECT substring_index('aaa', 'aa', -1) AS fe, substring_index(s1, s2, -1) AS be FROM t; SET debug_skip_fold_constant = true; SELECT substring_index('aaa', 'aa', -1); FE literal call returns 'a'; column call and debug_skip_fold_constant=true return the empty string. Same function arguments should have consistent results for literal folding and column execution; intended delimiter semantics require review.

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
- Direct-evidence filter active: `True`; weak context trimmed: `15248`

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
- `test_substring_index_columns`
- `test_string_function`
- `test_hash_function`
- `unique_aggregate_key_hash_check`
- `test_substring_index`
- `fold_constant_string_arithmatic`
- `test_backup_store_with_db_properties`

### Active semantic profiles
- `sql_correctness` weight=`high`
- `optimizer_planning` weight=`medium`
- `aggregate_semantics` weight=`high`
- `execution_engine` weight=`low`
- `performance` weight=`low`
- `load_ingestion` weight=`high`
- `sql_analysis` weight=`high`
- `backup_restore` weight=`medium`
- `scalar_function_semantics` weight=`medium`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java`
   - Likely production code inferred from selected tests and path semantics.
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java`
   - Likely production code inferred from selected tests and path semantics.
4. `fe/fe-common/src/main/java/org/apache/doris/common/io/Roaring64Map.java`
   - Supporting implementation surface; read after direct rule candidates.
5. `fe/fe-common/src/main/java/org/apache/doris/common/io/Hll.java`
   - Supporting implementation surface; read after direct rule candidates.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java` score=`149.0`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, check, expression, function, functions, index, key, unique | matched production symbols: AggregateStrategies, enablePushDownMinMaxOnUnique, isUniqueKeyTable, enablePushDownCountOnIndex, checkSlotInOrExpression, checkIsNullExpr | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java` score=`138.0`
  - production expansion path terms: constant, expression, fold | production expansion symbol terms: check, constant, expression, fold, function, key | matched production symbols: FoldConstantRuleOnFE, evaluate, buildListeners, buildRules, rewrite, visitSlot | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java` score=`132.5`
  - production expansion path terms: aggregate, hash | production expansion symbol terms: aggregate, expression, hash, properties, unique | matched production symbols: PhysicalHashAggregate, getGroupByExpressions, getOutputExpressions, getOutputs, getPartitionExpressions, getAggregateParam | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalAggregate.java` score=`126.5`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, expression, hash, index, unique | matched production symbols: LogicalAggregate, getGroupByExpressions, getOutputExpressions, getOutputExpression, getExpressions, getPartitionExpressions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java` score=`126.5`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, expression, function, functions, properties | matched production symbols: PhysicalStorageLayerAggregate, withPhysicalOlapScan, withGroupExpression, withGroupExprLogicalPropChildren, withPhysicalPropertiesAndStats, supportedFunctions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java` score=`126.0`
  - production expansion path terms: expression | production expansion symbol terms: aggregate, check, columns, expression, function, unique | matched production symbols: BindExpression, coerceIcebergMergeOutput, coerceToColumn, bindHavingAggregate, visitAggregateFunction, visitUnboundFunction | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/OneRangePartitionEvaluator.java` score=`126.0`
  - production expansion path terms: expression | production expansion symbol terms: check, constant, expression, fold, function, key | matched production symbols: evaluate, visit, evaluateChildrenThenThis, replaceExprRange, toNereidsLiterals, toSingleNereidsLiteral | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewAggregateRule.java` score=`119.0`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, check, expression, function | matched production symbols: AbstractMaterializedViewAggregateRule, aggregateRewriteByView, needCompensateGroupBy, tryRewriteExpression, checkCompatibility, isGroupByEquals | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/MergeAggregate.java` score=`119.0`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, check, expression, function | matched production symbols: MergeAggregate, mergeTwoAggregate, mergeAggProjectAgg, rewriteAggregateFunction, commonCheck, canMergeAggregateWithoutProject | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java` score=`119.0`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, expression, function, functions | matched production symbols: Aggregate, pruneOutputs, getAggregateFunctions, getAggregateFunctionWithGuardExpr, visitAggregateFunction, getDistinctArguments | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateFunctionCommand.java` score=`118.5`
  - production expansion path terms: function | production expansion symbol terms: check, expression, function, hash, properties | matched production symbols: CreateFunctionCommand, defaultVolatility, analyzeVolatility, checkUdfSupportedTypes, checkUdfSupportedType, parseBooleanFromProperties | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/RestoreCommand.java` score=`118.5`
  - production expansion path terms: restore | production expansion symbol terms: backup, check, ddl, properties, restore | matched production symbols: RestoreCommand, validate, checkTableRefWithoutDatabase, analyzeProperties, eatBooleanProperty, getBackupTimestamp | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/EagerAggRewriter.java` score=`88.5`
  - production expansion symbol terms: aggregate, check, expression, function, functions, index, key | matched production symbols: containsVolatileGroupKeyAfterProject, visitLogicalAggregate, findCountStarAggFunctionIndex, genAggregate, appendJoinSideOutputs, appendProjectionIfAbsent | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateMaterializedViewCommand.java` score=`88.0`
  - production expansion symbol terms: aggregate, check, ddl, expression, function, index, key, properties | matched production symbols: getBaseIndexName, getProperties, getWhereClauseItemColumn, visitLogicalAggregate, setKeyForSelectItems, buildMVColumnItem | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/util/ExpressionUtils.java` score=`84.0`
  - production expansion path terms: expression | production expansion symbol terms: aggregate, check, constant, expression, fold, function, index, unique | matched production symbols: ExpressionUtils, extractConjunction, extractConjunctionToSet, extractDisjunction, extract, extractEqualSlot | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/PushDownAggContext.java` score=`81.0`
  - production expansion symbol terms: aggregate, expression, function, functions, hash, key | matched production symbols: aggFuncAndGroupKeyAllEmpty, hasVolatileFunctions, containsVolatileFunction, getAliasMap, getAggFunctions, forOneBranch | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SubstringIndex.java` score=`79.5`
  - production expansion path terms: functions, index, substring, substring_index | production expansion symbol terms: expression, function, index, substring, substring_index | matched production symbols: SubstringIndex, withChildren, accept, getSignatures | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/IndexDef.java` score=`79.0`
  - production expansion path terms: index | production expansion symbol terms: check, columns, index, key, properties, unique | matched production symbols: IndexDef, getIndexName, getColumns, getIndexType, getProperties, IndexType | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ExpressionFunctions.java` score=`77.5`
  - production expansion path terms: expression, functions | production expansion symbol terms: expression, function, functions, hash, index | matched production symbols: ExpressionFunctions, getFunction, registerFunctions, createVariableLengthArgs, hashCode | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/AggregateFunction.java` score=`74.0`
  - production expansion path terms: aggregate, function, functions | production expansion symbol terms: aggregate, expression, function, hash | matched production symbols: AggregateFunction, withChildren, forceSkipRegulator, withDistinctAndChildren, getFunctionParams, computeHashCode | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/NullableAggregateFunction.java` score=`74.0`
  - production expansion path terms: aggregate, function, functions | production expansion symbol terms: aggregate, expression, function, hash | matched production symbols: NullableAggregateFunction, getFunctionParams, getAlwaysNullableFunctionParams, withAlwaysNullable, computeHashCode | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SplitMultiDistinctStrategy.java` score=`73.5`
  - production expansion symbol terms: aggregate, columns, expression, function, functions | matched production symbols: rewrite, buildOtherAggFuncAggregate, isDistinctMultiColumns, collectDistinctAndNonDistinctFunctions, constructProject, constructJoin | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/UniqueFunction.java` score=`73.5`
  - production expansion path terms: function, functions, unique | production expansion symbol terms: check, expression, function, hash, unique | matched production symbols: UniqueFunction, withIgnoreUniqueId, getFunctionParams, checkVolatileIdentity, computeHashCode | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/DataDescription.java` score=`73.0`
  - production expansion symbol terms: check, columns, function, hash, key, properties | matched production symbols: putAnalysisMapIfNonNull, validateMappingFunction, validateSubstituteFunction, validateHllHash, validateNowFunction, getColumnsFromPath | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/exec/common/agg_utils.h` score=`-47.0`
  - production expansion symbol terms: aggregate, hash, index, key | matched production symbols: init, AggregateDataContainer, _size_of_key, append_data, HashTable, container | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/columns_hashing.h` score=`-56.5`
  - production expansion path terms: columns | production expansion symbol terms: columns, hash, key | matched production symbols: get_key_sizes, HashMethodOneNumber, HashMethodString, columns_hashing_impl, HashMethodSerialized, HashMethodKeysFixed | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/columns_hashing_impl.h` score=`-56.5`
  - production expansion path terms: columns | production expansion symbol terms: check, hash, key | matched production symbols: check, HashMethodBase, find_key_with_hash, find_key_impl | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/data_gen_functions/vdata_gen_function_inf.h` score=`-65.5`
  - production expansion path terms: function, functions | production expansion symbol terms: function | matched production symbols: VDataGenFunctionInf | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/data_gen_functions/vnumbers_tvf.cpp` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: function | matched production symbols: VDataGenFunctionInf | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/data_gen_functions/vnumbers_tvf.h` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: function | matched production symbols: VNumbersTVF | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/distinct_agg_utils.h` score=`-62.0`
  - production expansion symbol terms: hash, key | matched production symbols: DistinctHashSetType, DistinctPhase2HashSetType, init | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash.h` score=`-64.0`
  - production expansion path terms: hash | production expansion symbol terms: hash, key | matched production symbols: int_hash_crc32, default_hash64, DefaultHash, operator, HashCRC32, hash_crc32 | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_crc32_return32.h` score=`-64.0`
  - production expansion path terms: hash | production expansion symbol terms: hash, key | matched production symbols: HashCRC32Return32, operator | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_key_type.h` score=`-58.0`
  - production expansion path terms: hash, key | production expansion symbol terms: hash, key | matched production symbols: HashKeyType, get_hash_key_type_with_phase, get_hash_key_type_with_fixed, get_hash_key_type_fixed, get_hash_key_type | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_map.h` score=`-41.5`
  - production expansion path terms: hash | production expansion symbol terms: check, function, hash, hash_function, key | matched production symbols: HashMapCell, get_first, get_key, key_equals, set_hash, get_hash | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_map_context.h` score=`-64.0`
  - production expansion path terms: hash | production expansion symbol terms: hash, key | matched production symbols: DataWithNullKey, init_hash_values, lazy_emplace, is_string_hash_map, try_presis_key, constexpr | BE runtime/engine candidate lacks runtime/profile/crash evidence

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/Roaring64Map.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/Hll.java`

### Deferred BE candidates
- None

## Context files

### 1. `regression-test/suites/function_p0/test_substring_index_columns.groovy`
- score: `398.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL correctness tasks require minimal SQL regression case. | Executable declarative test candidate from fe_string_scalar_folding_consistency. | Token overlap: columns, function, function_p0, groovy, index, regression, regression_test_suites_function_p0_test_substring_index_columns_groovy, substring, substring_index, substring_index_columns | Exact identifier overlap: substring_index | Exact identifier overlap: hash, properties, substring_index (file content) | semantic path term:function | test context preferred for active semantic profile
- matched terms: `columns`, `function`, `function_p0`, `groovy`, `index`, `p0`, `regression`, `regression_test_suites_function_p0_test_substring_index_columns_groovy`, `substring`, `substring_index`, `substring_index_columns`, `suites`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 60-96: matched task/root-cause token

### 2. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`
- score: `310.0` bucket=`primary` priority=`high` source=`root-cause`
- reason: Declarative production candidate from fe_string_scalar_folding_consistency. | Token overlap: compare, empty, expression, functions, index, int, literal, locate, method, nereids | Exact identifier overlap: substring_index | Exact identifier overlap: substring_index (file content) | semantic path term:exec | semantic path term:function | semantic path term:nereids
- matched terms: `compare`, `empty`, `expression`, `fe`, `functions`, `index`, `int`, `literal`, `locate`, `method`, `nereids`, `num`
- relevant symbols:
  - `method` `castStringLikeLiteral` line=66
  - `method` `concatVarchar` line=79
  - `method` `substringImpl` line=87
  - `method` `substringVarcharIntInt` line=121
  - `method` `lengthVarchar` line=130
  - `method` `lowerVarchar` line=138
  - `method` `upperVarchar` line=150
  - `method` `trimImpl` line=158
- snippets:
  - lines 48-84: matched method symbol castStringLikeLiteral
  - lines 103-139: matched method symbol substringVarcharIntInt
  - lines 140-176: matched method symbol trimImpl

### 3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java`
- score: `479.0` bucket=`primary` priority=`high` source=`test-to-production-expansion`
- reason: test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: aggregate, hash | production expansion symbol terms: aggregate, expression, hash, properties, unique | matched production symbols: PhysicalHashAggregate, getGroupByExpressions, getOutputExpressions, getOutputs, getPartitionExpressions, getAggregateParam | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: aggregate, expression, hash, int, method, nereids, plan, plans, properties, shape | Exact identifier overlap: hash, properties | Exact identifier overlap: hash, properties (file content) | semantic path term:agg | semantic path term:aggregate | semantic path term:nereids | semantic symbol term:aggregate,groupby,nullable,plan,slot,source
- matched terms: `aggregate`, `expression`, `fe`, `hash`, `int`, `method`, `nereids`, `plan`, `plans`, `properties`, `shape`, `source`
- relevant symbols:
  - `class` `PhysicalHashAggregate` line=60
  - `method` `getGroupByExpressions` line=141
  - `method` `getOutputExpressions` line=146
  - `method` `getOutputs` line=151
  - `method` `getPartitionExpressions` line=155
  - `method` `getAggregateParam` line=159
  - `method` `accept` line=176
  - `method` `getExpressions` line=181
- snippets:
  - lines 42-78: matched class symbol PhysicalHashAggregate
  - lines 123-159: matched method symbol getGroupByExpressions
  - lines 163-199: matched method symbol getExpressions

### 4. `regression-test/suites/nereids_p0/sql_functions/string_functions/test_string_function.groovy`
- score: `358.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: function, functions, groovy, nereids, nereids_p0, regression, regression_test_suites_nereids_p0_sql_functions_string_functions_test_string_function_groovy, sql, sql_functions, string_function | Exact identifier overlap: substring_index | Exact identifier overlap: debug_skip_fold_constant, hash, properties, replication_num (file content) | semantic path term:function | semantic path term:nereids | semantic path term:sql | test context preferred for active semantic profile
- matched terms: `function`, `functions`, `groovy`, `nereids`, `nereids_p0`, `p0`, `regression`, `regression_test_suites_nereids_p0_sql_functions_string_functions_test_string_function_groovy`, `sql`, `sql_functions`, `string_function`, `string_functions`
- snippets:
  - lines 66-102: matched task/root-cause token
  - lines 176-212: matched task/root-cause token
  - lines 259-295: matched task/root-cause token

### 5. `regression-test/suites/query_p0/sql_functions/hash_functions/test_hash_function.groovy`
- score: `358.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: function, functions, groovy, hash, hash_function, hash_functions, query, query_p0, regression, regression_test_suites_query_p0_sql_functions_hash_functions_test_hash_function_groovy | Exact identifier overlap: hash | Exact identifier overlap: hash, properties, replication_num (file content) | semantic path term:function | semantic path term:query | semantic path term:sql | test context preferred for active semantic profile
- matched terms: `function`, `functions`, `groovy`, `hash`, `hash_function`, `hash_functions`, `p0`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_hash_functions_test_hash_function_groovy`, `sql`
- snippets:
  - lines 53-89: matched task/root-cause token
  - lines 97-133: matched task/root-cause token

### 6. `regression-test/suites/query_p0/sql_functions/string_functions/test_string_function.groovy`
- score: `358.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: function, functions, groovy, query, query_p0, regression, regression_test_suites_query_p0_sql_functions_string_functions_test_string_function_groovy, sql, sql_functions, string_function | Exact identifier overlap: substring_index | Exact identifier overlap: debug_skip_fold_constant, hash, properties, replication_num (file content) | semantic path term:function | semantic path term:query | semantic path term:sql | test context preferred for active semantic profile
- matched terms: `function`, `functions`, `groovy`, `p0`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_string_functions_test_string_function_groovy`, `sql`, `sql_functions`, `string_function`, `string_functions`
- snippets:
  - lines 71-107: matched task/root-cause token
  - lines 159-195: matched task/root-cause token
  - lines 223-259: matched task/root-cause token

### 7. `regression-test/suites/backup_restore/test_backup_store_with_db_properties.groovy`
- score: `352.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: backup, backup_restore, backup_store_with_db_properties, groovy, properties, regression, regression_test_suites_backup_restore_test_backup_store_with_db_properties_groovy, restore, store, suites | Exact identifier overlap: properties | Exact identifier overlap: hash, properties (file content) | semantic path term:backup | semantic path term:restore | test context preferred for active semantic profile
- matched terms: `backup`, `backup_restore`, `backup_store_with_db_properties`, `db`, `groovy`, `properties`, `regression`, `regression_test_suites_backup_restore_test_backup_store_with_db_properties_groovy`, `restore`, `store`, `suites`, `test_backup_store_with_db_properties`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 43-79: matched task/root-cause token

### 8. `regression-test/suites/ddl_p0/unique_aggregate_key_hash_check.groovy`
- score: `352.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: aggregate, check, ddl, ddl_p0, groovy, hash, key, regression, regression_test_suites_ddl_p0_unique_aggregate_key_hash_check_groovy, suites | Exact identifier overlap: hash | Exact identifier overlap: hash, properties (file content) | semantic path term:agg | semantic path term:aggregate | test context preferred for active semantic profile
- matched terms: `aggregate`, `check`, `ddl`, `ddl_p0`, `groovy`, `hash`, `key`, `p0`, `regression`, `regression_test_suites_ddl_p0_unique_aggregate_key_hash_check_groovy`, `suites`, `unique`
- snippets:
  - lines 13-35: matched task/root-cause token
  - lines 36-66: matched task/root-cause token

### 9. `regression-test/suites/backup_restore/test_backup_store_with_db_properties_kv.groovy`
- score: `346.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: backup, backup_restore, groovy, properties, regression, restore, store, suites | Exact identifier overlap: properties | Exact identifier overlap: hash, properties (file content) | semantic path term:backup | semantic path term:restore | test context preferred for active semantic profile
- matched terms: `backup`, `backup_restore`, `db`, `groovy`, `properties`, `regression`, `restore`, `store`, `suites`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 39-75: matched task/root-cause token
  - lines 82-111: matched task/root-cause token

### 10. `regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy`
- score: `346.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: arithmatic, constant, expression, fold, fold_constant, fold_constant_string_arithmatic, groovy, nereids, nereids_p0, regression | Exact identifier overlap: substring_index | Exact identifier overlap: hash, substring_index (file content) | semantic path term:nereids | test context preferred for active semantic profile
- matched terms: `arithmatic`, `constant`, `expression`, `fold`, `fold_constant`, `fold_constant_string_arithmatic`, `groovy`, `nereids`, `nereids_p0`, `p0`, `regression`, `regression_test_suites_nereids_p0_expression_fold_constant_fold_constant_string_arithmatic_groovy`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 161-197: matched task/root-cause token
  - lines 232-268: matched task/root-cause token

### 11. `regression-test/suites/function_p0/test_substring_index.groovy`
- score: `345.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: function, function_p0, groovy, index, regression, regression_test_suites_function_p0_test_substring_index_groovy, substring, substring_index, suites, test_substring_index | Exact identifier overlap: substring_index | Exact identifier overlap: hash, properties, substring_index (file content) | semantic path term:function | test context preferred for active semantic profile
- matched terms: `function`, `function_p0`, `groovy`, `index`, `p0`, `regression`, `regression_test_suites_function_p0_test_substring_index_groovy`, `substring`, `substring_index`, `suites`, `test_substring_index`
- snippets:
  - lines 6-42: matched task/root-cause token
  - lines 64-100: matched task/root-cause token
  - lines 101-137: matched task/root-cause token

## Inline snippets

### 1. `regression-test/suites/function_p0/test_substring_index_columns.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_substring_index_columns") {
   19:     sql "set enable_nereids_planner=true"
   20:     sql "set enable_fallback_to_original_planner=false"
   21: 
   22:     sql "DROP TABLE IF EXISTS test_substring_index_compat"
   23:     sql """
   24:     CREATE TABLE test_substring_index_compat (
   25:         no INT,
   26:         sub_str VARCHAR(50),
   27:         str VARCHAR(100)
   28:     ) ENGINE=OLAP
   29:     DUPLICATE KEY(no)
   30:     DISTRIBUTED BY HASH(no) BUCKETS 1
   31:     PROPERTIES (
   32:         "replication_allocation" = "tag.location.default: 1"
   33:     )
   34:     """
   35: 
   36:     sql """
```
Lines 60-96: matched task/root-cause token
```text
   60:         (9, '分隔符', '中文分隔符测试分隔符数据'),
   61:         (10, '你好', '你好，世界！你好，朋友！')
   62:     """
   63: 
   64:     qt_sql """
   65:     SELECT
   66:         no,
   67:         sub_str AS '分隔符字符串',
   68:         str AS '需要截取的字符串',
   69:         substring_index(str, sub_str, 1) AS '正向截取',
   70:         substring_index(str, sub_str, -1) AS '反向截取'
   71:     FROM test_substring_index_compat
   72:     WHERE no > 6
   73:     ORDER BY no
   74:     """
   75: 
   76:     sql "DROP TABLE IF EXISTS test_dynamic_params"
   77:     sql """
   78:     CREATE TABLE test_dynamic_params (
   79:         id INT,
   80:         source_str VARCHAR(100),
   81:         delimiter VARCHAR(20),
   82:         count_val INT
   83:     ) ENGINE=OLAP
   84:     DUPLICATE KEY(id)
   85:     DISTRIBUTED BY HASH(id) BUCKETS 1
   86:     PROPERTIES (
   87:         "replication_allocation" = "tag.location.default: 1"
   88:     )
   89:     """
   90: 
   91:     sql """
   92:     INSERT INTO test_dynamic_params VALUES
   93:         (1, 'field1,field2,field3,field4', ',', 2),
   94:         (2, 'field1,field2,field3,field4', ',', -1),
   95:         (3, 'AAA_01|BBB_02|CCC_03', '|', 2),
   96:         (4, 'AAA_01|BBB_02|CCC_03', '|', -2),
```

### 2. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`
Lines 48-84: matched method symbol castStringLikeLiteral
```text
   48: import java.math.BigInteger;
   49: import java.net.MalformedURLException;
   50: import java.net.URI;
   51: import java.net.URISyntaxException;
   52: import java.net.URLDecoder;
   53: import java.net.URLEncoder;
   54: import java.nio.charset.StandardCharsets;
   55: import java.security.MessageDigest;
   56: import java.security.NoSuchAlgorithmException;
   57: import java.util.ArrayList;
   58: import java.util.List;
   59: import java.util.regex.Pattern;
   60: 
   61: /**
   62:  * executable functions:
   63:  * concat
   64:  */
   65: public class StringArithmetic {
   66:     private static Literal castStringLikeLiteral(StringLikeLiteral first, String value) {
   67:         if (first instanceof StringLiteral) {
   68:             return new StringLiteral(value);
   69:         } else if (first instanceof VarcharLiteral) {
   70:             return new VarcharLiteral(value);
   71:         }
   72:         throw new AnalysisException("Unsupported string literal type: " + first.getClass().getSimpleName());
   73:     }
   74: 
   75:     /**
   76:      * Executable arithmetic functions concat
   77:      */
   78:     @ExecFunction(name = "concat")
   79:     public static Expression concatVarchar(StringLikeLiteral... values) {
   80:         final StringBuilder sb = new StringBuilder();
   81:         for (StringLikeLiteral value : values) {
   82:             sb.append(value.getValue());
   83:         }
   84:         return castStringLikeLiteral(values[0], sb.toString());
```
Lines 103-139: matched method symbol substringVarcharIntInt
```text
  103:         if (third <= 0) {
  104:             return "";
  105:         } else if ((third + leftIndex) > stringLength) {
  106:             rightIndex = stringLength;
  107:         } else {
  108:             rightIndex = third + leftIndex;
  109:         }
  110:         // at here leftIndex and rightIndex can not be exceeding boundary
  111:         int finalLeftIndex = first.offsetByCodePoints(0, (int) leftIndex);
  112:         int finalRightIndex = first.offsetByCodePoints(0, (int) rightIndex);
  113:         // left index and right index are in integer range because of definition, so we can safely cast it to int
  114:         return first.substring(finalLeftIndex, finalRightIndex);
  115:     }
  116: 
  117:     /**
  118:      * Executable arithmetic functions substring
  119:      */
  120:     @ExecFunction(name = "substring")
  121:     public static Expression substringVarcharIntInt(StringLikeLiteral first,
  122:                                                         IntegerLiteral second, IntegerLiteral third) {
  123:         return castStringLikeLiteral(first, substringImpl(first.getValue(), second.getValue(), third.getValue()));
  124:     }
  125: 
  126:     /**
  127:      * Executable arithmetic functions length
  128:      */
  129:     @ExecFunction(name = "length")
  130:     public static Expression lengthVarchar(StringLikeLiteral first) {
  131:         return new IntegerLiteral(first.getValue().getBytes(StandardCharsets.UTF_8).length);
  132:     }
  133: 
  134:     /**
  135:      * Executable arithmetic functions Lower
  136:      */
  137:     @ExecFunction(name = "lower")
  138:     public static Expression lowerVarchar(StringLikeLiteral first) {
  139:         StringBuilder result = new StringBuilder(first.getValue().length());
```

### 3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java`
Lines 42-78: matched class symbol PhysicalHashAggregate
```text
   42: import org.apache.doris.nereids.util.MutableState;
   43: import org.apache.doris.nereids.util.Utils;
   44: import org.apache.doris.qe.ConnectContext;
   45: import org.apache.doris.statistics.Statistics;
   46: 
   47: import com.google.common.base.Preconditions;
   48: import com.google.common.collect.ImmutableList;
   49: import com.google.common.collect.ImmutableSet;
   50: import com.google.common.collect.Lists;
   51: 
   52: import java.util.List;
   53: import java.util.Objects;
   54: import java.util.Optional;
   55: import java.util.stream.Collectors;
   56: 
   57: /**
   58:  * Physical hash aggregation plan.
   59:  */
   60: public class PhysicalHashAggregate<CHILD_TYPE extends Plan> extends PhysicalUnary<CHILD_TYPE>
   61:         implements Aggregate<CHILD_TYPE> {
   62: 
   63:     private final List<Expression> groupByExpressions;
   64: 
   65:     private final List<NamedExpression> outputExpressions;
   66: 
   67:     private final Optional<List<Expression>> partitionExpressions;
   68: 
   69:     private final AggregateParam aggregateParam;
   70: 
   71:     private final boolean maybeUsingStream;
   72: 
   73:     private final boolean hasSourceRepeat;
   74: 
   75:     public PhysicalHashAggregate(List<Expression> groupByExpressions, List<NamedExpression> outputExpressions,
   76:             AggregateParam aggregateParam, boolean maybeUsingStream, LogicalProperties logicalProperties,
   77:             boolean hasSourceRepeat, CHILD_TYPE child) {
   78:         this(groupByExpressions, outputExpressions, Optional.empty(), aggregateParam,
```
Lines 123-159: matched method symbol getGroupByExpressions
```text
  123:             Optional<List<Expression>> partitionExpressions, AggregateParam aggregateParam, boolean maybeUsingStream,
  124:             Optional<GroupExpression> groupExpression, LogicalProperties logicalProperties,
  125:             PhysicalProperties physicalProperties, Statistics statistics, boolean hasSourceRepeat, CHILD_TYPE child) {
  126:         super(PlanType.PHYSICAL_HASH_AGGREGATE, groupExpression, logicalProperties, physicalProperties, statistics,
  127:                 child);
  128:         this.groupByExpressions = ImmutableList.copyOf(
  129:                 Objects.requireNonNull(groupByExpressions, "groupByExpressions cannot be null"));
  130:         this.outputExpressions = adjustNullableForOutputs(
  131:                 Objects.requireNonNull(outputExpressions, "outputExpressions cannot be null"),
  132:                 groupByExpressions.isEmpty());
  133:         this.partitionExpressions = Objects.requireNonNull(
  134:                 partitionExpressions, "partitionExpressions cannot be null");
  135:         this.aggregateParam = Objects.requireNonNull(aggregateParam, "aggregate param cannot be null");
  136:         this.maybeUsingStream = maybeUsingStream;
  137:         this.hasSourceRepeat = hasSourceRepeat;
  138:     }
  139: 
  140:     @Override
  141:     public List<Expression> getGroupByExpressions() {
  142:         return groupByExpressions;
  143:     }
  144: 
  145:     @Override
  146:     public List<NamedExpression> getOutputExpressions() {
  147:         return outputExpressions;
  148:     }
  149: 
  150:     @Override
  151:     public List<NamedExpression> getOutputs() {
  152:         return outputExpressions;
  153:     }
  154: 
  155:     public Optional<List<Expression>> getPartitionExpressions() {
  156:         return partitionExpressions;
  157:     }
  158: 
  159:     public AggregateParam getAggregateParam() {
```

### 4. `regression-test/suites/nereids_p0/sql_functions/string_functions/test_string_function.groovy`
Lines 66-102: matched task/root-cause token
```text
   66:     qt_sql "select hex('@');"
   67:     qt_sql "select hex('A');"
   68:     qt_sql "select hex(12);"
   69:     qt_sql "select hex(-1);"
   70:     qt_sql "select hex('hello,doris')"
   71: 
   72:     qt_sql "select unhex('@');"
   73:     qt_sql "select unhex('68656C6C6F2C646F726973');"
   74:     qt_sql "select unhex('41');"
   75:     qt_sql "select unhex('4142');"
   76:     qt_sql "select unhex('');"
   77:     qt_sql "select unhex(NULL);"
   78: 
   79:     qt_sql "select instr(\"abc\", \"b\");"
   80:     qt_sql "select instr(\"abc\", \"d\");"
   81:     qt_sql "select instr(\"abc\", null);"
   82:     qt_sql "select instr(null, \"a\");"
   83: 
   84:     qt_sql "SELECT lcase(\"AbC123\");"
   85:     qt_sql "SELECT lower(\"AbC123\");"
   86: 
   87:     qt_sql "SELECT initcap(\"AbC123abc abc.abc,?|abc\");"
   88: 
   89:     qt_sql "select left(\"Hello doris\",5);"
   90:     qt_sql "select right(\"Hello doris\",5);"
   91: 
   92:     qt_sql "select length(\"abc\");"
   93: 
   94:     qt_sql "SELECT LOCATE('bar', 'foobarbar');"
   95:     qt_sql "SELECT LOCATE('xbar', 'foobar');"
   96: 
   97:     qt_sql "SELECT lpad(\"hi\", 5, \"xy\");"
   98:     qt_sql "SELECT lpad(\"hi\", 1, \"xy\");"
   99:     qt_sql "SELECT rpad(\"hi\", 5, \"xy\");"
  100:     qt_sql "SELECT rpad(\"hi\", 1, \"xy\");"
  101: 
  102:     qt_sql "SELECT ltrim('   ab d');"
```
Lines 176-212: matched task/root-cause token
```text
  176:     qt_sql "select substring_index(\"hello world\", \" \", -2);"
  177:     qt_sql "select substring_index(\"hello world\", \" \", -3);"
  178:     qt_sql "select substring_index(\"prefix__string2\", \"__\", 2);"
  179:     qt_sql "select substring_index(\"prefix__string2\", \"_\", 2);"
  180:     qt_sql "select substring_index(\"prefix_string2\", \"__\", 1);"
  181:     qt_sql "select substring_index(null, \"__\", 1);"
  182:     qt_sql "select substring_index(\"prefix_string\", null, 1);"
  183:     qt_sql "select substring_index(\"prefix_string\", \"_\", null);"
  184:     qt_sql "select substring_index(\"prefix_string\", \"__\", -1);"
  185: 
  186: 
  187:     qt_sql "select elt(0, \"hello\", \"doris\");"
  188:     qt_sql "select elt(1, \"hello\", \"doris\");"
  189:     qt_sql "select elt(2, \"hello\", \"doris\");"
  190:     qt_sql "select elt(3, \"hello\", \"doris\");"
  191: 
  192:     qt_sql "select sub_replace(\"this is origin str\",\"NEW-STR\",1);"
  193:     qt_sql "select sub_replace(\"doris\",\"***\",1,2);"
  194:     sql """ set debug_skip_fold_constant = true;"""
  195:     qt_sub_replace_utf8_sql1 " select sub_replace('你好世界','a',1);"
  196:     qt_sub_replace_utf8_sql2 " select sub_replace('你好世界','ab',1);"
  197:     qt_sub_replace_utf8_sql3 " select sub_replace('你好世界','ab',1,20);"
  198:     qt_sub_replace_utf8_sql4 " select sub_replace('你好世界','abcd我',1,2);"
  199:     qt_sub_replace_utf8_sql5 " select sub_replace('你好世界','a',6);"
  200:     qt_sub_replace_utf8_sql6 " select sub_replace('你好世界','大家',0);"
  201:     qt_sub_replace_utf8_sql7 " select sub_replace('你好世界','大家114514',1,20);"
  202:     qt_sub_replace_utf8_sql8 " select sub_replace('你好世界','大家114514',6,20);"
  203:     qt_sub_replace_utf8_sql9 " select sub_replace('你好世界','大家',4);"
  204:     qt_sub_replace_utf8_sql10 " select sub_replace('你好世界','大家',-1);"
  205:     sql """ set debug_skip_fold_constant = false;"""
  206:     qt_sub_replace_utf8_sql1 " select sub_replace('你好世界','a',1);"
  207:     qt_sub_replace_utf8_sql2 " select sub_replace('你好世界','ab',1);"
  208:     qt_sub_replace_utf8_sql3 " select sub_replace('你好世界','ab',1,20);"
  209:     qt_sub_replace_utf8_sql4 " select sub_replace('你好世界','abcd我',1,2);"
  210:     qt_sub_replace_utf8_sql5 " select sub_replace('你好世界','a',6);"
  211:     qt_sub_replace_utf8_sql6 " select sub_replace('你好世界','大家',0);"
  212:     qt_sub_replace_utf8_sql7 " select sub_replace('你好世界','大家114514',1,20);"
```

### 5. `regression-test/suites/query_p0/sql_functions/hash_functions/test_hash_function.groovy`
Lines 53-89: matched task/root-cause token
```text
   53:         def u64_res = sql "SELECT MURMUR_HASH3_U64_V2(${argList});"
   54:         def v2_masked = sql "SELECT CAST(MURMUR_HASH3_64_V2(${argList}) AS LARGEINT) & 18446744073709551615;"
   55:         assertEquals(u64_res, v2_masked);
   56:     }
   57: 
   58:     validate_mmh3_u64_v2('1000209601_1756808272');
   59:     validate_mmh3_u64_v2('hello world');
   60:     validate_mmh3_u64_v2('apache doris');
   61:     validate_mmh3_u64_v2('1013199993_1756808272');
   62:     validate_mmh3_u64_v2('1020273884_1756808272');
   63:     validate_mmh3_u64_v2('');
   64:     validate_mmh3_u64_v2('a');
   65:     validate_mmh3_u64_v2('你好🤣');
   66:     validate_mmh3_u64_v2('アパッチドリス');
   67: 
   68:     // Table-based tests for mmh3_64_v2 and mmh3_u64_v2
   69:     sql "DROP TABLE IF EXISTS test_hash_tbl;"
   70:     sql """
   71:         CREATE TABLE test_hash_tbl (
   72:             id INT,
   73:             str_col VARCHAR(100)
   74:         ) DUPLICATE KEY(id)
   75:         DISTRIBUTED BY HASH(id) BUCKETS 1
   76:         PROPERTIES ("replication_num" = "1");
   77:     """
   78: 
   79:     sql """
   80:         INSERT INTO test_hash_tbl VALUES
   81:         (1, '1000209601_1756808272'),
   82:         (2, 'hello world'),
   83:         (3, NULL),
   84:         (4, ''),
   85:         (5, 'apache doris'),
   86:         (6, '1013199993_1756808272'),
   87:         (7, '1020273884_1756808272'),
   88:         (8, '你好🤣'),
   89:         (9, 'アパッチドリス');
```
Lines 97-133: matched task/root-cause token
```text
   97:     qt_sql_mmh3_128_multi_arg_table """
   98:         SELECT id,
   99:                MURMUR_HASH3_128(str_col, 'world'),
  100:                MURMUR_HASH3_128('hello', str_col),
  101:                MURMUR_HASH3_128(str_col, str_col)
  102:         FROM test_hash_tbl
  103:         ORDER BY id;
  104:     """
  105: 
  106:     qt_sql_mmh3_u128_multi_arg_table """
  107:         SELECT id,
  108:                MURMUR_HASH3_U128(str_col, 'world'),
  109:                MURMUR_HASH3_U128('hello', str_col),
  110:                MURMUR_HASH3_U128(str_col, str_col)
  111:         FROM test_hash_tbl
  112:         ORDER BY id;
  113:     """
  114: 
  115:     // Constant folding tests
  116:     qt_mmh3_64_v2_fold_1 "SELECT MURMUR_HASH3_64_V2('test') + 1;"
  117:     qt_mmh3_64_v2_fold_2 "SELECT MURMUR_HASH3_64_V2('a', 'b') * 2;"
  118:     qt_mmh3_u64_v2_fold_1 "SELECT MURMUR_HASH3_U64_V2('test') + 1;"
  119:     qt_mmh3_u64_v2_fold_2 "SELECT MURMUR_HASH3_U64_V2('a', 'b') * 2;"
  120: 
  121:     qt_sql_mmh3_128_null "SELECT MURMUR_HASH3_128(NULL);"
  122:     qt_sql_mmh3_128_empty "SELECT MURMUR_HASH3_128('');"
  123:     qt_sql_mmh3_128_hello "SELECT MURMUR_HASH3_128('hello');"
  124:     qt_sql_mmh3_128_hello_world "SELECT MURMUR_HASH3_128('hello world');"
  125:     qt_sql_mmh3_128_apache_doris "SELECT MURMUR_HASH3_128('apache doris');"
  126:     qt_sql_mmh3_128_two_args "SELECT MURMUR_HASH3_128('hello', 'world');"
  127:     qt_sql_mmh3_128_three_args "SELECT MURMUR_HASH3_128('hello', 'world', '!');"
  128:     qt_sql_mmh3_128_null_second "SELECT MURMUR_HASH3_128('hello', NULL);"
  129:     qt_sql_mmh3_128_null_first "SELECT MURMUR_HASH3_128(NULL, 'hello');"
  130:     qt_sql_mmh3_128_all_null "SELECT MURMUR_HASH3_128(NULL, NULL);"
  131:     qt_sql_mmh3_128_unicode_zh "SELECT MURMUR_HASH3_128('你好🤣');"
  132:     qt_sql_mmh3_128_unicode_ja "SELECT MURMUR_HASH3_128('アパッチドリス');"
  133:     qt_sql_mmh3_128_other_types """
```

### 6. `regression-test/suites/query_p0/sql_functions/string_functions/test_string_function.groovy`
Lines 71-107: matched task/root-cause token
```text
   71:     qt_sql "select unhex('');"
   72:     qt_sql "select unhex(NULL);"
   73: 
   74: 
   75:     qt_sql_unhex_null "select unhex_null('@');"
   76:     qt_sql_unhex_null "select unhex_null('68656C6C6F2C646F726973');"
   77:     qt_sql_unhex_null "select unhex_null('41');"
   78:     qt_sql_unhex_null "select unhex_null('4142');"
   79:     qt_sql_unhex_null "select unhex_null('');"
   80:     qt_sql_unhex_null "select unhex_null(NULL);"
   81: 
   82:     qt_sql_instr "select instr(\"abc\", \"b\");"
   83:     qt_sql_instr "select instr(\"abc\", \"d\");"
   84:     qt_sql_instr "select instr(\"abc\", null);"
   85:     qt_sql_instr "select instr(null, \"a\");"
   86:     qt_sql_instr "SELECT instr('foobar', '');"
   87:     qt_sql_instr "SELECT instr('上海天津北京杭州', '北京');"
   88: 
   89:     qt_sql "SELECT lcase(\"AbC123\");"
   90:     qt_sql "SELECT lower(\"AbC123\");"
   91: 
   92:     qt_sql "SELECT initcap(\"AbC123abc abc.abc,?|abc\");"
   93: 
   94:     qt_sql "select left(\"Hello doris\",5);"
   95:     qt_sql "select right(\"Hello doris\",5);"
   96: 
   97:     qt_sql "select length(\"abc\");"
   98: 
   99:     qt_sql_locate "SELECT LOCATE('bar', 'foobarbar');"
  100:     qt_sql_locate "SELECT LOCATE('xbar', 'foobar');"
  101:     qt_sql_locate "SELECT LOCATE('', 'foobar');"
  102:     qt_sql_locate "SELECT LOCATE('北京', '上海天津北京杭州');"
  103: 
  104:     qt_sql "SELECT lpad(\"hi\", 5, \"xy\");"
  105:     qt_sql "SELECT lpad(\"hi\", 1, \"xy\");"
  106:     qt_sql "SELECT rpad(\"hi\", 5, \"xy\");"
  107:     qt_sql "SELECT rpad(\"hi\", 1, \"xy\");"
```
Lines 159-195: matched task/root-cause token
```text
  159:     qt_sql "select strright(NULL, 1);"
  160:     qt_sql "select strright(\"good morning\", NULL);"
  161:     qt_sql "select right(NULL, 1);"
  162:     qt_sql "select right(\"good morning\", NULL);"
  163:     qt_sql "select strright(\"Hello doris\", 5);"
  164:     qt_sql "select right(\"Hello doris\", 5);"
  165:     qt_sql "select strleft(\"good morning\", 120);"
  166:     qt_sql "select strleft(\"good morning\", -5);"
  167:     qt_sql "select strright(\"Hello doris\", 120);"
  168:     qt_sql "select strright(\"Hello doris\", -5);"
  169:     qt_sql "select left(\"good morning\", 120);"
  170:     qt_sql "select left(\"good morning\", -5);"
  171:     qt_sql "select right(\"Hello doris\", 120);"
  172:     qt_sql "select right(\"Hello doris\", -6);"
  173: 
  174:     qt_convert_1 "select convert('装装装装装' using gbk);"
  175: 
  176:     sql """ drop table if exists left_right_test; """
  177:     sql """ create table left_right_test (
  178:         id INT NULL,
  179:         name VARCHAR(16) NULL
  180:     )
  181:     UNIQUE KEY(id)
  182:     DISTRIBUTED BY HASH(id) BUCKETS 1
  183:     PROPERTIES ("replication_num"="1");
  184:     """
  185:     sql """
  186:         insert into left_right_test values
  187:         (1, "Isaac Newton"),
  188:         (2, "Albert Einstein"),
  189:         (3, "Marie Curie"),
  190:         (4, "Charles Darwin"),
  191:         (5, "Stephen Hawking");
  192:     """
  193: 
  194:     qt_select_null_str """
  195:     select
```

### 7. `regression-test/suites/backup_restore/test_backup_store_with_db_properties.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_backup_store_with_db_properties","backup_restore") {
   19:     String dbName = "test_backup_store_with_db_properties_db"
   20:     String suiteName = "test_backup_store_with_db_properties"
   21:     String repoName = "${suiteName}_repo_" + UUID.randomUUID().toString().replace("-", "")
   22:     String snapshotName = "${suiteName}_snapshot"
   23:     String tableNamePrefix = "${suiteName}"
   24: 
   25:     def forceReplicaNum = getFeConfig('force_olap_table_replication_num') as int
   26:     def replicaNum = forceReplicaNum > 0 ? forceReplicaNum : 1
   27:     def syncer = getSyncer()
   28:     syncer.createS3Repository(repoName)
   29: 
   30:     sql "DROP DATABASE IF EXISTS ${dbName} FORCE"
   31: 
   32:     sql """ 
   33:         CREATE DATABASE IF NOT EXISTS ${dbName} 
   34:         PROPERTIES ("replication_allocation" = "tag.location.default:${replicaNum}")
   35:         """
   36: 
```
Lines 43-79: matched task/root-cause token
```text
   43: 
   44:     for (int i = 0; i < numTables; ++i) {
   45:         String tableName = "${tableNamePrefix}_t${i}"
   46:         tables.add(tableName)
   47:         sql "DROP TABLE IF EXISTS ${dbName}.${tableName} FORCE"
   48:         sql """
   49:             CREATE TABLE ${dbName}.${tableName} (
   50:                 `id` LARGEINT NOT NULL
   51:             )
   52:             AGGREGATE KEY(`id`)
   53:             DISTRIBUTED BY HASH(`id`) BUCKETS 2
   54:             PROPERTIES
   55:             (
   56:                 "replication_allocation" = "tag.location.default:${replicaNum}"
   57:             )
   58:             """
   59:         List<String> values = []
   60:         for (int j = 1; j <= numRows; ++j) {
   61:             values.add("(${j})")
   62:         }
   63:         sql "INSERT INTO ${dbName}.${tableName} VALUES ${values.join(",")}"
   64:         def result = sql "SELECT * FROM ${dbName}.${tableName}"
   65:         assertEquals(result.size(), numRows);
   66:     }
   67: 
   68:     def backupTables = tables[0..numTables - 1]
   69:     sql """
   70:         BACKUP SNAPSHOT ${dbName}.${snapshotName}
   71:         TO `${repoName}`
   72:     """
   73: 
   74:     syncer.waitSnapshotFinish(dbName)
   75: 
   76:     def snapshot = syncer.getSnapshotTimestamp(repoName, snapshotName)
   77:     assertTrue(snapshot != null)
   78: 
   79:     for (def tableName in backupTables) {
```

### 8. `regression-test/suites/ddl_p0/unique_aggregate_key_hash_check.groovy`
Lines 13-35: matched task/root-cause token
```text
   13: // "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: suite("unique_aggregate_key_hash_check") {
   18:     sql "SET enable_nereids_planner=true"
   19:     sql "SET enable_fallback_to_original_planner=false"
   20:     sql "DROP TABLE IF EXISTS example_tbl_agg3"
   21:     sql "DROP TABLE IF EXISTS example_tbl_unique"
   22: 
   23:     test {
   24:         sql """CREATE TABLE IF NOT EXISTS example_tbl_agg3
   25:             (
   26:                 `user_id` LARGEINT NOT NULL COMMENT "用户id",
   27:                 `date` DATE NOT NULL COMMENT "数据灌入日期时间",
   28:                 `city` VARCHAR(20) COMMENT "用户所在城市",
   29:                 `age` SMALLINT COMMENT "用户年龄",
   30:                 `sex` TINYINT COMMENT "用户性别",
   31:                 `last_visit_date` DATETIME REPLACE DEFAULT "1970-01-01 00:00:00" COMMENT "用户最后一次访问时间",
   32:                 `cost` BIGINT SUM DEFAULT "0" COMMENT "用户总消费",
   33:                 `max_dwell_time` INT MAX DEFAULT "0" COMMENT "用户最大停留时间",
   34:                 `min_dwell_time` INT MIN DEFAULT "99999" COMMENT "用户最小停留时间"
   35:             )
```
Lines 36-66: matched task/root-cause token
```text
   36:             AGGREGATE KEY(`user_id`, `date`, `city`, `age`, `sex`)
   37:             DISTRIBUTED BY HASH(`cost`) BUCKETS 1
   38:             PROPERTIES (
   39:             "replication_allocation" = "tag.location.default: 1"
   40:             );
   41:         """
   42:         exception "Distribution column[cost] is not key column"
   43:     }
   44:     test {
   45:         sql """
   46:             CREATE TABLE IF NOT EXISTS example_tbl_unique
   47:             (
   48:                 `user_id` LARGEINT NOT NULL COMMENT "用户id",
   49:                 `username` VARCHAR(50) NOT NULL COMMENT "用户昵称",
   50:                 `city` VARCHAR(20) COMMENT "用户所在城市",
   51:                 `age` SMALLINT COMMENT "用户年龄",
   52:                 `sex` TINYINT COMMENT "用户性别",
   53:                 `PHONE` LARGEINT COMMENT "用户电话",
   54:                 `address` VARCHAR(500) COMMENT "用户地址",
   55:                 `register_time` DATETIME COMMENT "用户注册时间"
   56:             )
   57:             UNIQUE KEY(`user_id`, `username`)
   58:             DISTRIBUTED BY HASH(`phone`) BUCKETS 1
   59:             PROPERTIES (
   60:             "replication_allocation" = "tag.location.default: 1"
   61:             );
   62:         """
   63:         exception "Distribution column[phone] is not key column"
   64:     }
   65: 
   66: }
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
