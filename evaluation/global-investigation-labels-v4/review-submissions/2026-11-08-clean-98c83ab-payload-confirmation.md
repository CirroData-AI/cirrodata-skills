# 规范化 payload 本人确认（包外，待填写）

先核对原回执中的 Agent 草稿标记及以下疑点，不能只签哈希。
填写本人已复核并支持的精确 payload；不支持或证据不足可逐例保留。
assistance 指被评估预测产生前是否得到人工文件/符号提示，不是审查者为建立标签而补读源码。
规范化源码标签不批准尚有 Agent 草稿标记的领域/覆盖，也不证明 Doris 运行定位成功。
哈希算法只对逐例 .source.json 内容规范化计算，不对本 Markdown 或整个包计算。

## issue-50939-numeric-date-cast

- 原结论：建议支持。
- 待确认源码 payload：`payloads/issue-50939-numeric-date-cast.source.json`
- SHA256：`f36d2135c451f997ec7cdbbbd8d595d4127c0b1fde44e15ec79c257dfa177736`
- 尚待核对：classification_missing:be/src/gutil/strings/split.h；assistance_semantics_not_determined_by_post_prediction_label_review；agent_draft_fields_not_personally_confirmed；necessary_test_evidence_not_in_source_only_top5_scoring_protocol；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## issue-51008-distribution-column-length

- 原结论：Agent草稿（非本人确认）：建议支持。
- 待确认源码 payload：`payloads/issue-51008-distribution-column-length.source.json`
- SHA256：`4410308b67dba982611f93e4ee5644540616a239caa72da5d0206bd4ce9f2140`
- 尚待核对：classification_missing:fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4；classification_missing:fe/fe-core/src/main/java/org/apache/doris/alter/Alter.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/ModifyColumnClause.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/binlog/BinlogManager.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/catalog/InternalSchemaInitializer.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/datasource/ExternalCatalog.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/datasource/iceberg/IcebergMetadataOps.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/datasource/operations/ExternalMetadataOps.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/persist/EditLog.java；classification_missing:pytest/lib/palo_client.py；classification_missing:pytest/sys/test_sys_backup_restore/test_sys_snapshot_restore.py；classification_missing:pytest/sys/test_sys_materialized_view_2.py；classification_missing:regression-test/suites/schema_change_p0/modify_col_type_agg/schema_change_modify_mv_column_type_agg.groovy；agent_draft_fields_not_personally_confirmed；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## issue-51062-modulo-boundary

- 原结论：建议支持。
- 待确认源码 payload：`payloads/issue-51062-modulo-boundary.source.json`
- SHA256：`386a9f08740af197febdd76dfd46d715012b8141e48777efec542209b9f8b237`
- 尚待核对：classification_missing:be/src/gutil/strings/split.h；assistance_semantics_not_determined_by_post_prediction_label_review；agent_draft_fields_not_personally_confirmed；conditional_modification_alternatives_remain_unresolved；necessary_test_evidence_not_in_source_only_top5_scoring_protocol；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## issue-51168-create-view-analysis

- 原结论：建议支持。
- 待确认源码 payload：`payloads/issue-51168-create-view-analysis.source.json`
- SHA256：`949f9259f6efbca433d4574b8ac9a25977723cb3d61e2f934523bcb5d32c559c`
- 尚待核对：classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/CreateViewStmt.java；assistance_semantics_not_determined_by_post_prediction_label_review；agent_draft_fields_not_personally_confirmed；conditional_modification_alternatives_remain_unresolved；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## issue-51188-mysql-local-infile

- 原结论：建议支持。
- 待确认源码 payload：`payloads/issue-51188-mysql-local-infile.source.json`
- SHA256：`a8f9601d2147e1e87810c378ecdbe745a4844f4b23810c9cd2d116d14f7c8940`
- 尚待核对：classification_missing:extension/DataX/doriswriter/src/main/java/com/alibaba/datax/plugin/writer/doriswriter/DorisStreamLoadObserver.java；classification_missing:fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/CreateRoutineLoadStmt.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/LoadColumnsInfo.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/clone/BackendLoadStatistic.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/clone/LoadStatisticForTag.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/cloud/load/CloudLoadManager.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/cloud/load/CloudRoutineLoadManager.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/LoadAction.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/mysql/MysqlChannel.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/qe/StmtExecutor.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/task/StreamLoadTask.java；classification_missing:pytest/sys/test_sys_delete_load.py；old_contract_unavailable_retained；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## issue-60213-cloud-restore-state

- 原结论：证据不足。
- 待确认源码 payload：`无正面 payload；保留证据不足/不适用`
- SHA256：`不适用`
- 尚待核对：classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/RestoreStmt.java；responsibility_groups_unresolved；old_contract_unavailable_retained；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## issue-64803-string-split-return

