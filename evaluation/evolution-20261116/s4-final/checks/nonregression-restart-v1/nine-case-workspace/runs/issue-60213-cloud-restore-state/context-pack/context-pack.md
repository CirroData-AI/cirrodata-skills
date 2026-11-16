# Doris Agent Context Pack

- Context pack version: `2026-11-09-v1.32-navigation-ranking-separation`
- Task type: `bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 78847/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-evolution-s4-20261116/nonregression-restart-v1/nine-case-workspace/runs/issue-60213-cloud-restore-state/context-pack/snippets`

## Task

Cloud restore must preserve source replica allocation and persist reserve_replica through FE replay.
restore a cloud table with reserve_replica, restart FE, and resume loading
restored replica allocation is lost after metadata replay
restored replica allocation and reserve_replica remain stable

## Agent instructions

1. A patch may be proposed, but keep it minimal and validate with the selected tests before PR check.
2. Trace restore properties from statement parsing through job construction and metadata replay.
3. Verify replica allocation reconstruction separately from restore-job property persistence.
4. Prefer targeted RestoreJob/CloudRestoreJob unit coverage plus the narrowest backup/restore regression.

## Context budget

- Measurement: `serialized_context_files_json_entries`
- Included files: `11`
- Dropped files: `0`
- Snippet-trimmed files: `0`
- Direct-evidence filter active: `True`; weak context trimmed: `17829`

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
- `test_backup_restore_reserve_dynamic_partition_false`
- `test_backup_restore_dynamic_partition_reserve_true`
- `test_backup_restore_table_auto_bucket`
- `test_backup_store_with_db_properties`

### Active semantic profiles
- `optimizer_planning` weight=`medium`
- `execution_engine` weight=`low`
- `performance` weight=`low`
- `backup_restore` weight=`medium`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/distribute/worker/job/UnassignedScanBucketOlapTableJob.java`
   - Likely production code inferred from selected tests and path semantics.
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/PartitionTableInfo.java`
   - Likely production code inferred from selected tests and path semantics.
