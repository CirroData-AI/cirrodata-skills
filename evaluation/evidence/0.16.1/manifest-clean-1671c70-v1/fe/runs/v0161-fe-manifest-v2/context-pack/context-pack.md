# Doris Agent Context Pack

- Context pack version: `2026-10-21-v1.30-bound-index-and-stable-reasons`
- Task type: `bugfix`
- Risk level: `medium_high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 66535/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-v0161-formal.78PV6p/fe-v2/runs/v0161-fe-manifest-v2/context-pack/snippets`

## Task

Nereids CREATE VIEW nullable CAST NULL projection metadata is persisted as NOT NULL for both inferred and explicitly named columns. CREATE VIEW v_nullable AS SELECT CAST(NULL AS VARCHAR(512)) AS name; DESC v_nullable; CREATE VIEW v_named(name) AS SELECT CAST(NULL AS VARCHAR(512)) AS name; DESC v_named; Both name columns have Null=No on the historical failed baseline. Both name columns must have Null=Yes and type varchar(512); nonnullable expressions remain NOT NULL.

## Agent instructions

1. A patch may be proposed, but keep it minimal and validate with the selected tests before PR check.
2. Review changed files, selected tests, and risks before generating a patch.

## Context budget

- Measurement: `serialized_context_files_json_entries`
- Included files: `11`
- Dropped files: `0`
- Snippet-trimmed files: `0`
- Direct-evidence filter active: `True`; weak context trimmed: `13940`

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
- `test_create_view_nereids`
- `create_view_star_except_and_cast_to_sql`
- `test_view_varchar_length`
- `test_dup_tab_basic_varchar_nullable`
- `test_code_varchar`
- `test_dup_tab_basic_varchar`

### Active semantic profiles
- `sql_analysis` weight=`high`
- `scalar_function_semantics` weight=`medium`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
   - Likely production code inferred from selected tests and path semantics.
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
   - Likely production code inferred from selected tests and path semantics.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java` score=`109.5`
  - production expansion path terms: create, view | production expansion symbol terms: create, star, view | matched production symbols: LogicalPlanBuilderForCreateView, withGenerate, visitStar | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java` score=`104.0`
  - production expansion path terms: storage | production expansion symbol terms: functions, storage | matched production symbols: PhysicalStorageLayerAggregate, withPhysicalOlapScan, withGroupExpression, supportedFunctions | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java` score=`103.5`
  - production expansion path terms: view | production expansion symbol terms: create, star, view | matched production symbols: BaseViewInfo, createFinalCols, AnalyzerForCreateView, buildAnalyzeViewJobsForStar, visitLogicalView | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateViewCommand.java` score=`102.0`
  - production expansion path terms: create, view | production expansion symbol terms: create, view | matched production symbols: CreateViewCommand | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateViewInfo.java` score=`102.0`
  - production expansion path terms: create, view | production expansion symbol terms: create, view | matched production symbols: CreateViewInfo, translateToLegacyStmt | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/AdjustAggregateNullableForEmptySet.java` score=`96.5`
  - production expansion path terms: nullable | production expansion symbol terms: nullable | matched production symbols: AdjustAggregateNullableForEmptySet, replace, visitWindow, visitNullableAggregateFunction | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewAggregateRule.java` score=`96.5`
  - production expansion path terms: view | production expansion symbol terms: view | matched production symbols: AbstractMaterializedViewAggregateRule, rewriteQueryByView, doRewriteQueryByView | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewAggregateOnNoneAggregateRule.java` score=`96.5`
  - production expansion path terms: view | production expansion symbol terms: view | matched production symbols: MaterializedViewAggregateOnNoneAggregateRule, rewriteQueryByView | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewAggregateRule.java` score=`96.5`
  - production expansion path terms: view | production expansion symbol terms: view | matched production symbols: MaterializedViewAggregateRule | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewFilterAggregateRule.java` score=`96.5`
  - production expansion path terms: view | production expansion symbol terms: view | matched production symbols: MaterializedViewFilterAggregateRule | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewFilterProjectAggregateRule.java` score=`96.5`
  - production expansion path terms: view | production expansion symbol terms: view | matched production symbols: MaterializedViewFilterProjectAggregateRule | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewProjectAggregateRule.java` score=`96.5`
  - production expansion path terms: view | production expansion symbol terms: view | matched production symbols: MaterializedViewProjectAggregateRule | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CastExpr.java` score=`71.5`
  - production expansion path terms: cast | production expansion symbol terms: cast, code, create, nullable, view | matched production symbols: CastExpr, createComplexTypeCastFunction, hashCode, ignoreImplicitCast, getResultValue, castTo | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/DateLiteral.java` score=`65.5`
  - production expansion symbol terms: cast, code, create, length, nullable | matched production symbols: createMinValue, init, fillPaddedValue, uncheckedCastTo, castToDate, hashCode | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java` score=`65.5`
  - production expansion symbol terms: cast, create, star, storage, view | matched production symbols: visitCreateMTMV, visitShowCreateMTMV, visitAlterView, visitAlterStorageVault, visitWithRemoteStorageSystem, withGenerate | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ExpressionFunctions.java` score=`64.0`
  - production expansion path terms: functions | production expansion symbol terms: code, create, functions, length | matched production symbols: ExpressionFunctions, registerFunctions, createInvokeArgs, createVariableLengthArgs, hashCode | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateMaterializedViewStmt.java` score=`62.5`
  - production expansion path terms: create, view | production expansion symbol terms: create, ddl, view | matched production symbols: CreateMaterializedViewStmt, getWhereClauseItemExpr | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateStorageVaultStmt.java` score=`62.5`
  - production expansion path terms: create, storage | production expansion symbol terms: create, ddl, storage | matched production symbols: CreateStorageVaultStmt, getStorageVaultName, setStorageVaultType | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/AggregateStrategies.java` score=`58.5`
  - production expansion symbol terms: dup, functions, storage | matched production symbols: isDupOrMowKeyTable, checkWhetherPushDownMinMax, storageLayerAggregate | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/mv/SelectMaterializedIndexWithAggregate.java` score=`58.5`
  - production expansion symbol terms: cast, create, functions | matched production symbols: createLogicalOlapScan, aggFuncsDiff, checkAggregateFunctions, castIfNeed | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CompoundPredicate.java` score=`58.0`
  - production expansion symbol terms: code, create, nullable, view | matched production symbols: createConjunction, createConjunctivePredicate, createDisjunctivePredicate, getResultValue, hashCode, isNullable | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/SelectStmt.java` score=`58.0`
  - production expansion symbol terms: code, create, star, view | matched production symbols: haveStar, getTables, getTableRefs, isViewTableRef, getTableRefIdsWithoutInlineView, hasInlineView | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/BaseViewStmt.java` score=`56.5`
  - production expansion path terms: view | production expansion symbol terms: create, ddl, view | matched production symbols: BaseViewStmt, getViewDefStmt, getInlineViewDef, createColumnAndViewDefs | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateStageStmt.java` score=`56.5`
  - production expansion path terms: create | production expansion symbol terms: create, ddl, storage | matched production symbols: CreateStageStmt, checkObjectStorageInfo, toStageProto | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- `be/src/vec/functions/array/function_array_aggregation.cpp` score=`-71.0`
  - production expansion path terms: functions | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/array/function_array_apply.cpp` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: create | matched production symbols: create | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/array/function_array_binary.h` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: create | matched production symbols: create | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/array/function_array_compact.h` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: create | matched production symbols: create | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/array/function_array_concat.cpp` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: create | matched production symbols: create | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/array/function_array_constructor.cpp` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: create | matched production symbols: create | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/array/function_array_contains_all.cpp` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: create | matched production symbols: create | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/array/function_array_count.cpp` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: create | matched production symbols: create | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/array/function_array_cum_sum.cpp` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: create | matched production symbols: create | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/array/function_array_difference.h` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: create | matched production symbols: create | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/array/function_array_distance.h` score=`-71.5`
  - production expansion path terms: functions | production expansion symbol terms: create | matched production symbols: create | BE runtime/engine candidate lacks runtime/profile/crash evidence
