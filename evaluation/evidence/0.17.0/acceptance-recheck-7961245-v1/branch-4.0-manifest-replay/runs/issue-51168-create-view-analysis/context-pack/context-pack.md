# Doris Agent Context Pack

- Context pack version: `2026-10-27-v1.31-semantic-review-contract`
- Task type: `bugfix`
- Risk level: `medium_high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 70953/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-v017-69490-acceptance.Fo3itG/branch-4.0-manifest-replay/runs/issue-51168-create-view-analysis/context-pack/snippets`

## Task

A Nereids CREATE VIEW with a CTE and SELECT star persists an inner column with an outer qualifier.
CREATE VIEW using a grouped CTE and SELECT star, then query the expanded column
Unknown column in AGGREGATE clause
the persisted view uses correctly scoped expanded expressions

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

### Extracted SQL hints / suite signals
- `create_view_star_except_and_cast_to_sql`
- `test_create_view_nereids`
- `test_show_create_view`
- `create_view_nereids_fix_null`
- `create_view_use_mv`
- `test_create_view_variant_nested_field`
- `bind_view_alias_star_agg`

### Active semantic profiles
- `sql_analysis` weight=`high`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java`
   - Likely production code inferred from selected tests and path semantics.
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
   - Likely production code inferred from selected tests and path semantics.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java` score=`138.0`
  - production expansion path terms: bind, bind_relation, relation | production expansion symbol terms: agg, bind, bind_relation, ddl, relation, view | matched production symbols: BindRelation, doBindRelation, bindWithCurrentDb, bind, makeOlapScan, needGenerateLogicalAggForRandomDistAggTable | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java` score=`126.0`
  - production expansion path terms: bind | production expansion symbol terms: agg, alias, bind, except, relation, star | matched production symbols: BindExpression, bindResultSink, bindSubqueryAlias, bindGenerate, bindSetOperation, bindOneRowRelation | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java` score=`124.5`
  - production expansion path terms: create, view | production expansion symbol terms: agg, alias, create, star, view | matched production symbols: LogicalPlanBuilderForCreateView, withGenerate, visitAliasQuery, withTableAlias, visitStar, isRepeat | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateMaterializedViewCommand.java` score=`124.5`
  - production expansion path terms: create, view | production expansion symbol terms: agg, alias, create, ddl, view | matched production symbols: CreateMaterializedViewCommand, getWhereClauseItemColumn, visitLogicalSubQueryAlias, getAggFunctionFirstParam, validateAggFunnction, getAggTypeFromSlot | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowCreateMaterializedViewCommand.java` score=`115.5`
  - production expansion path terms: create, show, view | production expansion symbol terms: create, show, view | matched production symbols: ShowCreateMaterializedViewCommand, getMetaData, doRun | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowCreateViewCommand.java` score=`115.5`
  - production expansion path terms: create, show, view | production expansion symbol terms: create, show, view | matched production symbols: ShowCreateViewCommand, getMetaData, doRun | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SetPreAggStatus.java` score=`111.0`
  - production expansion path terms: agg | production expansion symbol terms: agg, cast, create, relation | matched production symbols: SetPreAggStatus, PreAggInfoContext, addRelationId, visit, visitLogicalOlapScan, visitLogicalFilter | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/ShowCreateMTMVInfo.java` score=`109.5`
  - production expansion path terms: create, show | production expansion symbol terms: create, ddl, show | matched production symbols: ShowCreateMTMVInfo, getShowResultSet, getMetaData | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewAggregateRule.java` score=`104.0`
  - production expansion path terms: view | production expansion symbol terms: agg, view | matched production symbols: AbstractMaterializedViewAggregateRule, rewriteQueryByView, aggregateRewriteByView, isGroupByEquals | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/SplitAggWithoutDistinct.java` score=`104.0`
  - production expansion path terms: agg | production expansion symbol terms: agg, use | matched production symbols: SplitAggWithoutDistinct, implementOnePhase, shouldUseLocalAgg | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/DistinctAggStrategySelector.java` score=`104.0`
  - production expansion path terms: agg | production expansion symbol terms: agg, use | matched production symbols: DistinctAggStrategySelector, visitLogicalAggregate, shouldUseMultiDistinct | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewRule.java` score=`103.5`
  - production expansion path terms: view | production expansion symbol terms: relation, variant, view | matched production symbols: AbstractMaterializedViewRule, rewriteQueryByViewPreCheck, rewriteQueryByView, extendMappingByVariant, getViewBasedNullRejectSlots, getShuttledRequireNoNullableViewSlots | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java` score=`73.0`
  - production expansion symbol terms: alias, cast, create, show, star, view | matched production symbols: visitCreateScheduledJob, visitCreateMTMV, visitCreateSyncMvCommand, visitDropSyncMv, visitShowCreateMTMV, visitAlterView | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ExpressionAnalyzer.java` score=`73.0`
  - production expansion symbol terms: alias, bind, cast, field, nested, star | matched production symbols: visitUnboundAlias, visitUnboundStar, visitCast, bindQualifiedStar, bindSlotByThisScope, bindExactSlotsByThisScope | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/PlanVisitor.java` score=`73.0`
  - production expansion symbol terms: agg, alias, except, nested, relation, view | matched production symbols: PlanVisitor, visitLogicalRelation, visitPhysicalRelation, visitLogicalPreAggOnHint, visitLogicalExcept, visitLogicalSubQueryAlias | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/glue/translator/PhysicalPlanTranslator.java` score=`65.5`
  - production expansion symbol terms: create, except, nested, relation, use | matched production symbols: visitPhysicalEmptyRelation, translateRuntimeFilter, visitPhysicalOneRowRelation, visitPhysicalTVFRelation, visitPhysicalNestedLoopJoin, visitPhysicalExcept | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/StatementContext.java` score=`63.0`
  - production expansion symbol terms: agg, alias, ddl, relation, use, view | matched production symbols: setHintForcePreAggOn, isHintForcePreAggOn, getAndCacheViewInfo, getMaterializedViewStopwatch, getMaterializedViewRewriteDuration, addMaterializedViewRewriteDuration | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/TableRef.java` score=`58.0`
  - production expansion symbol terms: agg, alias, create, view | matched production symbols: createTupleDescriptor, isForcePreAggOpened, getLateralViewRefs, setLateralViewRefs, getAlias, getAliasAsName | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java` score=`58.0`
  - production expansion symbol terms: agg, create, nested, relation | matched production symbols: LogicalOlapScan, withPreAggStatus, withRelationId, getPreAggStatus, getQualifierWithRelationId, isPreAggStatusUnSet | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/CommandVisitor.java` score=`58.0`
  - production expansion symbol terms: cast, create, show, view | matched production symbols: visitCreatePolicyCommand, visitCreateDictionaryCommand, visitCreateEncryptKeyCommand, visitCreateFunctionCommand, visitCreateTableCommand, visitCreateMTMVCommand | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/analysis/AggregateInfo.java` score=`51.0`
  - production expansion symbol terms: agg, create | matched production symbols: AggPhase, create | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/NormalizeAggregate.java` score=`51.0`
  - production expansion symbol terms: agg, alias | matched production symbols: normalizeAgg, getExistsAlias, normalizeAggFuncChildren | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SplitMultiDistinctStrategy.java` score=`51.0`
  - production expansion symbol terms: agg, alias | matched production symbols: rewrite, buildOtherAggFuncAggregate, collectDistinctAndNonDistinctFunctions, constructProject | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/algebra/Aggregate.java` score=`51.0`
  - production expansion symbol terms: agg, use | matched production symbols: mustUseMultiDistinctAgg | FE Nereids rule/planner semantic supporting surface

#### low_confidence_be_runtime
- None

#### excluded
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/PercentileApprox.java` score=`-23.0`
  - production expansion path terms: agg | approx_count_distinct downgraded because task asks for exact count distinct | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/agg/PercentileApproxWeighted.java` score=`-23.0`
  - production expansion path terms: agg | approx_count_distinct downgraded because task asks for exact count distinct | semantic supporting candidate

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`