4. `be/src/vec/aggregate_functions/aggregate_function_group_array_intersect.h`
   - Supporting implementation surface; read after direct rule candidates.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/distribute/worker/job/UnassignedScanBucketOlapTableJob.java` score=`123.0`
  - production expansion path terms: bucket, job, table | production expansion symbol terms: bucket, job, partition, table | matched production symbols: UnassignedScanBucketOlapTableJob, insideMachineParallelization, fillUpInstances, fullBucketNum, missingBuckets, usedBuckets | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java` score=`118.5`
  - production expansion path terms: table | production expansion symbol terms: auto, bucket, partition, properties, table | matched production symbols: CreateTableInfo, withTableNameAndIfNotExists, getTableName, getProperties, getTableNameParts, validateCreateTableAsSelect | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/PartitionTableInfo.java` score=`109.5`
  - production expansion path terms: partition, table | production expansion symbol terms: auto, partition, table | matched production symbols: PartitionTableInfo, isAutoPartition, getPartitionType, validatePartitionColumn, validatePartitionInfo, convertToPartitionDesc | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/insert/InsertOverwriteTableCommand.java` score=`103.5`
  - production expansion path terms: table | production expansion symbol terms: auto, partition, table | matched production symbols: InsertOverwriteTableCommand, isAutoDetectOverwrite, allowInsertOverwrite, insertIntoPartitions, insertIntoAutoDetect, isForceDropPartition | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/distribute/worker/job/UnassignedJobBuilder.java` score=`103.5`
  - production expansion path terms: job | production expansion symbol terms: bucket, job, table | matched production symbols: UnassignedJobBuilder, buildJobs, buildJob, buildLeafOrScanJob, buildSpecifyInstancesJob, buildScanOlapTableJob | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalOlapTableSink.java` score=`103.5`
  - production expansion path terms: table | production expansion symbol terms: partition, properties, table | matched production symbols: PhysicalOlapTableSink, getTargetTable, getPartitionIds, withPhysicalPropertiesAndStats, getRequirePhysicalProperties, resetLogicalProperties | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/CheckRestorePartition.java` score=`102.0`
  - production expansion path terms: partition, restore | production expansion symbol terms: partition, restore | matched production symbols: CheckRestorePartition, checkRestorePartition | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/distribute/worker/job/UnassignedScanSingleOlapTableJob.java` score=`102.0`
  - production expansion path terms: job, table | production expansion symbol terms: job, table | matched production symbols: UnassignedScanSingleOlapTableJob, insideMachineParallelization, fillUpAssignedJobs | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/distribute/worker/job/UnassignedScanSingleRemoteTableJob.java` score=`102.0`
  - production expansion path terms: job, table | production expansion symbol terms: job, table | matched production symbols: UnassignedScanSingleRemoteTableJob, fillUpAssignedJobs | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/PartitionCompensator.java` score=`96.0`
  - production expansion path terms: partition | production expansion symbol terms: partition, table | matched production symbols: PartitionCompensator, calcInvalidPartitions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/PartitionPruner.java` score=`96.0`
  - production expansion path terms: partition | production expansion symbol terms: partition, table | matched production symbols: PartitionPruner, PartitionTableType, prune, toPartitionEvaluator, canBePrunedOut | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/PruneEmptyPartition.java` score=`96.0`
  - production expansion path terms: partition | production expansion symbol terms: partition, table | matched production symbols: PruneEmptyPartition, selectNonEmptyPartitionIdsForTxnLoad | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java` score=`87.0`
  - production expansion path terms: backup, cloud, job, restore | production expansion symbol terms: auto, cloud, job, partition, restore, table | matched production symbols: CloudRestoreJob, buildConnectContext, checkStorageVault, prepareAndSendSnapshotTaskForOlapTable, createDownloadTask, resetPartitionForRestore | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java` score=`81.0`
  - production expansion path terms: backup, job, restore | production expansion symbol terms: backup, job, partition, properties, restore, table | matched production symbols: RestoreJob, RestoreJobState, getState, checkTaskStatus, checkStorageVault, bindLocalAndRemoteOlapTableReplicas | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java` score=`61.5`
  - production expansion path terms: backup | production expansion symbol terms: backup, job, properties, restore, table | matched production symbols: BackupHandler, getJob, getJobs, mergeProperties, process, backup | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/backup/BackupJob.java` score=`60.0`
  - production expansion path terms: backup, job | production expansion symbol terms: backup, job, properties, table | matched production symbols: BackupJob, BackupJobState, getState, getBackupMeta, getJobInfo, getLocalJobInfoFilePath | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/backup/BackupJobInfo.java` score=`60.0`
  - production expansion path terms: backup, job | production expansion symbol terms: backup, job, partition, table | matched production symbols: BackupJobInfo, getBackupTime, initBackupJobInfoAfterDeserialize, getOlapTableInfo, removeTable, removeOlapTable | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/statistics/AnalysisManager.java` score=`55.5`
  - production expansion symbol terms: auto, job, partition, properties, table | matched production symbols: buildAnalysisInfosForDB, createAnalysisJob, buildAndAssignJob, sendJobId, buildAnalysisJobInfo, recordAnalysisJob | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java` score=`51.0`
  - production expansion symbol terms: partition, table | matched production symbols: isUniqueKeyTable, isDupOrMowKeyTable, isInvertedIndexEnabledOnTable, pushdownMinMaxOnUniqueTable, getHashAggregatePartitionExpressions | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java` score=`51.0`
  - production expansion symbol terms: partition, properties | matched production symbols: getPartitionExpressions, getRequireProperties, withPartitionExpressions, withPhysicalPropertiesAndStats, withRequirePropertiesAndChild, resetLogicalProperties | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ExportCommand.java` score=`50.5`
  - production expansion symbol terms: job, properties, table | matched production symbols: checkAllParameters, checkPropertyKey, checkPartitions, generateExportJob, checkFileProperties, getFileProperties | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BulkLoadDataDesc.java` score=`50.5`
  - production expansion symbol terms: partition, properties, table | matched production symbols: getTableName, getPartitionNames, getProperties, isLoadFromTable | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateMTMVInfo.java` score=`50.5`
  - production expansion symbol terms: partition, properties, table | matched production symbols: analyzeProperties, analyzeQuery, getRelation, generatePartitionDesc, analyzeExpressions | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalDeferMaterializeOlapScan.java` score=`50.5`
  - production expansion symbol terms: partition, properties, table | matched production symbols: getTable, getSelectedPartitionIds, withPhysicalPropertiesAndStats | FE Nereids rule/planner semantic supporting surface

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/exec/schema_scanner/schema_helper.h` score=`-70.0`
  - production expansion symbol terms: job, table | matched production symbols: TDescribeTableParams, TDescribeTableResult, TFetchRoutineLoadJobRequest, TFetchRoutineLoadJobResult, TFetchSchemaTableDataRequest, TFetchSchemaTableDataResult | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/schema_scanner/schema_routine_load_job_scanner.cpp` score=`-64.0`
  - production expansion path terms: job | production expansion symbol terms: job, table | matched production symbols: SchemaScanner, SchemaRoutineLoadJobScanner::start, SchemaRoutineLoadJobScanner::get_next_block_internal, SchemaRoutineLoadJobScanner::_fill_block_impl | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/schema_scanner/schema_routine_load_job_scanner.h` score=`-71.5`
  - production expansion path terms: job | production expansion symbol terms: job | matched production symbols: SchemaRoutineLoadJobScanner | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/schema_scanner/schema_table_options_scanner.cpp` score=`-71.5`
  - production expansion path terms: table | production expansion symbol terms: table | matched production symbols: SchemaScanner, SchemaTableOptionsScanner::start, SchemaTableOptionsScanner::get_onedb_info_from_fe, SchemaTableOptionsScanner::check_and_mark_eos, SchemaTableOptionsScanner::get_next_block_internal | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/schema_scanner/schema_table_options_scanner.h` score=`-71.5`
  - production expansion path terms: table | production expansion symbol terms: table | matched production symbols: SchemaTableOptionsScanner | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/schema_scanner/schema_table_privileges_scanner.cpp` score=`-71.5`
  - production expansion path terms: table | production expansion symbol terms: table | matched production symbols: SchemaScanner, SchemaTablePrivilegesScanner::start, SchemaTablePrivilegesScanner::_get_new_table, SchemaTablePrivilegesScanner::get_next_block_internal, SchemaTablePrivilegesScanner::_fill_block_impl | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/schema_scanner/schema_table_privileges_scanner.h` score=`-71.5`
  - production expansion path terms: table | production expansion symbol terms: table | matched production symbols: SchemaTablePrivilegesScanner | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/schema_scanner/schema_table_properties_scanner.cpp` score=`-58.0`
  - production expansion path terms: properties, table | production expansion symbol terms: properties, table | matched production symbols: SchemaScanner, SchemaTablePropertiesScanner::start, SchemaTablePropertiesScanner::get_onedb_info_from_fe, SchemaTablePropertiesScanner::check_and_mark_eos, SchemaTablePropertiesScanner::get_next_block_internal | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/schema_scanner/schema_table_properties_scanner.h` score=`-58.0`
  - production expansion path terms: properties, table | production expansion symbol terms: properties, table | matched production symbols: SchemaTablePropertiesScanner | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/table_connector.cpp` score=`-71.5`
  - production expansion path terms: table | production expansion symbol terms: table | matched production symbols: TableConnector::init_profile, TableConnector::utf8_to_u16string | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/table_connector.h` score=`-71.5`
  - production expansion path terms: table | production expansion symbol terms: table | matched production symbols: TableConnector | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/exec/tablet_info.cpp` score=`-70.0`
  - production expansion symbol terms: partition, table | matched production symbols: OlapTableIndexSchema::to_protobuf, OlapTableSchemaParam::init, OlapTableSchemaParam::init_unique_key_update_mode, OlapTableSchemaParam::to_protobuf, OlapTableSchemaParam::debug_string, VOlapTablePartitionParam::init | BE runtime/engine candidate lacks runtime/profile/crash evidence

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/distribute/worker/job/UnassignedScanBucketOlapTableJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/PartitionTableInfo.java`
- `be/src/vec/aggregate_functions/aggregate_function_group_array_intersect.h`

### Deferred BE candidates
- None

## Context files

### 1. `fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java`
- score: `254.0` bucket=`primary` priority=`high` source=`root-cause+rule-review-context`
- reason: Declarative production candidate from backup_restore_state_and_replica_semantics. | Read-only declarative review context from backup_restore_state_and_replica_semantics. | Token overlap: auto, backup, check, cloud, cloud_restore_job, job, partition, replay, restore, restore_job | Exact identifier overlap: reserve_replica (file content) | semantic path term:backup | semantic path term:restore | semantic symbol term:close,replay,restore
- matched terms: `auto`, `backup`, `check`, `cloud`, `cloud_restore_job`, `db`, `fe`, `job`, `partition`, `replay`, `restore`, `restore_job`
- relevant symbols:
  - `class` `CloudRestoreJob` line=73
  - `method` `buildConnectContext` line=133
  - `method` `checkIfNeedCancel` line=160
  - `method` `checkStorageVault` line=170
  - `method` `prepareAndSendSnapshotTaskForOlapTable` line=248
  - `method` `createDownloadTask` line=287
  - `method` `cleanMetaObjects` line=303
  - `method` `resetPartitionForRestore` line=313
- snippets:
  - lines 55-91: matched class symbol CloudRestoreJob
  - lines 115-151: matched method symbol buildConnectContext
  - lines 152-188: matched method symbol checkStorageVault

### 2. `fe/fe-core/src/test/java/org/apache/doris/cloud/backup/CloudRestoreJobTest.java`
- score: `128.0` bucket=`tests` priority=`high` source=`rule-review-context+rule-test-candidate`
- reason: Read-only declarative review context from backup_restore_state_and_replica_semantics. | Executable declarative test candidate from backup_restore_state_and_replica_semantics. | Token overlap: backup, check, cloud, cloud_restore_job, cloud_restore_job_test, fe_fe_core_src_test_java_org_apache_doris_cloud_backup_cloud_restore_job_test_java, job, restore | semantic path term:backup | semantic path term:restore | test context preferred for active semantic profile | semantic symbol term:restore
- matched terms: `backup`, `check`, `cloud`, `cloud_restore_job`, `cloud_restore_job_test`, `fe`, `fe_fe_core_src_test_java_org_apache_doris_cloud_backup_cloud_restore_job_test_java`, `job`, `restore`
- relevant symbols:
  - `class` `CloudRestoreJobTest` line=67
  - `method` `testStorageVaultCheck` line=212
  - `method` `testCloudClusterCheck` line=227
  - `method` `getCloudClusterIdByName` line=231
  - `method` `getCloudClusterIdByName` line=241
- snippets:
  - lines 49-85: matched class symbol CloudRestoreJobTest
  - lines 194-230: matched method symbol testStorageVaultCheck
  - lines 86-122: matched task/root-cause token

### 3. `fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java`
- score: `294.0` bucket=`supporting` priority=`high` source=`rule-review-context`
- reason: Read-only declarative review context from backup_restore_state_and_replica_semantics. | Token overlap: after, backup, catalog, check, cloud_restore_job, job, properties, replay, report, reserve_replica | Exact identifier overlap: reserve_replica | Exact identifier overlap: reserve_replica (file content) | semantic path term:backup | semantic symbol term:backup,replay,restore
- matched terms: `after`, `backup`, `catalog`, `check`, `cloud_restore_job`, `db`, `fe`, `job`, `properties`, `replay`, `report`, `reserve_replica`
- relevant symbols:
  - `class` `BackupHandler` line=91
  - `method` `getJob` line=178
  - `method` `getJobs` line=182
  - `method` `runAfterCatalogReady` line=195
  - `method` `mergeProperties` line=283
  - `method` `process` line=338
  - `method` `backup` line=402
  - `method` `restore` line=559
- snippets:
  - lines 73-109: matched class symbol BackupHandler
  - lines 160-196: matched method symbol getJob
  - lines 265-301: matched method symbol mergeProperties

### 4. `fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java`
- score: `266.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: allocation, backup, dynamic, job, partition, properties, property, replica, reserve, reserve_replica | Exact identifier overlap: reserve_replica | Exact identifier overlap: reserve_replica (file content) | semantic path term:restore | semantic symbol term:backup,replicaAllocation,restore
- matched terms: `allocation`, `backup`, `dynamic`, `fe`, `job`, `partition`, `properties`, `property`, `replica`, `reserve`, `reserve_replica`, `restore`
- relevant symbols:
  - `class` `RestoreStmt` line=45
  - `method` `getReplicaAlloc` line=91
  - `method` `getBackupTimestamp` line=95
  - `method` `reserveReplica` line=103
  - `method` `reserveDynamicPartitionEnable` line=107
  - `method` `getMeta` line=115
  - `method` `getJobInfo` line=119
  - `method` `isAtomicRestore` line=139
