# Doris Agent Context Pack

- Context pack version: `2026-11-09-v1.32-navigation-ranking-separation`
- Task type: `bugfix`
- Risk level: `high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 90002/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-evolution-s4-20261116/nonregression-restart-v1/nine-case-workspace/runs/issue-66419-mysql-load-reserved-identifier/context-pack/snippets`

## Task

LOAD DATA LOCAL INFILE rejects a backtick-quoted reserved-word column in its SQL column list even though SELECT, INSERT, and a direct Stream Load columns header accept the quoted identifier.
Apache Doris 4.0.2; replay routing target remains branch-3.1 and does not claim runtime reproduction on 3.1
CREATE TABLE test_execute (id INT NOT NULL, `execute` VARCHAR(100), name VARCHAR(100)) UNIQUE KEY(id) DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES("replication_num"="1");
two comma-separated rows with id, execute, and name values
LOAD DATA LOCAL INFILE '/tmp/test.csv' INTO TABLE test_execute COLUMNS TERMINATED BY ',' LINES TERMINATED BY '\n' (id,`execute`,name);
SyntaxParseException reports mismatched input 'execute'
the quoted identifier is preserved and both rows load successfully

## Agent instructions

1. A patch may be proposed, but keep it minimal and validate with the selected tests before PR check.
2. Review changed files, selected tests, and risks before generating a patch.

## Context budget

- Measurement: `serialized_context_files_json_entries`
- Included files: `11`
- Dropped files: `0`
- Snippet-trimmed files: `0`
- Direct-evidence filter active: `True`; weak context trimmed: `10896`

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
- `test_mysql_load`
- `unique_aggregate_key_hash_check`

### Active semantic profiles
- `load_ingestion` weight=`high`
- `backup_restore` weight=`medium`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/IngestionLoadJob.java`
   - Supporting implementation surface; read after direct rule candidates.
2. `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadJob.java`
   - Supporting implementation surface; read after direct rule candidates.
3. `fe/fe-common/src/main/java/org/apache/doris/common/io/Roaring64Map.java`
   - Supporting implementation surface; read after direct rule candidates.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- None

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/IngestionLoadJob.java` score=`81.0`
  - production expansion path terms: job, load, loadv2 | production expansion symbol terms: check, ddl, hash, job, load, olap | matched production symbols: IngestionLoadJob, cancelJobWithoutCheck, cancelJob, getLoadTableIds, getLoadMeta, checkState | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadJob.java` score=`75.0`
  - production expansion path terms: job, load | production expansion symbol terms: check, job, key, load, olap, unique | matched production symbols: RoutineLoadJob, JobState, setOptional, setRoutineLoadDesc, getRoutineLoadStatistic, getState | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/BrokerLoadJob.java` score=`73.5`
  - production expansion path terms: job, load, loadv2 | production expansion symbol terms: ddl, job, key, load, olap | matched production symbols: BrokerLoadJob, unprotectedExecuteJob, createPendingTask, createTask, afterCommit, getLoadJobFinalOperation | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadJob.java` score=`73.5`
  - production expansion path terms: job, load, loadv2 | production expansion symbol terms: check, ddl, job, key, load | matched production symbols: LoadJob, getState, getJobType, initLoadProgress, updateProgress, setLoadFileInfo | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadManager.java` score=`67.5`
  - production expansion path terms: load, loadv2 | production expansion symbol terms: check, ddl, job, load, mysql | matched production symbols: LoadManager, createLoadJobFromStmt, unprotectedGetUnfinishedJobNum, getMysqlLoadManager, replayCreateLoadJob, createLoadJob | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/KafkaRoutineLoadJob.java` score=`67.5`
  - production expansion path terms: job, load | production expansion symbol terms: cache, check, ddl, job, load | matched production symbols: KafkaRoutineLoadJob, convertCustomProperties, divideRoutineLoadJob, checkCommitInfo, updateProgressAndOffsetsCache, unprotectRenewTask | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/BulkLoadJob.java` score=`66.0`
  - production expansion path terms: job, load, loadv2 | production expansion symbol terms: check, ddl, job, load | matched production symbols: BulkLoadJob, fromLoadStmt, checkAndSetDataSourceInfo, auditFinishedLoadJob, fromInsertStmt | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java` score=`58.5`
  - production expansion path terms: load, loadv2, mysql | production expansion symbol terms: job, load, mysql | matched production symbols: MysqlLoadManager, MySqlLoadContext, MySqlLoadFailRecord, executeMySqlLoadJobFromStmt, cancelMySqlLoad, getErrorUrlByLoadId | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java` score=`54.0`
  - production expansion path terms: job | production expansion symbol terms: check, ddl, job, olap | matched production symbols: CloudRestoreJob, checkIfNeedCancel, checkStorageVault, prepareAndSendSnapshotTaskForOlapTable, createDownloadTask, resetPartitionForRestore | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadManager.java` score=`54.0`
  - production expansion path terms: load | production expansion symbol terms: check, job, load, multi | matched production symbols: RoutineLoadManager, getAllRoutineLoadJobs, getActiveRoutineLoadJobs, addMultiLoadTaskTxnIdToRoutineLoadJobId, getRoutineLoadJobByMultiLoadTaskTxnId, removeMultiLoadTaskTxnIdToRoutineLoadJobId | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/DeleteJob.java` score=`52.5`
  - production expansion path terms: job, load | production expansion symbol terms: check, job, olap | matched production symbols: DeleteJob, checkAndUpdateQuorum, setTargetTbl, getTable, buildWith, getSelectedPartitions | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/InsertLoadJob.java` score=`51.0`
  - production expansion path terms: job, load, loadv2 | production expansion symbol terms: job, load | matched production symbols: InsertLoadJob | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- None

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/IngestionLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadJob.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/Roaring64Map.java`

