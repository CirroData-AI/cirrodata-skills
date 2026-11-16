# Doris Agent Context Pack

- Context pack version: `2026-11-09-v1.32-navigation-ranking-separation`
- Task type: `bugfix`
- Risk level: `medium_high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 75128/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-evolution-s4-20261116/nonregression-restart-v1/nine-case-workspace/runs/issue-51008-distribution-column-length/context-pack/snippets`

## Task

ALTER TABLE MODIFY COLUMN changes the length of a DISTRIBUTED BY HASH column without rejection.
ALTER TABLE fastap_testbaseline_dynamic_partition_table_65 MODIFY COLUMN col_varchar VARCHAR(200);
modifying the distribution column succeeds
FE rejects modification of a distribution column while allowing a non-distribution control

## Agent instructions

1. A patch may be proposed, but keep it minimal and validate with the selected tests before PR check.
2. Review changed files, selected tests, and risks before generating a patch.

## Context budget

- Measurement: `serialized_context_files_json_entries`
- Included files: `11`
- Dropped files: `0`
- Snippet-trimmed files: `0`
- Direct-evidence filter active: `True`; weak context trimmed: `15246`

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
- `test_alter_table_modify_column`
- `test_schema_change_varchar_to_datev2`
- `test_varchar_sc_in_complex`
- `test_varchar_schema_change`
- `test_alter_table_column`
- `test_alter_table_column_nullable`

### Active semantic profiles
- `scalar_function_semantics` weight=`medium`
- `schema_change_ddl` weight=`high`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java`
   - Supporting implementation surface; read after direct rule candidates.
2. `fe/fe-core/src/main/java/org/apache/doris/alter/Alter.java`
   - Supporting implementation surface; read after direct rule candidates.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- None

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java` score=`94.5`
  - production expansion path terms: alter, change, handler, schema | production expansion symbol terms: alter, change, column, handler, modify, schema, table | matched production symbols: SchemaChangeHandler, processAddColumn, processAddColumns, processDropColumn, processModifyColumn, processReorderColumn | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/alter/Alter.java` score=`76.5`
  - production expansion path terms: alter | production expansion symbol terms: alter, change, column, handler, modify, schema, table | matched production symbols: Alter, processAlterOlapTable, setExternalTableAutoAnalyzePolicy, processAlterTableForExternalTable, needChangeMTMVState, processModifyTableComment | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeJobV2.java` score=`73.5`
  - production expansion path terms: alter, change, schema | production expansion symbol terms: alter, change, column, schema, table | matched production symbols: SchemaChangeJobV2, addIndexSchema, setBloomFilterInfo, setStoreRowColumnInfo, setAlterIndexInfo, isShadowIndexOfBase | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/catalog/InternalSchemaInitializer.java` score=`69.0`
  - production expansion path terms: schema | production expansion symbol terms: alter, change, column, modify, schema, table | matched production symbols: InternalSchemaInitializer, modifyColumnStatsTblSchema, findStatsTable, doSchemaChange, getModifyColumnClauses, modifyTblReplicaCount | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/alter/MaterializedViewHandler.java` score=`67.5`
  - production expansion path terms: alter, handler | production expansion symbol terms: alter, change, column, handler, table | matched production symbols: MaterializedViewHandler, addAlterJobV2, batchAddAlterJobV2, addAlterJobV2ToTableNotFinalStateJobMap, removeAlterJobV2FromTableNotFinalStateJobMap, processCreateMaterializedView | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/alter/CloudSchemaChangeJobV2.java` score=`66.0`
  - production expansion path terms: alter, change, schema | production expansion symbol terms: alter, change, schema, table | matched production symbols: CloudSchemaChangeJobV2, buildCloudSchemaChangeJobV2, commitShadowIndex, createShadowIndexReplica, createShadowIndexReplicaForPartition, ensureCloudClusterExist | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/alter/AlterOperations.java` score=`61.5`
  - production expansion path terms: alter | production expansion symbol terms: alter, change, modify, schema, table | matched production symbols: AlterOperations, getCurrentOps, checkConflict, checkMTMVAllow, checkTableStoragePolicy, getTableStoragePolicy | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/catalog/ColocateTableIndex.java` score=`61.5`
  - production expansion path terms: table | production expansion symbol terms: alter, change, modify, schema, table | matched production symbols: ColocateTableIndex, addTableToGroup, removeTable, isColocateTableNoLock, isColocateTable, getGroupNoLock | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/catalog/TableIf.java` score=`61.5`
  - production expansion path terms: table | production expansion symbol terms: alter, column, schema, sys, table | matched production symbols: TableIf, writeLockOrAlterCancelException, getSchemaAllIndexes, getBaseSchemaOrEmpty, removeTableIdentifierFromPrimaryTable, getConstraintRelatedTables | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/catalog/TableProperty.java` score=`61.5`
  - production expansion path terms: table | production expansion symbol terms: change, column, modify, schema, table | matched production symbols: TableProperty, buildProperty, resetPropertiesForRestore, buildDynamicProperty, executeBuildDynamicProperty, buildInMemory | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/alter/AlterLightSchChangeHelper.java` score=`60.0`
  - production expansion path terms: alter, change | production expansion symbol terms: alter, change, schema, table | matched production symbols: AlterLightSchChangeHelper, enableLightSchemaChange, callForColumnsInfo, compactToAlterLscInfo, updateTableMeta | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/alter/AlterJobV2Factory.java` score=`54.0`
  - production expansion path terms: alter | production expansion symbol terms: alter, change, schema, table | matched production symbols: AlterJobV2Factory, createSchemaChangeJobV2, createRollupJobV2 | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/vec/functions/array/function_array_utils.cpp` score=`-70.0`
  - production expansion symbol terms: column, nullable | matched production symbols: extract_column_array_info, create_mutable_data, assemble_column_array | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/array/function_arrays_overlap.h` score=`-70.0`
  - production expansion symbol terms: column, nullable | matched production symbols: ColumnStr, insert_array, constexpr, find_any, OverlapSetImpl, _execute_nullable | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/function.cpp` score=`-70.0`
  - production expansion symbol terms: column, nullable | matched production symbols: have_null_column, std::ranges::any_of | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/function_always_not_nullable.h` score=`-71.5`
  - production expansion path terms: nullable | production expansion symbol terms: nullable | matched production symbols: FunctionAlwaysNotNullable, create, constexpr | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/function_bitmap.cpp` score=`-70.0`
  - production expansion symbol terms: column, nullable | matched production symbols: vector, execute, constexpr | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/function_case.h` score=`-70.0`
  - production expansion symbol terms: column, nullable | matched production symbols: CaseWhenColumnHolder, cast_to_nullable | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/function_decode_varchar.cpp` score=`-71.5`
  - production expansion path terms: varchar | production expansion symbol terms: varchar | matched production symbols: FunctionDecodeAsVarchar, create, register_function_decode_as_varchar | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/function_encode_varchar.cpp` score=`-71.5`
  - production expansion path terms: varchar | production expansion symbol terms: varchar | matched production symbols: FunctionEncodeVarchar, create, register_function_encode_varchar | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/function_fake.cpp` score=`-70.0`
  - production expansion symbol terms: nullable, table | matched production symbols: constexpr, get_error_msg, register_table_function_expand_outer | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/function_json.cpp` score=`-70.0`
  - production expansion symbol terms: modify, nullable | matched production symbols: FunctionJsonAlwaysNotNullable, FunctionJsonNullable, create, JsonModifyType, FunctionJsonModifyImpl | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/function_math_unary_alway_nullable.h` score=`-71.5`
  - production expansion path terms: nullable | production expansion symbol terms: nullable | matched production symbols: FunctionMathUnaryAlwayNullable, create, UnaryFunctionPlainAlwayNullable | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/function_variant_element.cpp` score=`-70.0`
  - production expansion symbol terms: column, nullable | matched production symbols: wrap_variant_nullable, _write_data_to_column | BE runtime/engine candidate lacks runtime/profile/crash evidence

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java`
- `fe/fe-core/src/main/java/org/apache/doris/alter/Alter.java`

