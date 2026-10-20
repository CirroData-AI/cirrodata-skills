# Doris Agent Context Pack

- Context pack version: `2026-10-19-v1.28-bounded-read-only-context`
- Task type: `bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 81750/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-v016-test-review-riSKvV/be-v4/runs/v016-be-modulo-test-review-v4/context-pack/snippets`

## Task

Vectorized modulo on a BIGINT column containing the minimal signed integer raises INVALID_ARGUMENT for divisor minus one. Preserve division-by-zero, NULL, ordinary modulo and other signed widths. CREATE TABLE mod_boundary_input (k BIGINT NOT NULL, d BIGINT NOT NULL) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1 PROPERTIES ('replication_num'='1'); INSERT INTO mod_boundary_input VALUES (-9223372036854775808, -1), (5, 2); SELECT k,d,mod(k,d) FROM mod_boundary_input ORDER BY k; [INVALID_ARGUMENT]Division of minimal signed number by minus one is an undefined behavior, -9223372036854775808 % -1. The remainder values are 0 and 1 with no arithmetic error.

## Agent instructions

1. A patch may be proposed, but keep it minimal and validate with the selected tests before PR check.
2. Review changed files, selected tests, and risks before generating a patch.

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

## Test-to-production expansion

### Extracted SQL hints / suite signals
- `test_mod`
- `test_dynamic_partition_mod_distribution_key`
- `test_dynamic_partition_mod_distribution_key_restart`
- `hash_shuffle_key_prune`
- `unique_aggregate_key_hash_check`

