# 其余领域独立源码复核（待填写）

只读材料：pending.json、inputs/、sources/及source-references.json；不展示预测排名。
Agent草案的“sufficient”不是人工结论，旧“证据不足”原文完整保留；不要求审查者支持草案。
必要companion是必须核对的证据，不是必须修改的文件。没有运行Doris，不计运行定位成功。
若内容需要修订，先填修订建议，再生成新精确payload，不能签旧哈希批准修改后的内容。
正式批准前需本人对精确source-role及coverage payload分别确认。未填写不算批准。

## issue-60213-cloud-restore-state

- 待查：旧独立结论仍为证据不足，不因新Agent草案改为支持。
- 待查：对比父类回读与Cloud子类gsonPostProcess未调用super的虚分派；不能只看父类函数就排除子类回放缺失。
- 待查：另查resetTabletForRestore忽略replicaAlloc是否是Cloud固有分配语义；不得与restart现象直接画等号。
- 待查：缺重启前后元数据和实际回放类型，两个竞争解释均需反证。

- 待审职责payload SHA256：`8ffa09870de279c96129e23bea5512e7673d682b9d067df01c9b02a03cab35fd`
- 待审覆盖payload SHA256：`adcf32860cd1a638a94d6ddf6014ef7ad0f8060aa6baf001275c0813aea6aa32`
- 本人姓名：
- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：
- 源码职责结论（支持精确payload／驳回／证据不足／基线不适用）：
- 本人核对的职责payload SHA256：
- 覆盖标签结论及本人核对的payload SHA256：
- 依据／反证／必要修订／未运行等限制：

## issue-64828-integer-division-boundary

- 待查：旧独立结论为可达性静态支持，但未实测SIGFPE；保持证据不足，允许只支持源码职责而不称根因。
- 待查：分别核对scalar、vector-constant及nullable适配，不把其中一路自动推广到所有输入类型。

- 待审职责payload SHA256：`3040e0727662bfd7170a5aa0bdc1239999822b2bf7194a66b877596fe511ea9c`
- 待审覆盖payload SHA256：`372a9091ec8546df6cf8b23e29878ca1ef516cf7a5819d7567126233183f118e`
- 本人姓名：
- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：
- 源码职责结论（支持精确payload／驳回／证据不足／基线不适用）：
- 本人核对的职责payload SHA256：
- 覆盖标签结论及本人核对的payload SHA256：
- 依据／反证／必要修订／未运行等限制：

## development-68716-41-v1

- 待查：冻结输入未裁定自重叠分隔符规范语义，不自动要求FE+BE共同修改。
- 待查：若只能支持A/B可选职责组，请明确哪组在何种语义下成立；不要为提高召回率选组。

- 待审职责payload SHA256：`87872182c4f2cf7374a159c7633eae08f4a343e5cd5e508fe75073c52b0a1bc9`
- 待审覆盖payload SHA256：`a0d7b83db39812a7c0ab990d4f545bdc8f07c4e1bfd792a28356252bddb16cea`
- 本人姓名：
- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：
- 源码职责结论（支持精确payload／驳回／证据不足／基线不适用）：
- 本人核对的职责payload SHA256：
- 覆盖标签结论及本人核对的payload SHA256：
- 依据／反证／必要修订／未运行等限制：

## community-68722-v1

- 待查：FE十进制文本与BE二进制真值各自自洽；一致性要求不能自动决定修改侧。
- 待查：优先明确语义约束或保留条件化替代组；未决时继续证据不足。

- 待审职责payload SHA256：`30f6b884b8f7832ece7677ca739ccbdd42079abc5b08535be141bb47093279b6`
- 待审覆盖payload SHA256：`5a80b91039a7647ec935066cc6db52ecf2cd4aa1352fb481008c83100bfdf52b`
- 本人姓名：
- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：
- 源码职责结论（支持精确payload／驳回／证据不足／基线不适用）：
- 本人核对的职责payload SHA256：
- 覆盖标签结论及本人核对的payload SHA256：
- 依据／反证／必要修订／未运行等限制：

## community-69062-v1

- 待查：setValue(ptr,len)显式带长度，不可在该层断言NUL被截断。
- 待查：区分索引调用方职责与CLucene内部缺陷，缺依赖实现或复现应留痕，不虚构唯一修改点。

- 待审职责payload SHA256：`9bb172ddecc47fd9f079325358482388828e503ace7a1e9d5041fa88f96a7f28`
- 待审覆盖payload SHA256：`f40b6b5b4ba89537965d5abeb1d5decc7fe4bf331fd07292b0034afe01abe1fb`
- 本人姓名：
- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：
- 源码职责结论（支持精确payload／驳回／证据不足／基线不适用）：
- 本人核对的职责payload SHA256：
- 覆盖标签结论及本人核对的payload SHA256：
- 依据／反证／必要修订／未运行等限制：

## community-66024-v1

- 待查：已有源码职责批准不重签；旧契约unavailable不能靠覆盖批准恢复两臂可评分。
- 待查：本例只核对覆盖草案，不代表auth/transaction领域已有两个合格真实案例。

- 待审职责payload SHA256：已有批准保持不变，不重签
- 待审覆盖payload SHA256：`c7accd25a69bfa2d69ce5caee4062e6d7d54119a9f5f4f2e818dc733b3ca1a4f`
- 本人姓名：
- 是否参与定位／规则修改／形成结论前看过预测排名（分别填写）：
- 源码职责结论（支持精确payload／驳回／证据不足／基线不适用）：
- 本人核对的职责payload SHA256：
- 覆盖标签结论及本人核对的payload SHA256：
- 依据／反证／必要修订／未运行等限制：
