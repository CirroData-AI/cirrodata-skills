# 其余领域源码/覆盖复核回执（可编辑，未批准）

请在此填写，不改[封存材料包](../review-requests/2026-11-07-remaining-domains-source-v3/review-form.md)。
材料 inventory 字节SHA256：`25c4682b3fd6c7ecb74cf8094b1442b6afaef27f7911118d30ce071d889f222b`。
精确payload与逐例问题在同包 pending.json；83条path/blob引用对应完整Git blob，不含预测排名。
允许驳回、证据不足或基线不适用；请不要为完成数量签字。
旧证据不足原文保留，新Agent静态判断不是本人结论；所有待审批准仍为null。
单例payload采用UTF-8 `json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)`计算SHA256。
源码职责与覆盖payload分别确认，必要companion不是编辑许可。未运行Doris的限制保留。

## issue-60213-cloud-restore-state

- 本人姓名：gaotianpeng
- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：否
- 源码职责结论及本人重算的payload SHA256：建议保持证据不足，静态上支持 CloudRestoreJob 职责。`8ffa09870de279c96129e23bea5512e7673d682b9d067df01c9b02a03cab35fd`。
- 覆盖标签结论及本人重算的payload SHA256：storage/recovery，有专用规则，非跨层，autonomous。 `adcf32860cd1a638a94d6ddf6014ef7ad0f8060aa6baf001275c0813aea6aa32`。
- 父/子类Gson回调与Cloud副本分配两个解释的反证、缺失材料或修订：
  - 解释1：GsonUtils 在 993 行对反序列化对象调用 `gsonPostProcess()`，CloudRestoreJob 已注册为子类型（587 行），所以虚分派会进入 `CloudRestoreJob.gsonPostProcess`（541 行）。该方法只恢复 storageVaultName，未调用 super，`RestoreJob.gsonPostProcess`（2801 行）里的 reserveReplica 等七个标志因此保持默认 false。reserveReplica 字段没有 @SerializedName（176 行），只能靠 properties 恢复。这一点有源码支持。
  - 解释2：`CloudRestoreJob.resetTabletForRestore`（326 行起）为每个 tablet 只建一个 CloudReplica，不使用 replicaAlloc。这更像 Cloud 的固有分配语义，而且与重启无关，不能解释"重启后丢失"。
  - 限制：解释1只说明回放后 reserveReplica 变为 false。重启后实际读到的分配（803 行、843 行处 reserveReplica 的使用）是否改变了用户可见结果，缺少重启前后的元数据和实际回放类型。未运行。

## issue-64828-integer-division-boundary

- 本人姓名：gaotianpeng
- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：否
- 源码职责结论及本人重算的payload SHA256：建议只支持职责在 int_div.h，根因保持证据不足。 `3040e0727662bfd7170a5aa0bdc1239999822b2bf7194a66b877596fe511ea9c`。
- 覆盖标签结论及本人重算的payload SHA256：BE scalar/execution，有专用规则，非跨层，autonomous。 `372a9091ec8546df6cf8b23e29878ca1ef516cf7a5819d7567126233183f118e`。
- 标量/常量向量/可空路径依据、未实测SIGFPE等限制或修订：
  - 标量路径：`apply(a, b, is_null)`（int_div.h 61–63 行）计算 `a / (b + is_null)`，b=-1 时 is_null=0，INT64_MIN / -1 走硬件除法，可触发 SIGFPE。vector_vector 和 constant_vector 带 null_map 的版本经 function_binary_arithmetic.h 111、138 行进入这条路径。
  - 常量向量路径：带 null_map 的 vector_constant（function_binary_arithmetic.h 122–125 行）调用数组 apply（int_div.h 38–57 行），Int64 走 `libdivide::divider<A>(-1)`。
  - 反证：按 libdivide 上游算法，除数为 ±1 时是移位加取反，不走硬件除法，INT64_MIN 会回绕而不是 SIGFPE。冻结 SQL `int_divide(min_bigint_column, -1)` 中 -1 是常量，若走这条路径，可能得到错误值而不是崩溃。未核对 `thirdparty/patches/libdivide-5.0.patch`，也未确认 -1 实际以 const 列传入。
  - 两条路径都缺少 INT_MIN / -1 保护，职责仍唯一在 int_div.h。但"SIGFPE 来自哪条路径"静态上不能确定，不能把标量路径结论推广到常量向量路径。未实测。

## development-68716-41-v1