- snippets:
  - lines 27-63: matched class symbol RestoreStmt
  - lines 73-109: matched method symbol getReplicaAlloc
  - lines 121-157: matched method symbol isAtomicRestore

### 5. `fe/fe-core/src/main/java/org/apache/doris/catalog/TableProperty.java`
- score: `264.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: allocation, auto, bucket, catalog, dynamic, partition, properties, property, replica, reserve | Exact identifier overlap: reserve_replica | Exact identifier overlap: reserve_replica (file content) | semantic symbol term:estimate,execute,replicaAllocation,restore
- matched terms: `allocation`, `auto`, `bucket`, `catalog`, `dynamic`, `fe`, `partition`, `properties`, `property`, `replica`, `reserve`, `reserve_replica`
- relevant symbols:
  - `class` `TableProperty` line=60
  - `method` `isSamePrefixProperties` line=143
  - `method` `buildProperty` line=152
  - `method` `resetPropertiesForRestore` line=189
  - `method` `buildDynamicProperty` line=206
  - `method` `executeBuildDynamicProperty` line=211
  - `method` `buildInMemory` line=226
  - `method` `buildInAtomicRestore` line=231
- snippets:
  - lines 42-78: matched class symbol TableProperty
  - lines 125-161: matched method symbol isSamePrefixProperties
  - lines 171-207: matched method symbol resetPropertiesForRestore

### 6. `fe/fe-core/src/main/java/org/apache/doris/catalog/OlapTable.java`
- score: `256.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: allocation, catalog, check, dynamic, partition, properties, property, replica, reserve, reserve_replica | Exact identifier overlap: reserve_replica | Exact identifier overlap: reserve_replica (file content) | semantic symbol term:replicaAllocation,restore
- matched terms: `allocation`, `catalog`, `check`, `db`, `dynamic`, `fe`, `partition`, `properties`, `property`, `replica`, `reserve`, `reserve_replica`
- relevant symbols:
  - `class` `OlapTable` line=128
  - `method` `getOriginPartitions` line=133
  - `method` `getPartitionMetaVersion` line=138
  - `method` `getPartitionMetaLoadTimeMillis` line=143
  - `enum` `OlapTableState` line=147
  - `method` `getOrCreatTableProperty` line=269
  - `method` `isTemporaryPartition` line=311
  - `method` `setTableProperty` line=315
- snippets:
  - lines 110-146: matched class symbol OlapTable
  - lines 251-287: matched method symbol getOrCreatTableProperty
  - lines 293-329: matched method symbol isTemporaryPartition

