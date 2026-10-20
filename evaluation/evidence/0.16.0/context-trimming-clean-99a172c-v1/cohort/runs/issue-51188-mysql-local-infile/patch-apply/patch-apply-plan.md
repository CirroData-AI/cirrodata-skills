# Patch Apply Plan

Script version: `2026-10-19-v2.4-read-only-context-exclusion`
Generated at: `2026-10-20T09:19:41Z`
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
- Selected group: `localization-0348e75d44d9`
- Human selection required: `false`

### Candidate Groups

- `localization-0348e75d44d9` score=120 gap=0: `fe/fe-common/src/main/java/org/apache/doris/common/io/ByteBufferNetworkInputStream.java`, `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`

## Localization Trace

- Exact identifiers: none
- Context payload: `83683` bytes

### Required Test Mappings

- `fe/fe-common/src/test/java/org/apache/doris/common/io/ByteBufferNetworkInputStreamTest.java` -> `localization-0348e75d44d9`
  - direct unit-test relationship to selected production surface
  - from context_pack
  - context relevance score=84
  - high-priority context candidate
  - test path

## Allowed Production Files

- `fe/fe-common/src/main/java/org/apache/doris/common/io/ByteBufferNetworkInputStream.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`

## Allowed Test Files

- `fe/fe-common/src/test/java/org/apache/doris/common/io/ByteBufferNetworkInputStreamTest.java`
- `fe/fe-core/src/test/java/org/apache/doris/load/loadv2/BrokerLoadJobTest.java`
- `fe/fe-core/src/test/java/org/apache/doris/load/routineload/RoutineLoadJobTest.java`
- `fe/fe-core/src/test/java/org/apache/doris/load/loadv2/LoadJobTest.java`
- `fe/fe-core/src/test/java/org/apache/doris/load/routineload/RoutineLoadSchedulerTest.java`

## Review Context Files

- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/KafkaRoutineLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadJob.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/DataInputBuffer.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/BrokerLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/BulkLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/IngestionLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadManager.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadScheduler.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadTaskInfo.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadTaskScheduler.java`

## Required Tests

- `fe/fe-common/src/test/java/org/apache/doris/common/io/ByteBufferNetworkInputStreamTest.java`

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