### Deferred BE candidates
- None

## Context files

### 1. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
- score: `277.0` bucket=`primary` priority=`high` source=`heuristic+root-cause+test-to-production-expansion`
- reason: Nereids module inferred. | Declarative production candidate from create_view_sql_rewrite. | test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: bind | production expansion symbol terms: agg, alias, bind, except, relation, star | matched production symbols: BindExpression, bindResultSink, bindSubqueryAlias, bindGenerate, bindSetOperation, bindOneRowRelation | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: agg, aggregate, alias, analysis, analyzer, bind, check, except, expressions, nereids | semantic path term:analysis | semantic path term:bind | semantic symbol term:analyze,bind,rewrite,slot,star
- matched terms: `agg`, `aggregate`, `alias`, `analysis`, `analyzer`, `bind`, `check`, `except`, `expressions`, `fe`, `nereids`, `plan`
- relevant symbols:
  - `class` `BindExpression` line=139
  - `method` `buildRules` line=143
  - `method` `condition` line=155
  - `method` `bindResultSink` line=238
  - `method` `bindSubqueryAlias` line=258
  - `method` `bindGenerate` line=262
  - `method` `bindSetOperation` line=331
  - `method` `bindOneRowRelation` line=371
- snippets:
  - lines 121-157: matched class symbol BindExpression
  - lines 220-256: matched method symbol bindResultSink
  - lines 313-349: matched method symbol bindSetOperation

### 2. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
- score: `260.0` bucket=`primary` priority=`high` source=`heuristic+root-cause+test-to-production-expansion`
- reason: Nereids module inferred. | Declarative production candidate from create_view_sql_rewrite. | test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: create, view | production expansion symbol terms: agg, alias, create, star, view | matched production symbols: LogicalPlanBuilderForCreateView, withGenerate, visitAliasQuery, withTableAlias, visitStar, isRepeat | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: agg, alias, clause, column, create, nereids, plan, query, star, view | semantic path term:parser | semantic path term:view | semantic symbol term:star
- matched terms: `agg`, `alias`, `clause`, `column`, `create`, `fe`, `nereids`, `plan`, `query`, `star`, `view`
- relevant symbols:
  - `class` `LogicalPlanBuilderForCreateView` line=52
  - `method` `withGenerate` line=58
  - `method` `visitAliasQuery` line=73
  - `method` `withTableAlias` line=90
  - `method` `visitTableName` line=103
  - `method` `visitStar` line=117
  - `method` `visitColumnReference` line=156
  - `method` `isRepeat` line=162