### 7. `fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java`
- score: `214.0` bucket=`supporting` priority=`high` source=`rule-review-context`
- reason: Read-only declarative review context from backup_restore_state_and_replica_semantics. | Token overlap: backup, check, job, partition, properties, replay, restore, restore_job, restored, state | Exact identifier overlap: reserve_replica (file content) | semantic path term:backup | semantic path term:restore | semantic symbol term:backup,replay,restore,source
- matched terms: `backup`, `check`, `db`, `fe`, `job`, `partition`, `properties`, `replay`, `restore`, `restore_job`, `restored`, `state`
- relevant symbols:
  - `class` `RestoreJob` line=119
  - `enum` `RestoreJobState` line=133
  - `method` `getState` line=282
  - `method` `checkTaskStatus` line=369
  - `method` `replayRun` line=381
  - `method` `replayCancel` line=396
  - `method` `checkIfNeedCancel` line=505
  - `method` `checkAndPrepareMeta` line=564
- snippets:
  - lines 101-137: matched class symbol RestoreJob
  - lines 264-300: matched method symbol getState
  - lines 351-387: matched method symbol checkTaskStatus

### 8. `regression-test/suites/backup_restore/test_backup_restore_reserve_dynamic_partition_false.groovy`
- score: `198.0` bucket=`supporting` priority=`high` source=`rule-review-context`
- reason: Read-only declarative review context from backup_restore_state_and_replica_semantics. | Token overlap: backup, backup_restore, backup_restore_reserve_dynamic_partition_false, dynamic, groovy, partition, regression, regression_test_suites_backup_restore_test_backup_restore_reserve_dynamic_partition_false_groovy, reserve, restore | Exact identifier overlap: reserve_replica (file content) | semantic path term:backup | semantic path term:restore
- matched terms: `backup`, `backup_restore`, `backup_restore_reserve_dynamic_partition_false`, `dynamic`, `groovy`, `partition`, `regression`, `regression_test_suites_backup_restore_test_backup_restore_reserve_dynamic_partition_false_groovy`, `reserve`, `restore`, `suites`, `test_backup_restore_reserve_dynamic_partition_false`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 57-93: matched task/root-cause token

### 9. `regression-test/suites/backup_restore/test_backup_restore_reserve_dynamic_partition_true.groovy`
- score: `198.0` bucket=`supporting` priority=`high` source=`rule-review-context`
- reason: Read-only declarative review context from backup_restore_state_and_replica_semantics. | Token overlap: backup, backup_restore, backup_restore_reserve_dynamic_partition_true, dynamic, groovy, partition, regression, regression_test_suites_backup_restore_test_backup_restore_reserve_dynamic_partition_true_groovy, reserve, restore | Exact identifier overlap: reserve_replica (file content) | semantic path term:backup | semantic path term:restore
- matched terms: `backup`, `backup_restore`, `backup_restore_reserve_dynamic_partition_true`, `dynamic`, `groovy`, `partition`, `regression`, `regression_test_suites_backup_restore_test_backup_restore_reserve_dynamic_partition_true_groovy`, `reserve`, `restore`, `suites`, `test_backup_restore_reserve_dynamic_partition_true`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 57-93: matched task/root-cause token

### 10. `regression-test/suites/backup_restore/test_backup_restore_table_auto_bucket.groovy`
- score: `198.0` bucket=`supporting` priority=`high` source=`rule-review-context`
- reason: Read-only declarative review context from backup_restore_state_and_replica_semantics. | Token overlap: auto, backup, backup_restore, backup_restore_table_auto_bucket, bucket, groovy, regression, regression_test_suites_backup_restore_test_backup_restore_table_auto_bucket_groovy, restore, suites | Exact identifier overlap: reserve_replica (file content) | semantic path term:backup | semantic path term:restore
- matched terms: `auto`, `backup`, `backup_restore`, `backup_restore_table_auto_bucket`, `bucket`, `groovy`, `regression`, `regression_test_suites_backup_restore_test_backup_restore_table_auto_bucket_groovy`, `restore`, `suites`, `table`, `test_backup_restore_table_auto_bucket`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 50-84: matched task/root-cause token

### 11. `regression-test/suites/backup_restore/test_backup_store_with_db_properties.groovy`
- score: `198.0` bucket=`supporting` priority=`high` source=`rule-review-context`
- reason: Read-only declarative review context from backup_restore_state_and_replica_semantics. | Token overlap: backup, backup_restore, backup_store_with_db_properties, groovy, properties, regression, regression_test_suites_backup_restore_test_backup_store_with_db_properties_groovy, restore, store, suites | Exact identifier overlap: reserve_replica (file content) | semantic path term:backup | semantic path term:restore
- matched terms: `backup`, `backup_restore`, `backup_store_with_db_properties`, `db`, `groovy`, `properties`, `regression`, `regression_test_suites_backup_restore_test_backup_store_with_db_properties_groovy`, `restore`, `store`, `suites`, `test_backup_store_with_db_properties`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 38-74: matched task/root-cause token

## Inline snippets

### 1. `fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java`
Lines 55-91: matched class symbol CloudRestoreJob
```text
   55: import org.apache.doris.qe.ConnectContext;
   56: import org.apache.doris.task.DownloadTask;
   57: import org.apache.doris.thrift.TStorageMedium;
   58: 
   59: import com.google.common.base.Preconditions;
   60: import com.google.common.base.Strings;
   61: import com.google.common.collect.Lists;
   62: import com.google.gson.annotations.SerializedName;
   63: import org.apache.logging.log4j.LogManager;
   64: import org.apache.logging.log4j.Logger;
   65: 
   66: import java.io.IOException;
   67: import java.util.ArrayList;
   68: import java.util.Collection;
   69: import java.util.HashMap;
   70: import java.util.List;
   71: import java.util.Map;
   72: 
   73: public class CloudRestoreJob extends RestoreJob {
   74: 
   75:     private static final Logger LOG = LogManager.getLogger(CloudRestoreJob.class);
   76: 
   77:     private static final String PROP_STORAGE_VAULT_NAME = RestoreStmt.PROP_STORAGE_VAULT_NAME;
   78: 
   79:     @SerializedName("storageVaultName")
   80:     private String storageVaultName = null;
   81: 
   82:     @SerializedName("cloudClusterName")
   83:     private String cloudClusterName = null;
   84: 
   85:     private String storageVaultId = "";
   86: 
   87:     private String cloudClusterId = null;
   88: 
   89:     private Map<Pair<OlapTable, Partition>, List<Cloud.CreateTabletsRequest.Builder>> tabletRequests = new HashMap<>();
   90: 
   91:     public enum MetaSeriviceOperation {
```
Lines 115-151: matched method symbol buildConnectContext
```text
  115:             properties.put(PROP_STORAGE_VAULT_NAME, storageVaultName);
  116:         }
  117:         ConnectContext context = ConnectContext.get();
  118:         if (context != null) {
  119:             String clusterName = "";
  120:             try {
  121:                 clusterName = context.getCloudCluster();
  122:             } catch (ComputeGroupException e) {
  123:                 LOG.warn("failed to get compute group name", e);
  124:             }
  125:             if (!Strings.isNullOrEmpty(clusterName)) {
  126:                 this.cloudClusterName = clusterName;
  127:                 this.cloudClusterId = ((CloudSystemInfoService) Env.getCurrentSystemInfo()).getCloudClusterIdByName(
  128:                         cloudClusterName);
  129:             }
  130:         }
  131:     }
  132: 
  133:     private AutoCloseConnectContext buildConnectContext() throws UserException {
  134:         if (Strings.isNullOrEmpty(cloudClusterName)) {
  135:             throw new UserException("compute group name is not set.");
  136:         }
  137:         if (ConnectContext.get() == null) {
  138:             ConnectContext ctx = new ConnectContext();
  139:             ctx.setCloudCluster(cloudClusterName);
  140:             return new AutoCloseConnectContext(ctx);
  141:         } else {
  142:             ConnectContext.get().setCloudCluster(cloudClusterName);
  143:             return null;
  144:         }
  145:     }
  146: 
  147:     @Override
  148:     public synchronized void run() {
  149:         if (state == RestoreJobState.FINISHED || state == RestoreJobState.CANCELLED) {
  150:             return;
  151:         }
```

