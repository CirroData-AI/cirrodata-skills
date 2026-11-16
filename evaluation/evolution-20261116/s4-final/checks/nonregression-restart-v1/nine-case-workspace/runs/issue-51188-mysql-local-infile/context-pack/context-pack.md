# Doris Agent Context Pack

- Context pack version: `2026-11-09-v1.32-navigation-ranking-separation`
- Task type: `bugfix`
- Risk level: `medium_high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 83683/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-evolution-s4-20261116/nonregression-restart-v1/nine-case-workspace/runs/issue-51188-mysql-local-infile/context-pack/snippets`

## Task

LOAD DATA LOCAL INFILE to a missing partition can disconnect the current MySQL connection.
load a 126 MiB local file into missing partition p3 and issue the next command
connection disconnects probabilistically
stable missing-partition error and reusable connection

## Agent instructions

1. A patch may be proposed, but keep it minimal and validate with the selected tests before PR check.
2. Review changed files, selected tests, and risks before generating a patch.

## Context budget

- Measurement: `serialized_context_files_json_entries`
- Included files: `11`
- Dropped files: `0`
- Snippet-trimmed files: `0`
- Direct-evidence filter active: `False`; weak context trimmed: `0`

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

### Active semantic profiles
- `load_ingestion` weight=`high`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/load/routineload/KafkaRoutineLoadJob.java`
   - Supporting implementation surface; read after direct rule candidates.
2. `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadJob.java`
   - Supporting implementation surface; read after direct rule candidates.
3. `fe/fe-common/src/main/java/org/apache/doris/common/io/ByteBufferNetworkInputStream.java`
   - Supporting implementation surface; read after direct rule candidates.
4. `fe/fe-common/src/main/java/org/apache/doris/common/io/DataInputBuffer.java`
   - Supporting implementation surface; read after direct rule candidates.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- None

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/KafkaRoutineLoadJob.java` score=`94.5`
  - production expansion path terms: job, load, routine, routineload | production expansion symbol terms: broker, info, input, job, load, partition, routine | matched production symbols: KafkaRoutineLoadJob, getBrokerList, divideRoutineLoadJob, checkCommitInfo, unprotectRenewTask, fromCreateStmt | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadJob.java` score=`94.5`
  - production expansion path terms: job, load, routine, routineload | production expansion symbol terms: byte, info, job, load, partition, routine, stream | matched production symbols: RoutineLoadJob, JobState, setOptional, setRoutineLoadDesc, getRoutineLoadStatistic, getState | semantic supporting candidate
- `fe/fe-common/src/main/java/org/apache/doris/common/io/ByteBufferNetworkInputStream.java` score=`91.5`
  - production expansion path terms: buffer, byte, common, input, network, stream | production expansion symbol terms: buffer, byte, input, network, stream | matched production symbols: ByteBufferNetworkInputStream, fillByteBuffer, bytesCopy, getNextByteArrayStream, read | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java` score=`82.5`
  - production expansion path terms: load, loadv2 | production expansion symbol terms: buffer, byte, input, job, load, network, stream | matched production symbols: MysqlLoadManager, MySqlLoadContext, MySqlLoadFailRecord, executeMySqlLoadJobFromStmt, cancelMySqlLoad, getErrorUrlByLoadId | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/BulkLoadJob.java` score=`73.5`
  - production expansion path terms: job, load, loadv2 | production expansion symbol terms: broker, info, input, job, load | matched production symbols: BulkLoadJob, fromLoadStmt, checkAndSetDataSourceInfo, gatherAuthInfo, rebuildAuthorizationInfo, readFields | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/IngestionLoadJob.java` score=`73.5`
  - production expansion path terms: job, load, loadv2 | production expansion symbol terms: info, input, job, load, partition | matched production symbols: IngestionLoadJob, cancelJobWithoutCheck, cancelJob, getLoadTableIds, getLoadMeta, checkState | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadManager.java` score=`73.5`
  - production expansion path terms: load, routine, routineload | production expansion symbol terms: info, input, job, load, routine | matched production symbols: RoutineLoadManager, getAllRoutineLoadJobs, getActiveRoutineLoadJobs, addMultiLoadTaskTxnIdToRoutineLoadJobId, getRoutineLoadJobByMultiLoadTaskTxnId, removeMultiLoadTaskTxnIdToRoutineLoadJobId | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/BrokerLoadJob.java` score=`72.0`
  - production expansion path terms: broker, job, load, loadv2 | production expansion symbol terms: broker, info, job, load | matched production symbols: BrokerLoadJob, unprotectedExecuteJob, createPendingTask, onPendingTaskFinished, createTask, createLoadingTask | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadScheduler.java` score=`72.0`
  - production expansion path terms: load, routine, routineload, scheduler | production expansion symbol terms: job, load, routine, scheduler | matched production symbols: RoutineLoadScheduler, getNeedScheduleRoutineJobs | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadTaskInfo.java` score=`72.0`
  - production expansion path terms: info, load, routine, routineload | production expansion symbol terms: info, job, load, routine | matched production symbols: RoutineLoadTaskInfo, getJobId, createRoutineLoadTask, getTaskShowInfo | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadTaskScheduler.java` score=`72.0`
  - production expansion path terms: load, routine, routineload, scheduler | production expansion symbol terms: info, load, routine, scheduler | matched production symbols: RoutineLoadTaskScheduler, scheduleOneTask, handleSubmitTaskFailure, addTaskInQueue, addTasksInQueue, submitTask | semantic supporting candidate
- `fe/fe-common/src/main/java/org/apache/doris/common/io/DataInputBuffer.java` score=`66.0`
  - production expansion path terms: buffer, common, input | production expansion symbol terms: buffer, byte, input, stream | matched production symbols: DataInputBuffer, Buffer, reset, getData | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- None

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/KafkaRoutineLoadJob.java`
- `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadJob.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/ByteBufferNetworkInputStream.java`
- `fe/fe-common/src/main/java/org/apache/doris/common/io/DataInputBuffer.java`