### Deferred BE candidates
- None

## Context files

### 1. `regression-test/suites/schema_change_p0/test_alter_table_modify_column.groovy`
- score: `453.0` bucket=`tests` priority=`high` source=`rule-test-candidate`
- reason: Executable declarative test candidate from fe_schema_change_column_validation. | Token overlap: alter, alter_table_modify_column, change, column, groovy, modify, regression, regression_test_suites_schema_change_p0_test_alter_table_modify_column_groovy, schema, schema_change_p0 | Exact identifier overlap: varchar (file content) | semantic path term:alter_table | semantic path term:modify_column | semantic path term:schema_change | semantic path token group:change,schema | semantic path token group:alter,column | semantic path token group:column,modify
- matched terms: `alter`, `alter_table_modify_column`, `change`, `column`, `groovy`, `modify`, `p0`, `regression`, `regression_test_suites_schema_change_p0_test_alter_table_modify_column_groovy`, `schema`, `schema_change_p0`, `suites`
- relevant symbols:
  - `method` `waitRollupJob` line=19
- snippets:
  - lines 14-37: matched method symbol waitRollupJob
  - lines 47-83: matched task/root-cause token
  - lines 84-120: matched task/root-cause token

### 2. `fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java`
- score: `348.0` bucket=`primary` priority=`high` source=`root-cause+test-to-production-expansion`
- reason: Declarative production candidate from fe_schema_change_column_validation. | semantic_supporting. Inferred from selected tests / SQL hints. production expansion path terms: alter, change, handler, schema | production expansion symbol terms: alter, change, column, handler, modify, schema, table | matched production symbols: SchemaChangeHandler, processAddColumn, processAddColumns, processDropColumn, processModifyColumn, processReorderColumn | semantic supporting candidate | Token overlap: alter, catalog, change, check, col, column, handler, modify, partition, schema | Exact identifier overlap: varchar (file content) | semantic path token group:change,schema | semantic symbol term:modifyColumn,schemaChange
- matched terms: `alter`, `catalog`, `change`, `check`, `col`, `column`, `fe`, `handler`, `modify`, `partition`, `schema`, `table`
- relevant symbols:
  - `class` `SchemaChangeHandler` line=136
  - `method` `processAddColumn` line=174
  - `method` `processAddColumn` line=198
  - `method` `processAddColumns` line=207
  - `method` `processAddColumns` line=229
  - `method` `processDropColumn` line=261
  - `method` `processDropColumn` line=296
  - `method` `processModifyColumn` line=501
- snippets:
  - lines 118-154: matched class symbol SchemaChangeHandler
  - lines 156-192: matched method symbol processAddColumn
  - lines 211-247: matched method symbol processAddColumns

### 3. `fe/fe-core/src/test/java/org/apache/doris/alter/SchemaChangeHandlerTest.java`
- score: `331.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: alter, before, change, column, fe_fe_core_src_test_java_org_apache_doris_alter_schema_change_handler_test_java, handler, modify, schema, schema_change_handler_test, table | Exact identifier overlap: varchar | Exact identifier overlap: varchar (file content) | semantic path token group:change,schema | semantic symbol term:execute,schemaChange
- matched terms: `alter`, `before`, `change`, `column`, `fe`, `fe_fe_core_src_test_java_org_apache_doris_alter_schema_change_handler_test_java`, `handler`, `modify`, `schema`, `schema_change_handler_test`, `table`, `varchar`
- relevant symbols:
  - `class` `SchemaChangeHandlerTest` line=47
  - `method` `runBeforeAll` line=52
  - `method` `waitAlterJobDone` line=105
  - `method` `executeAlterAndVerify` line=122
  - `method` `expectException` line=144
  - `method` `testAddSingleSubColumn` line=173
  - `method` `testAddNestedStructSubColumn` line=179
  - `method` `testAddMultipleSubColumns` line=206
- snippets:
  - lines 29-65: matched class symbol SchemaChangeHandlerTest
  - lines 87-123: matched method symbol waitAlterJobDone
  - lines 126-162: matched method symbol expectException

### 4. `regression-test/suites/schema_change_p0/datev2/test_schema_change_varchar_to_datev2.groovy`
- score: `329.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: change, datev2, groovy, regression, regression_test_suites_schema_change_p0_datev2_test_schema_change_varchar_to_datev2_groovy, schema, schema_change_p0, schema_change_varchar_to_datev2, suites, test_schema_change_varchar_to_datev2 | Exact identifier overlap: varchar | Exact identifier overlap: varchar (file content) | semantic path term:schema_change | semantic path token group:change,schema
- matched terms: `change`, `datev2`, `groovy`, `p0`, `regression`, `regression_test_suites_schema_change_p0_datev2_test_schema_change_varchar_to_datev2_groovy`, `schema`, `schema_change_p0`, `schema_change_varchar_to_datev2`, `suites`, `test_schema_change_varchar_to_datev2`, `varchar`
- relevant symbols:
  - `method` `getJobState` line=24
