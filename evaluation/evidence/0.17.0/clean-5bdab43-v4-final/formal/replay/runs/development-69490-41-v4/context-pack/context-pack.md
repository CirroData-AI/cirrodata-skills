# Doris Agent Context Pack

- Context pack version: `2026-10-27-v1.31-semantic-review-contract`
- Task type: `wrong_result_bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 97853/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-v017-clean-final.b2aeHk/formal/replay/runs/development-69490-41-v4/context-pack/snippets`

## Task

Nereids correlated EXISTS and IN subqueries with LIMIT 0, OFFSET or ORDER BY LIMIT produce rows inconsistent with the stated subquery semantics. Nereids master (reported); static replay targets exact 4.1.4.1 source commit; branch applicability unconfirmed CREATE TABLE a (k INT, x INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1; CREATE TABLE b (k INT, v INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1; INSERT INTO a VALUES (1, 100), (2, 300); INSERT INTO b VALUES (1, 100), (1, 200), (2, 300);  -- (1) EXISTS with OFFSET: requires at least 2 matching rows SELECT a.k FROM a WHERE EXISTS (SELECT 1 FROM b WHERE b.k = a.k LIMIT 1 OFFSET 1);  -- (2) EXISTS with LIMIT 0: always false SELECT a.k FROM a WHERE EXISTS (SELECT 1 FROM b WHERE b.k = a.k LIMIT 0);  -- (3) IN with ORDER BY ... LIMIT 1: only the top-1 row must be compared SELECT a.k FROM a WHERE a.x IN (SELECT b.v FROM b WHERE b.k = a.k ORDER BY b.v DESC LIMIT 1); All three queries return keys 1 and 2. EXISTS LIMIT 1 OFFSET 1 returns key 1 only; EXISTS LIMIT 0 returns no rows; IN ORDER BY DESC LIMIT 1 returns key 2 only.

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
- Direct-evidence filter active: `True`; weak context trimmed: `14860`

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
- `subquery_unnesting`
- `test_iceberg_v3_row_lineage_rewrite_data_files`

### Active semantic profiles
- `sql_correctness` weight=`high`
- `optimizer_planning` weight=`high`
- `execution_engine` weight=`low`
- `performance` weight=`low`
- `load_ingestion` weight=`high`
- `backup_restore` weight=`medium`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java`
   - Likely production code inferred from selected tests and path semantics.
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/IcebergMergeCommand.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/insert/IcebergRewriteExecutor.java`
   - Likely production code inferred from selected tests and path semantics.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java` score=`133.5`
  - production expansion path terms: table | production expansion symbol terms: external, iceberg, index, lineage, rewrite, row, table | matched production symbols: CreateTableInfo, withTableNameAndIfNotExists, setIndexes, setPartitionTableInfo, setTableName, getTableName | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/IcebergMergeCommand.java` score=`126.0`
  - production expansion path terms: iceberg | production expansion symbol terms: action, external, iceberg, lineage, row, table | matched production symbols: IcebergMergeCommand, getTargetTable, generateBranchLabel, buildDeleteProjection, buildUpdateProjection, coerceVariantActionProjections | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/insert/IcebergRewriteExecutor.java` score=`117.0`
  - production expansion path terms: iceberg, rewrite | production expansion symbol terms: external, iceberg, rewrite, table | matched production symbols: IcebergRewriteExecutor | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/ExpressionRewrite.java` score=`111.0`
  - production expansion path terms: rewrite | production expansion symbol terms: iceberg, rewrite, row, table | matched production symbols: ExpressionRewrite, rewrite, GenerateExpressionRewrite, OneRowRelationExpressionRewrite, ProjectExpressionRewrite, FilterExpressionRewrite | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SlotTypeReplacer.java` score=`111.0`
  - production expansion path terms: rewrite | production expansion symbol terms: iceberg, index, rewrite, row | matched production symbols: visitLogicalOneRowRelation, doRewriteExpression, rewriteLambda, rewriteCast, replaceIcebergAccessPathToId | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/AlterTableCommand.java` score=`111.0`
  - production expansion path terms: table | production expansion symbol terms: external, iceberg, rewrite, table | matched production symbols: AlterTableCommand, getTbl, getOps, getNereidsOps, checkColumnOperationsSupported, checkIcebergCompoundColumnOperations | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/IcebergUpdateCommand.java` score=`111.0`
  - production expansion path terms: iceberg | production expansion symbol terms: external, iceberg, row, table | matched production symbols: IcebergUpdateCommand, executeWithExternalTableBatchModeDisabled, getRowIdColumnExpr | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalIcebergMergeSink.java` score=`111.0`
  - production expansion path terms: iceberg | production expansion symbol terms: external, files, iceberg, table | matched production symbols: LogicalIcebergMergeSink, withOutputExprs, getDatabase, getTargetTable, getTargetIcebergTable, isWritesDataFiles | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalIcebergMergeSink.java` score=`111.0`
  - production expansion path terms: iceberg | production expansion symbol terms: external, files, iceberg, table | matched production symbols: PhysicalIcebergMergeSink, isWritesDataFiles, getWriteSchemaContext, getTargetIcebergTable | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalIcebergTableSink.java` score=`109.5`
  - production expansion path terms: iceberg, table | production expansion symbol terms: external, iceberg, table | matched production symbols: LogicalIcebergTableSink, withOutputExprs, getDatabase, getTargetTable, getTargetIcebergTable, getWriteSchemaContext | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalIcebergTableSink.java` score=`109.5`
  - production expansion path terms: iceberg, table | production expansion symbol terms: external, iceberg, table | matched production symbols: PhysicalIcebergTableSink, getTargetIcebergTable, getWriteSchemaContext, buildPartitionDistributionSpec | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/InferSetOperatorDistinct.java` score=`104.0`
  - production expansion path terms: rewrite | production expansion symbol terms: rewrite, row | matched production symbols: InferSetOperatorDistinct, groupByCardinality | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/statistics/util/StatisticsUtil.java` score=`69.0`
  - production expansion path terms: util | production expansion symbol terms: external, iceberg, index, row, table, util | matched production symbols: StatisticsUtil, executeQuery, execStatisticQuery, deserializeToColumnStatistics, deserializeToHistogramStatistics, deserializeToPartitionStatistics | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java` score=`65.5`
  - production expansion symbol terms: iceberg, rewrite, row, subquery, table | matched production symbols: bindSubqueryAlias, bindIcebergDeleteSink, bindIcebergMergeSink, validateIcebergMergeNoLossyCoercion, coerceIcebergMergeOutput, bindOneRowRelation | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateTableStmt.java` score=`64.0`
  - production expansion path terms: table | production expansion symbol terms: external, index, rewrite, table | matched production symbols: CreateTableStmt, maybeRewriteByAutoBucket, isExternal, getDbTbl, getTableName, setTableName | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/analyzer/UnboundIcebergTableSink.java` score=`60.0`
  - production expansion path terms: iceberg, table | production expansion symbol terms: external, iceberg, rewrite, table | matched production symbols: UnboundIcebergTableSink, isRewrite, withBranchName, getWriteSchemaContext, withWriteSchemaContext | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java` score=`58.5`
  - production expansion symbol terms: index, storage, table | matched production symbols: isUniqueKeyTable, enablePushDownCountOnIndex, isDupOrMowKeyTable, isInvertedIndexEnabledOnTable, pushdownCountOnIndex, pushdownMinMaxOnUniqueTable | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/glue/translator/PhysicalPlanTranslator.java` score=`58.0`
  - production expansion symbol terms: iceberg, row, storage, table | matched production symbols: visitPhysicalOlapTableSink, visitPhysicalHiveTableSink, visitPhysicalIcebergTableSink, visitPhysicalPaimonTableSink, visitPhysicalMaxComputeTableSink, visitPhysicalIcebergDeleteSink | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java` score=`58.0`
  - production expansion symbol terms: row, storage, subquery, table | matched production symbols: visitInsertTable, visitAdminCompactTable, visitAlterStorageVault, visitWithRemoteStorageSystem, visitCreateRowPolicy, visitCreateStoragePolicy | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindSink.java` score=`58.0`
  - production expansion symbol terms: external, iceberg, rewrite, table | matched production symbols: bindOlapTableSink, getOutputProjectByCoercion, bindHiveTableSink, bindIcebergTableSink, validateStaticPartition, bindPaimonTableSink | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ExpressionAnalyzer.java` score=`58.0`
  - production expansion symbol terms: index, rewrite, subquery, table | matched production symbols: ExpressionAnalyzer, rewrite, analyze, visit, visitUnboundVariable, visitUnboundAlias | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/CommandVisitor.java` score=`58.0`
  - production expansion symbol terms: action, files, storage, table | matched production symbols: visitInsertIntoTableCommand, visitInsertOverwriteTableCommand, visitBatchInsertIntoTableCommand, visitCreateTableCommand, visitAdminCompactTableCommand, visitAdminSetTableStatusCommand | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/analysis/InvertedIndexUtil.java` score=`55.0`
  - production expansion path terms: index, util | production expansion symbol terms: index, util | matched production symbols: InvertedIndexUtil, getInvertedIndexParser, getInvertedIndexParserMode, getInvertedIndexFieldPattern, getInvertedIndexSupportPhrase, getInvertedIndexCharFilter | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/planner/IcebergTableSink.java` score=`52.5`
  - production expansion path terms: iceberg, table | production expansion symbol terms: external, iceberg, table | matched production symbols: IcebergTableSink | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/exec/common/agg_utils.h` score=`-62.0`
  - production expansion symbol terms: index, table | matched production symbols: HashTable, container | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_map.h` score=`-71.5`
  - production expansion path terms: table | production expansion symbol terms: table | matched production symbols: HashMapTable | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_map_context.h` score=`-64.0`
  - production expansion path terms: table | production expansion symbol terms: row, table | matched production symbols: StringKeySubTableGroups, get_sub_table_groups, get_string_hash_table, hash_for_group | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_map_util.h` score=`-73.0`
  - production expansion path terms: table, util | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_table.h` score=`-56.5`
  - production expansion path terms: table | production expansion symbol terms: row, storage, table | matched production symbols: HashTableNoState, HashTableCell, lookup_result_get_key, lookup_result_get_mapped, HashTableGrower, alignas | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_table_set_build.h` score=`-71.5`
  - production expansion path terms: table | production expansion symbol terms: table | matched production symbols: HashTableContext, HashTableBuild, operator | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/hash_table_set_probe.h` score=`-71.5`
  - production expansion path terms: table | production expansion symbol terms: table | matched production symbols: HashTableContext, HashTableProbe, mark_data_in_hashtable | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/join_hash_table.h` score=`-71.5`
  - production expansion path terms: table | production expansion symbol terms: table | matched production symbols: hash_join_table_calc_bucket_size, JoinHashTable | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/ph_hash_map.h` score=`-71.5`
  - production expansion path terms: table | production expansion symbol terms: row | matched production symbols: add_elem_size_overflow | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/ph_hash_set.h` score=`-64.0`
  - production expansion path terms: table | production expansion symbol terms: row, table | matched production symbols: add_elem_size_overflow, get_buffer_size_in_bytes, get_buffer_size_in_cells | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/string_hash_map.h` score=`-71.5`
  - production expansion path terms: table | production expansion symbol terms: table | matched production symbols: StringHashMapCell, is_zero, StringHashMap | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/common/hash_table/string_hash_table.h` score=`-64.0`
  - production expansion path terms: table | production expansion symbol terms: storage, table | matched production symbols: StringHashTableHash, StringHashTableEmpty, zero_value, StringHashTableGrower, StringHashTableLookupResult, lookup_result_get_mapped | BE runtime/engine candidate lacks runtime/profile/crash evidence

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/IcebergMergeCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/insert/IcebergRewriteExecutor.java`

### Deferred BE candidates
- None

## Context files

### 1. `regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy`
- score: `310.5` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL regression validation is required for optimizer/query correctness. | Executable declarative test candidate from fe_correlated_subquery_row_limit. | Token overlap: groovy, nereids, nereids_p0, regression, regression_test_suites_nereids_p0_subquery_subquery_unnesting_groovy, subquery, subquery_unnesting, suites, unnesting | Exact identifier overlap: exists, hash, key (file content) | semantic path term:nereids | semantic path term:query | test context preferred for active semantic profile
- matched terms: `groovy`, `nereids`, `nereids_p0`, `p0`, `regression`, `regression_test_suites_nereids_p0_subquery_subquery_unnesting_groovy`, `subquery`, `subquery_unnesting`, `suites`, `unnesting`
- snippets:
  - lines 2-38: matched task/root-cause token
  - lines 39-75: matched task/root-cause token

### 2. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/EliminateLimitUnderApply.java`
- score: `116.0` bucket=`primary` priority=`high` source=`heuristic+root-cause`
- reason: Nereids module inferred. | Declarative production candidate from fe_correlated_subquery_row_limit. | Token overlap: limit, nereids, rewrite, rules | semantic path term:nereids | semantic path term:rewrite | semantic symbol term:rewrite
- matched terms: `fe`, `limit`, `nereids`, `rewrite`, `rules`
- relevant symbols:
  - `class` `EliminateLimitUnderApply` line=31
- snippets:
  - lines 13-46: matched class symbol EliminateLimitUnderApply

### 3. `be/test/testutil/index_storage_test_util.cpp`
- score: `774.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: Prefer fast BE unit tests before heavier regression. | Token overlap: be_test_testutil_index_storage_test_util_cpp, case, cpp, create, files, index, index_storage_test_util, json, key, patch | Exact identifier overlap: key | Exact identifier overlap: exists, key (file content) | Exact diagnostic phrase overlap: requires at least (active file content) | test context preferred for active semantic profile | semantic symbol term:execute,load,open,read,source
- matched terms: `be_test_testutil_index_storage_test_util_cpp`, `case`, `cpp`, `create`, `files`, `index`, `index_storage_test_util`, `json`, `key`, `patch`, `query`, `result`
- relevant symbols:
  - `function` `describe_filter_stats` line=77
  - `function` `escape_for_variant_index_suffix` line=92
  - `function` `init_key_column` line=126
  - `function` `append_predefined_paths` line=208
  - `function` `index_references_any_column` line=222
  - `function` `make_read_query_options` line=227
  - `function` `append_index` line=247
  - `function` `to_alter_index` line=262
- snippets:
  - lines 59-95: matched function symbol describe_filter_stats
  - lines 108-144: matched function symbol init_key_column
  - lines 190-226: matched function symbol append_predefined_paths

### 4. `fe/be-java-extensions/paimon-connector/src/main/java/org/apache/doris/paimon/PaimonJniWriter.java`
- score: `751.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: commit, dynamic, hash, index, int, key, limit, row, static, table | Exact identifier overlap: hash, key | Exact identifier overlap: hash, key (file content) | Exact diagnostic phrase overlap: requires at least (active file content) | semantic symbol term:close,open,rewrite,sink,source,validate
- matched terms: `commit`, `dynamic`, `fe`, `hash`, `index`, `int`, `key`, `limit`, `row`, `static`, `table`
- relevant symbols:
  - `method` `open` line=154
  - `method` `prepareCommit` line=253
  - `method` `openFileStoreWriter` line=318
  - `method` `validateWriteColumnsForMergeEngine` line=333
  - `method` `validateAndGetMemoryPoolLimit` line=377
  - `method` `openDynamicBucketAssigner` line=399
  - `method` `openHashDynamicBucketAssigner` line=414
  - `method` `openKeyDynamicBucketAssigner` line=439
- snippets:
  - lines 136-172: matched method symbol open
  - lines 235-271: matched method symbol prepareCommit
  - lines 300-336: matched method symbol openFileStoreWriter

### 5. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/PaimonMergePlanner.java`
- score: `732.0` bucket=`primary` priority=`high` source=`heuristic`
- reason: Nereids module inferred. | Token overlap: add, branch, check, index, insert, int, key, keys, nereids, row | Exact identifier overlap: key | Exact identifier overlap: key (file content) | Exact diagnostic phrase overlap: requires at least (active file content) | semantic path term:nereids | semantic path term:planner | semantic symbol term:plan,validate
- matched terms: `add`, `branch`, `check`, `fe`, `index`, `insert`, `int`, `key`, `keys`, `nereids`, `row`, `rules`
- relevant symbols:
  - `method` `build` line=95
  - `method` `bindBranchLabel` line=118
  - `method` `buildBranchProjections` line=126
  - `method` `validateNotMatchedPrimaryKeys` line=146
  - `method` `addCardinalityChecks` line=198
  - `method` `targetPrimaryKeyName` line=250
  - `method` `normalizeKeyExpression` line=272
  - `method` `qualifierEndsWith` line=276
- snippets:
  - lines 77-113: matched method symbol build
  - lines 128-164: matched method symbol validateNotMatchedPrimaryKeys
  - lines 180-216: matched method symbol addCardinalityChecks

### 6. `fe/fe-core/src/main/java/org/apache/doris/datasource/metacache/ExternalMetaCacheBudgetManager.java`
- score: `700.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: add, check, create, external, hash, int, limit, static | Exact identifier overlap: hash | Exact identifier overlap: hash, key (file content) | Exact diagnostic phrase overlap: requires at least (active file content) | semantic symbol term:close,validate
- matched terms: `add`, `check`, `create`, `external`, `fe`, `hash`, `int`, `limit`, `static`
- relevant symbols:
  - `class` `ExternalMetaCacheBudgetManager` line=46
  - `method` `appliesWeightGovernance` line=76
  - `method` `fromConfig` line=110
  - `method` `createEntryBudget` line=146
  - `method` `addUsed` line=323
  - `method` `deficit` line=450
  - `method` `fits` line=457
  - `method` `limitOf` line=461
- snippets:
  - lines 28-64: matched class symbol ExternalMetaCacheBudgetManager
  - lines 92-128: matched method symbol fromConfig
  - lines 305-341: matched method symbol addUsed

### 7. `be/src/exprs/function/function_hash.cpp`
- score: `687.5` bucket=`supporting` priority=`high` source=`heuristic`
- reason: BE execution/vectorized module inferred. | Token overlap: cpp, create, hash, int, return, rows, static | Exact identifier overlap: hash | Exact identifier overlap: hash (file content) | Exact diagnostic phrase overlap: requires at least (active file content)
- matched terms: `cpp`, `create`, `hash`, `int`, `return`, `rows`, `static`
- relevant symbols:
  - `function` `get_name` line=122
  - `function` `constexpr` line=123
  - `function` `empty_apply` line=135
  - `function` `constexpr` line=158
  - `function` `constexpr` line=172
  - `function` `constexpr` line=187
  - `function` `empty_apply` line=216
  - `function` `create` line=250
- snippets:
  - lines 104-140: matched function symbol get_name
  - lines 154-190: matched function symbol constexpr
  - lines 198-234: matched function symbol empty_apply

### 8. `fe/fe-core/src/main/java/org/apache/doris/datasource/iceberg/IcebergTransaction.java`
- score: `680.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: add, after, all, commit, context, create, external, files, iceberg, insert | Exact identifier overlap: key | Exact identifier overlap: exists (file content) | Exact diagnostic phrase overlap: requires at least (active file content) | semantic symbol term:finish,rewrite,validate
- matched terms: `add`, `after`, `all`, `commit`, `context`, `create`, `external`, `fe`, `files`, `iceberg`, `insert`, `int`
- relevant symbols:
  - `class` `IcebergTransaction` line=82
  - `method` `updateIcebergCommitData` line=112
  - `method` `setRewrittenDeleteFilesByReferencedDataFile` line=126
  - `method` `getCommitDataList` line=134
  - `method` `updateRewriteFiles` line=138
  - `method` `beginInsert` line=145
  - `method` `beginInsert` line=186
  - `method` `beginRewrite` line=191
- snippets:
  - lines 64-100: matched class symbol IcebergTransaction
  - lines 108-144: matched method symbol setRewrittenDeleteFilesByReferencedDataFile
  - lines 168-204: matched method symbol beginInsert

### 9. `regression-test/suites/external_table_p0/iceberg/action/test_iceberg_v3_row_lineage_rewrite_data_files.groovy`
- score: `676.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | Token overlap: action, external, external_table_p0, files, groovy, iceberg, iceberg_v3_row_lineage_rewrite_data_files, lineage, regression, regression_test_suites_external_table_p0_iceberg_action_test_iceberg_v3_row_lineage_rewrite_data_files_groovy | Exact identifier overlap: exists, key (file content) | Exact diagnostic phrase overlap: requires at least (active file content) | semantic path term:rewrite | test context preferred for active semantic profile
- matched terms: `action`, `external`, `external_table_p0`, `files`, `groovy`, `iceberg`, `iceberg_v3_row_lineage_rewrite_data_files`, `lineage`, `p0`, `regression`, `regression_test_suites_external_table_p0_iceberg_action_test_iceberg_v3_row_lineage_rewrite_data_files_groovy`, `rewrite`
- snippets:
  - lines 14-37: matched task/root-cause token
  - lines 45-81: matched task/root-cause token
  - lines 86-122: matched task/root-cause token

### 10. `be/src/exprs/function/function_jsonb.cpp`
- score: `606.0` bucket=`supporting` priority=`high` source=`heuristic`
- reason: BE execution/vectorized module inferred. | Token overlap: all, always, cpp, create, insert, json, keys, modify, only, return | Exact identifier overlap: key (file content) | Exact diagnostic phrase overlap: requires at least (active file content)
- matched terms: `all`, `always`, `cpp`, `create`, `insert`, `json`, `keys`, `modify`, `no`, `only`, `return`, `static`
- relevant symbols:
  - `class` `JsonbParseErrorMode` line=72
  - `function` `create` line=88
  - `function` `constexpr` line=147
  - `function` `constexpr` line=238
  - `function` `create` line=360
  - `class` `FunctionJsonbKeys` line=477
  - `function` `create` line=481
  - `function` `constexpr` line=566
- snippets:
  - lines 54-90: matched class symbol JsonbParseErrorMode
  - lines 129-165: matched function symbol constexpr
  - lines 220-256: matched function symbol constexpr

### 11. `be/src/format_v2/parquet/native_schema_desc.cpp`
- score: `604.0` bucket=`supporting` priority=`high` source=`heuristic`
- reason: BE execution/vectorized module inferred. | Token overlap: context, cpp, desc, index, int, only, required, static | Exact identifier overlap: key (file content) | Exact diagnostic phrase overlap: requires at least (active file content) | semantic symbol term:validate
- matched terms: `context`, `cpp`, `desc`, `index`, `int`, `only`, `required`, `static`
- relevant symbols:
  - `function` `is_group_node` line=41
  - `function` `is_list_node` line=45
  - `function` `is_map_node` line=53
  - `function` `is_variant_node` line=60
  - `function` `validate_variant_primitive_type` line=212
  - `class` `WrapperContext` line=359
  - `function` `has_primitive_only_annotation` line=515
  - `function` `is_repeated_node` line=534
- snippets:
  - lines 23-59: matched function symbol is_group_node
  - lines 194-230: matched function symbol validate_variant_primitive_type
  - lines 341-377: matched class symbol WrapperContext

## Inline snippets

### 1. `regression-test/suites/nereids_p0/subquery/subquery_unnesting.groovy`
Lines 2-38: matched task/root-cause token
```text
    2: // or more contributor license agreements.  See the NOTICE file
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
   18: suite ("subquery_unnesting") {
   19:     sql """ SET enable_nereids_planner=true"""
   20:     sql "set enable_fallback_to_original_planner=false"
   21: 
   22:     sql "drop table if exists t1"
   23:     sql "drop table if exists t2"
   24:     sql "drop table if exists t3"
   25:     
   26:     sql """create table t1
   27:                     (k1 bigint, k2 bigint)
   28:                     ENGINE=OLAP
   29:             DUPLICATE KEY(k1, k2)
   30:             COMMENT 'OLAP'
   31:             DISTRIBUTED BY HASH(k2) BUCKETS 1
   32:             PROPERTIES (
   33:             "replication_num" = "1"
   34:             );"""
   35:     sql """create table t2
   36:                     (k1 int, k2 varchar(128), k3 bigint, v1 bigint, v2 bigint)
   37:                     ENGINE=OLAP
   38:             DUPLICATE KEY(k1, k2)
```
Lines 39-75: matched task/root-cause token
```text
   39:             COMMENT 'OLAP'
   40:             DISTRIBUTED BY HASH(k2) BUCKETS 1
   41:             PROPERTIES (
   42:             "replication_num" = "1"
   43:             );"""
   44:     sql """create table t3
   45:                     (k1 bigint, k2 bigint)
   46:                     ENGINE=OLAP
   47:             DUPLICATE KEY(k1, k2)
   48:             COMMENT 'OLAP'
   49:             DISTRIBUTED BY HASH(k2) BUCKETS 1
   50:             PROPERTIES (
   51:             "replication_num" = "1"
   52:             );"""
   53:     sql """insert into t1 values (1,null),(null,1),(1,2), (null,2),(1,3), (2,4), (2,5), (3,3), (3,4), (20,2), (22,3), (24,4),(null,null);"""
   54:     sql """insert into t2 values (1,'abc',2,3,4), (1,'abcd',3,3,4), (2,'xyz',2,4,2), (2,'uvw',3,4,2), (2,'uvw',3,4,2), (3,'abc',4,5,3), (3,'abc',4,5,3), (null,null,null,null,null);"""
   55:     sql """insert into t3 values (1,null),(null,1),(1,4), (1,2), (null,3), (2,4), (3,7), (3,9),(null,null),(5,1);"""
   56: 
   57:     sql "drop table if exists sub_query_correlated_subquery1"
   58:     sql "drop table if exists sub_query_correlated_subquery3"
   59: 
   60:     sql """create table if not exists sub_query_correlated_subquery1
   61:             (k1 bigint, k2 bigint)
   62:             duplicate key(k1)
   63:             distributed by hash(k2) buckets 1
   64:             properties('replication_num' = '1');"""
   65:     sql """create table if not exists sub_query_correlated_subquery3
   66:             (k1 int, k2 varchar(128), k3 bigint, v1 bigint, v2 bigint)
   67:             distributed by hash(k2) buckets 1
   68:             properties('replication_num' = '1');"""
   69:     sql """insert into sub_query_correlated_subquery1 values (1,null),(null,1),(1,2), (null,2),(1,3), (2,4), (2,5), (3,3), (3,4), (20,2), (22,3), (24,4),(null,null);"""
   70:     sql """insert into sub_query_correlated_subquery3 values (1,"abc",2,3,4), (1,"abcd",3,3,4), (2,"xyz",2,4,2), (2,"uvw",3,4,2), (2,"uvw",3,4,2), (3,"abc",4,5,3), (3,"abc",4,5,3), (null,null,null,null,null);"""
   71: 
   72:     qt_select1 """select * from sub_query_correlated_subquery1 where sub_query_correlated_subquery1.k1 < (select sum(sub_query_correlated_subquery3.k3) from sub_query_correlated_subquery3 where sub_query_correlated_subquery3.v2 = sub_query_correlated_subquery1.k2) OR k1 < 10 order by k1, k2;"""
   73:     qt_select2 """select * from sub_query_correlated_subquery1 where sub_query_correlated_subquery1.k1 < (select sum(sub_query_correlated_subquery3.k3) from sub_query_correlated_subquery3 where sub_query_correlated_subquery3.v2 = sub_query_correlated_subquery1.k2) order by k1, k2;"""
   74:     qt_select3 """SELECT * FROM sub_query_correlated_subquery1 WHERE k1 > (SELECT AVG(k1) FROM sub_query_correlated_subquery3) OR k1 < 10 order by k1, k2;"""
   75:     qt_select4 """select * from sub_query_correlated_subquery1 where sub_query_correlated_subquery1.k1 < (select sum(sub_query_correlated_subquery3.k3) from sub_query_correlated_subquery3 where sub_query_correlated_subquery3.v2 = 2) order by k1, k2;"""
```

### 2. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/EliminateLimitUnderApply.java`
Lines 13-46: matched class symbol EliminateLimitUnderApply
```text
   13: // "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: package org.apache.doris.nereids.rules.rewrite;
   19: 
   20: import org.apache.doris.nereids.rules.Rule;
   21: import org.apache.doris.nereids.rules.RuleType;
   22: import org.apache.doris.nereids.trees.plans.Plan;
   23: 
   24: import com.google.common.collect.ImmutableList;
   25: 
   26: import java.util.List;
   27: 
   28: /**
   29:  * EliminateLimitUnderApply.
   30:  */
   31: public class EliminateLimitUnderApply extends OneRewriteRuleFactory {
   32:     @Override
   33:     public Rule build() {
   34:         return logicalApply(any(), logicalLimit()).then(apply -> {
   35:             if (!apply.isCorrelated()) {
   36:                 // must keep the limit if it's an uncorrelated because the return number of rows is affected by limit
   37:                 return null;
   38:             }
   39:             List<Plan> children = new ImmutableList.Builder<Plan>()
   40:                     .add(apply.left())
   41:                     .add(apply.right().child())
   42:                     .build();
   43:             return apply.withChildren(children);
   44:         }).toRule(RuleType.ELIMINATE_LIMIT_UNDER_APPLY);
   45:     }
   46: }
```

### 3. `be/test/testutil/index_storage_test_util.cpp`
Lines 59-95: matched function symbol describe_filter_stats
```text
   59: #include "storage/storage_engine.h"
   60: #include "storage/tablet/tablet_meta.h"
   61: #include "storage/task/index_builder.h"
   62: #include "util/debug_points.h"
   63: 
   64: namespace doris::index_storage_test {
   65: namespace {
   66: 
   67: constexpr uint32_t kMaxPathLen = 1024;
   68: 
   69: #define RETURN_RESULT_IF_ERROR(stmt)                 \
   70:     do {                                             \
   71:         Status _status_ = (stmt);                    \
   72:         if (UNLIKELY(!_status_.ok())) {              \
   73:             return ResultError(std::move(_status_)); \
   74:         }                                            \
   75:     } while (false)
   76: 
   77: std::string describe_filter_stats(const IndexReadResult& result) {
   78:     std::ostringstream oss;
   79:     oss << "\nfilter_stats:"
   80:         << " rows_read=" << result.rows_read << " raw_rows_read=" << result.stats.raw_rows_read
   81:         << " total_segments=" << result.stats.total_segment_number
   82:         << " filtered_segments=" << result.stats.filtered_segment_number
   83:         << " rows_inverted_index_filtered=" << result.stats.rows_inverted_index_filtered
   84:         << " rows_stats_filtered=" << result.stats.rows_stats_filtered
   85:         << " rows_stats_rp_filtered=" << result.stats.rows_stats_rp_filtered
   86:         << " rows_bf_filtered=" << result.stats.rows_bf_filtered
   87:         << " segment_dict_filtered=" << result.stats.segment_dict_filtered
   88:         << " rows_conditions_filtered=" << result.stats.rows_conditions_filtered;
   89:     return oss.str();
   90: }
   91: 
   92: std::string escape_for_variant_index_suffix(const std::string& value) {
   93:     auto hex_digit = [](int value) -> char {
   94:         return value < 10 ? static_cast<char>('0' + value) : static_cast<char>('A' + value - 10);
   95:     };
```
Lines 108-144: matched function symbol init_key_column
```text
  108:     return escaped;
  109: }
  110: 
  111: std::string sanitize_test_name(std::string name) {
  112:     for (auto& ch : name) {
  113:         if (!std::isalnum(static_cast<unsigned char>(ch))) {
  114:             ch = '_';
  115:         }
  116:     }
  117:     return name;
  118: }
  119: 
  120: std::string current_working_dir() {
  121:     char buffer[kMaxPathLen];
  122:     CHECK(getcwd(buffer, kMaxPathLen) != nullptr);
  123:     return std::string(buffer);
  124: }
  125: 
  126: void init_key_column(ColumnPB* column_pb) {
  127:     column_pb->set_unique_id(1);
  128:     column_pb->set_name("k");
  129:     column_pb->set_type("INT");
  130:     column_pb->set_is_key(true);
  131:     column_pb->set_length(4);
  132:     column_pb->set_index_length(4);
  133:     column_pb->set_is_nullable(false);
  134:     column_pb->set_is_bf_column(false);
  135: }
  136: 
  137: void init_text_column(ColumnPB* column_pb, const TextColumnSpec& spec) {
  138:     column_pb->set_unique_id(spec.unique_id);
  139:     column_pb->set_name(spec.name);
  140:     column_pb->set_type(TabletColumn::get_string_by_field_type(spec.type));
  141:     column_pb->set_is_key(false);
  142:     column_pb->set_is_nullable(spec.nullable);
  143:     column_pb->set_is_bf_column(false);
  144: }
```

### 4. `fe/be-java-extensions/paimon-connector/src/main/java/org/apache/doris/paimon/PaimonJniWriter.java`
Lines 136-172: matched method symbol open
```text
  136:      *   <li>Deserializes the target Paimon {@link FileStoreTable} selected by FE.</li>
  137:      *   <li>Creates a {@link PaimonWriteSchema} which normalizes Doris input
  138:      *       columns to the table-schema row layout.</li>
  139:      *   <li>Opens one Paimon SDK writer session.</li>
  140:      * </ol>
  141:      *
  142:      * @param serializedTable serialized Paimon table selected by FE
  143:      * @param hadoopConfig   filesystem and authentication configuration
  144:      * @param columnNames    output column names in the order produced by BE
  145:      * @param transactionId  Doris external transaction identifier
  146:      * @param commitUser     Paimon commit user shared with the FE committer
  147:      * @param overwrite      whether this is an overwrite write
  148:      * @param changelogWrite whether the first input column contains a row change operation
  149:      * @param timeZone       normalized Doris session timezone used for Paimon LTZ values
  150:      * @param nativePageMemoryLimitBytes maximum Doris-managed Paimon page memory
  151:      * @param nativeMemoryManager opaque BE manager used to allocate tracked native pages
  152:      * @param nativeSpillSession opaque managed spill session used for capacity and I/O accounting
  153:      */
  154:     public void open(String serializedTable, Map<String, String> hadoopConfig,
  155:                      String[] columnNames, long transactionId, String commitUser,
  156:                      boolean overwrite, boolean changelogWrite, String timeZone,
  157:                      long nativePageMemoryLimitBytes, long nativeMemoryManager,
  158:                      long nativeSpillSession) throws Exception {
  159:         try (ThreadClassLoaderContext ignored = new ThreadClassLoaderContext(classLoader)) {
  160:             if (nativePageMemoryLimitBytes <= 0) {
  161:                 throw new IllegalArgumentException(
  162:                         "PaimonJniWriter requires a positive native page memory limit");
  163:             }
  164:             if (nativeMemoryManager == 0) {
  165:                 throw new IllegalArgumentException(
  166:                         "PaimonJniWriter requires a native memory manager");
  167:             }
  168:             this.preExecutionAuthenticator = PreExecutionAuthenticatorCache.getAuthenticator(hadoopConfig);
  169:             preExecutionAuthenticator.execute(() -> {
  170:                 try {
  171:                     FileStoreTable table = PaimonUtils.deserialize(serializedTable);
  172:                     LOG.info("PaimonJniWriter opening: table={}, columns={}",
```
Lines 235-271: matched method symbol prepareCommit
```text
  235:                     return null;
  236:                 } catch (Throwable t) {
  237:                     throw new RuntimeException("PaimonJniWriter C Data write failed", t);
  238:                 }
  239:             });
  240:         }
  241:     }
  242: 
  243:     /**
  244:      * Prepare commit: flush all in-memory data, close files, and serialize commit
  245:      * messages for the FE coordinator.
  246:      *
  247:      * <p>Flushes and collects Paimon {@link CommitMessage}s, then encodes them via
  248:      * {@link PaimonCommitCodec} into DPCM-framed byte chunks that are forwarded to
  249:      * FE through the BE.
  250:      *
  251:      * @return byte[][]  each element is a DPCM-framed serialized CommitMessage chunk
  252:      */
  253:     public byte[][] prepareCommit() throws Exception {
  254:         try (ThreadClassLoaderContext ignored = new ThreadClassLoaderContext(classLoader)) {
  255:             return preExecutionAuthenticator.execute(() -> {
  256:                 try {
  257:                     List<CommitMessage> messages = prepareCommitMessages();
  258:                     if (messages.isEmpty()) {
  259:                         LOG.info("PaimonJniWriter prepareCommit: empty");
  260:                         return new byte[0][];
  261:                     }
  262:                     LOG.info("PaimonJniWriter prepareCommit: {} messages", messages.size());
  263:                     return commitCodec.encode(messages);
  264:                 } catch (Throwable t) {
  265:                     throw new RuntimeException("PaimonJniWriter prepareCommit failed", t);
  266:                 }
  267:             });
  268:         }
  269:     }
  270: 
  271:     /**
```

### 5. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/PaimonMergePlanner.java`
Lines 77-113: matched method symbol build
```text
   77:     private static final String INSERT_MARKER = "__DORIS_PAIMON_MERGE_INSERT_MARKER__";
   78: 
   79:     private final PaimonWriteTarget target;
   80:     private final PaimonRowChangeSpec.Merge merge;
   81:     private final LogicalPlan child;
   82:     private final ExpressionAnalyzer analyzer;
   83:     private final RowChangeOutputLayout outputLayout;
   84: 
   85:     private PaimonMergePlanner(PaimonWriteTarget target, PaimonRowChangeSpec.Merge merge,
   86:             LogicalPlan child, CascadesContext cascadesContext) {
   87:         this.target = target;
   88:         this.merge = merge;
   89:         this.child = child;
   90:         this.analyzer = new ExpressionAnalyzer(
   91:                 child, new Scope(child.getOutput()), cascadesContext, true, false);
   92:         this.outputLayout = RowChangeOutputLayout.from(target);
   93:     }
   94: 
   95:     static LogicalProject<?> build(PaimonWriteTarget target, PaimonRowChangeSpec.Merge merge,
   96:             LogicalPlan child, CascadesContext cascadesContext) {
   97:         return new PaimonMergePlanner(target, merge, child, cascadesContext).build();
   98:     }
   99: 
  100:     private LogicalProject<?> build() {
  101:         Alias branchLabel = bindBranchLabel();
  102:         Slot branchLabelSlot = branchLabel.toSlot();
  103:         List<NamedExpression> branchOutputs = new ArrayList<>(child.getOutput());
  104:         branchOutputs.add(branchLabel);
  105:         LogicalPlan selectedBranches = new LogicalProject<>(branchOutputs, child);
  106:         selectedBranches = new LogicalFilter<>(
  107:                 ImmutableSet.of(new Not(new IsNull(branchLabelSlot))), selectedBranches);
  108: 
  109:         List<List<Expression>> branchProjections = buildBranchProjections();
  110:         if (!merge.getNotMatchedClauses().isEmpty()) {
  111:             validateNotMatchedPrimaryKeys(branchProjections);
  112:         }
  113:         LogicalProject<?> rowChanges = new LogicalProject<>(
```
Lines 128-164: matched method symbol validateNotMatchedPrimaryKeys
```text
  128:         for (MergeMatchedClause clause : merge.getMatchedClauses()) {
  129:             branches.add(clause.isDelete()
  130:                     ? buildDeleteProjection() : buildUpdateProjection(clause));
  131:         }
  132:         for (MergeNotMatchedClause clause : merge.getNotMatchedClauses()) {
  133:             branches.add(buildInsertProjection(clause));
  134:         }
  135:         if (branches.isEmpty()) {
  136:             throw new AnalysisException("Paimon MERGE requires at least one WHEN clause");
  137:         }
  138:         for (List<Expression> branch : branches) {
  139:             for (int i = 0; i < branch.size(); i++) {
  140:                 branch.set(i, analyzer.analyze(branch.get(i)));
  141:             }
  142:         }
  143:         return branches;
  144:     }
  145: 
  146:     private void validateNotMatchedPrimaryKeys(List<List<Expression>> branchProjections) {
  147:         Map<String, Slot> targetPrimaryKeys = Maps.newTreeMap(String.CASE_INSENSITIVE_ORDER);
  148:         for (String primaryKey : target.getTable().primaryKeys()) {
  149:             targetPrimaryKeys.put(primaryKey, findTargetSlot(primaryKey));
  150:         }
  151:         Set<Slot> targetSlots = child.getOutput().stream()
  152:                 .filter(slot -> qualifierEndsWith(
  153:                         slot.getQualifier(), merge.getTargetNameInPlan()))
  154:                 .collect(ImmutableSet.toImmutableSet());
  155:         if (!(child instanceof LogicalJoin)) {
  156:             throw new AnalysisException("Paimon MERGE input must be a logical join");
  157:         }
  158:         Expression onClause = ((LogicalJoin<?, ?>) child).getOnClauseCondition()
  159:                 .orElseThrow(() -> new AnalysisException("Paimon MERGE requires an ON condition"));
  160:         Map<String, Expression> sourceKeys = Maps.newTreeMap(String.CASE_INSENSITIVE_ORDER);
  161:         for (Expression conjunct : ExpressionUtils.extractConjunction(onClause)) {
  162:             if (!(conjunct instanceof EqualTo)) {
  163:                 throw invalidNotMatchedKeyCondition();
  164:             }
```

### 6. `fe/fe-core/src/main/java/org/apache/doris/datasource/metacache/ExternalMetaCacheBudgetManager.java`
Lines 28-64: matched class symbol ExternalMetaCacheBudgetManager
```text
   28: import java.util.Objects;
   29: import java.util.Optional;
   30: import java.util.OptionalLong;
   31: import java.util.concurrent.ExecutorService;
   32: import java.util.concurrent.Executors;
   33: import java.util.concurrent.RejectedExecutionException;
   34: import java.util.concurrent.atomic.AtomicBoolean;
   35: import java.util.concurrent.atomic.AtomicLong;
   36: import java.util.function.LongUnaryOperator;
   37: import java.util.stream.Collectors;
   38: 
   39: /**
   40:  * FE-wide admission accounting for managed external metadata caches.
   41:  *
   42:  * <p>All changes are serialized by one short critical section. Cache loads and
   43:  * estimators run outside it, so the lock only protects a few arithmetic and map
   44:  * operations while making global/catalog/entry reservation atomic.
   45:  */
   46: public final class ExternalMetaCacheBudgetManager {
   47:     private static final Logger LOG = LogManager.getLogger(ExternalMetaCacheBudgetManager.class);
   48:     private static final ExecutorService PEER_RECLAIM_EXECUTOR = Executors.newSingleThreadExecutor(runnable -> {
   49:         Thread thread = new Thread(runnable, "external-meta-cache-peer-reclaim");
   50:         thread.setDaemon(true);
   51:         return thread;
   52:     });
   53: 
   54:     public static final String CATALOG_MAX_WEIGHT_PROPERTY = "meta.cache.max-weight";
   55: 
   56:     private final Object lock = new Object();
   57:     private final OptionalLong globalMaxWeight;
   58:     private final Map<Long, Bucket> catalogBuckets = new HashMap<>();
   59:     private final Map<EntryScope, Bucket> entryBuckets = new HashMap<>();
   60:     private final Map<EntryScope, EntryBudget> entryBudgets = new HashMap<>();
   61:     private long globalUsedWeight;
   62:     private final AtomicLong globalRejectedCount = new AtomicLong();
   63: 
   64:     public ExternalMetaCacheBudgetManager(OptionalLong globalMaxWeight) {
```
Lines 92-128: matched method symbol fromConfig
```text
   92:             if (key == null) {
   93:                 continue;
   94:             }
   95:             boolean weightKey = key.equals(CATALOG_MAX_WEIGHT_PROPERTY)
   96:                     || (key.startsWith("meta.cache.") && key.endsWith(".max-weight"));
   97:             if (!weightKey) {
   98:                 continue;
   99:             }
  100:             try {
  101:                 CacheSpec.parseWeight(property.getValue(), key, false, 0L);
  102:                 return true;
  103:             } catch (RuntimeException e) {
  104:                 // Unparsable: sanitized away at runtime, no budget results.
  105:             }
  106:         }
  107:         return false;
  108:     }
  109: 
  110:     public static ExternalMetaCacheBudgetManager fromConfig() {
  111:         String configured = Config.external_meta_cache_max_weight;
  112:         long parsed = CacheSpec.parseWeight(
  113:                 configured,
  114:                 "external_meta_cache_max_weight",
  115:                 true,
  116:                 Runtime.getRuntime().maxMemory());
  117:         if (configured.trim().endsWith("%") && parsed == 0L) {
  118:             throw new IllegalArgumentException(
  119:                     "external_meta_cache_max_weight percentage must be greater than 0%");
  120:         }
  121:         return new ExternalMetaCacheBudgetManager(parsed == 0L ? OptionalLong.empty() : OptionalLong.of(parsed));
  122:     }
  123: 
  124:     public OptionalLong parseCatalogMaxWeight(Map<String, String> catalogProperties) {
  125:         String configured = catalogProperties.get(CATALOG_MAX_WEIGHT_PROPERTY);
  126:         if (configured == null) {
  127:             return OptionalLong.empty();
  128:         }
```

### 7. `be/src/exprs/function/function_hash.cpp`
Lines 104-140: matched function symbol get_name
```text
  104:             if constexpr (first) {
  105:                 init_murmur_hash3_128(state[i], value.data(), value.size());
  106:             } else {
  107:                 update_murmur_hash3_128(state[i], value.data(), value.size());
  108:             }
  109:         }
  110:     } else {
  111:         DCHECK(false);
  112:         return Status::NotSupported("Illegal column {} of argument of function {}",
  113:                                     column->get_name(), function_name);
  114:     }
  115:     return Status::OK();
  116: }
  117: 
  118: } // namespace
  119: 
  120: template <PrimitiveType ReturnType, bool is_mmh64_v2 = false>
  121: struct MurmurHash3Impl {
  122:     static constexpr auto get_name() {
  123:         if constexpr (ReturnType == TYPE_INT) {
  124:             return "murmur_hash3_32";
  125:         } else if constexpr (ReturnType == TYPE_LARGEINT) {
  126:             return "murmur_hash3_u64_v2";
  127:         } else if constexpr (is_mmh64_v2) {
  128:             return "murmur_hash3_64_v2";
  129:         } else {
  130:             return "murmur_hash3_64";
  131:         }
  132:     }
  133:     static constexpr auto name = get_name();
  134: 
  135:     static Status empty_apply(IColumn& icolumn, size_t input_rows_count) {
  136:         ColumnVector<ReturnType>& vec_to = assert_cast<ColumnVector<ReturnType>&>(icolumn);
  137:         vec_to.get_data().assign(
  138:                 input_rows_count,
  139:                 static_cast<typename PrimitiveTypeTraits<ReturnType>::CppType>(emtpy_value));
  140:         return Status::OK();
```
Lines 154-190: matched function symbol constexpr
```text
  154:     static Status execute(const IDataType* type, const IColumn* column, size_t input_rows_count,
  155:                           IColumn& col_to) {
  156:         auto& to_column = assert_cast<ColumnVector<ReturnType>&>(col_to);
  157:         if constexpr (first) {
  158:             if constexpr (ReturnType == TYPE_INT) {
  159:                 to_column.insert_many_vals(static_cast<Int32>(HashUtil::MURMUR3_32_SEED),
  160:                                            input_rows_count);
  161:             } else {
  162:                 to_column.insert_many_defaults(input_rows_count);
  163:             }
  164:         }
  165:         auto& col_to_data = to_column.get_data();
  166:         if (const auto* col_from = check_and_get_column<ColumnString>(column)) {
  167:             const typename ColumnString::Chars& data = col_from->get_chars();
  168:             const typename ColumnString::Offsets& offsets = col_from->get_offsets();
  169:             size_t size = offsets.size();
  170:             ColumnString::Offset current_offset = 0;
  171:             for (size_t i = 0; i < size; ++i) {
  172:                 if constexpr (ReturnType == TYPE_INT) {
  173:                     col_to_data[i] = HashUtil::murmur_hash3_32(
  174:                             reinterpret_cast<const char*>(&data[current_offset]),
  175:                             offsets[i] - current_offset, col_to_data[i]);
  176:                 } else {
  177:                     col_to_data[i] = HashUtil::murmur_hash3_64<is_mmh64_v2>(
  178:                             reinterpret_cast<const char*>(&data[current_offset]),
  179:                             offsets[i] - current_offset, static_cast<uint64_t>(col_to_data[i]));
  180:                 }
  181:                 current_offset = offsets[i];
  182:             }
  183:         } else if (const ColumnConst* col_from_const =
  184:                            check_and_get_column_const_string_or_fixedstring(column)) {
  185:             auto value = col_from_const->get_value<TYPE_STRING>();
  186:             for (size_t i = 0; i < input_rows_count; ++i) {
  187:                 if constexpr (ReturnType == TYPE_INT) {
  188:                     col_to_data[i] =
  189:                             HashUtil::murmur_hash3_32(value.data(), value.size(), col_to_data[i]);
  190:                 } else {
```

### 8. `fe/fe-core/src/main/java/org/apache/doris/datasource/iceberg/IcebergTransaction.java`
Lines 64-100: matched class symbol IcebergTransaction
```text
   64: import org.apache.iceberg.io.WriteResult;
   65: import org.apache.iceberg.types.Types;
   66: import org.apache.iceberg.util.ContentFileUtil;
   67: import org.apache.logging.log4j.LogManager;
   68: import org.apache.logging.log4j.Logger;
   69: 
   70: import java.io.IOException;
   71: import java.util.ArrayList;
   72: import java.util.Arrays;
   73: import java.util.Collections;
   74: import java.util.HashMap;
   75: import java.util.HashSet;
   76: import java.util.LinkedHashMap;
   77: import java.util.List;
   78: import java.util.Map;
   79: import java.util.Optional;
   80: import java.util.function.BooleanSupplier;
   81: 
   82: public class IcebergTransaction implements Transaction {
   83: 
   84:     private static final Logger LOG = LogManager.getLogger(IcebergTransaction.class);
   85:     private static final String DELETE_ISOLATION_LEVEL = "delete_isolation_level";
   86:     private static final String DELETE_ISOLATION_LEVEL_DEFAULT = "serializable";
   87: 
   88:     private final IcebergMetadataOps ops;
   89:     private Table table;
   90: 
   91:     private org.apache.iceberg.Transaction transaction;
   92:     private final List<TIcebergCommitData> commitDataList = Lists.newArrayList();
   93:     private Optional<Expression> conflictDetectionFilter = Optional.empty();
   94: 
   95:     private IcebergInsertCommandContext insertCtx;
   96:     private Optional<IcebergWriteSchemaContext> writeSchemaContext = Optional.empty();
   97:     private String branchName;
   98:     private Long baseSnapshotId;
   99:     private boolean hasStagedUpdates;
  100:     private Map<String, List<DeleteFile>> rewrittenDeleteFilesByReferencedDataFile = Collections.emptyMap();
```
Lines 108-144: matched method symbol setRewrittenDeleteFilesByReferencedDataFile
```text
  108:     public IcebergTransaction(IcebergMetadataOps ops) {
  109:         this.ops = ops;
  110:     }
  111: 
  112:     public void updateIcebergCommitData(List<TIcebergCommitData> commitDataList) {
  113:         synchronized (this) {
  114:             this.commitDataList.addAll(commitDataList);
  115:         }
  116:     }
  117: 
  118:     public void setConflictDetectionFilter(Expression filter) {
  119:         conflictDetectionFilter = Optional.ofNullable(filter);
  120:     }
  121: 
  122:     public void clearConflictDetectionFilter() {
  123:         conflictDetectionFilter = Optional.empty();
  124:     }
  125: 
  126:     public void setRewrittenDeleteFilesByReferencedDataFile(
  127:             Map<String, List<DeleteFile>> rewrittenDeleteFilesByReferencedDataFile) {
  128:         this.rewrittenDeleteFilesByReferencedDataFile =
  129:                 rewrittenDeleteFilesByReferencedDataFile == null
  130:                         ? Collections.emptyMap()
  131:                         : rewrittenDeleteFilesByReferencedDataFile;
  132:     }
  133: 
  134:     public List<TIcebergCommitData> getCommitDataList() {
  135:         return commitDataList;
  136:     }
  137: 
  138:     public void updateRewriteFiles(List<DataFile> filesToDelete) {
  139:         synchronized (this) {
  140:             this.filesToDelete.addAll(filesToDelete);
  141:         }
  142:     }
  143: 
  144:     /** Begin an insert against the metadata generation retained during sink binding. */
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
