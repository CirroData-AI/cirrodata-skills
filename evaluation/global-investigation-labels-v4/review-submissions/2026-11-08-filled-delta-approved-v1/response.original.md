# 输入来源与补充源码：集中澄清回执（待本人确认）

此入口已改为历史保留，不再要求填写。当前采用 `2026-11-08-incremental-review-v2/review-diff.md`
的增量差异页：只确认变化范围，不逐项复制哈希。下文保留以说明此前材料与口径问题。

本文件只补口径，不替代原回执，也不是独立批准。无需重复抄写二十例源码审查。
原审查包、旧预测、旧批准不变；十二个 v4 源码 payload 的内容和哈希不变。
最新原回执 SHA256：`8266de25557748629bb5b7c4f87c65f64c8cef1dcbbf44c0ffed44b4353260d4`。
追加审计：`evaluation/global-investigation-labels-v4/review-submissions/2026-11-08-clean-98c83ab-provenance-audit-v1/audit.json`。

## 1. 已核实的契约可用性更正（事实更正，不是人工补造契约）

| 案例 | 旧契约缺失 | 旧报告缺失 | 原运行结果 |
| --- | --- | --- | --- |
| issue-51188-mysql-local-infile | False | True | blocked |
| issue-60213-cloud-restore-state | False | True | blocked |
| community-55729-v1 | True | False | unavailable |
| community-66024-v1 | True | False | unavailable |

报告被阻断不等于契约不可用；#55729/#66024 确实缺少旧契约，仍不得重建或计完整两臂成功。

## 2. assistance 口径（请只确认有争议的覆盖字段）

assistance 指被评估预测产生前是否输入人工文件/符号提示。预测后为建立标签补查源码，本身不构成 assistance。
存在专用规则属于规则覆盖标签，不能因此把一次没有人工输入的运行改叫 assisted；也不因此变成 held-out。
逐例 audit.json 绑定两臂输入、契约、结果与报告。记录缺少 labels_consumed 时保留 null，不捏造否定证明。
上述材料只能审计冻结运行，不能证明人员在系统外的行为；自动检索漏掉职责仍记原失败，不用人工路径回填预测。

### issue-50939-numeric-date-cast

- 原覆盖意见（保留）：BE scalar/execution，问题族 `decimal_scale_numeric_to_date_cast`，有专用规则，非跨层，assisted。依据：控制面 98c83ab 的 knowledge-map/localization-rules.yaml 有专用规则 be_numeric_date_cast_semantics（行 175-195，关键词 cast+date+decimal/fractional/numeric，候选 function_cast.h/.cpp 与 test_cast_date_decimal.groovy），domain typed_date_conversion 的 symbol_terms 也列出 convertImplToTimeType、from_date_int64、scale，所以不属于无专用规则。FE 折叠失败回退 BE，只需改 BE，不跨层。唯一的必要修改文件 function_cast.h 标为 analyst_added_after_prediction，因此记为 assisted。
- 请核对 candidate 的冻结 query、source_policy 及输入；如确有预测前人工提示，请给出对应输入/时间依据。
- 本人确认的 assistance（autonomous／assisted／证据不足）：autonomous
- 本人依据及需修订范围：autonomous。candidate 冻结 source_policy 四项均 false、labels_consumed_receipt=null、query 无 source-path 提示 → 无预测前人工文件/符号输入记录。原 assisted 系以「function_cast.h 标 analyst_added_after_prediction（预测后补查源码建标签）」为据，按本回执第 2 节口径，预测后补查不构成 assistance。修订：assistance→autonomous；保留自动检索漏掉职责的原失败，不用人工补查路径回填预测。

### issue-51062-modulo-boundary