### Active semantic profiles
- `sql_correctness` weight=`medium`
- `optimizer_planning` weight=`medium`
- `aggregate_semantics` weight=`medium`
- `arithmetic_semantics` weight=`high`
- `execution_engine` weight=`low`
- `performance` weight=`low`
- `load_ingestion` weight=`high`
- `sql_analysis` weight=`high`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java`
   - Likely production code inferred from selected tests and path semantics.
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/processor/post/ShuffleKeyPruner.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalAggregate.java`
   - Likely production code inferred from selected tests and path semantics.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java` score=`141.5`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, check, functions, index, key, storage, unique | matched production symbols: AggregateStrategies, enablePushDownMinMaxOnUnique, isUniqueKeyTable, enablePushDownCountOnIndex, checkSlotInOrExpression, checkIsNullExpr | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/processor/post/ShuffleKeyPruner.java` score=`129.5`
  - production expansion path terms: key, shuffle | production expansion symbol terms: aggregate, distribution, hash, key, partition, prune, shuffle | matched production symbols: ShuffleKeyPruner, PruneCtx, ShuffleKeyPruneRewriter, visitPhysicalDistribute, visitPhysicalHashJoin, visitPhysicalHashAggregate | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalAggregate.java` score=`126.5`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, hash, index, partition, unique | matched production symbols: LogicalAggregate, getOutputExpression, getPartitionExpressions, withPartitionExpressions, hashCode, withChildren | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java` score=`125.0`
  - production expansion path terms: aggregate, hash | production expansion symbol terms: aggregate, hash, partition, unique | matched production symbols: PhysicalHashAggregate, getPartitionExpressions, getAggregateParam, hashCode, withChildren, withGroupExpression | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java` score=`117.5`
  - production expansion path terms: aggregate, storage | production expansion symbol terms: aggregate, functions, storage | matched production symbols: PhysicalStorageLayerAggregate, withPhysicalOlapScan, withGroupExpression, supportedFunctions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/DistinctAggregateRewriter.java` score=`111.5`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, distribution, key | matched production symbols: DistinctAggregateRewriter, isDistinctKeySatisfyDistribution, resolveDistinctDistributionInfo, DistinctDistributionInfo, rewrite, convertToMultiDistinct | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java` score=`111.5`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, functions, prune | matched production symbols: Aggregate, pruneOutputs, getAggregateFunctions, getAggregateFunctionWithGuardExpr, visitAggregateFunction | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/PartitionIncrementMaintainer.java` score=`111.0`
  - production expansion path terms: partition | production expansion symbol terms: aggregate, check, index, partition | matched production symbols: PartitionIncrementMaintainer, PartitionIncrementChecker, visitLogicalFilter, visitLogicalUnion, visitLogicalCTEConsumer, visitLogicalRelation | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/PruneEmptyPartition.java` score=`109.5`
  - production expansion path terms: partition, prune | production expansion symbol terms: index, partition, prune | matched production symbols: PruneEmptyPartition, selectNonEmptyPartitionIdsForTxnLoad | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewAggregateRule.java` score=`104.0`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, check | matched production symbols: AbstractMaterializedViewAggregateRule, aggregateRewriteByView, checkCompatibility, isGroupByEquals, rollup, splitToTopPlanAndAggregate | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewAggregateOnNoneAggregateRule.java` score=`104.0`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, check | matched production symbols: MaterializedViewAggregateOnNoneAggregateRule, checkMaterializationPattern | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewLimitAggregateRule.java` score=`104.0`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, check | matched production symbols: MaterializedViewLimitAggregateRule, checkQueryPattern | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/EagerAggRewriter.java` score=`73.5`
  - production expansion symbol terms: aggregate, check, functions, index, key | matched production symbols: containsVolatileGroupKeyAfterProject, visitLogicalAggregate, findCountStarAggFunctionIndex, genAggregate, hasAggNeedJoinMultiplicityRecovery, needJoinMultiplicityRecovery | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/glue/translator/PhysicalPlanTranslator.java` score=`73.0`
  - production expansion symbol terms: aggregate, check, distribution, hash, partition, storage | matched production symbols: visitPhysicalHashAggregate, visitPhysicalStorageLayerAggregate, visitPhysicalHashJoin, visitPhysicalPartitionTopN, translatePartitionSortNode, connectJoinNode | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java` score=`73.0`
  - production expansion symbol terms: hash, index, key, partition, prune, unique | matched production symbols: LogicalOlapScan, getSelectedPartitionIds, getPartitionPrunablePredicates, withPartitionPrunablePredicates, hasPartitionPredicate, hashCode | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/analysis/IndexDef.java` score=`71.5`
  - production expansion path terms: index | production expansion symbol terms: check, index, key, partition, unique | matched production symbols: IndexDef, getIndexName, getIndexType, getPartitionNamesInfo, IndexType, isInvertedIndex | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/PartitionExprUtil.java` score=`70.0`
  - production expansion path terms: partition, util | production expansion symbol terms: hash, key, partition, util | matched production symbols: PartitionExprUtil, getFunctionIntervalInfo, getAddPartitionClauseFromPartitionValues, createPartitionKeyDescWithRange, getPartitionFromDate, getFormatPartitionValue | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/properties/DistributionSpecHash.java` score=`67.5`
  - production expansion path terms: distribution, hash | production expansion symbol terms: distribution, hash, index, partition, shuffle | matched production symbols: DistributionSpecHash, merge, getShuffleType, getSelectedIndexId, getPartitionIds, satisfy | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/planner/HashDistributionPruner.java` score=`67.5`
  - production expansion path terms: distribution, hash | production expansion symbol terms: distribution, hash, key, partition, prune | matched production symbols: HashDistributionPruner, prune | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/properties/ShuffleKeyPruneUtils.java` score=`66.0`
  - production expansion path terms: key, prune, shuffle | production expansion symbol terms: key, partition, prune, shuffle | matched production symbols: ShuffleKeyPruneUtils, selectBestShuffleKeyForAgg, selectOptimalShuffleKeys, sortShuffleKeysByTypePriority, tryFindOptimalShuffleKeyForJoinWithDistributeColumns, selectOptimalJoinShuffleKeysFromPairs | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/PushDownAggContext.java` score=`66.0`
  - production expansion symbol terms: aggregate, functions, hash, key | matched production symbols: aggFuncAndGroupKeyAllEmpty, hasVolatileFunctions, getAliasMap, getAggFunctions, forOneBranch, getAggFunctionsInputSlots | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/DecomposeRepeatWithPreAggregation.java` score=`65.5`
  - production expansion symbol terms: aggregate, index, key, partition, shuffle | matched production symbols: visitLogicalAggregate, getAggFuncSlotMap, constructAgg, constructProject, constructUnion, canOptimize | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SlotTypeReplacer.java` score=`65.5`
  - production expansion symbol terms: aggregate, check, index, key, partition | matched production symbols: visitLogicalPartitionTopN, visitLogicalAggregate, replaceOrderKeys, replaceIcebergAccessPathToId, tryRecordReplaceSlots | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateMaterializedViewCommand.java` score=`65.5`
  - production expansion symbol terms: aggregate, check, ddl, index, key | matched production symbols: getBaseIndexName, getWhereClauseItemColumn, visitLogicalAggregate, setKeyForSelectItems, buildMVColumnItem, getAggFunctionFirstParam | FE Nereids rule/planner semantic supporting surface

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/exec/common/agg_utils.h` score=`-47.0`
  - production expansion symbol terms: aggregate, hash, index, key | matched production symbols: init, AggregateDataContainer, _size_of_key, append_data, HashTable, container | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/columns_hashing.h` score=`-70.0`
  - production expansion symbol terms: hash, key | matched production symbols: get_key_sizes, HashMethodOneNumber, HashMethodString, columns_hashing_impl, HashMethodSerialized, HashMethodKeysFixed | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/columns_hashing_impl.h` score=`-62.5`
  - production expansion symbol terms: check, hash, key | matched production symbols: check, HashMethodBase, find_key_with_hash, find_key_impl | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/data_gen_functions/vnumbers_tvf.cpp` score=`-73.0`
  - production expansion path terms: cpp, functions | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/distinct_agg_utils.h` score=`-62.0`
  - production expansion symbol terms: hash, key | matched production symbols: DistinctHashSetType, DistinctPhase2HashSetType, init | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash.h` score=`-64.0`
  - production expansion path terms: hash | production expansion symbol terms: hash, key | matched production symbols: int_hash_crc32, default_hash64, DefaultHash, operator, HashCRC32, hash_crc32 | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_crc32_return32.h` score=`-64.0`
  - production expansion path terms: hash | production expansion symbol terms: hash, key | matched production symbols: HashCRC32Return32, operator | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_key_type.h` score=`-58.0`
  - production expansion path terms: hash, key | production expansion symbol terms: hash, key | matched production symbols: HashKeyType, get_hash_key_type_with_phase, get_hash_key_type_with_fixed, get_hash_key_type_fixed, get_hash_key_type | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_map.h` score=`-56.5`
  - production expansion path terms: hash | production expansion symbol terms: check, hash, key | matched production symbols: HashMapCell, get_first, get_key, key_equals, set_hash, get_hash | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_map_context.h` score=`-64.0`
  - production expansion path terms: hash | production expansion symbol terms: hash, key | matched production symbols: DataWithNullKey, init_hash_values, lazy_emplace, is_string_hash_map, try_presis_key, constexpr | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_map_util.h` score=`-73.0`
  - production expansion path terms: hash, util | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_table.h` score=`-41.5`
  - production expansion path terms: hash | production expansion symbol terms: check, hash, key, storage, unique | matched production symbols: HashTableNoState, check, VoidKey, HashTableCell, get_value, get_key | BE runtime/engine candidate lacks runtime/profile/crash evidence

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/processor/post/ShuffleKeyPruner.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalAggregate.java`

### Deferred BE candidates
- None

## Context files

### 1. `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
- score: `416.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL correctness tasks require minimal SQL regression case. | Executable declarative test candidate from be_integer_modulo_boundary. | Token overlap: functions, groovy, math, math_functions, mod, query, query_p0, regression, regression_test_suites_query_p0_sql_functions_math_functions_test_mod_groovy, sql | Exact identifier overlap: mod | Exact identifier overlap: properties, key, hash, replication_num (file content) | semantic path term:math_functions | semantic path term:mod | semantic path term:query | semantic path term:sql | test context preferred for active semantic profile
- matched terms: `functions`, `groovy`, `math`, `math_functions`, `mod`, `p0`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_math_functions_test_mod_groovy`, `sql`, `sql_functions`
- snippets:
  - lines 4-40: matched task/root-cause token