- snippets:
  - lines 34-70: matched class symbol LogicalPlanBuilderForCreateView
  - lines 72-108: matched method symbol withTableAlias
  - lines 138-167: matched method symbol visitColumnReference

### 3. `regression-test/suites/ddl_p0/create_view_nereids/test_create_view_nereids.groovy`
- score: `144.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL regression validation is required for optimizer/query correctness. | Executable declarative test candidate from create_view_sql_rewrite. | Token overlap: create, create_view_nereids, ddl, ddl_p0, groovy, nereids, regression, regression_test_suites_ddl_p0_create_view_nereids_test_create_view_nereids_groovy, suites, test_create_view_nereids | semantic path term:create_view | semantic path term:view
- matched terms: `create`, `create_view_nereids`, `ddl`, `ddl_p0`, `groovy`, `nereids`, `p0`, `regression`, `regression_test_suites_ddl_p0_create_view_nereids_test_create_view_nereids_groovy`, `suites`, `test_create_view_nereids`, `view`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 59-95: matched task/root-cause token
  - lines 104-140: matched task/root-cause token

### 4. `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
- score: `144.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL regression validation is required for optimizer/query correctness. | Executable declarative test candidate from create_view_sql_rewrite. | Token overlap: cast, create, create_view_star_except_and_cast_to_sql, except, groovy, regression, regression_test_suites_view_p0_create_view_star_except_and_cast_to_sql_groovy, sql, star, suites | semantic path term:create_view | semantic path term:view
- matched terms: `cast`, `create`, `create_view_star_except_and_cast_to_sql`, `except`, `groovy`, `p0`, `regression`, `regression_test_suites_view_p0_create_view_star_except_and_cast_to_sql_groovy`, `sql`, `star`, `suites`, `view`
- snippets:
  - lines 14-36: matched task/root-cause token

### 5. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
- score: `134.0` bucket=`primary` priority=`high` source=`heuristic+root-cause`
- reason: Nereids module inferred. | Declarative production candidate from create_view_sql_rewrite. | Token overlap: aggregate, alias, analysis, analyzer, bind_relation, check, clause, column, create, cte | semantic path term:view | semantic symbol term:analyze,rewrite,slot
- matched terms: `aggregate`, `alias`, `analysis`, `analyzer`, `bind_relation`, `check`, `clause`, `column`, `create`, `cte`, `fe`, `nereids`
- relevant symbols:
  - `class` `BaseViewInfo` line=88
  - `method` `analyzeAndFillRewriteSqlMap` line=103
  - `method` `rewriteSql` line=128
  - `method` `rewriteProjectsToUserDefineAlias` line=141
  - `method` `createFinalCols` line=168
  - `method` `visitCte` line=234
  - `method` `visitSelectColumnClause` line=239
  - `class` `AnalyzerForCreateView` line=262
- snippets:
  - lines 70-106: matched class symbol BaseViewInfo
  - lines 110-146: matched method symbol rewriteSql
  - lines 150-186: matched method symbol createFinalCols

### 6. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java`
- score: `229.0` bucket=`primary` priority=`high` source=`heuristic+test-to-production-expansion`
- reason: Nereids module inferred. | test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: bind, bind_relation, relation | production expansion symbol terms: agg, bind, bind_relation, ddl, relation, view | matched production symbols: BindRelation, doBindRelation, bindWithCurrentDb, bind, makeOlapScan, needGenerateLogicalAggForRandomDistAggTable | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: agg, analysis, bind, bind_relation, check, column, ddl, nereids, plan, qualifier | semantic path term:analysis | semantic path term:bind | semantic symbol term:analyze,bind,qualifier,slot
- matched terms: `agg`, `analysis`, `bind`, `bind_relation`, `check`, `column`, `ddl`, `fe`, `nereids`, `plan`, `qualifier`, `relation`
- relevant symbols:
  - `class` `BindRelation` line=119
  - `method` `doBindRelation` line=136
  - `method` `bindWithCurrentDb` line=157
  - `method` `bind` line=188
  - `method` `makeOlapScan` line=196
  - `method` `needGenerateLogicalAggForRandomDistAggTable` line=249
  - `method` `preAggForRandomDistribution` line=269
  - `method` `generateAggFunction` line=317
- snippets:
  - lines 101-137: matched class symbol BindRelation
  - lines 139-175: matched method symbol bindWithCurrentDb
  - lines 178-214: matched method symbol makeOlapScan

