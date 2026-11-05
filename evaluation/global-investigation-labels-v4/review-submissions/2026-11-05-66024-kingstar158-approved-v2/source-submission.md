# 新干净提交：只读上下文补充复核（待实际本人确认）

这是分析者准备的辅助材料，不是独立结论。按路径排序，不显示预测分数/排名。
不重用旧批准，不把表头姓名或代填工作视为本人签署；未知可填证据不足。
本次补充不能修复旧契约 unavailable，也不单独满足十二例/六领域门槛。

实际审查者：kingstar158（数据库架构师，主要负责前端与执行侧）；是否参与相应定位/规则修改：未参与本例定位，未参与规则修改；形成结论前是否看过排名：未看过预测分数/排名（本包按路径排序，无分数与排名）

## community-66024-v1

准确源码基线：`7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`；原始对照状态：unavailable。

逐项确认职责证据／必要 companion／只读相关／无关／证据不足，并给出源码理由。

| 路径 | 角色/相关性 | 理由 |
| --- | --- | --- |
| `be/src/http/http_handler_with_auth.cpp` | 无关 | BE side 的 HTTP 认证路由器：`HttpHandlerWithAuth::on_header` 在 `config::enable_all_http_auth` 为假时直接放行，否则解析 Basic auth 并走 `on_privilege`。本例端点是 FE 的 Spring 控制器 `/api/meta/namespaces/{ns}/databases`（MetaInfoAction），请求根本不进 BE 这个 handler，故与该缺陷职责无关；它只能解释 BE `/api/meta/{op}/{tablet_id}` 那条不同端点的鉴权。 |
| `be/src/service/http_service.cpp` | 无关 | BE HTTP 服务注册表。第 233-235 行注册的是 `MetaAction` 到 `/api/meta/{op}/{tablet_id}`（tablet 元信息），与 FE 的 `/api/meta/namespaces/{ns}/databases` 路径前缀相同但语义、实现完全不同。本例没有 BE 参与，不构成职责。 |
| `be/test/http/http_auth_test.cpp` | 无关 | BE `HttpAuthTest` 单测，验证 `enable_all_http_auth` 开关下 `on_header` 对空/错误 Basic auth 返回 -1。测试对象是 BE handler，不覆盖 FE 元数据端点的 SHOW 权限过滤，无法暴露本例缺陷，也非职责证据。 |
| `fe/fe-core/src/main/java/org/apache/doris/analysis/ShowCacheHotSpotStmt.java` | 无关 | `ShowCacheHotSpotStmt extends ShowStmt`，是 `SHOW CACHE HOTSPOT` 的语句节点。本例走 HTTP GET 元数据接口，不经过 SQL 解析/Stmt 体系；同名“Show/Cache”仅是同目录下的词汇巧合。 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/meta/MetaService.java` | 只读相关 | 同为 `extends RestBaseController` 的 FE HTTP v2 控制器，提供的是 version/host/port 集群信息（第 49-60 行），不是数据库枚举。作为同类端点写法参照可帮助确认本项目 HTTP 鉴权的统一范式（都先走 RestBaseController 的认证），但不承载本例的权限过滤逻辑。 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/BootstrapFinishAction.java` | 无关 | `/api/bootstrap` 状态查询端点，返回 BootstrapResult（journal 回放进度等）。与 SHOW 权限、数据库枚举无关。 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java` | 必要职责文件 | 缺陷本体。`getAllDatabases`（第 88-121 行）先用 `checkDbPriv(... PrivPredicate.SHOW)` 把有权库累加进 `dbNameSet`，但第 116-120 行 `Collections.sort(dbNames)` 与 `dbNames.subList(...)` 用的是**未过滤的原始 `dbNames`**，`dbNameSet` 计算后从未使用——即过滤结果被丢弃，无 SHOW 权限的库名照样返回。同文件 `getTables`（第 155-170 行）对 `tblNames` 是过滤后返回，`getTableSchema`（第 226 行）也调了 `checkTblAuth`，反证 `getAllDatabases` 是单点笔误而非设计。修复点唯一在此方法。 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/QueryStatsAction.java` | 必要 companion | 必须一起核对的反面对照证据。它同样做 catalog/database 级枚举（`getQueryStatsFromCatalog`/`FromDatabase`），但权限处理正确：catalog 级用 `checkGlobalAuth(.., PrivPredicate.ADMIN)`、database 级用 `checkDbAuth(.., PrivPredicate.SHOW)`，且返回的就是受检后结果。两相对照可确认本项目的正确范式是“先鉴权再返回”，从而坐实 MetaInfoAction 返回未过滤列表是缺陷；但它不需要修改，故为 companion 而非职责文件。 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/restv2/AddStoragePolicyAction.java` | 无关 | `/rest/v2/api/storage_policy` 的 POST 端点，处理存储策略配置（StoragePolicyVo）。不涉及库/表元数据枚举与 SHOW 权限过滤。 |
| `fe/fe-core/src/main/java/org/apache/doris/httpv2/restv2/ESCatalogAction.java` | 无关 | `/rest/v2/api/es_catalog` 下的 get_mapping/search，面向 ES 外部 catalog 查询，不返回数据库清单，也不做 `checkDbPriv` 过滤。 |
| `fe/fe-core/src/main/java/org/apache/doris/resource/Tag.java` | 无关 | `Tag implements Writable`，是 FE/Backend/Broker 资源标签（TYPE_ROLE/VALUE_FRONTEND 等）的枚举载体。它恰好也定义了字符串常量 `VALUE_DEFAULT_CLUSTER = "default_cluster"`（第 65 行），与 MetaInfoAction 第 95 行 `SystemInfoService.DEFAULT_CLUSTER` 字面量相同，但那是 `SystemInfoService` 的常量，不是 `Tag` 的；属关键词巧合，无调用关系。 |
| `fe/fe-core/src/main/java/org/apache/doris/system/SystemInfoService.java` | 只读相关 | 提供 `DEFAULT_CLUSTER = "default_cluster"`（第 72 行）常量，`getAllDatabases` 第 95 行用它判断是否把 ns 改写成 internal catalog，是理解请求分派的前置知识。但它不参与 SHOW 权限判断，也非本次缺陷所在，故只读。 |
| `regression-test/suites/auth_p0/test_http_meta_databases_auth.groovy` | 必要 companion | 本例的直接断言载体。`getDatabases` 请求 `/rest/v2/api/meta/namespaces/default_cluster/databases`：先断言无权限时 body 不含 `dbName`，`grant select_priv` 后断言包含。这条用例正是对“过滤后应只返回可见库”的固化，验证缺陷必须以它为准；但它本身不需修改（缺陷在实现侧），故为 companion。 |
| `regression-test/suites/auth_p0/test_http_meta_tables_auth.groovy` | 只读相关 | 同类端点的权限回归用例，针对 `/databases/{db}/tables`，断言模式与 databases 版一致。它印证 tables 路径已正确（对应 `getTables` 用 `tblNames`），可作为“同族接口应当一致”的旁证，但不直接断言本例的 databases 端点。 |

必要职责替代组（可在候选之外）：`fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java` 的 `getAllDatabases` 方法——把第 116-120 行的 `dbNames` 换为已按 `PrivPredicate.SHOW` 过滤的 `dbNameSet`（同时 `getFromToIndex` 的 maxNum 也须取过滤后集合大小，否则分页边界仍按未过滤总数计算）。除此之外无需改动第二个文件。
必要 companion（无则明确无；不代表可修改）：①`fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/QueryStatsAction.java`（同族枚举端点的正确鉴权范式，反面对照）；②`regression-test/suites/auth_p0/test_http_meta_databases_auth.groovy`（本例断言的固化载体，验证必须以此为准）。二者均为核对证据，不代表可修改、也不在修改范围内。
结论：支持（限源码职责层面）。`getAllDatabases` 计算出 SHOW 过滤集合 `dbNameSet` 却返回未过滤的 `dbNames`，与输入描述“认证非管理员可枚举无 SHOW 权限的库”完全吻合，且同文件 `getTables` 用过滤后的 `tblNames` 返回，构成同文件内反证。本结论只确认源码职责，**不表示修复完成、不表示运行验证通过**；原始对照状态为 unavailable，未取得 4.x/3.x 运行复现证据，故不计定位成功，也不据此追加结构化标签。另需注意：修复时 `getFromToIndex(request, dbNames.size())` 的 maxNum 若仍传未过滤总数，分页边界会按错误基数计算，属同一缺陷的连带部分。
本人确认范围及原文日期：本表仅对 community-66024-v1 单例的源码职责作确认（14 条上下文逐行分类 + 必要职责替代组 + companion），不代表任何修复、运行验证、发布或 Manifest 编辑许可；也未确认旧契约 unavailable 已修复。确认人：kingstar158；日期：2026-11-05。
