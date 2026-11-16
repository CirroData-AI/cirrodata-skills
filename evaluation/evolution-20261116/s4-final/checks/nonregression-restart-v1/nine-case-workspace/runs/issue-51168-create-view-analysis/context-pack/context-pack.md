# Doris Agent Context Pack

- Context pack version: `2026-11-09-v1.32-navigation-ranking-separation`
- Task type: `bugfix`
- Risk level: `medium_high`
- Patch permission: **patch_allowed**
- Context files: 11
- Context payload budget: 69569/262144 bytes
- Snippets dir: `/private/tmp/cirrodata-evolution-s4-20261116/nonregression-restart-v1/nine-case-workspace/runs/issue-51168-create-view-analysis/context-pack/snippets`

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
- `create_view_nereids_fix_null`
- `create_view_use_mv`
- `test_create_view_auth`

### Active semantic profiles
- `auth_privilege` weight=`medium`
- `sql_analysis` weight=`high`

### Recommended reading order
1. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
   - Likely production code inferred from selected tests and path semantics.
2. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateViewCommand.java`
   - Likely production code inferred from selected tests and path semantics.
3. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateViewInfo.java`
   - Likely production code inferred from selected tests and path semantics.

### Production candidate layers
#### direct_hint_match
- None

#### test_path_inferred
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java` score=`109.5`
  - production expansion path terms: create, view | production expansion symbol terms: create, star, view | matched production symbols: LogicalPlanBuilderForCreateView, withGenerate, visitStar | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateViewCommand.java` score=`102.0`
  - production expansion path terms: create, view | production expansion symbol terms: create, view | matched production symbols: CreateViewCommand | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateViewInfo.java` score=`102.0`
  - production expansion path terms: create, view | production expansion symbol terms: create, view | matched production symbols: CreateViewInfo, translateToLegacyStmt | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/AbstractMaterializedViewAggregateRule.java` score=`96.5`
  - production expansion path terms: view | production expansion symbol terms: view | matched production symbols: AbstractMaterializedViewAggregateRule, rewriteQueryByView, aggregateRewriteByView | FE Nereids rule/planner path inferred from selected test path and suite signals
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
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/exploration/mv/MaterializedViewProjectFilterAggregateRule.java` score=`96.5`
  - production expansion path terms: view | production expansion symbol terms: view | matched production symbols: MaterializedViewProjectFilterAggregateRule | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java` score=`96.0`
  - production expansion path terms: view | production expansion symbol terms: create, view | matched production symbols: BaseViewInfo, createFinalCols, AnalyzerForCreateView, visitLogicalView, checkViewSql | FE Nereids rule/planner path inferred from selected test path and suite signals
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateJobInfo.java` score=`96.0`
  - production expansion path terms: create | production expansion symbol terms: auth, create | matched production symbols: CreateJobInfo, checkAuth, analyzeAndCreateJob | FE Nereids rule/planner path inferred from selected test path and suite signals

#### semantic_supporting
- `fe/fe-core/src/main/java/org/apache/doris/analysis/BaseViewStmt.java` score=`64.0`
  - production expansion path terms: view | production expansion symbol terms: auth, create, ddl, view | matched production symbols: BaseViewStmt, getViewDefStmt, getInlineViewDef, checkQueryAuth, createColumnAndViewDefs, checkInlineViewDef | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateMaterializedViewStmt.java` score=`62.5`
  - production expansion path terms: create, view | production expansion symbol terms: create, ddl, view | matched production symbols: CreateMaterializedViewStmt, getWhereClauseItemExpr | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/mv/SelectMaterializedIndexWithAggregate.java` score=`58.5`
  - production expansion symbol terms: cast, create, use | matched production symbols: createLogicalOlapScan, checkWhenUseKey, castIfNeed | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java` score=`58.0`
  - production expansion symbol terms: cast, create, star, view | matched production symbols: visitCreateScheduledJob, visitCreateMTMV, visitShowCreateMTMV, visitAlterView, withGenerate, visitCreateRowPolicy | FE Nereids rule/planner semantic supporting surface
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CastExpr.java` score=`56.5`
  - production expansion path terms: cast | production expansion symbol terms: cast, create, view | matched production symbols: CastExpr, createComplexTypeCastFunction, ignoreImplicitCast, getResultValue, castTo, read | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateJobStmt.java` score=`56.5`
  - production expansion path terms: create | production expansion symbol terms: auth, create, ddl | matched production symbols: CreateJobStmt, checkAuth | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ShowCreateTableStmt.java` score=`56.5`
  - production expansion path terms: create | production expansion symbol terms: create, ddl, view | matched production symbols: ShowCreateTableStmt, isView, isNeedBriefDdl, getViewMetaData, getMaterializedViewMetaData | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateViewStmt.java` score=`55.0`
  - production expansion path terms: create, view | production expansion symbol terms: create, view | matched production symbols: CreateViewStmt, setInlineViewDef | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/ShowCreateMaterializedViewStmt.java` score=`55.0`
  - production expansion path terms: create, view | production expansion symbol terms: create, view | matched production symbols: ShowCreateMaterializedViewStmt | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/mysql/privilege/Auth.java` score=`54.0`
  - production expansion path terms: auth | production expansion symbol terms: auth, create, ddl, use | matched production symbols: Auth, mergeRolesNoCheckName, isLdapAuthEnabled, createUser, replayCreateUser, createUserInternal | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/SelectStmt.java` score=`50.5`
  - production expansion symbol terms: create, star, view | matched production symbols: haveStar, getTables, getTableRefs, isViewTableRef, getTableRefIdsWithoutInlineView, hasInlineView | semantic supporting candidate
- `fe/fe-core/src/main/java/org/apache/doris/analysis/StmtRewriter.java` score=`50.5`
  - production expansion symbol terms: create, star, view | matched production symbols: replaceUnqualifiedStarItems, updateInlineView, createInBitmapConjunct, createJoinConjunct | semantic supporting candidate

#### low_confidence_be_runtime
- None

#### excluded
- None

### Inferred production candidates selected for context
- `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateViewCommand.java`
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateViewInfo.java`

