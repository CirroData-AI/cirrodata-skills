# Doris Agent Context Pack

- Context pack version: `2026-10-27-v1.31-semantic-review-contract`
- Task type: `bugfix`
- Risk level: `medium_high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 69690/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-v017-69490-acceptance.Fo3itG/branch-4.1-manifest-replay/runs/issue-51168-create-view-analysis/context-pack/snippets`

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
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/EagerAggRewriter.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
   - Likely production code inferred from selected tests and path semantics.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java` score=`138.0`
  - production expansion path terms: bind, bind_relation, relation | production expansion symbol terms: agg, bind, bind_relation, ddl, relation, view | matched production symbols: BindRelation, doBindRelation, bindWithCurrentDb, rejectScanParamsOnCte, bind, makeOlapScan | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/EagerAggRewriter.java` score=`134.0`
  - production expansion path terms: agg | production expansion symbol terms: agg, alias, create, relation, star, use | matched production symbols: EagerAggRewriter, visit, visitLogicalJoin, isPassThroughHeavyJoin, createContextFromProject, canPushThroughProject | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java` score=`126.0`
  - production expansion path terms: bind | production expansion symbol terms: agg, alias, bind, except, relation, star | matched production symbols: BindExpression, bindResultSink, bindSubqueryAlias, bindIcebergDeleteSink, bindIcebergMergeSink, bindGenerate | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java` score=`124.5`
  - production expansion path terms: create, view | production expansion symbol terms: agg, alias, create, star, view | matched production symbols: LogicalPlanBuilderForCreateView, withGenerate, visitAliasQuery, withTableAlias, visitStar, isRepeat | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateMaterializedViewCommand.java` score=`124.5`
  - production expansion path terms: create, view | production expansion symbol terms: agg, alias, create, ddl, view | matched production symbols: CreateMaterializedViewCommand, getWhereClauseItemColumn, visitLogicalSubQueryAlias, getAggFunctionFirstParam, validateAggFunnction, getAggTypeFromSlot | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowCreateMaterializedViewCommand.java` score=`115.5`
  - production expansion path terms: create, show, view | production expansion symbol terms: create, show, view | matched production symbols: ShowCreateMaterializedViewCommand, getMetaData, doRun | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/ShowCreateViewCommand.java` score=`115.5`
  - production expansion path terms: create, show, view | production expansion symbol terms: create, show, view | matched production symbols: ShowCreateViewCommand, getMetaData, doRun | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/ShowCreateMTMVInfo.java` score=`109.5`
  - production expansion path terms: create, show | production expansion symbol terms: create, ddl, show | matched production symbols: ShowCreateMTMVInfo, getShowResultSet, getMetaData | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewAggregateRule.java` score=`104.0`
  - production expansion path terms: view | production expansion symbol terms: agg, view | matched production symbols: AbstractMaterializedViewAggregateRule, rewriteQueryByView, aggregateRewriteByView, isGroupByEquals | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/implementation/SplitAggWithoutDistinct.java` score=`104.0`
  - production expansion path terms: agg | production expansion symbol terms: agg, use | matched production symbols: SplitAggWithoutDistinct, implementOnePhase, shouldUseLocalAgg | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/DistinctAggStrategySelector.java` score=`104.0`
  - production expansion path terms: agg | production expansion symbol terms: agg, use | matched production symbols: DistinctAggStrategySelector, visitLogicalAggregate, shouldUseMultiDistinct | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/PushDownAggContext.java` score=`104.0`
  - production expansion path terms: agg | production expansion symbol terms: agg, alias | matched production symbols: PushDownAggContext, aggFuncAndGroupKeyAllEmpty, getAliasMap, getAggFunctions, withGroupKeys, forOneBranch | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ExpressionAnalyzer.java` score=`73.0`
  - production expansion symbol terms: alias, bind, cast, field, nested, star | matched production symbols: visitUnboundAlias, visitUnboundStar, visitCast, bindQualifiedStar, bindSlotByThisScope, bindExactSlotsByThisScope | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/PlanVisitor.java` score=`73.0`
  - production expansion symbol terms: agg, alias, except, nested, relation, view | matched production symbols: PlanVisitor, visitLogicalRelation, visitPhysicalRelation, visitLogicalPreAggOnHint, visitLogicalExcept, visitLogicalSubQueryAlias | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/glue/translator/PhysicalPlanTranslator.java` score=`65.5`
  - production expansion symbol terms: create, except, nested, relation, use | matched production symbols: visitPhysicalEmptyRelation, translateRuntimeFilter, visitPhysicalOneRowRelation, visitPhysicalTVFRelation, visitPhysicalNestedLoopJoin, visitPhysicalExcept | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java` score=`65.5`
  - production expansion symbol terms: alias, create, show, star, view | matched production symbols: visitCreateScheduledJob, visitCreateMTMV, visitCreateSyncMvCommand, visitDropSyncMv, visitShowCreateMTMV, visitAlterView | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/StatementContext.java` score=`63.0`
  - production expansion symbol terms: agg, alias, ddl, relation, use, view | matched production symbols: setHintForcePreAggOn, isHintForcePreAggOn, getAndCacheViewInfo, getMaterializedViewStopwatch, getMaterializedViewRewriteDuration, addMaterializedViewRewriteDuration | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalOlapScan.java` score=`58.0`
  - production expansion symbol terms: agg, create, nested, relation | matched production symbols: LogicalOlapScan, withPreAggStatus, withRelationId, getPreAggStatus, getQualifierWithRelationId, isPreAggStatusUnSet | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/visitor/CommandVisitor.java` score=`58.0`
  - production expansion symbol terms: cast, create, show, view | matched production symbols: visitCreatePolicyCommand, visitCreateDictionaryCommand, visitCreateEncryptKeyCommand, visitCreateFunctionCommand, visitCreateTableCommand, visitCreateMTMVCommand | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/types/VariantType.java` score=`54.0`
  - production expansion path terms: variant | production expansion symbol terms: cast, field, nested, variant | matched production symbols: VariantType, isInjectiveCastTo, getPredefinedFields, getVariantMaxSubcolumnsCount, getVariantMaxSparseColumnStatisticsSize, getVariantSparseHashShardCount | semantic supporting candidate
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
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/eageraggregation/EagerAggRewriter.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`

### Deferred BE candidates
- None

## Context files

### 1. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
- score: `277.0` bucket=`primary` priority=`high` source=`heuristic+root-cause+test-to-production-expansion`
- reason: Nereids module inferred. | Declarative production candidate from create_view_sql_rewrite. | test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: bind | production expansion symbol terms: agg, alias, bind, except, relation, star | matched production symbols: BindExpression, bindResultSink, bindSubqueryAlias, bindIcebergDeleteSink, bindIcebergMergeSink, bindGenerate | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: agg, aggregate, alias, analysis, analyzer, bind, check, column, except, expressions | semantic path term:analysis | semantic path term:bind | semantic symbol term:analyze,bind,rewrite,slot,star
- matched terms: `agg`, `aggregate`, `alias`, `analysis`, `analyzer`, `bind`, `check`, `column`, `except`, `expressions`, `fe`, `nereids`
- relevant symbols:
  - `class` `BindExpression` line=153
  - `method` `buildRules` line=157
  - `method` `condition` line=169
  - `method` `bindResultSink` line=258
  - `method` `bindSubqueryAlias` line=278
  - `method` `bindIcebergDeleteSink` line=282
  - `method` `bindIcebergMergeSink` line=297
  - `method` `validateIcebergMergeNoLossyCoercion` line=322
- snippets:
  - lines 135-171: matched class symbol BindExpression
  - lines 240-276: matched method symbol bindResultSink
  - lines 279-315: matched method symbol bindIcebergMergeSink

### 2. `regression-test/suites/ddl_p0/create_view_nereids/test_create_view_nereids.groovy`
- score: `144.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL regression validation is required for optimizer/query correctness. | Executable declarative test candidate from create_view_sql_rewrite. | Token overlap: create, create_view_nereids, ddl, ddl_p0, groovy, nereids, regression, regression_test_suites_ddl_p0_create_view_nereids_test_create_view_nereids_groovy, suites, test_create_view_nereids | semantic path term:create_view | semantic path term:view
- matched terms: `create`, `create_view_nereids`, `ddl`, `ddl_p0`, `groovy`, `nereids`, `p0`, `regression`, `regression_test_suites_ddl_p0_create_view_nereids_test_create_view_nereids_groovy`, `suites`, `test_create_view_nereids`, `view`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 59-95: matched task/root-cause token
  - lines 104-140: matched task/root-cause token

