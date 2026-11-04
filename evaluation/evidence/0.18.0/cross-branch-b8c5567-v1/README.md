# b8c5567：旧九案例与三分支选择非回退

控制面干净提交：`b8c55672d446dbe1eb01c442a641add26f63f828`。
使用原 regression-v1 九案例数据集、准确 3.1 源码及新建 caller-owned 工作区，
执行完整 Patch Plan / Context Pack / Manifest / strict patch-ready 回放，
再按原 0.10.0 非回退基线比较。结果见 nine-case-replay、evaluation、comparison 三份 JSON。
这是既有 development cohort 非回退，不是新的 held-out 质量声明。

在准确 3.1、4.0、4.1 基线上分别重建索引，使用与上一轮相同的 FE/BE 查询，
核对六项核心选择、诊断字段、直接 companion 与源码读取预算。
上一轮为 7e7b6d1，保留过 0.16.0 旧诊断差异并已确认与 0.17.0 稳定记录一致；
本轮不重写那些旧差异，直接核对上一轮原始结构化输出。

六项是 Context Pack 源码选择对照，不是三分支完整 Manifest、编译或回归运行资格。
不生成、应用补丁或修改 Doris。准确源码和控制面在运行前后保持干净，
无新 held-out、独立职责质量或整分支资格声明。summary.json 记录实际总结果。

inventory.json 绑定全部原始报告、编排脚本与输出字节。