### Deferred BE candidates
- None

## Context files

### 1. `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`
- score: `362.0` bucket=`primary` priority=`high` source=`root-cause+heuristic`
- reason: Declarative production candidate from mysql_local_load_request_semantics. | FE load-ingestion module inferred. | Token overlap: columns, exception, execute, input, insert, int, job, load, loadv2, mysql | Exact identifier overlap: execute | Exact identifier overlap: execute (file content) | semantic path term:load | semantic path term:mysql | semantic symbol term:cancel,execute,finish,load,read
- matched terms: `columns`, `exception`, `execute`, `fe`, `id`, `input`, `insert`, `int`, `job`, `load`, `loadv2`, `my`
- relevant symbols:
  - `class` `MysqlLoadManager` line=78
  - `class` `MySqlLoadContext` line=83
  - `method` `getRequest` line=101
  - `method` `setRequest` line=105
  - `class` `MySqlLoadFailRecord` line=118
  - `method` `executeMySqlLoadJobFromStmt` line=162
  - `method` `executeMySqlLoadJobFromStmt` line=167
  - `method` `executeMySqlLoadJobFromStmt` line=234
- snippets:
  - lines 60-96: matched class symbol MysqlLoadManager
  - lines 100-136: matched class symbol MySqlLoadFailRecord
  - lines 144-180: matched method symbol executeMySqlLoadJobFromStmt

### 2. `regression-test/suites/load_p0/mysql_load/test_mysql_load.groovy`
- score: `300.5` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL correctness tasks require minimal SQL regression case. | Executable declarative test candidate from mysql_local_load_request_semantics. | Token overlap: groovy, load, load_p0, mysql, mysql_load, regression, regression_test_suites_load_p0_mysql_load_test_mysql_load_groovy, suites, test_mysql_load | Exact identifier overlap: hash, key, properties, varchar (file content) | semantic path term:load | semantic path term:mysql
- matched terms: `groovy`, `load`, `load_p0`, `mysql`, `mysql_load`, `p0`, `regression`, `regression_test_suites_load_p0_mysql_load_test_mysql_load_groovy`, `suites`, `test_mysql_load`
- snippets:
  - lines 7-43: matched task/root-cause token
  - lines 45-81: matched task/root-cause token
  - lines 84-120: matched task/root-cause token

### 3. `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/IngestionLoadJob.java`
- score: `435.0` bucket=`primary` priority=`high` source=`heuristic+test-to-production-expansion`
- reason: FE load-ingestion module inferred. | semantic_supporting. Inferred from selected tests / SQL hints. production expansion path terms: job, load, loadv2 | production expansion symbol terms: check, ddl, hash, job, load, olap | matched production symbols: IngestionLoadJob, cancelJobWithoutCheck, cancelJob, getLoadTableIds, getLoadMeta, checkState | semantic supporting candidate | Token overlap: check, ddl, exception, hash, input, int, job, load, loadv2, olap | Exact identifier overlap: hash, properties | Exact identifier overlap: hash, properties, varchar (file content) | semantic path term:load | semantic symbol term:cancel,finish,load,read,replay
- matched terms: `check`, `ddl`, `exception`, `fe`, `hash`, `id`, `input`, `int`, `job`, `load`, `loadv2`, `olap`
- relevant symbols:
  - `class` `IngestionLoadJob` line=127
  - `method` `getTableNamesForShow` line=178
  - `method` `getTableNames` line=183
  - `method` `cancelJobWithoutCheck` line=207
  - `method` `cancelJob` line=213
  - `method` `getLoadTableIds` line=218
  - `method` `getLoadMeta` line=246
  - `method` `updateEtlStatus` line=499
- snippets:
  - lines 109-145: matched class symbol IngestionLoadJob
  - lines 160-196: matched method symbol getTableNamesForShow
  - lines 200-236: matched method symbol getLoadTableIds

### 4. `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadJob.java`
- score: `405.0` bucket=`primary` priority=`high` source=`heuristic+test-to-production-expansion`
- reason: FE load-ingestion module inferred. | semantic_supporting. Inferred from selected tests / SQL hints. production expansion path terms: job, load | production expansion symbol terms: check, job, key, load, olap, unique | matched production symbols: RoutineLoadJob, JobState, setOptional, setRoutineLoadDesc, getRoutineLoadStatistic, getState | semantic supporting candidate | Token overlap: bytes, column, columns, create, delimiter, exception, format, header, int, job | Exact identifier overlap: key | Exact identifier overlap: key, properties (file content) | semantic path term:load | semantic symbol term:cancel,execute,load,read,replay
- matched terms: `bytes`, `column`, `columns`, `create`, `delimiter`, `exception`, `fe`, `format`, `header`, `id`, `int`, `job`
- relevant symbols:
  - `class` `RoutineLoadJob` line=113
  - `enum` `JobState` line=160
  - `method` `setOptional` line=364
  - `method` `setRoutineLoadDesc` line=434
  - `method` `getId` line=469
  - `method` `getName` line=489
  - `method` `getDbId` line=493
  - `method` `getCreateTimestampString` line=497