### 3. `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
- score: `144.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL regression validation is required for optimizer/query correctness. | Executable declarative test candidate from create_view_sql_rewrite. | Token overlap: cast, create, create_view_star_except_and_cast_to_sql, except, groovy, regression, regression_test_suites_view_p0_create_view_star_except_and_cast_to_sql_groovy, sql, star, suites | semantic path term:create_view | semantic path term:view
- matched terms: `cast`, `create`, `create_view_star_except_and_cast_to_sql`, `except`, `groovy`, `p0`, `regression`, `regression_test_suites_view_p0_create_view_star_except_and_cast_to_sql_groovy`, `sql`, `star`, `suites`, `view`
- snippets:
  - lines 14-36: matched task/root-cause token

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
- score: `134.0` bucket=`primary` priority=`high` source=`heuristic+root-cause`
- reason: Nereids module inferred. | Declarative production candidate from create_view_sql_rewrite. | Token overlap: aggregate, alias, analysis, analyzer, bind_relation, check, clause, column, create, cte | semantic path term:view | semantic symbol term:analyze,rewrite,slot
- matched terms: `aggregate`, `alias`, `analysis`, `analyzer`, `bind_relation`, `check`, `clause`, `column`, `create`, `cte`, `fe`, `nereids`
- relevant symbols:
  - `class` `BaseViewInfo` line=89
  - `method` `analyzeAndFillRewriteSqlMap` line=104
  - `method` `rewriteSql` line=129
  - `method` `rewriteProjectsToUserDefineAlias` line=142
  - `method` `createFinalCols` line=169
  - `method` `visitCte` line=235
  - `method` `visitSelectColumnClause` line=240
  - `class` `AnalyzerForCreateView` line=263
- snippets:
  - lines 71-107: matched class symbol BaseViewInfo
  - lines 111-147: matched method symbol rewriteSql
  - lines 151-187: matched method symbol createFinalCols

### 5. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
- score: `131.0` bucket=`primary` priority=`high` source=`heuristic+root-cause`
- reason: Nereids module inferred. | Declarative production candidate from create_view_sql_rewrite. | Token overlap: agg, alias, clause, column, create, nereids, plan, query, star, view | semantic path term:parser | semantic path term:view | semantic symbol term:star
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

### 6. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java`
- score: `233.0` bucket=`primary` priority=`high` source=`heuristic+test-to-production-expansion`
- reason: Nereids module inferred. | test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: bind, bind_relation, relation | production expansion symbol terms: agg, bind, bind_relation, ddl, relation, view | matched production symbols: BindRelation, doBindRelation, bindWithCurrentDb, rejectScanParamsOnCte, bind, makeOlapScan | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: agg, analysis, bind, bind_relation, check, column, cte, ddl, nereids, plan | semantic path term:analysis | semantic path term:bind | semantic symbol term:analyze,bind,qualifier,slot,star
- matched terms: `agg`, `analysis`, `bind`, `bind_relation`, `check`, `column`, `cte`, `ddl`, `fe`, `nereids`, `plan`, `qualifier`
- relevant symbols:
  - `class` `BindRelation` line=127
  - `method` `doBindRelation` line=144
  - `method` `bindWithCurrentDb` line=165
  - `method` `rejectScanParamsOnCte` line=216
  - `method` `bind` line=223
  - `method` `makeOlapScan` line=231
  - `method` `needGenerateLogicalAggForRandomDistAggTable` line=284
  - `method` `preAggForRandomDistribution` line=304