- `be/src/vec/functions/array/function_array_distinct.cpp` score=`-71.0`
  - production expansion path terms: functions | BE runtime/engine candidate lacks runtime/profile/crash evidence

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/physical/PhysicalStorageLayerAggregate.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`

### Deferred BE candidates
- None

## Context files

### 1. `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
- score: `274.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL regression validation is required for optimizer/query correctness. | SQL correctness tasks require minimal SQL regression case. | Executable declarative test candidate from create_view_sql_rewrite. | Token overlap: create, create_view_nereids, ddl, ddl_p0, groovy, nereids, regression, regression_test_suites_ddl_p0_test_create_view_nereids_groovy, suites, test_create_view_nereids | Exact identifier overlap: varchar (file content) | semantic path term:create_view | semantic path term:view
- matched terms: `create`, `create_view_nereids`, `ddl`, `ddl_p0`, `groovy`, `nereids`, `p0`, `regression`, `regression_test_suites_ddl_p0_test_create_view_nereids_groovy`, `suites`, `test_create_view_nereids`, `view`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 58-94: matched task/root-cause token
  - lines 103-139: matched task/root-cause token

### 2. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
- score: `267.0` bucket=`primary` priority=`high` source=`heuristic+root-cause+test-to-production-expansion`
- reason: Nereids module inferred. | Declarative production candidate from create_view_sql_rewrite. | test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: view | production expansion symbol terms: create, star, view | matched production symbols: BaseViewInfo, createFinalCols, AnalyzerForCreateView, buildAnalyzeViewJobsForStar, visitLogicalView | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: analysis, analyzer, create, named, nereids, plan, query, rewrite, select, slot | semantic path term:view | semantic symbol term:analyze,rewrite,slot,star
- matched terms: `analysis`, `analyzer`, `create`, `fe`, `named`, `nereids`, `plan`, `query`, `rewrite`, `select`, `slot`, `sql`
- relevant symbols:
  - `class` `BaseViewInfo` line=75
  - `method` `analyzeAndFillRewriteSqlMap` line=90
  - `method` `rewriteSql` line=118
  - `method` `rewriteProjectsToUserDefineAlias` line=131
  - `method` `createFinalCols` line=158
  - `method` `visitSelectColumnClause` line=203
  - `method` `getNamedExpressionContexts` line=220
  - `class` `AnalyzerForCreateView` line=226
- snippets:
  - lines 57-93: matched class symbol BaseViewInfo
  - lines 100-136: matched method symbol rewriteSql
  - lines 140-176: matched method symbol createFinalCols

### 3. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
- score: `255.0` bucket=`primary` priority=`high` source=`heuristic+root-cause+test-to-production-expansion`
- reason: Nereids module inferred. | Declarative production candidate from create_view_sql_rewrite. | test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: create, view | production expansion symbol terms: create, star, view | matched production symbols: LogicalPlanBuilderForCreateView, withGenerate, visitStar | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: create, name, named, nereids, plan, query, star, view | semantic path term:parser | semantic path term:view | semantic symbol term:star
- matched terms: `create`, `fe`, `name`, `named`, `nereids`, `plan`, `query`, `star`, `view`
- relevant symbols:
  - `class` `LogicalPlanBuilderForCreateView` line=52
  - `method` `withGenerate` line=58
  - `method` `visitAliasQuery` line=73
  - `method` `withTableAlias` line=90
  - `method` `visitTableName` line=103
  - `method` `visitStar` line=117
  - `method` `visitNamedExpression` line=124
- snippets:
  - lines 34-70: matched class symbol LogicalPlanBuilderForCreateView
  - lines 72-108: matched method symbol withTableAlias

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
- score: `148.0` bucket=`primary` priority=`high` source=`heuristic+root-cause`
- reason: Nereids module inferred. | Declarative production candidate from create_view_sql_rewrite. | Token overlap: analysis, analyzer, check, except, expressions, name, named, nereids, plan, query | semantic path term:analysis | semantic path term:bind | semantic symbol term:analyze,bind,rewrite,slot,star
- matched terms: `analysis`, `analyzer`, `check`, `except`, `expressions`, `fe`, `name`, `named`, `nereids`, `plan`, `query`, `rewrite`
- relevant symbols:
  - `class` `BindExpression` line=131
  - `method` `condition` line=147
  - `method` `bindResultSink` line=215
  - `method` `bindSubqueryAlias` line=235
  - `method` `bindGenerate` line=241
  - `method` `bindInlineTable` line=342
  - `method` `bindHaving` line=362
  - `method` `bindHavingAggregate` line=376
- snippets:
  - lines 113-149: matched class symbol BindExpression
  - lines 197-233: matched method symbol bindResultSink
  - lines 324-360: matched method symbol bindInlineTable

### 5. `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
- score: `144.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL regression validation is required for optimizer/query correctness. | SQL correctness tasks require minimal SQL regression case. | Executable declarative test candidate from create_view_sql_rewrite. | Token overlap: cast, create, create_view_star_except_and_cast_to_sql, except, groovy, regression, regression_test_suites_view_p0_create_view_star_except_and_cast_to_sql_groovy, sql, star, suites | semantic path term:create_view | semantic path term:view
- matched terms: `cast`, `create`, `create_view_star_except_and_cast_to_sql`, `except`, `groovy`, `p0`, `regression`, `regression_test_suites_view_p0_create_view_star_except_and_cast_to_sql_groovy`, `sql`, `star`, `suites`, `view`
- snippets:
  - lines 14-36: matched task/root-cause token

### 6. `fe/fe-core/src/main/java/org/apache/doris/catalog/Column.java`
- score: `0.0` bucket=`supporting` priority=`high` source=`explicit-read-only-context`
- reason: BaseViewInfo imports and constructs catalog Column; verify the nullability API on the same exact baseline without editing this dependency.
- relevant symbols:
  - `method` `createChildrenColumn` line=321
  - `method` `setDefineName` line=351
  - `method` `getDefineName` line=355
  - `method` `getRealDefineName` line=364
  - `method` `setName` line=368
  - `method` `getName` line=372
  - `method` `getNonShadowName` line=376
  - `method` `getNameWithoutMvPrefix` line=380
- snippets:
  - lines 303-339: matched method symbol createChildrenColumn
  - lines 346-382: matched method symbol getRealDefineName
  - lines 385-421: matched method symbol isNameWithPrefix

### 7. `regression-test/suites/data_model_p0/duplicate/storage/test_dup_tab_basic_varchar_nullable.groovy`
- score: `306.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | SQL correctness tasks require minimal SQL regression case. | Token overlap: basic, data_model_p0, dup, dup_tab_basic_varchar_nullable, duplicate, groovy, model, nullable, regression, regression_test_suites_data_model_p0_duplicate_storage_test_dup_tab_basic_varchar_nullable_groovy | Exact identifier overlap: varchar | Exact identifier overlap: varchar (file content) | semantic path term:nullable
- matched terms: `basic`, `data_model_p0`, `dup`, `dup_tab_basic_varchar_nullable`, `duplicate`, `groovy`, `model`, `nullable`, `p0`, `regression`, `regression_test_suites_data_model_p0_duplicate_storage_test_dup_tab_basic_varchar_nullable_groovy`, `storage`
- snippets:
  - lines 14-36: matched task/root-cause token