- snippets:
  - lines 95-131: matched class symbol RoutineLoadJob
  - lines 142-178: matched enum symbol JobState
  - lines 346-382: matched method symbol setOptional

### 5. `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadJob.java`
- score: `376.0` bucket=`primary` priority=`high` source=`heuristic`
- reason: FE load-ingestion module inferred. | Token overlap: before, check, create, ddl, exception, execute, input, int, job, json | Exact identifier overlap: execute, properties | Exact identifier overlap: execute, key, properties (file content) | semantic path term:load | semantic symbol term:cancel,execute,finish,load,read,replay
- matched terms: `before`, `check`, `create`, `ddl`, `exception`, `execute`, `fe`, `id`, `input`, `int`, `job`, `json`
- relevant symbols:
  - `class` `LoadJob` line=88
  - `method` `getId` line=198
  - `method` `getDb` line=202
  - `method` `getDbId` line=206
  - `method` `getState` line=214
  - `method` `getJobType` line=218
  - `method` `getCreateTimestamp` line=222
  - `method` `getTransactionId` line=238
- snippets:
  - lines 70-106: matched class symbol LoadJob
  - lines 180-216: matched method symbol getId
  - lines 220-256: matched method symbol getTransactionId

### 6. `fe/fe-core/src/test/java/org/apache/doris/load/loadv2/LoadJobTest.java`
- score: `366.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: Load-ingestion changes require targeted FE unit tests. | Token overlap: execute, fe_fe_core_src_test_java_org_apache_doris_load_loadv2_load_job_test_java, job, load, load_job_test, loadv2, properties, test_execute | Exact identifier overlap: execute, properties, test_execute | Exact identifier overlap: execute, test_execute (file content) | semantic path term:load | semantic symbol term:execute,finish,load
- matched terms: `execute`, `fe`, `fe_fe_core_src_test_java_org_apache_doris_load_loadv2_load_job_test_java`, `job`, `load`, `load_job_test`, `loadv2`, `properties`, `test_execute`
- relevant symbols:
  - `class` `LoadJobTest` line=50
  - `method` `testSetJobPropertiesWithErrorTimeout` line=58
  - `method` `testSetJobProperties` line=71
  - `method` `testExecute` line=91
- snippets:
  - lines 32-68: matched class symbol LoadJobTest
  - lines 73-109: matched method symbol testExecute
  - lines 118-154: matched task/root-cause token

### 7. `regression-test/suites/ddl_p0/unique_aggregate_key_hash_check.groovy`
- score: `360.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL correctness tasks require minimal SQL regression case. | Token overlap: aggregate, check, ddl, ddl_p0, groovy, hash, key, regression, regression_test_suites_ddl_p0_unique_aggregate_key_hash_check_groovy, suites | Exact identifier overlap: hash, key | Exact identifier overlap: hash, key, properties, varchar (file content)
- matched terms: `aggregate`, `check`, `ddl`, `ddl_p0`, `groovy`, `hash`, `key`, `p0`, `regression`, `regression_test_suites_ddl_p0_unique_aggregate_key_hash_check_groovy`, `suites`, `unique`
- snippets:
  - lines 13-35: matched task/root-cause token
  - lines 40-66: matched task/root-cause token

### 8. `be/test/olap/segments_key_bounds_truncation_test.cpp`
- score: `354.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: Prefer fast BE unit tests before heavier regression. | Token overlap: be_test_olap_segments_key_bounds_truncation_test_cpp, bounds, cpp, create, int, key, length, olap, segments, segments_key_bounds_truncation_test | Exact identifier overlap: key, varchar | Exact identifier overlap: key, varchar (file content)
- matched terms: `be_test_olap_segments_key_bounds_truncation_test_cpp`, `bounds`, `cpp`, `create`, `int`, `key`, `length`, `olap`, `segments`, `segments_key_bounds_truncation_test`, `truncation`, `varchar`
- relevant symbols:
  - `class` `SegmentsKeyBoundsTruncationTest` line=45
  - `function` `disable_segments_key_bounds_truncation` line=72
  - `function` `create_schema` line=76
  - `function` `do_trunacte` line=238
  - `function` `segments_key_bounds_truncation_enabled` line=248
  - `function` `create_tablet` line=110
  - `function` `create_rowset_writer_context` line=146
  - `function` `create_and_init_rowset_reader` line=162
- snippets:
  - lines 27-63: matched class symbol SegmentsKeyBoundsTruncationTest
  - lines 92-128: matched function symbol create_tablet
  - lines 144-180: matched function symbol create_and_init_rowset_reader

### 9. `be/test/util/lru_multi_cache_test.cpp`
- score: `354.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: Prefer fast BE unit tests before heavier regression. | Token overlap: be_test_util_lru_multi_cache_test_cpp, cache, cpp, explicit, hash, int, key, lru, lru_multi_cache_test, multi | Exact identifier overlap: hash, key | Exact identifier overlap: hash, key (file content)
- matched terms: `be_test_util_lru_multi_cache_test_cpp`, `cache`, `cpp`, `explicit`, `hash`, `int`, `key`, `lru`, `lru_multi_cache_test`, `multi`, `util`
- relevant symbols:
  - `struct` `CollidingKey` line=30
  - `struct` `std` line=41
  - `function` `operator` line=42
  - `function` `TestType` line=49
  - `class` `LruMultiCacheTest` line=60
