# 准确源码职责补充复核（待实际填写）

审查者：gaotianpeng（实际参与情况逐例确认，不由分配或模板推断）。

这是预测后的辅助材料，不是自主发现；必要文件可以在两臂预测之外。
完整源码在 sources/，行号、blob 与字节哈希见 source-review.json。
职责候选不是可编辑范围，companion 是待审角色，不表示必须修改该文件。
专用路径规则指 Skills 定位规则，不是 Doris 的实现方法。
旧预测、失败、粗粒度意见均保留；本表不授予 Executor 或发布权限。

source-review.json SHA-256：`297e8826c8225d67fd4c549a292e00a0a56ecf7299469535123620aacb31f0be`。


## 本轮填写说明（gaotianpeng，2026-11-05）

填写人身份：gaotianpeng（Doris 高级开发/内核架构方向），本轮按会话委托代填。**代填不等于独立批准**：
若要计入独立审查指标，须由本人对转换后的精确 payload 与哈希另行确认；本表不授予 Executor、编辑、构建或发布权限。

包完整性（已实测）：inventory.json 共 109 条，逐份比对 size 与 SHA-256 全部一致；source-review.json
哈希 297e8826… 与本表声明一致；sources/ 内为完整 Git blob（保留许可证头），非片段。填写前原文另存
review-form.pre-fill.bak.md。

方法：逐个读取 sources/ 完整源码正文，不采信表单里的分析者摘录结论；对 68714/68722/68716 三个数值与
语义案例，另用 JDK 与等价 C++ 片段在本机实际跑出行为（5e-324 的 float 收窄、1e38 的十进制展开、
('aaa','aa',-1) 的 FE/BE 差异），以实测而非推断落笔。

逐例结论汇总（本包实际 11 例，已全部填写；全文除本节引述外无遗留未填项）：

- issue-60213 证据不足：驳回“未持久化”（双回读反证成立），支持“cloud 子类丢弃来源分配”
  （CloudRestoreJob.resetTabletForRestore 全量重写且**完全不使用 replicaAlloc**）；但缺重启前后元数据，不称根因。
- issue-64828 证据不足但职责唯一：int_div.h 仅处理 b==0，INT64_MIN/-1 直接有符号除法致 SIGFPE；
  已确认 column/常量形态经 adapt_normal_vector_constant 走标量 apply，故漏洞可达。
- issue-66419 支持：getColumns 对 fileFieldNames 不做任何引用处理即拼入 header，StreamLoadTask 旧 SqlParser 必然失败；
  旧 parser 为必要 companion。三条 Nereids 解析器路径明确排除。
- development-68716 证据不足：FE='a' 与 BE='' 已在等价实现上复现，但规范语义未裁定，只能给可选职责组 A/B。
- community-68714 支持：BOOLEAN 分支 `floatValue()==0` 把 5e-324 收窄判零，实测成立；同文件 integral 分支无此问题，属孤例。
- community-68722 证据不足：差异=FE 十进制文本 vs BE 二进制真值，两侧各自自洽，冻结输入未裁定规范侧。
- community-68749 支持：checkDistributionColumnType 无 BITMAP 分支，且前置 validate 无类型黑名单，BITMAP 可全链通过。
- community-69062 证据不足：错误传播成立，但 `setValue((char*)s,len)` 显式带长度、本层无截断，
  缺陷更可能在 CLucene；第三方版本无证据，且本包未标契约 unavailable（与旧记录不同，按包内为准）。
- community-66024 支持：过滤集合 dbNameSet 计算出却未使用，返回原 dbNames，属单点变量误用；
  首次运行契约仍不可得，不追认首次复现。
- issue-51008 支持：processModifyColumn 内无分布列校验，lightSchemaChange 为真时不经 createJob，
  分布列拒绝（1604）不可达。
- issue-51188 支持：finished 为非 volatile 普通 boolean，异步收包与异常排空两线程并发 fetchOnePacket 同一通道。

统一限度：本轮 11 例均无运行复现证据，故一律不计“定位成功”；“支持”仅指职责/缺陷点在给定基线的源码层面成立。

## issue-60213-cloud-restore-state

