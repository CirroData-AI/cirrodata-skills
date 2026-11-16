# S1：主调用测试的优先级传播

结论：阶段开发对照通过；保持不发布。候选为本地隔离提交 `7da0be2ddceb1cfb26868baf91181dc4c83cd84e`，父提交为旧实验第2候选 `45da70d233f2014e607eb77b1206156776afedc3`。这是工程演进主计划的新里程碑候选1/3，旧两候选的失败结果不改写。

修复仅在 `named_test_candidates` 合并处为独立主调用测试证据建立优先级0的提案，原次级转换提案保留为 `auxiliary_operation_evidence`。该优先级同时传到 `promoted`、`inspection_order` 和后续断言线索评估。主 CAST 的嵌套普通调用仍不提权；元数据命中仍须经正文/断言核验，不赋予 required-test 或编辑权限。没有案例编号、Doris 文件路径或特定函数名特判，没有改动索引或发现规则。

固定20例全部预测冻结后，独立消费既有公开开发集标签，结果如下：

| 原九例指标 | 0d6317b | 4b13e25 | 旧候选2 | S1 |
| --- | --- | --- | --- | --- |
| 完整职责命中 | 0/9 | 5/9 | 5/9 | 6/9 |
| 无关上下文比例或保守上界 | 30/44 | 47/95 | ≤47/96 | ≤46/96 |
| 累计源码读取字节 | 947284 | 2250246 | 2324063 | 2327196 |

S1 新增 #51062，旧五例均保留。43个已知无关、3个未分类、96个上下文；准确无关比例仍为空，46/96是把3个未知全部当无关的上界。11例全部可评分开发案例的完整命中为6/11，领域覆盖缺口不变，不能用九例分母替代总体质量验收。

#51062 单元测试 `be/test/vec/function/function_arithmetic_test.cpp` 从旧候选64项检查范围之外进入第4个检查位置；其主调用优先级为0，原转换优先级1完整保留。正文读到 `mod` 测试调用，预算内读取 `function_test_util.h` 后生成1条工厂执行到状态断言的静态链接；回归测试保留2条预期异常断言链接。动态分派和缺陷覆盖仍标记未验证/待审查。相对旧候选，20例中只有该例的报告路径集合发生变化：单元测试替换了无关的 `ArithmeticFunctionBinder.java`。

首轮预算仍为11个展示文件、12个搜索探针、64个检查文件、单blob 65536字节、源码总量262144字节；辅助读取计入相同物理成本。#51062 实读261850字节，未超限。没有借用片段调查的更大预算。

验证：35项相关正反例测试通过；冻结候选的全量1088项单元测试通过；`validate-skills`、`validate-script-versions`、`validate-localization-debt`、`validate-release-state`、`evaluate-localization-baseline`、`validate-no-repo` 均通过，无仓库检查仅有预期 `REPO_DIR_NOT_PROVIDED` 提示。源码与控制仓库重放前后保持干净，既有输入和结果哈希复核通过。

证据入口：

- [准确候选与14份实现快照哈希](candidate.json)、[相对父候选的两文件差异](priority-propagation.patch)、[冻结协议](protocol.json)。
- [完整20例逐例对照](comparison.json)、[与旧候选的路径和成本差异](previous-candidate-paths.json)、[阶段结果](decision.json)。
- [预测冻结清单](replay/summary.json)、[原始预测与输入清单](replay/inventory.json)、[#51062报告](replay/reports/issue-51062-modulo-boundary.report.json)。
- [单元测试日志](tests.log)、[工程门禁日志](gates.log)、[历史完整性](integrity.json)；对应 `*-execution.json` 保存准确命令、退出状态和耗时。

`score.py` 仅消费本批冻结报告与既有公开开发标签，所有比较臂使用相同职责评分和角色分类；同时保留legacy结果。开发实现不读取标签；本轮未读取 #62746 私有答案、未筛新案例、未启动 Doris、未改 VERSION 或阈值。没有消费或替代正式发布质量门禁。#64803 大文件/helper 断点仍留给 S2，本次未实施 S2。