- 原结论：支持。
- 待确认源码 payload：`payloads/issue-64803-string-split-return.source.json`
- SHA256：`df27dba7398c58bea701ad02d98e55b3eef8411499856e4fabb4f6e6b6ab9203`
- 尚待核对：classification_missing:be/src/vec/functions/function_string.h；assistance_semantics_not_determined_by_post_prediction_label_review；agent_draft_fields_not_personally_confirmed；necessary_test_evidence_not_in_source_only_top5_scoring_protocol；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## issue-64828-integer-division-boundary

- 原结论：证据不足。
- 待确认源码 payload：`无正面 payload；保留证据不足/不适用`
- SHA256：`不适用`
- 尚待核对：classification_missing:be/src/vec/functions/int_div.cpp；assistance_semantics_not_determined_by_post_prediction_label_review；agent_draft_fields_not_personally_confirmed；necessary_test_evidence_not_in_source_only_top5_scoring_protocol；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## issue-66419-mysql-load-reserved-identifier

- 原结论：支持。
- 待确认源码 payload：`payloads/issue-66419-mysql-load-reserved-identifier.source.json`
- SHA256：`e728b877c499a70ed7e5b312c302019c503ca43c22c035d48663cb2c4ae11513`
- 尚待核对：classification_missing:be/src/http/action/stream_load.cpp；classification_missing:extension/DataX/doriswriter/src/main/java/com/alibaba/datax/plugin/writer/doriswriter/DorisStreamLoadObserver.java；classification_missing:fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/CreateRoutineLoadStmt.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/DataDescription.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/LoadColumnsInfo.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/clone/BackendLoadStatistic.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/clone/LoadStatisticForTag.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/cloud/load/CloudLoadManager.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/cloud/load/CloudRoutineLoadManager.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/LoadAction.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/mysql/MysqlChannel.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/task/StreamLoadTask.java；classification_missing:pytest/sys/test_sys_delete_load.py；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## development-68716-41-v1

- 原结论：证据不足。
- 待确认源码 payload：`无正面 payload；保留证据不足/不适用`
- SHA256：`不适用`
- 尚待核对：classification_missing:be/src/exec/sink/vrow_distribution.cpp；responsibility_groups_unresolved；agent_draft_fields_not_personally_confirmed；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## development-69490-41-v1

- 原结论：基线不适用。
- 待确认源码 payload：`无正面 payload；保留证据不足/不适用`
- SHA256：`不适用`
- 尚待核对：classification_missing:be/src/cloud/cloud_meta_mgr.cpp；responsibility_groups_unresolved；agent_draft_fields_not_personally_confirmed；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## community-68714-v1

- 原结论：支持。
- 待确认源码 payload：`payloads/community-68714-v1.source.json`
- SHA256：`6265e00b9c9e4f51d9cacb34ede24ff70e4408bd8d41f3b038aef178637b451d`
- 尚待核对：classification_missing:be/src/exprs/function/cast/cast_to_boolean.h；classification_missing:be/src/exprs/function/if.cpp；classification_missing:be/src/exprs/vcondition_expr.h；classification_missing:be/test/exprs/function/function_num_if_test.cpp；classification_missing:be/test/format/orc/orc_convert_to_orc_literal_test.cpp；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/DistributionDesc.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/HashDistributionDesc.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/LiteralExpr.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/RandomDistributionDesc.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/datasource/lance/source/LancePredicateConverter.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/rules/expression/rules/FoldConstantRuleOnFE.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/stats/ExpressionEstimation.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/If.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteral.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateLiteral.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeLiteral.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DateTimeV2Literal.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/DoubleLiteral.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/FractionalLiteral.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/IntegerLikeLiteral.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/Literal.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/NumericLiteral.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/StringLikeLiteral.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/literal/TimeV2Literal.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/types/BooleanType.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/util/TypeCoercionUtils.java；classification_missing:fe/fe-core/src/test/java/org/apache/doris/nereids/rules/expression/rules/NestedCaseWhenCondToLiteralTest.java；classification_missing:fe/fe-core/src/test/java/org/apache/doris/nereids/trees/expressions/literal/BooleanLiteralTest.java；classification_missing:regression-test/suites/nereids_p0/sql_functions/cast_function/test_cast_array_functions_by_literal.groovy；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## community-68722-v1

- 原结论：证据不足。
- 待确认源码 payload：`无正面 payload；保留证据不足/不适用`
- SHA256：`不适用`
- 尚待核对：classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/LiteralExpr.java；responsibility_groups_unresolved；agent_draft_fields_not_personally_confirmed；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## community-68749-v1

