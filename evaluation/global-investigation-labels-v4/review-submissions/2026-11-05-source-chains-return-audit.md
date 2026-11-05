# 职责补充审查返回：接收结果与精确角色确认

状态：已接收实际填写；六例角色 payload 待 gaotianpeng 本人确认，五例保留证据不足。
不是定位成功、运行验证或发布验收。

后续核对：本轮明确是代填内容核对、不是本人独立批准；已追加[字段互斥 v2 及语义说明](2026-11-05-source-roles-v2-normalization.md)。
下文六例 v1 哈希保留为历史草案，不追改，也不自动将其核对转为 v2 批准。

## 原文与计数

[提交原文](2026-11-05-gaotianpeng-source-chains-review.md)按 78,896 字节归档，
SHA-256 `9bc08d86cde6a53998e9c29907989d6c06b4a50405de792e3b08ea38b77821d1`。
[机器接收记录](2026-11-05-gaotianpeng-source-chains-intake.json)保留逐例字段及 88 条上下文意见，不修改原表。
填写前备份与原 inventory 中表单字节一致；其余 108 项仍与原 inventory 匹配。

消息汇总写 7 支持／4 证据不足，但实际表单及逐例列表是 **6 支持／5 证据不足**：

- 源码职责支持：#66419、#68714、#68749、#66024、#51008、#51188。
- 证据不足：#60213、#64828、#68716、#68722、#69062。

不把 #69062 补算为支持，不因字段有填写就视为批准。
原表明确“代填不等于独立批准”，须 gaotianpeng 本人对精确 payload 确认；
既有十一例独立性确认及 v6 汇总在原范围内保留，不借此改写新结论或新增两例独立数量。
最终确认应明确是否用本次逐例结论更新相应旧粗粒度意见，旧意见与前驱哈希均保留。

## 已转换的六例角色草案

[待确认 JSON](2026-11-05-source-roles-pending-v1.json)的格式有意不同于正式批准标签，
且全部 `human_approval: null`；批准标签消费器应拒收该草案。
该文件只表达源码职责和上下文，没有覆盖字段批准，不授予任何修改权限。

六例待确认整包 SHA-256：`3cc69c46281f96c35156792d24a0af1ed8eba6e4d643592b1a708dd1fb091c49`。
无需重填整张表：本人可按该整包及下表逐例 payload 哈希确认六例角色草案及归一化说明，
同时确认表内“未参与定位/规则修改、形成结论前未看排名”的过程声明；不同意的案例可单独修订。

必要 companion 是“必须检索并核对的职责证据”，不是“必须修改的生产文件”。
#66024 的 BaseController、#51188 的 MysqlChannel 原表同时写为必要 companion 和只读，
草案将其归为 companion 一次，保留只读访问含义，不再重复放进 `read_only_context`。
这项归一化也需要本人确认。所有缩写只在准确源码中唯一展开，不新增推测路径。

| 案例 | 规范化 payload SHA-256 |
| --- | --- |
| issue-66419-mysql-load-reserved-identifier | `784bbf06454712c906a5abe17e02533d82feccd28a3a09dbe23740a8c7c22996` |
| community-68714-v1 | `21ec24693ddf49b9d4c92356566b1e5f5f3a6719c45331b5d3287ad37acdf0b3` |
| community-68749-v1 | `48ee22a180a7d4881163ae952f7e22e464a5edb9eb3251a5f2bd88eddb93b3f7` |
| community-66024-v1 | `7f2e240483292ae5ff569a29be89593767b1f55353c3cd6a8c28e12ed9810ac5` |
| issue-51008-distribution-column-length | `2f3ff0f4c78b96a1d25cdf06aa64551702ed31af313a55eff2034beb11fbb8b3` |
| issue-51188-mysql-local-infile | `2bd7e3fc59762d81c1a5b24fc899643f5df2f30be875fba58bc458106923c8de` |

本人确认这些精确 payload 后，才可追加实际独立过程/逐例决定及批准记录；
不要求把源码支持改成 Doris 运行成功。若不同意某角色，可以仅修订该例，其他原文仍保留。

## 需要修正或澄清的证据

1. **#64828 分派说明反了。** 完整 blob `c20d27767cd01a2d95dd4e70a5754599e5ff9a09` 的
   167–177 行在 nullable `adapt_normal_vector_constant` 调用 `Base::vector_constant`；
   122–125 行传整个数组 `Op::apply(a,b,c,null_map)`，进入 int_div.h 的数组/libdivide 分支。
   107–112 行的 `vector_vector` 才逐行调用标量 apply。不能从列除常量直接推出 x86 idiv SIGFPE；
   类型转换及真实崩溃仍待验证。该例继续证据不足，不修改原表来掩盖差异。
2. **#68716 的 BE 负计数不必命中两次。** blob `a7e3fa0cbf3b977563a70c5fc262f3117944d7f8`
   的 520–524 行在 `++num == neg_part_number` 时立即 break，count=-1 时第一次命中即可。
   FE='a'/BE='' 的报告结果与这一纠正不冲突；等价片段不是 Doris 运行复现。
3. **#60213 的 RestoreStmt 标签冲突。** 原文把它列只读上下文，又在表中标无关。
   两层 force 覆盖都是条件分支，不能推断任意 reserveReplica 请求都会被覆盖。
   #64828 的 IntegralDivide/ArithmeticFunctionBinder、#68716 的 BuiltinScalarFunctions 也存在
   只读字段与表中无关冲突；这些证据不足案例不生成正向 payload。
4. **规则覆盖仍待核对。** “Doris 有专用文件/方法”不能代替“Skills 预先有专用路径规则”。
   因此本轮没有把这些字段自动转换成 `without_dedicated_path_rule` 批准；
   跨层、辅助来源及领域覆盖也不从包名或旧草案自动推断。
5. **片段实测按来源分开。** JDK/C++ 等价行为在表中由提交者报告，尚未附片段源码、命令、
   工具链和日志哈希；已保留这一方法声明，不声称本接收者重新执行或取得 Doris 运行证据。
   #68714 的 float 收窄事实不能进一步证明全项目只存在这一处精度问题；
   JDK long 饱和也不等价于 C++ LARGEINT 转换规范。

## 当前门禁

正式获批结构化标签仍为零，独立回应仍按既有 v6 的十一例；不提前计作十三例。
五例证据不足保留在原尝试范围中，不通过删除分母来生成更好指标。
未计算质量指标、未新增 held-out/运行资格，未修改 Doris、预测、Manifest 或阈值。
未提交、未推送、未升版。