- 本人姓名：gaotianpeng
- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：否
- 源码职责结论及本人重算的payload SHA256：建议证据不足：保留条件化 A/B 两组，不选组。 `87872182c4f2cf7374a159c7633eae08f4a343e5cd5e508fe75073c52b0a1bc9`。
- 覆盖标签结论及本人重算的payload SHA256：BE scalar/execution，有专用规则，跨层，autonomous。 `a0d7b83db39812a7c0ab990d4f545bdc8f07c4e1bfd792a28356252bddb16cea`。领域按BE还是FE归属依赖语义裁定，请本人判断。
- 自重叠分隔符语义是否明确、条件化A/B职责组或证据不足：
  - FE（StringArithmetic.java 802–826 行）先用 `split(Pattern.quote(delim), -1)` 从左做不重叠切分。'aaa' 按 'aa' 切成 ["", "a"]，取 -1 得到 'a'。
  - BE（function_string_search.cpp 333–360 行）从右 `rfind`，'aaa' 中最右的 'aa' 在位置 1，取其后内容。两边对重叠匹配的定义不同。
  - 冻结输入只要求两边一致，没有裁定规范语义，也没有 MySQL 兼容等外部约束。所以只能写成条件化组：以左起不重叠为准时，组B（改 BE）成立；以右起匹配为准时，组A（改 FE）成立。
  - 不应为提高召回率选组。未运行，未核对 MySQL 行为。

## community-68722-v1

- 本人姓名：gaotianpeng
- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：否
- 源码职责结论及本人重算的payload SHA256：建议证据不足，保留 FE/BE 条件化两组。`30f6b884b8f7832ece7677ca739ccbdd42079abc5b08535be141bb47093279b6`。
- 覆盖标签结论及本人重算的payload SHA256：FE analysis/rewrite，规则外，跨层，autonomous。 `5a80b91039a7647ec935066cc6db52ecf2cd4aa1352fb481008c83100bfdf52b`。修改侧未定时，主领域归属也未定，请本人判断。
- 十进制文本与二进制真值取舍、修改侧是否未定或其他修订：
  - BE（cast_to_basic_number_common.h 193–203 行）先 `std::trunc`，再按 double 的精确二进制值转换，得到 99999999999999997748809823456034029568。
  - FE 按 pending 依据用最短十进制串 "1.0E38" 构造 BigDecimal，得到 10^38。两种结果各自自洽。
  - "字面量与列一致"本身不能决定改哪一侧。若以 IEEE 精确值为规范，应改组A（FE）；若以十进制文本为规范，应改组B（BE），但后者与常规 double 语义不符，倾向不大。
  - 本轮未重新逐行读 FractionalLiteral 的 LARGEINT 分支，依赖 pending 中的依据。未运行。

## community-69062-v1

- 本人姓名：gaotianpeng
- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：否
- 源码职责结论及本人重算的payload SHA256：建议证据不足。 `9bb172ddecc47fd9f079325358482388828e503ace7a1e9d5041fa88f96a7f28`。
- 覆盖标签结论及本人重算的payload SHA256：storage/recovery，规则外，非跨层，autonomous。 `f40b6b5b4ba89537965d5abeb1d5decc7fe4bf331fd07292b0034afe01abe1fb`。
- 显式长度接口反证、CLucene依赖实现/复现缺口或修订：
  - 未分词字段走 `new_field_char_value`，调用 `field->setValue((char*)s, len)`（inverted_index_writer.cpp 355–357 行），显式带长度，不能在这一层断言 NUL 被截断。
  - 异常经 `new_inverted_index_field`（315–328 行）或 `add_document`（240–250 行）转成 INVERTED_INDEX_CLUCENE_ERROR，`add_values` 用 RETURN_IF_ERROR 让整批失败（362–392 行）。
  - 拒绝 NUL 的位置在 contrib/clucene。它在基线中只是 submodule 指针 `08d45e54…`，源码不在本仓库 tree 中，Agent 未读，无法确认是 CLucene 内部缺陷还是调用方应预处理。
  - 是捕获后降级、预先转义，还是修 CLucene，源码不能裁定，不虚构唯一修改点。未复现。

## community-66024-v1

- 本人姓名：gaotianpeng
- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：否
- 已有源码职责批准保持不变（若需修改请另述）：不修改，保持 kingstar158 已批准的 `a55ecc59…`，不重签。
- 覆盖标签结论及本人重算的payload SHA256：建议基线不适用，或对 assistance 证据不足。 `c7accd25a69bfa2d69ce5caee4062e6d7d54119a9f5f4f2e818dc733b3ca1a4f`。领域 auth/transaction、规则外、非跨层的分类合理，但 assistance=unknown，`validate_coverage` 不接受，即使批准也不能消费。
- 旧契约unavailable、无法完整两臂评分等限制或修订：旧契约 unavailable，不能确认原始两臂是自主还是辅助，也不能靠覆盖批准恢复。批准这一行也不会让 auth/transaction 有可评分案例，该领域仍需至少两个新的可比较资产。