- 原结论：、支持。
- 待确认源码 payload：`payloads/community-68749-v1.source.json`
- SHA256：`6f1720608db4959d66ff9a7ca99ff78b9b3650a71d001f51544af4286eb5e5cd`
- 尚待核对：classification_missing:be/src/exec/sink/vrow_distribution.cpp；classification_missing:fe/fe-core/src/main/antlr4/org/apache/doris/nereids/DorisParser.g4；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/DistributionDesc.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/HashDistributionDesc.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/RandomDistributionDesc.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/catalog/DistributionInfo.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/catalog/HashDistributionInfo.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/catalog/OlapTable.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/catalog/TableIf.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/datasource/CatalogIf.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/datasource/InternalCatalog.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/datasource/hive/HMSExternalTable.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilder.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/parser/LogicalPlanBuilderForEncryption.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/CreateTableInfo.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/DistributionDescriptor.java；classification_missing:regression-test/suites/jsonb_p0/test_jsonb_distribution_column.groovy；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## community-69062-v1

- 原结论：证据不足。
- 待确认源码 payload：`无正面 payload；保留证据不足/不适用`
- SHA256：`不适用`
- 尚待核对：classification_missing:be/src/exec/sink/vrow_distribution.cpp；responsibility_groups_unresolved；agent_draft_fields_not_personally_confirmed；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## community-55729-v1

- 原结论：议基线不适用。
- 待确认源码 payload：`无正面 payload；保留证据不足/不适用`
- SHA256：`不适用`
- 尚待核对：classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/LoadStmt.java；responsibility_groups_unresolved；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## community-66024-v1

- 原结论：支持。
- 待确认源码 payload：`payloads/community-66024-v1.source.json`
- SHA256：`1bf36c4c38c28e4a9735b22a64a7d09b1f700fdc96c97c45b1f223af0d556338`
- 尚待核对：classification_missing:be/src/http/http_handler_with_auth.cpp；classification_missing:be/src/service/http_service.cpp；classification_missing:be/test/http/http_auth_test.cpp；classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/ShowCacheHotSpotStmt.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/cloud/CacheHotspotManager.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/httpv2/meta/MetaService.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/BootstrapFinishAction.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/MetaInfoAction.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/httpv2/rest/QueryStatsAction.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/httpv2/restv2/AddStoragePolicyAction.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/httpv2/restv2/ESCatalogAction.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/resource/Tag.java；classification_missing:fe/fe-core/src/main/java/org/apache/doris/system/SystemInfoService.java；classification_missing:regression-test/suites/auth_p0/test_http_meta_databases_auth.groovy；classification_missing:regression-test/suites/auth_p0/test_http_meta_tables_auth.groovy；necessary_test_evidence_not_in_source_only_top5_scoring_protocol；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## historical-auth-61631-v1

- 原结论：支持。
- 待确认源码 payload：`payloads/historical-auth-61631-v1.source.json`
- SHA256：`bd28e8460581e9fc9d41c4199ad1ec1768b2bd91599e46a15f0ccd7bf38e49bf`
- 尚待核对：classification_missing:fe/fe-core/src/main/java/org/apache/doris/analysis/UserIdentity.java；assistance_semantics_not_determined_by_post_prediction_label_review；agent_draft_fields_not_personally_confirmed；conditional_modification_alternatives_remain_unresolved；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## historical-auth-67345-v1

- 原结论：支持。
- 待确认源码 payload：`payloads/historical-auth-67345-v1.source.json`
- SHA256：`69d681f1d124452828711bd47a33e788b255daa18086005214abad4f2c18fa1b`
- 尚待核对：classification_missing:fe/fe-common/src/main/java/org/apache/doris/common/PatternMatcher.java；source_path_missing:fe/fe-core/src/main/java/org/apache/doris/common/PatternMatcher.java；assistance_semantics_not_determined_by_post_prediction_label_review；agent_draft_fields_not_personally_confirmed；conditional_modification_alternatives_remain_unresolved；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：

## historical-storage-68715-v1

- 原结论：证据不足。
- 待确认源码 payload：`无正面 payload；保留证据不足/不适用`
- SHA256：`不适用`
- 尚待核对：classification_missing:be/benchmark/binary_cast_benchmark.hpp；assistance_semantics_not_determined_by_post_prediction_label_review；agent_draft_fields_not_personally_confirmed；conditional_modification_alternatives_remain_unresolved；exact_new_payload_personal_confirmation_pending
- 本人姓名：
- 本人结论／需修订字段：
- 本人独立复算的完整 SHA256：