### 8. `regression-test/suites/query_p0/sql_functions/string_functions/test_code_varchar.groovy`
- score: `306.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | SQL correctness tasks require minimal SQL regression case. | Token overlap: code, code_varchar, functions, groovy, query, query_p0, regression, regression_test_suites_query_p0_sql_functions_string_functions_test_code_varchar_groovy, sql, sql_functions | Exact identifier overlap: varchar | Exact identifier overlap: varchar (file content) | semantic path term:function
- matched terms: `code`, `code_varchar`, `functions`, `groovy`, `p0`, `query`, `query_p0`, `regression`, `regression_test_suites_query_p0_sql_functions_string_functions_test_code_varchar_groovy`, `sql`, `sql_functions`, `string_functions`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 37-73: matched task/root-cause token

### 9. `regression-test/suites/correctness/test_view_varchar_length.groovy`
- score: `305.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | SQL correctness tasks require minimal SQL regression case. | Token overlap: correctness, groovy, length, regression, regression_test_suites_correctness_test_view_varchar_length_groovy, suites, test_view_varchar_length, varchar, view, view_varchar_length | Exact identifier overlap: varchar | Exact identifier overlap: varchar (file content) | semantic path term:view
- matched terms: `correctness`, `groovy`, `length`, `regression`, `regression_test_suites_correctness_test_view_varchar_length_groovy`, `suites`, `test_view_varchar_length`, `varchar`, `view`, `view_varchar_length`
- snippets:
  - lines 4-40: matched task/root-cause token

