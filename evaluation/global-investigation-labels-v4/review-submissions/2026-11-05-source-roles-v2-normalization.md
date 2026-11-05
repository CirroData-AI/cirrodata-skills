# 六例角色草案 v2：去重语义与待本人确认状态

[待确认 v2](2026-11-05-source-roles-pending-v2.json) SHA-256：
`3456d4e709106f8d8a73324382fdb9021ab9a209320a00b3c217a7a869fca685`。

[代填核对记录](2026-11-05-delegated-payload-check.json)原样记录本轮限制：
按 gaotianpeng 工程判断标准进行的会话内代填核对，不是 gaotianpeng 本人独立批准。
即便逐路径、逐 blob 核过，仍不能替代真实本人签署；本轮过程声明也不自动升为本人独立性声明。
既有 v6 十一例独立回应在原范围内保留，不因本次代填核对变成十三例。

## 实查结果与字段定义

实查整包 `3cc69c46…`：六例 v1 的 required_files、required_companions 与 relevant_context_paths
重叠均为零。#68714 的 FractionalLiteral、#66024 的 MetaInfoAction 没有出现在该 v1 草案
的 relevant_context_paths 中；原表上下文表写“相关”与最终 JSON 的顶层字段不是同一件事。
因此不修改事实来迎合“有两处必需职责重叠”的说法，也不对 v1 进行追改。

六例 v1 的 read_only_context 与 relevant_context_paths 共重复十三条。
原消费器把这些集合合并用于相关性分类，不会双计；职责命中只使用 required_files + required_companions。
只读及其他相关上下文都不构成必需职责，更不构成可编辑范围。
这不是已发现的编辑授权漏洞，但字段互斥可以减少误读，故追加 v2：

| 字段 | v2 含义 |
| --- | --- |
| required_files | 此替代组的必要职责证据文件，不直接授予修改许可 |
| required_companions | 此替代组必须检索核对的 companion，可保持只读，不等于必须修改 |
| read_only_context | 此替代组的只读上下文，不与该组前两项重复 |
| relevant_context_paths | 不属于任何职责组字段的额外相关上下文 |
| unrelated_paths | 明确无关且不与上述任何相关角色重叠的路径 |

去重不改变每组必要文件、companion、只读角色、替代组、相关性全集、无关分类和所有 source_blobs。
原批准消费器继续兼容冗余形式，不为历史标签引入破坏性重解释。
纯归一化器遇到职责组冲突、相关/无关冲突或缺 blob 绑定时会拒绝，而不是代替审查者裁决。

## 新旧 payload 对照

六例 v2 全部仍为 `human_approval: null`。v1 的代填核对不会转移成 v2 批准，
也没有改写旧 v1、原表、原清单或首轮预测。

| 案例 | v1 SHA-256 | v2 SHA-256 |
| --- | --- | --- |
| issue-66419-mysql-load-reserved-identifier | `784bbf06454712c906a5abe17e02533d82feccd28a3a09dbe23740a8c7c22996` | `df06a65788e825f3de03df5b6c709ea075fc20c13c61ba0a5be4b1da47389e3c` |
| community-68714-v1 | `21ec24693ddf49b9d4c92356566b1e5f5f3a6719c45331b5d3287ad37acdf0b3` | `b5952742812d3d76fa5c2a0de4ac7f9d380d6d2f24c412eb881c0ede1debce80` |
| community-68749-v1 | `48ee22a180a7d4881163ae952f7e22e464a5edb9eb3251a5f2bd88eddb93b3f7` | `460126d3afb1f75d7e3c34be523c42bcacaf60c36827de6c232b1d4ae6aa98d5` |
| community-66024-v1 | `7f2e240483292ae5ff569a29be89593767b1f55353c3cd6a8c28e12ed9810ac5` | `228a482b93c6dd93110155d7411c0cc744810c716c56695f74a902c3e319e3ff` |
| issue-51008-distribution-column-length | `2f3ff0f4c78b96a1d25cdf06aa64551702ed31af313a55eff2034beb11fbb8b3` | `361ae50549b607ea6f8f4f110b4dfad97c8f14d05e5ce6639ec79bcc31826197` |
| issue-51188-mysql-local-infile | `2bd7e3fc59762d81c1a5b24fc899643f5df2f30be875fba58bc458106923c8de` | `bbb96e1b9ab57c9dbb6c275f12d82b85bc9c9f11e4a3c7cfe02b7c673295d08b` |

真实本人后续可确认精确 v2 与上述字段语义；代填者无需为了推进流程冒称本人批准。
五例证据不足、规则覆盖字段、领域覆盖及质量门槛仍按原实际状态保留，不从本次去重推断已通过。
当前正式标签零、独立回应十一例，未计算实际质量指标、未提交、未推送或升版。