### Deferred BE candidates
- None

## Context files

### 1. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
- score: `260.0` bucket=`primary` priority=`high` source=`heuristic+root-cause+test-to-production-expansion`
- reason: Nereids module inferred. | Declarative production candidate from create_view_sql_rewrite. | test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: create, view | production expansion symbol terms: create, star, view | matched production symbols: LogicalPlanBuilderForCreateView, withGenerate, visitStar | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: clause, column, create, nereids, plan, projection, query, select, star, view | semantic path term:parser | semantic path term:view | semantic symbol term:star
- matched terms: `clause`, `column`, `create`, `fe`, `nereids`, `plan`, `projection`, `query`, `select`, `star`, `view`
- relevant symbols:
  - `class` `LogicalPlanBuilderForCreateView` line=59
  - `method` `withGenerate` line=65
  - `method` `visitAliasQuery` line=80
  - `method` `withSelectQuerySpecification` line=97
  - `method` `withProjection` line=123
  - `method` `withTableAlias` line=137
  - `method` `visitTableName` line=150
  - `method` `visitStar` line=164
- snippets:
  - lines 41-77: matched class symbol LogicalPlanBuilderForCreateView
  - lines 79-115: matched method symbol withSelectQuerySpecification
  - lines 119-155: matched method symbol withTableAlias

### 2. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
- score: `148.0` bucket=`primary` priority=`high` source=`heuristic+root-cause`
- reason: Nereids module inferred. | Declarative production candidate from create_view_sql_rewrite. | Token overlap: aggregate, analysis, analyzer, check, except, expressions, nereids, plan, projection, query | semantic path term:analysis | semantic path term:bind | semantic symbol term:analyze,bind,check,rewrite,slot
- matched terms: `aggregate`, `analysis`, `analyzer`, `check`, `except`, `expressions`, `fe`, `nereids`, `plan`, `projection`, `query`, `rewrite`
- relevant symbols:
  - `class` `BindExpression` line=133
  - `method` `condition` line=149
  - `method` `bindResultSink` line=217
  - `method` `bindSubqueryAlias` line=237
  - `method` `bindGenerate` line=241
  - `method` `bindInlineTable` line=349
  - `method` `bindHaving` line=369
  - `method` `bindHavingAggregate` line=417