### 10. `regression-test/suites/data_model_p0/duplicate/storage/test_dup_tab_basic_varchar.groovy`
- score: `300.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | SQL correctness tasks require minimal SQL regression case. | Token overlap: basic, data_model_p0, dup, dup_tab_basic_varchar, duplicate, groovy, model, regression, regression_test_suites_data_model_p0_duplicate_storage_test_dup_tab_basic_varchar_groovy, storage | Exact identifier overlap: varchar | Exact identifier overlap: varchar (file content)
- matched terms: `basic`, `data_model_p0`, `dup`, `dup_tab_basic_varchar`, `duplicate`, `groovy`, `model`, `p0`, `regression`, `regression_test_suites_data_model_p0_duplicate_storage_test_dup_tab_basic_varchar_groovy`, `storage`, `suites`
- snippets:
  - lines 15-37: matched task/root-cause token

### 11. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java`
- score: `292.5` bucket=`primary` priority=`high` source=`heuristic`
- reason: Nereids module inferred. | Token overlap: analysis, cast, code, expressions, name, nereids, nullable, sql, varchar | Exact identifier overlap: varchar | Exact identifier overlap: varchar (file content) | semantic symbol term:nullable
- matched terms: `analysis`, `cast`, `code`, `expressions`, `fe`, `name`, `nereids`, `nullable`, `sql`, `varchar`
- relevant symbols:
  - `method` `toSql` line=138
  - `method` `getExpressionName` line=143
  - `method` `nullable` line=151
  - `method` `checkedCastTo` line=172
  - `method` `uncheckedCastTo` line=210
  - `method` `hashCode` line=364
  - `method` `fastChildrenHashCode` line=369
  - `method` `handleDecimalLiteral` line=522
- snippets:
  - lines 120-156: matched method symbol toSql
  - lines 192-228: matched method symbol uncheckedCastTo
  - lines 346-382: matched method symbol hashCode

## Inline snippets