- snippets:
  - lines 6-42: matched method symbol getJobState
  - lines 43-79: matched task/root-cause token

### 5. `regression-test/suites/schema_change_p0/test_varchar_sc_in_complex.groovy`
- score: `329.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: change, complex, groovy, regression, regression_test_suites_schema_change_p0_test_varchar_sc_in_complex_groovy, schema, schema_change_p0, suites, test_varchar_sc_in_complex, varchar | Exact identifier overlap: varchar | Exact identifier overlap: varchar (file content) | semantic path term:schema_change | semantic path token group:change,schema
- matched terms: `change`, `complex`, `groovy`, `p0`, `regression`, `regression_test_suites_schema_change_p0_test_varchar_sc_in_complex_groovy`, `sc`, `schema`, `schema_change_p0`, `suites`, `test_varchar_sc_in_complex`, `varchar`
- relevant symbols:
  - `method` `getJobState` line=23
- snippets:
  - lines 5-41: matched method symbol getJobState
  - lines 44-80: matched task/root-cause token

### 6. `regression-test/suites/schema_change_p0/test_varchar_schema_change.groovy`
- score: `328.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: change, groovy, regression, regression_test_suites_schema_change_p0_test_varchar_schema_change_groovy, schema, schema_change_p0, suites, test_varchar_schema_change, varchar, varchar_schema_change | Exact identifier overlap: varchar | Exact identifier overlap: varchar (file content) | semantic path term:schema_change | semantic path token group:change,schema
- matched terms: `change`, `groovy`, `p0`, `regression`, `regression_test_suites_schema_change_p0_test_varchar_schema_change_groovy`, `schema`, `schema_change_p0`, `suites`, `test_varchar_schema_change`, `varchar`, `varchar_schema_change`
- relevant symbols:
  - `method` `getJobState` line=23
- snippets:
  - lines 5-41: matched method symbol getJobState
  - lines 43-79: matched task/root-cause token
  - lines 90-126: matched task/root-cause token

### 7. `pytest/sys/test_sys_alter_schema_change_modify.py`
- score: `327.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: alter, change, check, column, modify, partition, pytest, pytest_sys_test_sys_alter_schema_change_modify_py, schema, schema_change | Exact identifier overlap: varchar | Exact identifier overlap: varchar (file content) | semantic path term:schema_change | semantic path token group:change,schema
- matched terms: `alter`, `change`, `check`, `column`, `modify`, `partition`, `py`, `pytest`, `pytest_sys_test_sys_alter_schema_change_modify_py`, `schema`, `schema_change`, `sys`
- relevant symbols:
  - `function` `check_partition_list` line=51
  - `function` `partition_check` line=59
  - `function` `check` line=82
  - `function` `test_modify_varchar_to_date` line=94
  - `function` `test_modify_varchar_to_number_err` line=138
  - `function` `test_modify_varchar_to_number` line=177
  - `function` `test_modify_varchar_to_decimal` line=232
  - `function` `test_modify_varchar_to_date_wrong_format` line=266
- snippets:
  - lines 33-69: matched function symbol check_partition_list
  - lines 76-112: matched function symbol test_modify_varchar_to_date
  - lines 120-156: matched function symbol test_modify_varchar_to_number_err

### 8. `regression-test/suites/schema_change_p0/test_alter_table_column_nullable.groovy`
- score: `326.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: alter, alter_table_column_nullable, change, column, groovy, nullable, regression, regression_test_suites_schema_change_p0_test_alter_table_column_nullable_groovy, schema, schema_change_p0 | Exact identifier overlap: varchar (file content) | semantic path term:alter_table | semantic path term:nullable | semantic path term:schema_change | semantic path token group:change,schema | semantic path token group:alter,column
- matched terms: `alter`, `alter_table_column_nullable`, `change`, `column`, `groovy`, `nullable`, `p0`, `regression`, `regression_test_suites_schema_change_p0_test_alter_table_column_nullable_groovy`, `schema`, `schema_change_p0`, `suites`
- relevant symbols:
  - `method` `getJobState` line=21
- snippets:
  - lines 3-39: matched method symbol getJobState
  - lines 49-85: matched task/root-cause token
  - lines 95-131: matched task/root-cause token

### 9. `regression-test/suites/schema_change_p0/test_alter_table_column.groovy`
- score: `320.0` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: alter, alter_table_column, change, column, groovy, regression, regression_test_suites_schema_change_p0_test_alter_table_column_groovy, schema, schema_change_p0, suites | Exact identifier overlap: varchar (file content) | semantic path term:alter_table | semantic path term:schema_change | semantic path token group:change,schema | semantic path token group:alter,column
- matched terms: `alter`, `alter_table_column`, `change`, `column`, `groovy`, `p0`, `regression`, `regression_test_suites_schema_change_p0_test_alter_table_column_groovy`, `schema`, `schema_change_p0`, `suites`, `table`
- relevant symbols:
  - `method` `check_load_result` line=127
