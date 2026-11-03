# 旧九案例及三分支选择非回退

准确、干净控制提交 7e7b6d1：旧九案例执行完整 Patch Plan / Context Pack / Manifest /
strict patch-ready artifact 校验，并与已冻结非回退基线比较通过。未应用补丁或执行 Doris 服务。
nine-case-runs 保存实际消费产物和 lineage，重建型大索引仅保存绑定与哈希。

3.1/4.0.8/4.1.4.1 的准确源码，FE/BE 各一项固定输入，共六项上下文选择复核。
stable-comparison.json 逐项绑定 0.17.0 对照报告 SHA-256；文件、关联文件、诊断和预算均相同。
这是上下文选择等价性，不是三分支完整修复或运行资格。

原 summary/rows 保留了对 0.16.0 诊断字段比较的 difference_requires_review；
同一选择/预算与 0.16.0 相同，但诊断字典已在 0.17.0 发生历史扩展。
随后对实际稳定版 0.17.0 的诊断逐项核对完全一致，审计结论为无新增回退；未覆盖旧差异。
首次编排读错旧归档字段的 KeyError 也保存在 previous-failed-orchestration。

provenance.json 绑定产物、比较、编排与失败日志。无新增 held-out 或泛化质量声明。