### Deferred BE candidates
- None

## Context files

### 1. `fe/fe-common/src/main/java/org/apache/doris/common/io/ByteBufferNetworkInputStream.java`
- score: `140.5` bucket=`primary` priority=`high` source=`root-cause+test-to-production-expansion`
- reason: Declarative production candidate from mysql_local_infile_packet_lifecycle. | semantic_supporting. Inferred from selected tests / SQL hints. production expansion path terms: buffer, byte, common, input, network, stream | production expansion symbol terms: buffer, byte, input, network, stream | matched production symbols: ByteBufferNetworkInputStream, fillByteBuffer, bytesCopy, getNextByteArrayStream, read | semantic supporting candidate | Token overlap: buffer, byte, common, input, network, next, stream | semantic path term:network | semantic symbol term:finish,read
- matched terms: `buffer`, `byte`, `common`, `fe`, `input`, `io`, `network`, `next`, `stream`
- relevant symbols:
  - `class` `ByteBufferNetworkInputStream` line=27
  - `method` `fillByteBuffer` line=41
  - `method` `bytesCopy` line=49
  - `method` `getNextByteArrayStream` line=59
  - `method` `read` line=87
  - `method` `read` line=95
- snippets:
  - lines 9-45: matched class symbol ByteBufferNetworkInputStream
  - lines 69-105: matched method symbol read

### 2. `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`
- score: `138.0` bucket=`primary` priority=`high` source=`root-cause+heuristic`
- reason: Declarative production candidate from mysql_local_infile_packet_lifecycle. | FE load-ingestion module inferred. | Token overlap: buffer, byte, error, input, job, load, loadv2, mysql, network, sql | semantic path term:load | semantic path term:mysql | semantic symbol term:cancel,finish,load,read
- matched terms: `buffer`, `byte`, `error`, `fe`, `input`, `job`, `load`, `loadv2`, `my`, `mysql`, `network`, `sql`
- relevant symbols:
  - `class` `MysqlLoadManager` line=78
  - `class` `MySqlLoadContext` line=83
  - `class` `MySqlLoadFailRecord` line=118
  - `method` `getErrorUrl` line=134
  - `method` `executeMySqlLoadJobFromStmt` line=162
  - `method` `executeMySqlLoadJobFromStmt` line=167
  - `method` `executeMySqlLoadJobFromStmt` line=234
  - `method` `cancelMySqlLoad` line=239
- snippets:
  - lines 60-96: matched class symbol MysqlLoadManager
  - lines 100-136: matched class symbol MySqlLoadFailRecord
  - lines 144-180: matched method symbol executeMySqlLoadJobFromStmt

### 3. `fe/fe-common/src/test/java/org/apache/doris/common/io/ByteBufferNetworkInputStreamTest.java`
- score: `84.0` bucket=`tests` priority=`high` source=`rule-test-candidate`
- reason: Executable declarative test candidate from mysql_local_infile_packet_lifecycle. | Token overlap: buffer, byte, byte_buffer_network_input_stream_test, common, fe_fe_common_src_test_java_org_apache_doris_common_io_byte_buffer_network_input_stream_test_java, input, network, stream | semantic path term:network | semantic symbol term:read
- matched terms: `buffer`, `byte`, `byte_buffer_network_input_stream_test`, `common`, `fe`, `fe_fe_common_src_test_java_org_apache_doris_common_io_byte_buffer_network_input_stream_test_java`, `input`, `io`, `network`, `stream`
- relevant symbols:
  - `class` `ByteBufferNetworkInputStreamTest` line=28
  - `method` `testMultiByteBuffer` line=30
  - `method` `testMultiThreadByteBuffer` line=45
  - `method` `testMultiThreadByteBuffer2` line=85