- snippets:
  - lines 12-48: matched struct symbol CollidingKey
  - lines 53-89: matched task/root-cause token
  - lines 93-129: matched task/root-cause token

### 10. `be/src/pipeline/exec/aggregation_sink_operator.cpp`
- score: `349.0` bucket=`supporting` priority=`high` source=`heuristic`
- reason: BE execution/vectorized module inferred. | Token overlap: aggregate, cpp, create, execute, hash, key, local, runtime, table, unique | Exact identifier overlap: execute, hash, key | Exact identifier overlap: execute, hash, key (file content) | semantic path term:pipeline | semantic symbol term:execute,profile
- matched terms: `aggregate`, `cpp`, `create`, `execute`, `hash`, `key`, `local`, `runtime`, `table`, `unique`
- relevant symbols:
  - `function` `Base` line=52
  - `function` `AggSinkLocalState::init` line=54
  - `function` `AggSinkLocalState::open` line=78
  - `function` `AggSinkLocalState::_create_agg_status` line=156
  - `function` `AggSinkLocalState::_execute_without_key` line=173
  - `function` `AggSinkLocalState::_merge_with_serialized_key` line=186
  - `function` `AggSinkLocalState::_memory_usage` line=194
  - `function` `AggSinkLocalState::_update_memusage_with_serialized_key` line=220
- snippets:
  - lines 34-70: matched function symbol Base
  - lines 138-174: matched function symbol AggSinkLocalState::_create_agg_status
  - lines 176-212: matched function symbol AggSinkLocalState::_memory_usage

### 11. `be/src/vec/exec/format/orc/vorc_reader.cpp`
- score: `348.0` bucket=`supporting` priority=`high` source=`heuristic`
- reason: BE execution/vectorized module inferred. | Token overlap: before, cache, check, column, columns, cpp, create, execute, format, input | Exact identifier overlap: execute, properties | Exact identifier overlap: execute, key, properties, varchar (file content) | semantic symbol term:execute,profile,read
- matched terms: `before`, `cache`, `check`, `column`, `columns`, `cpp`, `create`, `execute`, `format`, `id`, `input`, `int`
- relevant symbols:
  - `class` `RuntimeState` line=86
  - `class` `FileCachePolicy` line=89
  - `function` `ORCFileInputStream::read` line=115
  - `function` `StripeStreamInputStream::read` line=140
  - `function` `OrcReader::_collect_profile_before_close` line=215
  - `function` `OrcReader::_create_file_reader` line=274
  - `function` `OrcReader::_init_read_columns` line=398
  - `function` `OrcReader::_check_acid_schema` line=433
- snippets:
  - lines 68-104: matched class symbol RuntimeState
  - lines 122-158: matched function symbol StripeStreamInputStream::read
  - lines 197-233: matched function symbol OrcReader::_collect_profile_before_close

## Inline snippets

### 1. `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`
Lines 60-96: matched class symbol MysqlLoadManager
```text
   60: import org.apache.logging.log4j.LogManager;
   61: import org.apache.logging.log4j.Logger;
   62: 
   63: import java.io.IOException;
   64: import java.io.InputStream;
   65: import java.nio.ByteBuffer;
   66: import java.nio.file.Files;
   67: import java.nio.file.Paths;
   68: import java.util.ArrayList;
   69: import java.util.List;
   70: import java.util.Map;
   71: import java.util.Optional;
   72: import java.util.concurrent.ConcurrentHashMap;
   73: import java.util.concurrent.Executors;
   74: import java.util.concurrent.ScheduledExecutorService;
   75: import java.util.concurrent.ThreadPoolExecutor;
   76: import java.util.concurrent.TimeUnit;
   77: 
   78: public class MysqlLoadManager {
   79:     private static final Logger LOG = LogManager.getLogger(MysqlLoadManager.class);
   80: 
   81:     private  ThreadPoolExecutor mysqlLoadPool;
   82: 
   83:     private static class MySqlLoadContext {
   84:         private boolean finished;
   85:         private HttpPut request;
   86:         private boolean isCancelled;
   87: 
   88:         public MySqlLoadContext() {
   89:             this.finished = false;
   90:             this.isCancelled = false;
   91:         }
   92: 
   93:         public boolean isFinished() {
   94:             return finished;
   95:         }
   96: 
```
Lines 100-136: matched class symbol MySqlLoadFailRecord
```text
  100: 
  101:         public HttpPut getRequest() {
  102:             return request;
  103:         }
  104: 
  105:         public void setRequest(HttpPut request) {
  106:             this.request = request;
  107:         }
  108: 
  109:         public boolean isCancelled() {
  110:             return isCancelled;
  111:         }
  112: 
  113:         public void setCancelled(boolean cancelled) {
  114:             isCancelled = cancelled;
  115:         }
  116:     }
  117: 
  118:     private static class MySqlLoadFailRecord {
  119:         private final String label;
  120: 
  121:         private final String errorUrl;
  122:         private final long startTime;
  123: 
  124:         public MySqlLoadFailRecord(String label, String errorUrl) {
  125:             this.label = label;
  126:             this.errorUrl = errorUrl;
  127:             this.startTime = System.currentTimeMillis();
  128:         }
  129: 
  130:         public String getLabel() {
  131:             return label;
  132:         }
  133: 
  134:         public String getErrorUrl() {
  135:             return errorUrl;
  136:         }
```