### 2. `be/src/exprs/function/modulo.cpp`
- score: `374.5` bucket=`primary` priority=`high` source=`root-cause+heuristic`
- reason: Declarative production candidate from be_integer_modulo_boundary. | BE execution/vectorized module inferred. | Token overlap: argument, check, column, cpp, create, division, mod, modulo, signed | Exact identifier overlap: mod, modulo | Exact identifier overlap: mod (file content) | semantic path term:mod | semantic path term:modulo | semantic symbol term:mod,modulo,pmod,apply
- matched terms: `argument`, `check`, `column`, `cpp`, `create`, `division`, `mod`, `modulo`, `signed`
- relevant symbols:
  - `function` `throw_if_division_leads_to_FPE` line=42
  - `function` `constexpr` line=45
  - `class` `FunctionMod` line=56
  - `function` `create` line=63
  - `struct` `ModNumericImpl` line=360
  - `function` `get_variadic_argument_types` line=369
  - `function` `constant_constant` line=371
  - `function` `vector_constant` line=379
- snippets:
  - lines 24-60: matched function symbol throw_if_division_leads_to_FPE
  - lines 342-378: matched struct symbol ModNumericImpl
  - lines 392-428: matched function symbol vector_vector

### 3. `fe/fe-core/src/main/java/org/apache/doris/nereids/util/TypeCoercionUtils.java`
- score: `0.0` bucket=`supporting` priority=`high` source=`explicit-read-only-context`
- reason: Confirm arithmetic Mod operand promotion before selecting a SQL control for another physical integer width. This FE code is read only.
- relevant symbols:
  - `method` `implicitCast` line=184
  - `method` `implicitCastPrimitive` line=233
  - `method` `implicitCastPrimitiveInternal` line=254
  - `method` `getNumResultType` line=417
  - `method` `castIfNotMatchType` line=439
  - `method` `matchesType` line=447
  - `method` `castIfNotSameType` line=478
  - `method` `isNoOpCastCompatible` line=491
- snippets:
  - lines 166-202: matched method symbol implicitCast
  - lines 215-251: matched method symbol implicitCastPrimitive
  - lines 399-435: matched method symbol getNumResultType

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/types/DataType.java`
- score: `0.0` bucket=`supporting` priority=`high` source=`explicit-read-only-context`
- reason: Confirm INT promotion resolves to BIGINT so an INT SQL operand is not misreported as native INT execution coverage. Read only.
- relevant symbols:
  - `method` `toSql` line=515
  - `method` `acceptsType` line=530
  - `method` `sameType` line=537
  - `method` `hashCode` line=561
  - `method` `isIntegerLikeType` line=569
  - `method` `isIntegerType` line=585
  - `method` `isJsonType` line=665
  - `method` `rangeLength` line=869
- snippets:
  - lines 497-533: matched method symbol toSql
  - lines 543-579: matched method symbol hashCode
  - lines 51-87: matched task/root-cause token

### 5. `regression-test/framework/src/main/groovy/org/apache/doris/regression/util/OutputUtils.groovy`
- score: `0.0` bucket=`supporting` priority=`high` source=`explicit-read-only-context`
- reason: Confirm sequential golden output parsing so new operand-shape blocks remain in actual suite execution order. Read only.
- snippets:
  - lines 40-76: matched task/root-cause token
  - lines 77-113: matched task/root-cause token
  - lines 122-158: matched task/root-cause token

### 6. `be/src/core/column/column_decimal.h`
- score: `374.0` bucket=`primary` priority=`high` source=`direct-include-companion`
- reason: Direct repository header included by be/src/exprs/function/modulo.cpp; companion of a high-confidence C/C++ implementation candidate.
- matched terms: `argument`, `check`, `column`, `cpp`, `create`, `division`, `mod`, `modulo`, `signed`
- relevant symbols:
  - `class` `SipHash` line=43
  - `class` `ColumnSorter` line=48
  - `function` `Base` line=59
  - `class` `ColumnDecimal` line=80
  - `function` `insert_value` line=229
  - `function` `decimalv2_do_crc` line=311
- snippets:
  - lines 25-61: matched class symbol SipHash
  - lines 62-98: matched class symbol ColumnDecimal
  - lines 211-247: matched function symbol insert_value

### 7. `be/src/core/column/column_vector.h`
- score: `374.0` bucket=`primary` priority=`high` source=`direct-include-companion`
- reason: Direct repository header included by be/src/exprs/function/modulo.cpp; companion of a high-confidence C/C++ implementation candidate.
- matched terms: `argument`, `check`, `column`, `cpp`, `create`, `division`, `mod`, `modulo`, `signed`
- relevant symbols:
  - `class` `SipHash` line=53
  - `struct` `ProcessHashTableProbe` line=57
  - `class` `ColumnSorter` line=62
  - `class` `ColumnVector` line=71
  - `struct` `doris` line=81
  - `function` `ColumnVector` line=92
  - `function` `ColumnVector` line=93
  - `function` `insert_many_vals` line=114
- snippets:
  - lines 35-71: matched class symbol SipHash
  - lines 74-110: matched function symbol ColumnVector
  - lines 117-153: matched function symbol insert_date_column

### 8. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalAggregate.java`
- score: `439.0` bucket=`primary` priority=`high` source=`test-to-production-expansion`
- reason: test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: aggregate | production expansion symbol terms: aggregate, hash, index, partition, unique | matched production symbols: LogicalAggregate, getOutputExpression, getPartitionExpressions, withPartitionExpressions, hashCode, withChildren | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: aggregate, hash, index, nereids, partition, plan, sql, unique | Exact identifier overlap: hash | Exact identifier overlap: properties, hash (file content) | semantic path term:agg | semantic path term:aggregate | semantic path term:nereids | semantic symbol term:aggregate,plan,groupby,source,slot
- matched terms: `aggregate`, `hash`, `index`, `nereids`, `partition`, `plan`, `sql`, `unique`
- relevant symbols:
  - `class` `LogicalAggregate` line=67
  - `method` `getOutputExpression` line=180
  - `method` `getOutputExprsSql` line=184
  - `method` `accept` line=274
  - `method` `getPartitionExpressions` line=286
  - `method` `withPartitionExpressions` line=290
  - `method` `hashCode` line=325
  - `method` `withChildren` line=331