- snippets:
  - lines 10-46: matched class symbol ByteBufferNetworkInputStreamTest
  - lines 67-103: matched method symbol testMultiThreadByteBuffer2

### 4. `fe/fe-core/src/main/java/org/apache/doris/load/routineload/RoutineLoadJob.java`
- score: `147.0` bucket=`primary` priority=`medium` source=`heuristic+test-to-production-expansion`
- reason: FE load-ingestion module inferred. | semantic_supporting. Inferred from selected tests / SQL hints. production expansion path terms: job, load, routine, routineload | production expansion symbol terms: byte, info, job, load, partition, routine, stream | matched production symbols: RoutineLoadJob, JobState, setOptional, setRoutineLoadDesc, getRoutineLoadStatistic, getState | semantic supporting candidate | Token overlap: byte, current, error, info, job, json, load, log, partition, routine | semantic path term:load | semantic symbol term:cancel,load,read
- matched terms: `byte`, `current`, `error`, `fe`, `info`, `job`, `json`, `load`, `log`, `partition`, `routine`, `routineload`
- relevant symbols:
  - `class` `RoutineLoadJob` line=113
  - `enum` `JobState` line=160
  - `method` `setOptional` line=364
  - `method` `setRoutineLoadDesc` line=434
  - `method` `getPauseReason` line=518
  - `method` `getRoutineLoadStatistic` line=522
  - `method` `getState` line=550
  - `method` `getJobStatistic` line=562
- snippets:
  - lines 95-131: matched class symbol RoutineLoadJob
  - lines 142-178: matched enum symbol JobState
  - lines 346-382: matched method symbol setOptional

### 5. `fe/fe-core/src/main/java/org/apache/doris/load/routineload/KafkaRoutineLoadJob.java`
- score: `143.0` bucket=`primary` priority=`medium` source=`heuristic+test-to-production-expansion`
- reason: FE load-ingestion module inferred. | semantic_supporting. Inferred from selected tests / SQL hints. production expansion path terms: job, load, routine, routineload | production expansion symbol terms: broker, info, input, job, load, partition, routine | matched production symbols: KafkaRoutineLoadJob, getBrokerList, divideRoutineLoadJob, checkCommitInfo, unprotectRenewTask, fromCreateStmt | semantic supporting candidate | Token overlap: broker, changed, check, current, info, input, job, json, load, log | semantic path term:load | semantic symbol term:load,read
- matched terms: `broker`, `changed`, `check`, `current`, `fe`, `info`, `input`, `job`, `json`, `load`, `log`, `partition`
- relevant symbols:
  - `class` `KafkaRoutineLoadJob` line=82
  - `method` `getBrokerList` line=143
  - `method` `divideRoutineLoadJob` line=225
  - `method` `calculateCurrentConcurrentTaskNum` line=289
  - `method` `checkCommitInfo` line=307
  - `method` `unprotectRenewTask` line=357
  - `method` `isKafkaPartitionsChanged` line=427
  - `method` `fromCreateStmt` line=497
- snippets:
  - lines 64-100: matched class symbol KafkaRoutineLoadJob
  - lines 125-161: matched method symbol getBrokerList
  - lines 207-243: matched method symbol divideRoutineLoadJob

### 6. `fe/fe-core/src/test/java/org/apache/doris/load/loadv2/BrokerLoadJobTest.java`
- score: `88.5` bucket=`tests` priority=`medium` source=`heuristic`
- reason: Load-ingestion changes require targeted FE unit tests. | Token overlap: broker, broker_load_job_test, check, error, fe_fe_core_src_test_java_org_apache_doris_load_loadv2_broker_load_job_test_java, info, job, load, loadv2 | semantic path term:load | semantic symbol term:cancel,finish,load
- matched terms: `broker`, `broker_load_job_test`, `check`, `error`, `fe`, `fe_fe_core_src_test_java_org_apache_doris_load_loadv2_broker_load_job_test_java`, `info`, `job`, `load`, `loadv2`
- relevant symbols:
  - `class` `BrokerLoadJobTest` line=61
  - `method` `testFromLoadStmt` line=69
  - `method` `testFromLoadStmt2` line=113
  - `method` `checkAndCreateSource` line=173
  - `method` `testGetTableNames` line=193
  - `method` `testExecuteJob` line=232
  - `method` `testPendingTaskOnFinishedWithJobCancelled` line=241
  - `method` `testPendingTaskOnFinishedWithDuplicated` line=251