### 2. `fe/fe-core/src/test/java/org/apache/doris/cloud/backup/CloudRestoreJobTest.java`
Lines 49-85: matched class symbol CloudRestoreJobTest
```text
   49: import org.apache.doris.qe.ConnectContext;
   50: import org.apache.doris.system.SystemInfoService;
   51: import org.apache.doris.thrift.TSortType;
   52: 
   53: import com.google.common.collect.Lists;
   54: import com.google.common.collect.Maps;
   55: import mockit.Expectations;
   56: import mockit.Injectable;
   57: import mockit.Mock;
   58: import mockit.MockUp;
   59: import mockit.Mocked;
   60: import org.junit.Assert;
   61: import org.junit.Before;
   62: import org.junit.Test;
   63: 
   64: import java.util.List;
   65: import java.util.Map;
   66: 
   67: public class CloudRestoreJobTest {
   68: 
   69:     public static final String TEST_DB_NAME = "test_db";
   70:     public static final long TEST_DB_ID = 10000;
   71:     public static final String TEST_TBL_NAME = "test_tbl";
   72:     public static final long TEST_TBL_ID = 20000;
   73:     public static final long TEST_PARTITION_ID = 30000;
   74:     public static final long TEST_TABLET_ID = 40000;
   75:     public static final long TEST_VERSION = 10;
   76:     public static final String TEST_LABEL = "test_label";
   77:     private Database db;
   78:     private BackupJobInfo jobInfo;
   79:     private CloudRestoreJob job;
   80:     private OlapTable expectedRestoreTbl;
   81:     private long repoId = 20000;
   82: 
   83:     private static FakeEditLog fakeEditLog;
   84:     private static FakeEnv fakeEnv;
   85:     private static Env cloudEnv;
```
Lines 194-230: matched method symbol testStorageVaultCheck
```text
  194:                     List<String> files = Lists.newArrayList(tablet.getId() + ".dat",
  195:                             tablet.getId() + ".idx", tablet.getId() + ".hdr");
  196:                     BackupTabletInfo tabletInfo = new BackupTabletInfo(tablet.getId(), files);
  197:                     idxInfo.sortedTabletInfoList.add(tabletInfo);
  198:                 }
  199:             }
  200:         }
  201: 
  202:         // drop this table, cause we want to try restoring this table
  203:         db.unregisterTable(expectedRestoreTbl.getName());
  204: 
  205:         job = new CloudRestoreJob(TEST_LABEL, "2025-07-01 01:01:01", db.getId(), db.getFullName(), jobInfo,
  206:                 false, new ReplicaAllocation((short) 1), 100000, -1, false,
  207:                 false, false, false, false,
  208:                 false, false, cloudEnv, repo.getId(), "test_vault");
  209:     }
  210: 
  211:     @Test
  212:     public void testStorageVaultCheck() throws UserException {
  213:         // Case 1: Storage vault exists
  214:         job.checkStorageVault(expectedRestoreTbl);
  215:         Assert.assertTrue(job.getStatus().ok());
  216: 
  217:         // Case 2: Storage vault does not exist
  218:         Map<String, String> properties = Maps.newHashMap();
  219:         properties.put("storage_vault_id", "");
  220:         TableProperty tableProperty = new TableProperty(properties);
  221:         expectedRestoreTbl.setTableProperty(tableProperty);
  222:         job.checkStorageVault(expectedRestoreTbl);
  223:         Assert.assertFalse(job.getStatus().ok());
  224:     }
  225: 
  226:     @Test
  227:     public void testCloudClusterCheck() throws UserException {
  228:         // Case 1: Cloud cluster exists
  229:         new MockUp<CloudSystemInfoService>() {
  230:             @Mock
```

