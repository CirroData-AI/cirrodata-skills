# 独立职责审查区（不可作为调查输入）

此目录与 `global-investigation-v1/inputs` 分离，不随 wheel 发布，不加入 Candidate 读取目录。
`responsibility-review.json` 覆盖全部 15 个输入的审查状态，而非 15 个已确认标签。
当前 2 例有准确 blob/行区间/摘录哈希的源码职责草案，13 例仍待源码审查；全部
`metric_eligible=false`、`human_approved=false`，不能计算根因召回或声称标签已补齐。
草案只证明局部职责，不从方法缺失检查自动推断全链路根因，未使用历史修复 patch。
独立审查还须补调用链/竞争解释、必要 companion、最小断言、基线适用性及人工确认。

人工给片段入口的文件/符号是 assisted investigation，必须与无人工路径提示的自动发现
分开度量；禁止把此处路径提示计作自主检索成功。