- snippets:
  - lines 43-79: matched class symbol BrokerLoadJobTest
  - lines 95-131: matched method symbol testFromLoadStmt2
  - lines 155-191: matched method symbol checkAndCreateSource

### 7. `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadJob.java`
- score: `88.0` bucket=`primary` priority=`medium` source=`heuristic`
- reason: FE load-ingestion module inferred. | Token overlap: before, check, command, error, info, input, job, json, load, loadv2 | semantic path term:load | semantic symbol term:cancel,finish,load,read
- matched terms: `before`, `check`, `command`, `error`, `fe`, `info`, `input`, `job`, `json`, `load`, `loadv2`, `log`
- relevant symbols:
  - `class` `LoadJob` line=88
  - `method` `getState` line=214
  - `method` `getJobType` line=218
  - `method` `initLoadProgress` line=242
  - `method` `updateProgress` line=246
  - `method` `setLoadFileInfo` line=251
  - `method` `setJobProperties` line=285
  - `method` `getUserInfo` line=313
- snippets:
  - lines 70-106: matched class symbol LoadJob
  - lines 196-232: matched method symbol getState
  - lines 233-269: matched method symbol setLoadFileInfo

### 8. `fe/fe-core/src/test/java/org/apache/doris/load/routineload/RoutineLoadJobTest.java`
- score: `84.0` bucket=`tests` priority=`medium` source=`heuristic`
- reason: Load-ingestion changes require targeted FE unit tests. | Token overlap: broker, catalog, changed, error, fe_fe_core_src_test_java_org_apache_doris_load_routineload_routine_load_job_test_java, info, job, load, partition, routine | semantic path term:load | semantic symbol term:load
- matched terms: `broker`, `catalog`, `changed`, `error`, `fe`, `fe_fe_core_src_test_java_org_apache_doris_load_routineload_routine_load_job_test_java`, `info`, `job`, `load`, `partition`, `routine`, `routine_load_job_test`
- relevant symbols:
  - `class` `RoutineLoadJobTest` line=55
  - `method` `testGetShowInfo` line=184
  - `method` `testUpdateWhileDbDeleted` line=206
  - `method` `testUpdateWhileTableDeleted` line=230
  - `method` `testUpdateWhilePartitionChanged` line=252
  - `method` `getAllKafkaPartitions` line=274
  - `method` `getRealOffsets` line=282
  - `method` `testUpdateNumOfDataErrorRowMoreThanMax` line=300
- snippets:
  - lines 37-73: matched class symbol RoutineLoadJobTest
  - lines 166-202: matched method symbol testGetShowInfo
  - lines 212-248: matched method symbol testUpdateWhileTableDeleted

### 9. `fe/fe-core/src/test/java/org/apache/doris/load/loadv2/LoadJobTest.java`
- score: `79.5` bucket=`tests` priority=`medium` source=`heuristic`
- reason: Load-ingestion changes require targeted FE unit tests. | Token overlap: error, fe_fe_core_src_test_java_org_apache_doris_load_loadv2_load_job_test_java, job, load, load_job_test, loadv2, log | semantic path term:load | semantic symbol term:finish,load
- matched terms: `error`, `fe`, `fe_fe_core_src_test_java_org_apache_doris_load_loadv2_load_job_test_java`, `job`, `load`, `load_job_test`, `loadv2`, `log`
- relevant symbols:
  - `class` `LoadJobTest` line=50
  - `method` `testSetJobPropertiesWithErrorTimeout` line=58
  - `method` `testSetJobProperties` line=71
  - `method` `testProcessTimeout` line=142
- snippets:
  - lines 32-68: matched class symbol LoadJobTest
  - lines 124-160: matched method symbol testProcessTimeout

### 10. `fe/fe-core/src/test/java/org/apache/doris/load/routineload/RoutineLoadSchedulerTest.java`
- score: `78.0` bucket=`tests` priority=`medium` source=`heuristic`
- reason: Load-ingestion changes require targeted FE unit tests. | Token overlap: catalog, fe_fe_core_src_test_java_org_apache_doris_load_routineload_routine_load_scheduler_test_java, load, one, routine, routine_load_scheduler_test, routineload, scheduler | semantic path term:load | semantic symbol term:load
- matched terms: `catalog`, `fe`, `fe_fe_core_src_test_java_org_apache_doris_load_routineload_routine_load_scheduler_test_java`, `load`, `one`, `routine`, `routine_load_scheduler_test`, `routineload`, `scheduler`
- relevant symbols:
  - `class` `RoutineLoadSchedulerTest` line=49
  - `method` `testNormalRunOneCycle` line=57
  - `method` `functionTest` line=129
