# 源码导航（只提供事实，不预填分类）

准确源码基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`；tree：`474cfecc04b820b15e6fcca8298e018cce306b76`。完整字节及 blob 绑定见 source-inventory.json。

## TableName.java

原路径：`fe/fe-core/src/main/java/org/apache/doris/analysis/TableName.java`；原文件第 55–115 行。

```java
55:     public TableName() {
56:
57:     }
58:
59:     public TableName(String alias) {
60:         String[] parts = alias.split("\\.");
61:         Preconditions.checkArgument(parts.length > 0, "table name can't be empty");
62:         tbl = parts[parts.length - 1];
63:         if (Env.isStoredTableNamesLowerCase() && !Strings.isNullOrEmpty(tbl)) {
64:             tbl = tbl.toLowerCase();
65:         }
66:         if (parts.length >= 2) {
67:             db = parts[parts.length - 2];
68:         }
69:         if (parts.length >= 3) {
70:             ctl = parts[parts.length - 3];
71:         }
72:     }
73:
74:     public TableName(String ctl, String db, String tbl) {
75:         if (Env.isStoredTableNamesLowerCase() && !Strings.isNullOrEmpty(tbl)) {
76:             tbl = tbl.toLowerCase();
77:         }
78:         this.ctl = ctl;
79:         this.db = db;
80:         this.tbl = tbl;
81:     }
82:
83:     public TableName(TableIf tableIf) throws AnalysisException {
84:         String tableName = tableIf.getName();
85:         if (StringUtils.isEmpty(tableName)) {
86:             throw new AnalysisException("tableName is empty");
87:         }
88:         DatabaseIf db = tableIf.getDatabase();
89:         if (db == null) {
90:             throw new AnalysisException("db is null, tableName: " + tableName);
91:         }
92:         CatalogIf catalog = db.getCatalog();
93:         if (catalog == null) {
94:             throw new AnalysisException("catalog is null, dbName: " + db.getFullName());
95:         }
96:         if (Env.isStoredTableNamesLowerCase()) {
97:             tableName = tableName.toLowerCase();
98:         }
99:         this.ctl = catalog.getName();
100:         this.db = db.getFullName();
101:         this.tbl = tableName;
102:     }
103:
104:     public void analyze(Analyzer analyzer) throws AnalysisException {
105:         if (Strings.isNullOrEmpty(ctl)) {
106:             ctl = analyzer.getDefaultCatalog();
107:             if (Strings.isNullOrEmpty(ctl)) {
108:                 ctl = InternalCatalog.INTERNAL_CATALOG_NAME;
109:             }
110:         }
111:         if (Strings.isNullOrEmpty(db)) {
112:             db = analyzer.getDefaultDb();
113:             if (Strings.isNullOrEmpty(db)) {
114:                 ErrorReport.reportAnalysisException(ErrorCode.ERR_NO_DB_ERROR);
115:             }
```

## BindRelation.java

原路径：`fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java`；原文件第 140–178 行。

```java
140:                 // db.table
141:                 // Use database name from table name parts.
142:             case 3: {
143:                 // catalog.db.table
144:                 // Use catalog and database name from name parts.
145:                 return bind(ctx.cascadesContext, ctx.root);
146:             }
147:             default:
148:                 throw new IllegalStateException("Table name [" + ctx.root.getTableName() + "] is invalid.");
149:         }
150:     }
151:
152:     private LogicalPlan bindWithCurrentDb(CascadesContext cascadesContext, UnboundRelation unboundRelation) {
153:         String tableName = unboundRelation.getNameParts().get(0);
154:         // check if it is a CTE's name
155:         CTEContext cteContext = cascadesContext.getCteContext().findCTEContext(tableName).orElse(null);
156:         if (cteContext != null) {
157:             Optional<LogicalPlan> analyzedCte = cteContext.getAnalyzedCTEPlan(tableName);
158:             if (analyzedCte.isPresent()) {
159:                 LogicalCTEConsumer consumer = new LogicalCTEConsumer(unboundRelation.getRelationId(),
160:                         cteContext.getCteId(), tableName, analyzedCte.get());
161:                 if (cascadesContext.isLeadingJoin()) {
162:                     LeadingHint leading = (LeadingHint) cascadesContext.getHintMap().get("Leading");
163:                     leading.putRelationIdAndTableName(Pair.of(consumer.getRelationId(), tableName));
164:                     leading.getRelationIdToScanMap().put(consumer.getRelationId(), consumer);
165:                 }
166:                 return consumer;
167:             }
168:         }
169:         List<String> tableQualifier = RelationUtil.getQualifierName(
170:                 cascadesContext.getConnectContext(), unboundRelation.getNameParts());
171:         TableIf table = cascadesContext.getStatementContext().getAndCacheTable(tableQualifier, TableFrom.QUERY);
172:
173:         LogicalPlan scan = getLogicalPlan(table, unboundRelation, tableQualifier, cascadesContext);
174:         if (cascadesContext.isLeadingJoin()) {
175:             LeadingHint leading = (LeadingHint) cascadesContext.getHintMap().get("Leading");
176:             leading.putRelationIdAndTableName(Pair.of(unboundRelation.getRelationId(), tableName));
177:             leading.getRelationIdToScanMap().put(unboundRelation.getRelationId(), scan);
178:         }
```

## EliminateLogicalPreAggOnHint.java

原路径：`fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/EliminateLogicalPreAggOnHint.java`；原文件第 25–39 行。

```java
25:
26: /**
27:  * eliminate logical common hint and set them to cascade context
28:  */
29: public class EliminateLogicalPreAggOnHint extends OneRewriteRuleFactory {
30:
31:     @Override
32:     public Rule build() {
33:         return logicalPreAggOnHint().thenApply(ctx -> {
34:             LogicalPreAggOnHint<Plan> preAggHintPlan = ctx.root;
35:             ctx.statementContext.setHintForcePreAggOn(true);
36:             return preAggHintPlan.child();
37:         }).toRule(RuleType.ELIMINATE_LOGICAL_PRE_AGG_ON_HINT);
38:     }
39: }
```

## EliminateLogicalSelectHint.java

原路径：`fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/EliminateLogicalSelectHint.java`；原文件第 54–88 行。

```java
54:
55:     @Override
56:     public Rule build() {
57:         return logicalSelectHint().thenApply(ctx -> {
58:             LogicalSelectHint<Plan> selectHintPlan = ctx.root;
59:             for (Entry<String, SelectHint> hint : selectHintPlan.getHints().entrySet()) {
60:                 String hintName = hint.getKey();
61:                 if (hintName.equalsIgnoreCase("SET_VAR")) {
62:                     setVar((SelectHintSetVar) hint.getValue(), ctx.statementContext);
63:                 } else if (hintName.equalsIgnoreCase("ORDERED")) {
64:                     if (!ctx.cascadesContext.getConnectContext().getSessionVariable()
65:                                 .setVarOnce(SessionVariable.DISABLE_JOIN_REORDER, "true")) {
66:                         throw new RuntimeException("set DISABLE_JOIN_REORDER=true once failed");
67:                     }
68:                     OrderedHint ordered = new OrderedHint("Ordered");
69:                     ordered.setStatus(Hint.HintStatus.SUCCESS);
70:                     ctx.cascadesContext.getHintMap().put("Ordered", ordered);
71:                     ctx.statementContext.addHint(ordered);
72:                 } else if (hintName.equalsIgnoreCase("LEADING")) {
73:                     extractLeading((SelectHintLeading) hint.getValue(), ctx.cascadesContext,
74:                             ctx.statementContext, selectHintPlan.getHints());
75:                 } else if (hintName.equalsIgnoreCase("USE_CBO_RULE")) {
76:                     extractRule((SelectHintUseCboRule) hint.getValue(), ctx.statementContext);
77:                 } else {
78:                     logger.warn("Can not process select hint '{}' and skip it", hint.getKey());
79:                 }
80:             }
81:             return selectHintPlan.child();
82:         }).toRule(RuleType.ELIMINATE_LOGICAL_SELECT_HINT);
83:     }
84:
85:     private void setVar(SelectHintSetVar selectHint, StatementContext context) {
86:         SessionVariable sessionVariable = context.getConnectContext().getSessionVariable();
87:         // set temporary session value, and then revert value in the 'finally block' of StmtExecutor#execute
88:         sessionVariable.setIsSingleSetVar(true);
```

## SimpleColumnDefinition.java

原路径：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/SimpleColumnDefinition.java`；原文件第 25–48 行。

```java
25: public class SimpleColumnDefinition {
26:     private final String name;
27:     private final String comment;
28:
29:     /**
30:      * constructor
31:      */
32:     public SimpleColumnDefinition(String name, String comment) {
33:         this.name = name;
34:         this.comment = comment;
35:     }
36:
37:     public String getName() {
38:         return name;
39:     }
40:
41:     public String getComment() {
42:         return comment;
43:     }
44:
45:     public ColWithComment translateToColWithComment() {
46:         return new ColWithComment(name, comment);
47:     }
48: }
```

## CreateViewInfo.java

原路径：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateViewInfo.java`；原文件第 52–92 行。

```java
52:         this.orReplace = orReplace;
53:         this.comment = Strings.nullToEmpty(comment);
54:     }
55:
56:     /** init */
57:     public void init(ConnectContext ctx) throws UserException {
58:         viewName.analyze(ctx);
59:         FeNameFormat.checkTableName(viewName.getTbl());
60:         // disallow external catalog
61:         Util.prohibitExternalCatalog(viewName.getCtl(), "CreateViewStmt");
62:         // check privilege
63:         if (!Env.getCurrentEnv().getAccessManager().checkTblPriv(ctx, new TableName(viewName.getCtl(), viewName.getDb(),
64:                 viewName.getTbl()), PrivPredicate.CREATE)) {
65:             ErrorReport.reportAnalysisException(ErrorCode.ERR_TABLE_ACCESS_DENIED_ERROR,
66:                     PrivPredicate.CREATE.getPrivs().toString(), viewName.getTbl());
67:         }
68:         analyzeAndFillRewriteSqlMap(querySql, ctx);
69:         PlanUtils.OutermostPlanFinderContext outermostPlanFinderContext = new PlanUtils.OutermostPlanFinderContext();
70:         analyzedPlan.accept(PlanUtils.OutermostPlanFinder.INSTANCE, outermostPlanFinderContext);
71:         List<Slot> outputs = outermostPlanFinderContext.outermostPlan.getOutput();
72:         createFinalCols(outputs);
73:     }
74:
75:     /**translateToLegacyStmt*/
76:     public CreateViewStmt translateToLegacyStmt(ConnectContext ctx) {
77:         // expand star(*) in project list and replace table name with qualifier
78:         String rewrittenSql = rewriteSql(ctx.getStatementContext().getIndexInSqlToString(), querySql);
79:         // rewrite project alias
80:         rewrittenSql = rewriteProjectsToUserDefineAlias(rewrittenSql);
81:         checkViewSql(rewrittenSql);
82:         List<ColWithComment> cols = Lists.newArrayList();
83:         for (SimpleColumnDefinition def : simpleColumnDefinitions) {
84:             cols.add(def.translateToColWithComment());
85:         }
86:         CreateViewStmt createViewStmt = new CreateViewStmt(ifNotExists, orReplace, viewName.transferToTableName(), cols,
87:                 comment, null);
88:         createViewStmt.setInlineViewDef(rewrittenSql);
89:         createViewStmt.setFinalColumns(finalCols);
90:         return createViewStmt;
91:     }
92: }
```

## BaseViewInfo.java

原路径：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java`；原文件第 258–300 行。