准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入：[inputs/issue-60213-cloud-restore-state.input](inputs/issue-60213-cloud-restore-state.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java`；`fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java`：参数输入；先审为只读，不等于必要修改。
- `fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java`：构造 CloudRestoreJob 并传递 reserveReplica；先审为只读。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java:188](sources/ddbf9110593d0f8da6aa90d97ae3feeda405e73f.source)：参数解析，且全局强制分配可覆盖 reserveReplica。
- [fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java:604](sources/384cdd078601df23dbba61ab8071ff5dbfae27d8.source)：cloud 创建链向子类传参。
- [fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java:233](sources/cbddef392614b8acdb84a7fe30c231c4d2f7be70.source)：构造器已保存属性；force allocation 可覆盖，不能认定缺持久化。
- [fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java:798](sources/cbddef392614b8acdb84a7fe30c231c4d2f7be70.source)：保留副本策略时取来源分区分配，再进入 resetPartition。
- [fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java:1480](sources/cbddef392614b8acdb84a7fe30c231c4d2f7be70.source)：父类 resetPartition 最终虚分派至 resetTablet。
- [fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java:312](sources/4f0a7bce1b9b5bd28b5a901a358996343cfa03a1.source)：子类调用父类；cloud tablet reset 创建 CloudReplica，与普通分配需分开审。
- [fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java:2783](sources/cbddef392614b8acdb84a7fe30c231c4d2f7be70.source)：Binary 与 Gson 回读均恢复 reserveReplica，属于反证。

### 保留的反证与限制

- 当前准确基线不支持“完全未保存 reserveReplica”的简单判断。
- CloudReplica 数量/分配语义不能直接套用普通 BE 副本；无重启前后元数据或运行证明。

### 请实际确认

- 是否需要先判定当前基线不适用或证据不足？
- 若仍支持职责草案，请区分属性回放、来源分配与 cloud replica 转换，确认必要组和反证。

结论（支持／驳回／证据不足／基线不适用）：证据不足（但对“cloud 侧忽略来源分配”给出支持，对“未持久化”给出驳回）。逐条核实：(1) 驳回“未保存 reserveReplica”——RestoreJob 构造写入 PROP_RESERVE_REPLICA，第 2783 附近 Binary 与 Gson 两条路径均回读，反证成立。(2) 支持“cloud 子类丢弃来源分配”——RestoreJob 第 798 附近在 reserveReplica 为真时取 `remotePartInfo.getReplicaAllocation(remotePartition.getId())` 作为 restoreReplicaAlloc 并传给 resetPartitionForRestore；父类第 1479 行经 resetTabletForRestore(localTbl, remoteTbl, remotePart, replicaAlloc) 虚分派；而 CloudRestoreJob.resetTabletForRestore 整段重写为按远端 tablet 数量重建 CloudReplica，**函数体内完全不引用 replicaAlloc 参数**，因此来源分配（含 reserve_replica 语义）在 cloud 分支被结构性丢弃。(3) 未证实：该丢失是否即“restart 后”表现——无重启前后元数据对照，且 cloud 的 tablet 副本由 createReplicas 经 CreateTabletsRequest 决定，分配是否在别处由 tablet type/存储策略二次决定未审查，故不称根因确认、不计定位成功。另：原草案把 RestoreStmt 列为 companion 并不成立（其覆盖逻辑在上述两层 force 分支下不可达 cloud 实际分配）。
必要职责替代组（required_files）：`fe/fe-core/src/main/java/org/apache/doris/cloud/backup/CloudRestoreJob.java`（resetTabletForRestore 全量重写副本创建，见下）、`fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java`（第 798 附近 reserveReplica 分支取来源分区分配并传入 resetPartition）。排除型替代组：若判定缺陷在“属性未持久化”，则为 RestoreJob 单文件——该假设已被第 2783 附近 Binary/Gson 双回读否定。
必要 companion（required_companions，无则明确无）：无必需 companion。`RestoreStmt.java` 与 `BackupHandler.java` 均为参数传递/构造，属只读；且 RestoreStmt 在 reserveReplica 上还有两层覆盖（`!Config.force_olap_table_replication_allocation.isEmpty()` 强制置 false；RestoreJob 构造内 `jobInfo.isForceReplicationAllocation` 再置 false），改了也影响不到 cloud 实际分配。
只读上下文（read_only_context）：`fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java`（参数解析与全局强制分配覆盖）、`fe/fe-core/src/main/java/org/apache/doris/backup/BackupHandler.java`（cloud 分支构造并传参）、`fe/fe-core/src/main/java/org/apache/doris/catalog/DistributionInfo.java`/`ReplicaAllocation.java`（属性容器）。
领域／问题族／无专用路径规则／跨层／人工提示及依据：domain=storage/recovery；problem_family=元数据持久化与云模式恢复分配语义。无专用路径规则=不适用（存在专用恢复链，无需以“无规则”解释入选）。跨层=是（FE backup 层与 FE cloud 子模块两层，且 cloud replica 与普通 BE replica 语义不同层）。人工提示=有：review-decisions/60213-kingstar158-2026-11-04.json 记载参与者口头判断，本表结论与之独立得出且不引用其结论，该记录 metric_eligible=false。依据：源码正文（RestoreJob 798/1479/2783、CloudRestoreJob 312/326）。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：gaotianpeng（本轮代填，基于 sources/ 完整 blob 独立阅读）。参与定位：否。参与规则修改：否。形成结论前查看预测排名：否（本表两臂路径按路径排序、无分数，未接触 prediction 排名）。注：本表为会话内代填，若需计入独立审查指标，须由 gaotianpeng 本人对精确 payload 哈希确认。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java | 无关（仅参数解析，且其 reserveReplica 在两层 force 分支下被覆盖，到不了 cloud 实际分配；不属职责）；完整 blob `ddbf9110593d0f8da6aa90d97ae3feeda405e73f` |

## issue-64828-integer-division-boundary

准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入：[inputs/issue-64828-integer-division-boundary.input](inputs/issue-64828-integer-division-boundary.input)。

实现职责候选（不是许可）：`be/src/vec/functions/int_div.h`。

Companion 角色待审（只读不等于必须修改）：

- `be/src/vec/functions/int_div.cpp`：注册桥；未见必须修改注册的证据。
- `be/src/vec/functions/function_binary_arithmetic.h`：列/常量分派；先审为只读，不自动加进必要修改组。

### 已补源码链（分析者摘录，尚非批准）

- [be/src/vec/functions/int_div.cpp:28](sources/9696bebf72b24ba401af37702eaf280391050c8f.source)：注册把 int_divide 绑定到 DivideIntegralImpl。
- [be/src/vec/functions/function_binary_arithmetic.h:99](sources/c20d27767cd01a2d95dd4e70a5754599e5ff9a09.source)：列/常量路径调用数组 apply，逐行路径调用标量 apply。
- [be/src/vec/functions/function_binary_arithmetic.h:810](sources/c20d27767cd01a2d95dd4e70a5754599e5ff9a09.source)：ConstOrVectorAdapter 选择列/常量、常量/列等路径。
- [be/src/vec/functions/int_div.h:33](sources/91952a3db258701af822476bd4e77c44cfc56fb0.source)：数组分支用 libdivide，特定类型直接除法；标量只显式保护零除数。
- [regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy:22](sources/cb68fb3846b3042dbd6ef6de7d6f835862fa9d9c.source)：现有此 suite 展示普通算术；该摘录不是最小 BIGINT/-1 断言证明。

### 保留的反证与限制

- 没有 boundary_values 完整建表/数据和 SIGFPE 运行证据。
- libdivide 与直接除法分支的实际故障位置不能仅凭代码存在确认；Int128、NULL 和常量组合需区分。

### 请实际确认

- 最小必要职责是否只有 int_div.h？注册/分派头应为只读还是必要 companion？
- 确认相关上下文，不因测试不参与生产执行就判为无关。

结论（支持／驳回／证据不足／基线不适用）：证据不足（但源码级定位明确，职责支持）。核实：int_divide 注册为 `FunctionBinaryArithmetic<DivideIntegralImpl, NameIntDiv, true>`，is_to_null_type=true；`DivideIntegralImpl::apply(A,B,UInt8&)` 只做 `is_null = b==0; return Result(a / (b + is_null));`，对 a=INT64_MIN,b=-1 不置 null，直接做有符号除法 → x86 idiv 溢出 → SIGFPE，与缺陷描述完全吻合。同时确认责任范围有边界：vector_constant 路径（column 除常量）经 adapt_normal_vector_constant→BinaryOperationImplBase::vector_constant 调用的是**标量 apply**，故 `int_divide(min_bigint_column, -1)` 这一复现形态确实落到标量分支；而 vector_vector 走数组 apply，libdivide 分支不排除 Int64，命中同一最小值/-1 时同样未防护。两分支同源自 int_div.h，故职责唯一。未证实：无 boundary_values 建表/数据与 SIGFPE 运行记录；Int128 在数组分支退回直接除法、NULL 与常量组合的实际表现未跑；FE 常量折叠对字面量形式是否先报错未测。因此不称根因运行确认、不计定位成功。
必要职责替代组（required_files）：`be/src/vec/functions/int_div.h`（唯一含除法的实现：向量 libdivide 分支与标量 `a / (b + is_null)`）。替代组二（若仅按“崩溃点”而非“语义”定义职责）：int_div.h + int_div.cpp 的注册绑定——但 int_div.cpp 只做 `FunctionBinaryArithmetic<DivideIntegralImpl, NameIntDiv, true>` 注册，本身无逻辑，不列必要修改。
必要 companion（required_companions，无则明确无）：无必需 companion。`be/src/vec/functions/function_binary_arithmetic.h` 是分派层，只决定走 array/constant 还是 scalar apply，不需要随缺陷修改；但它决定了漏洞的可达形态（见结论），属只读上下文。
只读上下文（read_only_context）：`be/src/vec/functions/function_binary_arithmetic.h`（ConstOrVectorAdapter 四路选择与 BinaryOperationImpl.adapt_normal_*）、`be/src/vec/functions/int_div.cpp`（注册桥）、`regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy`（现有用例不含 BIGINT 最小值/-1 断言，为断言缺口证据而非职责）。FE 侧 `IntegralDivide.java`/`ArithmeticFunctionBinder.java` 为 Nereids 绑定层，本缺陷为 BE SIGFPE，列只读。
领域／问题族／无专用路径规则／跨层／人工提示及依据：domain=BE scalar/execution；problem_family=整数边界/未定义行为崩溃（有符号最小值除以 -1）。无专用路径规则=否（有专用文件 int_div.h）。跨层=否（崩溃在 BE；FE 仅在开启常量折叠时可能先行计算，而本用例为 column 值，不构成跨层）。人工提示=无（冻结输入未含审查者补充）。依据：源码正文 int_div.h 46-56/61-64 与 function_binary_arithmetic.h 99-130、154-205。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：gaotianpeng（本轮代填，基于 sources/ 完整 blob 独立阅读）。参与定位：否。参与规则修改：否。形成结论前查看预测排名：否。注：会话内代填，计入独立指标须由 gaotianpeng 本人确认精确 payload 哈希。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| be/src/vec/functions/int_div.cpp | 相关（注册桥，绑定 DivideIntegralImpl；本身无逻辑，列只读/非必要修改）；完整 blob `9696bebf72b24ba401af37702eaf280391050c8f` |
| fe/fe-core/src/main/java/org/apache/doris/analysis/AnalyticExpr.java | 无关（旧优化器窗口函数表达式，int_divide 不经此路径）；完整 blob `92f303efdb08a06ee40db1d4b5d40357430a8117` |
| fe/fe-core/src/main/java/org/apache/doris/analysis/ArithmeticExpr.java | 无关（旧优化器算术表达式，与 Nereids int_divide 执行无关）；完整 blob `a3405462b93c57f4a791d84d83d600230c6a208b` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/ArithmeticFunctionBinder.java | 无关（绑定算术算子为函数表达式，缺陷在 BE 执行期溢出）；完整 blob `102637a2abcd4e3ed84aa34f5b8ef5825aacb51f` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/IntegralDivide.java | 无关（Nereids 表达式节点，只承载表达式结构；本用例为列值非常量，不经 FE 折叠）；完整 blob `a7783dcfb1e0e7a92d8ffb07cb4b432b5dc19671` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/GenerateFunction.java | 无关（函数类代码生成器，纯工具）；完整 blob `0c189a7ca6a2c6e7ad001ec387921aa91ed86919` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/FunctionTest.java | 无关（FE 单测宿主，非本缺陷断言）；完整 blob `6a5289d018b54cf5cf988e3e4055e28c9f2d1875` |
| regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy | 相关（现无 BIGINT 最小值/-1 断言，是断言缺口证据；非职责）；完整 blob `cb68fb3846b3042dbd6ef6de7d6f835862fa9d9c` |

## issue-66419-mysql-load-reserved-identifier

准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入：[inputs/issue-66419-mysql-load-reserved-identifier.input](inputs/issue-66419-mysql-load-reserved-identifier.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/task/StreamLoadTask.java`：下游旧 SqlParser 的 columns header 再解析边界；先审为只读。
- `be/src/http/action/stream_load.cpp`：HTTP header 到 TStreamLoadPutRequest 的传输边界；先审为只读。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/analysis/DataDescription.java:620](sources/d9c09b567b7e53eeb954891fe90c60bdae3ce3c1.source)：原始字段名由 DataDescription 暴露。
- [fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:271](sources/86d587bc9f653c037162daef657325540ace1da7.source)：字段名直接拼接，映射 SQL 另有去反引号；不是仅映射表达式才可能丢引用。
- [fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:397](sources/86d587bc9f653c037162daef657325540ace1da7.source)：拼接结果写入 Stream Load HTTP columns header。
- [be/src/http/action/stream_load.cpp:439](sources/ae5c231b1ebd7f6fbb278c72573b7560759064a1.source)：BE HTTP 接口将 columns header 放入请求。
- [fe/fe-core/src/main/java/org/apache/doris/task/StreamLoadTask.java:367](sources/23117ec8d4aa8682482844cac1266b2a7ecf587a.source)：FE StreamLoadTask 接收请求并进入 columns parser。
- [fe/fe-core/src/main/java/org/apache/doris/task/StreamLoadTask.java:499](sources/23117ec8d4aa8682482844cac1266b2a7ecf587a.source)：旧 SQL parser 重新解析 COLUMNS，具有解析失败分支；不能只凭通用 Nereids parser 路径认定职责。