- snippets:
  - lines 49-85: matched class symbol LogicalAggregate
  - lines 162-198: matched method symbol getOutputExpression
  - lines 256-292: matched method symbol accept

### 9. `fe/fe-core/src/main/java/org/apache/doris/nereids/processor/post/ShuffleKeyPruner.java`
- score: `429.0` bucket=`primary` priority=`high` source=`test-to-production-expansion`
- reason: test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: key, shuffle | production expansion symbol terms: aggregate, distribution, hash, key, partition, prune, shuffle | matched production symbols: ShuffleKeyPruner, PruneCtx, ShuffleKeyPruneRewriter, visitPhysicalDistribute, visitPhysicalHashJoin, visitPhysicalHashAggregate | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: aggregate, distribution, hash, key, nereids, num, operation, partition, plan, prune | Exact identifier overlap: hash, key | Exact identifier overlap: properties (file content) | semantic path term:nereids | semantic symbol term:plan,rewrite,aggregate,sink
- matched terms: `aggregate`, `distribution`, `hash`, `key`, `nereids`, `num`, `operation`, `partition`, `plan`, `prune`, `shuffle`, `table`
- relevant symbols:
  - `class` `ShuffleKeyPruner` line=77
  - `method` `processRoot` line=80
  - `class` `PruneCtx` line=91
  - `class` `ShuffleKeyPruneRewriter` line=106
  - `method` `visitPhysicalDistribute` line=108
  - `method` `visitPhysicalHashJoin` line=113
  - `method` `visitPhysicalHashAggregate` line=125
  - `method` `visitPhysicalCTEAnchor` line=139
- snippets:
  - lines 59-95: matched class symbol ShuffleKeyPruner
  - lines 107-143: matched method symbol visitPhysicalHashAggregate
  - lines 147-183: matched method symbol visitAbstractPhysicalSort

### 10. `regression-test/suites/ddl_p0/unique_aggregate_key_hash_check.groovy`
- score: `382.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: aggregate, check, ddl, ddl_p0, groovy, hash, key, regression, regression_test_suites_ddl_p0_unique_aggregate_key_hash_check_groovy, suites | Exact identifier overlap: hash, key | Exact identifier overlap: properties, key, hash (file content) | semantic path term:agg | semantic path term:aggregate | test context preferred for active semantic profile
- matched terms: `aggregate`, `check`, `ddl`, `ddl_p0`, `groovy`, `hash`, `key`, `p0`, `regression`, `regression_test_suites_ddl_p0_unique_aggregate_key_hash_check_groovy`, `suites`, `unique`
- snippets:
  - lines 13-35: matched task/root-cause token
  - lines 40-66: matched task/root-cause token

### 11. `regression-test/suites/nereids_p0/hash_shuffle_key_prune/hash_shuffle_key_prune.groovy`
- score: `376.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: groovy, hash, hash_shuffle_key_prune, key, nereids, nereids_p0, prune, regression, regression_test_suites_nereids_p0_hash_shuffle_key_prune_hash_shuffle_key_prune_groovy, shuffle | Exact identifier overlap: hash, key | Exact identifier overlap: properties, hash, replication_num (file content) | semantic path term:nereids | test context preferred for active semantic profile
- matched terms: `groovy`, `hash`, `hash_shuffle_key_prune`, `key`, `nereids`, `nereids_p0`, `p0`, `prune`, `regression`, `regression_test_suites_nereids_p0_hash_shuffle_key_prune_hash_shuffle_key_prune_groovy`, `shuffle`, `suites`
- snippets:
  - lines 14-36: matched task/root-cause token

## Inline snippets

### 1. `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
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

