# Patch Apply Plan

Script version: `2026-10-19-v2.4-read-only-context-exclusion`
Generated at: `2026-10-20T08:47:45Z`
Mode: `patch_manifest`

## Patch Permission

- Status: `patch_allowed`
- Reason: reproduction.status=imported_from_issue is available; pre-patch changed_files/selected_tests are deferred to post-patch validation.

## Evidence State

- Reproduction status: `imported_from_issue`
- Source: `issue`
- Confidence: `medium`

## Localization Decision

- Decision: `resolved`
- Selected group: `localization-76b485461ea4`
- Human selection required: `false`

### Candidate Groups

- `localization-76b485461ea4` score=250 gap=0: `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`

## Localization Trace

- Exact identifiers: `test_execute`, `execute`, `replication_num`, `syntax_parse_exception`, `varchar`, `key`, `hash`, `properties`
- Context payload: `84755` bytes

### Required Test Mappings

- `regression-test/suites/load_p0/mysql_load/test_mysql_load.groovy` -> `localization-76b485461ea4`
  - issue-level regression contract
  - active issue identifier occurrences=14
  - from context_pack
  - context relevance score=300.5
  - high-priority context candidate
  - exact identifier context match
  - test path

## Allowed Production Files

- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`

## Allowed Test Files

- `regression-test/suites/load_p0/mysql_load/test_mysql_load.groovy`
- `fe/fe-core/src/test/java/org/apache/doris/load/loadv2/LoadJobTest.java`
- `be/test/olap/segments_key_bounds_truncation_test.cpp`
- `regression-test/data/load_p0/mysql_load/test_mysql_load.out`

## Review Context Files

- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/IngestionLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/BrokerLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/BulkLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManager.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/KafkaRoutineLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadManager.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/DeleteJob.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/Roaring64Map.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/InsertLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/datasource/property/fileformat/CsvFileFormatProperties.java`

## Required Tests

- `regression-test/suites/load_p0/mysql_load/test_mysql_load.groovy`

## Regression Test Authoring

- Action: `modify_existing`
- Decision source: `declarative_rule`
- Validation: `same_test_fail_before_pass_after`
- Test file: `regression-test/suites/load_p0/mysql_load/test_mysql_load.groovy`
- Expected output: `regression-test/data/load_p0/mysql_load/test_mysql_load.out`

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