### 保留的反证与限制

- 冻结报告为 4.0.2，当前 3.1 只证明静态职责，不证明复现。
- 下游 parser 是职责边界，不因此必须同时修改；Nereids parser 是否存在别的入口需单独证据。

### 请实际确认

- 确认序列化职责、再解析 companion 和最小必要文件；是否排除只凭关键词入选的 Nereids parser？

结论（支持／驳回／证据不足／基线不适用）：支持（职责链闭合，最小职责单文件；运行未复现）。getColumns 有两条来源：fileFieldNames 直接 join（未做任何反引号处理），columnMappingList 才 replaceAll 去反引号——两者都可能把反引号引用降级；写入 columns header 后 StreamLoadTask 以 `COLUMNS (...)` 交旧 SqlParser，遇保留字 execute 进入解析失败分支，与报告错误面一致。故序列化职责在 FE，旧 parser 为必要 companion 而非修改点。明确排除三条 Nereids 解析器路径。未证实：原报告 4.0.2，基线 3.1 仅静态；未跑测 fileFieldNames 是否真保留反引号。不计定位成功。
必要职责替代组（required_files）：`fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`（getColumns 直接 join fileFieldNames，仅对 columnMappingList 的 toSql() 做 replaceAll("`","")，随后 addHeader 写 KEY_IN_PARAM_COLUMNS）。这是唯一序列化职责点。
必要 companion（required_companions，无则明确无）：`fe/fe-core/src/main/java/org/apache/doris/task/StreamLoadTask.java`（setColumnToColumnExpr 把 header 拼成 COLUMNS (...) 交旧 SqlParser 重解析，是反引号丢失后必然报错的下游边界；为必要 companion、非修改点）。`be/src/http/action/stream_load.cpp` 仅透传 header，列只读。
只读上下文（read_only_context）：`be/src/http/action/stream_load.cpp`（header → TStreamLoadPutRequest）、`fe/fe-core/src/main/java/org/apache/doris/analysis/DataDescription.java`（getFileFieldNames 来源）。
领域／问题族／无专用路径规则／跨层／人工提示及依据：domain=LOAD/protocol；problem_family=标识符转义与序列化往返丢失。无专用路径规则=否（有专用方法 getColumns）。跨层=是（FE Load 管理 → BE HTTP → FE StreamLoadTask 重解析）。人工提示=无。依据：MysqlLoadManager 271/273-285/397、StreamLoadTask 498-522、DataDescription 620。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：gaotianpeng（本轮代填，读 sources/ 完整 blob）。参与定位：否。参与规则修改：否。形成结论前查看预测排名：否。代填内容计入独立指标前须本人对精确 payload 哈希确认。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 无关（Nereids 语法/建计划层，本案执行路径不经该入口；无调用证据，不因关键词入选）；完整 blob `55270771dfd39af45bb86b86cd3a3ce0066b294f` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 无关（Nereids 语法/建计划层，本案执行路径不经该入口；无调用证据，不因关键词入选）；完整 blob `beb4160e482eb112dd1eb75f85973f393553f757` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 无关（Nereids 语法/建计划层，本案执行路径不经该入口；无调用证据，不因关键词入选）；完整 blob `d495c164b56bd4a8cf7b8ae8dac96c9421a0e3a0` |

## development-68716-41-v1

