# 0.18.0 独立复核统一入口：3e39b40

本包仅是待确认材料，不是批准记录。未收到新的本人确认；所有新增批准字段保持 null。

## 先做哪一项

请 gaotianpeng 或实际未参与相应定位/规则修改的审查者，先复核下列五例精确源码职责草案。
#66024 已有 kingstar158 的另一份正式单例批准，不需要重复批准旧草案。
待审五例沿用旧 payload，不重写旧结论；若内容不正确或必要 companion 缺失，应修改草案并重算哈希，不要为完成数量而签名。

| 案例 | 待审 payload SHA256 |
| --- | --- |
| issue-66419-mysql-load-reserved-identifier | `df06a65788e825f3de03df5b6c709ea075fc20c13c61ba0a5be4b1da47389e3c` |
| community-68714-v1 | `b5952742812d3d76fa5c2a0de4ac7f9d380d6d2f24c412eb881c0ede1debce80` |
| community-68749-v1 | `460126d3afb1f75d7e3c34be523c42bcacaf60c36827de6c232b1d4ae6aa98d5` |
| issue-51008-distribution-column-length | `361ae50549b607ea6f8f4f110b4dfad97c8f14d05e5ce6639ec79bcc31826197` |
| issue-51188-mysql-local-infile | `bbb96e1b9ab57c9dbb6c275f12d82b85bc9c9f11e4a3c7cfe02b7c673295d08b` |

正文在 [五例草案](pending-five-source-roles.json)；完整源码及 path/blob/SHA256 在
[源码索引](source-references.json)。不是源码摘录，也不展示预测排名。

## 怎样确认

逐例填写下方结论，或提交等价原文。不要只写“已审查”或笼统“批准”。
1. 本人姓名、是否参与该例定位、是否参与规则修改、形成结论前是否看过预测排名。
2. 支持精确 payload／驳回／证据不足／基线不适用；写清依据及限制。
3. 若支持，独立重算并填写完整 payload SHA256。必要 companion 是必须核对的证据，不是可编辑文件。
4. 源码职责支持不等于运行复现或完整两臂定位成功；缺失旧契约保持 unavailable，未运行验证保持未运行。

## 两臂评分还需要什么

[全部17例上下文与覆盖草案](paired-context-and-coverage-drafts.json)保留原始分母和逐例缺口。
审查者需分类两臂路径并确认领域、问题族、规则覆盖、跨层和自主/辅助；字段暂为 null。
五例旧 payload 的批准不自动覆盖新上下文或覆盖字段；若需扩展分类，另建精确 payload 重新确认。
覆盖字段填写完成后才能生成其规范化 payload 哈希并请本人确认，不能签一个尚为空的哈希。
参与者六例需另外的实际独立复核；改变审查者必须追加正式来源记录，不能只改姓名。
即使五例全部支持，也不自动达到至少12例、六领域各两例、三个规则外问题族和一个跨层问题。
旧契约 unavailable 的案例不能靠补签恢复完整两臂比较；需另有合格冻结资产，不能回填旧预测。

## 本人逐例回应（待填写）

### issue-66419-mysql-load-reserved-identifier

- 审查者：
- 参与此例定位：
- 参与规则修改：
- 形成结论前看过预测排名：
- 结论：
- 本人核对的精确 payload SHA256：
- 依据与限制：

### community-68714-v1

- 审查者：
- 参与此例定位：
- 参与规则修改：
- 形成结论前看过预测排名：
- 结论：
- 本人核对的精确 payload SHA256：
- 依据与限制：

### community-68749-v1

- 审查者：
- 参与此例定位：
- 参与规则修改：
- 形成结论前看过预测排名：
- 结论：
- 本人核对的精确 payload SHA256：
- 依据与限制：

### issue-51008-distribution-column-length

- 审查者：
- 参与此例定位：
- 参与规则修改：
- 形成结论前看过预测排名：
- 结论：
- 本人核对的精确 payload SHA256：
- 依据与限制：

### issue-51188-mysql-local-infile

- 审查者：
- 参与此例定位：
- 参与规则修改：
- 形成结论前看过预测排名：
- 结论：
- 本人核对的精确 payload SHA256：
- 依据与限制：

## 哈希复核

单例 payload 采用 sort_keys=True、separators=(",", ":") 的紧凑 JSON，UTF-8；
排除 human_approval。文件哈希是原始字节 SHA256，与规范化 payload 哈希不同。
整包 inventory 列每个文件的 size+SHA256；整包绑定摘要为 inventory.json 的原始字节 SHA256，
inventory 不含自身。填写本表前请保留副本；提交填写结果时原 inventory 漂移是预期的，原包仍应保留。
