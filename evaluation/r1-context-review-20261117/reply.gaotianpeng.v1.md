# 仅新增五项上下文分类回传

审查者：gaotianpeng
审查时间（UTC）：2026-11-17T02:08:42Z
是否参与本例定位：否
是否参与规则或排序修改：否
作出分类前是否看过预测排名：否

以下每项填写：相关只读上下文／无关／证据不足，并给出源码行号和理由。

- TableName.java；无关；理由：该类只是表名的容器与解析/序列化（TableName(String alias) 按 "." 拆分为 ctl/db/tbl，第 59–72 行；analyze 补默认 catalog/db，第 104–121 行；toSql/toString 输出带反引号限定名，第 176–215 行）。它在本问题链路里仅承载视图自身名称的分析与权限检查（CreateViewInfo.init 中 viewName.analyze 与 checkTblPriv），不参与 Nereids 的星号展开、CTE 解析或列限定符赋值；持久化列上的"外层限定符"由关系绑定与 index-in-SQL 重写机制产生，与本类无关。
- BindRelation.java；相关只读上下文；理由：该规则负责关系绑定，第 152–168 行在 bindWithCurrentDb 中通过 findCTEContext 识别 CTE 名并构造 LogicalCTEConsumer，直接命中"CTE + SELECT star"这一环节；第 374–379 行注释 "for create view stmt replace tableName to ctl.db.tableName"，把限定表名写入 statementContext.addIndexInSqlToString，正是把表名替换为限定名、使展开列带上外层限定符的持久化来源。故本文件能解释"展开列带外层限定符"的行为。
- EliminateLogicalPreAggOnHint.java；无关；理由：该规则仅消除 LogicalPreAggOnHint 节点并调用 setHintForcePreAggOn(true)（第 32–37 行），处理预聚合 hint，与 CTE、星号展开、列限定符持久化均无解释或排除作用。
- EliminateLogicalSelectHint.java；无关；理由：该规则仅消除 select hint（SET_VAR/ORDERED/LEADING/USE_CBO_RULE，第 57–82 行）并写入会话变量与 hint map，与 CTE、星号展开、列限定符无关。
- SimpleColumnDefinition.java；无关；理由：该类是列名+注释的简单 POJO（第 25–48 行），translateToColWithComment 仅返回 ColWithComment(name, comment)，服务于显式声明的视图列清单（CreateViewInfo.translateToLegacyStmt 第 83–84 行），不含任何限定符逻辑；星号展开列的持久化走 createFinalCols(outputs) 与 rewriteSql，不经过本类。

本次不重新判断适用性或必要职责，不授权编辑、执行或发布。