- snippets:
  - lines 109-145: matched class symbol BindRelation
  - lines 147-183: matched method symbol bindWithCurrentDb
  - lines 198-234: matched method symbol rejectScanParamsOnCte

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
Lines 135-171: matched class symbol BindExpression
```text
  135: import org.jetbrains.annotations.NotNull;
  136: 
  137: import java.util.ArrayList;
  138: import java.util.Collection;
  139: import java.util.HashMap;
  140: import java.util.HashSet;
  141: import java.util.List;
  142: import java.util.Map;
  143: import java.util.Optional;
  144: import java.util.Set;
  145: import java.util.function.Consumer;
  146: import java.util.function.Supplier;
  147: import java.util.stream.Collectors;
  148: 
  149: /**
  150:  * BindSlotReference.
  151:  */
  152: @SuppressWarnings("OptionalUsedAsFieldOrParameterType")
  153: public class BindExpression implements AnalysisRuleFactory {
  154:     public static final Logger LOG = LogManager.getLogger(BindExpression.class);
  155: 
  156:     @Override
  157:     public List<Rule> buildRules() {
  158:         /*
  159:          * some rules not only depends on the condition Plan::canBind, for example,
  160:          * BINDING_FILTER_SLOT need transform 'filter(unix_timestamp() > 100)' to
  161:          * 'filter(unix_timestamp() > cast(100 as int))'. there is no any unbound expression
  162:          * in the filter, so the Plan::canBind return false.
  163:          *
  164:          * we need `isAppliedRule` to judge whether a plan is applied to a rule, so need convert
  165:          * the normal rule to `AppliedAwareRule` to read and write the mutable state.
  166:          */
  167:         AppliedAwareRuleCondition ruleCondition = new AppliedAwareRuleCondition() {
  168:             @Override
  169:             protected boolean condition(Rule rule, Plan plan) {
  170:                 if (!rule.getPattern().matchRoot(plan)) {
  171:                     return false;
```
Lines 240-276: matched method symbol bindResultSink
```text
  240:             RuleType.BINDING_UNBOUND_TVF_RELATION_FUNCTION.build(
  241:                 unboundTVFRelation().thenApply(this::bindTableValuedFunction)
  242:             ),
  243:             RuleType.BINDING_SUBQUERY_ALIAS_SLOT.build(
  244:                 logicalSubQueryAlias().thenApply(this::bindSubqueryAlias)
  245:             ),
  246:             RuleType.BINDING_ICEBERG_DELETE_SINK_OUTPUT.build(
  247:                 logicalIcebergDeleteSink().thenApply(this::bindIcebergDeleteSink)
  248:             ),
  249:             RuleType.BINDING_ICEBERG_MERGE_SINK_OUTPUT.build(
  250:                 logicalIcebergMergeSink().thenApply(this::bindIcebergMergeSink)
  251:             ),
  252:             RuleType.BINDING_RESULT_SINK.build(
  253:                 unboundResultSink().thenApply(this::bindResultSink)
  254:             )
  255:         ).stream().map(ruleCondition).collect(ImmutableList.toImmutableList());
  256:     }
  257: 
  258:     private LogicalResultSink<Plan> bindResultSink(MatchingContext<UnboundResultSink<Plan>> ctx) {
  259:         LogicalSink<Plan> sink = ctx.root;
  260:         if (ctx.connectContext.getState().isQuery()) {
  261:             List<NamedExpression> outputExprs = sink.child().getOutput().stream()
  262:                     .map(NamedExpression.class::cast)
  263:                     .collect(ImmutableList.toImmutableList());
  264:             return new LogicalResultSink<>(outputExprs, sink.child());
  265:         }
  266:         // Should infer column name for expression when query command
  267:         final ImmutableListMultimap.Builder<ExprId, Integer> exprIdToIndexMapBuilder =
  268:                 ImmutableListMultimap.builder();
  269:         List<Slot> childOutput = sink.child().getOutput();
  270:         for (int index = 0; index < childOutput.size(); index++) {
  271:             exprIdToIndexMapBuilder.put(childOutput.get(index).getExprId(), index);
  272:         }
  273:         InferPlanOutputAlias aliasInfer = new InferPlanOutputAlias(childOutput);
  274:         List<NamedExpression> output = aliasInfer.infer(sink.child(), exprIdToIndexMapBuilder.build());
  275:         return new LogicalResultSink<>(output, sink.child());
  276:     }
```