```java
258:     protected static class AnalyzerForCreateView extends AbstractBatchJobExecutor {
259:         private final List<RewriteJob> jobs;
260:
261:         public AnalyzerForCreateView(CascadesContext cascadesContext) {
262:             super(cascadesContext);
263:             jobs = buildAnalyzeJobs();
264:         }
265:
266:         public void analyze() {
267:             execute();
268:         }
269:
270:         @Override
271:         public List<RewriteJob> getJobs() {
272:             return jobs;
273:         }
274:
275:         private static List<RewriteJob> buildAnalyzeJobs() {
276:             return notTraverseChildrenOf(
277:                 ImmutableSet.of(LogicalView.class, LogicalCTEAnchor.class),
278:                 AnalyzerForCreateView::buildAnalyzerJobs
279:             );
280:         }
281:
282:         private static List<RewriteJob> buildAnalyzerJobs() {
283:             return jobs(
284:                 topDown(new EliminateLogicalSelectHint(),
285:                     new EliminateLogicalPreAggOnHint()),
286:                 topDown(new AnalyzeCTE()),
287:                 bottomUp(
288:                     new BindRelation(),
289:                     new CheckPolicy(),
290:                     new BindExpression()
291:                 )
292:             );
293:         }
294:     }
295:
296:     /**
297:      * PlanSlotFinder
298:      */
299:     public static class PlanSlotFinder extends DefaultPlanVisitor<Void, StatementContext> {
300:         public static PlanSlotFinder INSTANCE = new PlanSlotFinder();
```

## LogicalPlanBuilderForCreateView.java

原路径：`fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForCreateView.java`；原文件第 60–100 行。

```java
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
78:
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
```