- snippets:
  - lines 109-145: matched method symbol check_load_result
  - lines 14-36: matched task/root-cause token
  - lines 37-73: matched task/root-cause token

### 10. `regression-test/suites/schema_change_p0/test_alter_table_column_rename.groovy`
- score: `316.5` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: alter, change, column, groovy, regression, schema, schema_change_p0, suites, table | Exact identifier overlap: varchar (file content) | semantic path term:alter_table | semantic path term:schema_change | semantic path token group:change,schema | semantic path token group:alter,column
- matched terms: `alter`, `change`, `column`, `groovy`, `p0`, `regression`, `schema`, `schema_change_p0`, `suites`, `table`
- snippets:
  - lines 14-36: matched task/root-cause token

### 11. `regression-test/suites/schema_change_p0/modify_col_type_agg/schema_change_modify_mv_column_type_agg.groovy`
- score: `310.5` bucket=`supporting` priority=`high` source=`repo-index`
- reason: Token overlap: change, col, column, groovy, modify, regression, schema, schema_change_p0, suites | Exact identifier overlap: varchar (file content) | semantic path term:schema_change | semantic path token group:change,schema | semantic path token group:column,modify
- matched terms: `change`, `col`, `column`, `groovy`, `modify`, `p0`, `regression`, `schema`, `schema_change_p0`, `suites`
- snippets:
  - lines 2-38: matched task/root-cause token
  - lines 44-80: matched task/root-cause token

## Inline snippets

### 1. `regression-test/suites/schema_change_p0/test_alter_table_modify_column.groovy`
Lines 14-37: matched method symbol waitRollupJob
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_alter_table_modify_column") {
   19:     def waitRollupJob = { String tableName /* param */ ->
   20:         int tryTimes = 30
   21:         while (tryTimes-- > 0) {
   22:             def jobResult = sql """SHOW ALTER TABLE ROLLUP WHERE TableName='${tableName}' ORDER BY CreateTime DESC LIMIT 1"""
   23:             def jobState = jobResult[0][8].toString()
   24:             if ('cancelled'.equalsIgnoreCase(jobState)) {
   25:                 logger.info("jobResult:{}", jobResult)
   26:                 throw new IllegalStateException("${tableName}'s job has been cancelled")
   27:             }
   28:             if ('finished'.equalsIgnoreCase(jobState)) {
   29:                 logger.info("jobResult:{}", jobResult)
   30:                 return;
   31:             }
   32:             sleep(10000)
   33:         }
   34:         assertTrue(false)
   35:     }
   36: 
   37:     // unique model table
```
Lines 47-83: matched task/root-cause token
```text
   47:             `pv` BIGINT DEFAULT '0'
   48:         )
   49:         UNIQUE KEY(`siteid`, `citycode`, `username`)
   50:         DISTRIBUTED BY HASH(siteid) BUCKETS 1
   51:         PROPERTIES (
   52:             "replication_num" = "1"
   53:         );
   54:     """
   55: 
   56:     sql """ INSERT INTO ${uniqueTableName} VALUES
   57:             (1, 1, "xxx", 1),
   58:             (2, 2, "xxx", 2),
   59:             (3, 3, "xxx", 3);
   60:         """
   61: 
   62:     qt_order """select * from ${uniqueTableName} order by siteid"""
   63: 
   64:     test {
   65:         sql """alter table ${uniqueTableName} modify COLUMN siteid INT SUM DEFAULT '0';"""
   66:         // check exception message contains
   67:         exception "Can not assign aggregation method on column in Unique data model table"
   68:     }
   69: 
   70:     sql "DROP TABLE IF EXISTS ${uniqueTableName} FORCE"
   71: 
   72:     // aggregate model table
   73:     def aggTableName = "test_alter_table_modify_column_agg"
   74: 
   75:     sql "DROP TABLE IF EXISTS ${aggTableName} FORCE"
   76:     sql """
   77:         CREATE TABLE `${aggTableName}`
   78:         (
   79:             `siteid` INT DEFAULT '10',
   80:             `citycode` SMALLINT,
   81:             `username` VARCHAR(32) DEFAULT 'test',
   82:             `pv` BIGINT SUM DEFAULT '0'
   83:         )
