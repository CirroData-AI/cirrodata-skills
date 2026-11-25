# R1 第二且最后一个候选：未通过进展条件

准确提交：8ec7f58036e06c59578f92c93ee3fa1f7809e6b9；tree：aeb4bd62f99e38924158b7760c7178d8804b1222。基于 d5cadfc0，继承候选一角色修正及跨度采样，再复用现有关系元数据提前过滤已知限定类型不匹配的目标。原输入、预算、算分条件和确定性操作者不变；#62746 不在本轮重放或调参范围内。

query_relations 仅在已有索引绑定验证成功后，提供 source_complete 的 Java 限定类型路径。已知目标与路径不匹配时跳过该元数据候选的正文读取；缺失或不完整元数据仍按原逻辑读取并验证。body_read=false 只描述这次元数据拒绝动作，不能解释为该路径绝不会通过其他独立线索被读取，也不代表语义反证或职责确认。索引提取器未改变，复用候选一的六份准确绑定索引，证明见 index-reuse-proof.json。

1106 项测试与工程门禁通过，固定 20 例全部保留。原九例仍 6/9，已有六例保留，新增完整命中 0；已知无关 43、未分类 4、上下文 96，上界 47/96 高于起点 46/96。精确无关比例未知。工程检查通过，进展验收未通过；不发布。

读取流水证明已消除已知错误限定类型目标的正文读取，但 BindExpression 入队时只剩 59763 字节，正文需 62095，差 2332。正确但排在前面的辅助分支继续消耗预算；整文件调度仍未解决。见 remaining-diagnosis.json、trace.json、final-trace.json 和 comparison.json。两份诊断均是已见开发案例的额外执行，成本单列。

两候选上限已用完；不进入 R2，不追加第三候选。活动产品已恢复起点，恢复前核验全部 12 个自有路径与冻结归档的 SHA-256；没有接受未验证的子集。恢复记录见 active-base-restoration.json。

source/ 和 implementation.patch 保留实现与测试；checks/ 保留完整验证及 20 例预测；frozen-candidate.bundle 包含 d5cadfc0 以上的准确提交，可在已有该基线的隔离仓库用 git fetch <bundle路径> HEAD 后检出 FETCH_HEAD 复核。bundle 已通过 git bundle verify；candidate.json/protocol.json 保留冻结绑定，SHA256SUMS 覆盖本目录。旧候选和原始独立结果不改写。