### 3. `fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java`
Lines 73-109: matched class symbol BackupHandler
```text
   73: import java.io.DataOutput;
   74: import java.io.File;
   75: import java.io.IOException;
   76: import java.nio.file.Path;
   77: import java.nio.file.Paths;
   78: import java.util.Deque;
   79: import java.util.HashMap;
   80: import java.util.LinkedList;
   81: import java.util.List;
   82: import java.util.Map;
   83: import java.util.Set;
   84: import java.util.concurrent.TimeUnit;
   85: import java.util.concurrent.locks.ReadWriteLock;
   86: import java.util.concurrent.locks.ReentrantLock;
   87: import java.util.concurrent.locks.ReentrantReadWriteLock;
   88: import java.util.function.Predicate;
   89: import java.util.stream.Collectors;
   90: 
   91: public class BackupHandler extends MasterDaemon implements Writable {
   92:     private static final Logger LOG = LogManager.getLogger(BackupHandler.class);
   93: 
   94:     public static final int SIGNATURE_VERSION = 1;
   95:     public static final Path BACKUP_ROOT_DIR = Paths.get(Config.tmp_dir, "backup").normalize();
   96:     public static final Path RESTORE_ROOT_DIR = Paths.get(Config.tmp_dir, "restore").normalize();
   97:     private RepositoryMgr repoMgr = new RepositoryMgr();
   98: 
   99:     // this lock is used for updating dbIdToBackupOrRestoreJobs
  100:     private final ReentrantLock jobLock = new ReentrantLock();
  101: 
  102:     // db id ->  last 10(max_backup_restore_job_num_per_db) backup/restore jobs
  103:     // Newly submitted job will replace the current job, only if current job is finished or cancelled.
  104:     // If the last job is finished, user can get the job info from repository. If the last job is cancelled,
  105:     // user can get the error message before submitting the next one.
  106:     private final Map<Long, Deque<AbstractJob>> dbIdToBackupOrRestoreJobs = new HashMap<>();
  107: 
  108:     // this lock is used for handling one backup or restore request at a time.
  109:     private ReentrantLock seqlock = new ReentrantLock();
```
Lines 160-196: matched method symbol getJob
```text
  160:         // Check and create restore dir if necessarily
  161:         File restoreDir = new File(RESTORE_ROOT_DIR.toString());
  162:         if (!restoreDir.exists()) {
  163:             if (!restoreDir.mkdirs()) {
  164:                 LOG.warn("failed to create restore dir: " + RESTORE_ROOT_DIR);
  165:                 return false;
  166:             }
  167:         } else {
  168:             if (!restoreDir.isDirectory()) {
  169:                 LOG.warn("restore dir is not a directory: " + RESTORE_ROOT_DIR);
  170:                 return false;
  171:             }
  172:         }
  173: 
  174:         isInit = true;
  175:         return true;
  176:     }
  177: 
  178:     public AbstractJob getJob(long dbId) {
  179:         return getCurrentJob(dbId);
  180:     }
  181: 
  182:     public List<AbstractJob> getJobs(long dbId, Predicate<String> predicate) {
  183:         jobLock.lock();
  184:         try {
  185:             return dbIdToBackupOrRestoreJobs.getOrDefault(dbId, new LinkedList<>())
  186:                     .stream()
  187:                     .filter(e -> predicate.test(e.getLabel()))
  188:                     .collect(Collectors.toList());
  189:         } finally {
  190:             jobLock.unlock();
  191:         }
  192:     }
  193: 
  194:     @Override
  195:     protected void runAfterCatalogReady() {
  196:         if (!isInit) {
```

### 4. `fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java`
Lines 27-63: matched class symbol RestoreStmt
```text
   27: import org.apache.doris.common.Config;
   28: import org.apache.doris.common.ErrorCode;
   29: import org.apache.doris.common.ErrorReport;
   30: import org.apache.doris.common.Pair;
   31: import org.apache.doris.common.UserException;
   32: import org.apache.doris.common.util.PrintableMap;
   33: import org.apache.doris.common.util.PropertyAnalyzer;
   34: import org.apache.doris.mysql.privilege.PrivPredicate;
   35: import org.apache.doris.qe.ConnectContext;
   36: 
   37: import com.google.common.base.Preconditions;
   38: import com.google.common.collect.Maps;
   39: import com.google.common.collect.Sets;
   40: import org.apache.commons.lang3.StringUtils;
   41: 
   42: import java.util.Map;
   43: import java.util.Set;
   44: 
   45: public class RestoreStmt extends AbstractBackupStmt implements NotFallbackInParser {
   46:     private static final String PROP_ALLOW_LOAD = "allow_load";
   47:     private static final String PROP_BACKUP_TIMESTAMP = "backup_timestamp";
   48:     private static final String PROP_META_VERSION = "meta_version";
   49:     private static final String PROP_IS_BEING_SYNCED = PropertyAnalyzer.PROPERTIES_IS_BEING_SYNCED;
   50: 
   51:     public static final String PROP_RESERVE_REPLICA = "reserve_replica";
   52:     public static final String PROP_RESERVE_DYNAMIC_PARTITION_ENABLE = "reserve_dynamic_partition_enable";
   53:     public static final String PROP_CLEAN_TABLES = "clean_tables";
   54:     public static final String PROP_CLEAN_PARTITIONS = "clean_partitions";
   55:     public static final String PROP_ATOMIC_RESTORE = "atomic_restore";
   56:     public static final String PROP_FORCE_REPLACE = "force_replace";
   57:     public static final String PROP_STORAGE_VAULT_NAME = "storage_vault_name";
   58: 
   59:     private boolean allowLoad = false;
   60:     private ReplicaAllocation replicaAlloc = ReplicaAllocation.DEFAULT_ALLOCATION;
   61:     private String backupTimestamp = null;
   62:     private int metaVersion = -1;
   63:     private boolean reserveReplica = false;
```
Lines 73-109: matched method symbol getReplicaAlloc
```text
   73:     private String storageVaultName = null;
   74: 
   75:     public RestoreStmt(LabelName labelName, String repoName, AbstractBackupTableRefClause restoreTableRefClause,
   76:             Map<String, String> properties) {
   77:         super(labelName, repoName, restoreTableRefClause, properties);
   78:     }
   79: 
   80:     public RestoreStmt(LabelName labelName, String repoName, AbstractBackupTableRefClause restoreTableRefClause,
   81:             Map<String, String> properties, BackupMeta meta, BackupJobInfo jobInfo) {
   82:         super(labelName, repoName, restoreTableRefClause, properties);
   83:         this.meta = meta;
   84:         this.jobInfo = jobInfo;
   85:     }
   86: 
   87:     public boolean allowLoad() {
   88:         return allowLoad;
   89:     }
   90: 
   91:     public ReplicaAllocation getReplicaAlloc() {
   92:         return replicaAlloc;
   93:     }
   94: 
   95:     public String getBackupTimestamp() {
   96:         return backupTimestamp;
   97:     }
   98: 
   99:     public int getMetaVersion() {
  100:         return metaVersion;
  101:     }
  102: 
  103:     public boolean reserveReplica() {
  104:         return reserveReplica;
  105:     }
  106: 
  107:     public boolean reserveDynamicPartitionEnable() {
  108:         return reserveDynamicPartitionEnable;
  109:     }
```