### 2. `be/src/exprs/function/modulo.cpp`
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
Lines 342-378: matched struct symbol ModNumericImpl
```text
  342:                                         type_result, check_overflow_for_decimal);
  343:                                 return true;
  344:                             })) {
  345:                     throw Exception(ErrorCode::INTERNAL_ERROR,
  346:                                     "Wrong type. Expected: Decimal, Actually: {}",
  347:                                     type_to_string(res_data_type->get_primitive_type()));
  348:                 }
  349:             }
  350:         } else {
  351:             res = Impl::vector_vector(column_left->get_ptr(), column_right->get_ptr());
  352:         }
  353:         return res;
  354:     }
  355: };
  356: 
  357: static const DecimalV2Value one(1, 0);
  358: 
  359: template <typename Impl>
  360: struct ModNumericImpl {
  361:     static constexpr auto name = Impl::name;
  362:     static constexpr bool result_is_decimal = false;
  363:     using ArgA = typename Impl::ArgA;
  364:     using ArgB = typename Impl::ArgB;
  365:     using ColumnType = typename Impl::ColumnType;
  366:     using DataTypeA = typename Impl::DataTypeA;
  367:     using DataTypeB = typename Impl::DataTypeB;
  368: 
  369:     static DataTypes get_variadic_argument_types() { return Impl::get_variadic_argument_types(); }
  370: 
  371:     static ColumnPtr constant_constant(ArgA a, ArgB b) {
  372:         auto column_result = ColumnType ::create(1);
  373: 
  374:         auto null_map = ColumnUInt8::create(1, 0);
  375:         column_result->get_element(0) = Impl::apply(a, b, null_map->get_element(0));
  376:         return ColumnNullable::create(std::move(column_result), std::move(null_map));
  377:     }
  378: 
```

### 3. `fe/fe-core/src/main/java/org/apache/doris/nereids/util/TypeCoercionUtils.java`
Lines 166-202: matched method symbol implicitCast
```text
  166:             Expression originExpr, Expression result, ExpressionRewriteContext context) {
  167:         DataType originDataType = originExpr.getDataType();
  168:         DataType newDataType = result.getDataType();
  169:         if (originDataType.equals(newDataType)) {
  170:             return result;
  171:         }
  172:         // backend can direct use all string like type without cast
  173:         if (originDataType.isStringLikeType() && newDataType.isStringLikeType()) {
  174:             return result;
  175:         }
  176:         return FoldConstantRuleOnFE.PATTERN_MATCH_INSTANCE.visitCast(
  177:                 new Cast(result, originDataType), context
  178:         );
  179:     }
  180: 
  181:     /**
  182:      * Return Optional.empty() if we cannot do implicit cast.
  183:      */
  184:     public static Optional<DataType> implicitCast(DataType input, DataType expected) {
  185:         if (input instanceof ArrayType && expected instanceof ArrayType) {
  186:             Optional<DataType> itemType = implicitCast(
  187:                     ((ArrayType) input).getItemType(), ((ArrayType) expected).getItemType());
  188:             return itemType.map(ArrayType::of);
  189:         } else if (input instanceof MapType && expected instanceof MapType) {
  190:             Optional<DataType> keyType = implicitCast(
  191:                     ((MapType) input).getKeyType(), ((MapType) expected).getKeyType());
  192:             Optional<DataType> valueType = implicitCast(
  193:                     ((MapType) input).getValueType(), ((MapType) expected).getValueType());
  194:             if (keyType.isPresent() && valueType.isPresent()) {
  195:                 return Optional.of(MapType.of(keyType.get(), valueType.get()));
  196:             }
  197:             return Optional.empty();
  198:         } else if (input instanceof StructType && expected instanceof StructType) {
  199:             List<StructField> inputFields = ((StructType) input).getFields();
  200:             List<StructField> expectedFields = ((StructType) expected).getFields();
  201:             if (inputFields.size() != expectedFields.size()) {
  202:                 return Optional.empty();
```
Lines 215-251: matched method symbol implicitCastPrimitive
```text
  215:                 }
  216:             }
  217:             return Optional.of(new StructType(newFields));
  218:         } else if (input instanceof VariantType
  219:                 && ((VariantType) input).isExecutionV2() && expected instanceof JsonType) {
  220:             // JSON functions require users to make this representation change explicit.
  221:             return Optional.empty();
  222:         } else if (input instanceof VariantType && (expected.isNumericType() || expected.isStringLikeType())) {
  223:             // variant could implicit cast to numric types and string like types
  224:             return Optional.of(expected);
  225:         } else {
  226:             return implicitCastPrimitive(input, expected);
  227:         }
  228:     }
  229: 
  230:     /**
  231:      * Return Optional.empty() if we cannot do implicit cast.
  232:      */
  233:     public static Optional<DataType> implicitCastPrimitive(DataType input, DataType expected) {
  234:         Optional<DataType> castType = implicitCastPrimitiveInternal(input, expected);
  235:         // TODO: complete the cast logic like FunctionCallExpr.analyzeImpl
  236:         boolean legacyCastCompatible = false;
  237:         try {
  238:             if (!(expected instanceof AnyDataType) && !(expected instanceof FollowToAnyDataType)) {
  239:                 legacyCastCompatible = !input.toCatalogDataType().matchesType(expected.toCatalogDataType());
  240:             }
  241:         } catch (Throwable t) {
  242:             // ignore.
  243:         }
  244:         if (!castType.isPresent() && legacyCastCompatible) {
  245:             castType = Optional.of(expected);
  246:         }
  247:         return castType;
  248:     }
  249: 
  250:     /**
  251:      * Return Optional.empty() if we cannot do implicit cast.
```

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/types/DataType.java`
Lines 497-533: matched method symbol toSql
```text
  497:                         ((org.apache.doris.catalog.VariantType) type).getEnableNestedGroup(),
  498:                         ((org.apache.doris.catalog.VariantType) type).isComputeV2());
  499:             }
  500:             return VariantType.INSTANCE;
  501:         } else {
  502:             return UnsupportedType.INSTANCE;
  503:         }
  504:     }
  505: 
  506:     /**
  507:      * convert nereids's data type to legacy catalog data type
  508:      * @return legacy catalog data type
  509:      */
  510:     public abstract Type toCatalogDataType();
  511: 
  512:     /**
  513:      * sql format of this type
  514:      */
  515:     public abstract String toSql();
  516: 
  517:     @Override
  518:     public String toString() {
  519:         return toSql();
  520:     }
  521: 
  522:     public String typeName() {
  523:         return this.getClass().getSimpleName().replace("Type", "").toLowerCase(Locale.ROOT);
  524:     }
  525: 
  526:     public DataType defaultConcreteType() {
  527:         return this;
  528:     }
  529: 
  530:     public boolean acceptsType(DataType other) {
  531:         return sameType(other);
  532:     }
  533: 
