"""Post-prediction source review assistance; not a localization rule or label."""
import argparse
from pathlib import Path
import json
import hashlib
import subprocess

from evaluation.review_source_supplement import build_supplement


ROOT = Path(__file__).resolve().parents[2]
FE = 'fe/fe-core/src/main/java/org/apache/doris/'
LIT = FE + 'nereids/trees/expressions/literal/'
FOLD = FE + 'nereids/rules/expression/rules/FoldConstantRuleOnFE.java'
MYSQL = FE + 'load/loadv2/MysqlLoadManager.java'
RESTORE = FE + 'backup/RestoreJob.java'
CLOUD = FE + 'cloud/backup/CloudRestoreJob.java'
BINARY = 'be/src/vec/functions/function_binary_arithmetic.h'
CAST = 'be/src/exprs/function/cast/'
INDEX = 'be/src/storage/index/inverted/inverted_index_writer.cpp'


def case(cid, responsibilities, companions, chain, limits, questions, terms):
    return dict(case_id=cid, responsibilities=responsibilities, companions=companions,
                chain=chain, limits=limits, questions=questions, context_terms=terms)


# Analyst-selected exact source citations AFTER prediction; never product routing.
SPECS = [
    case('issue-60213-cloud-restore-state',
        [RESTORE, CLOUD],
        {FE+'analysis/RestoreStmt.java': '参数输入；先审为只读，不等于必要修改。',
         FE+'backup/BackupHandler.java': '构造 CloudRestoreJob 并传递 reserveReplica；先审为只读。'},
        [(FE+'analysis/RestoreStmt.java', 188, 200, 'reserveReplica =', '参数解析，且全局强制分配可覆盖 reserveReplica。', 'entry'),
         (FE+'backup/BackupHandler.java', 604, 627, 'new CloudRestoreJob', 'cloud 创建链向子类传参。', 'dispatch'),
         (RESTORE, 233, 260, 'properties.put(PROP_RESERVE_REPLICA', '构造器已保存属性；force allocation 可覆盖，不能认定缺持久化。', 'counterevidence'),
         (RESTORE, 798, 813, 'if (reserveReplica)', '保留副本策略时取来源分区分配，再进入 resetPartition。', 'dispatch'),
         (RESTORE, 1480, 1502, 'return resetTabletForRestore', '父类 resetPartition 最终虚分派至 resetTablet。', 'dispatch'),
         (CLOUD, 312, 354, 'super.resetPartitionForRestore', '子类调用父类；cloud tablet reset 创建 CloudReplica，与普通分配需分开审。', 'implementation'),
         (RESTORE, 2783, 2808, 'gsonPostProcess', 'Binary 与 Gson 回读均恢复 reserveReplica，属于反证。', 'counterevidence')],
        ['当前准确基线不支持“完全未保存 reserveReplica”的简单判断。',
         'CloudReplica 数量/分配语义不能直接套用普通 BE 副本；无重启前后元数据或运行证明。'],
        ['是否需要先判定当前基线不适用或证据不足？', '若仍支持职责草案，请区分属性回放、来源分配与 cloud replica 转换，确认必要组和反证。'],
        r'reserveReplica|resetPartition|resetTablet|ReplicaAllocation'),
    case('issue-64828-integer-division-boundary', ['be/src/vec/functions/int_div.h'],
        {'be/src/vec/functions/int_div.cpp': '注册桥；未见必须修改注册的证据。', BINARY: '列/常量分派；先审为只读，不自动加进必要修改组。'},
        [('be/src/vec/functions/int_div.cpp', 28, 38, 'DivideIntegralImpl', '注册把 int_divide 绑定到 DivideIntegralImpl。', 'entry'),
         (BINARY, 99, 146, 'Op::template apply<ResultType>(a, b, c, null_map)', '列/常量路径调用数组 apply，逐行路径调用标量 apply。', 'dispatch'),
         (BINARY, 810, 829, 'is_const_right', 'ConstOrVectorAdapter 选择列/常量、常量/列等路径。', 'dispatch'),
         ('be/src/vec/functions/int_div.h', 33, 67, 'libdivide::divider', '数组分支用 libdivide，特定类型直接除法；标量只显式保护零除数。', 'implementation'),
         ('regression-test/suites/nereids_p0/sql_functions/test_arith_functions.groovy', 22, 53, 'int_divide(1, 1)', '现有此 suite 展示普通算术；该摘录不是最小 BIGINT/-1 断言证明。', 'test')],
        ['没有 boundary_values 完整建表/数据和 SIGFPE 运行证据。',
         'libdivide 与直接除法分支的实际故障位置不能仅凭代码存在确认；Int128、NULL 和常量组合需区分。'],
        ['最小必要职责是否只有 int_div.h？注册/分派头应为只读还是必要 companion？', '确认相关上下文，不因测试不参与生产执行就判为无关。'],
        r'int_divide|DivideIntegral|vector_constant|IntegralDivide|class '),
    case('issue-66419-mysql-load-reserved-identifier', [MYSQL],
        {FE+'task/StreamLoadTask.java': '下游旧 SqlParser 的 columns header 再解析边界；先审为只读。',
         'be/src/http/action/stream_load.cpp': 'HTTP header 到 TStreamLoadPutRequest 的传输边界；先审为只读。'},
        [(FE+'analysis/DataDescription.java', 620, 634, 'getFileFieldNames', '原始字段名由 DataDescription 暴露。', 'entry'),
         (MYSQL, 271, 287, 'Joiner.on', '字段名直接拼接，映射 SQL 另有去反引号；不是仅映射表达式才可能丢引用。', 'implementation'),
         (MYSQL, 397, 405, 'KEY_IN_PARAM_COLUMNS', '拼接结果写入 Stream Load HTTP columns header。', 'boundary'),
         ('be/src/http/action/stream_load.cpp', 439, 450, 'request.__set_columns', 'BE HTTP 接口将 columns header 放入请求。', 'boundary'),
         (FE+'task/StreamLoadTask.java', 367, 376, 'setColumnToColumnExpr', 'FE StreamLoadTask 接收请求并进入 columns parser。', 'dispatch'),
         (FE+'task/StreamLoadTask.java', 499, 525, 'new SqlParser', '旧 SQL parser 重新解析 COLUMNS，具有解析失败分支；不能只凭通用 Nereids parser 路径认定职责。', 'implementation')],
        ['冻结报告为 4.0.2，当前 3.1 只证明静态职责，不证明复现。', '下游 parser 是职责边界，不因此必须同时修改；Nereids parser 是否存在别的入口需单独证据。'],
        ['确认序列化职责、再解析 companion 和最小必要文件；是否排除只凭关键词入选的 Nereids parser？'],
        r'getColumns|setColumnToColumnExpr|columns|import_column|load'),
    case('development-68716-41-v1',
        [FE+'nereids/trees/expressions/functions/executable/StringArithmetic.java', 'be/src/exprs/function/function_string_search.cpp'],
        {FE+'nereids/trees/expressions/ExpressionEvaluator.java': 'FE 注解注册与反射分派，只读。', FOLD: '常量函数折叠调用入口，只读。'},
        [(FOLD, 549, 562, 'ExpressionEvaluator.INSTANCE.eval', 'FE 常量函数折叠交给表达式求值器。', 'entry'),
         (FE+'nereids/trees/expressions/ExpressionEvaluator.java', 178, 213, 'StringArithmetic.class', '求值器收集 StringArithmetic 的 ExecFunction 注解。', 'dispatch'),
         (FE+'nereids/trees/expressions/functions/executable/StringArithmetic.java', 799, 830, 'split(Pattern.quote', 'FE 先从左 split，再按负计数取后缀。', 'implementation'),
         ('be/src/exprs/function/function_string_search.cpp', 505, 548, 'substr.rfind', 'BE 负计数从右查找，可与重叠分隔符的 FE 路径不同。', 'implementation')],
        ['冻结输入只规定两条路径一致，尚未裁定重叠分隔符的规范结果。', '两实现同列不表示两者都需要修改；应审查可选必要组，而不是强制 FE+BE 联合编辑。'],
        ['一致性职责是否已证实？哪一侧为规范语义仍未定时，可否只批准职责导航而不批准修改范围？', '确认重叠、正/负/零计数、NULL 测试上下文的相关性；不自动把 suite 存在当断言覆盖。'],
        r'substring_index|substringIndex|ExecFunction|class '),
    case('community-68714-v1', [LIT+'FractionalLiteral.java'],
        {LIT+'DoubleLiteral.java': '实际继承/回落分派，只读。', LIT+'Literal.java': 'checkedCastTo 分派，只读。', FOLD: '常量 CAST/IF 折叠入口，只读。', FE+'nereids/trees/expressions/functions/scalar/If.java': '条件加入 BOOLEAN cast，只读。', CAST+'cast_to_boolean.h': 'BE Float64 对照，只读。'},
        [(FE+'nereids/trees/expressions/functions/scalar/If.java', 44, 51, 'BooleanType.INSTANCE', 'IF 构造把已绑定条件转成 BOOLEAN。', 'entry'),
         (FE+'nereids/util/TypeCoercionUtils.java', 478, 489, 'unSafeCast', '类型不一致时生成转换表达式。', 'dispatch'),
         (FOLD, 499, 540, 'child.checkedCastTo', 'FE CAST 常量折叠调用 literal checkedCastTo。', 'dispatch'),
         (LIT+'Literal.java', 334, 348, 'return uncheckedCastTo', 'Literal 校验后虚分派到 uncheckedCastTo。', 'dispatch'),
         (LIT+'DoubleLiteral.java', 84, 112, 'return super.uncheckedCastTo', 'DoubleLiteral 不单独处理 BOOLEAN，回落 FractionalLiteral。', 'dispatch'),
         (LIT+'FractionalLiteral.java', 89, 113, 'floatValue() == 0', 'Double 在判零前被收窄为 float，支持 tiny 非零值丢失的静态假设。', 'implementation'),
         (FOLD, 621, 637, 'condition.equals(BooleanLiteral.TRUE)', 'IF 折叠依据已转换的条件 literal 选分支。', 'dispatch'),
         (CAST+'cast_to_boolean.h', 68, 79, 'const Float64& from', 'BE 直接在 Float64 上与零比较，是对照反证。', 'counterevidence')],
        ['完整静态路径不替代准确基线运行证明；String→DOUBLE 的解析/保存仍需对照。', 'literal 兄弟类可能是类型基础设施，不能批量按文件名判无关。'],
        ['是否支持 FractionalLiteral 为必要职责，其他分派/BE 对照为只读？', '逐项区分 literal 基类、无关类型与测试，确认相同输入值而非不同解析精度。'],
        r'class |extends |checkedCastTo|uncheckedCastTo|Boolean|floatValue|5[eE]-324'),
    case('community-68722-v1', [LIT+'FractionalLiteral.java', CAST+'cast_to_basic_number_common.h'],
        {LIT+'DoubleLiteral.java': 'FE 实际分派，只读。', FOLD: 'FE CAST 折叠入口，只读。', CAST+'cast_to_int.h': 'BE float 列调用公共转换 helper，只读。', CAST+'cast_base.h': '最终 static_cast_set，只读。'},
        [(FOLD, 524, 540, 'child.checkedCastTo', 'FE literal CAST 折叠入口。', 'entry'),
         (LIT+'DoubleLiteral.java', 84, 112, 'return super.uncheckedCastTo', 'DOUBLE 的 integral 转换回落到 FractionalLiteral。', 'dispatch'),
         (LIT+'FractionalLiteral.java', 47, 77, 'new BigDecimal(value.toString())', 'FE 从浮点十进制文本构造 BigDecimal 后转 LARGEINT。', 'implementation'),
         (CAST+'cast_to_int.h', 79, 105, 'CastToInt::from_float', 'BE 浮点列走 from_float，并区分 strict/非 strict 错误处理。', 'dispatch'),
         (CAST+'cast_to_basic_number_common.h', 182, 206, 'CastUtil::static_cast_set(to, from)', 'BE helper 检查有限值/范围，再转换原始浮点值。', 'implementation'),
         (CAST+'cast_base.h', 72, 88, 'to = static_cast<ToFieldType>(from)', '非 BOOLEAN 目标最终使用原浮点的 static_cast。', 'dispatch')],
        ['静态路径说明文本十进制与二进制浮点转换差异，不自动裁定 FE/BE 谁是规范。', '普通 DOUBLE 列未见必须经 variant 分派；variant 文件作为上下文需单独说明，不能自动列 companion。'],
        ['预期仅一致还是规定二进制精确值？语义未定时如何表达可选职责组？', '确认必要修改实现与只读分派的边界；保留溢出和 strict mode 反证。'],
        r'class |extends |from_float|static_cast|LargeInt|LargeIntType|uncheckedCastTo|checkedCastTo'),
    case('community-68749-v1', [FE+'catalog/HashDistributionInfo.java'],
        {FE+'nereids/trees/plans/commands/info/DistributionDescriptor.java': 'Nereids 前置校验及 catalog 转换，只读候选。', FE+'analysis/HashDistributionDesc.java': '调用类型校验的桥，只读候选。', FE+'datasource/InternalCatalog.java': '创建时转换 DistributionInfo，只读候选。'},
        [(FE+'nereids/trees/plans/commands/info/CreateTableInfo.java', 744, 757, 'distribution.validate', 'CREATE TABLE 调用 distribution 前置校验。', 'entry'),
         (FE+'nereids/trees/plans/commands/info/DistributionDescriptor.java', 106, 145, 'new HashDistributionDesc', '校验列/键约束后可转换为 catalog HashDistributionDesc。', 'dispatch'),
         (FE+'nereids/trees/plans/commands/info/CreateTableInfo.java', 1131, 1138, 'distribution.translateToCatalogStyle', 'CreateTableInfo 保存转换后的 DistributionDesc。', 'dispatch'),
         (FE+'datasource/InternalCatalog.java', 2524, 2535, 'distributionDesc.toDistributionInfo', '建表执行路径把描述转为实际分布信息。', 'dispatch'),
         (FE+'analysis/HashDistributionDesc.java', 109, 127, 'HashDistributionInfo.checkDistributionColumnType', 'catalog 桥对实际列调用公共类型校验。', 'dispatch'),
         (FE+'catalog/HashDistributionInfo.java', 58, 84, 'type.isArrayType', '公共类型校验拒绝多种类型，但该方法未列 BITMAP。', 'implementation')],
        ['校验方法缺 BITMAP 分支不等于全建表路径一定接受：还需审查 ColumnDefinition 和其他上游拒绝。', '静态链不声称当前基线运行已复现；通用解析器可为入口但不是当然必要修改组。'],
        ['公共校验是否足以构成必要职责？是否需要前置校验 companion，还是只读即可？', '确认 BITMAP 可到达该链而非更早已拒绝；逐项判断 parser 上下文。'],
        r'createTable|visitCreateTable|Distribution|distribution|class '),
    case('community-69062-v1', [INDEX],
        {'be/src/storage/segment/column_writer.cpp': '写入调用与错误传播，只读候选。'},
        [('be/src/storage/segment/column_writer.cpp', 618, 631, 'builder->add_values', '段列写入调用索引 writer，RETURN_IF_ERROR 传播失败。', 'entry'),
         (INDEX, 36, 48, 'should_analyzer', '是否分词由索引属性决定，需与 untokenized 复现匹配。', 'dispatch'),
         (INDEX, 360, 390, 'new_inverted_index_field', 'slice 长度被传入 field 构造，再 add_document；错误向上传播。', 'implementation'),
         (INDEX, 314, 332, 'new_field_char_value', 'untokenized 路径设置字符字段。', 'dispatch'),
         (INDEX, 353, 358, 'field->setValue((char*)s, len)', '字段接口显式接收长度，不能仅凭 NUL 假定这里直接截断。', 'counterevidence'),
         (INDEX, 239, 253, 'catch (const CLuceneError& e)', 'CLucene addDocument 异常映射为索引错误。', 'boundary')],
        ['原两臂契约完整，不应误记为 original_contract_or_attempt_unavailable。', '冻结输入要求的 CLucene NUL safeguard 是否存在于准确运行产物尚无证明；未读取该历史修复 patch。', '错误传播链不证明存储字节已经损坏；整批失败、事务和最终查询行为需要运行证据。'],
        ['可否先确认 BE 索引职责但保持依赖适用性证据不足？', '第三方是必要修改对象、运行前置条件，还是只读语义边界？不能凭 PR 编号生成权限。'],
        r'inverted|add_values|CLucene|class |createTable|stream'),
    case('community-66024-v1', [FE+'httpv2/rest/MetaInfoAction.java'],
        {FE+'httpv2/controller/BaseController.java': '认证和 ConnectContext 建立，只读候选。'},
        [(FE+'httpv2/rest/MetaInfoAction.java', 86, 125, 'dbNameSet.add', '实际路由带 namespaces；已构建按 SHOW 过滤的集合，却对原 dbNames 排序和分页返回。', 'implementation'),
         (FE+'httpv2/controller/BaseController.java', 65, 102, 'ctx.setThreadLocalInfo', 'Basic auth 分支检查密码并建立用户上下文；不能把关闭 admin 检查解释为匿名访问。', 'entry')],
        ['首次输入路径缺 namespaces；原首次契约缺失保持 unavailable，不用本补充重建。', '源码可支持修订输入的职责判断，但不追认首次复现或自主定位成功。', 'admin-only 配置、cookie 分支与 SHOW 权限过滤是不同控制项。'],
        ['确认响应使用错误集合的职责与认证 companion；是否批准只读职责而保持首次对照不可得？', '逐项区分 FE HTTP、BE HTTP、其他 REST 和权限回归测试上下文。'],
        r'getAllDatabases|checkWithCookie|SHOW|auth|meta/databases|namespaces|class '),
    case('issue-51008-distribution-column-length', [FE+'alter/SchemaChangeHandler.java'],
        {FE+'analysis/ModifyColumnClause.java': 'MODIFY COLUMN 输入定义，只读候选。'},
        [(FE+'alter/SchemaChangeHandler.java', 627, 649, 'lightSchemaChange = olapTable.getEnableLightSchemaChange', 'VARCHAR 长度变更可走 light schema change。', 'implementation'),
         (FE+'alter/SchemaChangeHandler.java', 2132, 2142, 'processModifyColumn', 'ALTER 收集轻量路径资格。', 'dispatch'),
         (FE+'alter/SchemaChangeHandler.java', 2238, 2263, 'if (lightSchemaChange)', '轻量路径与 createJob 分支分离，需对照检查可达性。', 'dispatch'),
         (FE+'alter/SchemaChangeHandler.java', 1604, 1634, 'Can not modify distribution column', 'createJob 内已有分布列变更拒绝；其存在不覆盖所有路径。', 'counterevidence')],
        ['这是对既有参与者案例请求独立复核，不把旧参与者支持自动转独立。', '需完整表结构及 light_schema_change 配置，不能仅引用已有拒绝分支认定正确。'],
        ['请独立核对轻量路径是否绕过分布列检查，并声明是否参与此前定位或规则修改。'],
        r'processModifyColumn|lightSchemaChange|distribution|Distribution|class '),
    case('issue-51188-mysql-local-infile', [MYSQL],
        {FE+'qe/StmtExecutor.java': 'LOCAL_FILE 路由入口，只读候选。', FE+'mysql/MysqlChannel.java': '共享读通道实现，只读候选。'},
        [(FE+'qe/StmtExecutor.java', 3141, 3158, 'executeMySqlLoadJobFromStmt', 'LOCAL_FILE 路由至 MysqlLoadManager。', 'entry'),
         (MYSQL, 207, 235, 'fetchOnePacket', '异常处理在未 finished 时排空同一 MysqlChannel。', 'implementation'),
         (MYSQL, 317, 339, 'mysqlLoadPool.submit', '异步线程也 fetchOnePacket，完成后设置 finished 并结束输入流。', 'implementation'),
         (MYSQL, 83, 103, 'private boolean finished', 'finished 是普通 boolean；需要结合并发时序审查，字段存在不等于读通道互斥。', 'counterevidence')],
        ['两个读入口静态存在不等于竞态已运行复现；需检查具体错误时序、取消与完成等待。', '不能仅添加 synchronized 而不审查阻塞、连接可恢复性和结束包消费。'],
        ['请独立确认排空阶段的单读者职责，必要组/companion 和并发反证；声明是否参与此前定位或规则修改。'],
        r'fetchOnePacket|MysqlChannel|fillByteBufferAsync|isFinished|volatile|class ')
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', action='append', required=True, help='full_commit=clean_checkout')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    repositories = {}
    for value in args.repo:
        commit, path = value.split('=', 1)
        if commit in repositories:
            raise ValueError('duplicate baseline')
        repositories[commit] = Path(path)
    inputs = {}
    for name in ('global-investigation-v1', 'global-investigation-v2'):
        base = ROOT/'evaluation'/name
        for row in json.loads((base/'input-lock.json').read_bytes())['cases']:
            if row['case_id'] in inputs:
                raise ValueError('duplicate frozen case')
            inputs[row['case_id']] = base/row['input']
    result = build_supplement(root=ROOT/'evaluation/global-investigation-labels-v4',
        work='review-requests/2026-11-05-paired-roles-v5/review-work.json', packet='review-packet.json',
        submitted='review-submissions/2026-11-05-kingstar158-paired-partial.md',
        correction='review-submissions/2026-11-05-paired-reviewer-correction.json',
        specs=SPECS, repositories=repositories, frozen_inputs=inputs, output=args.output,
        control_state={'head': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD']).decode().strip(),
                       'worktree_clean': not bool(subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain'])),
                       'operator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    print(json.dumps({'status': result['status'], 'cases': result['case_count'],
                      'quality_metrics_calculated': False, 'human_approved': False}))


if __name__ == '__main__':
    main()
