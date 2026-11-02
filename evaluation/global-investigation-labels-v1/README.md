# 独立职责审查区（不可作为调查输入）

此目录与 `global-investigation-v1/inputs` 分离，不随 wheel 发布，不加入 Candidate 读取目录。
`responsibility-review.json` 覆盖全部 15 个输入的审查状态，而非 15 个已确认标签。
当前 2 例有准确 blob/行区间/摘录哈希的源码职责草案，13 例仍待源码审查；全部
`metric_eligible=false`、`human_approved=false`，不能计算根因召回或声称标签已补齐。
草案只证明局部职责，不从方法缺失检查自动推断全链路根因，未使用历史修复 patch。
独立审查还须补调用链/竞争解释、必要 companion、最小断言、基线适用性及人工确认。

人工给片段入口的文件/符号是 assisted investigation，必须与无人工路径提示的自动发现
分开度量；禁止把此处路径提示计作自主检索成功。

新增 evaluator-only 核验入口：`python -m evaluation.investigation_readiness --repo <准确提交>=<源码目录>`，
每个基线重复传入 --repo。按 Git tree/blob/行区间重核草案摘录，拒绝哈希漂移和将 v1 草案直接
改为 approved/metric_eligible；源码引用成立不等于职责判断成立。2026-11-02 已核验两例四处引用，
仍有 0 个独立批准标签，不计算 recall。新批准流程须独立建立审查凭证，不能自动升级草案。
该入口同时检查正式回放的控制面与源码 checkout 是否准确且干净，不运行 Doris、不执行预测。