- snippets:
  - lines 31-67: matched class symbol RoutineLoadSchedulerTest
  - lines 111-147: matched method symbol functionTest
  - lines 70-106: matched task/root-cause token

### 11. `fe/fe-common/src/main/java/org/apache/doris/common/io/DataInputBuffer.java`
- score: `77.5` bucket=`supporting` priority=`medium` source=`test-to-production-expansion`
- reason: semantic_supporting. Inferred from selected tests / SQL hints. production expansion path terms: buffer, common, input | production expansion symbol terms: buffer, byte, input, stream | matched production symbols: DataInputBuffer, Buffer, reset, getData | semantic supporting candidate | Token overlap: buffer, byte, common, input, stream
- matched terms: `buffer`, `byte`, `common`, `fe`, `input`, `io`, `stream`
- relevant symbols:
  - `class` `DataInputBuffer` line=46
  - `class` `Buffer` line=47
  - `method` `reset` line=52
  - `method` `getData` line=59
  - `method` `reset` line=85
  - `method` `reset` line=90
  - `method` `getData` line=94
- snippets:
  - lines 28-64: matched class symbol DataInputBuffer
  - lines 67-103: matched method symbol reset

## Inline snippets

### 1. `fe/fe-common/src/main/java/org/apache/doris/common/io/ByteBufferNetworkInputStream.java`
Lines 9-45: matched class symbol ByteBufferNetworkInputStream
```text
    9: //   http://www.apache.org/licenses/LICENSE-2.0
   10: //
   11: // Unless required by applicable law or agreed to in writing,
   12: // software distributed under the License is distributed on an
   13: // "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: package org.apache.doris.common.io;
   19: 
   20: import java.io.ByteArrayInputStream;
   21: import java.io.IOException;
   22: import java.io.InputStream;
   23: import java.nio.ByteBuffer;
   24: import java.util.concurrent.ArrayBlockingQueue;
   25: import java.util.concurrent.TimeUnit;
   26: 
   27: public class ByteBufferNetworkInputStream extends InputStream {
   28:     private ArrayBlockingQueue<ByteArrayInputStream> queue;
   29:     private ByteArrayInputStream currentInputStream;
   30:     private volatile boolean finished = false;
   31:     private volatile boolean closed = false;
   32: 
   33:     public ByteBufferNetworkInputStream() {
   34:         this(32);
   35:     }
   36: 
   37:     public ByteBufferNetworkInputStream(int capacity) {
   38:         this.queue = new ArrayBlockingQueue<>(capacity);
   39:     }
   40: 
   41:     public void fillByteBuffer(ByteBuffer buffer) throws IOException, InterruptedException {
   42:         if (closed) {
   43:             throw new IOException("Stream is already closed.");
   44:         }
   45:         ByteArrayInputStream inputStream = new ByteArrayInputStream(bytesCopy(buffer));
```
Lines 69-105: matched method symbol read
```text
   69:                     throw new IOException("Failed to get next stream");
   70:                 }
   71:             }
   72:             return null;
   73:         }
   74:         return currentInputStream;
   75:     }
   76: 
   77:     @Override
   78:     public int read() throws IOException {
   79:         ByteArrayInputStream stream = getNextByteArrayStream();
   80:         if (stream == null) {
   81:             return -1;
   82:         }
   83: 
   84:         return stream.read();
   85:     }
   86: 
   87:     public int read(byte[] b, int off, int len) throws IOException {
   88:         ByteArrayInputStream stream = getNextByteArrayStream();
   89:         if (stream == null) {
   90:             return -1;
   91:         }
   92:         return stream.read(b, off, len);
   93:     }
   94: 
   95:     public int read(byte[] b) throws IOException {
   96:         return read(b, 0, b.length);
   97:     }
   98: 
   99:     public void close() throws IOException {
  100:         closed = true;
  101:         ByteArrayInputStream stream = getNextByteArrayStream();
  102:         if (stream == null) {
  103:             return;
  104:         }
  105:         stream.close();
```

### 2. `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`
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