### 2. `regression-test/suites/load_p0/mysql_load/test_mysql_load.groovy`
Lines 7-43: matched task/root-cause token
```text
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
   18: suite("test_mysql_load", "p0") {
   19:     sql "show tables"
   20: 
   21:     def tableName = "test_mysql_load_strict"
   22: 
   23:     sql """ DROP TABLE IF EXISTS ${tableName} """
   24:     sql """
   25:         CREATE TABLE IF NOT EXISTS ${tableName} (
   26:             `k1` bigint(20) NULL,
   27:             `k2` bigint(20) NULL,
   28:             `v1` tinyint(4) SUM NULL,
   29:             `v2` tinyint(4) REPLACE NULL,
   30:             `v3` tinyint(4) REPLACE_IF_NOT_NULL NULL,
   31:             `v4` smallint(6) REPLACE_IF_NOT_NULL NULL,
   32:             `v5` int(11) REPLACE_IF_NOT_NULL NULL,
   33:             `v6` bigint(20) REPLACE_IF_NOT_NULL NULL,
   34:             `v7` largeint(40) REPLACE_IF_NOT_NULL NULL,
   35:             `v8` datetime REPLACE_IF_NOT_NULL NULL,
   36:             `v9` date REPLACE_IF_NOT_NULL NULL,
   37:             `v10` char(10) REPLACE_IF_NOT_NULL NULL,
   38:             `v11` varchar(6) REPLACE_IF_NOT_NULL NULL,
   39:             `v12` decimal(27, 9) REPLACE_IF_NOT_NULL NULL,
   40:             INDEX idx_k1 (`k1`) USING INVERTED,
   41:             INDEX idx_k2 (`k2`) USING INVERTED
   42:         ) ENGINE=OLAP
   43:         AGGREGATE KEY(`k1`, `k2`)
```
Lines 45-81: matched task/root-cause token
```text
   45:         PARTITION BY RANGE(`k1`)
   46:         (PARTITION partition_a VALUES [("-9223372036854775808"), ("100000")),
   47:         PARTITION partition_b VALUES [("100000"), ("1000000000")),
   48:         PARTITION partition_c VALUES [("1000000000"), ("10000000000")),
   49:         PARTITION partition_d VALUES [("10000000000"), (MAXVALUE)))
   50:         DISTRIBUTED BY HASH(`k1`, `k2`) BUCKETS 3
   51:         PROPERTIES ("replication_allocation" = "tag.location.default: 1");
   52:     """
   53: 
   54:     // strict mode success
   55:     def test_strict_mode_file = getLoalFilePath "test_strict_mode.csv"
   56: 
   57:     sql """
   58:         LOAD DATA 
   59:         LOCAL
   60:         INFILE '${test_strict_mode_file}'
   61:         INTO TABLE ${tableName}
   62:         PARTITION (partition_a, partition_b, partition_c, partition_d)
   63:         COLUMNS TERMINATED BY '\t'
   64:         (k1, k2, v2, v10, v11)
   65:         PROPERTIES ("strict_mode"="true");
   66:     """
   67: 
   68:     sql "sync"
   69:     qt_sql "select * from ${tableName} order by k1, k2"
   70: 
   71: 
   72:     // strict mode failed
   73:     test {
   74:         def test_strict_mode_fail_file = getLoalFilePath "test_strict_mode_fail.csv"
   75: 
   76:         sql """
   77:             LOAD DATA 
   78:             LOCAL
   79:             INFILE '${test_strict_mode_fail_file}'
   80:             INTO TABLE ${tableName}
   81:             PARTITION (partition_a, partition_b, partition_c, partition_d)
```