```

### 2. `fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java`
Lines 118-154: matched class symbol SchemaChangeHandler
```text
  118: 
  119: import java.io.IOException;
  120: import java.util.ArrayList;
  121: import java.util.HashMap;
  122: import java.util.HashSet;
  123: import java.util.Iterator;
  124: import java.util.LinkedList;
  125: import java.util.List;
  126: import java.util.Map;
  127: import java.util.Objects;
  128: import java.util.Optional;
  129: import java.util.Set;
  130: import java.util.concurrent.ConcurrentMap;
  131: import java.util.concurrent.ThreadPoolExecutor;
  132: import java.util.concurrent.TimeUnit;
  133: import java.util.function.IntSupplier;
  134: import java.util.stream.Collectors;
  135: 
  136: public class SchemaChangeHandler extends AlterHandler {
  137:     private static final Logger LOG = LogManager.getLogger(SchemaChangeHandler.class);
  138: 
  139:     // all shadow indexes should have this prefix in name
  140:     public static final String SHADOW_NAME_PREFIX = "__doris_shadow_";
  141: 
  142:     public static final int MAX_ACTIVE_SCHEMA_CHANGE_JOB_V2_SIZE = 10;
  143: 
  144:     public static final int CYCLE_COUNT_TO_CHECK_EXPIRE_SCHEMA_CHANGE_JOB = 20;
  145: 
  146:     public final ThreadPoolExecutor schemaChangeThreadPool = ThreadPoolManager.newDaemonCacheThreadPool(
  147:             MAX_ACTIVE_SCHEMA_CHANGE_JOB_V2_SIZE, "schema-change-pool", true);
  148: 
  149:     public final Map<Long, AlterJobV2> activeSchemaChangeJobsV2 = Maps.newConcurrentMap();
  150: 
  151:     public final Map<Long, AlterJobV2> runnableSchemaChangeJobV2 = Maps.newConcurrentMap();
  152: 
  153:     // queue of inverted index job
  154:     public ConcurrentMap<Long, IndexChangeJob> indexChangeJobs = Maps.newConcurrentMap();
```
Lines 156-192: matched method symbol processAddColumn
```text
  156:     public final Map<Long, IndexChangeJob> activeIndexChangeJob = Maps.newConcurrentMap();
  157: 
  158:     public final Map<Long, IndexChangeJob> runnableIndexChangeJob = Maps.newConcurrentMap();
  159: 
  160:     public int cycleCount = 0;
  161: 
  162:     public SchemaChangeHandler() {
  163:         super("schema change", Config.default_schema_change_scheduler_interval_millisecond);
  164:     }
  165: 
  166:     /**
  167:      * @param alterClause
  168:      * @param olapTable
  169:      * @param indexSchemaMap
  170:      * @param colUniqueIdSupplierMap for multi add columns clause, we need stash middle state of maxColUniqueId
  171:      * @return true: can light schema change, false: cannot light schema change
  172:      * @throws DdlException
  173:      */
  174:     private boolean processAddColumn(AddColumnClause alterClause, OlapTable olapTable,
  175:                                      Map<Long, LinkedList<Column>> indexSchemaMap,
  176:                                      Map<Long, IntSupplier> colUniqueIdSupplierMap)
  177:             throws DdlException {
  178:         Column column = alterClause.getColumn();
  179:         ColumnPosition columnPos = alterClause.getColPos();
  180:         String targetIndexName = alterClause.getRollupName();
  181:         checkIndexExists(olapTable, targetIndexName);
  182: 
  183:         String baseIndexName = olapTable.getName();
  184:         checkAssignedTargetIndexName(baseIndexName, targetIndexName);
  185: 
  186:         long baseIndexId = olapTable.getBaseIndexId();
  187:         long targetIndexId = -1L;
  188:         if (targetIndexName != null) {
  189:             targetIndexId = olapTable.getIndexIdByName(targetIndexName);
  190:         }
  191: 
  192:         Set<String> newColNameSet = Sets.newHashSet(column.getName());
```

### 3. `fe/fe-core/src/test/java/org/apache/doris/alter/SchemaChangeHandlerTest.java`
Lines 29-65: matched class symbol SchemaChangeHandlerTest
```text
   29: import org.apache.doris.catalog.OlapTable;
   30: import org.apache.doris.catalog.Table;
   31: import org.apache.doris.common.FeConstants;
   32: import org.apache.doris.common.jmockit.Deencapsulation;
   33: import org.apache.doris.utframe.TestWithFeService;
   34: 
   35: import com.google.common.collect.Maps;
   36: import com.google.common.collect.Sets;
   37: import mockit.Expectations;
   38: import mockit.Injectable;
   39: import org.apache.logging.log4j.LogManager;
   40: import org.apache.logging.log4j.Logger;
   41: import org.junit.Assert;
   42: import org.junit.jupiter.api.Assertions;
   43: import org.junit.jupiter.api.Test;
   44: 
   45: import java.util.Map;
   46: 
   47: public class SchemaChangeHandlerTest extends TestWithFeService {
   48:     private static final Logger LOG = LogManager.getLogger(SchemaChangeHandlerTest.class);
   49:     private int jobSize = 0;
   50: 
   51:     @Override
   52:     protected void runBeforeAll() throws Exception {
   53:         FeConstants.default_scheduler_interval_millisecond = 10;
   54:         // create database db1
   55:         createDatabase("test");
   56: 
   57:         // create tables
   58:         String createAggTblStmtStr = "CREATE TABLE IF NOT EXISTS test.sc_agg (\n" + "user_id LARGEINT NOT NULL,\n"
   59:                 + "date DATE NOT NULL,\n" + "city VARCHAR(20),\n" + "age SMALLINT,\n" + "sex TINYINT,\n"
   60:                 + "last_visit_date DATETIME REPLACE DEFAULT '1970-01-01 00:00:00',\n" + "cost BIGINT SUM DEFAULT '0',\n"
   61:                 + "max_dwell_time INT MAX DEFAULT '0',\n" + "min_dwell_time INT MIN DEFAULT '99999')\n"
   62:                 + "AGGREGATE KEY(user_id, date, city, age, sex)\n" + "DISTRIBUTED BY HASH(user_id) BUCKETS 1\n"
   63:                 + "PROPERTIES ('replication_num' = '1', 'light_schema_change' = 'true');";
   64:         createTable(createAggTblStmtStr);
   65: 
```
Lines 87-123: matched method symbol waitAlterJobDone
```text
   87:         createTable(createAggTblStmtStrForStruct);
   88: 
   89:         String createUniqTblStmtStrForStruct = "CREATE TABLE IF NOT EXISTS test.sc_uniq_s (\n"
   90:                 + "user_id LARGEINT NOT NULL,\n"
   91:                 + "username VARCHAR(50) NOT NULL,\n" + "city VARCHAR(20),\n" + "age SMALLINT,\n" + "sex TINYINT,\n"
   92:                 + "phone LARGEINT,\n" + "address VARCHAR(500),\n" + "register_time DATETIME)\n"
   93:                 + "UNIQUE  KEY(user_id, username)\n" + "DISTRIBUTED BY HASH(user_id) BUCKETS 1\n"
   94:                 + "PROPERTIES ('replication_num' = '1', 'light_schema_change' = 'true',\n"
   95:                 + "'enable_unique_key_merge_on_write' = 'true');";
   96:         createTable(createUniqTblStmtStrForStruct);
   97: 
   98:         String createDupTblStmtStrForStruct = "CREATE TABLE IF NOT EXISTS test.sc_dup_s (\n" + "timestamp DATETIME,\n"
   99:                 + "type INT,\n" + "error_code INT,\n" + "error_msg VARCHAR(1024),\n" + "op_id BIGINT,\n"
  100:                 + "op_time DATETIME)\n" + "DUPLICATE  KEY(timestamp, type)\n" + "DISTRIBUTED BY HASH(type) BUCKETS 1\n"
  101:                 + "PROPERTIES ('replication_num' = '1', 'light_schema_change' = 'true');";
  102:         createTable(createDupTblStmtStrForStruct);
  103:     }
  104: 
  105:     private void waitAlterJobDone(Map<Long, AlterJobV2> alterJobs) throws Exception {
  106:         for (AlterJobV2 alterJobV2 : alterJobs.values()) {
  107:             while (!alterJobV2.getJobState().isFinalState()) {
  108:                 LOG.info("alter job {} is running. state: {}", alterJobV2.getJobId(), alterJobV2.getJobState());
  109:                 Thread.sleep(1000);
  110:             }
  111:             LOG.info("alter job {} is done. state: {}", alterJobV2.getJobId(), alterJobV2.getJobState());
  112:             Assert.assertEquals(AlterJobV2.JobState.FINISHED, alterJobV2.getJobState());
  113: 
  114:             Database db = Env.getCurrentInternalCatalog().getDbOrMetaException(alterJobV2.getDbId());
  115:             OlapTable tbl = (OlapTable) db.getTableOrMetaException(alterJobV2.getTableId(), Table.TableType.OLAP);
  116:             while (tbl.getState() != OlapTable.OlapTableState.NORMAL) {
  117:                 Thread.sleep(1000);
  118:             }
  119:         }
  120:     }
  121: 
  122:     private void executeAlterAndVerify(String alterStmt, OlapTable tbl, String expectedStruct, int expectSchemaVersion,
  123:             String columnName) throws Exception {
```

### 4. `regression-test/suites/schema_change_p0/datev2/test_schema_change_varchar_to_datev2.groovy`
Lines 6-42: matched method symbol getJobState
```text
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
   18: import org.codehaus.groovy.runtime.IOGroovyMethods
   19: import java.util.concurrent.TimeUnit
   20: import org.awaitility.Awaitility
   21: 
   22: suite("test_schema_change_varchar_to_datev2") {
   23:     def tbName = "test_schema_change_varchar_to_datev2"
   24:     def getJobState = { tableName ->
   25:          def jobStateResult = sql """  SHOW ALTER TABLE COLUMN WHERE IndexName='${tableName}' ORDER BY createtime DESC LIMIT 1 """
   26:          return jobStateResult[0][9]
   27:     }
   28: 
   29:     String backend_id;
   30:     def backendId_to_backendIP = [:]
   31:     def backendId_to_backendHttpPort = [:]
   32:     getBackendIpHttpPort(backendId_to_backendIP, backendId_to_backendHttpPort);
   33: 
   34:     backend_id = backendId_to_backendIP.keySet()[0]
   35:     def (code, out, err) = show_be_config(backendId_to_backendIP.get(backend_id), backendId_to_backendHttpPort.get(backend_id))
   36:     logger.info("Show config: code=" + code + ", out=" + out + ", err=" + err)
   37:     assertEquals(code, 0)
   38:     def configList = parseJson(out.trim())
   39:     assert configList instanceof List
   40: 
   41:     sql """ DROP TABLE IF EXISTS ${tbName} FORCE"""
   42:     // Create table and disable light weight schema change
```
Lines 43-79: matched task/root-cause token
```text
   43:     sql """
   44:             CREATE TABLE IF NOT EXISTS ${tbName}
   45:             (
   46:                 `k1` int(11) NOT NULL,
   47:                 `k2` varchar(4096) NOT NULL,
   48:                 `k3` VARCHAR(4096) NOT NULL,
   49:                 `v1` float SUM NOT NULL,
   50:                 `v2` decimal(20, 7) SUM NOT NULL
   51:             )
   52:             AGGREGATE KEY(`k1`,`k2`,`k3`)
   53:             DISTRIBUTED BY HASH(`k1`,`k2`) BUCKETS 1
   54:             PROPERTIES("replication_num" = "1", "light_schema_change" = "false");
   55:         """
   56:     // insert
   57:     sql """ insert into ${tbName} values(1,"1","20200101",1,1), (2,"2","2020/01/02",2,2), (3,"3","2020-01-03",3,3), (4,"4","200104",4,4), (5,"5","20/01/05",5,5), (6,"6","20-01-06",6,6)"""
   58:     // select
   59:     qt_sql_1 """select * from ${tbName} ORDER BY `k1`;"""
   60: 
   61:     sql """ alter table ${tbName} modify column `k3` date; """
   62:     int max_try_secs = 300
   63:     Awaitility.await().atMost(max_try_secs, TimeUnit.SECONDS).with().pollDelay(100, TimeUnit.MILLISECONDS).await().until(() -> {
   64:         String result = getJobState(tbName)
   65:         if (result == "FINISHED") {
   66:             return true;
   67:         }
   68:         return false;
   69:     });
   70: 
   71: 
   72:     sql """sync"""
   73:     qt_sql_2 """select * from ${tbName} ORDER BY `k1`;"""
   74:     trigger_and_wait_compaction(tbName, "cumulative")
   75:     sql """sync"""
   76:     qt_sql_3 """select * from ${tbName} ORDER BY `k1`;"""
   77:     sql """delete from ${tbName} where `k3` = '2020-01-02';"""
   78:     sql """sync"""
   79:     qt_sql_4 """select * from ${tbName} ORDER BY `k1`;"""
```

### 5. `regression-test/suites/schema_change_p0/test_varchar_sc_in_complex.groovy`
Lines 5-41: matched method symbol getJobState
```text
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
   18: import org.codehaus.groovy.runtime.IOGroovyMethods
   19: import java.util.concurrent.TimeUnit
   20: import org.awaitility.Awaitility
   21: 
   22: suite ("test_varchar_sc_in_complex") {
   23:     def getJobState = { tableName ->
   24:          def jobStateResult = sql """  SHOW ALTER TABLE COLUMN WHERE IndexName='${tableName}' ORDER BY createtime DESC LIMIT 1 """
   25:          return jobStateResult[0][9]
   26:     }
   27: 
   28:     def tableName = "test_varchar_sc_in_complex"
   29: 
   30:     try {
   31: 
   32:         String backend_id;
   33:         def backendId_to_backendIP = [:]
   34:         def backendId_to_backendHttpPort = [:]
   35:         getBackendIpHttpPort(backendId_to_backendIP, backendId_to_backendHttpPort);
   36: 
   37:         sql """ DROP TABLE IF EXISTS ${tableName} """
   38:         sql """
   39:                 CREATE TABLE IF NOT EXISTS ${tableName} (
   40:                     `c0` LARGEINT NOT NULL,
   41:                     `c_a` ARRAY<VARCHAR(10)>,
```
Lines 44-80: matched task/root-cause token
```text
   44:                 ) DISTRIBUTED BY HASH(c0) BUCKETS 1
   45:                 PROPERTIES ( "replication_num" = "1", "light_schema_change" = "true" )
   46:             """
   47: 
   48:         sql """ insert into ${tableName} values
   49:                 (0,['2025-01-01'], {'amory':'better'}, named_struct('col','commiter'));
   50:             """
   51:         sql """ insert into ${tableName} values
   52:                 (1,['2025-01-02'], {'doris':'better'}, named_struct('col','amory'));
   53:             """
   54:         // this can be insert but with cut off the left string to 10
   55:         test {
   56:             sql """ insert into ${tableName} values
   57:                 (11, ['2025-01-03-22-33'], {'doris111111111':'better2222222222'}, named_struct('col','amoryIsBetter'));
   58:             """
   59:             exception "Insert has filtered data in strict mode"
   60:         }
   61: 
   62:         // case1. can not alter modify column to shorten string length for array/map/struct
   63:         test {
   64:             sql """ alter table ${tableName} modify column c_a array<varchar(3)>
   65:                 """
   66:             exception "Shorten type length is prohibited"
   67:         }
   68: 
   69:         test {
   70:             sql """ alter table ${tableName} modify column c_m map<varchar(3),varchar(3)>
   71:                 """
   72:             exception "Shorten type length is prohibited"
   73:         }
   74: 
   75:         test {
   76:             sql """ alter table ${tableName} modify column c_s struct<col:varchar(3)>
   77:                 """
   78:             exception "Shorten type length is prohibited"
   79:         }
   80: 
```

### 6. `regression-test/suites/schema_change_p0/test_varchar_schema_change.groovy`
Lines 5-41: matched method symbol getJobState
```text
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
   18: import org.codehaus.groovy.runtime.IOGroovyMethods
   19: import java.util.concurrent.TimeUnit
   20: import org.awaitility.Awaitility
   21: 
   22: suite ("test_varchar_schema_change") {
   23:     def getJobState = { tableName ->
   24:          def jobStateResult = sql """  SHOW ALTER TABLE COLUMN WHERE IndexName='${tableName}' ORDER BY createtime DESC LIMIT 1 """
   25:          return jobStateResult[0][9]
   26:     }
   27: 
   28:     def tableName = "varchar_schema_change_regression_test"
   29: 
   30:     try {
   31: 
   32:         String backend_id;
   33:         def backendId_to_backendIP = [:]
   34:         def backendId_to_backendHttpPort = [:]
   35:         getBackendIpHttpPort(backendId_to_backendIP, backendId_to_backendHttpPort);
   36: 
   37:         sql """ DROP TABLE IF EXISTS ${tableName} """
   38:         sql """
   39:                 CREATE TABLE IF NOT EXISTS ${tableName} (
   40:                     `c0` LARGEINT NOT NULL,
   41:                     `c1` DATE NOT NULL,
```
Lines 43-79: matched task/root-cause token
```text
   43:                     `c3` VARCHAR(5) DEFAULT '0'
   44:                 ) DISTRIBUTED BY HASH(c0) BUCKETS 1
   45:                 PROPERTIES ( "replication_num" = "1", "light_schema_change" = "true" )
   46:             """
   47: 
   48:         sql """ insert into ${tableName} values
   49:                 (22,'2017-10-01',2147483647,13)
   50:             """
   51:         sql """ insert into ${tableName} values
   52:                 (55,'2019-06-01',21474836470,100)
   53:             """
   54: 
   55:         test {
   56:             sql """ alter table ${tableName} modify column c2 varchar(10)
   57:                 """
   58:             exception "Shorten type length is prohibited"
   59:         }
   60: 
   61:         // test {//为什么第一次改没发生Nothing is changed错误？查看branch-1.2-lts代码
   62:         //     sql """ alter table ${tableName} modify column c2 varchar(20)
   63:         //             """
   64:         //     exception "Nothing is changed"
   65:         // }
   66: 
   67:         sql """ alter table ${tableName} modify column c2 varchar(30) """
   68:         int max_try_secs = 300
   69:         Awaitility.await().atMost(max_try_secs, TimeUnit.SECONDS).with().pollDelay(100, TimeUnit.MILLISECONDS).await().until(() -> {
   70:             String result = getJobState(tableName)
   71:             if (result == "FINISHED") {
   72:                 return true;
   73:             }
   74:             return false;
   75:         });
   76: 
   77:         String[][] res = sql """ desc ${tableName} """
   78:         logger.info(res[2][1])
   79:         assertEquals(res[2][1].toLowerCase(),"varchar(30)")
```

### 7. `pytest/sys/test_sys_alter_schema_change_modify.py`
Lines 33-69: matched function symbol check_partition_list
```text
   33: from lib import palo_client
   34: from lib import util
   35: 
   36: config = palo_config.config
   37: LOG = palo_client.LOG
   38: L = palo_client.L
   39: broker_info = palo_config.broker_info
   40: 
   41: 
   42: def setup_module():
   43:     """
   44:     setUp
   45:     """
   46:     global client
   47:     client = palo_client.get_client(config.fe_host, config.fe_query_port, user=config.fe_user,
   48:                                     password=config.fe_password, http_port=config.fe_http_port)
   49: 
   50: 
   51: def check_partition_list(table_name, partition_name_list):
   52:     """
   53:     验证分区是否创建成功
   54:     """
   55:     for partition_name in partition_name_list:
   56:         assert client.get_partition(table_name, partition_name)
   57: 
   58: 
   59: def partition_check(table_name, column_name, partition_name_list, \
   60:         partition_value_list, distribution_type, bucket_num, storage_type, schema, table_type="aggregate"):
   61:     """
   62:     检查，验证
   63:     """
   64:     partition_info = palo_client.PartitionInfo(column_name, \
   65:             partition_name_list, partition_value_list)
   66:     distribution_info = palo_client.DistributionInfo(distribution_type, bucket_num)
   67:     if table_type == "aggregate":
   68:         client.create_table(table_name, schema, \
   69:                             partition_info, distribution_info)
```
Lines 76-112: matched function symbol test_modify_varchar_to_date
```text
   76:     else:
   77:         assert False, "Wrong table type!"
   78:     assert client.show_tables(table_name)
   79:     check_partition_list(table_name, partition_name_list)
   80: 
   81: 
   82: def check(table_name, schema, table_type="aggregate"):
   83:     """
   84:     分区，检查
   85:     """
   86:     partition_name_list = ['partition_a', 'partition_b', 'partition_c', 'partition_d',
   87:                            'partition_e', 'partition_f', 'partition_g']
   88:     partition_value_list = ['5', '30', '100', '500', '1000', '2000', 'MAXVALUE']
   89:     partition_check(table_name, 'k1',
   90:                     partition_name_list, partition_value_list,
   91:                     'HASH(k1, k2)', random.randrange(1, 30), 'column', schema, table_type)
   92: 
   93: 
   94: def test_modify_varchar_to_date():
   95:     """
   96:     {
   97:     "title": "test_sys_alter_schema_change_modify.test_modify_varchar_to_date",
   98:     "describe": "test_modify_varchar_to_date, 测试varchar到date的字段类型转换，支持6种格式的date："%Y-%m-%d", "%y-%m-%d", "%Y%m%d", "%y%m%d", "%Y/%m/%d, "%y/%m/%d"",
   99:     "tag": "system,p1"
  100:     }
  101:     """
  102:     """
  103:     test_modify_varchar_to_date
  104:     测试varchar到date的字段类型转换，支持6种格式的date：
  105:     "%Y-%m-%d", "%y-%m-%d", "%Y%m%d", "%y%m%d", "%Y/%m/%d, "%y/%m/%d"
  106:     """
  107:     database_name, table_name, index_name = util.gen_num_format_name_list()
  108:     LOG.info(L('', database_name=database_name,
  109:                table_name=table_name, index_name=index_name))
  110:     client.clean(database_name)
  111:     client.create_database(database_name)
  112:     client_exe = palo_client.get_client(config.fe_host, config.fe_query_port, user=config.fe_user,
```

### 8. `regression-test/suites/schema_change_p0/test_alter_table_column_nullable.groovy`
Lines 3-39: matched method symbol getJobState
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
   18: suite("test_alter_table_column_nullable") {
   19:     def tbName = "alter_table_column_nullable"
   20: 
   21:     def getJobState = { tableName ->
   22:         def jobStateResult = sql """  SHOW ALTER TABLE COLUMN WHERE IndexName='${tableName}' ORDER BY createtime DESC LIMIT 1 """
   23:         return jobStateResult[0][9]
   24:     }
   25: 
   26:     sql "DROP TABLE IF EXISTS ${tbName}"
   27:     // char not null to null
   28:     sql """
   29:             CREATE TABLE IF NOT EXISTS ${tbName} (
   30:                 k1 INT NOT NULL,
   31:                 value1 varchar(16) NOT NULL
   32:             )
   33:             DUPLICATE KEY (k1)
   34:             DISTRIBUTED BY HASH(k1) BUCKETS 1 properties("replication_num" = "1");
   35:         """
   36:     StringBuilder insertCommand = new StringBuilder();
   37:     insertCommand.append("INSERT INTO ${tbName} VALUES ");
   38:     // insert row count: 4096 * 2 + 1 = 8193, 3 blocks
   39:     int insert_row_count = 8193;
```
Lines 49-85: matched task/root-cause token
```text
   49:     int max_try_secs = 60
   50:     while (max_try_secs--) {
   51:         String res = getJobState(tbName)
   52:         if (res == "FINISHED" || res == "CANCELLED") {
   53:             assertEquals("FINISHED", res)
   54:             sleep(3000)
   55:             break
   56:         } else {
   57:             Thread.sleep(2000)
   58:             if (max_try_secs < 1) {
   59:                 println "test timeout," + "state:" + res
   60:                 assertEquals("FINISHED",res)
   61:             }
   62:         }
   63:     }
   64: 
   65:     qt_select_char """select * from ${tbName} limit 1"""
   66: 
   67:     // int not null to null, linked schema change
   68:     sql "DROP TABLE ${tbName}"
   69:     sql """
   70:             CREATE TABLE IF NOT EXISTS ${tbName} (
   71:                 k1 INT NOT NULL,
   72:                 value1 INT NOT NULL
   73:             )
   74:             DUPLICATE KEY (k1)
   75:             DISTRIBUTED BY HASH(k1) BUCKETS 1 properties("replication_num" = "1");
   76:         """
   77:     insertCommand = new StringBuilder();
   78:     insertCommand.append("INSERT INTO ${tbName} VALUES ");
   79:     while (insert_row_count-- > 1) {
   80:         insertCommand.append("(1, 11),");
   81:     }
   82:     insertCommand.append("(1, 11)");
   83:     sql insertCommand.toString()
   84: 
   85:     sql """alter table ${tbName} modify column value1 INT NULL""";
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
