# Doris Agent Context Pack

- Context pack version: `2026-10-21-v1.30-bound-index-and-stable-reasons`
- Task type: `wrong_result_bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 85832/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-v0161-formal.78PV6p/be-v2/runs/v0161-be-manifest-v2/context-pack/snippets`

## Task

Vectorized modulo on a BIGINT column containing the minimal signed integer raises INVALID_ARGUMENT for divisor minus one. Preserve division-by-zero, NULL, ordinary modulo and other signed widths. CREATE TABLE mod_boundary_input (k BIGINT NOT NULL, d BIGINT NOT NULL) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1 PROPERTIES ('replication_num'='1'); INSERT INTO mod_boundary_input VALUES (-9223372036854775808, -1), (5, 2); SELECT k,d,mod(k,d) FROM mod_boundary_input ORDER BY k; [INVALID_ARGUMENT]Division of minimal signed number by minus one is an undefined behavior, -9223372036854775808 % -1. The remainder values are 0 and 1 with no arithmetic error.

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
- Direct-evidence filter active: `True`; weak context trimmed: `14771`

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
- `hash_shuffle_key_prune`
- `test_dynamic_partition_mod_distribution_key`
- `test_dynamic_partition_mod_distribution_key_restart`
- `unique_aggregate_key_hash_check`