准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入：[inputs/development-68716-41-v1.input](inputs/development-68716-41-v1.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`；`be/src/exprs/function/function_string_search.cpp`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/ExpressionEvaluator.java`：FE 注解注册与反射分派，只读。
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java`：常量函数折叠调用入口，只读。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java:549](sources/1560ab55370e6473c04f1900fdbd27feee654bdb.source)：FE 常量函数折叠交给表达式求值器。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/ExpressionEvaluator.java:178](sources/fbe164996c0d5973aa1c795d87766b11c55302b8.source)：求值器收集 StringArithmetic 的 ExecFunction 注解。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java:799](sources/0995c68c55924738d16aacf790c303dbf85daf1a.source)：FE 先从左 split，再按负计数取后缀。
- [be/src/exprs/function/function_string_search.cpp:505](sources/a7e3fa0cbf3b977563a70c5fc262f3117944d7f8.source)：BE 负计数从右查找，可与重叠分隔符的 FE 路径不同。

### 保留的反证与限制

- 冻结输入只规定两条路径一致，尚未裁定重叠分隔符的规范结果。
- 两实现同列不表示两者都需要修改；应审查可选必要组，而不是强制 FE+BE 联合编辑。

### 请实际确认

- 一致性职责是否已证实？哪一侧为规范语义仍未定时，可否只批准职责导航而不批准修改范围？
- 确认重叠、正/负/零计数、NULL 测试上下文的相关性；不自动把 suite 存在当断言覆盖。

结论（支持／驳回／证据不足／基线不适用）：证据不足（不一致已在等价实现上复现，规范侧未裁定）。以 ('aaa','aa',-1) 跑等价实现：FE 逐行 split 得 parts=["","a"]（length=2），|n|=1<2，leftIndex=2-1=1、rightIndex=2，循环不执行，输出 parts[1]='a'；BE rfind 从末尾连续命中两次后取 offset+delimiter_size 至末尾，输出 ''。两值不同，与报告 'a' vs 空串吻合。差异源于两种切分语义（正向切分取后缀 vs 从右数第 n 个分隔符取右段），冻结输入只要求一致、未规定重叠分隔符的规范结果，故不能判定缺陷侧，只能给可选职责组 A/B。未证实：无运行对照；零计数、超范围、NULL 与多字节分隔符未审。不计定位成功。
必要职责替代组（required_files）：可选替代组（语义未裁定，择一即可，不建议 FE+BE 联合强制编辑）：A=`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java`（substringIndex：先 `split(Pattern.quote(delim),-1)` 自左切分，负计数取后缀 parts[length+n..length)）；B=`be/src/exprs/function/function_string_search.cpp`（负计数从右 rfind，重算前缀后取右段）。二者对“自重叠分隔符+负计数”给出不同结果。
必要 companion（required_companions，无则明确无）：无必需 companion。`ExpressionEvaluator.java` 与 `FoldConstantRuleOnFE.java` 仅把字面量调用路由到 StringArithmetic，是必要调用链但无需修改（只读）。
只读上下文（read_only_context）：`fe/.../ExpressionEvaluator.java`（ExecFunction 注解反射分派）、`fe/.../rules/expression/rules/FoldConstantRuleOnFE.java`（FE 常量折叠入口）、`fe/.../scalar/SubstringIndex.java`（签名与三元声明）、`fe/.../catalog/BuiltinScalarFunctions.java`（函数注册）。
领域／问题族／无专用路径规则／跨层／人工提示及依据：domain=FE analysis/rewrite（并涉 BE scalar/execution）；problem_family=FE 常量折叠与 BE 执行语义不一致（自重叠分隔符下负计数切分方向不同）。无专用路径规则=否。跨层=是（FE StringArithmetic 与 BE function_string_search.cpp 两套实现并存）。人工提示=无。依据：StringArithmetic 801-822、function_string_search.cpp 505-540，并用等价实现本地跑出 FE='a'、BE=''。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：gaotianpeng（本轮代填，读完整 blob + 本地等价实现验证）。参与定位：否。参与规则修改：否。形成结论前查看预测排名：否。代填计入独立指标须本人确认哈希。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| be/src/exprs/function/function_string_search.cpp | 相关（BE 负计数 rfind 实现，可选职责组 B）；完整 blob `a7e3fa0cbf3b977563a70c5fc262f3117944d7f8` |
| fe/fe-core/src/main/java/org/apache/doris/catalog/BuiltinScalarFunctions.java | 无关（函数注册表，仅登记名称，无切分逻辑）；完整 blob `a27886f909afca59096189c6c87cf5130f368530` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 无关（Nereids 建计划加密变体，本案不经该入口）；完整 blob `fea15eb812c49dc0de3fc2ed91b25970a2869a90` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/StringArithmetic.java | 相关（FE 正向 split 取后缀，可选职责组 A）；完整 blob `0995c68c55924738d16aacf790c303dbf85daf1a` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/SubstringIndex.java | 相关（函数签名与三元性，决定参数绑定；只读非职责）；完整 blob `b9312f65f02d17ee30218ac9f997d6a005986633` |
| regression-test/suites/function_p0/test_substring_index.groovy | 相关（断言缺口证据：需覆盖自重叠分隔符+负计数；非职责）；完整 blob `cd094c396afb844a03e15cc95778f615de69b7b6` |
| regression-test/suites/function_p0/test_substring_index_columns.groovy | 相关（列参数形态断言缺口；非职责）；完整 blob `80fb3b5318da1dc8f48441e3dcb41969a9380602` |
| regression-test/suites/function_p0/test_substring_index_simple.groovy | 相关（简单形态断言；非职责）；完整 blob `82d97e2378233e5a388fa8aac10ef6db78786953` |
| regression-test/suites/nereids_function_p0/scalar_function/S.groovy | 相关（S 系列函数用例，可承载断言；非职责）；完整 blob `cce6d4ac83e7b1024bff75edc49c14c26fb551fe` |
| regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_string_arithmatic.groovy | 相关（FE 常量折叠对照用例，FE/BE 一致性的最佳断言落点；非职责）；完整 blob `6e68587f8fefc3695aa428421a5fee5877300bf0` |
| regression-test/suites/nereids_p0/sql_functions/string_functions/test_string_function.groovy | 相关（字符串函数用例；非职责）；完整 blob `ee0210ce02269535c8c1db6faa6f87cb1c5f83f7` |
| regression-test/suites/query_p0/sql_functions/string_functions/test_string_function.groovy | 相关（旧优化器路径用例；非职责）；完整 blob `0c4a444130581435f41ac29f09a6fc7268dc665f` |

## community-68714-v1

准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入：[inputs/community-68714-v1.input](inputs/community-68714-v1.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DoubleLiteral.java`：实际继承/回落分派，只读。
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java`：checkedCastTo 分派，只读。
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java`：常量 CAST/IF 折叠入口，只读。
- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/If.java`：条件加入 BOOLEAN cast，只读。
- `be/src/exprs/function/cast/cast_to_boolean.h`：BE Float64 对照，只读。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/If.java:44](sources/abfb322a71743177871994e765d3437c184a9958.source)：IF 构造把已绑定条件转成 BOOLEAN。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/util/TypeCoercionUtils.java:478](sources/a3513820e612c8959d37092418d6a34ee47e0791.source)：类型不一致时生成转换表达式。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java:499](sources/1560ab55370e6473c04f1900fdbd27feee654bdb.source)：FE CAST 常量折叠调用 literal checkedCastTo。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java:334](sources/0260ba2e391bf97b49260f30922bc580cb265ac2.source)：Literal 校验后虚分派到 uncheckedCastTo。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DoubleLiteral.java:84](sources/964aa06ff6cbeca7235bf417f7ab6f4269eb56d9.source)：DoubleLiteral 不单独处理 BOOLEAN，回落 FractionalLiteral。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java:89](sources/4a287143db0c26fd4d69606c5bf10e8ffe3146af.source)：Double 在判零前被收窄为 float，支持 tiny 非零值丢失的静态假设。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java:621](sources/1560ab55370e6473c04f1900fdbd27feee654bdb.source)：IF 折叠依据已转换的条件 literal 选分支。
- [be/src/exprs/function/cast/cast_to_boolean.h:68](sources/85e85e2a14857a3a7570d371e47249d4cd44fa2a.source)：BE 直接在 Float64 上与零比较，是对照反证。

### 保留的反证与限制

- 完整静态路径不替代准确基线运行证明；String→DOUBLE 的解析/保存仍需对照。
- literal 兄弟类可能是类型基础设施，不能批量按文件名判无关。

### 请实际确认

- 是否支持 FractionalLiteral 为必要职责，其他分派/BE 对照为只读？
- 逐项区分 literal 基类、无关类型与测试，确认相同输入值而非不同解析精度。

结论（支持／驳回／证据不足／基线不适用）：支持（源码级根因明确，数值行为已本地实测）。链：FoldConstantRuleOnFE 折叠 CAST → Literal.checkedCastTo 溢出检查 → FractionalLiteral.uncheckedCastTo 的 BOOLEAN 分支 → Double 值被 floatValue() 收窄 → 5e-324 收窄为 0.0 → 返回 BooleanLiteral.FALSE；而同值的列走 BE cast_to_boolean.h 的 Float64 `from != 0` 得 true，两侧必然不一致，与报告 0/1 分裂完全吻合。DoubleLiteral 未覆盖 BOOLEAN，回落父类，分派路径闭合。实测确认：`(float)4.9E-324 == 0.0` 为 true，而 `4.9E-324 != 0` 也为 true。旁证：同文件 integral 分支用 `value.toString()`→BigDecimal，无此收窄，说明该 BOOLEAN 分支是孤例。未证实：无运行断言；String→DOUBLE 的解析精度未审查；IF 走 TypeCoercionUtils 生成 CAST 的实测未跑。不计定位成功（无运行证据）。
必要职责替代组（required_files）：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java`（uncheckedCastTo 的 BOOLEAN 分支：Float/Double 一律 `((Number)value).floatValue() == 0`，Double 被收窄成 float）。这是唯一逻辑缺陷点。
必要 companion（required_companions，无则明确无）：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DoubleLiteral.java`（uncheckedCastTo 只处理 FLOAT/STRING/CHAR/VARCHAR/DECIMAL，BOOLEAN 回落父类，是缺陷必然被触发的分派前提；只读）。其余全部只读。
只读上下文（read_only_context）：`Literal.java`（checkedCastTo 溢出检查后虚分派 uncheckedCastTo）、`rules/expression/rules/FoldConstantRuleOnFE.java`（CAST/IF 常量折叠入口）、`functions/scalar/If.java`（条件转 BOOLEAN）、`util/TypeCoercionUtils.java`（生成 CAST）、`be/src/exprs/function/cast/cast_to_boolean.h`（BE Float64 `from != 0`，正确对照）。
领域／问题族／无专用路径规则／跨层／人工提示及依据：domain=FE analysis/rewrite（常量折叠期语义）；problem_family=浮点精度收窄导致的字面量/列不一致（subnormal 双精度被截断为 float 被判零）。无专用路径规则=否。跨层=是（FE 折叠结果 vs BE 执行对照，但缺陷仅在 FE 侧）。人工提示=无。依据：FractionalLiteral 89-104、DoubleLiteral 86-111、cast_to_boolean.h 68，并以 JVM 实测 `(float)5e-324 == 0.0`、`5e-324 != 0`。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：gaotianpeng（本轮代填）。参与定位：否。参与规则修改：否。形成结论前查看预测排名：否。代填计入独立指标须本人确认哈希。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| be/src/exprs/function/if.cpp | 无关（BE IF 向量化执行，缺陷发生在 FE 常量折叠前）；完整 blob `7e543499ada6a1edebfd9dc3ecfc02408f0f5c8e` |
| be/src/exprs/vcondition_expr.h | 无关（BE 条件表达式求值，同上）；完整 blob `a6c7bd68a2c89df087e62cf89b6daa5f8f49329d` |
| be/test/exprs/function/function_num_if_test.cpp | 无关（BE IF 单测，不覆盖 FE 收窄路径）；完整 blob `f2999b5911513edac9d4cc0c62e7c3aaf2271d3c` |
| be/test/format/orc/orc_convert_to_orc_literal_test.cpp | 无关（ORC 文字面转换，与 CAST BOOLEAN 无关）；完整 blob `70994f5fb5895a44c939ea649de6bb930a820828` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java | 相关（CAST/IF 常量折叠入口，是缺陷触发链的调用方；只读）；完整 blob `1560ab55370e6473c04f1900fdbd27feee654bdb` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/stats/ExpressionEstimation.java | 无关（统计行数估算，不产生查询结果）；完整 blob `0cdc906db07599838d9ed657e3f5bf6b7dbfd0ee` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/If.java | 相关（IF 条件转 BOOLEAN 的绑定点，报告第二列 IF(...) 经此；只读）；完整 blob `abfb322a71743177871994e765d3437c184a9958` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteral.java | 相关（CAST 结果类型；本缺陷返回的就是 BooleanLiteral，是产物而非职责）；完整 blob `81517d3eae29652be2797b0608b207a161aacaf8` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteral.java | 无关（日期字面量，与 DOUBLE→BOOLEAN 转换无关）；完整 blob `cbec0669eb6c474a05dc83e1b3795a743969b77e` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteral.java | 无关（同上）；完整 blob `113cb7824e10824be8723a59cb002217d81eb8c3` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeV2Literal.java | 无关（同上）；完整 blob `93f221d4d99cc0aafa0020c864b67eb933749c9e` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java | 相关（必要职责：BOOLEAN 分支 floatValue 收窄）；完整 blob `4a287143db0c26fd4d69606c5bf10e8ffe3146af` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/IntegerLikeLiteral.java | 无关（整数字面量，无 float 收窄问题）；完整 blob `62d90bea06cbe999e5a8ed7da0b6ee5babc311b5` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java | 相关（checkedCastTo 分派与溢出检查，缺陷前必经；只读）；完整 blob `0260ba2e391bf97b49260f30922bc580cb265ac2` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/NumericLiteral.java | 相关（数值字面量基类，仅承载继承关系，非缺陷点）；完整 blob `c871a7dc03cc7a4e9b0b33333c1e40db4bb14afb` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/StringLikeLiteral.java | 无关（字符串字面量，非数值判零路径）；完整 blob `148c3efb8529beaba9ff164c458a664628e10402` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/TimeV2Literal.java | 无关（时间字面量，无关）；完整 blob `ffa3de4df14ffa0b5b037bf87c7d791a5bcc8300` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/rules/expression/rules/NestedCaseWhenCondToLiteralTest.java | 无关（CASE WHEN 转字面量测试，非本缺陷）；完整 blob `114aecb5731c7421fedc950aa048c82c000d43c6` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteralTest.java | 相关（BOOLEAN 字面量单测，可加断言的落点；非职责）；完整 blob `5320e8a66586b0618db911cce943fc2fc03f2b4b` |
| regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy | 无关（数组 CAST 用例，非 subnormal BOOLEAN）；完整 blob `4eeea3cd931bf7b643d86e7b7e181156126e5cf7` |

## community-68722-v1

准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入：[inputs/community-68722-v1.input](inputs/community-68722-v1.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java`；`be/src/exprs/function/cast/cast_to_basic_number_common.h`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DoubleLiteral.java`：FE 实际分派，只读。
- `fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java`：FE CAST 折叠入口，只读。
- `be/src/exprs/function/cast/cast_to_int.h`：BE float 列调用公共转换 helper，只读。
- `be/src/exprs/function/cast/cast_base.h`：最终 static_cast_set，只读。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java:524](sources/1560ab55370e6473c04f1900fdbd27feee654bdb.source)：FE literal CAST 折叠入口。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DoubleLiteral.java:84](sources/964aa06ff6cbeca7235bf417f7ab6f4269eb56d9.source)：DOUBLE 的 integral 转换回落到 FractionalLiteral。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java:47](sources/4a287143db0c26fd4d69606c5bf10e8ffe3146af.source)：FE 从浮点十进制文本构造 BigDecimal 后转 LARGEINT。
- [be/src/exprs/function/cast/cast_to_int.h:79](sources/d1c1ce47851fd8f70d0bf607420cb3207777ed66.source)：BE 浮点列走 from_float，并区分 strict/非 strict 错误处理。
- [be/src/exprs/function/cast/cast_to_basic_number_common.h:182](sources/e79fbf06407c15e8da3eb6a2a040ffe0aeb2bc0c.source)：BE helper 检查有限值/范围，再转换原始浮点值。
- [be/src/exprs/function/cast/cast_base.h:72](sources/c7fdbce8ef8ecca76ddfe6ea11f5a3bd2bca30cd.source)：非 BOOLEAN 目标最终使用原浮点的 static_cast。

### 保留的反证与限制

- 静态路径说明文本十进制与二进制浮点转换差异，不自动裁定 FE/BE 谁是规范。
- 普通 DOUBLE 列未见必须经 variant 分派；variant 文件作为上下文需单独说明，不能自动列 companion。

### 请实际确认

- 预期仅一致还是规定二进制精确值？语义未定时如何表达可选职责组？
- 确认必要修改实现与只读分派的边界；保留溢出和 strict mode 反证。

结论（支持／驳回／证据不足／基线不适用）：证据不足（差异可确证，规范侧未裁定）。实测 `new BigDecimal(Double.toString(1e38))` = 100000000000000000000000000000000000000，即 FE 走十进制文本精确展开；报告 BE 值 99999999999999997748809823456034029568 正是 1e38 双精度真值的精确整数，说明 BE 走浮点真值转换。两套实现各自内部一致，差异是表示策略不同而非单侧算错。冻结输入仅要求“两边一致”，未规定以文本十进制还是二进制真值为准，故不能指认必要修改侧。补充实测：`(long)1e38` 得 LONG_MAX（饱和），提示 BE 整型转换按目标宽度有不同处理，需按 LARGEINT 实跑方可定论。DecimalLiteral（旧优化器）、variant 转换不必然进入普通 DOUBLE 列路径，不列 companion。不计定位成功。
必要职责替代组（required_files）：证据不足，无法确立必要修改组。两个候选实现各自自洽：FE=`fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java`（`new BigDecimal(value.toString())` 取十进制文本）；BE=`be/src/exprs/function/cast/cast_to_basic_number_common.h`（按浮点真值转换）。冻结输入未裁定以哪一侧为规范，故不指认唯一职责文件。
必要 companion（required_companions，无则明确无）：无必需 companion。`be/src/exprs/function/cast/cast_to_int.h`（float 列走 from_float，区分 strict/非 strict）与 `cast_base.h`（最终 static_cast）是 BE 侧转换落点的对照边界，只读。
只读上下文（read_only_context）：`DoubleLiteral.java`（DOUBLE→integral 回落父类）、`FoldConstantRuleOnFE.java`（CAST 折叠入口）、`Cast.java`/`CheckCast.java`（CAST 合法性）、`convert_field_to_type.cpp`（BE 列类型转换上下文）、`cast_to_basic_number_common.h`/`cast_to_int.h`/`cast_base.h`（BE 对照）。
领域／问题族／无专用路径规则／跨层／人工提示及依据：domain=FE analysis/rewrite（字面量折算术转换实现差异）；problem_family=数值表示差异（十进制文本路径 vs 二进制浮点转换）。无专用路径规则=否。跨层=是（FE 折叠与 BE 执行两套转换并存）。人工提示=无。依据：FractionalLiteral 47-71、DoubleLiteral 86-111、cast_to_int.h 79-100、cast_base.h 72，并以 JDK 实测 BigDecimal("1.0E38") 整数值。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：gaotianpeng（本轮代填）。参与定位：否。参与规则修改：否。形成结论前查看预测排名：否。代填计入独立指标须本人确认哈希。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| be/src/core/data_type/convert_field_to_type.cpp | 未定（BE 列类型转换上下文，是否作用于本 CAST 列路径无调用证据）；完整 blob `8b430361a70e9e792d50f19f83d19883c316e043` |
| be/src/exprs/function/cast/cast_to_basic_number_common.h | 相关（BE from_float 实际转换落点，对照边界；只读非职责）；完整 blob `e79fbf06407c15e8da3eb6a2a040ffe0aeb2bc0c` |
| be/src/exprs/function/cast/variant_v2/cast_variant_to_scalar.cpp | 无关（variant 专用转换；普通 DOUBLE 列不经 variant 分派）；完整 blob `26aa100875985e5fd03eb809f37f1f3341d9faff` |
| be/test/format/orc/orc_convert_to_orc_literal_test.cpp | 无关（ORC 文字面转换测试，非 CAST LARGEINT）；完整 blob `70994f5fb5895a44c939ea649de6bb930a820828` |
| fe/fe-core/src/main/java/org/apache/doris/analysis/DecimalLiteral.java | 无关（旧优化器 Decimal 字面量，Nereids 路径不经此）；完整 blob `3d18f0ac013ced1c197b8b20c61ddd02ab8dd8e8` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/check/CheckCast.java | 相关（CAST 合法性检查，转换前置；只读）；完整 blob `2e7c53d21905e5eca36e338d9165325b68ea17b7` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Cast.java | 相关（CAST 表达式承载与折叠入口；只读）；完整 blob `3ea2573e36bc353dbef4f6e63269f106e38b8f90` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteral.java | 无关（BOOLEAN 结果类，本缺陷目标是 LARGEINT）；完整 blob `81517d3eae29652be2797b0608b207a161aacaf8` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteral.java | 无关（日期字面量，与 DOUBLE→LARGEINT 无关）；完整 blob `cbec0669eb6c474a05dc83e1b3795a743969b77e` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteral.java | 无关（同上）；完整 blob `113cb7824e10824be8723a59cb002217d81eb8c3` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java | 相关（FE 十进制文本转换实现，候选职责但语义未裁定）；完整 blob `4a287143db0c26fd4d69606c5bf10e8ffe3146af` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/IntegerLikeLiteral.java | 无关（整数字面量，无浮点表示歧义）；完整 blob `62d90bea06cbe999e5a8ed7da0b6ee5babc311b5` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java | 相关（checkedCastTo 分派与溢出检查，必经；只读）；完整 blob `0260ba2e391bf97b49260f30922bc580cb265ac2` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/NumericLiteral.java | 相关（数值字面量基类，仅继承关系）；完整 blob `c871a7dc03cc7a4e9b0b33333c1e40db4bb14afb` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/StringLikeLiteral.java | 无关（字符串字面量，非本转换路径）；完整 blob `148c3efb8529beaba9ff164c458a664628e10402` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteralTest.java | 无关（BOOLEAN 字面量单测）；完整 blob `5320e8a66586b0618db911cce943fc2fc03f2b4b` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteralTest.java | 无关（日期字面量单测）；完整 blob `cfdbb0c30cf90242a8922ba8eeaebc802ce6506d` |
| fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteralTest.java | 无关（日期时间字面量单测）；完整 blob `94499f1faa284bc1332af0446a57db67439ff033` |
| regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy | 无关（数组 CAST 用例，非标量 DOUBLE→LARGEINT）；完整 blob `4eeea3cd931bf7b643d86e7b7e181156126e5cf7` |
| regression-test/suites/query_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy | 无关（同上，旧优化器路径）；完整 blob `4c06d2f66fafc97aea7e28333d3605a38a59e230` |

## community-68749-v1

准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入：[inputs/community-68749-v1.input](inputs/community-68749-v1.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java`：Nereids 前置校验及 catalog 转换，只读候选。
- `fe/fe-core/src/main/java/org/apache/doris/analysis/HashDistributionDesc.java`：调用类型校验的桥，只读候选。
- `fe/fe-core/src/main/java/org/apache/doris/datasource/InternalCatalog.java`：创建时转换 DistributionInfo，只读候选。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java:744](sources/35d87e65279b59b36b1e949ea2628725c4d3eda3.source)：CREATE TABLE 调用 distribution 前置校验。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java:106](sources/35dbf8a8b34c5d704dfbeef2fdda8c8265e27453.source)：校验列/键约束后可转换为 catalog HashDistributionDesc。
- [fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java:1131](sources/35d87e65279b59b36b1e949ea2628725c4d3eda3.source)：CreateTableInfo 保存转换后的 DistributionDesc。
- [fe/fe-core/src/main/java/org/apache/doris/datasource/InternalCatalog.java:2524](sources/f6575ac3d45a90fc25a44b749e440c56de77b849.source)：建表执行路径把描述转为实际分布信息。
- [fe/fe-core/src/main/java/org/apache/doris/analysis/HashDistributionDesc.java:109](sources/6fbc931341d5498fc054972292be3095e38d4b08.source)：catalog 桥对实际列调用公共类型校验。
- [fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java:58](sources/a1f4688cb666936aca45fcf814ae3a41099316c8.source)：公共类型校验拒绝多种类型，但该方法未列 BITMAP。