### 2. `regression-test/suites/ddl_p0/create_view_nereids/test_create_view_nereids.groovy`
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

### 3. `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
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

### 4. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
Lines 71-107: matched class symbol BaseViewInfo
```text
   71: import org.apache.doris.nereids.util.TypeCoercionUtils;
   72: import org.apache.doris.nereids.util.Utils;
   73: import org.apache.doris.qe.ConnectContext;
   74: 
   75: import com.google.common.collect.ImmutableSet;
   76: import com.google.common.collect.Lists;
   77: import com.google.common.collect.Sets;
   78: import org.antlr.v4.runtime.ParserRuleContext;
   79: import org.antlr.v4.runtime.tree.ParseTree;
   80: import org.antlr.v4.runtime.tree.RuleNode;
   81: import org.apache.commons.lang3.StringUtils;
   82: 
   83: import java.util.List;
   84: import java.util.Map;
   85: import java.util.Set;
   86: import java.util.TreeMap;
   87: 
   88: /** BaseViewInfo */
   89: public class BaseViewInfo {
   90:     protected final TableNameInfo viewName;
   91:     protected LogicalPlan logicalQuery;
   92:     protected final String querySql;
   93:     protected final List<SimpleColumnDefinition> simpleColumnDefinitions;
   94:     protected final List<Column> finalCols = Lists.newArrayList();
   95:     protected Plan analyzedPlan;
   96: 
   97:     public BaseViewInfo(TableNameInfo viewName,
   98:             String querySql, List<SimpleColumnDefinition> simpleColumnDefinitions) {
   99:         this.viewName = viewName;
  100:         this.querySql = querySql;
  101:         this.simpleColumnDefinitions = simpleColumnDefinitions;
  102:     }
  103: 
  104:     protected void analyzeAndFillRewriteSqlMap(String sql, ConnectContext ctx) throws AnalysisException {
  105:         StatementContext stmtCtx = ctx.getStatementContext();
  106:         LogicalPlan parsedViewPlan = new NereidsParser().parseForCreateView(sql);
  107:         logicalQuery = parsedViewPlan;
```
Lines 111-147: matched method symbol rewriteSql
```text
  111:         CascadesContext viewContextForStar = CascadesContext.initContext(
  112:                 stmtCtx, parsedViewPlan, PhysicalProperties.ANY);
  113:         AnalyzerForCreateView analyzerForStar = new AnalyzerForCreateView(viewContextForStar);
  114:         analyzerForStar.analyze();
  115:         analyzedPlan = viewContextForStar.getRewritePlan();
  116:         // Traverse all slots in the plan, and add the slot's location information
  117:         // and the fully qualified replacement string to the indexInSqlToString of the StatementContext.
  118:         analyzedPlan.accept(PlanSlotFinder.INSTANCE, ctx.getStatementContext());
  119:     }
  120: 
  121:     /**
  122:      * Add the full path to the field
  123:      *
  124:      * @param indexStringSqlMap key is the start and end position of the sql substring that needs to be replaced,
  125:      *         and value is the new string used for replacement.
  126:      * @param querySql origin query sql
  127:      * @return sql rewritten sql
  128:      */
  129:     public static String rewriteSql(TreeMap<Pair<Integer, Integer>, String> indexStringSqlMap, String querySql) {
  130:         StringBuilder builder = new StringBuilder();
  131:         int beg = 0;
  132:         for (Map.Entry<Pair<Integer, Integer>, String> entry : indexStringSqlMap.entrySet()) {
  133:             Pair<Integer, Integer> index = entry.getKey();
  134:             builder.append(querySql, beg, index.first);
  135:             builder.append(entry.getValue());
  136:             beg = index.second + 1;
  137:         }
  138:         builder.append(querySql, beg, querySql.length());
  139:         return builder.toString();
  140:     }
  141: 
  142:     protected String rewriteProjectsToUserDefineAlias(String resSql) {
  143:         IndexFinder finder = new IndexFinder();
  144:         ParserRuleContext tree = NereidsParser.toAst(resSql, DorisParser::singleStatement);
  145:         finder.visit(tree);
  146:         if (simpleColumnDefinitions.isEmpty()) {
  147:             return resSql;
```