### Active semantic profiles
- `sql_correctness` weight=`high`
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
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/processor/post/ShuffleKeyPruner.java`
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
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, check, functions, index, key, scan, storage, unique | matched production symbols: AggregateStrategies, enablePushDownMinMaxOnUnique, isUniqueKeyTable, enablePushDownCountOnIndex, checkSlotInOrExpression, checkIsNullExpr | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java` score=`133.5`
  - production expansion path terms: scan | production expansion symbol terms: hash, index, key, partition, prune, scan, unique | matched production symbols: LogicalOlapScan, getSelectedPartitionIds, getPartitionPrunablePredicates, withPartitionPrunablePredicates, hasPartitionPredicate, hashCode | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/processor/post/ShuffleKeyPruner.java` score=`129.5`
  - production expansion path terms: key, shuffle | production expansion symbol terms: aggregate, distribution, hash, key, partition, prune, shuffle | matched production symbols: ShuffleKeyPruner, PruneCtx, ShuffleKeyPruneRewriter, visitPhysicalDistribute, visitPhysicalHashJoin, visitPhysicalHashAggregate | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalAggregate.java` score=`126.5`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, hash, index, partition, unique | matched production symbols: LogicalAggregate, getOutputExpression, getPartitionExpressions, withPartitionExpressions, hashCode, withChildren | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalOlapScan.java` score=`126.0`
  - production expansion path terms: scan | production expansion symbol terms: distribution, hash, index, key, partition, scan | matched production symbols: PhysicalOlapScan, getSelectedIndexId, getSelectedPartitionIds, getPartitionPrunablePredicates, hasPartitionPredicate, getDistributionSpec | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java` score=`125.0`
  - production expansion path terms: aggregate, hash | production expansion symbol terms: aggregate, hash, partition, unique | matched production symbols: PhysicalHashAggregate, getPartitionExpressions, getAggregateParam, hashCode, withChildren, withGroupExpression | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java` score=`125.0`
  - production expansion path terms: aggregate, storage | production expansion symbol terms: aggregate, functions, scan, storage | matched production symbols: PhysicalStorageLayerAggregate, withPhysicalOlapScan, withGroupExpression, supportedFunctions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/distribute/worker/job/UnassignedScanBucketOlapTableJob.java` score=`118.5`
  - production expansion path terms: scan | production expansion symbol terms: hash, index, partition, scan, shuffle | matched production symbols: UnassignedScanBucketOlapTableJob, getOlapScanNodes, multipleMachinesParallelization, assignLocalShuffleJobs, splitSerialScanSource, collectScanRanges | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowTabletStorageFormatCommand.java` score=`117.0`
  - production expansion path terms: format, storage | production expansion symbol terms: check, ddl, format, storage | matched production symbols: ShowTabletStorageFormatCommand, checkSupportedInCloudMode | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/PruneFileScanPartition.java` score=`115.5`
  - production expansion path terms: partition, prune, scan | production expansion symbol terms: partition, prune, scan | matched production symbols: PruneFileScanPartition, pruneExternalPartitions, getPartitionColumnsForScan | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/PruneOlapScanPartition.java` score=`115.5`
  - production expansion path terms: partition, prune, scan | production expansion symbol terms: partition, prune, scan | matched production symbols: PruneOlapScanPartition, prunePartition, prunePartitionByFilters, getPartitionSlots, prunePartitionByTabletIds | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewAggregateRule.java` score=`111.5`
  - production expansion path terms: aggregate | production expansion symbol terms: aggregate, check, scan | matched production symbols: AbstractMaterializedViewAggregateRule, aggregateRewriteByView, checkCompatibility, isGroupByEquals, rollup, splitToTopPlanAndAggregate | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/nereids/glue/translator/PhysicalPlanTranslator.java` score=`80.5`
  - production expansion symbol terms: aggregate, check, distribution, hash, partition, scan, storage | matched production symbols: visitPhysicalFileScan, visitPhysicalEsScan, visitPhysicalHudiScan, getPlanFragmentForPhysicalFileScan, visitPhysicalJdbcScan, visitPhysicalOdbcScan | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/analysis/PartitionExprUtil.java` score=`77.5`
  - production expansion path terms: partition, util | production expansion symbol terms: format, hash, key, partition, util | matched production symbols: PartitionExprUtil, getFunctionIntervalInfo, getAddPartitionClauseFromPartitionValues, createPartitionKeyDescWithRange, getPartitionFromDate, getFormatPartitionValue | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/EagerAggRewriter.java` score=`73.5`
  - production expansion symbol terms: aggregate, check, functions, index, key | matched production symbols: containsVolatileGroupKeyAfterProject, visitLogicalAggregate, findCountStarAggFunctionIndex, genAggregate, hasAggNeedJoinMultiplicityRecovery, needJoinMultiplicityRecovery | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SlotTypeReplacer.java` score=`73.0`
  - production expansion symbol terms: aggregate, check, index, key, partition, scan | matched production symbols: visitLogicalPartitionTopN, visitLogicalAggregate, visitLogicalDeferMaterializeOlapScan, visitLogicalFileScan, visitLogicalOlapScan, replaceOrderKeys | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateMaterializedViewCommand.java` score=`73.0`
  - production expansion symbol terms: aggregate, check, ddl, index, key, scan | matched production symbols: getBaseIndexName, getWhereClauseItemColumn, visitLogicalOlapScan, visitLogicalAggregate, setKeyForSelectItems, buildMVColumnItem | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java` score=`73.0`
  - production expansion symbol terms: check, distribution, format, index, key, partition | matched production symbols: setIndexes, setPartitionTableInfo, checkEngineWithCatalog, checkEngineName, validateKeyColumns, validateIcebergRowLineageColumns | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/PlanVisitor.java` score=`73.0`
  - production expansion symbol terms: aggregate, check, hash, partition, scan, storage | matched production symbols: visitLogicalAggregate, visitLogicalCheckPolicy, visitLogicalPartitionTopN, visitPhysicalLazyMaterializeFileScan, visitPhysicalLazyMaterializeTVFScan, visitPhysicalLazyMaterializeOlapScan | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/analysis/IndexDef.java` score=`71.5`
  - production expansion path terms: index | production expansion symbol terms: check, index, key, partition, unique | matched production symbols: IndexDef, getIndexName, getIndexType, getPartitionNamesInfo, IndexType, isInvertedIndex | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/properties/ChildrenPropertiesRegulator.java` score=`70.5`
  - production expansion symbol terms: aggregate, distribution, hash, index, partition, scan, shuffle | matched production symbols: visitPhysicalHashAggregate, shouldBanOnePhaseAgg, skewOnShuffleExpr, excludeElement, onePhaseAggWithDistribute, banAggUnionAll | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/stats/StatsCalculator.java` score=`70.5`
  - production expansion symbol terms: aggregate, check, hash, key, partition, scan, storage | matched production symbols: visitLogicalAggregate, computeDeltaRowCount, getSelectedPartitionRowCount, checkIfUnknownStatsUsedAsKey, getTableRowCount, isRegisteredRowCount | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/planner/OlapScanNode.java` score=`69.0`
  - production expansion path terms: scan | production expansion symbol terms: distribution, hash, index, partition, prune, scan | matched production symbols: OlapScanNode, getScanBackendIds, getScanTabletIds, getSelectedPartitionIds, setSelectedPartitionIds, setSelectedIndexInfo | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/properties/DistributionSpecHash.java` score=`67.5`
  - production expansion path terms: distribution, hash | production expansion symbol terms: distribution, hash, index, partition, shuffle | matched production symbols: DistributionSpecHash, merge, getShuffleType, getSelectedIndexId, getPartitionIds, satisfy | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/exec/common/agg_utils.h` score=`-47.0`
  - production expansion symbol terms: aggregate, hash, index, key | matched production symbols: init, AggregateDataContainer, _size_of_key, append_data, HashTable, container | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/columns_hashing.h` score=`-70.0`
  - production expansion symbol terms: hash, key | matched production symbols: get_key_sizes, HashMethodOneNumber, HashMethodString, columns_hashing_impl, HashMethodSerialized, HashMethodKeysFixed | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/columns_hashing_impl.h` score=`-62.5`
  - production expansion symbol terms: check, hash, key | matched production symbols: check, HashMethodBase, find_key_with_hash, find_key_impl | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/data_gen_functions/vnumbers_tvf.cpp` score=`-65.5`
  - production expansion path terms: cpp, functions | production expansion symbol terms: scan | matched production symbols: VNumbersTVF::set_scan_ranges | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/distinct_agg_utils.h` score=`-62.0`
  - production expansion symbol terms: hash, key | matched production symbols: DistinctHashSetType, DistinctPhase2HashSetType, init | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/format_ip.cpp` score=`-73.0`
  - production expansion path terms: cpp, format | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/format_ip.h` score=`-71.5`
  - production expansion path terms: format | production expansion symbol terms: format | matched production symbols: format_ipv6 | BE runtime/engine candidate lacks runtime/profile/crash evidence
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

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/processor/post/ShuffleKeyPruner.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/Roaring64Map.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/Hll.java`

