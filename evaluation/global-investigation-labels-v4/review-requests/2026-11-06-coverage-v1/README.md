# 0.18.0 覆盖标签待确认材料

本包是分析草案，不是新的本人批准。五例源码职责已签署，不需要重复签同一源码payload。
此处只确认领域、问题族、适用专用路径规则、跨层与自主/辅助；不改变定位结果或原始输入。

| 案例 | 主领域建议 | 问题族 | 专用路径规则外 | 跨层 | 首轮方式 |
| --- | --- | --- | --- | --- | --- |
| community-66024-v1 | auth/transaction | http_metadata_privilege_filtering | True | False | autonomous |
| community-68714-v1 | FE analysis/rewrite | fractional_literal_boolean_underflow_parity | True | True | autonomous |
| community-68749-v1 | catalog/schema-change | hash_distribution_unsupported_type_validation | True | False | autonomous |
| issue-51008-distribution-column-length | catalog/schema-change | light_schema_change_distribution_key_validation | False | False | autonomous |
| issue-51188-mysql-local-infile | LOAD/protocol | local_infile_packet_reader_ownership | False | False | autonomous |
| issue-66419-mysql-load-reserved-identifier | LOAD/protocol | local_load_identifier_quoting_transport | False | False | autonomous |

完整值见coverage-draft.json；逐例完整payload SHA256及原始规则/输入绑定见binding.json和evidence.json。
规则外仅指准确分支上没有适用、匹配且拥有该职责文件的专用生产路径规则；并非完全无规则，也不是held-out。
autonomous仅指冻结首轮输入，无人工源码提示；之后的辅助职责审查/恢复不能混入该组。
#68714跨层是FE折叠与BE列执行的明确语义对照，不意味着双方均需修改。
#66024仅供kingstar158单例复核；旧契约unavailable不能靠此批准恢复为完整两臂案例。

## 本人如何回应

请gaotianpeng复核其中五例，kingstar158仅复核#66024。可支持、驳回或提出修订。
只需在包外的coverage-response.md填写本人结论；不重复复制源码哈希、不改human_approval。
整体支持时明确列出的草案文件哈希及所负责的案例，即可绑定其中完整覆盖payload；不默认其他审查者批准。
若修改任何字段或basis，须生成新草案与哈希后再本人确认；旧批准不静默迁移到新summary。

## 总体门槛

当前仍13独立回应/6源码标签/0已批准覆盖/0可评分，质量blocked/null。
即使六份草案全部获批，#66024仍不可评分；其余最多五例，分布为FE1、LOAD2、catalog2。
现有auth两例均无法作完整两臂成功比较，至少还需两例可比较的auth/transaction资产。
BE/storage等领域的职责、上下文及覆盖仍待补齐；不能用BE多例替代缺失领域。
至少12个合格案例、六领域各两例、三个规则外问题族、一个跨层问题及质量阈值均不变。
这里不计算未获批准的召回率或无关上下文比例，也不使用假设性批准伪造指标。