### 5. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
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

### 6. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java`
Lines 109-145: matched class symbol BindRelation
```text
  109: import org.apache.doris.qe.ConnectContext;
  110: 
  111: import com.google.common.base.Preconditions;
  112: import com.google.common.collect.ImmutableList;
  113: import com.google.common.collect.ImmutableSet;
  114: import com.google.common.collect.Lists;
  115: import org.apache.commons.collections4.CollectionUtils;
  116: import org.apache.logging.log4j.LogManager;
  117: import org.apache.logging.log4j.Logger;
  118: 
  119: import java.util.ArrayList;
  120: import java.util.List;
  121: import java.util.Map;
  122: import java.util.Optional;
  123: 
  124: /**
  125:  * Rule to bind relations in query plan.
  126:  */
  127: public class BindRelation extends OneAnalysisRuleFactory {
  128:     private static final Logger LOG = LogManager.getLogger(StatementContext.class);
  129: 
  130:     @Override
  131:     public Rule build() {
  132:         return unboundRelation().thenApply(ctx -> {
  133:             Plan plan = doBindRelation(ctx);
  134:             if (!(plan instanceof Unbound) && plan instanceof Relation) {
  135:                 // init output and allocate slot id immediately, so that the slot id increase
  136:                 // in the order in which the table appears.
  137:                 LogicalProperties logicalProperties = plan.getLogicalProperties();
  138:                 logicalProperties.getOutput();
  139:             }
  140:             return plan;
  141:         }).toRule(RuleType.BINDING_RELATION);
  142:     }
  143: 
  144:     private Plan doBindRelation(MatchingContext<UnboundRelation> ctx) {
  145:         List<String> nameParts = ctx.root.getNameParts();
```
Lines 147-183: matched method symbol bindWithCurrentDb
```text
  147:             case 1: {
  148:                 // table
  149:                 // Use current database name from catalog.
  150:                 return bindWithCurrentDb(ctx.cascadesContext, ctx.root);
  151:             }
  152:             case 2:
  153:                 // db.table
  154:                 // Use database name from table name parts.
  155:             case 3: {
  156:                 // catalog.db.table
  157:                 // Use catalog and database name from name parts.
  158:                 return bind(ctx.cascadesContext, ctx.root);
  159:             }
  160:             default:
  161:                 throw new IllegalStateException("Table name [" + ctx.root.getTableName() + "] is invalid.");
  162:         }
  163:     }
  164: 
  165:     private LogicalPlan bindWithCurrentDb(CascadesContext cascadesContext, UnboundRelation unboundRelation) {
  166:         String tableName = unboundRelation.getNameParts().get(0);
  167:         // check if it is a CTE's name
  168:         CTEContext cteContext = cascadesContext.getCteContext().findCTEContext(tableName).orElse(null);
  169:         if (cteContext != null) {
  170:             rejectScanParamsOnCte(unboundRelation);
  171:             Optional<LogicalPlan> analyzedCte = cteContext.getAnalyzedCTEPlan(tableName);
  172:             if (analyzedCte.isPresent()) {
  173:                 LogicalCTEConsumer consumer = new LogicalCTEConsumer(unboundRelation.getRelationId(),
  174:                         cteContext.getCteId(), tableName, analyzedCte.get());
  175:                 if (cascadesContext.isLeadingJoin()) {
  176:                     LeadingHint leading = (LeadingHint) cascadesContext.getHintMap().get("Leading");
  177:                     leading.putRelationIdAndTableName(Pair.of(consumer.getRelationId(), tableName));
  178:                     leading.getRelationIdToScanMap().put(consumer.getRelationId(), consumer);
  179:                 }
  180:                 if (cascadesContext.getRecursiveCteContext().isPresent()) {
  181:                     // we are analyzing recursive CTE's recursive child, must inline all used CTEs
  182:                     cascadesContext.getStatementContext().addToMustLineCTEs(cteContext.getCteId());
  183:                 }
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
