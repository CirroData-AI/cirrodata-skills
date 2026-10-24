# 两问题族 development 补充：68716 / 69490

状态：`clean_commit_recheck_completed_still_blocked`，2026-10-24。
这是一批开发评估资产，不是新版本发布、独立 held-out 或修复通过声明。
v1 控制面：干净 `113fd2bb328d5b15ca92be8211630aec6a3798ec`，产品 0.16.1。
Doris：隔离干净 `5dbec55b399c2c4323f565bb2c6745cacb574416` / 4.1.4.1。

## 冻结与首次结果

| 问题族 | 来源与适用性 | 首次结果 | 后续只读调查 |
| --- | --- | --- | --- |
| substring_index 自重叠分隔符、负计数、常量/列参数不一致 | [68716](https://github.com/apache/doris/issues/68716)，报告 4.1.4；本次准确基线未做运行复现 | `PLANNING_FAILED`：4.1 无匹配规则或 fallback | 找到 FE/BE 两份实现线索，均只读、未确认修改范围 |
| 相关 EXISTS/IN 子查询 LIMIT/OFFSET/ORDER BY 语义 | [69490](https://github.com/apache/doris/issues/69490)，报告 master；4.1 有相关源码，运行适用性仍未知 | `PLANNING_FAILED`：4.1 无匹配规则或 fallback | `evidence_required`，未找到文件；版本描述中的 `master (reported)` 被误作 callable |

**两个问题族、两次 4.1 尝试，零份完整 Manifest，零次运行验证。**
源码位置相同不是版本运行适用性证明；阻断不能统计成定位、required-tests 或修复成功。

两份输入在生成结果前经 `evaluation freeze-input` 冻结；随后通过公开 CLI 的 bootstrap、
证据导入、新绑定索引和 Patch Plan 执行。两条 bound planning failure 均经 `freeze-blocker`
占据不可覆盖的首次结果位置。之后显式 `mark-development`；最终 summary 为 2 development
cases / 2 families，`held_out_acceptance=not_evaluated`。

原问题已公开根因，操作者先前也已阅读，因此不声称模型盲测。producer 仅接收现象、复现 SQL、
预期结果及必要版本信息，不接收根因说明、源码路径、评论、历史 patch 或 evaluator 标签。
公共正文/评论/关联记录另作评估侧快照。未读取 PR 差异，未构造或执行 Candidate。

## 证据

[归档 manifest](../evaluation/evidence/development-2026-10-24-two-families-v1/manifest.json)
及同目录 `SHA256SUMS` 绑定 74 个成员，包括原输入、两组首份收据、开发标记、bound blocker、
公开来源快照、命令日志、后续只读调查、源码片段/哈希和审查建议。
原输入/首次结果哈希可直接在 manifest 的 `first_result_receipts` 核对。
大型索引 JSONL 不纳入归档；保留 summary 的 commit/tree、提取配置、三份内容哈希，
可在准确干净源码上通过公开 `repo-index` 入口重建。临时 checkout 不是持久证据的唯一来源。

#69490 原 SQL fence 未闭合。第一次操作者提取意外包含根因章节，输入隔离断言在 producer
执行前拒绝；修正为复现章节边界提取，保留旧脚本、已准备的 68716 输入和失败说明。
没有把此准备错误冒充产品首次预测，也没有覆盖两条随后正式冻结的首次阻断。

## 标签与测试仍需审查

[职责/测试建议](../evaluation/evidence/development-2026-10-24-two-families-v1/source-review/proposals.json)
是在首次结果后建立的 **proposed_not_human_approved**，不是人工确认的 ground truth。

- 68716：复核 FE `StringArithmetic.substringIndex` 与 BE `FunctionSubstringIndex`。尚不能
  决定应改 FE、BE 或二者，不能直接把两个文件全部加入可编辑范围。优先考虑在现有
  `test_substring_index_columns.groovy` 补充 literal/column/fold-disabled、自重叠与相邻反例；
  文件已有 golden 不代表已有缺陷断言或精确 required-tests 已确定。
- 69490：复核 `EliminateLimitUnderApply`，审查 `EliminateSortUnderApply` 的 companion 职责。
  `subquery_unnesting.groovy` 可作为最小 authoring 候选，须补 LIMIT 0、OFFSET、IN top-1 及
  合法 EXISTS/非相关/聚合过滤边界。是否还需规则级单测，取决于正式修复设计。

没有启动主或隔离 FE/BE，没有编译、补丁应用、Doris 提交、Executor 审批复用或新增运行资格。

## v1 暴露的通用改进方向

1. 分开 SQL 与版本/散文元数据，避免把 `master (...)` 当函数；增加无函数名的关系算子语义线索。
2. 对“语义族/分支映射缺失”给出更具体的诊断，不以两个 issue 各写一条固定文件路由。
3. 用源码职责和 SQL/golden 证据收敛最小范围/测试，仍经既有审查衔接与独立 Executor 门禁。
4. 修改后新建 v2，使用同一冻结输入，与本次 v1 对照；保留缺证据、歧义及相邻反例，执行
   3.1/4.0/4.1 和旧九案例非回退。不得将修正后结果回填本次首次结果或计为 held-out。

v1 批次只建立发现缺口的固定资产，未修改产品规则或 SQL 检索算法。后续 v2 增量单独记录如下，
不倒改原先的回放事实或既有 cohort/版本承诺。

## v1 工程验证（提交前历史记录）

新增 4 项归档/分类/输入隔离/标签状态守护，28 项注册与追加审查测试通过；全量 `make test`
通过 **536 项**，旧九案例定位非回退和发布状态门禁通过。
[独立验证收据](../evaluation/evidence/development-2026-10-24-validation-v1/manifest.json)保留测试日志
及旧 cohort 报告。这些工程检查在本批未提交开发树上执行，不倒签为干净提交的正式回放，
也不改变两条首次规划阻断。该阶段尚未提交、推送、升版或发布。

## 通用修正及 v2 开发对照

用户授权继续修正后，新增以下通用能力；不增加 issue 编号或生产文件路径专用路由：

- 调查器只从输入契约显式绑定、哈希验证的 `localization-input/v1` 读取 `description` 和
  `reproduction.sql`。保留原 SQL 换行，不把版本/actual/expected 散文当调用；未提供该结构时
  仍可调查冻结 query，按词法语句片段排除 SQL 外的前后描述。多个结构化输入、标签字段、
  历史 patch 标记、缺 SQL 或超过读取预算时拒绝，不自行拼接冲突材料。
- 路径无关的声明式 `subquery_limit` / `subquery_order` 组合要求同一语句中至少两个 SELECT
  及相应关系关键字；单层 LIMIT、IN 常量列表、注释/字符串不触发。源码检索要求组合 token
  同时出现，仍是有预算的文本线索，不是 SQL AST 或确认的语义职责。
- 已发现文件中的 SQL callable 通过大小写/下划线归一发现原生方法名，仅补充方法体证据。
- 规划诊断区分 `BRANCH_MAPPING_PENDING` 和 `BRANCH_SEMANTICS_UNMATCHED`，展示共享语义
  候选及准确基线；未增加任何分支映射，不继承其他分支的可编辑路径。

v2 使用新 workspace/run，**两份输入原始字节、原冻结 query 和准确 Doris 基线与 v1 相同**，
重用并复核同内容的绑定索引。v1 全部 74 成员及首次收据保持原哈希。v2 不登记成新的独立问题族，
不覆盖评估注册中的首份结果，也未将旧 Candidate/审批迁移。

| 案例 | v1 → v2 只读变化 | 仍未完成 |
| --- | --- | --- |
| 68716 | 保留两层实现线索；新增 FE `substringIndex` 方法体线索 | 修改哪一层未确认；测试断言/范围未审批；有文件超读取预算 |
| 69490 | 不再检索 `master`；3 次语义 probe、11 文件内找到 LIMIT/Sort-under-Apply 实现线索 | 仍有无关文件，41 候选和预算未覆盖项；不是精确最小范围 |

两例的规划错误由笼统 `PLANNING_FAILED` 细化为 **`BRANCH_MAPPING_PENDING`**，仍无完整
Context Pack/Manifest、allowed_files 或 required-tests，调查报告仍为 `evidence_required` 的范围审查。
因此只声明 **SQL 投影、线索发现和阻断诊断改进**，不声明定位、编辑范围、修复、运行或 held-out 通过。

[v2 对照与源文件哈希](../evaluation/evidence/development-2026-10-24-two-families-v2/comparison.json)
记录未提交开发树的真实状态、12 个产品/测试源文件哈希和前后不变性；不是干净提交正式证据。
本轮没有 Doris 编译、部署、启停、补丁或提交。正式提交绑定回放须先审查并提交产品改动，再另建 run。

归档后全量 **545 项测试**通过（含 9 项新增通用正反例和 4 项扩充的归档守护）；旧九案例、
四项受控索引、两族八项线索观察、定位债务、48 producer、五 Skill 及发布状态门禁通过。
[v2 工程验证收据](../evaluation/evidence/development-2026-10-24-v2-validation/manifest.json)明确标记
开发树未提交；不等于 Python 多版本 CI、真实定向回归或定位验收通过。该阶段尚未提交、推送或升版。

## 审查提交与干净控制面复核

通用修正、测试及原始 v1/v2 证据审查后提交为
`e82022d0a161a0eb28d89b61c0820973e6103158`，未推送、未升版。
审查核对 4 份完整清单、130 个成员及已测实现哈希；无 issue 专用路由或编辑权限扩张。

从该干净提交另建 `development-68716-41-v3`、`development-69490-41-v3`，通过公开控制面重建
绑定索引，再执行相同冻结输入、相同 query、准确 4.1 基线的规划与只读调查。控制面和目标
工作树前后不变，原 v1/v2、输入收据及首份阻断均保持原哈希且已 Git 纳管。

两例 v3 与 v2 的完整结构化调查载荷一致，**仅排除 run_id 和契约 input_sha256**；没有丢弃
文件、评分、预算、范围审查、SQL/golden、说明或问题特征字段来制造一致。归一化载荷哈希
保存在[正式复核报告](../evaluation/evidence/development-2026-10-24-clean-e82022d-v1/formal-report.json)。

干净提交的全量 **545 项测试**、旧九案例、四项受控索引、两族八项线索观察、定位债务、
48 producer、五 Skill 和发布状态门禁通过。完整日志、两组新 bound blocker、重建索引摘要与
哈希、输入及操作配方由[归档清单](../evaluation/evidence/development-2026-10-24-clean-e82022d-v1/manifest.json)
和同目录 `SHA256SUMS` 绑定。大型索引 JSONL 仍按准确源码和记录的配置重建，不随证据复制。

本次通过的是**提交绑定的调查与阻断非回退复核**：两例仍为 `BRANCH_MAPPING_PENDING`，
零完整 Manifest、零编辑许可、零运行或修复验收。分支映射、真实职责、最小测试断言及候选池
噪声仍待后续审查，不能把 clean replay 或测试通过解释为定位/held-out 通过。
未生成 Candidate、复用 Executor 审批或触碰 Doris 服务；未推送、升版、创建 tag 或 Release。