### 5. `fe/fe-core/src/main/java/org/apache/doris/catalog/TableProperty.java`
Lines 42-78: matched class symbol TableProperty
```text
   42: import com.google.gson.annotations.SerializedName;
   43: import org.apache.logging.log4j.LogManager;
   44: import org.apache.logging.log4j.Logger;
   45: 
   46: import java.io.DataInput;
   47: import java.io.DataOutput;
   48: import java.io.IOException;
   49: import java.util.Arrays;
   50: import java.util.HashMap;
   51: import java.util.List;
   52: import java.util.Map;
   53: 
   54: /**
   55:  * TableProperty contains additional information about OlapTable
   56:  * TableProperty includes properties to persistent the additional information
   57:  * Different properties is recognized by prefix such as dynamic_partition
   58:  * If there is different type properties is added, write a method such as buildDynamicProperty to build it.
   59:  */
   60: public class TableProperty implements Writable, GsonPostProcessable {
   61:     private static final Logger LOG = LogManager.getLogger(TableProperty.class);
   62: 
   63:     @SerializedName(value = "properties")
   64:     private Map<String, String> properties;
   65: 
   66:     // the follower variables are built from "properties"
   67:     private DynamicPartitionProperty dynamicPartitionProperty =
   68:             EnvFactory.getInstance().createDynamicPartitionProperty(Maps.newHashMap());
   69:     private ReplicaAllocation replicaAlloc = ReplicaAllocation.DEFAULT_ALLOCATION;
   70:     private boolean isInMemory = false;
   71:     private short minLoadReplicaNum = -1;
   72:     private long ttlSeconds = 0L;
   73:     private boolean isInAtomicRestore = false;
   74: 
   75:     private String storagePolicy = "";
   76:     private Boolean isBeingSynced = null;
   77:     private BinlogConfig binlogConfig;
   78: 
```
Lines 125-161: matched method symbol isSamePrefixProperties
```text
  125:                                     = PropertyAnalyzer.TIME_SERIES_COMPACTION_TIME_THRESHOLD_SECONDS_DEFAULT_VALUE;
  126: 
  127:     private long timeSeriesCompactionEmptyRowsetsThreshold
  128:                                     = PropertyAnalyzer.TIME_SERIES_COMPACTION_EMPTY_ROWSETS_THRESHOLD_DEFAULT_VALUE;
  129: 
  130:     private long timeSeriesCompactionLevelThreshold
  131:                                     = PropertyAnalyzer.TIME_SERIES_COMPACTION_LEVEL_THRESHOLD_DEFAULT_VALUE;
  132: 
  133:     private String autoAnalyzePolicy = PropertyAnalyzer.ENABLE_AUTO_ANALYZE_POLICY;
  134: 
  135:     private TEncryptionAlgorithm encryptionAlgorithm = TEncryptionAlgorithm.PLAINTEXT;
  136: 
  137:     private DataSortInfo dataSortInfo = new DataSortInfo();
  138: 
  139:     public TableProperty(Map<String, String> properties) {
  140:         this.properties = properties;
  141:     }
  142: 
  143:     public static boolean isSamePrefixProperties(Map<String, String> properties, String prefix) {
  144:         for (String value : properties.keySet()) {
  145:             if (!value.startsWith(prefix)) {
  146:                 return false;
  147:             }
  148:         }
  149:         return true;
  150:     }
  151: 
  152:     public TableProperty buildProperty(short opCode) {
  153:         switch (opCode) {
  154:             case OperationType.OP_DYNAMIC_PARTITION:
  155:                 executeBuildDynamicProperty();
  156:                 break;
  157:             case OperationType.OP_MODIFY_REPLICATION_NUM:
  158:                 buildReplicaAllocation();
  159:                 break;
  160:             case OperationType.OP_MODIFY_TABLE_PROPERTIES:
  161:                 buildInMemory();
```

### 6. `fe/fe-core/src/main/java/org/apache/doris/catalog/OlapTable.java`
Lines 110-146: matched class symbol OlapTable
```text
  110: import java.util.Collection;
  111: import java.util.Collections;
  112: import java.util.Comparator;
  113: import java.util.HashMap;
  114: import java.util.List;
  115: import java.util.Map;
  116: import java.util.Map.Entry;
  117: import java.util.Objects;
  118: import java.util.Optional;
  119: import java.util.Set;
  120: import java.util.TreeMap;
  121: import java.util.concurrent.ConcurrentHashMap;
  122: import java.util.stream.Collectors;
  123: 
  124: /**
  125:  * Internal representation of tableFamilyGroup-related metadata. A OlaptableFamilyGroup contains several tableFamily.
  126:  * Note: when you add a new olap table property, you should modify TableProperty class
  127:  */
  128: public class OlapTable extends Table implements MTMVRelatedTableIf, GsonPostProcessable,
  129:         SupportBinarySearchFilteringPartitions {
  130:     private static final Logger LOG = LogManager.getLogger(OlapTable.class);
  131: 
  132:     @Override
  133:     public Map<Long, PartitionItem> getOriginPartitions(CatalogRelation scan) {
  134:         return getPartitionInfo().getIdToItem(false);
  135:     }
  136: 
  137:     @Override
  138:     public Object getPartitionMetaVersion(CatalogRelation scan) throws RpcException {
  139:         return getVisibleVersion();
  140:     }
  141: 
  142:     @Override
  143:     public long getPartitionMetaLoadTimeMillis(CatalogRelation scan) {
  144:         return getVisibleVersionTime();
  145:     }
  146: 
```
Lines 251-287: matched method symbol getOrCreatTableProperty
```text
  251: 
  252:         this.state = OlapTableState.NORMAL;
  253: 
  254:         this.keysType = keysType;
  255:         this.partitionInfo = partitionInfo;
  256: 
  257:         this.defaultDistributionInfo = defaultDistributionInfo;
  258: 
  259:         this.bfColumns = null;
  260:         this.bfFpp = 0;
  261: 
  262:         this.colocateGroup = null;
  263: 
  264:         this.indexes = indexes;
  265: 
  266:         this.tableProperty = null;
  267:     }
  268: 
  269:     private TableProperty getOrCreatTableProperty() {
  270:         if (tableProperty == null) {
  271:             tableProperty = new TableProperty(new HashMap<>());
  272:         }
  273:         return tableProperty;
  274:     }
  275: 
  276:     public BinlogConfig getBinlogConfig() {
  277:         return getOrCreatTableProperty().getBinlogConfig();
  278:     }
  279: 
  280:     public void setBinlogConfig(BinlogConfig binlogConfig) {
  281:         getOrCreatTableProperty().setBinlogConfig(binlogConfig);
  282:     }
  283: 
  284:     public void setIsBeingSynced(boolean isBeingSynced) {
  285:         getOrCreatTableProperty().modifyTableProperties(PropertyAnalyzer.PROPERTIES_IS_BEING_SYNCED,
  286:                 String.valueOf(isBeingSynced));
  287:     }
```