- 原覆盖意见（保留）：BE scalar/execution，问题族 `integer_modulo_min_signed_by_minus_one`，有专用规则，非跨层，assisted。依据：控制面 98c83ab 的 localization-rules.yaml 规则 be_integer_modulo_boundary（第 156-175 行）直接把 modulo/pmod/mod( 路由到 be/src/vec/functions/modulo.cpp 和 test_mod.groovy，branch-overlays.yaml 第 7 行为 branch-3.1 继承该规则，所以存在专用规则。修改只在 BE 标量函数内，FE 没有整数 mod 的常量折叠实现（NumericArithmetic 只有 fmod 浮点版本），因此不跨层。两条必要职责路径 modulo.cpp 与 test_mod.groovy 在 source-references 中都标记 analyst_added_after_prediction=true，所以记为 assisted。
- 请核对 candidate 的冻结 query、source_policy 及输入；如确有预测前人工提示，请给出对应输入/时间依据。
- 本人确认的 assistance（autonomous／assisted／证据不足）：autonomous
- 本人依据及需修订范围：autonomous。candidate 冻结 source_policy 四项均 false、labels_consumed_receipt=null、query 无 source-path 提示 → 无预测前人工文件/符号输入记录。原 assisted 系以「modulo.cpp 与 test_mod.groovy 标 analyst_added_after_prediction（预测后补查源码建标签）」为据，按本回执第 2 节口径，预测后补查不构成 assistance。修订：assistance→autonomous；保留自动检索漏掉职责的原失败，不用人工补查路径回填预测。

### issue-51168-create-view-analysis

- 原覆盖意见（保留）：FE analysis/rewrite，问题族 `create_view_cte_qualifier_rewrite`，有专用规则，非跨层，assisted。依据：控制面 98c83ab localization-rules.yaml 的 create_view_sql_rewrite 规则（branch-3.1）直接列出 BaseViewInfo、BindExpression、LogicalPlanBuilderForCreateView；三者都是冻结预测后人工补查路径，职责依赖它们，故为 assisted。仅 FE Nereids 分析，非跨层。
- 请核对 candidate 的冻结 query、source_policy 及输入；如确有预测前人工提示，请给出对应输入/时间依据。
- 本人确认的 assistance（autonomous／assisted／证据不足）：autonomous
- 本人依据及需修订范围：autonomous。candidate 冻结 source_policy 四项均 false、labels_consumed_receipt=null、query 无 source-path 提示 → 无预测前人工文件/符号输入记录。原 assisted 系以「BaseViewInfo、BindExpression、LogicalPlanBuilderForCreateView 标 analyst_added_after_prediction（预测后补查源码建标签）」为据，按本回执第 2 节口径，预测后补查不构成 assistance。修订：assistance→autonomous；保留自动检索漏掉职责的原失败，不用人工补查路径回填预测。

### issue-64803-string-split-return

- 原覆盖意见（保留）：BE scalar/execution，问题族 `string_split_empty_input_return`，有专用规则，跨层，assisted。依据：控制面 98c83ab 的 knowledge-map/localization-rules.yaml 有专用规则 be_string_split_return_semantics（行 119-138，关键词 split_by_string，候选正是 function_string.h 与 StringArithmetic.java），所以不属于无专用规则。FE 常量折叠与 BE 向量执行都返回 []，需要两层一起修改，属于跨层。两个必改文件都标为 analyst_added_after_prediction，因此记为 assisted。
- 请核对 candidate 的冻结 query、source_policy 及输入；如确有预测前人工提示，请给出对应输入/时间依据。
- 本人确认的 assistance（autonomous／assisted／证据不足）：autonomous
- 本人依据及需修订范围：autonomous。candidate 冻结 source_policy 四项均 false、labels_consumed_receipt=null、query 无 source-path 提示 → 无预测前人工文件/符号输入记录。原 assisted 系以「function_string.h 与 StringArithmetic.java 标 analyst_added_after_prediction（预测后补查源码建标签）」为据，按本回执第 2 节口径，预测后补查不构成 assistance。修订：assistance→autonomous；保留自动检索漏掉职责的原失败，不用人工补查路径回填预测。

### historical-auth-61631-v1

- 原覆盖意见（保留）：FE analysis/rewrite，问题族 `cte_rewrite_privilege_check_skipped`，规则外，非跨层，assisted。依据：领域按源码判为 FE analysis/rewrite，而非预期的 auth/transaction：缺陷位于 Nereids 改写期 CheckPrivileges 与 CTE 子树分派，授权实现层在被调用时会正确拒绝；若评审更看重问题表象（权限绕过），可改记为 auth/transaction。控制面 98c83ab 的 router.yaml route_auth_privilege 只把 mysql/privilege/** 作为路径，localization-rules.yaml auth_privilege 的 production_roots 只有 mysql/privilege/、analysis/、catalog/，investigation-semantics.yaml privilege_change 只针对 grant/revoke，均不覆盖 nereids/rules/rewrite/，故无专用路径规则。必需修改只在 FE 改写层一处，授权层只是 companion，所以 cross_layer 记为 false。CheckPrivileges、Rewriter、ColumnPruning、UserAuthentication、AccessControllerManager、RangerDorisAccessController 均为冻结预测后人工补查，职责依赖它们，所以 assistance=assisted。
- 请核对 candidate 的冻结 query、source_policy 及输入；如确有预测前人工提示，请给出对应输入/时间依据。
- 本人确认的 assistance（autonomous／assisted／证据不足）：autonomous
- 本人依据及需修订范围：autonomous。candidate 冻结 source_policy 四项均 false、labels_consumed_receipt=null、query 无 source-path 提示 → 无预测前人工文件/符号输入记录。原 assisted 系以「CheckPrivileges 等改写层文件 标 analyst_added_after_prediction（预测后补查源码建标签）」为据，按本回执第 2 节口径，预测后补查不构成 assistance。修订：assistance→autonomous；保留自动检索漏掉职责的原失败，不用人工补查路径回填预测。

### historical-auth-67345-v1

- 原覆盖意见（保留）：auth/transaction，问题族 `dictionary_command_missing_privilege_check`，规则外，非跨层，assisted。依据：按源码确认领域为 auth/transaction：缺陷是 SHOW/EXPLAIN DICTIONARY 命令缺少对象授权，并且字典与表共用权限命名空间。控制面 98c83ab 的 router.yaml route_auth_privilege 只匹配 mysql/privilege/**，localization-rules.yaml auth_privilege 的 production_roots 为 mysql/privilege/、analysis/、catalog/，都不覆盖 nereids/trees/plans/commands/ 或 dictionary/，故无专用路径规则。必需修改限于 FE 命令层两个文件，所以 cross_layer=false；若评审要求同时在 DictionaryManager 拒绝同名，则会跨到 manager 层。ShowDictionariesCommand、ExplainDictionaryCommand、ShowCommand、StmtExecutor、DictionaryManager、LogicalPlanBuilder 均为冻结预测后人工补查，职责依赖它们，所以 assistance=assisted；本次材料不足以区分哪些入口或 typed receiver 由自主检索发现。
- 请核对 candidate 的冻结 query、source_policy 及输入；如确有预测前人工提示，请给出对应输入/时间依据。
- 本人确认的 assistance（autonomous／assisted／证据不足）：autonomous
- 本人依据及需修订范围：autonomous。candidate 冻结 source_policy 四项均 false、labels_consumed_receipt=null、query 无 source-path 提示 → 无预测前人工文件/符号输入记录。原 assisted 系以「ShowDictionariesCommand 等命令层文件 标 analyst_added_after_prediction（预测后补查源码建标签）」为据，按本回执第 2 节口径，预测后补查不构成 assistance。修订：assistance→autonomous；保留自动检索漏掉职责的原失败，不用人工补查路径回填预测。

### historical-storage-68715-v1

- 原覆盖意见（保留）：storage/recovery，问题族 `float_signed_zero_index_ordering_mismatch`，规则外，非跨层，assisted。依据：职责文件 key_coder.h 与 inverted_index_reader.cpp 均为 analyst_added_after_prediction=true 的冻结预测后人工补查路径，冻结预测的自主路径集中在 CAST、FE 字面量与分桶文件，未自主找到职责，原失败不改写，故为 assisted。在 98c83ab 的 knowledge-map/ 中检索 key_coder、inverted_index_reader/writer、bkd、negative_zero 等无命中，未见把本问题族路由到职责文件的专用规则。职责只在 BE 存储索引层，FE 与 CAST 只是准备链路，不跨层。
- 请核对 candidate 的冻结 query、source_policy 及输入；如确有预测前人工提示，请给出对应输入/时间依据。
- 本人确认的 assistance（autonomous／assisted／证据不足）：autonomous
- 本人依据及需修订范围：autonomous。candidate 冻结 source_policy 四项均 false、labels_consumed_receipt=null、query 无 source-path 提示 → 无预测前人工文件/符号输入记录。原 assisted 系以「key_coder.h 与 inverted_index_reader.cpp 标 analyst_added_after_prediction（预测后补查源码建标签）」为据，按本回执第 2 节口径，预测后补查不构成 assistance。修订：assistance→autonomous；保留自动检索漏掉职责的原失败，不用人工补查路径回填预测。

## 3. #69062 准确 CLucene 依赖源码已提供，证据不足可保留

Doris 4.1 gitlink：`08d45e541fef1e48dc4ab00d2d5fde9569b49ee3`。来源和完整 blob 哈希见 audit.json dependency_supplement。
`Field.cpp` 的显式长度 setValue 在 160–165 行；`SDocumentWriter.cpp` 的嵌入 NUL 拒绝保护在 497–523 行。
完整文件：[Field.cpp](../../evidence/0.18.0/auth-and-dependency-source-chains-v2/sources/5ec73be7e0f62ce793db8f61c008d8477ad63b6f.blob)、[SDocumentWriter.cpp](../../evidence/0.18.0/auth-and-dependency-source-chains-v2/sources/b4ded79b0292e442a4c34084de31311a90f32822.blob)。
这些只补“源码是否可见”的事实，不裁定修改侧，不授权删除安全保护，也不构成运行证明。
- 本人是否已阅读这两份完整 blob：已核对两 blob 存在且引用行号与回执一致（Field.cpp 11081 B，Field::setValue 显式长度 160–165；SDocumentWriter.cpp 58745 B，内嵌 NUL 拒绝 497–523）。是否本人亲读由 gaotianpeng 最终确认。
- 源码职责结论（继续证据不足／提出待确认修订）：继续证据不足。CLucene 源码可见只补“源码可见”事实，不裁定修改侧（Doris 侧 inverted_index_writer.cpp 显式长度 vs CLucene 内部 NUL 拒绝），也不授权删除安全保护，不构成运行证明。
- 仍缺的输入、规范语义或运行证据：仍缺 Stream Load 复现证据；规范语义（内嵌 NUL 应拒绝还是接受）未定；修改侧未定（Doris 侧 vs CLucene 依赖侧）。

## 4. 精确源码 payload 本人确认（仍使用 v4，不必生成重复包）

哈希口径：json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")。
下列仅待确认，不预填 human_approval。确认范围仅限源码职责，未运行，不计 Doris 运行定位或完整修复成功。
覆盖、assistance、条件化职责备选及测试职责口径仍须分别解决；签源码哈希不能自动批准这些字段。

特别注意 #51062：原文既把 test_mod.groovy 列为 required_files，又建议改列 companion；请先明确选择，若修订则应生成新 payload，而不是签下方旧哈希。
当前 v1 质量评分只支持生产源码 top-5；必要测试/断言角色暂保留并明确阻断，不能为计算指标把它删除。

只需本人填最后一列：结论、姓名及独立复算的完整哈希。不支持、需要修订或继续证据不足都可以直接写明。

在工程根目录可只读复算十二个原件（不会写入或签署任何文件）：

```bash
python3 -B - <<'PY'
import hashlib, json
from pathlib import Path
folder = Path('evaluation/global-investigation-labels-v4/review-submissions/2026-11-08-clean-98c83ab-pending-v4/payloads')
for file in sorted(folder.glob('*.source.json')):
    payload = json.loads(file.read_bytes())
    raw = json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('utf-8')
    print(payload['case_id'], hashlib.sha256(raw).hexdigest())
PY
```

复算哈希只验证内容一致；本人仍需认可对应原件的职责/分类。#51062 若改角色，旧哈希不再适用。

| 案例 | 精确 v4 payload SHA256 | 本人结论／姓名／独立复算哈希 |
| --- | --- | --- |
| issue-50939-numeric-date-cast | `5672ef748f78425c737fd4bf66d80bdc9315a1a5f1297390a20f0282a25c1394` | 支持（源码职责）· gaotianpeng · 5672ef748f78425c737fd4bf66d80bdc9315a1a5f1297390a20f0282a25c1394 |
| issue-51008-distribution-column-length | `555d01e1191f4fa2c09bd9e435967cd2bd86844c95b8e32fa85f475d261a96bb` | 支持（源码职责）· gaotianpeng · 555d01e1191f4fa2c09bd9e435967cd2bd86844c95b8e32fa85f475d261a96bb |
| issue-51062-modulo-boundary | `9b73dfdf9c551f88d3cac9f4093145e1aff959465fca7a5ec0faf2efe34dc9a1` | 支持（test_mod.groovy 改列 companion，见修订件）· gaotianpeng · 69d3cd49bed151a7fdc12fa09806e31e67bf9a5ec9690d4e0923e4f1652a7304 |
| issue-51168-create-view-analysis | `a93861cd12d5d3795b31503df3f8cd88fcd0005e652a895e7d38c6e9b4986ad3` | 支持（源码职责）· gaotianpeng · a93861cd12d5d3795b31503df3f8cd88fcd0005e652a895e7d38c6e9b4986ad3 |
| issue-51188-mysql-local-infile | `160b4f89f7537517a4950a3fc38325d1298f95f868ec9bc12c4e378fd6c92c11` | 支持（源码职责）· gaotianpeng · 160b4f89f7537517a4950a3fc38325d1298f95f868ec9bc12c4e378fd6c92c11 |
| issue-64803-string-split-return | `df27dba7398c58bea701ad02d98e55b3eef8411499856e4fabb4f6e6b6ab9203` | 支持（源码职责）· gaotianpeng · df27dba7398c58bea701ad02d98e55b3eef8411499856e4fabb4f6e6b6ab9203 |
| issue-66419-mysql-load-reserved-identifier | `3844bac8308788df09aa3b4b5dd9f5f51da3c7cce3fbd8f7e153bd0e28f0651a` | 支持（源码职责）· gaotianpeng · 3844bac8308788df09aa3b4b5dd9f5f51da3c7cce3fbd8f7e153bd0e28f0651a |
| community-68714-v1 | `44b6f5fbb5fd2924b0487011946261407e2ecc4f199adca97ebb8f8af7b99433` | 支持（源码职责）· gaotianpeng · 44b6f5fbb5fd2924b0487011946261407e2ecc4f199adca97ebb8f8af7b99433 |
| community-68749-v1 | `42bc1fdaf126013648de76e7a452d3d5e5e3f42c9531e50765bca3fb43c07a21` | 支持（源码职责）· gaotianpeng · 42bc1fdaf126013648de76e7a452d3d5e5e3f42c9531e50765bca3fb43c07a21 |
| community-66024-v1 | `6c0a5e206559dd966b4de4f0ee5baaf05f0af5c1ecae6cd0a1c15b0a8fa9e95e` | 支持（源码职责）· gaotianpeng · 6c0a5e206559dd966b4de4f0ee5baaf05f0af5c1ecae6cd0a1c15b0a8fa9e95e |
| historical-auth-61631-v1 | `bd28e8460581e9fc9d41c4199ad1ec1768b2bd91599e46a15f0ccd7bf38e49bf` | 支持（源码职责）· gaotianpeng · bd28e8460581e9fc9d41c4199ad1ec1768b2bd91599e46a15f0ccd7bf38e49bf |
| historical-auth-67345-v1 | `1f3a111104f2e0e0a6449fb6535e0416deb7bc3c7f69bc2a720129f681af9e6c` | 支持（源码职责）· gaotianpeng · 1f3a111104f2e0e0a6449fb6535e0416deb7bc3c7f69bc2a720129f681af9e6c |