### Deferred BE candidates
- None

## Context files

### 1. `regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy`
- score: `416.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL correctness tasks require minimal SQL regression case. | Executable declarative test candidate from be_integer_modulo_boundary. | Token overlap: functions, groovy, math, math_functions, mod, query, query_p0, regression, regression_test_suites_query_p0_sql_functions_math_functions_test_mod_groovy, sql | Exact identifier overlap: mod | Exact identifier overlap: hash, key, mod, properties (file content) | semantic path term:math_functions | semantic path term:mod | semantic path term:query | semantic path term:sql | test context preferred for active semantic profile
- matched terms: `functions`, `groovy`, `math`, `math_functions`, `mod`, `p0`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_math_functions_test_mod_groovy`, `sql`, `sql_functions`
- snippets:
  - lines 4-40: matched task/root-cause token

### 2. `be/src/exprs/function/modulo.cpp`
- score: `377.0` bucket=`primary` priority=`high` source=`root-cause+heuristic`
- reason: Declarative production candidate from be_integer_modulo_boundary. | BE execution/vectorized module inferred. | Token overlap: argument, check, column, cpp, create, division, mod, modulo, result, signed | Exact identifier overlap: mod, modulo | Exact identifier overlap: mod (file content) | semantic path term:mod | semantic path term:modulo | semantic symbol term:apply,mod,modulo,pmod
- matched terms: `argument`, `check`, `column`, `cpp`, `create`, `division`, `mod`, `modulo`, `result`, `signed`, `v2`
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

### 3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java`
- score: `455.0` bucket=`primary` priority=`high` source=`test-to-production-expansion`
- reason: test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: scan | production expansion symbol terms: hash, index, key, partition, prune, scan, unique | matched production symbols: LogicalOlapScan, getSelectedPartitionIds, getPartitionPrunablePredicates, withPartitionPrunablePredicates, hasPartitionPredicate, hashCode | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: column, create, hash, index, json, key, nereids, order, other, partition | Exact identifier overlap: hash, key | Exact identifier overlap: key, properties (file content) | semantic path term:nereids | semantic symbol term:plan,qualifier,slot
- matched terms: `column`, `create`, `fe`, `hash`, `index`, `json`, `key`, `nereids`, `order`, `other`, `partition`, `plan`
- relevant symbols:
  - `class` `LogicalOlapScan` line=79
  - `method` `getSelectedPartitionIds` line=315
  - `method` `getPartitionPrunablePredicates` line=319
  - `method` `withPartitionPrunablePredicates` line=329
  - `method` `hasPartitionPredicate` line=341
  - `method` `getTable` line=368
  - `method` `hashCode` line=416
  - `method` `withGroupExpression` line=421
- snippets:
  - lines 61-97: matched class symbol LogicalOlapScan
  - lines 297-333: matched method symbol getSelectedPartitionIds
  - lines 350-386: matched method symbol getTable

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/processor/post/ShuffleKeyPruner.java`
- score: `429.0` bucket=`primary` priority=`high` source=`test-to-production-expansion`
- reason: test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: key, shuffle | production expansion symbol terms: aggregate, distribution, hash, key, partition, prune, shuffle | matched production symbols: ShuffleKeyPruner, PruneCtx, ShuffleKeyPruneRewriter, visitPhysicalDistribute, visitPhysicalHashJoin, visitPhysicalHashAggregate | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: aggregate, distribution, hash, key, nereids, num, operation, partition, plan, prune | Exact identifier overlap: hash, key | Exact identifier overlap: properties (file content) | semantic path term:nereids | semantic symbol term:aggregate,plan,rewrite,sink
- matched terms: `aggregate`, `distribution`, `fe`, `hash`, `key`, `nereids`, `num`, `operation`, `partition`, `plan`, `prune`, `result`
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

### 5. `regression-test/suites/ddl_p0/unique_aggregate_key_hash_check.groovy`
- score: `382.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: aggregate, check, ddl, ddl_p0, groovy, hash, key, regression, regression_test_suites_ddl_p0_unique_aggregate_key_hash_check_groovy, suites | Exact identifier overlap: hash, key | Exact identifier overlap: hash, key, properties (file content) | semantic path term:agg | semantic path term:aggregate | test context preferred for active semantic profile
- matched terms: `aggregate`, `check`, `ddl`, `ddl_p0`, `groovy`, `hash`, `key`, `p0`, `regression`, `regression_test_suites_ddl_p0_unique_aggregate_key_hash_check_groovy`, `suites`, `unique`
- snippets:
  - lines 13-35: matched task/root-cause token
  - lines 36-66: matched task/root-cause token