```
Lines 543-579: matched method symbol hashCode
```text
  543:     }
  544: 
  545:     @Override
  546:     public boolean equals(Object o) {
  547:         if (this == o) {
  548:             return true;
  549:         }
  550:         if (o == null || getClass() != o.getClass()) {
  551:             return false;
  552:         }
  553:         return true;
  554:     }
  555: 
  556:     public boolean equalsForRecursiveCte(Object o) {
  557:         return equals(o);
  558:     }
  559: 
  560:     @Override
  561:     public int hashCode() {
  562:         return 0;
  563:     }
  564: 
  565:     public boolean isBooleanType() {
  566:         return this instanceof BooleanType;
  567:     }
  568: 
  569:     public boolean isIntegerLikeType() {
  570:         return this instanceof IntegralType && !(this instanceof LargeIntType);
  571:     }
  572: 
  573:     public boolean isFloatLikeType() {
  574:         return this.isFloatType() || isDoubleType();
  575:     }
  576: 
  577:     public boolean isTinyIntType() {
  578:         return this instanceof TinyIntType;
  579:     }
```

### 5. `regression-test/framework/src/main/groovy/org/apache/doris/regression/util/OutputUtils.groovy`
Lines 40-76: matched task/root-cause token
```text
   40:     }
   41: 
   42:     static String toCsvString(Object cell) {
   43:         StringWriter writer = new StringWriter()
   44:         def printer = new CSVPrinter(new PrintWriter(writer), CSVFormat.MYSQL)
   45:         printer.print(cell)
   46:         return writer.toString()
   47:     }
   48: 
   49:     static String toCsvString(List<Object> row) {
   50:         StringWriter writer = new StringWriter()
   51:         def printer = new CSVPrinter(new PrintWriter(writer), CSVFormat.MYSQL)
   52:         for (int i = 0; i < row.size(); ++i) {
   53:             printer.print(row.get(i))
   54:         }
   55:         return writer.toString()
   56:     }
   57: 
   58:     static String checkCell(String info, int line, String expectCell, String realCell, String dataType) {
   59:         if (dataType == "FLOAT" || dataType == "DOUBLE" || dataType == "DECIMAL") {
   60:             Boolean expectNull = expectCell.equals("\\\\N")
   61:             Boolean actualNull = realCell.equals("\\\\N")
   62:             Boolean expectNan = expectCell.equalsIgnoreCase("nan") || expectCell.equalsIgnoreCase("-nan")
   63:             Boolean actualNan = realCell.equalsIgnoreCase("nan") || realCell.equalsIgnoreCase("-nan")
   64:             Boolean expectInf = expectCell.equalsIgnoreCase("inf") || expectCell.equalsIgnoreCase("infinity")
   65:             Boolean actualInf = realCell.equalsIgnoreCase("inf") || realCell.equalsIgnoreCase("infinity")
   66:             Boolean expectMinusInf = expectCell.equalsIgnoreCase("-inf") || expectCell.equalsIgnoreCase("-infinity")
   67:             Boolean actualMinusInf = realCell.equalsIgnoreCase("-inf") || realCell.equalsIgnoreCase("-infinity")
   68: 
   69:             if (expectNull != actualNull || expectNan != actualNan || expectInf != actualInf || expectMinusInf != actualMinusInf) {
   70:                 return "${info}, line ${line}, ${dataType} result mismatch.\nExpect cell: ${expectCell}\nBut real is: ${realCell}"
   71:             } else if (!expectNull) {
   72:                 if (expectNull || expectNan || expectInf || expectMinusInf) {
   73:                     return null
   74:                 }
   75:                 // both are not null
   76:                 double expectDouble = Double.parseDouble(expectCell)
```
Lines 77-113: matched task/root-cause token
```text
   77:                 double realDouble = Double.parseDouble(realCell)
   78: 
   79:                 double realRelativeError = Math.abs(expectDouble - realDouble) / Math.abs(realDouble)
   80:                 double expectRelativeError = 1e-8
   81:                 if (dataType == "FLOAT") {
   82:                     // For FLOAT, we use 1e-6 as the relative error
   83:                     expectRelativeError = 1e-6
   84:                 }
   85: 
   86:                 if (expectRelativeError < realRelativeError) {
   87:                     // Keep the scale of low precision data to solve TPCH cases like:
   88:                     // "Expect cell is: 0.0395, But real is: 0.039535109"
   89:                     int expectDecimalPlaces = expectCell.contains(".") ? expectCell.length() - expectCell.lastIndexOf(".") - 1 : 0
   90:                     int realDecimalPlaces = realCell.contains(".") ? realCell.length() - realCell.lastIndexOf(".") - 1 : 0
   91:                     if (expectDecimalPlaces != realDecimalPlaces) {
   92:                         int lowDecimalPlaces = Math.min(expectDecimalPlaces, realDecimalPlaces)
   93:                         double lowNumber = expectDecimalPlaces < realDecimalPlaces ? expectDouble : realDouble
   94:                         double highNumber = expectDecimalPlaces < realDecimalPlaces ? realDouble : expectDouble
   95:                         if (new BigDecimal(highNumber).setScale(lowDecimalPlaces, RoundingMode.HALF_UP).doubleValue() == lowNumber) {
   96:                             return null
   97:                         }
   98:                     }
   99:                     return "${info}, line ${line}, ${dataType} result mismatch.\nExpect cell is: ${expectCell}\nBut real is   : ${realCell}\nrelative error is: ${realRelativeError}, bigger than ${expectRelativeError}"
  100:                 }
  101:             }
  102:         } else if(dataType == "DATE" || dataType =="DATETIME") {
  103:             expectCell = expectCell.replace("T", " ")
  104:             realCell = realCell.replace("T", " ")
  105: 
  106:             if(!expectCell.equals(realCell)) {
  107:                 return "${info}, line ${line}, ${dataType} result mismatch.\nExpect cell is: ${expectCell}\nBut real is   : ${realCell}"
  108:             }
  109:         } else {
  110:             if(!expectCell.equals(realCell)) {
  111:                 return "${info}, line ${line}, ${dataType} result mismatch.\nExpect cell is: ${expectCell}\nBut real is   : ${realCell}"
  112:             }
  113:         }
```

### 6. `be/src/core/column/column_decimal.h`
Lines 25-61: matched class symbol SipHash
```text
   25: #include <stdint.h>
   26: #include <string.h>
   27: #include <sys/types.h>
   28: 
   29: #include <algorithm>
   30: #include <boost/iterator/iterator_facade.hpp>
   31: #include <vector>
   32: 
   33: #include "core/assert_cast.h"
   34: #include "core/column/column.h"
   35: #include "core/cow.h"
   36: #include "core/data_type/primitive_type.h"
   37: #include "core/field.h"
   38: #include "core/pod_array_fwd.h"
   39: #include "core/string_ref.h"
   40: #include "core/typeid_cast.h"
   41: #include "core/types.h"
   42: 
   43: class SipHash;
   44: 
   45: namespace doris {
   46: #include "common/compile_check_begin.h"
   47: class Arena;
   48: class ColumnSorter;
   49: /// PaddedPODArray extended by Decimal scale
   50: template <typename T>
   51: class DecimalPaddedPODArray : public PaddedPODArray<T> {
   52: public:
   53:     using Base = PaddedPODArray<T>;
   54:     using Base::operator[];
   55: 
   56:     DecimalPaddedPODArray(size_t size, UInt32 scale_) : Base(size), scale(scale_) {}
   57: 
   58:     DecimalPaddedPODArray(const DecimalPaddedPODArray& other)
   59:             : Base(other.begin(), other.end()), scale(other.scale) {}
   60: 
   61:     DecimalPaddedPODArray(DecimalPaddedPODArray&& other) {
```
Lines 62-98: matched class symbol ColumnDecimal
```text
   62:         this->swap(other);
   63:         std::swap(scale, other.scale);
   64:     }
   65: 
   66:     DecimalPaddedPODArray& operator=(DecimalPaddedPODArray&& other) {
   67:         this->swap(other);
   68:         std::swap(scale, other.scale);
   69:         return *this;
   70:     }
   71: 
   72:     UInt32 get_scale() const { return scale; }
   73: 
   74: private:
   75:     UInt32 scale;
   76: };
   77: 
   78: /// A ColumnVector for Decimals
   79: template <PrimitiveType T>
   80: class ColumnDecimal final : public COWHelper<IColumn, ColumnDecimal<T>> {
   81:     static_assert(is_decimal(T));
   82: 
   83: private:
   84:     using Self = ColumnDecimal;
   85:     friend class COWHelper<IColumn, Self>;
   86: 
   87: public:
   88:     // value_type is decimal32/64/128/256 type
   89:     using value_type = typename PrimitiveTypeTraits<T>::CppType;
   90:     using CppNativeType = value_type::NativeType;
   91:     using Container = DecimalPaddedPODArray<value_type>;
   92: 
   93: private:
   94:     ColumnDecimal(const size_t n, UInt32 scale_) : data(n, scale_), scale(scale_) {}
   95: 
   96:     ColumnDecimal(const ColumnDecimal& src) : data(src.data), scale(src.scale) {}
   97: 
   98: public:
```

### 7. `be/src/core/column/column_vector.h`
Lines 35-71: matched class symbol SipHash
```text
   35: #include <vector>
   36: 
   37: #include "common/compare.h"
   38: #include "common/compiler_util.h" // IWYU pragma: keep
   39: #include "common/status.h"
   40: #include "core/assert_cast.h"
   41: #include "core/column/column.h"
   42: #include "core/cow.h"
   43: #include "core/data_type/define_primitive_type.h"
   44: #include "core/data_type/primitive_type.h"
   45: #include "core/field.h"
   46: #include "core/pod_array_fwd.h"
   47: #include "core/string_ref.h"
   48: #include "core/types.h"
   49: #include "core/uint24.h"
   50: #include "core/value/vdatetime_value.h"
   51: #include "util/unaligned.h"
   52: 
   53: class SipHash;
   54: 
   55: namespace doris {
   56: template <int JoinOpType>
   57: struct ProcessHashTableProbe;
   58: }
   59: 
   60: namespace doris {
   61: class Arena;
   62: class ColumnSorter;
   63: } // namespace doris
   64: 
   65: namespace doris {
   66: #include "common/compile_check_begin.h"
   67: 
   68: /** A template for columns that use a simple array to store.
   69:  */
   70: template <PrimitiveType T>
   71: class ColumnVector final : public COWHelper<IColumn, ColumnVector<T>> {
```
Lines 74-110: matched function symbol ColumnVector
```text
   74:                   T == TYPE_TIMESTAMPTZ);
   75: 
   76: private:
   77:     using Self = ColumnVector;
   78:     friend class COWHelper<IColumn, Self>;
   79: 
   80:     template <int JoinOpType>
   81:     friend struct doris::ProcessHashTableProbe;
   82: 
   83:     struct less;
   84:     struct greater;
   85: 
   86: public:
   87:     using value_type = typename PrimitiveTypeTraits<T>::CppType;
   88:     using Container = PaddedPODArray<value_type>;
   89: 
   90: private:
   91:     ColumnVector() = default;
   92:     explicit ColumnVector(const size_t n) : data(n) {}
   93:     explicit ColumnVector(const size_t n, const value_type x) : data(n, x) {}
   94:     ColumnVector(const ColumnVector& src) : data(src.data.begin(), src.data.end()) {}
   95: 
   96:     /// Sugar constructor.
   97:     ColumnVector(std::initializer_list<value_type> il) : data {il} {}
   98: 
   99: public:
  100:     size_t size() const override { return data.size(); }
  101: 
  102:     StringRef get_data_at(size_t n) const override {
  103:         return {reinterpret_cast<const char*>(&data[n]), sizeof(data[n])};
  104:     }
  105: 
  106:     void insert_from(const IColumn& src, size_t n) override {
  107:         data.push_back(assert_cast<const Self&, TypeCheckOnRelease::DISABLE>(src).get_data()[n]);
  108:     }
  109: 
  110:     void insert_data(const char* pos, size_t /*length*/) override {
```

### 8. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalAggregate.java`
Lines 49-85: matched class symbol LogicalAggregate
```text
   49: import java.util.Optional;
   50: import java.util.stream.Collectors;
   51: 
   52: /**
   53:  * Logical Aggregate plan.
   54:  * <p>
   55:  * For example SQL:
   56:  * <p>
   57:  * select a, sum(b), c from table group by a, c;
   58:  * <p>
   59:  * groupByExpressions: Column field after group by. eg: a, c;
   60:  * outputExpressions: Column field after select. eg: a, sum(b), c;
   61:  * <p>
   62:  * Each agg node only contains the select statement field of the same layer,
   63:  * and other agg nodes in the subquery contain.
   64:  * Note: In general, the output of agg is a subset of the group by column plus aggregate column.
   65:  * In special cases. this relationship does not hold. for example, select k1+1, sum(v1) from table group by k1.
   66:  */
   67: public class LogicalAggregate<CHILD_TYPE extends Plan>
   68:         extends LogicalUnary<CHILD_TYPE>
   69:         implements Aggregate<CHILD_TYPE> {
   70: 
   71:     private final List<Expression> groupByExpressions;
   72:     private final List<NamedExpression> outputExpressions;
   73: 
   74:     // When there are grouping sets/rollup/cube, LogicalAgg is generated by LogicalRepeat.
   75:     private final Optional<LogicalRepeat<?>> sourceRepeat;
   76: 
   77:     private final boolean normalized;
   78:     private final boolean ordinalIsResolved;
   79:     private final boolean generated;
   80:     private final boolean hasPushed;
   81:     private final boolean withInProjection;
   82:     private final Optional<List<Expression>> partitionExpressions;
   83: 
   84:     /**
   85:      * Desc: Constructor for LogicalAggregate.
```
Lines 162-198: matched method symbol getOutputExpression
```text
  162:         this.ordinalIsResolved = ordinalIsResolved;
  163:         this.generated = generated;
  164:         this.hasPushed = hasPushed;
  165:         this.sourceRepeat = Objects.requireNonNull(sourceRepeat, "sourceRepeat cannot be null");
  166:         this.withInProjection = withInProjection;
  167:         this.partitionExpressions = partitionExpressions;
  168:     }
  169: 
  170:     @Override
  171:     public List<Expression> getGroupByExpressions() {
  172:         return groupByExpressions;
  173:     }
  174: 
  175:     @Override
  176:     public List<NamedExpression> getOutputExpressions() {
  177:         return outputExpressions;
  178:     }
  179: 
  180:     public NamedExpression getOutputExpression(int index) {
  181:         return outputExpressions.get(index);
  182:     }
  183: 
  184:     public String getOutputExprsSql() {
  185:         return outputExpressions.stream().map(ExpressionTrait::toSql).collect(Collectors.joining(", "));
  186:     }
  187: 
  188:     public Optional<LogicalRepeat<?>> getSourceRepeat() {
  189:         return sourceRepeat;
  190:     }
  191: 
  192:     public boolean isGenerated() {
  193:         return generated;
  194:     }
  195: 
  196:     public boolean hasPushed() {
  197:         return hasPushed;
  198:     }
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