- snippets:
  - lines 115-151: matched class symbol BindExpression
  - lines 199-235: matched method symbol bindResultSink
  - lines 331-367: matched method symbol bindInlineTable

### 3. `regression-test/suites/ddl_p0/create_view_nereids/test_create_view_nereids.groovy`
- score: `144.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL regression validation is required for optimizer/query correctness. | Executable declarative test candidate from create_view_sql_rewrite. | Token overlap: create, create_view_nereids, ddl, ddl_p0, groovy, nereids, regression, regression_test_suites_ddl_p0_create_view_nereids_test_create_view_nereids_groovy, suites, test_create_view_nereids | semantic path term:create_view | semantic path term:view
- matched terms: `create`, `create_view_nereids`, `ddl`, `ddl_p0`, `groovy`, `nereids`, `p0`, `regression`, `regression_test_suites_ddl_p0_create_view_nereids_test_create_view_nereids_groovy`, `suites`, `test_create_view_nereids`, `view`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 58-94: matched task/root-cause token
  - lines 103-139: matched task/root-cause token

### 4. `regression-test/suites/view_p0/create_view_star_except_and_cast_to_sql.groovy`
- score: `144.0` bucket=`tests` priority=`high` source=`heuristic+rule-test-candidate`
- reason: SQL regression validation is required for optimizer/query correctness. | Executable declarative test candidate from create_view_sql_rewrite. | Token overlap: cast, create, create_view_star_except_and_cast_to_sql, except, groovy, regression, regression_test_suites_view_p0_create_view_star_except_and_cast_to_sql_groovy, sql, star, suites | semantic path term:create_view | semantic path term:view
- matched terms: `cast`, `create`, `create_view_star_except_and_cast_to_sql`, `except`, `groovy`, `p0`, `regression`, `regression_test_suites_view_p0_create_view_star_except_and_cast_to_sql_groovy`, `sql`, `star`, `suites`, `view`
- snippets:
  - lines 14-36: matched task/root-cause token

### 5. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`
- score: `138.0` bucket=`primary` priority=`high` source=`heuristic+root-cause`
- reason: Nereids module inferred. | Declarative production candidate from create_view_sql_rewrite. | Token overlap: aggregate, analysis, analyzer, check, clause, column, create, cte, nereids, plan | semantic path term:view | semantic symbol term:analyze,check,rewrite,slot
- matched terms: `aggregate`, `analysis`, `analyzer`, `check`, `clause`, `column`, `create`, `cte`, `fe`, `nereids`, `plan`, `query`
- relevant symbols:
  - `class` `BaseViewInfo` line=88
  - `method` `analyzeAndFillRewriteSqlMap` line=103
  - `method` `rewriteSql` line=128
  - `method` `rewriteProjectsToUserDefineAlias` line=141
  - `method` `createFinalCols` line=168
  - `method` `visitCte` line=230
  - `method` `visitSelectColumnClause` line=235
  - `class` `AnalyzerForCreateView` line=258
- snippets:
  - lines 70-106: matched class symbol BaseViewInfo
  - lines 110-146: matched method symbol rewriteSql
  - lines 150-186: matched method symbol createFinalCols

### 6. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateViewCommand.java`
- score: `191.0` bucket=`primary` priority=`high` source=`heuristic+test-to-production-expansion`
- reason: Nereids module inferred. | test_path_inferred. Inferred from selected tests / SQL hints. production expansion path terms: create, view | production expansion symbol terms: create, view | matched production symbols: CreateViewCommand | FE Nereids rule/planner path inferred from selected test path and suite signals | Token overlap: create, nereids, plan, view | semantic path term:view
- matched terms: `create`, `fe`, `nereids`, `plan`, `view`
- relevant symbols:
  - `class` `CreateViewCommand` line=30
  - `method` `accept` line=48
- snippets:
  - lines 12-48: matched class symbol CreateViewCommand