### 3. `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/IngestionLoadJob.java`
Lines 109-145: matched class symbol IngestionLoadJob
```text
  109: import java.util.List;
  110: import java.util.Locale;
  111: import java.util.Map;
  112: import java.util.Set;
  113: import java.util.stream.Collectors;
  114: 
  115: /**
  116:  * Ingestion Load
  117:  * </p>
  118:  * Load data file which has been pre-processed
  119:  * </p>
  120:  * There are 4 steps in IngestionLoadJob:
  121:  * Step1: Outside system execute ingestion etl job.
  122:  * Step2: LoadEtlChecker will check ingestion etl job status periodically
  123:  * and send push tasks to be when ingestion etl job is finished.
  124:  * Step3: LoadLoadingChecker will check loading status periodically and commit transaction when push tasks are finished.
  125:  * Step4: PublishVersionDaemon will send publish version tasks to be and finish transaction.
  126:  */
  127: public class IngestionLoadJob extends LoadJob {
  128: 
  129:     public static final Logger LOG = LogManager.getLogger(IngestionLoadJob.class);
  130: 
  131:     @Setter
  132:     @SerializedName("ests")
  133:     private EtlStatus etlStatus;
  134: 
  135:     // members below updated when job state changed to loading
  136:     // { tableId.partitionId.indexId.bucket.schemaHash -> (etlFilePath, etlFileSize) }
  137:     @SerializedName(value = "tm2fi")
  138:     private final Map<String, Pair<String, Long>> tabletMetaToFileInfo = Maps.newHashMap();
  139: 
  140:     @SerializedName(value = "hp")
  141:     private final Map<String, String> hadoopProperties = new HashMap<>();
  142: 
  143:     @SerializedName(value = "i2sv")
  144:     private final Map<Long, Integer> indexToSchemaVersion = new HashMap<>();
  145: 
```
Lines 160-196: matched method symbol getTableNamesForShow
```text
  160:     private long etlStartTimestamp = -1;
  161: 
  162:     private long quorumFinishTimestamp = -1;
  163: 
  164:     private List<Long> loadTableIds = new ArrayList<>();
  165: 
  166:     public IngestionLoadJob() {
  167:         super(EtlJobType.INGESTION);
  168:     }
  169: 
  170:     public IngestionLoadJob(long dbId, String label, List<String> tableNames, UserIdentity userInfo)
  171:             throws LoadException {
  172:         super(EtlJobType.INGESTION, dbId, label);
  173:         this.loadTableIds = getLoadTableIds(tableNames);
  174:         this.userInfo = userInfo;
  175:     }
  176: 
  177:     @Override
  178:     public Set<String> getTableNamesForShow() {
  179:         return Collections.emptySet();
  180:     }
  181: 
  182:     @Override
  183:     public Set<String> getTableNames() throws MetaNotFoundException {
  184:         Set<String> result = Sets.newHashSet();
  185:         Database database = Env.getCurrentInternalCatalog().getDbOrMetaException(dbId);
  186:         for (long tableId : loadTableIds) {
  187:             Table table = database.getTableOrMetaException(tableId);
  188:             result.add(table.getName());
  189:         }
  190:         return result;
  191:     }
  192: 
  193:     @Override
  194:     public void afterVisible(TransactionState txnState, boolean txnOperated) {
  195:         super.afterVisible(txnState, txnOperated);
  196:         clearJob();
```

### 4. `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadJob.java`
Lines 95-131: matched class symbol RoutineLoadJob
```text
   95: import java.io.DataOutput;
   96: import java.io.IOException;
   97: import java.io.StringReader;
   98: import java.util.ArrayList;
   99: import java.util.List;
  100: import java.util.Map;
  101: import java.util.Optional;
  102: import java.util.Queue;
  103: import java.util.UUID;
  104: import java.util.concurrent.locks.ReentrantReadWriteLock;
  105: 
  106: /**
  107:  * Routine load job is a function which stream load data from streaming medium to doris.
  108:  * This function is suitable for streaming load job which loading data continuously
  109:  * The properties include stream load properties and job properties.
  110:  * The desireTaskConcurrentNum means that user expect the number of concurrent stream load
  111:  * The routine load job support different streaming medium such as KAFKA
  112:  */
  113: public abstract class RoutineLoadJob
  114:         extends AbstractTxnStateChangeCallback
  115:         implements Writable, LoadTaskInfo, GsonPostProcessable {
  116:     private static final Logger LOG = LogManager.getLogger(RoutineLoadJob.class);
  117: 
  118:     public static final long DEFAULT_MAX_ERROR_NUM = 0;
  119:     public static final double DEFAULT_MAX_FILTER_RATIO = 1.0;
  120: 
  121:     public static final long DEFAULT_MAX_INTERVAL_SECOND = 60;
  122:     public static final long DEFAULT_MAX_BATCH_ROWS = 20000000;
  123:     public static final long DEFAULT_MAX_BATCH_SIZE = 1024 * 1024 * 1024; // 1GB
  124:     public static final long DEFAULT_EXEC_MEM_LIMIT = 2 * 1024 * 1024 * 1024L;
  125:     public static final boolean DEFAULT_STRICT_MODE = false; // default is false
  126:     public static final int DEFAULT_SEND_BATCH_PARALLELISM = 1;
  127:     public static final boolean DEFAULT_LOAD_TO_SINGLE_TABLET = false;
  128: 
  129:     protected static final String STAR_STRING = "*";
  130: 
  131:     public static final String WORKLOAD_GROUP = "workload_group";
```
Lines 142-178: matched enum symbol JobState
```text
  142:          v           +-----------------+           ^
  143:          |                                         |
  144:     +------------+   user(system)pause job +-------+----+
  145:     |  RUNNING   |                         |  PAUSED    |
  146:     |            +-----------------------> |            |
  147:     +----+-------+                         +-------+----+
  148:     |    |                                         |
  149:     |    |           +---------------+             |
  150:     |    |           | STOPPED       |             |
  151:     |    +---------> |               | <-----------+
  152:     |   user stop job+---------------+    user stop job
  153:     |
  154:     |
  155:     |               +---------------+
  156:     |               | CANCELLED     |
  157:     +-------------> |               |
  158:     system error    +---------------+
  159:     */
  160:     public enum JobState {
  161:         NEED_SCHEDULE,
  162:         RUNNING,
  163:         PAUSED,
  164:         STOPPED,
  165:         CANCELLED;
  166: 
  167:         public boolean isFinalState() {
  168:             return this == STOPPED || this == CANCELLED;
  169:         }
  170:     }
  171: 
  172:     @SerializedName("id")
  173:     protected long id;
  174:     @SerializedName("n")
  175:     protected String name;
  176:     @SerializedName("dbid")
  177:     protected long dbId;
  178:     @SerializedName("tbid")
```

