# 0.18.0 逐例职责审查材料

审查人：kingstar158；状态：待审。
审查包 SHA-256：`4e0433e13e8df88b4d738e4d57c50abfe1724d5d2edc21815316d26f2cd1d52f`。

本页提供冻结输入和准确源码片段，不展示预测排名。片段由看过预测的分析者挑选，
审查者应核实完整上下文、反证和必要职责文件组，不能只凭摘录存在就确认根因。
可以在当前对话逐例回复结论，或将结论填写到 review-form.md 后告知。

建议回复：`案例编号；支持/驳回/证据不足/基线不适用；必要职责文件组；反证/理由；参与情况`。

全部支持草案也仍保留草案中的不确定性和运行限制。标签审批不授予 Executor 或发布权限。

## issue-50939-numeric-date-cast

临时主领域：BE scalar/execution；准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入（SHA-256 `6b63d188e4c361576cf55ef2c55b091f26c5417e88aaf4e2eb8cbc8d742a5b6b`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: issue-50939-numeric-date-cast
issue_ref: apache/doris#50939
task_type: wrong_result_bugfix
description: >-
  On branch-3.1, casting the fractional numeric value 1.01 to DATE incorrectly returns 2000-01-01.
  Invalid fractional numeric DATE input should return NULL while valid YYYYMMDD numeric casts remain supported.
reproduction:
  sql: SELECT CAST(1.01 AS DATE);
  actual: 2000-01-01
  expected: "NULL"
source_policy:
  historical_patch_available: false
  labels_available: false
~~~

职责草案：DATE 字面量构造由 Literal 转换分派；只能确认候选职责，不能由单条 SQL 确定 FE 折叠或 BE 执行是真实失败路径。

待核实：核实 decimal literal 的继承路径、DateLiteral 解析和关闭常量折叠后的对照；BE 主领域分类仍待独立确认。

[fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java:295](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java#L295)
；证据类型：support；blob `8a8ded537c8a0b04276eaf52823a5180ac66c4b9`。

DATE/DATEV2 conversion dispatches to date literal constructors.

~~~
        } else if (targetType.isDateType()) {
            return new DateLiteral(desc);
        } else if (targetType.isDateTimeType()) {
            return new DateTimeLiteral(desc);
        } else if (targetType.isDecimalV2Type()) {
            return new DecimalLiteral((DecimalV2Type) targetType, new BigDecimal(desc));
        } else if (targetType.isDecimalV3Type()) {
            return new DecimalV3Literal((DecimalV3Type) targetType, new BigDecimal(desc));
        } else if (targetType.isDateV2Type()) {
            return new DateV2Literal(desc);
~~~

[fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java:22](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java#L22)
；证据类型：limitation；blob `ac63225dc3b582413e7da3e467321a55f4bd0905`。

This baseline has no fractional-specific cast override here; inherited behavior must be followed.

~~~
/**
 * float/double/decimal
 */
public abstract class FractionalLiteral extends NumericLiteral {
    /**
     * Constructor for FractionalLiteral.
     *
     * @param dataType logical data type in Nereids
     */
    public FractionalLiteral(DataType dataType) {
        super(dataType);
    }
}
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## issue-51008-distribution-column-length

临时主领域：catalog/schema-change；准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入（SHA-256 `f4ce1e0f79446e1c6ac3457f2dfaa1a49683bdaf56436e8b99efeb7c7d19ba4f`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: issue-51008-distribution-column-length
issue_ref: internal#51008
task_type: bugfix
description: ALTER TABLE MODIFY COLUMN changes the length of a DISTRIBUTED BY HASH column without rejection.
reproduction:
  sql: ALTER TABLE fastap_testbaseline_dynamic_partition_table_65 MODIFY COLUMN col_varchar VARCHAR(200);
  actual: modifying the distribution column succeeds
  expected: FE rejects modification of a distribution column while allowing a non-distribution control
source_policy: {historical_patch_available: false, labels_available: false}
~~~

职责草案：MODIFY COLUMN 的 VARCHAR 长度路径可进入 light schema change；另有 distribution 检查。需追踪轻量路径是否到达该检查，不能只见拒绝代码就认定已修复。

待核实：核验轻量/非轻量分流与分布列检查可达性；补完整建表及 light_schema_change 配置。

[fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java:628](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java#L628)
；证据类型：support；blob `4532c9b1d31b8a4943148e61c9f37bd77548b122`。

VARCHAR length modification selects light schema change.

~~~
            Column col = schemaForFinding.get(i);
            if (col.getName().equalsIgnoreCase(newColName)) {
                modColIndex = i;
                found = true;
                if (!col.equals(modColumn)) {
                    typeChanged = true;
                    // TODO:the case where columnPos is not empty has not been considered
                    if (columnPos == null && col.getDataType() == PrimitiveType.VARCHAR
                            && modColumn.getDataType() == PrimitiveType.VARCHAR) {
                        col.checkSchemaChangeAllowed(modColumn);
                        ColumnType.checkForTypeLengthChange(col.getType(), modColumn.getType());
                        lightSchemaChange = olapTable.getEnableLightSchemaChange();
                    }
                    if (columnPos == null && col.getDataType().isComplexType()
                            && modColumn.getDataType().isComplexType()) {
                        col.checkSchemaChangeAllowed(modColumn);
                        ColumnType.checkSupportSchemaChangeForComplexType(col.getType(), modColumn.getType(), true);
                        lightSchemaChange = olapTable.getEnableLightSchemaChange();
                    }
                    if (col.isClusterKey()) {
                        throw new DdlException("Can not modify cluster key column: " + col.getName());
                    }
                }
~~~

[fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java:1605](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java#L1605)
；证据类型：counterevidence；blob `4532c9b1d31b8a4943148e61c9f37bd77548b122`。

A distribution-column rejection exists; its path applicability must be established.

~~~
            // 4. check distribution key:
            DistributionInfo distributionInfo = olapTable.getDefaultDistributionInfo();
            if (distributionInfo.getType() == DistributionInfoType.HASH) {
                List<Column> distributionColumns = ((HashDistributionInfo) distributionInfo).getDistributionColumns();
                for (Column distributionCol : distributionColumns) {
                    boolean found = false;
                    for (Column alterColumn : alterSchema) {
                        if (alterColumn.nameEquals(distributionCol.getName(), true)) {
                            // 3.1 distribution column cannot be modified
                            if (needAlterColumns.contains(alterColumn) && !alterColumn.equals(distributionCol)) {
                                throw new DdlException(
                                        "Can not modify distribution column[" + distributionCol.getName() + "]. index["
                                                + olapTable.getIndexNameById(alterIndexId) + "]");
                            }
                            found = true;
                            break;
                        }
                    } // end for alterColumns

                    if (!found && alterIndexId == olapTable.getBaseIndexId()) {
                        // 2.2 distribution column cannot be deleted.
                        throw new DdlException(
                                "Distribution column[" + distributionCol.getName() + "] cannot be dropped. index["
                                        + olapTable.getIndexNameById(alterIndexId) + "]");
                    }
                } // end for distributionCols
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## issue-51062-modulo-boundary

临时主领域：BE scalar/execution；准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入（SHA-256 `7200aa14d3d35eb0f44c5c4cc5898bdaa65f56255f3ea96a1892d5458f43645c`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: issue-51062-modulo-boundary
issue_ref: apache/doris#51062
task_type: wrong_result_bugfix
description: >-
  On branch-3.1, vectorized modulo raises INVALID_ARGUMENT for the minimum signed INT value divided
  by minus one. Modulo should return zero instead of inheriting signed division overflow behavior.
reproduction:
  sql: SELECT MOD(CAST(-2147483648 AS INT), CAST(-1 AS TINYINT));
  actual: Division of minimal signed number by minus one is an undefined behavior.
  expected: "0"
source_policy:
  historical_patch_available: false
  labels_available: false
~~~

职责草案：Modulo 显式拒绝最小有符号数除以 -1；标量与向量路径均调用该检查。调用路径与异常描述吻合，但参数类型提升仍待核验。

待核实：独立核验 ResultType/输入类型及 NULL、零除数、pmod 共用边界，不把共用 helper 等同最小改动范围。

[be/src/vec/functions/modulo.cpp:35](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/be/src/vec/functions/modulo.cpp#L35)
；证据类型：support；blob `7a2dfc004efc7d62b2d31b71673608768bfa2d12`。

Explicit minimum/-1 overflow exception.

~~~

template <typename A, typename B>
inline void throw_if_division_leads_to_FPE(A a, B b) {
    // http://avva.livejournal.com/2548306.html
    // (-9223372036854775808 % -1) will cause coredump directly, so check this case to throw exception, or maybe could return 0 as result
    if constexpr (std::is_signed_v<A> && std::is_signed_v<B>) {
        if (b == -1 && a == std::numeric_limits<A>::min()) {
            throw Exception(ErrorCode::INVALID_ARGUMENT,
                            "Division of minimal signed number by minus one is an undefined "
                            "behavior, {} % {}. ",
                            a, b);
        }
    }
}
~~~

[be/src/vec/functions/modulo.cpp:63](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/be/src/vec/functions/modulo.cpp#L63)
；证据类型：support；blob `7a2dfc004efc7d62b2d31b71673608768bfa2d12`。

Vector and scalar modulo call the guard.

~~~
        if (!is_null) {
            for (size_t i = 0; i < size; i++) {
                if constexpr (std::is_floating_point_v<ResultType>) {
                    c[i] = std::fmod((double)a[i], (double)b);
                } else {
                    throw_if_division_leads_to_FPE(a[i], b);
                    c[i] = a[i] % b;
                }
            }
        }
    }

    template <typename Result = ResultType>
    static inline Result apply(A a, B b, UInt8& is_null) {
        is_null = b == 0;
        b += is_null;

        if constexpr (std::is_floating_point_v<Result>) {
            return std::fmod((double)a, (double)b);
        } else {
            throw_if_division_leads_to_FPE(a, b);
            return a % b;
        }
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## issue-51168-create-view-analysis

临时主领域：FE analysis/rewrite；准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入（SHA-256 `45fc0d74447ddc92446575a4401a9e6551b068e8b45fdbce86e7ec0396200f59`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: issue-51168-create-view-analysis
issue_ref: apache/doris#51168
task_type: bugfix
description: A Nereids CREATE VIEW with a CTE and SELECT star persists an inner column with an outer qualifier.
reproduction:
  sql: CREATE VIEW using a grouped CTE and SELECT star, then query the expanded column
  actual: Unknown column in AGGREGATE clause
  expected: the persisted view uses correctly scoped expanded expressions
source_policy: {historical_patch_available: false, labels_available: false}
~~~

职责草案：BaseViewInfo 调用分析器并遍历计划生成 SQL 替换映射；聚合表达式会访问 SlotDealer。当前 reproduction.sql 是描述而非可执行 SQL，不能证明 qualifier 缺陷。

待核实：追踪 SlotDealer、CTE/alias 与替换位置；需要完整 CREATE VIEW/查询 SQL 才能确认实际错误。

[fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java:103](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java#L103)
；证据类型：support；blob `c575bed5cc7c40d1a5d371426a2348dc5b5984fd`。

Analysis feeds a plan visitor that populates SQL replacement positions.

~~~
    protected void analyzeAndFillRewriteSqlMap(String sql, ConnectContext ctx) throws AnalysisException {
        StatementContext stmtCtx = ctx.getStatementContext();
        LogicalPlan parsedViewPlan = new NereidsParser().parseForCreateView(sql);
        logicalQuery = parsedViewPlan;
        if (logicalQuery instanceof LogicalFileSink) {
            throw new AnalysisException("Not support OUTFILE clause in CREATE VIEW statement");
        }
        CascadesContext viewContextForStar = CascadesContext.initContext(
                stmtCtx, parsedViewPlan, PhysicalProperties.ANY);
        AnalyzerForCreateView analyzerForStar = new AnalyzerForCreateView(viewContextForStar);
        analyzerForStar.analyze();
        analyzedPlan = viewContextForStar.getRewritePlan();
        // Traverse all slots in the plan, and add the slot's location information
        // and the fully qualified replacement string to the indexInSqlToString of the StatementContext.
        analyzedPlan.accept(PlanSlotFinder.INSTANCE, ctx.getStatementContext());
    }
~~~

[fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java:299](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java#L299)
；证据类型：support；blob `c575bed5cc7c40d1a5d371426a2348dc5b5984fd`。

Aggregate group/output expressions are visited, while LogicalView traversal stops.

~~~
    public static class PlanSlotFinder extends DefaultPlanVisitor<Void, StatementContext> {
        public static PlanSlotFinder INSTANCE = new PlanSlotFinder();

        @Override
        public Void visitLogicalView(LogicalView<? extends Plan> alias, StatementContext context) {
            return null;
        }

        @Override
        public Void visitLogicalAggregate(LogicalAggregate<? extends Plan> aggregate, StatementContext context) {
            for (Expression expr : aggregate.getGroupByExpressions()) {
                expr.accept(SlotDealer.INSTANCE, context);
            }
            for (NamedExpression expr : aggregate.getOutputExpressions()) {
                expr.accept(SlotDealer.INSTANCE, context);
            }
            return aggregate.child().accept(this, context);
        }
~~~

[fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java:128](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java#L128)
；证据类型：limitation；blob `c575bed5cc7c40d1a5d371426a2348dc5b5984fd`。

Replacement consumes recorded ranges; this alone does not establish incorrect qualifiers.

~~~
    public static String rewriteSql(TreeMap<Pair<Integer, Integer>, String> indexStringSqlMap, String querySql) {
        StringBuilder builder = new StringBuilder();
        int beg = 0;
        for (Map.Entry<Pair<Integer, Integer>, String> entry : indexStringSqlMap.entrySet()) {
            Pair<Integer, Integer> index = entry.getKey();
            builder.append(querySql, beg, index.first);
            builder.append(entry.getValue());
            beg = index.second + 1;
        }
        builder.append(querySql, beg, querySql.length());
        return builder.toString();
    }
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## issue-51188-mysql-local-infile

临时主领域：LOAD/protocol；准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入（SHA-256 `46b13a0bd9600ddf491f4a51413972db75ab1fab1af9dc9c32c8d26d0a756f20`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: issue-51188-mysql-local-infile
issue_ref: apache/doris#51188
task_type: bugfix
description: LOAD DATA LOCAL INFILE to a missing partition can disconnect the current MySQL connection.
reproduction:
  operation: load a 126 MiB local file into missing partition p3 and issue the next command
  actual: connection disconnects probabilistically
  expected: stable missing-partition error and reusable connection
source_policy: {historical_patch_available: false, labels_available: false}
~~~

职责草案：LOCAL_FILE 分派到 MysqlLoadManager；异步接收和异常排空都读取 MysqlChannel。现有排空代码是反证，不能把旧问题描述当作当前竞态已证实。

待核实：核验异步读与异常排空的互斥/完成条件；运行验证前需客户端版本、建表分区、数据生成方法及失败日志。

[fe/fe-core/src/main/java/org/apache/doris/qe/StmtExecutor.java:3143](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/qe/StmtExecutor.java#L3143)
；证据类型：support；blob `fb90cddb24268e54bfb1f1e6042e661fba0134fc`。

LOCAL_FILE dispatch invokes MysqlLoadManager.

~~~
            LoadManager loadManager = context.getEnv().getLoadManager();
            if (jobType == EtlJobType.LOCAL_FILE) {
                if (!context.getCapability().supportClientLocalFile()) {
                    context.getState().setError(ErrorCode.ERR_NOT_ALLOWED_COMMAND, "This client is not support"
                            + " to load client local file.");
                    return;
                }
                String loadId = UUID.randomUUID().toString();
                mysqlLoadId = loadId;
                LoadJobRowResult submitResult = loadManager.getMysqlLoadManager()
                        .executeMySqlLoadJobFromStmt(context, loadStmt, loadId);
                context.getState().setOk(submitResult.getRecords(), submitResult.getWarnings(),
                        submitResult.toString());
            } else {
~~~

[fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:317](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java#L317)
；证据类型：support；blob `86d587bc9f653c037162daef657325540ace1da7`。

Background reader consumes packets and marks completion.

~~~
    private void fillByteBufferAsync(ConnectContext context, ByteBufferNetworkInputStream inputStream, String loadId) {
        mysqlLoadPool.submit(() -> {
            ByteBuffer buffer;
            try {
                buffer = context.getMysqlChannel().fetchOnePacket();
                // MySql client will send an empty packet when eof
                while (buffer != null && buffer.limit() != 0) {
                    inputStream.fillByteBuffer(buffer);
                    buffer = context.getMysqlChannel().fetchOnePacket();
                }
                if (loadContextMap.containsKey(loadId)) {
                    loadContextMap.get(loadId).setFinished(true);
                }
            } catch (IOException | InterruptedException e) {
                LOG.warn("Failed fetch packet from mysql client for load: " + loadId, e);
                throw new RuntimeException(e);
            } finally {
                inputStream.markFinished();
            }
        });
    }
~~~

[fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:207](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java#L207)
；证据类型：counterevidence；blob `86d587bc9f653c037162daef657325540ace1da7`。

Error handling already drains client packets; race behavior is not proved by text.

~~~
        } catch (Throwable t) {
            LOG.warn("Execute mysql load {} failed, msg: {}", loadId, t);
            // drain the data from client conn util empty packet received, otherwise the connection will be reset
            if (clientLocal && loadContextMap.containsKey(loadId) && !loadContextMap.get(loadId).isFinished()) {
                LOG.warn("Not drained yet, try reading left data from client connection for load {}.", loadId);
                ByteBuffer buffer = context.getMysqlChannel().fetchOnePacket();
                // MySql client will send an empty packet when eof
                while (buffer != null && buffer.limit() != 0) {
                    buffer = context.getMysqlChannel().fetchOnePacket();
                }
                if (LOG.isDebugEnabled()) {
                    LOG.debug("Finished reading the left bytes.");
                }
            }
            // make cancel message to user
            if (loadContextMap.containsKey(loadId) && loadContextMap.get(loadId).isCancelled()) {
                throw new LoadException("Cancelled");
            } else {
                throw t;
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## issue-60213-cloud-restore-state

临时主领域：storage/recovery；准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入（SHA-256 `5fe508f69bc4e15fd4e5589db39576a4af5dfaaa09f038dbb391daaeb9c5620d`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: issue-60213-cloud-restore-state
issue_ref: apache/doris#60213
task_type: bugfix
description: Cloud restore must preserve source replica allocation and persist reserve_replica through FE replay.
reproduction:
  operation: restore a cloud table with reserve_replica, restart FE, and resume loading
  actual: restored replica allocation is lost after metadata replay
  expected: restored replica allocation and reserve_replica remain stable
source_policy: {historical_patch_available: false, labels_available: false}
~~~

职责草案：CloudRestoreJob 接收 reserveReplica；RestoreJob 已保存属性并在两条反序列化路径回读。当前基线缺陷是否存在需先核实。

待核实：追踪 cloud resetPartition/resetTablet 与继承字段；对照准确失败版本、备份属性和重启前后元数据。

[fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java:612](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java#L612)
；证据类型：support；blob `384cdd078601df23dbba61ab8071ff5dbfae27d8`。

Cloud-mode restore passes reserveReplica into CloudRestoreJob.

~~~
        } else {
            if (Config.isCloudMode()) {
                restoreJob = new CloudRestoreJob(stmt.getLabel(), stmt.getBackupTimestamp(),
                    db.getId(), db.getFullName(), jobInfo, stmt.allowLoad(), stmt.getReplicaAlloc(),
                    stmt.getTimeoutMs(), stmt.getMetaVersion(), stmt.reserveReplica(),
                    stmt.reserveDynamicPartitionEnable(), stmt.isBeingSynced(), stmt.isCleanTables(),
                    stmt.isCleanPartitions(), stmt.isAtomicRestore(), stmt.isForceReplace(),
                    env, repository.getId(), stmt.getStorageVaultName());
            } else {
~~~

[fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java:240](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java#L240)
；证据类型：counterevidence；blob `cbddef392614b8acdb84a7fe30c231c4d2f7be70`。

Constructor stores reserveReplica and its persistent property.

~~~
        this.replicaAlloc = replicaAlloc;
        this.state = RestoreJobState.PENDING;
        this.metaVersion = metaVersion;
        this.reserveReplica = reserveReplica;
        // if backup snapshot is come from a cluster with force replication allocation,
        // ignore the origin allocation
        if (jobInfo.isForceReplicationAllocation) {
            this.reserveReplica = false;
        }
        this.reserveDynamicPartitionEnable = reserveDynamicPartitionEnable;
        this.isBeingSynced = isBeingSynced;
        this.isCleanTables = isCleanTables;
        this.isCleanPartitions = isCleanPartitions;
        this.isAtomicRestore = isAtomicRestore;
        if (this.isAtomicRestore) {
            this.isForceReplace = isForceReplace;
        }
        properties.put(PROP_RESERVE_REPLICA, String.valueOf(reserveReplica));
        properties.put(PROP_RESERVE_DYNAMIC_PARTITION_ENABLE, String.valueOf(reserveDynamicPartitionEnable));
~~~

[fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java:2784](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java#L2784)
；证据类型：counterevidence；blob `cbddef392614b8acdb84a7fe30c231c4d2f7be70`。

Binary and Gson recovery restore reserveReplica from properties.

~~~
        // read properties
        size = in.readInt();
        for (int i = 0; i < size; i++) {
            String key = Text.readString(in);
            String value = Text.readString(in);
            properties.put(key, value);
        }
        reserveReplica = Boolean.parseBoolean(properties.get(PROP_RESERVE_REPLICA));
        reserveDynamicPartitionEnable = Boolean.parseBoolean(properties.get(PROP_RESERVE_DYNAMIC_PARTITION_ENABLE));
        isBeingSynced = Boolean.parseBoolean(properties.get(PROP_IS_BEING_SYNCED));
        isCleanTables = Boolean.parseBoolean(properties.get(PROP_CLEAN_TABLES));
        isCleanPartitions = Boolean.parseBoolean(properties.get(PROP_CLEAN_PARTITIONS));
        isAtomicRestore = Boolean.parseBoolean(properties.get(PROP_ATOMIC_RESTORE));
        isForceReplace = Boolean.parseBoolean(properties.get(PROP_FORCE_REPLACE));
    }

    @Override
    public void gsonPostProcess() throws IOException {
        reserveReplica = Boolean.parseBoolean(properties.get(PROP_RESERVE_REPLICA));
        reserveDynamicPartitionEnable = Boolean.parseBoolean(properties.get(PROP_RESERVE_DYNAMIC_PARTITION_ENABLE));
        isBeingSynced = Boolean.parseBoolean(properties.get(PROP_IS_BEING_SYNCED));
        isCleanTables = Boolean.parseBoolean(properties.get(PROP_CLEAN_TABLES));
~~~

[fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java:312](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java#L312)
；证据类型：support；blob `4f0a7bce1b9b5bd28b5a901a358996343cfa03a1`。

Cloud partition reset delegates to superclass before converting partition type.

~~~
    @Override
    public Partition resetPartitionForRestore(OlapTable localTbl, OlapTable remoteTbl, String partName,
                                                 ReplicaAllocation replicaAlloc) {
        Partition restoredPart = super.resetPartitionForRestore(localTbl, remoteTbl, partName, replicaAlloc);
        // convert partition to cloud partition
        CloudPartition cloudPartition = CopyUtil.copyToChild(restoredPart, CloudPartition.class);
        if (cloudPartition != null) {
            cloudPartition.setTableId(localTbl.getId());
            cloudPartition.setDbId(localTbl.getDatabase().getId());
        }
        return cloudPartition;
    }
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## issue-64803-string-split-return

临时主领域：BE scalar/execution；准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入（SHA-256 `5f27cce7ee0ce8ad8a9412777ce5bb7d97f6b77a6efcc96a63e64532cc27c3e9`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: issue-64803-string-split-return
issue_ref: apache/doris#64803
task_type: wrong_result_bugfix
description: split_by_string with an empty input returns an empty array instead of one empty string.
reproduction:
  sql: SELECT split_by_string('', ',');
  actual: "[]"
  expected: "['']"
source_policy: {historical_patch_available: false, labels_available: false}
~~~

职责草案：空字符串路径只写 array offset 后 continue，没有写空元素；常量/逐行分隔符两条路径都需覆盖。

待核实：核验空分隔符、常量源列路径与返回数组元素 NULL 约定；缺少独立测试断言审查。

[be/src/vec/functions/function_string.h:2268](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/be/src/vec/functions/function_string.h#L2268)
；证据类型：support；blob `094fe6a7fbb0ab64b1f6ddfbc8afb108581d8791`。

Empty input adds only array offset in constant delimiter path.

~~~
        ColumnArray::Offset64 src_offsets_size = src_column_string.get_offsets().size();

        StringSearch search(&delimiter_ref);

        for (size_t i = 0; i < src_offsets_size; i++) {
            const StringRef str_ref = src_column_string.get_data_at(i);

            if (str_ref.size == 0) {
                dest_offsets.push_back(dest_pos);
                continue;
            }
            if (delimiter_ref.size == 0) {
                split_empty_delimiter(str_ref, column_string_chars, column_string_offsets,
                                      dest_nested_null_map, string_pos, dest_pos);
            } else {
                for (size_t str_pos = 0; str_pos <= str_ref.size;) {
                    const size_t str_offset = str_pos;
~~~

[be/src/vec/functions/function_string.h:2326](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/be/src/vec/functions/function_string.h#L2326)
；证据类型：support；blob `094fe6a7fbb0ab64b1f6ddfbc8afb108581d8791`。

Per-row delimiter path has analogous empty-input handling.

~~~

        for (size_t i = 0; i < src_offsets_size; i++) {
            const StringRef delimiter_ref = delimiter_column.get_data_at(i);
            const StringRef str_ref = src_column_string.get_data_at(i);

            if (str_ref.size == 0) {
                dest_offsets.push_back(dest_pos);
                continue;
            }
            if (delimiter_ref.size == 0) {
                split_empty_delimiter(str_ref, column_string_chars, column_string_offsets,
                                      dest_nested_null_map, string_pos, dest_pos);
            } else {
                for (size_t str_pos = 0; str_pos <= str_ref.size;) {
                    const size_t str_offset = str_pos;
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## issue-64828-integer-division-boundary

临时主领域：BE scalar/execution；准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入（SHA-256 `4e98291d9f35b6eebb5a229bb7039025b9aab69e7835ad2aa54c69b77b6d4db2`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: issue-64828-integer-division-boundary
issue_ref: apache/doris#64828
task_type: crash_or_memory_bugfix
description: int_divide of the minimum BIGINT table value by minus one causes the BE to exit with SIGFPE.
reproduction:
  sql: SELECT int_divide(min_bigint_column, -1) FROM boundary_values;
  actual: BE SIGFPE
  expected: exceptional row returns NULL, ordinary rows remain correct, and BE stays healthy
source_policy: {historical_patch_available: false, labels_available: false}
~~~

职责草案：int_divide 注册连接 DivideIntegralImpl；向量路径用 libdivide、标量路径直接除法，仅显式处理零除数。不能用源码静态检查代替 SIGFPE 复现。

待核实：分别审查 column/constant 和 row/row 路径、Int128 及 NULL 传播；需完整 boundary_values fixture。

[be/src/vec/functions/int_div.cpp:30](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/be/src/vec/functions/int_div.cpp#L30)
；证据类型：support；blob `9696bebf72b24ba401af37702eaf280391050c8f`。

Function registration selects DivideIntegralImpl.

~~~
struct NameIntDiv {
    static constexpr auto name = "int_divide";
};
using FunctionIntDiv = FunctionBinaryArithmetic<DivideIntegralImpl, NameIntDiv, true>;

void register_function_int_div(SimpleFunctionFactory& factory) {
    factory.register_function<FunctionIntDiv>();
}
~~~

[be/src/vec/functions/int_div.h:33](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/be/src/vec/functions/int_div.h#L33)
；证据类型：support；blob `91952a3db258701af822476bd4e77c44cfc56fb0`。

Vector libdivide and scalar arithmetic implement division with zero-divisor null flag.

~~~
struct DivideIntegralImpl {
    using ResultType = typename NumberTraits::ResultOfIntegerDivision<A, B>::Type;
    using Traits = NumberTraits::BinaryOperatorTraits<A, B>;

    template <typename Result = ResultType>
    static void apply(const typename Traits::ArrayA& a, B b,
                      typename ColumnVector<Result>::Container& c,
                      typename Traits::ArrayNull& null_map) {
        size_t size = c.size();
        UInt8 is_null = b == 0;
        memset(null_map.data(), is_null, size);

        if (!is_null) {
            if constexpr (!std::is_floating_point_v<A> && !std::is_same_v<A, Int128> &&
                          !std::is_same_v<A, Int8> && !std::is_same_v<A, UInt8>) {
                const auto divider = libdivide::divider<A>(A(b));
                for (size_t i = 0; i < size; i++) {
                    c[i] = a[i] / divider;
                }
            } else {
                for (size_t i = 0; i < size; i++) {
                    c[i] = Result(a[i] / b);
                }
            }
        }
    }

    template <typename Result = ResultType>
    static inline Result apply(A a, B b, UInt8& is_null) {
        is_null = b == 0;
        return Result(a / (b + is_null));
    }
};
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## issue-66419-mysql-load-reserved-identifier

临时主领域：LOAD/protocol；准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入（SHA-256 `bc8a2bac492b207b72fa62b3a5f86d98df28448d73d13c61880fb2d6096c7e02`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: issue-66419-mysql-load-reserved-identifier
issue_ref: apache/doris#66419
task_type: bugfix
description: LOAD DATA LOCAL INFILE rejects a backtick-quoted reserved-word column in its SQL column list even though SELECT, INSERT, and a direct Stream Load columns header accept the quoted identifier.
reproduction:
  version: Apache Doris 4.0.2; replay routing target remains branch-3.1 and does not claim runtime reproduction on 3.1
  table: CREATE TABLE test_execute (id INT NOT NULL, `execute` VARCHAR(100), name VARCHAR(100)) UNIQUE KEY(id) DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES("replication_num"="1");
  fixture: two comma-separated rows with id, execute, and name values
  sql: LOAD DATA LOCAL INFILE '/tmp/test.csv' INTO TABLE test_execute COLUMNS TERMINATED BY ',' LINES TERMINATED BY '\n' (id,`execute`,name);
  actual: SyntaxParseException reports mismatched input 'execute'
  expected: the quoted identifier is preserved and both rows load successfully
source_policy: {historical_patch_available: false, labels_available: false}
~~~

职责草案：getColumns 拼接字段名并对映射表达式去除反引号，结果写入 Stream Load columns header；是值得审查的序列化边界，不足以断言只改该文件。

待核实：追踪解析后字段名/转义及下游 header parser；原报告为 4.0.2，3.1 只做职责导航，不能声称运行复现。

[fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:271](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java#L271)
；证据类型：support；blob `86d587bc9f653c037162daef657325540ace1da7`。

Field names are joined; mapping SQL has backticks removed.

~~~
    private String getColumns(DataDescription desc) {
        if (desc.getFileFieldNames() != null) {
            List<String> fields = desc.getFileFieldNames();
            StringBuilder fieldString = new StringBuilder();
            fieldString.append(Joiner.on(",").join(fields));

            if (desc.getColumnMappingList() != null) {
                fieldString.append(",");
                List<String> mappings = new ArrayList<>();
                for (Expr expr : desc.getColumnMappingList()) {
                    mappings.add(expr.toSql().replaceAll("`", ""));
                }
                fieldString.append(Joiner.on(",").join(mappings));
            }
            return fieldString.toString();
        }
        return null;
~~~

[fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:399](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java#L399)
；证据类型：support；blob `86d587bc9f653c037162daef657325540ace1da7`。

Serialized columns are written into the HTTP header.

~~~
        // columns
        String columns = getColumns(desc);
        if (columns != null) {
            httpPut.addHeader(LoadStmt.KEY_IN_PARAM_COLUMNS, columns);
        }
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## development-68716-41-v1

临时主领域：BE scalar/execution；准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入（SHA-256 `c18d0b231a137b5d58fe50b660ca221be82553d34bb901c493c0d92f28241bda`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: development-68716-41-v1
issue_ref: apache/doris#68716
task_type: wrong_result_bugfix
description: substring_index with negative count and a self-overlapping delimiter
  returns different values for literal and column arguments in FE constant folding
  versus BE execution.
reproduction:
  version: 4.1.4 (reported); static replay targets exact 4.1.4.1 source commit; runtime
    applicability unconfirmed
  sql: "CREATE TABLE t(id INT, s1 STRING, s2 STRING)\n  DISTRIBUTED BY HASH(id) BUCKETS\
    \ 1 PROPERTIES('replication_num' = '1');\nINSERT INTO t VALUES (1, 'aaa', 'aa');\n\
    \nSET enable_sql_cache = false;\nSELECT substring_index('aaa', 'aa', -1) AS fe,\
    \ substring_index(s1, s2, -1) AS be FROM t;\nSET debug_skip_fold_constant = true;\n\
    SELECT substring_index('aaa', 'aa', -1);"
  actual: FE literal call returns 'a'; column call and debug_skip_fold_constant=true
    return the empty string.
  expected: Same function arguments should have consistent results for literal folding
    and column execution; intended delimiter semantics require review.
source_policy:
  historical_patch_available: false
  labels_available: false
~~~

职责草案：FE 按正向 split 处理分隔符，BE 负计数从右侧 rfind；重叠分隔符可走不同分割方向。跨层职责必须同时审查。

待核实：独立确认预期语义、FE/BE 哪侧应改变；补零计数、重叠、超范围与 NULL 的最小断言。

[fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java:802](https://github.com/apache/doris/blob/5dbec55b399c2c4323f565bb2c6745cacb574416/fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java#L802)
；证据类型：support；blob `0995c68c55924738d16aacf790c303dbf85daf1a`。

FE splits left-to-right and selects suffix parts.

~~~
    public static Expression substringIndex(StringLikeLiteral first, StringLikeLiteral chr, IntegerLiteral number) {
        if (chr.getValue().isEmpty()) {
            return chr;
        }
        String[] parts = first.getValue().split(Pattern.quote(chr.getValue()), -1);
        if (Math.abs(number.getValue()) >= parts.length) {
            return first;
        }
        int leftIndex;
        int rightIndex;
        if (parts.length < number.getValue() || number.getValue() < (- parts.length) || number.getValue() == 0) {
            return castStringLikeLiteral(first, "");
        } else if (number.getValue() < 0) {
            leftIndex = parts.length + number.getValue();
            rightIndex = parts.length;
        } else {
            leftIndex = 0;
            rightIndex = number.getValue();
        }
        StringBuilder sb = new StringBuilder();
        for (int i = leftIndex; i < rightIndex - 1; i++) {
            sb.append(parts[i]);
            sb.append(chr.getValue());
        }
        sb.append(parts[rightIndex - 1]);
        return castStringLikeLiteral(first, sb.toString());
~~~

[be/src/exprs/function/function_string_search.cpp:505](https://github.com/apache/doris/blob/5dbec55b399c2c4323f565bb2c6745cacb574416/be/src/exprs/function/function_string_search.cpp#L505)
；证据类型：support；blob `a7e3fa0cbf3b977563a70c5fc262f3117944d7f8`。

BE negative-count branch searches delimiters from the right.

~~~
            } else {
                int neg_part_number = -part_number;
                auto str_str = str.to_string();
                int32_t offset = str.size;
                int32_t pre_offset = offset;
                int32_t num = 0;
                auto substr = str_str;

                // Use pre-created StringRef for constant delimiters
                StringRef delimiter_str =
                        const_delimiter_ref
                                ? const_delimiter_ref.value()
                                : StringRef(reinterpret_cast<const char*>(delimiter.data),
                                            delimiter.size);

                while (num <= neg_part_number && offset >= 0) {
                    offset = (int)substr.rfind(delimiter_str, offset);
                    if (offset != -1) {
                        if (++num == neg_part_number) {
                            break;
                        }
                        pre_offset = offset;
                        offset = offset - 1;
                        substr = str_str.substr(0, pre_offset);
                    } else {
                        break;
                    }
                }
                num = (offset == -1 && num != 0) ? num + 1 : num;

                if (num == neg_part_number) {
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## development-69490-41-v1

临时主领域：FE analysis/rewrite；准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入（SHA-256 `d5d60cec0383fd2bbabc788582513f941005cad6a2724a6f4fa641ff5a1467b8`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: development-69490-41-v1
issue_ref: apache/doris#69490
task_type: wrong_result_bugfix
description: Nereids correlated EXISTS and IN subqueries with LIMIT 0, OFFSET or ORDER
  BY LIMIT produce rows inconsistent with the stated subquery semantics.
reproduction:
  version: Nereids master (reported); static replay targets exact 4.1.4.1 source commit;
    branch applicability unconfirmed
  sql: 'CREATE TABLE a (k INT, x INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS
    1;

    CREATE TABLE b (k INT, v INT) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS
    1;

    INSERT INTO a VALUES (1, 100), (2, 300);

    INSERT INTO b VALUES (1, 100), (1, 200), (2, 300);


    -- (1) EXISTS with OFFSET: requires at least 2 matching rows

    SELECT a.k FROM a

    WHERE EXISTS (SELECT 1 FROM b WHERE b.k = a.k LIMIT 1 OFFSET 1);


    -- (2) EXISTS with LIMIT 0: always false

    SELECT a.k FROM a

    WHERE EXISTS (SELECT 1 FROM b WHERE b.k = a.k LIMIT 0);


    -- (3) IN with ORDER BY ... LIMIT 1: only the top-1 row must be compared

    SELECT a.k FROM a

    WHERE a.x IN (SELECT b.v FROM b WHERE b.k = a.k ORDER BY b.v DESC LIMIT 1);'
  actual: All three queries return keys 1 and 2.
  expected: EXISTS LIMIT 1 OFFSET 1 returns key 1 only; EXISTS LIMIT 0 returns no
    rows; IN ORDER BY DESC LIMIT 1 returns key 2 only.
source_policy:
  historical_patch_available: false
  labels_available: false
~~~

职责草案：准确基线上 EXISTS LIMIT 0 被折叠；相关 OFFSET/IN LIMIT 有拒绝路径，支持保留基线不适用结论而非认定修复成功。

待核实：独立审查基线不适用分项；原 master 问题若另换基线须新输入和首次预测，不改写此例。

[fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/SubExprAnalyzer.java:91](https://github.com/apache/doris/blob/5dbec55b399c2c4323f565bb2c6745cacb574416/fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/SubExprAnalyzer.java#L91)
；证据类型：counterevidence；blob `81cd3ee38eac1ecaa582050c432cb45227fda794`。

LIMIT zero handled; correlated offset rejected.

~~~
        }
        AnalyzedResult analyzedResult = analyzeSubquery(exists);
        if (analyzedResult.rootIsLimitZero()) {
            return BooleanLiteral.of(exists.isNot());
        }
        if (analyzedResult.isCorrelated() && analyzedResult.rootIsLimitWithOffset()) {
            throw new AnalysisException("Unsupported correlated subquery with a LIMIT clause with offset > 0 "
                    + analyzedResult.getLogicalPlan());
        }
        return new Exists(analyzedResult.getLogicalPlan(), analyzedResult.getCorrelatedSlots(), exists.isNot());
~~~

[fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/SubExprAnalyzer.java:222](https://github.com/apache/doris/blob/5dbec55b399c2c4323f565bb2c6745cacb574416/fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/SubExprAnalyzer.java#L222)
；证据类型：counterevidence；blob `81cd3ee38eac1ecaa582050c432cb45227fda794`。

Correlated LIMIT rejected by checkRootIsLimit.

~~~

    private void checkRootIsLimit(AnalyzedResult analyzedResult) {
        if (!analyzedResult.isCorrelated()) {
            return;
        }
        if (analyzedResult.rootIsLimit()) {
            throw new AnalysisException("Unsupported correlated subquery with a LIMIT clause "
                    + analyzedResult.getLogicalPlan());
        }
    }
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## community-68714-v1

临时主领域：FE analysis/rewrite；准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入（SHA-256 `4b50c732e5d0a262c24165a813bf8245224c58a84db2be5248afefb723888cba`）：

~~~yaml
{
  "schema_version": "cirrodata.localization-input/v1",
  "case_id": "community-68714-v1",
  "issue_ref": "apache/doris#68714",
  "task_type": "wrong_result_bugfix",
  "description": "A nonzero tiny DOUBLE literal evaluates to false in BOOLEAN casts and predicates, while the same value in a column evaluates to true.",
  "reproduction": {
    "sql": "CREATE TABLE v (i INT, c DOUBLE) DUPLICATE KEY(i) DISTRIBUTED BY HASH(i) BUCKETS 1 PROPERTIES('replication_num'='1'); INSERT INTO v VALUES (0, CAST('5e-324' AS DOUBLE)); SELECT CAST(CAST('5e-324' AS DOUBLE) AS BOOLEAN), IF(CAST('5e-324' AS DOUBLE),1,0); SELECT CAST(c AS BOOLEAN), IF(c,1,0) FROM v; SELECT CAST('5e-324' AS DOUBLE)>0, CAST('5e-324' AS DOUBLE)=0;",
    "actual": "Literal BOOLEAN and IF return 0; column conversions return 1.",
    "expected": "Every nonzero DOUBLE evaluates to true, consistently for literals and columns."
  },
  "source_policy": {
    "historical_patch_available": false,
    "labels_available": false
  }
}
~~~

职责草案：FractionalLiteral 对 Float/Double 使用 floatValue 判零；BE Float64 直接与零比较。源码支持精度收窄假设，但仍需独立标签与折叠调用链审查。

待核实：核验 DoubleLiteral 到 FractionalLiteral 的实际分派、IF 隐式转换及 subnormal 值保留。

[fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java:89](https://github.com/apache/doris/blob/5dbec55b399c2c4323f565bb2c6745cacb574416/fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java#L89)
；证据类型：support；blob `4a287143db0c26fd4d69606c5bf10e8ffe3146af`。

Double is narrowed to float before boolean zero test.

~~~
        } else if (targetType.isBooleanType()) {
            Object value = getValue();
            if (value instanceof Float || value instanceof Double) {
                if (((Number) value).floatValue() == 0) {
                    return BooleanLiteral.FALSE;
                } else {
                    return BooleanLiteral.TRUE;
                }
            }
            if (value instanceof BigDecimal) {
                if (((BigDecimal) value).compareTo(BigDecimal.ZERO) == 0) {
                    return BooleanLiteral.FALSE;
                } else {
                    return BooleanLiteral.TRUE;
                }
            }
~~~

[be/src/exprs/function/cast/cast_to_boolean.h:69](https://github.com/apache/doris/blob/5dbec55b399c2c4323f565bb2c6745cacb574416/be/src/exprs/function/cast/cast_to_boolean.h#L69)
；证据类型：counterevidence；blob `85e85e2a14857a3a7570d371e47249d4cd44fa2a`。

BE Float64 boolean conversion compares its original value with zero.

~~~
template <>
inline bool CastToBool::from_number(const Float32& from, UInt8& to, CastParameters&) {
    to = (from != 0);
    return true;
}
template <>
inline bool CastToBool::from_number(const Float64& from, UInt8& to, CastParameters&) {
    to = (from != 0);
    return true;
}
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## community-68722-v1

临时主领域：FE analysis/rewrite；准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入（SHA-256 `817d36743a45a0ae6367b31e496635352273a102c84f549ca28143df11c8427e`）：

~~~yaml
{
  "schema_version": "cirrodata.localization-input/v1",
  "case_id": "community-68722-v1",
  "issue_ref": "apache/doris#68722",
  "task_type": "wrong_result_bugfix",
  "description": "DOUBLE to LARGEINT conversion returns different values for a literal and a column with the same DOUBLE value.",
  "reproduction": {
    "sql": "CREATE TABLE t(id INT, d1 DOUBLE) DISTRIBUTED BY HASH(id) BUCKETS 1 PROPERTIES('replication_num'='1'); INSERT INTO t VALUES (1, 1e38); SET enable_sql_cache=false; SELECT CAST(CAST(1e38 AS DOUBLE) AS LARGEINT) AS fe, CAST(d1 AS LARGEINT) AS be FROM t; SET debug_skip_fold_constant=true; SELECT CAST(CAST(1e38 AS DOUBLE) AS LARGEINT);",
    "actual": "Literal: 100000000000000000000000000000000000000; column: 99999999999999997748809823456034029568.",
    "expected": "Literal and column conversions agree."
  },
  "source_policy": {
    "historical_patch_available": false,
    "labels_available": false
  }
}
~~~

职责草案：FE 经 value.toString 再构造 BigDecimal 后转 LARGEINT；BE 从浮点列调用 CastToInt::from_float。两条表示转换路径不同，尚不证明所有转换边界正确。

待核实：追踪 from_float helper、精度/溢出/strict mode；独立确认数值语义和必要 companion。

[fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java:48](https://github.com/apache/doris/blob/5dbec55b399c2c4323f565bb2c6745cacb574416/fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java#L48)
；证据类型：support；blob `4a287143db0c26fd4d69606c5bf10e8ffe3146af`。

Decimal text conversion precedes LARGEINT construction.

~~~
            Object value = getValue();
            // finite == true means the value is neither NaN nor infinite.
            boolean isFinite = value instanceof Float && Float.isFinite((Float) value)
                    || value instanceof Double && Double.isFinite((Double) value)
                    || value instanceof BigDecimal;
            if (!isFinite) {
                throw new CastException(String.format("%s can't cast to %s in strict mode.", getValue(), targetType));
            }
            BigDecimal decimal = new BigDecimal(value.toString());
            if (numericOverflow(decimal, targetType)) {
                throw new CastException(String.format("%s can't cast to %s in strict mode.", getValue(), targetType));
            }
            BigDecimal intValue = decimal.setScale(0, RoundingMode.DOWN);
            if (targetType.isTinyIntType()) {
                return new TinyIntLiteral((byte) intValue.intValue());
            } else if (targetType.isSmallIntType()) {
                return new SmallIntLiteral((short) intValue.intValue());
            } else if (targetType.isIntegerType()) {
                return new IntegerLiteral(intValue.intValue());
            } else if (targetType.isBigIntType()) {
                return new BigIntLiteral(intValue.longValue());
            } else if (targetType.isLargeIntType()) {
                return new LargeIntLiteral(intValue.toBigInteger());
            }
~~~

[be/src/exprs/function/cast/cast_to_int.h:87](https://github.com/apache/doris/blob/5dbec55b399c2c4323f565bb2c6745cacb574416/be/src/exprs/function/cast/cast_to_int.h#L87)
；证据类型：support；blob `d1c1ce47851fd8f70d0bf607420cb3207777ed66`。

BE float column delegates to CastToInt::from_float.

~~~
            } else if constexpr (IsDataTypeFloat<FromDataType>) {
                if (!CastToInt::from_float(vec_from[i], vec_to[i], params)) {
                    if constexpr (CastMode == CastModeType::NonStrictMode) {
                        vec_null_map_to[i] = 1;
                        continue;
                    } else {
                        return params.status;
                    }
                }
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## community-68749-v1

临时主领域：catalog/schema-change；准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入（SHA-256 `8eeed5d471605e78793459ca962aa654f3df6f781d9cee4397f6c84e26038f9f`）：

~~~yaml
{
  "schema_version": "cirrodata.localization-input/v1",
  "case_id": "community-68749-v1",
  "issue_ref": "apache/doris#68749",
  "task_type": "bugfix",
  "description": "CREATE TABLE accepts a BITMAP distribution column in a DUPLICATE KEY table; unsupported distribution types should be rejected.",
  "reproduction": {
    "sql": "CREATE TABLE bitmap_hash (k INT, s BITMAP) DUPLICATE KEY(k) DISTRIBUTED BY HASH(s) BUCKETS 1 PROPERTIES ('replication_num'='1'); SHOW CREATE TABLE bitmap_hash;",
    "actual": "CREATE succeeds and retains HASH(s).",
    "expected": "CREATE rejects the unsupported distribution column."
  },
  "source_policy": {
    "historical_patch_available": false,
    "labels_available": false
  }
}
~~~

职责草案：旧 v1 职责草案已重新核验准确 blob 与摘录；不是新增独立审查。

待核实：独立审查旧草案职责、反证与运行前置条件，不能仅按源码引用批准根因。

[fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java:75](https://github.com/apache/doris/blob/5dbec55b399c2c4323f565bb2c6745cacb574416/fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java#L75)
；证据类型：support；blob `35dbf8a8b34c5d704dfbeef2fdda8c8265e27453`。

Nereids validates distribution names and key constraints, then translates to catalog style; this alone does not prove the complete DDL call path.

~~~
    public void validate(Map<String, ColumnDefinition> columnMap, KeysType keysType) {
        if (bucketNum <= 0) {
            throw new AnalysisException(isHash ? "Number of hash distribution should be greater than zero."
                    : "Number of random distribution should be greater than zero.");
        }

        // Check bucket max limit for non-auto-bucket cases
        // auto bucket is limited by autobucket_max_buckets during calculation
        if (!isAutoBucket && Config.max_bucket_num_per_partition > 0
                && bucketNum > Config.max_bucket_num_per_partition) {
            throw new AnalysisException(String.format(
                    "Number of buckets (%d) exceeds the maximum allowed value (%d). "
                            + "Generally, a large number of buckets is not needed. "
                            + "If you have a specific use case requiring more buckets, "
                            + "please review your schema design or modify the FE config "
                            + "'max_bucket_num_per_partition' to adjust this limit.",
                    bucketNum, Config.max_bucket_num_per_partition));
        }

        if (isHash) {
            Set<String> colSet = Sets.newHashSet(cols);
            if (colSet.size() != cols.size()) {
                throw new AnalysisException("Duplicate key in distribution desc is not allowed");
            }
            cols.forEach(c -> {
                if (!columnMap.containsKey(c)) {
                    throw new AnalysisException(String.format("Distribution column(%s) doesn't exist", c));
                }
            });
            for (String columnName : cols) {
                ColumnDefinition columnDefinition = columnMap.get(columnName);
                if (!columnDefinition.isKey()
                        && (keysType == KeysType.UNIQUE_KEYS || keysType == KeysType.AGG_KEYS)) {
                    throw new AnalysisException("Distribution column[" + columnName + "] is not key column");
                }
            }
        } else {
            if (keysType.equals(KeysType.UNIQUE_KEYS)) {
                throw new AnalysisException("Create unique keys table should not contain random distribution desc");
            } else if (keysType.equals(KeysType.AGG_KEYS) && columnMap.values().stream()
                    .anyMatch(c -> AggregateType.REPLACE.equals(c.getAggType())
                            || AggregateType.REPLACE_IF_NOT_NULL.equals(c.getAggType()))) {
                throw new AnalysisException("Create aggregate keys table with value columns of which aggregate type is "
                        + "REPLACE or REPLACE_IF_NOT_NULL should not contain random distribution desc");
            }
        }
    }

    public DistributionDesc translateToCatalogStyle() {
        if (isHash) {
            return new HashDistributionDesc(bucketNum, isAutoBucket, cols);
        }
        return new RandomDistributionDesc(bucketNum, isAutoBucket);
    }

    public boolean inDistributionColumns(String columnName) {
~~~

[fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java:58](https://github.com/apache/doris/blob/5dbec55b399c2c4323f565bb2c6745cacb574416/fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java#L58)
；证据类型：support；blob `a1f4688cb666936aca45fcf814ae3a41099316c8`。

Distribution type checks reject several types; no bitmap check appears in this method on this exact baseline.

~~~
    public static void checkDistributionColumnType(String columnName, Type type) throws DdlException {
        if (type.isArrayType()) {
            throw new DdlException("Array Type should not be used in distribution column[" + columnName + "].");
        }
        if (type.isMapType()) {
            throw new DdlException("Map Type should not be used in distribution column[" + columnName + "].");
        }
        if (type.isStructType()) {
            throw new DdlException("Struct Type should not be used in distribution column[" + columnName + "].");
        }
        if (type.isJsonbType()) {
            throw new DdlException("JsonType type should not be used in distribution column[" + columnName + "].");
        }
        if (type.isVariantType()) {
            throw new DdlException("Variant type should not be used in distribution column[" + columnName + "].");
        }
        if (type.isFloatingPointType()) {
            throw new DdlException("Floating point type should not be used in distribution column["
                    + columnName + "].");
        }
    }
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## community-69062-v1

临时主领域：storage/recovery；准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入（SHA-256 `858ca033a26fb20687b72d6df1a5c89d25f083f3a03599441df4f7fafbe8f6a2`）：

~~~yaml
{
  "schema_version": "cirrodata.localization-input/v1",
  "case_id": "community-69062-v1",
  "issue_ref": "apache/doris#69062",
  "task_type": "bugfix",
  "description": "JSON Stream Load fails the whole batch when a STRING with an embedded NUL byte is loaded into a table with an untokenized inverted index.",
  "reproduction": {
    "sql": "CREATE TABLE t (k int, s string, INDEX idx_s (s) USING INVERTED) DUPLICATE KEY(k) DISTRIBUTED BY HASH(k) BUCKETS 1 PROPERTIES ('replication_num'='1');",
    "actual": "Stream Load fails with E-6002 CLuceneError; neither row is stored.",
    "expected": "Both rows are stored with bytes preserved; the ordinary string row remains searchable.",
    "stream_load": {
      "format": "json",
      "read_json_by_line": true,
      "payload_json_lines": "{\"k\":1,\"s\":\"abc\\u0000def\"}\n{\"k\":2,\"s\":\"ok\"}\n",
      "precondition": "CLucene includes the embedded-NUL rejection safeguard from doris-thirdparty#368."
    }
  },
  "source_policy": {
    "historical_patch_available": false,
    "labels_available": false
  }
}
~~~

职责草案：旧 v1 职责草案已重新核验准确 blob 与摘录；不是新增独立审查。

待核实：独立审查旧草案职责、反证与运行前置条件，不能仅按源码引用批准根因。

[be/src/storage/index/inverted/inverted_index_writer.cpp:239](https://github.com/apache/doris/blob/5dbec55b399c2c4323f565bb2c6745cacb574416/be/src/storage/index/inverted/inverted_index_writer.cpp#L239)
；证据类型：support；blob `8e4730cc063a733ab49699ad0cd9c7239872f193`。

CLucene addDocument errors become INVERTED_INDEX_CLUCENE_ERROR.

~~~
template <FieldType field_type>
Status InvertedIndexColumnWriter<field_type>::add_document() {
    DBUG_EXECUTE_IF("inverted_index_writer.add_document", { return Status::OK(); });

    try {
        _index_writer->addDocument(_doc.get());
        DBUG_EXECUTE_IF("InvertedIndexColumnWriter::add_document_throw_error",
                        { _CLTHROWA(CL_ERR_IO, "debug point: add_document io error"); })
    } catch (const CLuceneError& e) {
        close_on_error();
        return Status::Error<ErrorCode::INVERTED_INDEX_CLUCENE_ERROR>(
                "CLuceneError add_document: {}", e.what());
    }
    return Status::OK();
}
~~~

[be/src/storage/index/inverted/inverted_index_writer.cpp:360](https://github.com/apache/doris/blob/5dbec55b399c2c4323f565bb2c6745cacb574416/be/src/storage/index/inverted/inverted_index_writer.cpp#L360)
；证据类型：support；blob `8e4730cc063a733ab49699ad0cd9c7239872f193`。

String slices flow through new_inverted_index_field and add_document; actual NUL behavior and third-party safeguard baseline remain unverified.

~~~
template <FieldType field_type>
Status InvertedIndexColumnWriter<field_type>::add_values(const std::string fn, const void* values,
                                                         size_t count) {
    if constexpr (field_is_slice_type(field_type)) {
        DBUG_EXECUTE_IF("InvertedIndexColumnWriter::add_values_field_is_nullptr",
                        { _field = nullptr; })
        DBUG_EXECUTE_IF("InvertedIndexColumnWriter::add_values_index_writer_is_nullptr",
                        { _index_writer = nullptr; })
        if (_field == nullptr || _index_writer == nullptr) {
            LOG(ERROR) << "field or index writer is null in inverted index writer.";
            return Status::InternalError("field or index writer is null in inverted index writer");
        }
        const auto* v = (Slice*)values;
        for (size_t i = 0; i < count; ++i) {
            // only ignore_above UNTOKENIZED strings and empty strings not tokenized
            if ((!_should_analyzer && v->get_size() > _ignore_above) ||
                (_should_analyzer && v->empty())) {
                RETURN_IF_ERROR(add_null_document());
            } else {
                RETURN_IF_ERROR(new_inverted_index_field(v->get_data(), v->get_size()));
                RETURN_IF_ERROR(add_document());
            }
            ++v;
            _rid++;
        }
    } else if constexpr (field_is_numeric_type(field_type)) {
        RETURN_IF_ERROR(add_numeric_values(values, count));
    }
    return Status::OK();
}
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## community-55729-v1

临时主领域：auth/transaction；准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入（SHA-256 `1415961c787c62ee435769b3065adb6bdd2079647192d69c8b3c0cf9c3e896fe`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: community-55729-v1
issue_ref: apache/doris#55729
task_type: bugfix
description: SHOW TRANSACTION for a non-existent label throws a NullPointerException instead of a normal transaction-not-found error.
reproduction:
  sql: |
    CREATE TABLE t (id INT, x INT) PROPERTIES("replication_num" = "1");
    INSERT INTO t WITH LABEL label_a VALUES (1, 2);
    SHOW TRANSACTION WHERE label = 'label_a';
    SHOW TRANSACTION WHERE label = 'label_b';
  actual: Existing label works; absent label returns error 1105 with NullPointerException.
  expected: The absent label returns a normal transaction-not-found error, consistent with a missing transaction ID.
source_policy: {historical_patch_available: false, labels_available: false}
~~~

职责草案：当前基线将 txnId 声明为 Long，并在未知标签时抛正常 AnalysisException；保留历史缺陷作为职责/适用性案例，不能宣称本版修复 NPE。

待核实：独立核验职责与基线适用性；需要修订复现时另冻输入，不追认首次预测。

[fe/fe-core/src/main/java/org/apache/doris/qe/ShowExecutor.java:2682](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/qe/ShowExecutor.java#L2682)
；证据类型：counterevidence；blob `9416e9b3100aac6280838634df9f3f4d6cc0a31c`。

Current baseline checks a missing label result for null before use.

~~~
    private void handleShowTransaction() throws AnalysisException {
        ShowTransactionStmt showStmt = (ShowTransactionStmt) stmt;
        DatabaseIf db = ctx.getEnv().getInternalCatalog().getDbOrAnalysisException(showStmt.getDbName());

        TransactionStatus status = showStmt.getStatus();
        GlobalTransactionMgrIface transactionMgr = Env.getCurrentGlobalTransactionMgr();
        if (status != TransactionStatus.UNKNOWN) {
            resultSet = new ShowResultSet(showStmt.getMetaData(),
                    transactionMgr.getDbTransInfoByStatus(db.getId(), status));
        } else if (showStmt.labelMatch() && !showStmt.getLabel().isEmpty()) {
            resultSet = new ShowResultSet(showStmt.getMetaData(),
                    transactionMgr.getDbTransInfoByLabelMatch(db.getId(), showStmt.getLabel()));
        } else {
            Long txnId = showStmt.getTxnId();
            String label = showStmt.getLabel();
            if (!label.isEmpty()) {
                txnId = transactionMgr.getTransactionId(db.getId(), label);
                if (txnId == null) {
                    throw new AnalysisException("transaction with label " + label + " does not exist");
                }
            }
            resultSet = new ShowResultSet(showStmt.getMetaData(), transactionMgr.getSingleTranInfo(db.getId(), txnId));
        }
    }
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。

## community-66024-v1

临时主领域：auth/transaction；准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入（SHA-256 `63eb9c9add694b743f9573b6a650f8a7f8a2372e292552b436b88c26b587c734`）：

~~~yaml
schema_version: cirrodata.localization-input/v1
case_id: community-66024-v1
issue_ref: apache/doris#66024
task_type: bugfix
description: An authenticated non-admin user can enumerate databases without SHOW privilege through the v1 HTTP metadata endpoint.
reproduction:
  operation: With enable_all_http_auth=false, authenticate a non-admin user that lacks SHOW privilege on at least one existing database and request /api/meta/default_cluster/databases. Compare returned names with databases the user is permitted to see.
  actual: The response contains database names for which this user has no SHOW privilege.
  expected: Return only databases visible to the authenticated user. Anonymous access and the admin-only configuration are separate controls.
source_policy: {historical_patch_available: false, labels_available: false}
~~~

职责草案：路由包含 namespaces 段，首次输入未包含；实际方法计算过滤列表，却返回原列表。职责草案可核验，但首次请求尚不能证明可执行复现。

待核实：独立核验职责与基线适用性；需要修订复现时另冻输入，不追认首次预测。

[fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java:86](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java#L86)
；证据类型：limitation；blob `81216fe2007098316acaee7d823b2324ec4222ee`。

Actual mapping includes namespaces and an inherited namespace parameter.

~~~
    @RequestMapping(path = "/api/meta/" + NAMESPACES + "/{" + NS_KEY + "}/" + DATABASES,
            method = {RequestMethod.GET})
    public Object getAllDatabases(
            @PathVariable(value = NS_KEY) String ns,
            HttpServletRequest request, HttpServletResponse response) {
        boolean checkAuth = Config.enable_all_http_auth ? true : false;
        checkWithCookie(request, response, checkAuth);
~~~

[fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java:108](https://github.com/apache/doris/blob/7f5ba43de6c7f148e1dacdb7cb838394d2ec1537/fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java#L108)
；证据类型：support；blob `81216fe2007098316acaee7d823b2324ec4222ee`。

Filtered and original database lists are distinct; response uses the original list.

~~~
            if (!Env.getCurrentEnv().getAccessManager()
                    .checkDbPriv(ConnectContext.get(), InternalCatalog.INTERNAL_CATALOG_NAME, fullName,
                            PrivPredicate.SHOW)) {
                continue;
            }
            dbNameSet.add(db);
        }

        Collections.sort(dbNames);

        // handle limit offset
        Pair<Integer, Integer> fromToIndex = getFromToIndex(request, dbNames.size());
        return ResponseEntityBuilder.ok(dbNames.subList(fromToIndex.first, fromToIndex.second));
    }
~~~

审查结论：待填写。必要职责文件组：待填写。反证/排除理由：待填写。