### 3. `fe/fe-common/src/test/java/org/apache/doris/common/io/ByteBufferNetworkInputStreamTest.java`
Lines 10-46: matched class symbol ByteBufferNetworkInputStreamTest
```text
   10: //
   11: // Unless required by applicable law or agreed to in writing,
   12: // software distributed under the License is distributed on an
   13: // "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: package org.apache.doris.common.io;
   19: 
   20: import org.junit.Assert;
   21: import org.junit.Test;
   22: 
   23: import java.io.BufferedReader;
   24: import java.io.IOException;
   25: import java.io.InputStreamReader;
   26: import java.nio.ByteBuffer;
   27: 
   28: public class ByteBufferNetworkInputStreamTest {
   29:     @Test
   30:     public void testMultiByteBuffer() throws IOException, InterruptedException {
   31:         ByteBufferNetworkInputStream inputStream = new ByteBufferNetworkInputStream(2);
   32: 
   33:         inputStream.fillByteBuffer(ByteBuffer.wrap("1\t2\n".getBytes()));
   34:         inputStream.fillByteBuffer(ByteBuffer.wrap("2\t3\n".getBytes()));
   35:         inputStream.markFinished();
   36: 
   37:         BufferedReader bufferedReader = new BufferedReader(new InputStreamReader(inputStream));
   38:         Assert.assertEquals(bufferedReader.readLine(), "1\t2");
   39:         Assert.assertEquals(bufferedReader.readLine(), "2\t3");
   40:         Assert.assertNull(bufferedReader.readLine());
   41:         bufferedReader.close();
   42:     }
   43: 
   44:     @Test
   45:     public void testMultiThreadByteBuffer() throws IOException, InterruptedException {
   46:         int num = 5;
```
Lines 67-103: matched method symbol testMultiThreadByteBuffer2
```text
   67:                 while (line != null) {
   68:                     Assert.assertEquals(line, String.format("%d\t%d", count, count + 1));
   69:                     count++;
   70:                     line = bufferedReader.readLine();
   71:                 }
   72:                 Assert.assertEquals(count, num);
   73:             } catch (Exception e) {
   74:                 e.printStackTrace();
   75:             }
   76:         });
   77:         thread2.start();
   78:         thread2.join();
   79:         Assert.assertFalse(thread1.isAlive());
   80:         inputStream.close();
   81:     }
   82: 
   83: 
   84:     @Test
   85:     public void testMultiThreadByteBuffer2() throws IOException, InterruptedException {
   86:         int num = 5;
   87:         ByteBufferNetworkInputStream inputStream = new ByteBufferNetworkInputStream(2);
   88:         Thread thread1 = new Thread(() -> {
   89:             try {
   90:                 for (int i = 0; i < num; i++) {
   91:                     inputStream.fillByteBuffer(ByteBuffer.wrap(String.format("%d\t%d\n", i, i + 1).getBytes()));
   92:                 }
   93:                 inputStream.markFinished();
   94:             } catch (Exception e) {
   95:                 e.printStackTrace();
   96:             }
   97:         });
   98:         thread1.start();
   99: 
  100: 
  101:         Thread thread2 = new Thread(() -> {
  102:             try {
  103:                 BufferedReader bufferedReader = new BufferedReader(new InputStreamReader(inputStream));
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

### 5. `fe/fe-core/src/main/java/org/apache/doris/load/routineload/KafkaRoutineLoadJob.java`
Lines 64-100: matched class symbol KafkaRoutineLoadJob
```text
   64: import org.apache.logging.log4j.Logger;
   65: 
   66: import java.io.DataInput;
   67: import java.io.IOException;
   68: import java.util.ArrayList;
   69: import java.util.Collections;
   70: import java.util.HashMap;
   71: import java.util.HashSet;
   72: import java.util.List;
   73: import java.util.Map;
   74: import java.util.TimeZone;
   75: import java.util.UUID;
   76: 
   77: 
   78: /**
   79:  * KafkaRoutineLoadJob is a kind of RoutineLoadJob which fetch data from kafka.
   80:  * The progress which is super class property is seems like "{"partition1": offset1, "partition2": offset2}"
   81:  */
   82: public class KafkaRoutineLoadJob extends RoutineLoadJob {
   83:     private static final Logger LOG = LogManager.getLogger(KafkaRoutineLoadJob.class);
   84: 
   85:     public static final String KAFKA_FILE_CATALOG = "kafka";
   86:     public static final String PROP_GROUP_ID = "group.id";
   87: 
   88:     @SerializedName("bl")
   89:     private String brokerList;
   90:     @SerializedName("tp")
   91:     private String topic;
   92:     // optional, user want to load partitions.
   93:     @SerializedName("cskp")
   94:     private List<Integer> customKafkaPartitions = Lists.newArrayList();
   95:     // current kafka partitions is the actual partition which will be fetched
   96:     private List<Integer> currentKafkaPartitions = Lists.newArrayList();
   97:     // optional, user want to set default offset when new partition add or offset not set.
   98:     // kafkaDefaultOffSet has two formats, one is the time format, eg: "2021-10-10 11:00:00",
   99:     // the other is string value, including OFFSET_END and OFFSET_BEGINNING.
  100:     // We should check it by calling isOffsetForTimes() method before use it.
```
Lines 125-161: matched method symbol getBrokerList
```text
  125:         this.topic = topic;
  126:         this.progress = new KafkaProgress();
  127:     }
  128: 
  129:     public KafkaRoutineLoadJob(Long id, String name,
  130:                                long dbId, String brokerList, String topic,
  131:                                UserIdentity userIdentity, boolean isMultiTable) {
  132:         super(id, name, dbId, LoadDataSourceType.KAFKA, userIdentity);
  133:         this.brokerList = brokerList;
  134:         this.topic = topic;
  135:         this.progress = new KafkaProgress();
  136:         setMultiTable(isMultiTable);
  137:     }
  138: 
  139:     public String getTopic() {
  140:         return topic;
  141:     }
  142: 
  143:     public String getBrokerList() {
  144:         return brokerList;
  145:     }
  146: 
  147:     public Map<String, String> getConvertedCustomProperties() {
  148:         return convertedCustomProperties;
  149:     }
  150: 
  151:     private boolean isOffsetForTimes() {
  152:         long offset = TimeUtils.timeStringToLong(this.kafkaDefaultOffSet);
  153:         return offset != -1;
  154:     }
  155: 
  156:     private long convertedDefaultOffsetToTimestamp() {
  157:         TimeZone timeZone = TimeUtils.getOrSystemTimeZone(getTimezone());
  158:         return TimeUtils.timeStringToLong(this.kafkaDefaultOffSet, timeZone);
  159:     }
  160: 
  161:     private long convertedDefaultOffsetToLong() {
```

### 6. `fe/fe-core/src/test/java/org/apache/doris/load/loadv2/BrokerLoadJobTest.java`
Lines 43-79: matched class symbol BrokerLoadJobTest
```text
   43: import com.google.common.collect.Lists;
   44: import com.google.common.collect.Maps;
   45: import com.google.common.collect.Sets;
   46: import mockit.Expectations;
   47: import mockit.Injectable;
   48: import mockit.Mock;
   49: import mockit.MockUp;
   50: import mockit.Mocked;
   51: import org.junit.Assert;
   52: import org.junit.BeforeClass;
   53: import org.junit.Test;
   54: 
   55: import java.util.HashMap;
   56: import java.util.List;
   57: import java.util.Map;
   58: import java.util.Optional;
   59: import java.util.Set;
   60: 
   61: public class BrokerLoadJobTest {
   62: 
   63:     @BeforeClass
   64:     public static void start() {
   65:         MetricRepo.init();
   66:     }
   67: 
   68:     @Test
   69:     public void testFromLoadStmt(@Injectable LoadStmt loadStmt, @Injectable LabelName labelName,
   70:                                  @Injectable DataDescription dataDescription, @Mocked Env env, @Mocked InternalCatalog catalog,
   71:                                  @Injectable Database database) {
   72:         List<DataDescription> dataDescriptionList = Lists.newArrayList();
   73:         dataDescriptionList.add(dataDescription);
   74: 
   75:         String tableName = "table";
   76:         String databaseName = "database";
   77:         new Expectations() {
   78:             {
   79:                 loadStmt.getLabel();
```
Lines 95-131: matched method symbol testFromLoadStmt2
```text
   95:                 minTimes = 0;
   96:                 result = tableName;
   97:                 database.getTableNullable(tableName);
   98:                 minTimes = 0;
   99:                 result = null;
  100:             }
  101:         };
  102: 
  103:         try {
  104:             BulkLoadJob.fromLoadStmt(loadStmt);
  105:             Assert.fail();
  106:         } catch (DdlException e) {
  107:             System.out.println("could not find table named " + tableName);
  108:         }
  109: 
  110:     }
  111: 
  112:     @Test
  113:     public void testFromLoadStmt2(@Injectable LoadStmt loadStmt, @Injectable DataDescription dataDescription,
  114:                                   @Injectable LabelName labelName, @Injectable Database database, @Injectable OlapTable olapTable,
  115:                                   @Mocked Env env, @Mocked InternalCatalog catalog) {
  116: 
  117:         String label = "label";
  118:         long dbId = 1;
  119:         String tableName = "table";
  120:         String databaseName = "database";
  121:         List<DataDescription> dataDescriptionList = Lists.newArrayList();
  122:         dataDescriptionList.add(dataDescription);
  123:         BrokerDesc brokerDesc = new BrokerDesc("broker0", Maps.newHashMap());
  124:         Map<String, String> properties = new HashMap<>();
  125:         properties.put(LoadStmt.PRIORITY, "HIGH");
  126: 
  127:         new Expectations() {
  128:             {
  129:                 loadStmt.getLabel();
  130:                 minTimes = 0;
  131:                 result = labelName;
```

### 7. `fe/fe-core/src/main/java/org/apache/doris/load/loadv2/LoadJob.java`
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
Lines 196-232: matched method symbol getState
```text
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
  217: 
  218:     public EtlJobType getJobType() {
  219:         return jobType;
  220:     }
  221: 
  222:     public long getCreateTimestamp() {
  223:         return createTimestamp;
  224:     }
  225: 
  226:     protected long getDeadlineMs() {
  227:         return createTimestamp + getTimeout() * 1000;
  228:     }
  229: 
  230:     private boolean isTimeout() {
  231:         return System.currentTimeMillis() > getDeadlineMs();
  232:     }
```

### 8. `fe/fe-core/src/test/java/org/apache/doris/load/routineload/RoutineLoadJobTest.java`
Lines 37-73: matched class symbol RoutineLoadJobTest
```text
   37: 
   38: import com.google.common.base.Strings;
   39: import com.google.common.collect.Lists;
   40: import com.google.common.collect.Maps;
   41: import java_cup.runtime.Symbol;
   42: import mockit.Expectations;
   43: import mockit.Injectable;
   44: import mockit.Mock;
   45: import mockit.MockUp;
   46: import mockit.Mocked;
   47: import org.apache.kafka.common.PartitionInfo;
   48: import org.junit.Assert;
   49: import org.junit.Test;
   50: 
   51: import java.util.ArrayList;
   52: import java.util.List;
   53: import java.util.Map;
   54: 
   55: public class RoutineLoadJobTest {
   56: 
   57:     @Mocked
   58:     EditLog editLog;
   59:     @Mocked
   60:     SqlParser sqlParser;
   61:     @Mocked
   62:     CreateRoutineLoadStmt createRoutineLoadStmt;
   63:     @Mocked
   64:     Symbol symbol;
   65: 
   66:     @Test
   67:     public void testAfterAbortedReasonOffsetOutOfRange(@Mocked Env env,
   68:                                                        @Injectable TransactionState transactionState,
   69:                                                        @Injectable RoutineLoadTaskInfo routineLoadTaskInfo)
   70:             throws UserException {
   71: 
   72:         List<RoutineLoadTaskInfo> routineLoadTaskInfoList = Lists.newArrayList();
   73:         routineLoadTaskInfoList.add(routineLoadTaskInfo);
```
Lines 166-202: matched method symbol testGetShowInfo
```text
  166:         new MockUp<RoutineLoadJob>() {
  167:             @Mock
  168:             void writeUnlock() {
  169:             }
  170:         };
  171: 
  172:         RoutineLoadJob routineLoadJob = new KafkaRoutineLoadJob();
  173:         Deencapsulation.setField(routineLoadJob, "state", RoutineLoadJob.JobState.RUNNING);
  174:         Deencapsulation.setField(routineLoadJob, "routineLoadTaskInfoList", routineLoadTaskInfoList);
  175:         Deencapsulation.setField(routineLoadJob, "progress", progress);
  176:         try {
  177:             routineLoadJob.afterCommitted(transactionState, true);
  178:         } catch (TransactionException e) {
  179:             Assert.fail();
  180:         }
  181:     }
  182: 
  183:     @Test
  184:     public void testGetShowInfo(@Mocked KafkaProgress kafkaProgress, @Injectable UserIdentity userIdentity) {
  185:         new Expectations() {
  186:             {
  187:                 userIdentity.getQualifiedUser();
  188:                 minTimes = 0;
  189:                 result = "root";
  190:             }
  191:         };
  192:         RoutineLoadJob routineLoadJob = new KafkaRoutineLoadJob();
  193:         Deencapsulation.setField(routineLoadJob, "state", RoutineLoadJob.JobState.PAUSED);
  194:         ErrorReason errorReason = new ErrorReason(InternalErrorCode.INTERNAL_ERR,
  195:                 TransactionState.TxnStatusChangeReason.OFFSET_OUT_OF_RANGE.toString());
  196:         Deencapsulation.setField(routineLoadJob, "pauseReason", errorReason);
  197:         Deencapsulation.setField(routineLoadJob, "progress", kafkaProgress);
  198:         Deencapsulation.setField(routineLoadJob, "userIdentity", userIdentity);
  199: 
  200:         List<String> showInfo = routineLoadJob.getShowInfo();
  201:         Assert.assertEquals(true, showInfo.stream().filter(entity -> !Strings.isNullOrEmpty(entity))
  202:                 .anyMatch(entity -> entity.equals(errorReason.toString())));
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