### 7. `regression-test/suites/auth_p0/test_create_view_auth.groovy`
- score: `97.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | Token overlap: auth, auth_p0, create, create_view_auth, groovy, regression, regression_test_suites_auth_p0_test_create_view_auth_groovy, suites, test_create_view_auth, view | semantic path term:auth | semantic path term:create_view | semantic path term:view
- matched terms: `auth`, `auth_p0`, `create`, `create_view_auth`, `groovy`, `p0`, `regression`, `regression_test_suites_auth_p0_test_create_view_auth_groovy`, `suites`, `test_create_view_auth`, `view`
- snippets:
  - lines 2-38: matched task/root-cause token

### 8. `regression-test/suites/ddl_p0/create_view_nereids/create_view_nereids_fix_null.groovy`
- score: `92.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | Token overlap: create, create_view_nereids, create_view_nereids_fix_null, ddl, ddl_p0, fix, groovy, nereids, regression, regression_test_suites_ddl_p0_create_view_nereids_create_view_nereids_fix_null_groovy | semantic path term:create_view | semantic path term:view
- matched terms: `create`, `create_view_nereids`, `create_view_nereids_fix_null`, `ddl`, `ddl_p0`, `fix`, `groovy`, `nereids`, `p0`, `regression`, `regression_test_suites_ddl_p0_create_view_nereids_create_view_nereids_fix_null_groovy`, `suites`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 38-57: matched task/root-cause token