### 7. `regression-test/suites/ddl_p0/create_view_nereids/create_view_nereids_fix_null.groovy`
- score: `92.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | Token overlap: create, create_view_nereids, create_view_nereids_fix_null, ddl, ddl_p0, fix, groovy, nereids, regression, regression_test_suites_ddl_p0_create_view_nereids_create_view_nereids_fix_null_groovy | semantic path term:create_view | semantic path term:view
- matched terms: `create`, `create_view_nereids`, `create_view_nereids_fix_null`, `ddl`, `ddl_p0`, `fix`, `groovy`, `nereids`, `p0`, `regression`, `regression_test_suites_ddl_p0_create_view_nereids_create_view_nereids_fix_null_groovy`, `suites`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 38-57: matched task/root-cause token

### 8. `regression-test/suites/ddl_p0/create_view_nereids/create_view_use_mv.groovy`
- score: `92.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | Token overlap: create, create_view_nereids, create_view_use_mv, ddl, ddl_p0, groovy, nereids, regression, regression_test_suites_ddl_p0_create_view_nereids_create_view_use_mv_groovy, suites | semantic path term:create_view | semantic path term:view
- matched terms: `create`, `create_view_nereids`, `create_view_use_mv`, `ddl`, `ddl_p0`, `groovy`, `mv`, `nereids`, `p0`, `regression`, `regression_test_suites_ddl_p0_create_view_nereids_create_view_use_mv_groovy`, `suites`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 46-82: matched task/root-cause token

### 9. `regression-test/suites/ddl_p0/create_view_nereids/test_create_view_variant_nested_field.groovy`
- score: `92.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | Token overlap: create, create_view_nereids, create_view_variant_nested_field, ddl, ddl_p0, field, groovy, nereids, nested, regression | semantic path term:create_view | semantic path term:view
- matched terms: `create`, `create_view_nereids`, `create_view_variant_nested_field`, `ddl`, `ddl_p0`, `field`, `groovy`, `nereids`, `nested`, `p0`, `regression`, `regression_test_suites_ddl_p0_create_view_nereids_test_create_view_variant_nested_field_groovy`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 51-87: matched task/root-cause token

### 10. `regression-test/suites/nereids_p0/show/test_show_create_view.groovy`
- score: `92.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | Token overlap: create, groovy, nereids, nereids_p0, regression, regression_test_suites_nereids_p0_show_test_show_create_view_groovy, show, show_create_view, suites, test_show_create_view | semantic path term:create_view | semantic path term:view
- matched terms: `create`, `groovy`, `nereids`, `nereids_p0`, `p0`, `regression`, `regression_test_suites_nereids_p0_show_test_show_create_view_groovy`, `show`, `show_create_view`, `suites`, `test_show_create_view`, `view`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 37-73: matched task/root-cause token

