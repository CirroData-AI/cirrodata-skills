# S2：延期测试、片段读取与 helper 断点

候选 `c535f2e8b371163d219535857988987552df0656`，新里程碑行为候选2/3。读取、缓存及恢复链已验证；#64803 的 helper 声明与断言语义尚未确认。保持不发布，S3尚未启动。

实现复用现有调查入口，没有另造大文件读取器：

- 首轮已发现、因预算延期的匹配 Groovy 测试，可在原8次共享树元数据查询额度内生成显式问题，不计作已读文件。
- `fragment-request/v3` 绑定准确blob和文本词/出现次数。在既有 `inspect_next` 中完整计费、验证Git对象后定位，再返回最多16KiB的准确字节范围和摘录哈希。注释排除、SQL字符串允许；它不是代码声明或覆盖证明。
- 已完成、请求哈希相符的片段可生成同文件helper续查，并由既有行动/反馈/helper审查消费。缓存、失败成本、父哈希、漂移拒绝及权限均沿用原契约。

CLI仍使用 `replay investigation-proposal` 选择问题、`investigation-action` 记行动、`inspect-fragments` 读取、`investigation-status` 查询反馈。实现中的 `prepare_proposal` 是准备请求的API，不是新增CLI命令。调查报告须作为当前run输入根内的明确哈希文件提供；所有选择仍是显式调用者选择，不自动执行。

## 固定开发集

20例首轮展示文件、顺序和物理读取字节全部与S1相同，预算未变。原九例完整职责命中6/9，S1六例均保留；对比0d6317b为0/9、4b13e25为5/9。全部11例可评分开发案例为6/11，不能用九例分母替代总体质量验收。

已知无关43、未分类3、上下文96，准确比例仍为空；保守上界46/96=0.4792，低于旧47/95。原九例首轮累计源码读取2327196字节，与S1相同。#64803 首轮仍未完整命中；后续片段不追改首轮top-5。

## #64803 同条件工具对照

协议在改代码前固定。同一准确3.1源码、输入、索引、确定性本地脚本，两臂均另建run并计入首轮读取。没有模型、隐藏标签或人工补路径。规则固定为最多3个按路径排序的生成测试问题、最多2个生成helper问题、1次重复缓存检查，共最多6次片段尝试。所有显式选择计assisted，只验证工具可达性，不代表Agent调查效果或迁移质量。

| 成本/结果 | S1 | S2 |
| --- | --- | --- |
| 此对照run的首轮Git读取 | 241392字节 | 241392字节 |
| 可选延期测试问题 | 0 | 3 |
| 后续片段尝试 | 0 | 5（3测试、1helper、1重复） |
| 后续完整blob Git读取 | 0 | 342047字节 |
| 后续完整缓存读取 | 0 | 227750字节 |
| 返回摘录 | 0 | 81920字节 |
| 未形成成功报告的Git读取 | 0 | 0 |
| 失败尝试 | 0 | 0 |
| 新进程只读恢复/反馈一致 | 通过 | 通过 |

S2读到必要套件 `fold_constant_string_arithmatic.groovy` 的134535字节完整blob，返回offset=52815的16384字节摘录，含匹配的 `split_by_string` SQL和8条 `testFoldConst` 调用线索。后续helper请求新增Git读取0、缓存读取134535字节。5份片段报告和8份行动记录完整保留，无待执行行动；重复请求新增Git读取为0，缓存I/O如实计费。

真实helper请求定位到同文件首次调用（line=24），未读到声明，故反馈为 `local_declaration_missing_or_ambiguous`、参数映射 unresolved，receiver/断言语义未验证，golden/required-test权限均为false。没有把同名调用当作helper定义，也没有用合成测试通过替代真实断言覆盖。跨文件声明定位仍是后续调查缺口，本批没有追加路径猜测或另开解析分支。

另有一个可追溯性限制：helper审查中的 `question_id` 按当前反馈父状态重建，不能当作历史已选问题ID。历史选择保存在 `attempts` 和 `proposal.json`，实际读取应以行动序号、准确请求哈希、片段报告哈希复核。后续S3整理事实输出时应区分这两种ID；本批不在看过结果后再改行为。

## 工程证据与边界

相关27项读取/helper测试、48项旧行动链/反馈/提案测试通过；冻结候选全量1092项单元测试通过，耗时327.049秒。工程门禁通过，无仓库检查仅有预期 `REPO_DIR_NOT_PROVIDED` 提示。历史输入、S1封存及原质量结果哈希重验通过；没有启动Doris、筛新案例、读取#62746私有答案、改变VERSION或阈值。

入口：

- [冻结协议](protocol.json)、[准确候选及23文件快照哈希](candidate.json)、[相对S1的变更](fragment-chain.patch)。
- [固定20例评分](comparison.json)、[与S1首轮逐例对照](s1-first-pass-comparison.json)、[阶段结果与剩余缺口](decision.json)。
- [相同脚本两臂对照](followup-comparison.json)、[固定执行器](followup_operator.py)、[S2完整原始链](followup-s2-fragments/summary.json)、[新进程恢复](followup-s2-fragments/fresh-process-resume.json)。两臂目录均保留原输入、请求、报告、行动、缓存与读取账本。
- [20例冻结清单](replay/summary.json)、[原始预测清单](replay/inventory.json)、[单元测试日志](tests.log)、[门禁日志](gates.log)、[历史完整性](integrity.json)。对应 `*-execution.json` 保留准确命令、退出状态和耗时。

这些结果只核销S2读取与恢复的工程条件。正式质量、helper断言语义、独立迁移与发布验收均未因此通过。