### 1. `regression-test/suites/ddl_p0/test_create_view_nereids.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_create_view_nereids") {
   19:     sql "SET enable_nereids_planner=true;"
   20:     sql "SET enable_fallback_to_original_planner=false;"
   21:     sql """DROP TABLE IF EXISTS count_distinct_nereids"""
   22:     sql """
   23:         CREATE TABLE IF NOT EXISTS count_distinct_nereids
   24:         (
   25:             RQ DATE NOT NULL  COMMENT "日期",
   26:             v1 VARCHAR(100) NOT NULL  COMMENT "字段1",
   27:             v2 VARCHAR(100) NOT NULL  COMMENT "字段2",
   28:             v3 VARCHAR(100) REPLACE_IF_NOT_NULL  COMMENT "字段3"
   29:         )
   30:         AGGREGATE KEY(RQ,v1,v2)
   31:         PARTITION BY RANGE(RQ)
   32:         (
   33:             PARTITION p20220908 VALUES LESS THAN ('2022-09-09')
   34:         )
   35:         DISTRIBUTED BY HASH(v1,v2) BUCKETS 3
   36:         PROPERTIES(
```
Lines 58-94: matched task/root-cause token
```text
   58:         from count_distinct_nereids
   59:         group by RQ
   60:     ) aa
   61:     LEFT JOIN
   62:     (
   63:         select RQ, max(v3) as v3
   64:         from count_distinct_nereids
   65:         group by RQ
   66:     ) bb
   67:     on aa.RQ = bb.RQ;
   68:     """
   69: 
   70:     sql """select * from test_count_distinct_nereids"""
   71:     sql """DROP VIEW IF EXISTS test_count_distinct_nereids"""
   72:     sql """DROP TABLE IF EXISTS count_distinct_nereids"""
   73: 
   74:     sql """DROP TABLE IF EXISTS test_view_t1"""
   75:     sql """
   76:     CREATE TABLE `test_view_t1` (
   77:         k1 int,
   78:         k2 date,
   79:         v1 int
   80:         ) ENGINE=OLAP
   81:         UNIQUE KEY(`k1`,`k2`)
   82:         COMMENT '测试'
   83:         PARTITION BY RANGE(k2) (
   84:         PARTITION p1 VALUES [('2023-07-01'), ('2023-07-10')),
   85:         PARTITION p2 VALUES [('2023-07-11'), ('2023-07-20'))
   86:         )
   87:         DISTRIBUTED BY HASH(`k1`) BUCKETS 3
   88:         PROPERTIES (
   89:             "replication_allocation" = "tag.location.default: 1"
   90:         );"""
   91:     sql """DROP TABLE IF EXISTS test_view_t2"""
   92:     sql """
   93:     CREATE TABLE `test_view_t2` (
   94:         k1 int,
```

### 2. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
Lines 57-93: matched class symbol BaseViewInfo
```text
   57: import org.apache.doris.nereids.trees.plans.logical.LogicalTopN;
   58: import org.apache.doris.nereids.trees.plans.logical.LogicalView;
   59: import org.apache.doris.nereids.trees.plans.logical.LogicalWindow;
   60: import org.apache.doris.nereids.trees.plans.visitor.DefaultPlanVisitor;
   61: import org.apache.doris.nereids.util.Utils;
   62: import org.apache.doris.qe.ConnectContext;
   63: 
   64: import com.google.common.collect.Lists;
   65: import org.antlr.v4.runtime.ParserRuleContext;
   66: import org.antlr.v4.runtime.tree.ParseTree;
   67: import org.antlr.v4.runtime.tree.RuleNode;
   68: import org.apache.commons.lang3.StringUtils;
   69: 
   70: import java.util.List;
   71: import java.util.Map;
   72: import java.util.TreeMap;
   73: 
   74: /** BaseViewInfo */
   75: public class BaseViewInfo {
   76:     protected final TableNameInfo viewName;
   77:     protected LogicalPlan logicalQuery;
   78:     protected final String querySql;
   79:     protected final List<SimpleColumnDefinition> simpleColumnDefinitions;
   80:     protected final List<Column> finalCols = Lists.newArrayList();
   81:     protected Plan analyzedPlan;
   82: 
   83:     public BaseViewInfo(TableNameInfo viewName,
   84:             String querySql, List<SimpleColumnDefinition> simpleColumnDefinitions) {
   85:         this.viewName = viewName;
   86:         this.querySql = querySql;
   87:         this.simpleColumnDefinitions = simpleColumnDefinitions;
   88:     }
   89: 
   90:     protected void analyzeAndFillRewriteSqlMap(String sql, ConnectContext ctx) throws AnalysisException {
   91:         StatementContext stmtCtx = ctx.getStatementContext();
   92:         LogicalPlan parsedViewPlan = new NereidsParser().parseForCreateView(sql);
   93:         logicalQuery = parsedViewPlan;
```
Lines 100-136: matched method symbol rewriteSql
```text
  100:         CascadesContext viewContextForStar = CascadesContext.initContext(
  101:                 stmtCtx, parsedViewPlan, PhysicalProperties.ANY);
  102:         AnalyzerForCreateView analyzerForStar = new AnalyzerForCreateView(viewContextForStar);
  103:         analyzerForStar.analyze();
  104:         analyzedPlan = viewContextForStar.getRewritePlan();
  105:         // Traverse all slots in the plan, and add the slot's location information
  106:         // and the fully qualified replacement string to the indexInSqlToString of the StatementContext.
  107:         analyzedPlan.accept(PlanSlotFinder.INSTANCE, ctx.getStatementContext());
  108:     }
  109: 
  110:     /**
  111:      * Add the full path to the field
  112:      *
  113:      * @param indexStringSqlMap key is the start and end position of the sql substring that needs to be replaced,
  114:      *         and value is the new string used for replacement.
  115:      * @param querySql origin query sql
  116:      * @return sql rewritten sql
  117:      */
  118:     public static String rewriteSql(TreeMap<Pair<Integer, Integer>, String> indexStringSqlMap, String querySql) {
  119:         StringBuilder builder = new StringBuilder();
  120:         int beg = 0;
  121:         for (Map.Entry<Pair<Integer, Integer>, String> entry : indexStringSqlMap.entrySet()) {
  122:             Pair<Integer, Integer> index = entry.getKey();
  123:             builder.append(querySql, beg, index.first);
  124:             builder.append(entry.getValue());
  125:             beg = index.second + 1;
  126:         }
  127:         builder.append(querySql, beg, querySql.length());
  128:         return builder.toString();
  129:     }
  130: 
  131:     protected String rewriteProjectsToUserDefineAlias(String resSql) {
  132:         IndexFinder finder = new IndexFinder();
  133:         ParserRuleContext tree = NereidsParser.toAst(resSql, DorisParser::singleStatement);
  134:         finder.visit(tree);
  135:         if (simpleColumnDefinitions.isEmpty()) {
  136:             return resSql;
```

### 3. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
Lines 34-70: matched class symbol LogicalPlanBuilderForCreateView
```text
   34: import org.apache.doris.nereids.analyzer.UnboundFunction;
   35: import org.apache.doris.nereids.analyzer.UnboundRelation;
   36: import org.apache.doris.nereids.analyzer.UnboundSlot;
   37: import org.apache.doris.nereids.analyzer.UnboundStar;
   38: import org.apache.doris.nereids.trees.expressions.Expression;
   39: import org.apache.doris.nereids.trees.expressions.NamedExpression;
   40: import org.apache.doris.nereids.trees.plans.Plan;
   41: import org.apache.doris.nereids.trees.plans.logical.LogicalPlan;
   42: import org.apache.doris.nereids.trees.plans.logical.LogicalSubQueryAlias;
   43: import org.apache.doris.nereids.util.Utils;
   44: import org.apache.doris.qe.ConnectContext;
   45: 
   46: import com.google.common.collect.ImmutableList;
   47: import org.antlr.v4.runtime.ParserRuleContext;
   48: 
   49: import java.util.Map;
   50: 
   51: /**LogicalPlanBuilderForCreateView*/
   52: public class LogicalPlanBuilderForCreateView extends LogicalPlanBuilder {
   53:     public LogicalPlanBuilderForCreateView(Map<Integer, ParserRuleContext> selectHintMap) {
   54:         super(selectHintMap);
   55:     }
   56: 
   57:     @Override
   58:     protected LogicalPlan withGenerate(LogicalPlan plan, LateralViewContext ctx) {
   59:         ConnectContext.get().getStatementContext().addIndexInSqlToString(
   60:                 Pair.of(ctx.tableName.start.getStartIndex(),
   61:                         ctx.tableName.stop.getStopIndex()),
   62:                 Utils.qualifiedNameWithBackquote(ImmutableList.of(ctx.tableName.getText())));
   63:         for (IdentifierContext colCtx : ctx.columnNames) {
   64:             ConnectContext.get().getStatementContext().addIndexInSqlToString(
   65:                     Pair.of(colCtx.start.getStartIndex(),
   66:                             colCtx.stop.getStopIndex()),
   67:                     Utils.qualifiedNameWithBackquote(ImmutableList.of(colCtx.getText())));
   68:         }
   69:         return super.withGenerate(plan, ctx);
   70:     }
```
Lines 72-108: matched method symbol withTableAlias
```text
   72:     @Override
   73:     public LogicalSubQueryAlias<Plan> visitAliasQuery(AliasQueryContext ctx) {
   74:         ConnectContext.get().getStatementContext().addIndexInSqlToString(
   75:                 Pair.of(ctx.identifier().start.getStartIndex(),
   76:                         ctx.identifier().stop.getStopIndex()),
   77:                 Utils.qualifiedNameWithBackquote(ImmutableList.of(ctx.identifier().getText())));
   78:         if (ctx.columnAliases() != null) {
   79:             for (IdentifierContext colCtx : ctx.columnAliases().identifier()) {
   80:                 ConnectContext.get().getStatementContext().addIndexInSqlToString(
   81:                         Pair.of(colCtx.start.getStartIndex(),
   82:                                 colCtx.stop.getStopIndex()),
   83:                         Utils.qualifiedNameWithBackquote(ImmutableList.of(colCtx.getText())));
   84:             }
   85:         }
   86:         return super.visitAliasQuery(ctx);
   87:     }
   88: 
   89:     @Override
   90:     protected LogicalPlan withTableAlias(LogicalPlan plan, TableAliasContext ctx) {
   91:         if (ctx.strictIdentifier() == null) {
   92:             return plan;
   93:         }
   94:         String alias = ctx.strictIdentifier().getText();
   95:         ConnectContext.get().getStatementContext().addIndexInSqlToString(
   96:                 Pair.of(ctx.strictIdentifier().start.getStartIndex(),
   97:                         ctx.strictIdentifier().stop.getStopIndex()),
   98:                 Utils.qualifiedNameWithBackquote(ImmutableList.of(alias)));
   99:         return super.withTableAlias(plan, ctx);
  100:     }
  101: 
  102:     @Override
  103:     public LogicalPlan visitTableName(TableNameContext ctx) {
  104:         LogicalPlan plan = super.visitTableName(ctx);
  105:         MultipartIdentifierContext identifier = ctx.multipartIdentifier();
  106:         return (LogicalPlan) plan.rewriteDownShortCircuit(node -> {
  107:             if (node instanceof UnboundRelation) {
  108:                 UnboundRelation relation = (UnboundRelation) node;
```

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
Lines 113-149: matched class symbol BindExpression
```text
  113: import org.jetbrains.annotations.NotNull;
  114: 
  115: import java.util.ArrayList;
  116: import java.util.Collection;
  117: import java.util.HashMap;
  118: import java.util.HashSet;
  119: import java.util.List;
  120: import java.util.Map;
  121: import java.util.Optional;
  122: import java.util.Set;
  123: import java.util.function.Consumer;
  124: import java.util.function.Supplier;
  125: import java.util.stream.Collectors;
  126: 
  127: /**
  128:  * BindSlotReference.
  129:  */
  130: @SuppressWarnings("OptionalUsedAsFieldOrParameterType")
  131: public class BindExpression implements AnalysisRuleFactory {
  132:     public static final Logger LOG = LogManager.getLogger(NereidsPlanner.class);
  133: 
  134:     @Override
  135:     public List<Rule> buildRules() {
  136:         /*
  137:          * some rules not only depends on the condition Plan::canBind, for example,
  138:          * BINDING_FILTER_SLOT need transform 'filter(unix_timestamp() > 100)' to
  139:          * 'filter(unix_timestamp() > cast(100 as int))'. there is no any unbound expression
  140:          * in the filter, so the Plan::canBind return false.
  141:          *
  142:          * we need `isAppliedRule` to judge whether a plan is applied to a rule, so need convert
  143:          * the normal rule to `AppliedAwareRule` to read and write the mutable state.
  144:          */
  145:         AppliedAwareRuleCondition ruleCondition = new AppliedAwareRuleCondition() {
  146:             @Override
  147:             protected boolean condition(Rule rule, Plan plan) {
  148:                 if (!rule.getPattern().matchRoot(plan)) {
  149:                     return false;
```
Lines 197-233: matched method symbol bindResultSink
```text
  197:                 // bind callback if not bound or **not run into bind callback yet**.
  198:                 logicalSetOperation().when(LogicalSetOperation::canBind).then(this::bindSetOperation)
  199:             ),
  200:             RuleType.BINDING_GENERATE_SLOT.build(
  201:                 logicalGenerate().when(AbstractPlan::canBind).thenApply(this::bindGenerate)
  202:             ),
  203:             RuleType.BINDING_UNBOUND_TVF_RELATION_FUNCTION.build(
  204:                 unboundTVFRelation().thenApply(this::bindTableValuedFunction)
  205:             ),
  206:             RuleType.BINDING_SUBQUERY_ALIAS_SLOT.build(
  207:                 logicalSubQueryAlias().thenApply(this::bindSubqueryAlias)
  208:             ),
  209:             RuleType.BINDING_RESULT_SINK.build(
  210:                 unboundResultSink().thenApply(this::bindResultSink)
  211:             )
  212:         ).stream().map(ruleCondition).collect(ImmutableList.toImmutableList());
  213:     }
  214: 
  215:     private LogicalResultSink<Plan> bindResultSink(MatchingContext<UnboundResultSink<Plan>> ctx) {
  216:         LogicalSink<Plan> sink = ctx.root;
  217:         if (ctx.connectContext.getState().isQuery()) {
  218:             List<NamedExpression> outputExprs = sink.child().getOutput().stream()
  219:                     .map(NamedExpression.class::cast)
  220:                     .collect(ImmutableList.toImmutableList());
  221:             return new LogicalResultSink<>(outputExprs, sink.child());
  222:         }
  223:         // Should infer column name for expression when query command
  224:         final ImmutableListMultimap.Builder<ExprId, Integer> exprIdToIndexMapBuilder =
  225:                 ImmutableListMultimap.builder();
  226:         List<Slot> childOutput = sink.child().getOutput();
  227:         for (int index = 0; index < childOutput.size(); index++) {
  228:             exprIdToIndexMapBuilder.put(childOutput.get(index).getExprId(), index);
  229:         }
  230:         InferPlanOutputAlias aliasInfer = new InferPlanOutputAlias(childOutput);
  231:         List<NamedExpression> output = aliasInfer.infer(sink.child(), exprIdToIndexMapBuilder.build());
  232:         return new LogicalResultSink<>(output, sink.child());
  233:     }
```

### 5. `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("create_view_star_except_and_cast_to_sql") {
   19:     sql """
   20:          DROP TABLE IF EXISTS mal_old_create_view
   21:         """
   22:     sql """
   23:         create table mal_old_create_view(pk int, a int, b int) distributed by hash(pk) buckets 10
   24:         properties('replication_num' = '1'); 
   25:         """
   26: 
   27:     sql """
   28:         insert into mal_old_create_view values(2,1,3),(1,1,2),(3,5,6),(6,null,6),(4,5,6);
   29:      """
   30:     sql "sync"
   31:     sql "drop view if EXISTS v_mal_old_create_view"
   32: 
   33:     sql "create view v_mal_old_create_view as select * except(a) from mal_old_create_view"
   34: 
   35:     qt_test_select_star_except "select * from v_mal_old_create_view order by pk,b"
   36:     qt_test_select_star_except_sql "show create view v_mal_old_create_view"
```

### 6. `fe/fe-core/src/main/java/org/apache/doris/catalog/Column.java`
Lines 303-339: matched method symbol createChildrenColumn
```text
  303:         this.isAllowNull = column.isAllowNull();
  304:         this.isAutoInc = column.isAutoInc();
  305:         this.defaultValue = column.getDefaultValue();
  306:         this.realDefaultValue = column.realDefaultValue;
  307:         this.defaultValueExprDef = column.defaultValueExprDef;
  308:         this.comment = column.getComment();
  309:         this.stats = column.getStats();
  310:         this.visible = column.visible;
  311:         this.children = column.getChildren();
  312:         this.uniqueId = column.getUniqueId();
  313:         this.defineExpr = column.getDefineExpr();
  314:         this.defineName = column.getRealDefineName();
  315:         this.hasOnUpdateDefaultValue = column.hasOnUpdateDefaultValue;
  316:         this.onUpdateDefaultValueExprDef = column.onUpdateDefaultValueExprDef;
  317:         this.clusterKeyId = column.getClusterKeyId();
  318:         this.generatedColumnInfo = column.generatedColumnInfo;
  319:     }
  320: 
  321:     public void createChildrenColumn(Type type, Column column) {
  322:         if (type.isArrayType()) {
  323:             Column c = new Column(COLUMN_ARRAY_CHILDREN, ((ArrayType) type).getItemType());
  324:             c.setIsAllowNull(((ArrayType) type).getContainsNull());
  325:             column.addChildrenColumn(c);
  326:         } else if (type.isMapType()) {
  327:             Column k = new Column(COLUMN_MAP_KEY, ((MapType) type).getKeyType());
  328:             Column v = new Column(COLUMN_MAP_VALUE, ((MapType) type).getValueType());
  329:             k.setIsAllowNull(((MapType) type).getIsKeyContainsNull());
  330:             v.setIsAllowNull(((MapType) type).getIsValueContainsNull());
  331:             column.addChildrenColumn(k);
  332:             column.addChildrenColumn(v);
  333:         } else if (type.isStructType()) {
  334:             ArrayList<StructField> fields = ((StructType) type).getFields();
  335:             for (StructField field : fields) {
  336:                 Column c = new Column(field.getName(), field.getType());
  337:                 c.setIsAllowNull(field.getContainsNull());
  338:                 column.addChildrenColumn(c);
  339:             }
```
Lines 346-382: matched method symbol getRealDefineName
```text
  346: 
  347:     private void addChildrenColumn(Column column) {
  348:         this.children.add(column);
  349:     }
  350: 
  351:     public void setDefineName(String defineName) {
  352:         this.defineName = defineName;
  353:     }
  354: 
  355:     public String getDefineName() {
  356:         if (defineName != null) {
  357:             return defineName;
  358:         }
  359:         return name;
  360:     }
  361: 
  362:     // In order for the copy constructor to get the real defineName value.
  363:     // getDefineName() cannot meet this requirement
  364:     public String getRealDefineName() {
  365:         return defineName;
  366:     }
  367: 
  368:     public void setName(String newName) {
  369:         this.name = newName;
  370:     }
  371: 
  372:     public String getName() {
  373:         return this.name;
  374:     }
  375: 
  376:     public String getNonShadowName() {
  377:         return removeNamePrefix(name);
  378:     }
  379: 
  380:     public String getNameWithoutMvPrefix() {
  381:         return CreateMaterializedViewStmt.mvColumnBreaker(name);
  382:     }
```

### 7. `regression-test/suites/data_model_p0/duplicate/storage/test_dup_tab_basic_varchar_nullable.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_dup_tab_basic_varchar_nullable") {
   19: 
   20:     def table1 = "test_dup_tab_basic_varchar_nullable_tab"
   21: 
   22:     sql "drop table if exists ${table1}"
   23: 
   24:     sql """
   25:        CREATE TABLE IF NOT EXISTS `${table1}` (
   26:       `city` varchar(20) NULL COMMENT "",
   27:       `name` varchar(20) NULL COMMENT "",
   28:       `addr` varchar(20) NULL COMMENT "",
   29:       `compy` varchar(20) NULL COMMENT ""
   30:     ) ENGINE=OLAP
   31:     DUPLICATE KEY(`city`)
   32:     COMMENT "OLAP"
   33:     DISTRIBUTED BY HASH(`city`) BUCKETS 1
   34:     PROPERTIES (
   35:     "replication_allocation" = "tag.location.default: 1",
   36:     "in_memory" = "false",
```

### 8. `regression-test/suites/query_p0/sql_functions/string_functions/test_code_varchar.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_code_varchar") {
   19:     sql "drop table if exists code_varchar;"
   20:     sql """
   21:         create table code_varchar(rowid int, vc1 varchar(1), vc2 varchar(2),
   22:         vc3 varchar(3),vc4 varchar(4),vc5 varchar(5),vc6 varchar(6),vc7 varchar(7),
   23:         vc8 varchar(8),vc9 varchar(9),vc10 varchar(10),vc11 varchar(11),vc12 varchar(12),
   24:         vc13 varchar(13),vc14 varchar(14),vc15 varchar(15))
   25:         distributed by hash(rowid) buckets 5 properties('replication_num'='1');
   26:     """
   27:     sql """
   28:         insert into code_varchar values(1,'a','ab','abc','abcd','abcde','abcdef','abcdefg','abcdefgh','abcdefghi','abcdefghij','abcdefghijk','abcdefghijkl','abcdefghijklm','abcdefghijklmn','abcdefghijklmno');
   29:     """
   30:     sql """
   31:         insert into code_varchar values(2,'','','','','','','','','','','','','','','');
   32:     """
   33:     sql """
   34:         insert into code_varchar values(3,'b','b','b','b','b','b','b','b','b','b','b','b','b','b','b');
   35:     """
   36:     qt_select_1 """
```
Lines 37-73: matched task/root-cause token
```text
   37:         select vc1, encode_as_smallint(vc1), decode_as_varchar(encode_as_smallint(vc1)) = vc1 from code_varchar order by rowid;
   38:     """
   39:     qt_select_2 """
   40:         select vc2, encode_as_int(vc2), decode_as_varchar(encode_as_int(vc2)) = vc2 from code_varchar order by rowid;
   41:     """
   42:     qt_select_3 """
   43:         select vc3, encode_as_int(vc3), decode_as_varchar(encode_as_int(vc3)) = vc3 from code_varchar order by rowid;
   44:     """
   45:     qt_select_4 """
   46:         select vc4, encode_as_bigint(vc4), decode_as_varchar(encode_as_bigint(vc4)) =vc4 from code_varchar order by rowid;
   47:     """
   48:     qt_select_5 """
   49:         select vc5, encode_as_bigint(vc5), decode_as_varchar(encode_as_bigint(vc5)) = vc5 from code_varchar order by rowid;
   50:     """
   51:     qt_select_6 """
   52:         select vc6, encode_as_bigint(vc6), decode_as_varchar(encode_as_bigint(vc6)) = vc6 from code_varchar order by rowid;
   53:     """
   54:     qt_select_7 """
   55:         select vc7, encode_as_bigint(vc7), decode_as_varchar(encode_as_bigint(vc7)) = vc7 from code_varchar order by rowid;
   56:     """
   57:     qt_select_8 """
   58:         select vc8, encode_as_largeint(vc8), decode_as_varchar(encode_as_largeint(vc8)) = vc8 from code_varchar order by rowid;
   59:     """
   60:     qt_select_9 """
   61:         select vc9, encode_as_largeint(vc9), decode_as_varchar(encode_as_largeint(vc9)) = vc9 from code_varchar order by rowid;
   62:     """
   63:     qt_select_10 """
   64:         select vc10, encode_as_largeint(vc10), decode_as_varchar(encode_as_largeint(vc10)) = vc10 from code_varchar order by rowid;
   65:     """
   66:     qt_select_11 """
   67:         select vc11, encode_as_largeint(vc11), decode_as_varchar(encode_as_largeint(vc11)) = vc11 from code_varchar order by rowid;
   68:     """
   69:     qt_select_12 """
   70:         select vc12, encode_as_largeint(vc12), decode_as_varchar(encode_as_largeint(vc12)) = vc12 from code_varchar order by rowid;
   71:     """
   72:     qt_select_13 """
   73:         select vc13, encode_as_largeint(vc13), decode_as_varchar(encode_as_largeint(vc13)) = vc13 from code_varchar order by rowid;
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
