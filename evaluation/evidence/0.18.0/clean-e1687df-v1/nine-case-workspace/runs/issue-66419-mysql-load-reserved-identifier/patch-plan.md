# Doris Patch Plan

- Planner version: `2026-10-27-v1.26-reviewed-semantic-families`
- Task type: `bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Changed files: 0

## Task

Query: LOAD DATA LOCAL INFILE rejects a backtick-quoted reserved-word column in its SQL column list even though SELECT, INSERT, and a direct Stream Load columns header accept the quoted identifier.
Apache Doris 4.0.2; replay routing target remains branch-3.1 and does not claim runtime reproduction on 3.1
CREATE TABLE test_execute (id INT NOT NULL, `execute` VARCHAR(100), name VARCHAR(100)) UNIQUE KEY(id) DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES("replication_num"="1");
two comma-separated rows with id, execute, and name values
LOAD DATA LOCAL INFILE '/tmp/test.csv' INTO TABLE test_execute COLUMNS TERMINATED BY ',' LINES TERMINATED BY '\n' (id,`execute`,name);
SyntaxParseException reports mismatched input 'execute'
the quoted identifier is preserved and both rows load successfully

Classification reasons:
- explicit task_type=bugfix
- default classification

Inferred modules: `SQLAnalysis`, `SQLCorrectness`, `BEExecution`, `Load`, `FE`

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

- **mysql_local_load_request_semantics** layer=`FE MySQL Load Protocol` confidence=`medium`
  - Reason: MYSQL/LOCAL LOAD content, delimiter, quoting, escaping, or length differences require checking how FE translates statement defaults and explicit file-format properties into Stream Load request headers.
  - Required next evidence: minimal input preserving the changed bytes; generated Stream Load headers; loaded value length and content comparison

## Context to read

### Primary
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java` priority=`high` source=`root-cause`
  - Declarative production candidate from mysql_local_load_request_semantics.
- `fe/fe-core/src/main/java/org/apache/doris/load/` priority=`medium` source=`heuristic`
  - FE load-ingestion module inferred.

### Supporting
- `be/src/` priority=`medium` source=`heuristic`
  - BE execution/vectorized module inferred.
- `be/src/http/action/stream_load.cpp` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from mysql_local_load_request_semantics.
- `fe/fe-core/src/main/java/org/apache/doris/datasource/property/fileformat/CsvFileFormatProperties.java` priority=`medium` source=`rule-review-context`
  - Read-only declarative review context from mysql_local_load_request_semantics.

### Tests
- `regression-test/suites/` priority=`high` source=`heuristic`
  - SQL correctness tasks require minimal SQL regression case.
- `regression-test/suites/load_p0/mysql_load/test_mysql_load.groovy` priority=`high` source=`rule-test-candidate`
  - Executable declarative test candidate from mysql_local_load_request_semantics.
- `be/test/` priority=`medium` source=`heuristic`
  - Prefer fast BE unit tests before heavier regression.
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
