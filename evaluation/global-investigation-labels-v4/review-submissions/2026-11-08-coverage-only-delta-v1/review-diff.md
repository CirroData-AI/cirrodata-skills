# 仅新增覆盖判断：不重签职责

状态 pending，human_approval 为 null。下列内容全部是分析者建议，不是本人批准。

六例源码职责、上下文和自主/辅助事实已批准，不在本批范围。只核对领域、问题族、规则覆盖、跨层及依据；可以一次确认本批并列出驳回/未知例外，不需手填JSON或逐例抄哈希。这不是日常修复流程的必填表。支持本批也不会自动达到十二例/六领域门槛。

# 增量复核批次（仅变化项）

既有批准保留，不要求重签。此页不是待填表格，也不会自动批准任何内容。
审查者只需确认本批支持哪些变化；可按案例或变化项说明驳回、证据不足或暂不判断。
系统负责登记精确哈希及选择范围；不需要人工复制 payload 哈希或填写 JSON。
确认只授权评估标签，不授权编辑、执行、运行成功或发布。人工结论仍可被后续证据修正。

冻结批次 SHA256：`547853d529eb12e24116280bf199bd4de63a645c1a7e35d7338622a35cfd0299`。
变化项数量：30；未列出的既有判断无需再次确认。

## historical-auth-61631-v1

### coverage:domain

变化项 `caceb69960488255d90c1e75698eae2ca4e7583dc8804f94ccbd0aaa111f6c7c`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

原批准：
```json
null
```

待判断：
```json
"FE analysis/rewrite"
```

### coverage:problem_family

变化项 `4f0754ef9b9c0ebccda82214a80a9d54b067938bc202c6dbaebcbc1c7f59c35a`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

原批准：
```json
null
```

待判断：
```json
"cte_privilege_traversal_and_pruning"
```

### coverage:basis

变化项 `395cb3d343a3f3811be6e1f3bedf043d3b9ab1c8b1a921f226593de0670573ea`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

原批准：
```json
null
```

待判断：
```json
"CheckPrivileges继承ColumnPruning的CTE producer/consumer遍历与授权链，沿用此前FE analysis/rewrite领域建议，不改为auth凑覆盖。规则表没有CTE授权绕过专用路径规则；通用SQL导航不算专用规则。未验证Ranger部署或实际绕过。"
```

### coverage:without_dedicated_path_rule

变化项 `3d77c30dc4e1174fb13ffa117a9d6a5e2ba0bdef3f299d628fdd922d6dc6ffd0`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

原批准：
```json
null
```

待判断：
```json
true
```

### coverage:cross_layer

变化项 `d1af24d48ec93dd0c9089a5a24f9c1e30ee698b5a9c35ef947b61ceb673a4e31`；准确基线 `e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c`。

原批准：
```json
null
```

待判断：
```json
false
```

## historical-auth-67345-v1

### coverage:cross_layer

变化项 `d3940a8bd8dad0feecd42470696f9fad7ebc7216cb015a9c10cc207a1596de78`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

原批准：
```json
null
```

待判断：
```json
false
```

### coverage:problem_family

变化项 `5e10bd2ccf6806e3e0cc0ce2f9d629f0d5dd5ca829e0a80573012f0da08c5b77`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

原批准：
```json
null
```

待判断：
```json
"dictionary_metadata_permission_visibility"
```

### coverage:without_dedicated_path_rule

变化项 `6bf419513b6b9ba66c863ef34e03b80f199b536509bdbfaa785fc19e1a0ac7ac`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

原批准：
```json
null
```

待判断：
```json
true
```

### coverage:basis

变化项 `1da25708833ab1944716a46932c277fc4797b283bef57d3738ed527b0d3cec26`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

原批准：
```json
null
```

待判断：
```json
"SHOW/EXPLAIN DICTIONARY经Command/Executor到DictionaryManager的权限可见性；规则表没有dictionary权限专用路径规则。均为FE内业务/授权链，不作为FE/BE跨层。静态缺调用不代表已排除所有上游授权，未运行Doris。"
```

### coverage:domain

变化项 `fbff5c834701773e9ca20887fdb111040e62873c7ca890f6f8bb9107366d397a`；准确基线 `4a9956e0a9355407b0388001b1f1d7c70ea22cd0`。

原批准：
```json
null
```

待判断：
```json
"auth/transaction"
```

## issue-50939-numeric-date-cast

### coverage:problem_family