### 6. `regression-test/suites/nereids_p0/hash_shuffle_key_prune/hash_shuffle_key_prune.groovy`
- score: `376.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: groovy, hash, hash_shuffle_key_prune, key, nereids, nereids_p0, prune, regression, regression_test_suites_nereids_p0_hash_shuffle_key_prune_hash_shuffle_key_prune_groovy, shuffle | Exact identifier overlap: hash, key | Exact identifier overlap: hash, properties, replication_num (file content) | semantic path term:nereids | test context preferred for active semantic profile
- matched terms: `groovy`, `hash`, `hash_shuffle_key_prune`, `key`, `nereids`, `nereids_p0`, `p0`, `prune`, `regression`, `regression_test_suites_nereids_p0_hash_shuffle_key_prune_hash_shuffle_key_prune_groovy`, `shuffle`, `suites`
- snippets:
  - lines 3-39: matched task/root-cause token

### 7. `regression-test/suites/partition_p0/dynamic_partition/test_dynamic_partition_mod_distribution_key.groovy`
- score: `376.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: distribution, dynamic, dynamic_partition, dynamic_partition_mod_distribution_key, groovy, key, mod, partition, partition_p0, regression | Exact identifier overlap: key, mod | Exact identifier overlap: hash, key, properties (file content) | semantic path term:mod | test context preferred for active semantic profile
- matched terms: `distribution`, `dynamic`, `dynamic_partition`, `dynamic_partition_mod_distribution_key`, `groovy`, `key`, `mod`, `p0`, `partition`, `partition_p0`, `regression`, `regression_test_suites_partition_p0_dynamic_partition_test_dynamic_partition_mod_distribution_key_groovy`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 37-67: matched task/root-cause token