### 保留的反证与限制

- 校验方法缺 BITMAP 分支不等于全建表路径一定接受：还需审查 ColumnDefinition 和其他上游拒绝。
- 静态链不声称当前基线运行已复现；通用解析器可为入口但不是当然必要修改组。

### 请实际确认

- 公共校验是否足以构成必要职责？是否需要前置校验 companion，还是只读即可？
- 确认 BITMAP 可到达该链而非更早已拒绝；逐项判断 parser 上下文。

结论（支持／驳回／证据不足／基线不适用）：支持（校验缺口明确，前提条件基本闭合）。checkDistributionColumnType 对 Array/Map/Struct/Jsonb/Variant/FloatingPoint 逐一拒绝，但**无 BITMAP 分支**；DistributionDescriptor.validate 只校验桶数、列存在性、重复与键列约束，没有类型黑名单；catalog 侧 HashDistributionDesc 才对实际列调用该公共校验，故 BITMAP 分布列可通过全链建表成功，与报告“CREATE 成功且保留 HASH(s)”一致。故职责在公共校验方法。未证实/限制：无运行复现；ColumnDefinition 及其他上游（如 unique key 语义、序列化列校验）是否另有 type 拒绝未逐项审查；也未验证 bitmap 类型在 BucketFunction 侧是否另有兜底。故支持职责、不称定位成功。
必要职责替代组（required_files）：`fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java`（checkDistributionColumnType 拒绝 Array/Map/Struct/Jsonb/Variant/FloatingPoint，无 BITMAP 分支）。这是公共类型校验的唯一缺口点；前提是 BITMAP 能到达该链（见结论的限制）。
必要 companion（required_companions，无则明确无）：`fe/fe-core/src/main/java/org/apache/doris/analysis/HashDistributionDesc.java`（catalog 桥，对实际列调用公共类型校验，是 BITMAP 是否进入检查的必经节点）。`DistributionDescriptor.java`/`CreateTableInfo.java`/`InternalCatalog.java` 为入口与转换，列只读。
只读上下文（read_only_context）：`nereids/trees/plans/commands/info/DistributionDescriptor.java`（Nereids 前置校验：列存在/重复/键约束，无类型黑名单）、`.../info/CreateTableInfo.java`（调用前置校验并保存转换后 desc）、`datasource/InternalCatalog.java`（建表执行转 DistributionInfo）。
领域／问题族／无专用路径规则／跨层／人工提示及依据：domain=catalog/schema-change；problem_family=DDL 类型校验缺口（不支持的分布列类型未被拒绝）。无专用路径规则=否。跨层=否（均在 FE catalog 层内，Nereids 只是上游入口）。人工提示=无（v1 旧草案未独立复核）。依据：HashDistributionInfo 58-82、HashDistributionDesc 109、DistributionDescriptor 106、CreateTableInfo 744/1131、InternalCatalog 2524。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：gaotianpeng（本轮代填）。参与定位：否。参与规则修改：否。形成结论前查看预测排名：否。代填计入独立指标须本人确认哈希。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 无关（Nereids 语法定义，不管分布列类型白名单）；完整 blob `e6fc906f47841c40524ed520aeecb71dd3acb092` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 无关（语法树转 LogicalPlan，无类型校验）；完整 blob `2fc12d07288f3ffd9eb37ce6175cbf6588f9a962` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 无关（加密变体建计划，本案不经此）；完整 blob `fea15eb812c49dc0de3fc2ed91b25970a2869a90` |

