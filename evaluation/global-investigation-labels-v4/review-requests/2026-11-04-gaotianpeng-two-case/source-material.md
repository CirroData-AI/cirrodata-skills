# gaotianpeng：#51008 / #51188 独立职责复核材料

这是对已有 kingstar158 参与者审核的独立复核请求，不作废原结论，也不要求重做全部六例。
实际审查人：gaotianpeng；当前状态：待逐例确认。指派和发送材料不等于已完成审查。

材料仅复用冻结输入及准确源码摘录，不展示预测、排名、已有参与者结论或历史修复 patch。
源码摘录由已看过预测的分析者选择，属于辅助审查材料；独立核验不等于自主发现或 held-out。
审查前请核对准确基线的完整上下文、必要职责文件组及反证，再填写同目录 review-form.md。

本包只请求 source-only 职责标签；不要求编译、运行、重启服务或应用补丁。
复现 fixture 不完整时可以支持职责草案同时注明运行仍待验证，也可以选择证据不足。
不能把已有错误检查/排空代码的存在，或问题描述中的历史现象，直接当作当前根因成立。

原职责包 SHA-256：`4e0433e13e8df88b4d738e4d57c50abfe1724d5d2edc21815316d26f2cd1d52f`。
源码基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。
本机只读 checkout：`/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31`；应读取该 commit，不替换为其他分支 HEAD。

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

## 范围与提交方式

最小复核重点：#51008 区分轻量路径与分布列校验的可达性；#51188 区分异步读取与异常排空的时序/互斥。
不要先看已有预测来反推职责。候选文件只是阅读入口，不能自动填成必要文件或编辑范围。
先填写职责组、必要 companion、只读上下文和排除项；如无额外 companion，请明确写“无”并说明理由。
可以通过当前对话转交逐例结论，不需要 GitHub 审批。原表不含已批准的默认选项。
本次两个案例的独立性需要按实际审查过程另行声明；此前十一例的确认不跨案例复用。

即使两例都获独立支持，也只条件性增加独立回应到 13、职责支持到 11；
领域适用性、无关上下文标注、规则外问题族和正式对照仍需核销，不据此自动通过整版验收。