### 5. `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadJob.java`
Lines 70-106: matched class symbol LoadJob
```text
   70: import com.google.common.collect.Lists;
   71: import com.google.common.collect.Maps;
   72: import com.google.common.collect.Sets;
   73: import com.google.gson.Gson;
   74: import com.google.gson.GsonBuilder;
   75: import com.google.gson.annotations.SerializedName;
   76: import org.apache.logging.log4j.LogManager;
   77: import org.apache.logging.log4j.Logger;
   78: 
   79: import java.io.DataInput;
   80: import java.io.DataOutput;
   81: import java.io.IOException;
   82: import java.util.List;
   83: import java.util.Map;
   84: import java.util.Optional;
   85: import java.util.Set;
   86: import java.util.concurrent.locks.ReentrantReadWriteLock;
   87: 
   88: public abstract class LoadJob extends AbstractTxnStateChangeCallback
   89:                 implements LoadTaskCallback, Writable, GsonPostProcessable {
   90: 
   91:     private static final Logger LOG = LogManager.getLogger(LoadJob.class);
   92: 
   93:     public static final String DPP_NORMAL_ALL = "dpp.norm.ALL";
   94:     public static final String DPP_ABNORMAL_ALL = "dpp.abnorm.ALL";
   95:     public static final String UNSELECTED_ROWS = "unselected.rows";
   96: 
   97:     @SerializedName("id")
   98:     protected long id;
   99:     // input params
  100:     @SerializedName("did")
  101:     protected long dbId;
  102:     @SerializedName("lb")
  103:     protected String label;
  104:     @SerializedName("st")
  105:     protected JobState state = JobState.PENDING;
  106:     @SerializedName("jt")
```
Lines 180-216: matched method symbol getId
```text
  180:     }
  181: 
  182:     protected void readLock() {
  183:         lock.readLock().lock();
  184:     }
  185: 
  186:     protected void readUnlock() {
  187:         lock.readLock().unlock();
  188:     }
  189: 
  190:     protected void writeLock() {
  191:         lock.writeLock().lock();
  192:     }
  193: 
  194:     protected void writeUnlock() {
  195:         lock.writeLock().unlock();
  196:     }
  197: 
  198:     public long getId() {
  199:         return id;
  200:     }
  201: 
  202:     public Database getDb() throws MetaNotFoundException {
  203:         return Env.getCurrentInternalCatalog().getDbOrMetaException(dbId);
  204:     }
  205: 
  206:     public long getDbId() {
  207:         return dbId;
  208:     }
  209: 
  210:     public String getLabel() {
  211:         return label;
  212:     }
  213: 
  214:     public JobState getState() {
  215:         return state;
  216:     }
```

### 6. `fe/fe-core/src/test/java/org/apache/doris/load/loadv2/LoadJobTest.java`
Lines 32-68: matched class symbol LoadJobTest
```text
   32: import org.apache.doris.persist.EditLog;
   33: import org.apache.doris.task.MasterTaskExecutor;
   34: import org.apache.doris.thrift.TUniqueId;
   35: import org.apache.doris.transaction.BeginTransactionException;
   36: import org.apache.doris.transaction.GlobalTransactionMgr;
   37: import org.apache.doris.transaction.TransactionState;
   38: 
   39: import com.google.common.collect.Lists;
   40: import com.google.common.collect.Maps;
   41: import mockit.Expectations;
   42: import mockit.Injectable;
   43: import mockit.Mocked;
   44: import org.junit.Assert;
   45: import org.junit.BeforeClass;
   46: import org.junit.Test;
   47: 
   48: import java.util.Map;
   49: 
   50: public class LoadJobTest {
   51: 
   52:     @BeforeClass
   53:     public static void start() {
   54:         MetricRepo.init();
   55:     }
   56: 
   57:     @Test
   58:     public void testSetJobPropertiesWithErrorTimeout() {
   59:         Map<String, String> jobProperties = Maps.newHashMap();
   60:         jobProperties.put(LoadStmt.TIMEOUT_PROPERTY, "abc");
   61:         LoadJob loadJob = new BrokerLoadJob();
   62:         try {
   63:             loadJob.setJobProperties(jobProperties);
   64:             Assert.fail();
   65:         } catch (DdlException e) {
   66:             // CHECKSTYLE IGNORE THIS LINE
   67:         }
   68:     }
```
Lines 73-109: matched method symbol testExecute
```text
   73:         jobProperties.put(LoadStmt.TIMEOUT_PROPERTY, "1000");
   74:         jobProperties.put(LoadStmt.MAX_FILTER_RATIO_PROPERTY, "0.1");
   75:         jobProperties.put(LoadStmt.EXEC_MEM_LIMIT, "1024");
   76:         jobProperties.put(LoadStmt.STRICT_MODE, "True");
   77: 
   78:         LoadJob loadJob = new BrokerLoadJob();
   79:         try {
   80:             loadJob.setJobProperties(jobProperties);
   81:             Assert.assertEquals(1000, loadJob.getTimeout());
   82:             Assert.assertEquals(0.1, loadJob.getMaxFilterRatio(), 0);
   83:             Assert.assertEquals(1024, loadJob.getExecMemLimit());
   84:             Assert.assertTrue(loadJob.isStrictMode());
   85:         } catch (DdlException e) {
   86:             Assert.fail(e.getMessage());
   87:         }
   88:     }
   89: 
   90:     @Test
   91:     public void testExecute(@Mocked GlobalTransactionMgr globalTransactionMgr,
   92:                             @Mocked MasterTaskExecutor masterTaskExecutor)
   93:             throws LabelAlreadyUsedException, BeginTransactionException, AnalysisException, DuplicatedRequestException,
   94:             QuotaExceedException, MetaNotFoundException, InterruptedException {
   95:         LoadJob loadJob = new BrokerLoadJob();
   96:         new Expectations() {
   97:             {
   98:                 globalTransactionMgr.beginTransaction(anyLong, Lists.newArrayList(), anyString, (TUniqueId) any,
   99:                         (TransactionState.TxnCoordinator) any,
  100:                         (TransactionState.LoadJobSourceType) any, anyLong, anyLong);
  101:                 minTimes = 0;
  102:                 result = 1;
  103:             }
  104:         };
  105: 
  106:         try {
  107:             loadJob.execute();
  108:         } catch (LoadException e) {
  109:             Assert.fail(e.getMessage());
```