## community-69062-v1

准确基线：`5dbec55b399c2c4323f565bb2c6745cacb574416`。

冻结输入：[inputs/community-69062-v1.input](inputs/community-69062-v1.input)。

实现职责候选（不是许可）：`be/src/storage/index/inverted/inverted_index_writer.cpp`。

Companion 角色待审（只读不等于必须修改）：

- `be/src/storage/segment/column_writer.cpp`：写入调用与错误传播，只读候选。

### 已补源码链（分析者摘录，尚非批准）

- [be/src/storage/segment/column_writer.cpp:618](sources/691d7e13f71ec209be5d42ec726ba1660339f84c.source)：段列写入调用索引 writer，RETURN_IF_ERROR 传播失败。
- [be/src/storage/index/inverted/inverted_index_writer.cpp:36](sources/8e4730cc063a733ab49699ad0cd9c7239872f193.source)：是否分词由索引属性决定，需与 untokenized 复现匹配。
- [be/src/storage/index/inverted/inverted_index_writer.cpp:360](sources/8e4730cc063a733ab49699ad0cd9c7239872f193.source)：slice 长度被传入 field 构造，再 add_document；错误向上传播。
- [be/src/storage/index/inverted/inverted_index_writer.cpp:314](sources/8e4730cc063a733ab49699ad0cd9c7239872f193.source)：untokenized 路径设置字符字段。
- [be/src/storage/index/inverted/inverted_index_writer.cpp:353](sources/8e4730cc063a733ab49699ad0cd9c7239872f193.source)：字段接口显式接收长度，不能仅凭 NUL 假定这里直接截断。
- [be/src/storage/index/inverted/inverted_index_writer.cpp:239](sources/8e4730cc063a733ab49699ad0cd9c7239872f193.source)：CLucene addDocument 异常映射为索引错误。

### 保留的反证与限制

- 原两臂契约完整，不应误记为 original_contract_or_attempt_unavailable。
- 冻结输入要求的 CLucene NUL safeguard 是否存在于准确运行产物尚无证明；未读取该历史修复 patch。
- 错误传播链不证明存储字节已经损坏；整批失败、事务和最终查询行为需要运行证据。

### 请实际确认

- 可否先确认 BE 索引职责但保持依赖适用性证据不足？
- 第三方是必要修改对象、运行前置条件，还是只读语义边界？不能凭 PR 编号生成权限。

