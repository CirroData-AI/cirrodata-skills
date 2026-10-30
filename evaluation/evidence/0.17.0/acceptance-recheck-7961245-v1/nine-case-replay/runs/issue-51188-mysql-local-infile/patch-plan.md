# Doris Patch Plan

- Planner version: `2026-10-27-v1.26-reviewed-semantic-families`
- Task type: `bugfix`
- Risk level: `medium_high`
- Patch permission: **patch_allowed**
- Changed files: 0

## Task

Query: LOAD DATA LOCAL INFILE to a missing partition can disconnect the current MySQL connection.
load a 126 MiB local file into missing partition p3 and issue the next command
connection disconnects probabilistically
stable missing-partition error and reusable connection

Classification reasons:
- explicit task_type=bugfix
- bugfix keywords detected

Inferred modules: `Load`, `Catalog`, `FE`

## Evidence

### Available

- `task_description` status=`available` source=`query/issue`
  - Task description or issue text is available.
- `evidence_file` status=`available` source=`evidence-file`
  - Structured evidence file is available.
- `reproduction_status` status=`available` source=`evidence-file`
  - reproduction.status=imported_from_issue

### Missing / weak evidence

- `changed_files` status=`missing`
  - No changed files were provided. Planning will be conservative.
- `route_or_pr_check` status=`missing`
  - No route/pr-check JSON was provided.
- `selected_tests` status=`missing`
  - No dynamic selected-tests plan was provided.
- `test_execution` status=`missing`
  - No test-execution-report.json was provided.

## Candidate root causes

- **mysql_local_infile_packet_lifecycle** layer=`FE MySQL Load Protocol` confidence=`medium`
  - Reason: LOCAL INFILE failures require packet ownership, producer completion, and error-path draining checks.
  - Required next evidence: FE log around failure and next command; deterministic one-reader unit test; large-file connection reuse

## Context to read

### Primary
- `fe/fe-common/src/main/java/org/apache/doris/common/io/ByteBufferNetworkInputStream.java` priority=`high` source=`root-cause`
  - Declarative production candidate from mysql_local_infile_packet_lifecycle.
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java` priority=`high` source=`root-cause`
  - Declarative production candidate from mysql_local_infile_packet_lifecycle.
- `fe/fe-core/src/main/java/org/apache/doris/load/` priority=`medium` source=`heuristic`
  - FE load-ingestion module inferred.

### Supporting
- `fe/fe-core/src/main/java/org/apache/doris/mysql/` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from mysql_local_infile_packet_lifecycle.

### Tests
- `fe/fe-common/src/test/java/org/apache/doris/common/io/ByteBufferNetworkInputStreamTest.java` priority=`high` source=`rule-test-candidate`
  - Executable declarative test candidate from mysql_local_infile_packet_lifecycle.
- `fe/fe-core/src/test/java/org/apache/doris/load/` priority=`medium` source=`heuristic`
  - Load-ingestion changes require targeted FE unit tests.

## Recommended actions

1. Review changed files, selected tests, and risks before generating a patch.

## Validation plan

### Fast
- None

### Medium
- None

### Heavy
- None

## Patch permission

- Status: **patch_allowed**
- Reason: reproduction.status=imported_from_issue is available; pre-patch changed_files/selected_tests are deferred to post-patch validation.

## Warnings

- No selected-tests JSON was available; run select_tests.py before patch planning.
- No test-execution-report JSON was available; run selected tests before patching when possible.