### 11. `regression-test/suites/nereids_rules_p0/bind_relation/bind_view_alias_star_agg.groovy`
- score: `92.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | Token overlap: agg, alias, bind, bind_relation, bind_view_alias_star_agg, groovy, nereids, nereids_rules_p0, regression, regression_test_suites_nereids_rules_p0_bind_relation_bind_view_alias_star_agg_groovy | semantic path term:bind | semantic path term:view
- matched terms: `agg`, `alias`, `bind`, `bind_relation`, `bind_view_alias_star_agg`, `groovy`, `nereids`, `nereids_rules_p0`, `p0`, `regression`, `regression_test_suites_nereids_rules_p0_bind_relation_bind_view_alias_star_agg_groovy`, `relation`
- snippets:
  - lines 14-36: matched task/root-cause token

## Inline snippets

### 1. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
Lines 121-157: matched class symbol BindExpression
```text
  121: import org.jetbrains.annotations.NotNull;
  122: 
  123: import java.util.ArrayList;
  124: import java.util.Collection;
  125: import java.util.HashMap;
  126: import java.util.HashSet;
  127: import java.util.List;
  128: import java.util.Map;
  129: import java.util.Optional;
  130: import java.util.Set;
  131: import java.util.function.Consumer;
  132: import java.util.function.Supplier;
  133: import java.util.stream.Collectors;
  134: 
  135: /**
  136:  * BindSlotReference.
  137:  */
  138: @SuppressWarnings("OptionalUsedAsFieldOrParameterType")
  139: public class BindExpression implements AnalysisRuleFactory {
  140:     public static final Logger LOG = LogManager.getLogger(BindExpression.class);
  141: 
  142:     @Override
  143:     public List<Rule> buildRules() {
  144:         /*
  145:          * some rules not only depends on the condition Plan::canBind, for example,
  146:          * BINDING_FILTER_SLOT need transform 'filter(unix_timestamp() > 100)' to
  147:          * 'filter(unix_timestamp() > cast(100 as int))'. there is no any unbound expression
  148:          * in the filter, so the Plan::canBind return false.
  149:          *
  150:          * we need `isAppliedRule` to judge whether a plan is applied to a rule, so need convert
  151:          * the normal rule to `AppliedAwareRule` to read and write the mutable state.
  152:          */
  153:         AppliedAwareRuleCondition ruleCondition = new AppliedAwareRuleCondition() {
  154:             @Override
  155:             protected boolean condition(Rule rule, Plan plan) {
  156:                 if (!rule.getPattern().matchRoot(plan)) {
  157:                     return false;
```
Lines 220-256: matched method symbol bindResultSink
```text
  220:                 // bind callback if not bound or **not run into bind callback yet**.
  221:                 logicalSetOperation().then(this::bindSetOperation)
  222:             ),
  223:             RuleType.BINDING_GENERATE_SLOT.build(
  224:                 logicalGenerate().thenApply(this::bindGenerate)
  225:             ),
  226:             RuleType.BINDING_UNBOUND_TVF_RELATION_FUNCTION.build(
  227:                 unboundTVFRelation().thenApply(this::bindTableValuedFunction)
  228:             ),
  229:             RuleType.BINDING_SUBQUERY_ALIAS_SLOT.build(
  230:                 logicalSubQueryAlias().thenApply(this::bindSubqueryAlias)
  231:             ),
  232:             RuleType.BINDING_RESULT_SINK.build(
  233:                 unboundResultSink().thenApply(this::bindResultSink)
  234:             )
  235:         ).stream().map(ruleCondition).collect(ImmutableList.toImmutableList());
  236:     }
  237: 
  238:     private LogicalResultSink<Plan> bindResultSink(MatchingContext<UnboundResultSink<Plan>> ctx) {
  239:         LogicalSink<Plan> sink = ctx.root;
  240:         if (ctx.connectContext.getState().isQuery()) {
  241:             List<NamedExpression> outputExprs = sink.child().getOutput().stream()
  242:                     .map(NamedExpression.class::cast)
  243:                     .collect(ImmutableList.toImmutableList());
  244:             return new LogicalResultSink<>(outputExprs, sink.child());
  245:         }
  246:         // Should infer column name for expression when query command
  247:         final ImmutableListMultimap.Builder<ExprId, Integer> exprIdToIndexMapBuilder =
  248:                 ImmutableListMultimap.builder();
  249:         List<Slot> childOutput = sink.child().getOutput();
  250:         for (int index = 0; index < childOutput.size(); index++) {
  251:             exprIdToIndexMapBuilder.put(childOutput.get(index).getExprId(), index);
  252:         }
  253:         InferPlanOutputAlias aliasInfer = new InferPlanOutputAlias(childOutput);
  254:         List<NamedExpression> output = aliasInfer.infer(sink.child(), exprIdToIndexMapBuilder.build());
  255:         return new LogicalResultSink<>(output, sink.child());
  256:     }
```

### 2. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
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

### 3. `regression-test/suites/ddl_p0/create_view_nereids/test_create_view_nereids.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("test_create_view_nereids") {
   19:     sql "SET enable_nereids_planner=true;"
   20:     sql "SET enable_fallback_to_original_planner=false;"
   21:     sql "SET enable_unicode_name_support=true;"
   22:     sql """DROP TABLE IF EXISTS count_distinct_nereids"""
   23:     sql """
   24:         CREATE TABLE IF NOT EXISTS count_distinct_nereids
   25:         (
   26:             RQ DATE NOT NULL  COMMENT "日期",
   27:             v1 VARCHAR(100) NOT NULL  COMMENT "字段1",
   28:             v2 VARCHAR(100) NOT NULL  COMMENT "字段2",
   29:             v3 VARCHAR(100) REPLACE_IF_NOT_NULL  COMMENT "字段3"
   30:         )
   31:         AGGREGATE KEY(RQ,v1,v2)
   32:         PARTITION BY RANGE(RQ)
   33:         (
   34:             PARTITION p20220908 VALUES LESS THAN ('2022-09-09')
   35:         )
   36:         DISTRIBUTED BY HASH(v1,v2) BUCKETS 3
```
Lines 59-95: matched task/root-cause token
```text
   59:         from count_distinct_nereids
   60:         group by RQ
   61:     ) aa
   62:     LEFT JOIN
   63:     (
   64:         select RQ, max(v3) as v3
   65:         from count_distinct_nereids
   66:         group by RQ
   67:     ) bb
   68:     on aa.RQ = bb.RQ;
   69:     """
   70: 
   71:     sql """select * from test_count_distinct_nereids"""
   72:     sql """DROP VIEW IF EXISTS test_count_distinct_nereids"""
   73:     sql """DROP TABLE IF EXISTS count_distinct_nereids"""
   74: 
   75:     sql """DROP TABLE IF EXISTS test_view_t1"""
   76:     sql """
   77:     CREATE TABLE `test_view_t1` (
   78:         k1 int,
   79:         k2 date,
   80:         v1 int
   81:         ) ENGINE=OLAP
   82:         UNIQUE KEY(`k1`,`k2`)
   83:         COMMENT '测试'
   84:         PARTITION BY RANGE(k2) (
   85:         PARTITION p1 VALUES [('2023-07-01'), ('2023-07-10')),
   86:         PARTITION p2 VALUES [('2023-07-11'), ('2023-07-20'))
   87:         )
   88:         DISTRIBUTED BY HASH(`k1`) BUCKETS 3
   89:         PROPERTIES (
   90:             "replication_allocation" = "tag.location.default: 1"
   91:         );"""
   92:     sql """DROP TABLE IF EXISTS test_view_t2"""
   93:     sql """
   94:     CREATE TABLE `test_view_t2` (
   95:         k1 int,
```

### 4. `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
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

### 5. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
Lines 70-106: matched class symbol BaseViewInfo
```text
   70: import org.apache.doris.nereids.util.TypeCoercionUtils;
   71: import org.apache.doris.nereids.util.Utils;
   72: import org.apache.doris.qe.ConnectContext;
   73: 
   74: import com.google.common.collect.ImmutableSet;
   75: import com.google.common.collect.Lists;
   76: import com.google.common.collect.Sets;
   77: import org.antlr.v4.runtime.ParserRuleContext;
   78: import org.antlr.v4.runtime.tree.ParseTree;
   79: import org.antlr.v4.runtime.tree.RuleNode;
   80: import org.apache.commons.lang3.StringUtils;
   81: 
   82: import java.util.List;
   83: import java.util.Map;
   84: import java.util.Set;
   85: import java.util.TreeMap;
   86: 
   87: /** BaseViewInfo */
   88: public class BaseViewInfo {
   89:     protected final TableNameInfo viewName;
   90:     protected LogicalPlan logicalQuery;
   91:     protected final String querySql;
   92:     protected final List<SimpleColumnDefinition> simpleColumnDefinitions;
   93:     protected final List<Column> finalCols = Lists.newArrayList();
   94:     protected Plan analyzedPlan;
   95: 
   96:     public BaseViewInfo(TableNameInfo viewName,
   97:             String querySql, List<SimpleColumnDefinition> simpleColumnDefinitions) {
   98:         this.viewName = viewName;
   99:         this.querySql = querySql;
  100:         this.simpleColumnDefinitions = simpleColumnDefinitions;
  101:     }
  102: 
  103:     protected void analyzeAndFillRewriteSqlMap(String sql, ConnectContext ctx) throws AnalysisException {
  104:         StatementContext stmtCtx = ctx.getStatementContext();
  105:         LogicalPlan parsedViewPlan = new NereidsParser().parseForCreateView(sql);
  106:         logicalQuery = parsedViewPlan;
```
Lines 110-146: matched method symbol rewriteSql
```text
  110:         CascadesContext viewContextForStar = CascadesContext.initContext(
  111:                 stmtCtx, parsedViewPlan, PhysicalProperties.ANY);
  112:         AnalyzerForCreateView analyzerForStar = new AnalyzerForCreateView(viewContextForStar);
  113:         analyzerForStar.analyze();
  114:         analyzedPlan = viewContextForStar.getRewritePlan();
  115:         // Traverse all slots in the plan, and add the slot's location information
  116:         // and the fully qualified replacement string to the indexInSqlToString of the StatementContext.
  117:         analyzedPlan.accept(PlanSlotFinder.INSTANCE, ctx.getStatementContext());
  118:     }
  119: 
  120:     /**
  121:      * Add the full path to the field
  122:      *
  123:      * @param indexStringSqlMap key is the start and end position of the sql substring that needs to be replaced,
  124:      *         and value is the new string used for replacement.
  125:      * @param querySql origin query sql
  126:      * @return sql rewritten sql
  127:      */
  128:     public static String rewriteSql(TreeMap<Pair<Integer, Integer>, String> indexStringSqlMap, String querySql) {
  129:         StringBuilder builder = new StringBuilder();
  130:         int beg = 0;
  131:         for (Map.Entry<Pair<Integer, Integer>, String> entry : indexStringSqlMap.entrySet()) {
  132:             Pair<Integer, Integer> index = entry.getKey();
  133:             builder.append(querySql, beg, index.first);
  134:             builder.append(entry.getValue());
  135:             beg = index.second + 1;
  136:         }
  137:         builder.append(querySql, beg, querySql.length());
  138:         return builder.toString();
  139:     }
  140: 
  141:     protected String rewriteProjectsToUserDefineAlias(String resSql) {
  142:         IndexFinder finder = new IndexFinder();
  143:         ParserRuleContext tree = NereidsParser.toAst(resSql, DorisParser::singleStatement);
  144:         finder.visit(tree);
  145:         if (simpleColumnDefinitions.isEmpty()) {
  146:             return resSql;
```

### 6. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java`
Lines 101-137: matched class symbol BindRelation
```text
  101: import org.apache.doris.qe.ConnectContext;
  102: 
  103: import com.google.common.base.Preconditions;
  104: import com.google.common.collect.ImmutableList;
  105: import com.google.common.collect.ImmutableSet;
  106: import com.google.common.collect.Lists;
  107: import org.apache.commons.collections4.CollectionUtils;
  108: import org.apache.logging.log4j.LogManager;
  109: import org.apache.logging.log4j.Logger;
  110: 
  111: import java.util.ArrayList;
  112: import java.util.List;
  113: import java.util.Map;
  114: import java.util.Optional;
  115: 
  116: /**
  117:  * Rule to bind relations in query plan.
  118:  */
  119: public class BindRelation extends OneAnalysisRuleFactory {
  120:     private static final Logger LOG = LogManager.getLogger(StatementContext.class);
  121: 
  122:     @Override
  123:     public Rule build() {
  124:         return unboundRelation().thenApply(ctx -> {
  125:             Plan plan = doBindRelation(ctx);
  126:             if (!(plan instanceof Unbound) && plan instanceof Relation) {
  127:                 // init output and allocate slot id immediately, so that the slot id increase
  128:                 // in the order in which the table appears.
  129:                 LogicalProperties logicalProperties = plan.getLogicalProperties();
  130:                 logicalProperties.getOutput();
  131:             }
  132:             return plan;
  133:         }).toRule(RuleType.BINDING_RELATION);
  134:     }
  135: 
  136:     private Plan doBindRelation(MatchingContext<UnboundRelation> ctx) {
  137:         List<String> nameParts = ctx.root.getNameParts();
```
Lines 139-175: matched method symbol bindWithCurrentDb
```text
  139:             case 1: {
  140:                 // table
  141:                 // Use current database name from catalog.
  142:                 return bindWithCurrentDb(ctx.cascadesContext, ctx.root);
  143:             }
  144:             case 2:
  145:                 // db.table
  146:                 // Use database name from table name parts.
  147:             case 3: {
  148:                 // catalog.db.table
  149:                 // Use catalog and database name from name parts.
  150:                 return bind(ctx.cascadesContext, ctx.root);
  151:             }
  152:             default:
  153:                 throw new IllegalStateException("Table name [" + ctx.root.getTableName() + "] is invalid.");
  154:         }
  155:     }
  156: 
  157:     private LogicalPlan bindWithCurrentDb(CascadesContext cascadesContext, UnboundRelation unboundRelation) {
  158:         String tableName = unboundRelation.getNameParts().get(0);
  159:         // check if it is a CTE's name
  160:         CTEContext cteContext = cascadesContext.getCteContext().findCTEContext(tableName).orElse(null);
  161:         if (cteContext != null) {
  162:             Optional<LogicalPlan> analyzedCte = cteContext.getAnalyzedCTEPlan(tableName);
  163:             if (analyzedCte.isPresent()) {
  164:                 LogicalCTEConsumer consumer = new LogicalCTEConsumer(unboundRelation.getRelationId(),
  165:                         cteContext.getCteId(), tableName, analyzedCte.get());
  166:                 if (cascadesContext.isLeadingJoin()) {
  167:                     LeadingHint leading = (LeadingHint) cascadesContext.getHintMap().get("Leading");
  168:                     leading.putRelationIdAndTableName(Pair.of(consumer.getRelationId(), tableName));
  169:                     leading.getRelationIdToScanMap().put(consumer.getRelationId(), consumer);
  170:                 }
  171:                 return consumer;
  172:             }
  173:         }
  174:         List<String> tableQualifier = RelationUtil.getQualifierName(
  175:                 cascadesContext.getConnectContext(), unboundRelation.getNameParts());
```

### 7. `regression-test/suites/ddl_p0/create_view_nereids/create_view_nereids_fix_null.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("create_view_nereids_fix_null") {
   19:     sql "drop view if exists test_null"
   20:     sql "CREATE VIEW test_null COMMENT '测试null类型' AS SELECT  NULL AS `col1`; "
   21:     def res = sql "desc test_null"
   22:     mustContain(res[0][1], "tinyint")
   23: 
   24:     sql "drop view if exists test_null_array"
   25:     sql "CREATE VIEW test_null_array COMMENT '测试null类型' AS SELECT  [NULL, NULL] AS `col1`; "
   26:     def res2 = sql "desc test_null_array"
   27:     mustContain(res2[0][1], "array<tinyint>")
   28:     mustContain(res2[0][2], "No")
   29: 
   30:     String s3_endpoint = getS3Endpoint()
   31:     logger.info("s3_endpoint: " + s3_endpoint)
   32:     String bucket = getS3BucketName()
   33:     logger.info("bucket: " + bucket)
   34:     String driver_url = "https://${bucket}.${s3_endpoint}/regression/jdbc_driver/mysql-connector-j-8.4.0.jar"
   35:     String dbname = context.config.getDbNameByFile(context.file)
   36:     String jdbcUrl = context.config.jdbcUrl
```
Lines 38-57: matched task/root-cause token
```text
   38:     logger.info("jdbcUser: " + jdbcUser)
   39:     String jdbcPassword = context.config.jdbcPassword
   40:     logger.info("jdbcPassword: " + jdbcPassword)
   41:     sql "drop catalog if exists create_view_nereids_fix_null_catalog"
   42:     sql """
   43:         CREATE CATALOG create_view_nereids_fix_null_catalog PROPERTIES (
   44:          "type"="jdbc",
   45:          "user"="${jdbcUser}",
   46:          "password"="${jdbcPassword}",
   47:          "jdbc_url"="${jdbcUrl}",
   48:          "driver_url"="${driver_url}",
   49:          "driver_class"="com.mysql.cj.jdbc.Driver"
   50:         );
   51:     """
   52:     sql "switch create_view_nereids_fix_null_catalog"
   53:     sql "use ${dbname}"
   54:     qt_test_null "select * from test_null"
   55:     qt_test_null_array "select * from test_null_array"
   56:     sql "drop catalog create_view_nereids_fix_null_catalog;"
   57: }
```

### 8. `regression-test/suites/ddl_p0/create_view_nereids/create_view_use_mv.groovy`
Lines 14-36: matched task/root-cause token
```text
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: suite("create_view_use_mv") {
   19:     sql "drop table if exists orders"
   20:     sql """create table orders ( o_orderkey bigint null, o_custkey int null, o_orderstatus varchar(1) null,
   21:             o_totalprice decimal(15,2) null, o_orderpriority varchar(15) null, o_clerk varchar(15) null, o_shippriority int null,
   22:             o_comment varchar(79) null, o_orderdate date not null) engine=olap duplicate key(o_orderkey,o_custkey)
   23:     comment 'olap' distributed by hash(o_orderkey) buckets 96 properties("replication_num"="1")"""
   24: 
   25:     sql "drop table if exists lineitem"
   26:     sql """create table lineitem (
   27:             l_orderkey bigint null, l_linenumber int null, l_partkey int null, l_suppkey int null, l_quantity decimal(15,2) null,l_extendedprice decimal(15,2) null,
   28:             l_discount decimal(15,2) null, l_tax decimal(15,2) null, l_returnflag varchar(1) null, l_linestatus varchar(1) null, l_commitdate date null, l_receiptdate date null,
   29:             l_shipnstruct varchar(25) null, l_shipmode varchar(10) null, l_comment varchar(44) null,l_shipdate date not null) engine=olap
   30:     duplicate key(l_orderkey, l_linenumber,l_partkey, l_suppkey)
   31:     distributed by hash(l_orderkey) buckets 96
   32:     properties("replication_num"="1");"""
   33: 
   34:     sql """insert into orders values (null, 1, 'k', 99.5, 'a', 'b', 1, 'yy', '2023-10-17'),(1, null, 'o', 109.2, 'c','d',2, 'mm', '2023-10-17'),
   35:     (3, 3, null, 99.5, 'a', 'b', 1, 'yy', '2023-10-19'),
   36:     (1, 2, 'o', null, 'a', 'b', 1, 'yy', '2023-10-20'),
```
Lines 46-82: matched task/root-cause token
```text
   46:     (1, 2, 3, null, 5.5, 6.5, 7.5, 8.5, 'o', 'k', '2023-10-17', '2023-10-17', 'a', 'b', 'yyyyyyyyy', '2023-10-17'),
   47:     (2, 3, 2, 1, 5.5, 6.5, 7.5, 8.5, 'o', 'k', null, '2023-10-18', 'a', 'b', 'yyyyyyyyy', '2023-10-18'),
   48:     (3, 1, 1, 2, 7.5, 8.5, 9.5, 10.5, 'k', 'o', '2023-10-19', null, 'c', 'd', 'xxxxxxxxx', '2023-10-19'),
   49:     (1, 3, 2, 2, 5.5, 6.5, 7.5, 8.5, 'o', 'k', '2023-10-17', '2023-10-17', 'a', 'b', 'yyyyyyyyy', '2023-10-17');"""
   50: 
   51:     create_sync_mv(context.dbName, "orders", "t_mv_mv", """
   52:     select
   53:     o_orderkey as a1,
   54:     sum(o_totalprice) as sum_total,
   55:     max(o_totalprice) as max_total,
   56:     min(o_totalprice) as min_total,
   57:     count(*) as count_all,
   58:     bitmap_union(to_bitmap(case when o_shippriority > 1 and o_orderkey IN (1, 3) then o_custkey else null end)) cnt_1,
   59:     bitmap_union(to_bitmap(case when o_shippriority > 2 and o_orderkey IN (2) then o_custkey else null end)) as cnt_2
   60:     from orders group by o_orderkey
   61:     """)
   62: 
   63:     sql "drop view if exists t_mv_v_view"
   64:     sql """CREATE VIEW t_mv_v_view (k1, k2, k3, k4, k5, k6, v1, v2, v3, v4, v5, v6) as
   65:             select `a1` as k1, `sum_total` as k2, `max_total` as k3,
   66:     `min_total` as k4, `count_all` as k5, l_orderkey,
   67:     sum(`a1`) as sum_total,
   68:     max(`a1`) as max_total,
   69:     min(`a1`) as min_total,
   70:     count(`sum_total`) as count_all,
   71:     bitmap_union(to_bitmap(case when a1 > 1 then `sum_total` else null end)) cnt_1,
   72:     bitmap_union(to_bitmap(case when a1 > 2 then `max_total` else null end)) as cnt_2
   73:     from orders index t_mv_mv
   74:     left join lineitem on lineitem.l_orderkey = orders.a1
   75:     group by
   76:     k1, k2, k3, k4, k5, l_orderkey, a1"""
   77:     qt_create_view_from_mv "select * from t_mv_v_view order by 1"
   78: 
   79:     sql "drop view if exists v_for_alter"
   80:     sql "CREATE VIEW v_for_alter AS SELECT * FROM orders"
   81:     sql """ALTER VIEW v_for_alter as
   82:             select `a1` as k1, `sum_total` as k2, `max_total` as k3,
```

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