### 9. `regression-test/suites/ddl_p0/create_view_nereids/create_view_use_mv.groovy`
- score: `92.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | Token overlap: create, create_view_nereids, create_view_use_mv, ddl, ddl_p0, groovy, nereids, regression, regression_test_suites_ddl_p0_create_view_nereids_create_view_use_mv_groovy, suites | semantic path term:create_view | semantic path term:view
- matched terms: `create`, `create_view_nereids`, `create_view_use_mv`, `ddl`, `ddl_p0`, `groovy`, `mv`, `nereids`, `p0`, `regression`, `regression_test_suites_ddl_p0_create_view_nereids_create_view_use_mv_groovy`, `suites`
- snippets:
  - lines 14-36: matched task/root-cause token
  - lines 46-82: matched task/root-cause token

### 10. `regression-test/suites/auth_call/test_grant_show_view_priv_auth.groovy`
- score: `87.0` bucket=`tests` priority=`high` source=`heuristic`
- reason: SQL regression validation is required for optimizer/query correctness. | Token overlap: auth, groovy, regression, show, suites, view | semantic path term:auth | semantic path term:grant | semantic path term:view
- matched terms: `auth`, `groovy`, `regression`, `show`, `suites`, `view`
- snippets:
  - lines 3-39: matched task/root-cause token
  - lines 40-76: matched task/root-cause token

### 11. `fe/fe-core/src/main/java/org/apache/doris/analysis/CreateMaterializedViewStmt.java`
- score: `84.0` bucket=`supporting` priority=`medium` source=`rule-review-context`
- reason: Read-only declarative review context from create_view_sql_rewrite. | Token overlap: aggregate, analysis, analyzer, check, clause, column, create, ddl, rewrite, select | semantic path term:analysis | semantic path term:view | semantic symbol term:analyze,check,rewrite,slot
- matched terms: `aggregate`, `analysis`, `analyzer`, `check`, `clause`, `column`, `create`, `ddl`, `fe`, `mv`, `rewrite`, `select`
- relevant symbols:
  - `class` `CreateMaterializedViewStmt` line=70
  - `method` `getSelectStmt` line=134
  - `method` `getWhereClauseItemExpr` line=158
  - `method` `getWhereClause` line=165
  - `method` `checkExprValidInMv` line=169
  - `method` `checkExprValidInMv` line=175
  - `method` `checkExprValidInMv` line=184
  - `method` `analyze` line=198
- snippets:
  - lines 52-88: matched class symbol CreateMaterializedViewStmt
  - lines 116-152: matched method symbol getSelectStmt
  - lines 157-193: matched method symbol checkExprValidInMv

## Inline snippets

### 1. `fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`
Lines 41-77: matched class symbol LogicalPlanBuilderForCreateView
```text
   41: import org.apache.doris.nereids.analyzer.UnboundStar;
   42: import org.apache.doris.nereids.trees.expressions.Expression;
   43: import org.apache.doris.nereids.trees.expressions.NamedExpression;
   44: import org.apache.doris.nereids.trees.plans.Plan;
   45: import org.apache.doris.nereids.trees.plans.logical.LogicalHaving;
   46: import org.apache.doris.nereids.trees.plans.logical.LogicalPlan;
   47: import org.apache.doris.nereids.trees.plans.logical.LogicalProject;
   48: import org.apache.doris.nereids.trees.plans.logical.LogicalSubQueryAlias;
   49: import org.apache.doris.nereids.util.Utils;
   50: import org.apache.doris.qe.ConnectContext;
   51: 
   52: import com.google.common.collect.ImmutableList;
   53: import org.antlr.v4.runtime.ParserRuleContext;
   54: 
   55: import java.util.Map;
   56: import java.util.Optional;
   57: 
   58: /**LogicalPlanBuilderForCreateView*/
   59: public class LogicalPlanBuilderForCreateView extends LogicalPlanBuilder {
   60:     public LogicalPlanBuilderForCreateView(Map<Integer, ParserRuleContext> selectHintMap) {
   61:         super(selectHintMap);
   62:     }
   63: 
   64:     @Override
   65:     protected LogicalPlan withGenerate(LogicalPlan plan, LateralViewContext ctx) {
   66:         ConnectContext.get().getStatementContext().addIndexInSqlToString(
   67:                 Pair.of(ctx.tableName.start.getStartIndex(),
   68:                         ctx.tableName.stop.getStopIndex()),
   69:                 Utils.qualifiedNameWithBackquote(ImmutableList.of(ctx.tableName.getText())));
   70:         for (IdentifierContext colCtx : ctx.columnNames) {
   71:             ConnectContext.get().getStatementContext().addIndexInSqlToString(
   72:                     Pair.of(colCtx.start.getStartIndex(),
   73:                             colCtx.stop.getStopIndex()),
   74:                     Utils.qualifiedNameWithBackquote(ImmutableList.of(colCtx.getText())));
   75:         }
   76:         return super.withGenerate(plan, ctx);
   77:     }
```
Lines 79-115: matched method symbol withSelectQuerySpecification
```text
   79:     @Override
   80:     public LogicalSubQueryAlias<Plan> visitAliasQuery(AliasQueryContext ctx) {
   81:         ConnectContext.get().getStatementContext().addIndexInSqlToString(
   82:                 Pair.of(ctx.identifier().start.getStartIndex(),
   83:                         ctx.identifier().stop.getStopIndex()),
   84:                 Utils.qualifiedNameWithBackquote(ImmutableList.of(ctx.identifier().getText())));
   85:         if (ctx.columnAliases() != null) {
   86:             for (IdentifierContext colCtx : ctx.columnAliases().identifier()) {
   87:                 ConnectContext.get().getStatementContext().addIndexInSqlToString(
   88:                         Pair.of(colCtx.start.getStartIndex(),
   89:                                 colCtx.stop.getStopIndex()),
   90:                         Utils.qualifiedNameWithBackquote(ImmutableList.of(colCtx.getText())));
   91:             }
   92:         }
   93:         return super.visitAliasQuery(ctx);
   94:     }
   95: 
   96:     @Override
   97:     protected LogicalPlan withSelectQuerySpecification(
   98:             ParserRuleContext ctx,
   99:             LogicalPlan inputRelation,
  100:             SelectClauseContext selectClause,
  101:             Optional<WhereClauseContext> whereClause,
  102:             Optional<AggClauseContext> aggClause,
  103:             Optional<HavingClauseContext> havingClause) {
  104:         LogicalPlan plan = super.withSelectQuerySpecification(ctx, inputRelation, selectClause, whereClause,
  105:                 aggClause, havingClause);
  106:         SelectColumnClauseContext selectColumnCtx = selectClause.selectColumnClause();
  107:         if ((!aggClause.isPresent() || isRepeat(aggClause.get())) && havingClause.isPresent()
  108:                 && selectColumnCtx.EXCEPT() != null
  109:                 && plan instanceof LogicalHaving && plan.child(0) instanceof LogicalProject) {
  110:             LogicalHaving<LogicalProject<Plan>> having = (LogicalHaving) plan;
  111:             LogicalProject<Plan> project = having.child();
  112:             UnboundStar star = (UnboundStar) project.getProjects().get(0);
  113:             star = star.withIndexInSql(Pair.of(selectColumnCtx.start.getStartIndex(),
  114:                     selectColumnCtx.stop.getStopIndex()));
  115:             project = project.withProjects(ImmutableList.of(star));
```

### 2. `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java`
Lines 115-151: matched class symbol BindExpression
```text
  115: import org.apache.logging.log4j.LogManager;
  116: import org.apache.logging.log4j.Logger;
  117: import org.jetbrains.annotations.NotNull;
  118: 
  119: import java.util.ArrayList;
  120: import java.util.Collection;
  121: import java.util.List;
  122: import java.util.Map;
  123: import java.util.Optional;
  124: import java.util.Set;
  125: import java.util.function.Consumer;
  126: import java.util.function.Supplier;
  127: import java.util.stream.Collectors;
  128: 
  129: /**
  130:  * BindSlotReference.
  131:  */
  132: @SuppressWarnings("OptionalUsedAsFieldOrParameterType")
  133: public class BindExpression implements AnalysisRuleFactory {
  134:     public static final Logger LOG = LogManager.getLogger(NereidsPlanner.class);
  135: 
  136:     @Override
  137:     public List<Rule> buildRules() {
  138:         /*
  139:          * some rules not only depends on the condition Plan::canBind, for example,
  140:          * BINDING_FILTER_SLOT need transform 'filter(unix_timestamp() > 100)' to
  141:          * 'filter(unix_timestamp() > cast(100 as int))'. there is no any unbound expression
  142:          * in the filter, so the Plan::canBind return false.
  143:          *
  144:          * we need `isAppliedRule` to judge whether a plan is applied to a rule, so need convert
  145:          * the normal rule to `AppliedAwareRule` to read and write the mutable state.
  146:          */
  147:         AppliedAwareRuleCondition ruleCondition = new AppliedAwareRuleCondition() {
  148:             @Override
  149:             protected boolean condition(Rule rule, Plan plan) {
  150:                 if (!rule.getPattern().matchRoot(plan)) {
  151:                     return false;
```
Lines 199-235: matched method symbol bindResultSink
```text
  199:                 // bind callback if not bound or **not run into bind callback yet**.
  200:                 logicalSetOperation().when(LogicalSetOperation::canBind).then(this::bindSetOperation)
  201:             ),
  202:             RuleType.BINDING_GENERATE_SLOT.build(
  203:                 logicalGenerate().when(AbstractPlan::canBind).thenApply(this::bindGenerate)
  204:             ),
  205:             RuleType.BINDING_UNBOUND_TVF_RELATION_FUNCTION.build(
  206:                 unboundTVFRelation().thenApply(this::bindTableValuedFunction)
  207:             ),
  208:             RuleType.BINDING_SUBQUERY_ALIAS_SLOT.build(
  209:                 logicalSubQueryAlias().thenApply(this::bindSubqueryAlias)
  210:             ),
  211:             RuleType.BINDING_RESULT_SINK.build(
  212:                 unboundResultSink().thenApply(this::bindResultSink)
  213:             )
  214:         ).stream().map(ruleCondition).collect(ImmutableList.toImmutableList());
  215:     }
  216: 
  217:     private LogicalResultSink<Plan> bindResultSink(MatchingContext<UnboundResultSink<Plan>> ctx) {
  218:         LogicalSink<Plan> sink = ctx.root;
  219:         if (ctx.connectContext.getState().isQuery()) {
  220:             List<NamedExpression> outputExprs = sink.child().getOutput().stream()
  221:                     .map(NamedExpression.class::cast)
  222:                     .collect(ImmutableList.toImmutableList());
  223:             return new LogicalResultSink<>(outputExprs, sink.child());
  224:         }
  225:         // Should infer column name for expression when query command
  226:         final ImmutableListMultimap.Builder<ExprId, Integer> exprIdToIndexMapBuilder =
  227:                 ImmutableListMultimap.builder();
  228:         List<Slot> childOutput = sink.child().getOutput();
  229:         for (int index = 0; index < childOutput.size(); index++) {
  230:             exprIdToIndexMapBuilder.put(childOutput.get(index).getExprId(), index);
  231:         }
  232:         InferPlanOutputAlias aliasInfer = new InferPlanOutputAlias(childOutput);
  233:         List<NamedExpression> output = aliasInfer.infer(sink.child(), exprIdToIndexMapBuilder.build());
  234:         return new LogicalResultSink<>(output, sink.child());
  235:     }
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

### 6. `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/CreateViewCommand.java`
Lines 12-48: matched class symbol CreateViewCommand
```text
   12: // software distributed under the License is distributed on an
   13: // "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
   14: // KIND, either express or implied.  See the License for the
   15: // specific language governing permissions and limitations
   16: // under the License.
   17: 
   18: package org.apache.doris.nereids.trees.plans.commands;
   19: 
   20: import org.apache.doris.analysis.CreateViewStmt;
   21: import org.apache.doris.analysis.StmtType;
   22: import org.apache.doris.catalog.Env;
   23: import org.apache.doris.nereids.trees.plans.PlanType;
   24: import org.apache.doris.nereids.trees.plans.commands.info.CreateViewInfo;
   25: import org.apache.doris.nereids.trees.plans.visitor.PlanVisitor;
   26: import org.apache.doris.qe.ConnectContext;
   27: import org.apache.doris.qe.StmtExecutor;
   28: 
   29: /** CreateViewCommand */
   30: public class CreateViewCommand extends Command implements ForwardWithSync {
   31:     private final CreateViewInfo createViewInfo;
   32: 
   33:     public CreateViewCommand(CreateViewInfo createViewInfo) {
   34:         super(PlanType.CREATE_VIEW_COMMAND);
   35:         this.createViewInfo = createViewInfo;
   36:     }
   37: 
   38:     @Override
   39:     public void run(ConnectContext ctx, StmtExecutor executor) throws Exception {
   40:         executor.checkBlockRules();
   41:         createViewInfo.init(ctx);
   42:         createViewInfo.validate(ctx);
   43:         CreateViewStmt createViewStmt = createViewInfo.translateToLegacyStmt(ctx);
   44:         Env.getCurrentEnv().createView(createViewStmt);
   45:     }
   46: 
   47:     @Override
   48:     public <R, C> R accept(PlanVisitor<R, C> visitor, C context) {
```

### 7. `regression-test/suites/auth_p0/test_create_view_auth.groovy`
Lines 2-38: matched task/root-cause token
```text
    2: // or more contributor license agreements.  See the NOTICE file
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
   18: import org.junit.Assert;
   19: 
   20: suite("test_create_view_auth","p0,auth") {
   21:     String user = 'test_create_view_auth_user'
   22:     String pwd = 'C123_567p'
   23:     String dbName = 'test_create_view_auth_db'
   24:     String tableName = 'test_create_view_auth_table'
   25:     try_sql("DROP USER ${user}")
   26:     try_sql """drop table if exists ${dbName}.${tableName}"""
   27:     sql """drop database if exists ${dbName}"""
   28: 
   29:     sql """CREATE USER '${user}' IDENTIFIED BY '${pwd}'"""
   30:     sql """create database ${dbName}"""
   31:     sql """
   32:         CREATE TABLE IF NOT EXISTS ${dbName}.`${tableName}` (
   33:             id BIGINT,
   34:             username VARCHAR(20)
   35:         )
   36:         DISTRIBUTED BY HASH(id) BUCKETS 2
   37:         PROPERTIES (
   38:             "replication_num" = "1"
```

### 8. `regression-test/suites/ddl_p0/create_view_nereids/create_view_nereids_fix_null.groovy`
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

## Selected validation tests

### Fast
- None

### Medium
- None

### Heavy
- None
