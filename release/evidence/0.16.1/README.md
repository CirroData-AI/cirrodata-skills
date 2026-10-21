# 0.16.1 发布证据

状态：release convergence，尚未发布、未取得本版审批。每个场景按其实际 validation_kind
记录：安装 smoke、提交绑定静态回放、受控契约测试、旧闭环只读审计；后三者不冒充新运行。
旧 release/evidence/0.16.0 及 evaluation 归档保持原字节。

`scenario-SHA256SUMS` 冻结四场景核心证据；trial plan 同时绑定其内容摘要，后续不得替换。
`SHA256SUMS` 为本版发布证据快照，收敛阶段可纳入新的候选/待审批报告，旧报告不覆盖。
所有新审批先为 pending，只有用户明确批准当前候选后才记录 approved。
