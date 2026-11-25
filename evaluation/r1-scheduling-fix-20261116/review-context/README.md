# 新增上下文的独立增量分类

请只复核以下五个已冻结上下文文件与问题的相关性。沿用已有输入、源码基线和职责组；不用重签适用性或职责标签。开发方未预填答案，不需要提供私有职责正文。

复核问题见同目录冻结输入；准确源码 commit/tree、blob 和预测哈希见 request.json。文件按路径排序，不按预测名次排序。请按既有增量复核方式逐项回复：

`文件路径；相关只读上下文 / 无关 / 证据不足；源码依据或理由`

分类不授予编辑、运行或发布权限；缺项和证据不足继续保留未知。工程侧按 evaluation/review_batches.py 的现有协议登记精确变化，不将本请求当作批准，也不要求人工抄写哈希。

- fe/fe-core/src/main/java/org/apache/doris/analysis/TableName.java（blob 210425d530417d5149225db43c6002443c540929）
- fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindRelation.java（blob 71522720ef40a06e58ca79556a8dec87af956356）
- fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/EliminateLogicalPreAggOnHint.java（blob 9f40f8e97b9bfee066509fec91d6c0f7add94e7a）
- fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/EliminateLogicalSelectHint.java（blob 92c1ee8f3e863869f64a006545d40c0f5105f9ba）
- fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/SimpleColumnDefinition.java（blob e4e7f2013cb341b627453cbd401319ab000e1705）