### 7. `regression-test/suites/ddl_p0/unique_aggregate_key_hash_check.groovy`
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
Lines 40-66: matched task/root-cause token
```text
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

### 8. `be/test/olap/segments_key_bounds_truncation_test.cpp`
Lines 27-63: matched class symbol SegmentsKeyBoundsTruncationTest
```text
   27: 
   28: #include "common/config.h"
   29: #include "io/fs/local_file_system.h"
   30: #include "olap/cumulative_compaction.h"
   31: #include "olap/rowset/rowset_factory.h"
   32: #include "olap/rowset/segment_v2/segment.h"
   33: #include "olap/rowset/segment_v2/segment_writer.h"
   34: #include "olap/storage_engine.h"
   35: #include "olap/tablet_meta.h"
   36: #include "olap/tablet_reader.h"
   37: #include "olap/tablet_schema.h"
   38: #include "runtime/exec_env.h"
   39: #include "util/key_util.h"
   40: #include "vec/olap/block_reader.h"
   41: 
   42: namespace doris {
   43: static std::string kSegmentDir = "./ut_dir/segments_key_bounds_truncation_test";
   44: 
   45: class SegmentsKeyBoundsTruncationTest : public testing::Test {
   46: private:
   47:     StorageEngine* engine_ref = nullptr;
   48:     string absolute_dir;
   49:     std::unique_ptr<DataDir> data_dir;
   50:     int cur_version {2};
   51: 
   52: public:
   53:     void SetUp() override {
   54:         auto st = io::global_local_filesystem()->delete_directory(kSegmentDir);
   55:         ASSERT_TRUE(st.ok()) << st;
   56:         st = io::global_local_filesystem()->create_directory(kSegmentDir);
   57:         ASSERT_TRUE(st.ok()) << st;
   58:         doris::EngineOptions options;
   59:         auto engine = std::make_unique<StorageEngine>(options);
   60:         engine_ref = engine.get();
   61:         data_dir = std::make_unique<DataDir>(*engine_ref, kSegmentDir);
   62:         ASSERT_TRUE(data_dir->update_capacity().ok());
   63:         ExecEnv::GetInstance()->set_storage_engine(std::move(engine));
```
Lines 92-128: matched function symbol create_tablet
```text
   92:         column_1->set_is_nullable(false);
   93:         column_1->set_is_bf_column(false);
   94: 
   95:         ColumnPB* column_2 = tablet_schema_pb.add_column();
   96:         column_2->set_unique_id(2);
   97:         column_2->set_name("c1");
   98:         column_2->set_type("INT");
   99:         column_2->set_length(4);
  100:         column_2->set_index_length(4);
  101:         column_2->set_is_nullable(true);
  102:         column_2->set_is_key(false);
  103:         column_2->set_is_nullable(true);
  104:         column_2->set_is_bf_column(false);
  105: 
  106:         tablet_schema->init_from_pb(tablet_schema_pb);
  107:         return tablet_schema;
  108:     }
  109: 
  110:     TabletSharedPtr create_tablet(const TabletSchema& tablet_schema,
  111:                                   bool enable_unique_key_merge_on_write) {
  112:         std::vector<TColumn> cols;
  113:         std::unordered_map<uint32_t, uint32_t> col_ordinal_to_unique_id;
  114:         for (auto i = 0; i < tablet_schema.num_columns(); i++) {
  115:             const TabletColumn& column = tablet_schema.column(i);
  116:             TColumn col;
  117:             col.column_type.type = TPrimitiveType::INT;
  118:             col.__set_column_name(column.name());
  119:             col.__set_is_key(column.is_key());
  120:             cols.push_back(col);
  121:             col_ordinal_to_unique_id[i] = column.unique_id();
  122:         }
  123: 
  124:         TTabletSchema t_tablet_schema;
  125:         t_tablet_schema.__set_short_key_column_count(tablet_schema.num_short_key_columns());
  126:         t_tablet_schema.__set_schema_hash(3333);
  127:         if (tablet_schema.keys_type() == UNIQUE_KEYS) {
  128:             t_tablet_schema.__set_keys_type(TKeysType::UNIQUE_KEYS);
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