结论（支持／驳回／证据不足／基线不适用）：证据不足。已核实：错误传播面成立（add_document 捕获 CLuceneError→索引错误，column_writer 以 RETURN_IF_ERROR 上抛，可解释整批失败）；untokenized 路径由索引属性决定，复现要求与其匹配；字段构造 `setValue((char*)s, len)` 显式带长度，**未见本层截断**，故“NUL 在此被截断”的假设不成立，缺陷更可能在 CLucene 侧。未证实：冻结输入要求的 doris-thirdparty#368 嵌入 NUL 保护是否存在，本包无第三方源码/版本证据；未读该历史 patch；错误传播不等于存储字节已损坏，事务与最终查询行为需运行证据。因此不能确立必要修改组，也不主张 BE 侧修改。另：本包未将原契约标为 unavailable（与部分旧记录不同），此点按包内实际为准。
必要职责替代组（required_files）：证据不足，不指认必要修改组。候选仅 `be/src/storage/index/inverted/inverted_index_writer.cpp`：add_values 对 slice 走 new_inverted_index_field→add_document，add_document 捕获 CLuceneError 映射为 INVERTED_INDEX_CLUCENE_ERROR。但该文件内对应路径（new_field_char_value 用 `setValue((char*)s, len)` 显式带长度）并未显示截断逻辑，无法据此认定缺陷在此文件。
必要 companion（required_companions，无则明确无）：无（无法确立）。`be/src/storage/segment/column_writer.cpp` 只是调用与 RETURN_IF_ERROR 传播，属只读。CLucene/doris-thirdparty#368 是外部依赖，不在本包源码内，无法核对，故既不能列 companion 也不能排除为真实修改对象。
只读上下文（read_only_context）：`be/src/storage/segment/column_writer.cpp`（段列写入调用索引 writer 并传播错误）、`inverted_index_writer.cpp` 的 add_nulls/add_null_document 与 ignore_above 分支（写入语义边界）。
领域／问题族／无专用路径规则／跨层／人工提示及依据：domain=storage/recovery（按冻结草案；按实际职责更接近 BE storage/index，本表不擅自改域）；problem_family=索引写入失败与字节保真（嵌入 NUL 触发 CLucene 异常致整批失败）。无专用路径规则=否。跨层=是（BE 索引写入 → 第三方 CLucene）。人工提示=无。依据：inverted_index_writer 314/353/360/239、column_writer 618。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：gaotianpeng（本轮代填）。参与定位：否。参与规则修改：否。形成结论前查看预测排名：否。代填计入独立指标须本人确认哈希。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 无关（语法层，与 Stream Load 索引写入无关）；完整 blob `e6fc906f47841c40524ed520aeecb71dd3acb092` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 无关（建计划层，不参与 JSON Stream Load 写入）；完整 blob `2fc12d07288f3ffd9eb37ce6175cbf6588f9a962` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 无关（加密变体，本案不经此）；完整 blob `fea15eb812c49dc0de3fc2ed91b25970a2869a90` |

## community-66024-v1

准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入：[inputs/community-66024-v1.input](inputs/community-66024-v1.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/httpv2/controller/BaseController.java`：认证和 ConnectContext 建立，只读候选。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java:86](sources/81216fe2007098316acaee7d823b2324ec4222ee.source)：实际路由带 namespaces；已构建按 SHOW 过滤的集合，却对原 dbNames 排序和分页返回。
- [fe/fe-core/src/main/java/org/apache/doris/httpv2/controller/BaseController.java:65](sources/c32f9d326760282f6fedccc135507a2bd99b0693.source)：Basic auth 分支检查密码并建立用户上下文；不能把关闭 admin 检查解释为匿名访问。

### 保留的反证与限制

- 首次输入路径缺 namespaces；原首次契约缺失保持 unavailable，不用本补充重建。
- 源码可支持修订输入的职责判断，但不追认首次复现或自主定位成功。
- admin-only 配置、cookie 分支与 SHOW 权限过滤是不同控制项。

### 请实际确认

- 确认响应使用错误集合的职责与认证 companion；是否批准只读职责而保持首次对照不可得？
- 逐项区分 FE HTTP、BE HTTP、其他 REST 和权限回归测试上下文。

结论（支持／驳回／证据不足／基线不适用）：支持（职责明确且为单点变量误用；首次对照仍不可得）。核实：方法内确有 `checkDbPriv(..., PrivPredicate.SHOW)` 过滤并 add 到 dbNameSet，但随后排序与 subList 分页的对象是原始 dbNames，dbNameSet 完全未参与返回——与“非管理员可枚举无权限数据库”完全吻合；BaseController.checkWithCookie 在 enable_all_http_auth=false 时仍走 Basic auth 建用户上下文，因此不能把“关闭 admin 检查”解释为匿名访问，权限过滤责任确实落在该方法。未证实：原首次运行契约 unavailable，输入缺 namespaces 段（当前源码路由为 /api/meta/{ns}/databases，默认 default_cluster 映射到 internal），故不追认首次复现；未跑测。支持职责、不计定位成功。
必要职责替代组（required_files）：`fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java`（getAllDatabases：按 SHOW 权限过滤构建 dbNameSet，随后却 `Collections.sort(dbNames)` 并对**原 dbNames** 分页返回，过滤集合 dbNameSet 从未使用）。单文件职责，缺陷为明显的变量误用。
必要 companion（required_companions，无则明确无）：`fe/fe-core/src/main/java/org/apache/doris/httpv2/controller/BaseController.java`（checkWithCookie 认证与 ConnectContext 建立；是权限过滤生效的前提边界，只读非修改点）。
只读上下文（read_only_context）：`BaseController.java`（Basic auth/Cookie 分支与用户上下文）、`httpv2/meta/MetaService.java`（命名空间常量与路由前缀）。
领域／问题族／无专用路径规则／跨层／人工提示及依据：domain=auth/transaction（按冻结草案；实际为 FE HTTP 权限过滤）；problem_family=权限过滤结果未生效（计算了过滤集合却返回原集合）。无专用路径规则=否。跨层=否（FE HTTP 层内）。人工提示=无。依据：MetaInfoAction 86-120、BaseController 65。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：gaotianpeng（本轮代填）。参与定位：否。参与规则修改：否。形成结论前查看预测排名：否。代填计入独立指标须本人确认哈希。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| be/src/http/http_handler_with_auth.cpp | 无关（BE HTTP handler 认证，请求不进 BE 该路径）；完整 blob `ae5c024e76d09399ef90af9dc4c9ab15924d8d8f` |
| be/src/service/http_service.cpp | 无关（BE HTTP 服务注册，非 FE v1 元数据接口）；完整 blob `3fae307b7ad627b45b671805b40e559c8b77239f` |
| be/test/http/http_auth_test.cpp | 无关（BE HTTP 认证单测，不覆盖 FE 元数据接口权限过滤）；完整 blob `f39e61aa6e2cf7cec2d05b8f1fa6ebfd502f58af` |
| fe/fe-core/src/main/java/org/apache/doris/analysis/ShowCacheHotSpotStmt.java | 无关（无关语句类型，仅关键词相撞）；完整 blob `c6dc1fe4d7ad395a6974324a223d1e37b2cf454d` |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/meta/MetaService.java | 相关（命名空间常量/路由前缀，只读上下文）；完整 blob `225516bdd1733dbec759fd1124fd9619b9e2c472` |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/BootstrapFinishAction.java | 无关（另一个 REST 端点，与元数据枚举无关）；完整 blob `6ea4977aaec9238d484c5472b76394c4cccb3aeb` |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java | 相关（必要职责：过滤集合 dbNameSet 未被使用，返回原 dbNames）；完整 blob `81216fe2007098316acaee7d823b2324ec4222ee` |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/restv2/AddStoragePolicyAction.java | 无关（存储策略读写端点，无关）；完整 blob `d1d1aee62d9e94f5c8ec637189735e82d2e962a7` |
| fe/fe-core/src/main/java/org/apache/doris/httpv2/restv2/ESCatalogAction.java | 无关（ES catalog 端点，无关）；完整 blob `05afa3a151d80931924d703406ec0befc63da2c0` |
| fe/fe-core/src/main/java/org/apache/doris/resource/Tag.java | 无关（资源标签定义，无关）；完整 blob `17b7db694efa84da7734eaff9b0fedb79c0a36d9` |
| fe/fe-core/src/main/java/org/apache/doris/system/SystemInfoService.java | 无关（集群节点信息，仅默认 cluster 常量被引用）；完整 blob `07535da3953f77a5b598b9dee533b318d5f038f8` |
| regression-test/suites/auth_p0/test_http_meta_databases_auth.groovy | 相关（正是该端点的权限回归归宿，断言缺口/验证落点；非职责）；完整 blob `c515b5c83ea722ee20544c537047a196abc333b8` |
| regression-test/suites/auth_p0/test_http_meta_tables_auth.groovy | 相关（同类元数据权限用例，对照价值；非职责）；完整 blob `b2fd5914352808ca139ea50d5b7b0c51ee6c21e3` |

## issue-51008-distribution-column-length

准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入：[inputs/issue-51008-distribution-column-length.input](inputs/issue-51008-distribution-column-length.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/analysis/ModifyColumnClause.java`：MODIFY COLUMN 输入定义，只读候选。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java:627](sources/4532c9b1d31b8a4943148e61c9f37bd77548b122.source)：VARCHAR 长度变更可走 light schema change。
- [fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java:2132](sources/4532c9b1d31b8a4943148e61c9f37bd77548b122.source)：ALTER 收集轻量路径资格。
- [fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java:2238](sources/4532c9b1d31b8a4943148e61c9f37bd77548b122.source)：轻量路径与 createJob 分支分离，需对照检查可达性。
- [fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java:1604](sources/4532c9b1d31b8a4943148e61c9f37bd77548b122.source)：createJob 内已有分布列变更拒绝；其存在不覆盖所有路径。