### 8. `regression-test/suites/partition_p0/dynamic_partition/test_dynamic_partition_mod_distribution_key_restart.groovy`
- score: `376.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: distribution, dynamic, dynamic_partition, dynamic_partition_mod_distribution_key_restart, groovy, key, mod, partition, partition_p0, regression | Exact identifier overlap: key, mod | Exact identifier overlap: hash, key, properties (file content) | semantic path term:mod | test context preferred for active semantic profile
- matched terms: `distribution`, `dynamic`, `dynamic_partition`, `dynamic_partition_mod_distribution_key_restart`, `groovy`, `key`, `mod`, `p0`, `partition`, `partition_p0`, `regression`, `regression_test_suites_partition_p0_dynamic_partition_test_dynamic_partition_mod_distribution_key_restart_groovy`
- snippets:
  - lines 3-39: matched task/root-cause token
  - lines 40-76: matched task/root-cause token

### 9. `be/src/exec/pipeline/dependency.cpp`
- score: `368.5` bucket=`supporting` priority=`high` source=`heuristic`
- reason: BE execution/vectorized module inferred. | Token overlap: add, aggregate, beexecution, check, column, cpp, hash, key, table | Exact identifier overlap: hash, key | Exact identifier overlap: hash, key (file content) | semantic path term:exec | semantic path term:pipeline | semantic symbol term:aggregate,close,count,finish,read,sink,slot,source
- matched terms: `add`, `aggregate`, `beexecution`, `check`, `column`, `cpp`, `hash`, `key`, `table`
- relevant symbols:
  - `function` `Dependency::_add_block_task` line=58
  - `function` `RuntimeFilterTimer::should_be_check_timeout` line=126
  - `function` `AggSharedState::_get_keys_hash_table` line=201
  - `function` `AggSharedState::build_limit_heap` line=237
  - `function` `AggSharedState::reset_hash_table` line=278
  - `function` `AggSharedState::get_slot_column_id` line=343
  - `function` `AggSharedState::_destroy_agg_status` line=351
  - `function` `SetSharedState::get_hash_table_size` line=372
- snippets:
  - lines 40-76: matched function symbol Dependency::_add_block_task
  - lines 108-144: matched function symbol RuntimeFilterTimer::should_be_check_timeout
  - lines 183-219: matched function symbol AggSharedState::_get_keys_hash_table

### 10. `be/src/exec/operator/streaming_aggregation_operator.cpp`
- score: `368.0` bucket=`supporting` priority=`high` source=`heuristic`
- reason: BE execution/vectorized module inferred. | Token overlap: add, aggregate, beexecution, column, cpp, create, hash, input, invalid_argument, key | Exact identifier overlap: hash, key | Exact identifier overlap: hash, key (file content) | semantic path term:agg | semantic path term:exec | semantic symbol term:aggregate,close,nullable,open,plan
- matched terms: `add`, `aggregate`, `beexecution`, `column`, `cpp`, `create`, `hash`, `input`, `invalid_argument`, `key`, `num`, `table`
- relevant symbols:
  - `function` `StreamingAggLocalState::_get_hash_table_size` line=125
  - `function` `StreamingAggLocalState::_update_memusage_with_serialized_key` line=135
  - `function` `StreamingAggLocalState::_init_hash_method` line=155
  - `function` `StreamingAggLocalState::_should_expand_preagg_hash_tables` line=177
  - `function` `StreamingAggLocalState::_create_agg_status` line=416
  - `function` `StreamingAggLocalState::make_nullable_output_key` line=552
  - `function` `StreamingAggLocalState::_destroy_agg_status` line=561
  - `function` `StreamingAggLocalState::_get_keys_hash_table` line=568
- snippets:
  - lines 107-143: matched function symbol StreamingAggLocalState::_get_hash_table_size
  - lines 159-195: matched function symbol StreamingAggLocalState::_should_expand_preagg_hash_tables
  - lines 398-434: matched function symbol StreamingAggLocalState::_create_agg_status

### 11. `be/src/exec/operator/aggregation_sink_operator.cpp`
- score: `366.0` bucket=`supporting` priority=`high` source=`heuristic`
- reason: BE execution/vectorized module inferred. | Token overlap: aggregate, beexecution, check, cpp, create, hash, key, table | Exact identifier overlap: hash, key | Exact identifier overlap: hash, key (file content) | semantic path term:agg | semantic path term:exec | semantic symbol term:aggregate,close,execute,open,plan,sink
- matched terms: `aggregate`, `beexecution`, `check`, `cpp`, `create`, `hash`, `key`, `table`
- relevant symbols:
  - `function` `AggSinkLocalState::_create_agg_status` line=162
  - `function` `AggSinkLocalState::_execute_without_key` line=179
  - `function` `AggSinkLocalState::_merge_with_serialized_key` line=194
  - `function` `AggSinkLocalState::_update_memusage_with_serialized_key` line=234
  - `function` `AggSinkLocalState::_destroy_agg_status` line=259
  - `function` `AggSinkLocalState::_merge_with_serialized_key_helper` line=269
  - `function` `AggSinkLocalState::_merge_without_key` line=399
  - `function` `AggSinkLocalState::_update_memusage_without_key` line=430
- snippets:
  - lines 144-180: matched function symbol AggSinkLocalState::_create_agg_status
  - lines 216-252: matched function symbol AggSinkLocalState::_update_memusage_with_serialized_key
  - lines 381-417: matched function symbol AggSinkLocalState::_merge_without_key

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

### 3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java`
Lines 61-97: matched class symbol LogicalOlapScan
```text
   61: import org.json.JSONObject;
   62: 
   63: import java.util.ArrayList;
   64: import java.util.Arrays;
   65: import java.util.Collection;
   66: import java.util.Collections;
   67: import java.util.HashMap;
   68: import java.util.List;
   69: import java.util.Locale;
   70: import java.util.Map;
   71: import java.util.Objects;
   72: import java.util.Optional;
   73: import java.util.Set;
   74: import java.util.stream.Collectors;
   75: 
   76: /**
   77:  * Logical OlapScan.
   78:  */
   79: public class LogicalOlapScan extends LogicalCatalogRelation implements OlapScan, SupportPruneNestedColumn {
   80: 
   81:     private static final Logger LOG = LogManager.getLogger(LogicalOlapScan.class);
   82: 
   83:     ///////////////////////////////////////////////////////////////////////////
   84:     // Members for materialized index.
   85:     ///////////////////////////////////////////////////////////////////////////
   86: 
   87:     /**
   88:      * /**
   89:      * The select materialized index id to read data from.
   90:      */
   91:     private final long selectedIndexId;
   92: 
   93:     /**
   94:      * Status to indicate materialized index id is selected or not.
   95:      */
   96:     private final boolean indexSelected;
   97: 
```
Lines 297-333: matched method symbol getSelectedPartitionIds
```text
  297:         this.hints = Objects.requireNonNull(hints, "hints can not be null");
  298:         this.cacheSlotWithSlotName = Objects.requireNonNull(cacheSlotWithSlotName,
  299:                 "mvNameToSlot can not be null");
  300:         this.cachedOutput = Objects.requireNonNull(cachedOutput, "cachedOutput can not be null");
  301:         this.tableSample = tableSample;
  302:         this.directMvScan = directMvScan;
  303:         this.colToSubPathsMap = colToSubPathsMap;
  304:         this.subPathToSlotMap = Maps.newHashMap();
  305:         this.scoreOrderKeys = Utils.fastToImmutableList(scoreOrderKeys);
  306:         this.scoreLimit = scoreLimit;
  307:         this.scoreRangeInfo = scoreRangeInfo;
  308:         this.annOrderKeys = Utils.fastToImmutableList(annOrderKeys);
  309:         this.annLimit = annLimit;
  310:         this.partitionPrunablePredicates = partitionPrunablePredicates == null
  311:                 ? Optional.empty()
  312:                 : partitionPrunablePredicates;
  313:     }
  314: 
  315:     public List<Long> getSelectedPartitionIds() {
  316:         return selectedPartitionIds;
  317:     }
  318: 
  319:     public Optional<PartitionPrunablePredicate> getPartitionPrunablePredicates() {
  320:         return partitionPrunablePredicates;
  321:     }
  322: 
  323:     /**
  324:      * Returns a new {@code LogicalOlapScan} carrying the supplied
  325:      * {@link PartitionPrunablePredicate}. It is preserved across all other
  326:      * {@code with*} builders so partition-derived conjuncts can be removed
  327:      * safely after MV rewrite has had a chance to match the plan.
  328:      */
  329:     public LogicalOlapScan withPartitionPrunablePredicates(
  330:             Optional<PartitionPrunablePredicate> partitionPrunablePredicates) {
  331:         return new LogicalOlapScan(relationId, (Table) table, qualifier,
  332:                 groupExpression, Optional.of(getLogicalProperties()),
  333:                 selectedPartitionIds, partitionPruned, hasPartitionPredicate, selectedTabletIds,
```

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/processor/post/ShuffleKeyPruner.java`
Lines 59-95: matched class symbol ShuffleKeyPruner
```text
   59: import org.apache.doris.nereids.trees.plans.physical.PhysicalWindow;
   60: import org.apache.doris.nereids.trees.plans.visitor.DefaultPlanRewriter;
   61: import org.apache.doris.statistics.Statistics;
   62: 
   63: import com.google.common.collect.ImmutableList;
   64: 
   65: import java.util.ArrayList;
   66: import java.util.HashMap;
   67: import java.util.List;
   68: import java.util.Map;
   69: import java.util.Optional;
   70: import java.util.stream.Collectors;
   71: 
   72: /**
   73:  * Post-process shuffle key pruning on final physical plan. {@link PruneCtx#allowShuffleKeyPrune} marks
   74:  * subtrees where shuffle key pruning is allowed; when false, pruning is skipped (e.g. join/setop alignment,
   75:  * sinks).
   76:  */
   77: public class ShuffleKeyPruner extends PlanPostProcessor {
   78: 
   79:     @Override
   80:     public Plan processRoot(Plan plan, CascadesContext ctx) {
   81:         if (!ctx.getConnectContext().getSessionVariable().enableShuffleKeyPrune) {
   82:             return plan;
   83:         }
   84:         Plan newPlan = plan.accept(new ShuffleKeyPruneRewriter(), new PruneCtx(true, ctx));
   85:         if (newPlan == plan) {
   86:             return plan;
   87:         }
   88:         return newPlan.accept(RecomputePhysicalPropertiesPostProcessor.INSTANCE, ctx);
   89:     }
   90: 
   91:     private static final class PruneCtx {
   92:         /** When true, shuffle key pruning may run on descendants; when false, skip pruning. */
   93:         final boolean allowShuffleKeyPrune;
   94:         final CascadesContext cascadesContext;
   95: 
```
Lines 107-143: matched method symbol visitPhysicalHashAggregate
```text
  107:         @Override
  108:         public Plan visitPhysicalDistribute(PhysicalDistribute<? extends Plan> distribute, PruneCtx ctx) {
  109:             return rewriteUnary(distribute, ctx.withAllowShuffleKeyPrune(true));
  110:         }
  111: 
  112:         @Override
  113:         public Plan visitPhysicalHashJoin(PhysicalHashJoin<? extends Plan, ? extends Plan> join, PruneCtx ctx) {
  114:             Pair<Boolean, Boolean> lr = deriveHashJoinChildAllowShuffleKeyPrune(join, ctx.allowShuffleKeyPrune);
  115:             PhysicalHashJoin<? extends Plan, ? extends Plan> current = rewriteChildren(join,
  116:                     ImmutableList.of(ctx.withAllowShuffleKeyPrune(lr.first),
  117:                             ctx.withAllowShuffleKeyPrune(lr.second)));
  118:             if (ctx.allowShuffleKeyPrune) {
  119:                 return maybePruneShuffleJoin(current, ctx.cascadesContext).orElse(current);
  120:             }
  121:             return current;
  122:         }
  123: 
  124:         @Override
  125:         public Plan visitPhysicalHashAggregate(PhysicalHashAggregate<? extends Plan> agg, PruneCtx ctx) {
  126:             PhysicalHashAggregate<? extends Plan> current;
  127:             if (agg.getAggPhase().isLocal()) {
  128:                 current = rewriteUnary(agg, ctx.withAllowShuffleKeyPrune(true));
  129:             } else {
  130:                 current = rewriteUnary(agg, ctx);
  131:             }
  132:             if (ctx.allowShuffleKeyPrune && agg.getAggPhase().isGlobal()) {
  133:                 return tryPruneGlobalAgg(current, ctx.cascadesContext);
  134:             }
  135:             return current;
  136:         }
  137: 
  138:         @Override
  139:         public Plan visitPhysicalCTEAnchor(PhysicalCTEAnchor<? extends Plan, ? extends Plan> anchor, PruneCtx ctx) {
  140:             return rewriteChildren(anchor, ImmutableList.of(ctx.withAllowShuffleKeyPrune(true), ctx));
  141:         }
  142: 
  143:         @Override
```

### 5. `regression-test/suites/ddl_p0/unique_aggregate_key_hash_check.groovy`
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

### 6. `regression-test/suites/nereids_p0/hash_shuffle_key_prune/hash_shuffle_key_prune.groovy`
Lines 3-39: matched task/root-cause token
```text
    3: // distributed with this work for additional information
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
   18: suite("hash_shuffle_key_prune") {
   19:     multi_sql """
   20:         drop table if exists t1;
   21:         create table t1(a int, b int, c int, d int, e int, f int, g int, h int, i int, j int) properties("replication_num"="1");
   22:         alter table t1 modify column a set stats ('row_count'='204000', 'ndv'='8', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   23:         alter table t1 modify column b set stats ('row_count'='204000', 'ndv'='30', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   24:         alter table t1 modify column c set stats ('row_count'='204000', 'ndv'='100', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   25:         alter table t1 modify column d set stats ('row_count'='204000', 'ndv'='15000', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   26:         alter table t1 modify column e set stats ('row_count'='204000', 'ndv'='20000', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   27:         alter table t1 modify column f set stats ('row_count'='204000', 'ndv'='8', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   28:         alter table t1 modify column g set stats ('row_count'='204000', 'ndv'='30', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   29:         alter table t1 modify column h set stats ('row_count'='204000', 'ndv'='100', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   30:         alter table t1 modify column i set stats ('row_count'='204000', 'ndv'='15000', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   31:         alter table t1 modify column j set stats ('row_count'='204000', 'ndv'='20000', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   32:         
   33:         drop table if exists t2;
   34:         create table t2(a int, b int, c int, d int, e int, f int, g int, h int, i int, j int) distributed by hash(a) properties("replication_num"="1");
   35:         alter table t2 modify column a set stats ('row_count'='204000', 'ndv'='8', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   36:         alter table t2 modify column b set stats ('row_count'='204000', 'ndv'='30', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   37:         alter table t2 modify column c set stats ('row_count'='204000', 'ndv'='100', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   38:         alter table t2 modify column d set stats ('row_count'='204000', 'ndv'='15000', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
   39:         alter table t2 modify column e set stats ('row_count'='204000', 'ndv'='20000', 'min_value'='0', 'max_value'='1000', 'avg_size'='880961', 'max_size'='880961','hot_values'='' );
```

### 7. `regression-test/suites/partition_p0/dynamic_partition/test_dynamic_partition_mod_distribution_key.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_dynamic_partition_mod_distribution_key") {
   19:     // FIXME: for historical bugs, this case will fail if adding k2 as dup key or unique key
   20:     // see in https://github.com/apache/doris/issues/39798
   21:     //
   22:     // do not add "UNIQUE KEY (k1)" case here because for unique table hash column must be key column
   23:     // but for that historical bugs, this case will fail if adding k2 unique key
   24:     def keys = ["DUPLICATE KEY (k1)", "AGGREGATE KEY (k1, k2)"]
   25:     def aggTypes = ["", "REPLACE"]
   26:     for (i in 0..<2) {
   27:         def key = keys.get(i)
   28:         def aggType = aggTypes.get(i)
   29:         def tableName = "test_dynamic_partition_mod_distribution_key"
   30:         sql """ DROP TABLE IF EXISTS ${tableName} """
   31: 
   32:         sql """
   33:         CREATE TABLE IF NOT EXISTS ${tableName} (
   34:             k1 DATE NOT NULL,
   35:             k2 VARCHAR(20) NOT NULL,
   36:             v INT ${aggType}
```
Lines 37-67: matched task/root-cause token
```text
   37:         ) ${key} 
   38:         PARTITION BY RANGE(k1) ()
   39:         DISTRIBUTED BY HASH(k1, k2) BUCKETS 1
   40:         PROPERTIES (
   41:             "dynamic_partition.enable"="true",
   42:             "dynamic_partition.end"="3",
   43:             "dynamic_partition.buckets"="1",
   44:             "dynamic_partition.start"="-3",
   45:             "dynamic_partition.prefix"="p",
   46:             "dynamic_partition.time_unit"="DAY",
   47:             "dynamic_partition.create_history_partition"="true",
   48:             "dynamic_partition.replication_allocation" = "tag.location.default: 1")
   49:         """
   50: 
   51:         sql """ alter table ${tableName} modify column k1 comment 'new_comment_for_k1' """
   52:         sql """ alter table ${tableName} modify column k2 varchar(255) """
   53: 
   54:         sql """ ADMIN SET FRONTEND CONFIG ('dynamic_partition_check_interval_seconds' = '1') """
   55:         sql """ alter table ${tableName} set('dynamic_partition.end'='5') """
   56:         def result = sql "show partitions from ${tableName}"
   57:         for (def retry = 0; retry < 10; retry++) { // at most wait 120s
   58:             if (result.size() == 9) {
   59:                 break;
   60:             }
   61:             logger.info("wait dynamic partition scheduler, sleep 1s")
   62:             sleep(1000)  // sleep 1s
   63:             result = sql "show partitions from ${tableName}"
   64:         }
   65:         assertEquals(9, result.size())
   66:     }
   67: }
```

### 8. `regression-test/suites/partition_p0/dynamic_partition/test_dynamic_partition_mod_distribution_key_restart.groovy`
Lines 3-39: matched task/root-cause token
```text
    3: // distributed with this work for additional information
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
   18: 
   19: import org.apache.doris.regression.suite.ClusterOptions
   20: 
   21: suite("test_dynamic_partition_mod_distribution_key_restart", "docker") {
   22:     def options = new ClusterOptions()
   23:     options.setFeNum(2)
   24:     docker(options) {
   25:         // FIXME: for historical bugs, this case will fail if adding k2 as dup key or unique key
   26:         // see in https://github.com/apache/doris/issues/39798
   27:         //
   28:         // do not add "UNIQUE KEY (k1)" case here because for unique table hash column must be key column
   29:         // but for that historical bugs, this case will fail if adding k2 unique key
   30:         def keys = ["DUPLICATE KEY (k1)", "AGGREGATE KEY (k1, k2)"]
   31:         def aggTypes = ["", "REPLACE"]
   32:         for (i in 0..<2) {
   33:             def key = keys.get(i)
   34:             def aggType = aggTypes.get(i)
   35:             def tableName = "test_dynamic_partition_mod_distribution_key"
   36:             sql """ DROP TABLE IF EXISTS ${tableName} """
   37: 
   38:             sql """
   39:             CREATE TABLE IF NOT EXISTS ${tableName} (
```
Lines 40-76: matched task/root-cause token
```text
   40:                 k1 DATE NOT NULL,
   41:                 k2 VARCHAR(20) NOT NULL,
   42:                 v INT ${aggType}
   43:             ) ${key} 
   44:             PARTITION BY RANGE(k1) ()
   45:             DISTRIBUTED BY HASH(k1, k2) BUCKETS 1
   46:             PROPERTIES (
   47:                 "dynamic_partition.enable"="true",
   48:                 "dynamic_partition.end"="3",
   49:                 "dynamic_partition.buckets"="1",
   50:                 "dynamic_partition.start"="-3",
   51:                 "dynamic_partition.prefix"="p",
   52:                 "dynamic_partition.time_unit"="DAY",
   53:                 "dynamic_partition.create_history_partition"="true",
   54:                 "dynamic_partition.replication_allocation" = "tag.location.default: 1")
   55:             """
   56: 
   57:             sql """ alter table ${tableName} modify column k1 comment 'new_comment_for_k1' """
   58:             sql """ alter table ${tableName} modify column k2 varchar(255) """
   59: 
   60:             cluster.restartFrontends()
   61:             sleep(30000)
   62:             context.reconnectFe()
   63: 
   64:             sql """ ADMIN SET FRONTEND CONFIG ('dynamic_partition_check_interval_seconds' = '1') """
   65:             sql """ alter table ${tableName} set('dynamic_partition.end'='5') """
   66:             def result = sql "show partitions from ${tableName}"
   67:             for (def retry = 0; retry < 10; retry++) { // at most wait 120s
   68:                 if (result.size() == 9) {
   69:                     break;
   70:                 }
   71:                 logger.info("wait dynamic partition scheduler, sleep 1s")
   72:                 sleep(1000)  // sleep 1s
   73:                 result = sql "show partitions from ${tableName}"
   74:             }
   75:             assertEquals(9, result.size())
   76:         }
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
