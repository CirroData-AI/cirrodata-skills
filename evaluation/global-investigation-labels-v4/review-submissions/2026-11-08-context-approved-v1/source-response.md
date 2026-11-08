# 新增上下文精确 payload 回执（可编辑，待本人填写）

请只填写本文件，不修改封存的 pending-v1 包。
待确认内容：[五例 payload](2026-11-07-context-extension-pending-v1/pending-context-labels.json)。
整包 inventory 字节 SHA256：`99ddcf891da979a3ac8c7b699d82f324e14ebd92e8fce4dac1b4d13174146792`。

这是对已填写43项分类的精确规范化确认，不要求重复源码调查。
原职责文件、必要 companion 和既有覆盖批准保持不变。新增只读路径不作 companion，相关测试不作 required test。
单例哈希只计算每行 payload：UTF-8 `json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)`，不含 human_approval 或包装字段。
旧契约 unavailable、未运行 Doris、不是完整两臂定位成功等限制保持不变。

原回执明确未参与定位/规则；2026-11-07补充回复确认形成本次分类结论前未看预测排名。
请本人核对这些声明及精确 payload 后逐例确认；不认可可填写驳回、证据不足或修订。
尚未填写的行不会算作批准。


## issue-51008-distribution-column-length

- 待确认 payload SHA256：`4410308b67dba982611f93e4ee5644540616a239caa72da5d0206bd4ce9f2140`
- 本人姓名：gaotianpeng
- 本人独立重算的 payload SHA256：4410308b67dba982611f93e4ee5644540616a239caa72da5d0206bd4ce9f2140
- 结论（支持精确 payload／驳回／证据不足）：职责与 companion 未变；新增10项：只读1（Alter.java）、无关9；共14个 source_blobs。
- 参与及排名声明（确认或修订）：确认
- 限制／修订：

## issue-51188-mysql-local-infile

- 待确认 payload SHA256：`585d3dcb5384b21598f1f80cf8ca70a560b0c4ef4d6797a87392123868c574df`
- 本人姓名：gaotianpeng
- 本人独立重算的 payload SHA256：585d3dcb5384b21598f1f80cf8ca70a560b0c4ef4d6797a87392123868c574df
- 结论（支持精确 payload／驳回／证据不足）：职责与 companion 未变；新增9项均无关；共15个 source_blobs。
- 参与及排名声明（确认或修订）：确认
- 限制／修订：

## issue-66419-mysql-load-reserved-identifier

- 待确认 payload SHA256：`d5952d4522fb361343403cb39d2ef754d3c96bc10e0448d98eca864702182697`
- Agent核对（非本人确认）：重算 `d5952d4522fb361343403cb39d2ef754d3c96bc10e0448d98eca864702182697` 一致；职责与 companion 未变；新增9项均无关；共16个 source_blobs。
- 本人姓名：gaotianpeng
- 本人独立重算的 payload SHA256：d5952d4522fb361343403cb39d2ef754d3c96bc10e0448d98eca864702182697
- 结论（支持精确 payload／驳回／证据不足）：职责与 companion 未变；新增9项均无关；共16个 source_blobs。
- 参与及排名声明（确认或修订）：确认
- 限制／修订：

## community-68714-v1

- 待确认 payload SHA256：`d8ee6e3dc5a4f9e642d9f922febf28c2428c91b6f70dbb2fe1720559b1847e0b`
- 本人姓名：gaotianpeng
- 本人独立重算的 payload SHA256：d8ee6e3dc5a4f9e642d9f922febf28c2428c91b6f70dbb2fe1720559b1847e0b
- 结论（支持精确 payload／驳回／证据不足）：职责与 companion 未变；新增7项均无关；共30个 source_blobs。
- 参与及排名声明（确认或修订）：确认
- 限制／修订：

注：原表7项分类保持不变；叙述称6项distribution，实际表内为5项。LiteralExpr旧优化器回退未逐一排除的限制保留。

## community-68749-v1

- 待确认 payload SHA256：`6f1720608db4959d66ff9a7ca99ff78b9b3650a71d001f51544af4286eb5e5cd`
- 本人姓名：gaotianpeng
- 本人独立重算的 payload SHA256：6f1720608db4959d66ff9a7ca99ff78b9b3650a71d001f51544af4286eb5e5cd
- 结论（支持精确 payload／驳回／证据不足）：职责与 companion 未变；新增8项：相关1（jsonb groovy）、只读1（DistributionDesc）、无关6；共16个 source_blobs。
- 参与及排名声明（确认或修订）：确认
- 限制／修订：