### 保留的反证与限制

- 这是对既有参与者案例请求独立复核，不把旧参与者支持自动转独立。
- 需完整表结构及 light_schema_change 配置，不能仅引用已有拒绝分支认定正确。

### 请实际确认

- 请独立核对轻量路径是否绕过分布列检查，并声明是否参与此前定位或规则修改。

结论（支持／驳回／证据不足／基线不适用）：支持（路径分流遗漏，源码级成立）。核实：processModifyColumn 内对 VARCHAR→VARCHAR 设 `lightSchemaChange = olapTable.getEnableLightSchemaChange()`，全函数（568-798）**没有任何 distribution key 检查**；分布列拒绝在 createJob 第 1604-1615（`needAlterColumns.contains(alterColumn) && !alterColumn.equals(distributionCol)` → DdlException）。createJob 只在 lightSchemaChange 为 false 时被调用（2140-2250 分流：lightSchemaChange 为真则走 modifyTableLightSchemaChange 直接改元数据），因此开启 light_schema_change 的表执行 MODIFY COLUMN 修改分布列长度时**不会**到达该拒绝分支，与报告“修改成功、无拒绝”一致。故必要职责为 SchemaChangeHandler 的单点分流缺陷。未证实：无运行复现；未确认该表 enable_light_schema_change 默认值及 `columnPos==null` 前置（带列位置时可能走非轻量路径从而被拒）；非分布列对照未跑。支持职责、不计定位成功。
必要职责替代组（required_files）：`fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java`（processModifyColumn 内部无分布列校验，VARCHAR→VARCHAR 置 lightSchemaChange=enable_light_schema_change；而分布列检查位于 createJob 第 1604 附近，轻量分支根本不会进入）。单文件职责。
必要 companion（required_companions，无则明确无）：无必需 companion。`ModifyColumnClause.java` 只是输入定义（只读）；分布列拒绝代码不是 companion 而是**反证**——它证明存在检查但轻量路径不可达。
只读上下文（read_only_context）：`fe/fe-core/src/main/java/org/apache/doris/analysis/ModifyColumnClause.java`（MODIFY COLUMN 子句承载），以及 SchemaChangeHandler 内 processModifyColumn(568-798) 与 createJob 分流(2140-2250) 两段对照。
领域／问题族／无专用路径规则／跨层／人工提示及依据：domain=catalog/schema-change；problem_family=DDL 校验路径分流遗漏（轻量 schema change 绕过分布列保护）。无专用路径规则=否。跨层=否（均在 FE alter 层）。人工提示=有：本案原为参与者案例（kingstar158 曾支持），本表为独立复核，不把旧参与者支持自动转为独立结论。依据：SchemaChangeHandler 627-645、571/798、2132-2250、1604-1615。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：gaotianpeng（本轮代填，读完整 blob）。参与定位：否。参与规则修改：否。形成结论前查看预测排名：否。与原参与者（kingstar158）意见独立。代填计入独立指标须本人确认哈希。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 无关（语法层，MODIFY COLUMN 的校验在 alter 处理器内）；完整 blob `55270771dfd39af45bb86b86cd3a3ce0066b294f` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 无关（建计划层，不承载 ALTER 的分流与分布列检查）；完整 blob `beb4160e482eb112dd1eb75f85973f393553f757` |

## issue-51188-mysql-local-infile

准确基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

冻结输入：[inputs/issue-51188-mysql-local-infile.input](inputs/issue-51188-mysql-local-infile.input)。

实现职责候选（不是许可）：`fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`。

Companion 角色待审（只读不等于必须修改）：

- `fe/fe-core/src/main/java/org/apache/doris/qe/StmtExecutor.java`：LOCAL_FILE 路由入口，只读候选。
- `fe/fe-core/src/main/java/org/apache/doris/mysql/MysqlChannel.java`：共享读通道实现，只读候选。

### 已补源码链（分析者摘录，尚非批准）

- [fe/fe-core/src/main/java/org/apache/doris/qe/StmtExecutor.java:3141](sources/fb90cddb24268e54bfb1f1e6042e661fba0134fc.source)：LOCAL_FILE 路由至 MysqlLoadManager。
- [fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:207](sources/86d587bc9f653c037162daef657325540ace1da7.source)：异常处理在未 finished 时排空同一 MysqlChannel。
- [fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:317](sources/86d587bc9f653c037162daef657325540ace1da7.source)：异步线程也 fetchOnePacket，完成后设置 finished 并结束输入流。
- [fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java:83](sources/86d587bc9f653c037162daef657325540ace1da7.source)：finished 是普通 boolean；需要结合并发时序审查，字段存在不等于读通道互斥。

### 保留的反证与限制

- 两个读入口静态存在不等于竞态已运行复现；需检查具体错误时序、取消与完成等待。
- 不能仅添加 synchronized 而不审查阻塞、连接可恢复性和结束包消费。

### 请实际确认

- 请独立确认排空阶段的单读者职责，必要组/companion 和并发反证；声明是否参与此前定位或规则修改。

结论（支持／驳回／证据不足／基线不适用）：支持（并发缺陷在源码层面成立，但未运行复现）。核实：(1) MySqlLoadContext.finished 声明为 `private boolean finished;`，getter/setter 均无 synchronized/volatile，异步线程 setFinished(true) 与异常线程 isFinished() 之间无 happens-before，属典型可见性缺陷；(2) 两个读入口真实存在且无互斥——fillByteBufferAsync 在 mysqlLoadPool 线程循环 fetchOnePacket，catch 分支在**调用方线程**按 isFinished() 判断后也循环 fetchOnePacket 同一 MysqlChannel，若异步线程尚未置 finished，两线程会并发读同一 socket，可导致帧错位/连接被重置，与“概率性断连”吻合。故职责为排空阶段单读者互斥与完成标志的可见性。注意修复不应只加 synchronized（需处理阻塞、结束包消费与连接可恢复性）。未证实：无失败日志/运行复现；具体错误时序（异常何时相对收包发生）未取得；客户端版本与 126MiB 规模未复现。支持职责、不计定位成功。
必要职责替代组（required_files）：`fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java`（MySqlLoadContext.finished 为**普通 boolean 非 volatile**，isFinished()/setFinished() 无同步；异步 fillByteBufferAsync 线程与异常排空线程同时 fetchOnePacket 同一 MysqlChannel）。单文件职责。
必要 companion（required_companions，无则明确无）：`fe/fe-core/src/main/java/org/apache/doris/mysql/MysqlChannel.java`（共享读通道实现，是“单读者”约束的实际承载处；只读非修改点）。`StmtExecutor.java` 仅为 LOCAL_FILE 路由入口，只读。
只读上下文（read_only_context）：`fe/fe-core/src/main/java/org/apache/doris/qe/StmtExecutor.java`（LOCAL_FILE 分派入口）、`MysqlChannel.java`（fetchOnePacket 语义与阻塞行为）。
领域／问题族／无专用路径规则／跨层／人工提示及依据：domain=LOAD/protocol；problem_family=并发读竞态（同一 MySQL 连接在异步收包与失败排空之间缺读者互斥与内存可见性）。无专用路径规则=否。跨层=否（FE 内 MysqlLoadManager 与 MysqlChannel）。人工提示=有：原参与者 kingstar158 曾提出“排空阶段同一时刻只有一个线程读取 MysqlChannel”，本表独立复核得出同向结论但不引用其结论。依据：MysqlLoadManager 83-99、207-220、317-330。
实际署名及参与定位、规则修改、形成结论前查看预测排名情况：gaotianpeng（本轮代填）。参与定位：否。参与规则修改：否。形成结论前查看预测排名：否。与原参与者意见独立。代填计入独立指标须本人确认哈希。

| 两臂上下文路径（非排名） | 相关／无关／未定及源码理由 |
| --- | --- |
| fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4 | 无关（语法层，与 LOAD LOCAL INFILE 收包排空并发无关）；完整 blob `55270771dfd39af45bb86b86cd3a3ce0066b294f` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java | 无关（建计划层，不参与流式收包）；完整 blob `beb4160e482eb112dd1eb75f85973f393553f757` |
| fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java | 无关（加密变体建计划，本案不经此）；完整 blob `d495c164b56bd4a8cf7b8ae8dac96c9421a0e3a0` |

