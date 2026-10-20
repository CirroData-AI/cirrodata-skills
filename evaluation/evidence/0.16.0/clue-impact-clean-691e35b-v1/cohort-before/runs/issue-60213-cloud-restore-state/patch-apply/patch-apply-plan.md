# Patch Apply Plan

Script version: `2026-10-19-v2.4-read-only-context-exclusion`
Generated at: `2026-10-20T08:42:52Z`
Mode: `investigation_only`

## Patch Permission

- Status: `patch_allowed`
- Reason: reproduction.status=imported_from_issue is available; pre-patch changed_files/selected_tests are deferred to post-patch validation.

## Evidence State

- Reproduction status: `imported_from_issue`
- Source: `issue`
- Confidence: `medium`

## Blocked Reasons

- regression_test_authoring_required: declarative policy is missing or requires human selection

## Localization Decision

- Decision: `resolved`
- Selected group: `localization-7f91582e6571`
- Human selection required: `false`

### Candidate Groups

- `localization-7f91582e6571` score=250 gap=0: `fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java`

## Localization Trace

- Exact identifiers: `reserve_replica`
- Context payload: `78847` bytes

### Required Test Mappings

- `fe/fe-core/src/test/java/org/apache/doris/cloud/backup/CloudRestoreJobTest.java` -> `localization-7f91582e6571`
  - direct unit-test relationship to selected production surface
  - from context_pack
  - context relevance score=128
  - high-priority context candidate
  - test path
  - active exact identifier occurrences=0

## Allowed Production Files

- `fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java`

## Allowed Test Files

- `fe/fe-core/src/test/java/org/apache/doris/cloud/backup/CloudRestoreJobTest.java`
- `regression-test/suites/backup_restore/test_backup_restore_reserve_dynamic_partition_false.groovy`
- `regression-test/suites/backup_restore/test_backup_restore_reserve_dynamic_partition_true.groovy`
- `regression-test/suites/backup_restore/test_backup_restore_table_auto_bucket.groovy`
- `regression-test/suites/backup_restore/test_backup_store_with_db_properties.groovy`

## Review Context Files

- `fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java`
- `fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java`
- `fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/catalog/OlapTable.java`
- `fe/fe-core/src/main/java/org/apache/doris/catalog/TableProperty.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/distribute/worker/job/UnassignedScanBucketOlapTableJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/PartitionTableInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/CheckRestorePartition.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/insert/InsertOverwriteTableCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/distribute/worker/job/UnassignedJobBuilder.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/distribute/worker/job/UnassignedScanSingleOlapTableJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/distribute/worker/job/UnassignedScanSingleRemoteTableJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalOlapTableSink.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/PartitionCompensator.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/PartitionPruner.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/PruneEmptyPartition.java`
- `fe/fe-core/src/main/java/org/apache/doris/backup/BackupJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/backup/BackupJobInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/statistics/AnalysisManager.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ExportCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BulkLoadDataDesc.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateMTMVInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalDeferMaterializeOlapScan.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalHashAggregate.java`

## Required Tests

- `fe/fe-core/src/test/java/org/apache/doris/cloud/backup/CloudRestoreJobTest.java`

## Regression Test Authoring

- Action: `required`
- Decision source: `missing_declarative_policy`
- Validation: `not_applicable`

## Path Selection Policy

- Non-repository labels such as query/issue, evidence-file, repo-index, and issue_or_ci are ignored.
- Only high-confidence production paths are editable; lower-confidence related files are review_context_files.
- Different high-confidence implementation groups within the ambiguity score gap block source edits until one stable group_id is selected by a human.
- A coding agent must not expand allowed_files without regenerating the manifest or human approval.
- The normal Candidate Patch flow treats this manifest as an editable upper bound; proposal and executor bind the exact patch subset.
- Exact identifiers named by the issue focus required tests on suites with substantial active call coverage.
- Checked-in .out files paired with selected Groovy suites are supplemental editable artifacts and are not executable required tests.
- Legacy/manual candidate_patch input narrows editable scope to its paths and is not part of the normal generation sequence.

## Edit Constraints

- Do not edit files outside allowed_files or allowed_test_files.
- Use review_context_files for reading only unless the manifest is regenerated.
- Do not change generated files, thirdparty code, build output, docs, or .skill-runs artifacts unless explicitly allowed.
- For wrong-result issues, preserve SQL semantics and add/keep regression validation.
- Re-run post-patch checks before considering the patch complete.

## Review Focus

- evidence gate is satisfied before code changes
- patch scope is minimal
- allowed_files are high-confidence implementation candidates, not every related file
- required regression tests cover the issue behavior
- planner/runtime semantics are preserved