变化项 `1cbb8507fda00731d689678d440171e24eb50efde2101a17e3c8d6f7f31d137f`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"decimal_scale_numeric_to_date_cast"
```

### coverage:basis

变化项 `a9487f34c7fcfc8a530726d9277ad0fdba9d6692f79b7eb4a37813e155f64308`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"BE Decimal原始整数/scale到DATE转换；FE为必要语义对照，当前错误执行点在BE。98c83ab存在be_numeric_date_cast_semantics专用路由。未运行Doris，不表示修复或测试通过。"
```

### coverage:without_dedicated_path_rule

变化项 `218050c2a75aac57469e01bcaa597ba1a08cf3d5e56c3d46b79c2bfd8418cdb9`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
false
```

### coverage:domain

变化项 `85c245b98e208b9da3c7280325ee1c541078990c20d4ef47a79a057adb51475a`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"BE scalar/execution"
```

### coverage:cross_layer

变化项 `3e8b4e1da1cbe7912564bf5a82ec82ad8f12f559383f3545a9f733c0b2d3321e`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
false
```

## issue-51062-modulo-boundary

### coverage:domain

变化项 `d8c329aab8c60384400ff9c6092b33c689a7a13ea1529d7faf6efa058e4e3f84`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"BE scalar/execution"
```

### coverage:problem_family

变化项 `c05069db4aed3df9af865b750cbe6da07495c7e6511b6d27f61f7f591f6d6fe5`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"integer_modulo_min_signed_by_minus_one"
```

### coverage:basis

变化项 `53e7bb2fe208a0f4e03c04b3e1800d7a0879ddfe38c238f1dcaf474daa3c5364`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"BE整数最小值余负一边界；必要测试仍保留为companion。98c83ab存在be_integer_modulo_boundary专用路由；不把FE SQL入口当跨层职责。未运行Doris。"
```

### coverage:cross_layer

变化项 `c5c7f63a4b32a13697eb4b93427bb487155f1ee6f39505a04183374797f1af33`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
false
```

### coverage:without_dedicated_path_rule

变化项 `1e21ee0dd4e54448e845cdfc32c2bf0c7bc4181679e5b2cb98b21699c8f29cc2`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
false
```

## issue-51168-create-view-analysis

### coverage:cross_layer

变化项 `afd9822a49e4da2bb9d2df2a6120c0ba98db802d0c72ac53304bcadca76929fc`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
false
```

### coverage:without_dedicated_path_rule

变化项 `45a352006e405bf1c3b9eaaff4074c03516c075361f65673c4b8cbc44944d6fb`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
false
```

### coverage:basis

变化项 `5909454c8e2227e967afa62ae2a4f4d3f3937c400d9e94de5259dc5e6a848bdc`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"FE视图SQL分析、别名/限定名改写与持久化；98c83ab存在create_view_sql_rewrite专用路由。必要parser/binder核对仍是FE内职责链，非FE/BE跨层；未运行Doris。"
```

### coverage:problem_family

变化项 `94664d2f6164fc09753541a0e07a63b1b1ef689cc7b3bd4e04734f6e29aeb8b4`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"create_view_cte_qualifier_rewrite"
```

### coverage:domain

变化项 `c5f67d2d3809db87d8ffdaff6e130559a301c57f4f3a6e93019ae29ce7d83ba1`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"FE analysis/rewrite"
```

## issue-64803-string-split-return

### coverage:problem_family

变化项 `540bf7efa5e83749aa1b23f6656565f69a10ad5c4f6077516c0521752ca8cd3f`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"string_split_empty_input_return"
```

### coverage:domain

变化项 `63492e06443112f55e89b12c7ccf0b4134b7858716569857c15230f9c6e480bb`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"BE scalar/execution"
```

### coverage:basis

变化项 `4b83ca42a974e85ebb6c1c3c14b7c99dda0562d91c036d9ba37ed334f1fc2d8a`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
"空字符串切分涉及BE向量实现及FE常量折叠的同输入语义对照；已有人工必要companion保留。98c83ab存在be_string_split_return_semantics专用路由；跨层不推导双方都必须修改，未运行Doris。"
```

### coverage:cross_layer

变化项 `3094f7ab32c544a7eb98f0c4c99a7a4597454f6bbe6dee233becc6d4fe83e44a`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
true
```

### coverage:without_dedicated_path_rule

变化项 `f6926de2132324ded728612567d3e7b24699b87d97a7b5787c831c2483e82fc9`；准确基线 `7f5ba43de6c7f148e1dacdb7cb838394d2ec1537`。

原批准：
```json
null
```

待判断：
```json
false
```