### 7. `fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java`
Lines 101-137: matched class symbol RestoreJob
```text
  101: import com.google.common.collect.Table.Cell;
  102: import com.google.gson.annotations.SerializedName;
  103: import org.apache.commons.collections4.CollectionUtils;
  104: import org.apache.logging.log4j.LogManager;
  105: import org.apache.logging.log4j.Logger;
  106: 
  107: import java.io.ByteArrayInputStream;
  108: import java.io.DataInput;
  109: import java.io.DataInputStream;
  110: import java.io.IOException;
  111: import java.util.HashMap;
  112: import java.util.List;
  113: import java.util.Map;
  114: import java.util.Set;
  115: import java.util.concurrent.TimeUnit;
  116: import java.util.stream.Collectors;
  117: import java.util.zip.GZIPInputStream;
  118: 
  119: public class RestoreJob extends AbstractJob implements GsonPostProcessable {
  120:     private static final String PROP_RESERVE_REPLICA = RestoreStmt.PROP_RESERVE_REPLICA;
  121:     private static final String PROP_RESERVE_DYNAMIC_PARTITION_ENABLE =
  122:             RestoreStmt.PROP_RESERVE_DYNAMIC_PARTITION_ENABLE;
  123:     private static final String PROP_IS_BEING_SYNCED = PropertyAnalyzer.PROPERTIES_IS_BEING_SYNCED;
  124:     private static final String PROP_CLEAN_TABLES = RestoreStmt.PROP_CLEAN_TABLES;
  125:     private static final String PROP_CLEAN_PARTITIONS = RestoreStmt.PROP_CLEAN_PARTITIONS;
  126:     private static final String PROP_ATOMIC_RESTORE = RestoreStmt.PROP_ATOMIC_RESTORE;
  127:     private static final String PROP_FORCE_REPLACE = RestoreStmt.PROP_FORCE_REPLACE;
  128:     private static final String ATOMIC_RESTORE_TABLE_PREFIX = "__doris_atomic_restore_prefix__";
  129: 
  130:     private static final Logger LOG = LogManager.getLogger(RestoreJob.class);
  131: 
  132:     // CHECKSTYLE OFF
  133:     public enum RestoreJobState {
  134:         PENDING, // Job is newly created. Check and prepare meta in catalog. Create replica if necessary.
  135:                  // Waiting for replica creation finished synchronously, then sending snapshot tasks.
  136:                  // then transfer to CREATING.
  137:         CREATING, // Creating replica on BE. Transfer to SNAPSHOTING after all replicas created.
```
Lines 264-300: matched method symbol getState
```text
  264:     }
  265: 
  266:     public RestoreJob(String label, String backupTs, long dbId, String dbName, BackupJobInfo jobInfo, boolean allowLoad,
  267:             ReplicaAllocation replicaAlloc, long timeoutMs, int metaVersion, boolean reserveReplica,
  268:             boolean reserveDynamicPartitionEnable, boolean isBeingSynced, boolean isCleanTables,
  269:             boolean isCleanPartitions, boolean isAtomicRestore, boolean isForceReplace, Env env, long repoId,
  270:             BackupMeta backupMeta) {
  271:         this(label, backupTs, dbId, dbName, jobInfo, allowLoad, replicaAlloc, timeoutMs, metaVersion, reserveReplica,
  272:                 reserveDynamicPartitionEnable, isBeingSynced, isCleanTables, isCleanPartitions, isAtomicRestore,
  273:                 isForceReplace, env,
  274:                 repoId);
  275:         this.backupMeta = backupMeta;
  276:     }
  277: 
  278:     public boolean isFromLocalSnapshot() {
  279:         return repoId == Repository.KEEP_ON_LOCAL_REPO_ID;
  280:     }
  281: 
  282:     public RestoreJobState getState() {
  283:         return state;
  284:     }
  285: 
  286:     public int getMetaVersion() {
  287:         return metaVersion;
  288:     }
  289: 
  290:     public boolean isBeingSynced() {
  291:         return isBeingSynced;
  292:     }
  293: 
  294:     public synchronized boolean finishTabletSnapshotTask(SnapshotTask task, TFinishTaskRequest request) {
  295:         if (checkTaskStatus(task, task.getJobId(), request)) {
  296:             return false;
  297:         }
  298: 
  299:         Preconditions.checkState(request.isSetSnapshotPath());
  300: 
```

### 8. `regression-test/suites/backup_restore/test_backup_restore_reserve_dynamic_partition_false.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_backup_restore_reserve_dynamic_partition_false", "backup_restore") {
   19:     String suiteName = "test_backup_restore_reserve_dynamic_partition_false"
   20:     String repoName = "${suiteName}_repo_" + UUID.randomUUID().toString().replace("-", "")
   21:     String dbName = "backup_restore_dynamic_partition_reserve_false_db"
   22:     String tableName = "dynamic_partition_reserve_false_table"
   23: 
   24:     def syncer = getSyncer()
   25:     syncer.createS3Repository(repoName)
   26: 
   27:     sql "CREATE DATABASE IF NOT EXISTS ${dbName}"
   28:     sql "DROP TABLE IF EXISTS ${dbName}.${tableName}"
   29:     sql """
   30:         CREATE TABLE ${dbName}.${tableName}  (
   31:             `id` LARGEINT NOT NULL,
   32:             `sdate` DATE
   33:         )
   34:         PARTITION BY RANGE(sdate)()
   35:         DISTRIBUTED BY HASH(`id`) BUCKETS 2
   36:         PROPERTIES
```
Lines 57-93: matched task/root-cause token
```text
   57:         (3,"2023-11-02"),
   58:         (4,"2023-11-02"),
   59:         (5,"2023-11-02"),
   60:         (1,"2024-11-01"),
   61:         (2,"2024-11-01"),
   62:         (3,"2024-11-01"),
   63:         (4,"2024-11-01"),
   64:         (5,"2024-11-01"),
   65:         (1,"2024-11-02"),
   66:         (2,"2024-11-02"),
   67:         (3,"2024-11-02"),
   68:         (4,"2024-11-02"),
   69:         (5,"2024-11-02")
   70:         """
   71: 
   72:     def result = sql "SELECT * FROM ${dbName}.${tableName}"
   73:     assertEquals(result.size(),20)
   74: 
   75:     String snapshotName = "test_backup_restore_dynamic_partition_reserve_true_snapshot"
   76:     sql """
   77:         BACKUP SNAPSHOT ${dbName}.${snapshotName}
   78:         TO `${repoName}`
   79:         ON (${tableName})
   80:     """    
   81: 
   82:     syncer.waitSnapshotFinish(dbName)
   83:     def snapshot = syncer.getSnapshotTimestamp(repoName, snapshotName)
   84:     assertTrue(snapshot != null)
   85: 
   86:     sql "DROP TABLE ${dbName}.${tableName} FORCE"
   87: 
   88:     sql """
   89:         RESTORE SNAPSHOT ${dbName}.${snapshotName}
   90:         FROM `${repoName}`
   91:         ON (`${tableName}`)
   92:         PROPERTIES
   93:         (
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
