# 2026-11-14 验证案例筛选与描述输入冻结

状态：`descriptions_frozen_execution_blocked`。完成候选筛选及描述输入冻结，**尚未完成可运行验证集冻结，不得开始产品修复**。

事先冻结规则见 `selection-rule.json`（SHA256 `529a636bb6ba8c1b1f7232ca19ead60d383d1aa4d90b6b5ccb788c77c4a70f5a`）。保持原日期窗口、资格条件和编号升序，没有为了凑数扩大范围。

## 结果

GitHub REST Search 返回 17 个 issue，`incomplete_results=false`，单页覆盖全部响应。逐例理由在 `selection.json`。按既定条件入选 3 例，目标 4 例，缺 1 例。未发现入选 issue 与受版本控制的 evaluation 案例引用重复；这不等于证明所有开发者此前均未见过相关答案。

| 案例 | 入选理由 | 基线状态 |
| --- | --- | --- |
| [#62746](https://github.com/apache/doris/issues/62746) | BIGINT 写入 DECIMAL 溢出，存储过程未返回预期错误 | 正文提交与 4.0.2-rc02 一致，commit/tree 已锁定 |
| [#62968](https://github.com/apache/doris/issues/62968) | BIGINT 隐式转 DOUBLE 导致重复关联 | 2.1.11-rc01 commit/tree 已归档，但报告构建对应关系未确认；缺完整表数据 |
| [#65741](https://github.com/apache/doris/issues/65741) | DATETIME 转换为客户端值时错误附加 UTC | 正文没有 Doris 版本，无法锁定源码 |

`inputs/` 保存逐字 UTF-8 正文（不补换行）及以标题和完整正文生成的 JSON 调查输入。`input-lock.json` 锁定每份输入 SHA256、来源、两条比较基线及未解决事项。尚未验证调查器装载/运行，不声称已可执行。

## 来源及隔离

检索请求：`https://api.github.com/search/issues`，参数 `q=repo:apache/doris is:issue is:closed closed:2026-10-31T16:00:00Z..2026-11-13T15:59:59Z`、`per_page=100`、`page=1`。原始响应保存在 `raw/search-page-001.json`。抓取日为 2026-11-14 UTC；服务端精确抓取时刻未单独留存，不能将本地冻结时刻当作服务端快照时间。

REST 返回抓取时的问题正文，不能证明是创建时未经编辑的正文；搜索是当前关闭状态，不是截止日历史事件重建。未获取评论、关联修复 PR、外链文档、独立标签。筛选时排除的 #62729/#62883 正文本身含根因/修复内容，已记录暴露，未纳入验证输入。

**`raw/` 仅供审计，禁止整体提供给调查器**：其中有被排除案例的修复信息。调查器只允许读取单例 `inputs/issue-N.json` 和后续核验的指定源码/索引。独立标签由 gaotianpeng 在开发 checkout 外制作；当前未接收标签，也未代替其做标签判断。

## 后续门禁

1. 保留 3 例及缺额事实；本批不得补挑、替换或改规则。若必须满足 4 例，需在修改产品前另行预注册新批次，并保留本批。
2. 补齐 #62968 构建对应证据、#65741 精确版本，核验适用性；按补充清单追加证据，不覆盖本次锁文件。
3. 冻结源码 checkout、索引及 parser 配置哈希、准确运行命令，并完成输入装载检查。本次仅预定调查预算，尚未冻结完整执行环境。
4. 在相同条件下保存 `0d6317b` 与 `4b13e25` 的预测，然后才进入既定的有限修复范围。不得读取独立标签后调参。

目前不运行预测、不改产品代码、不修改 thresholds-v1/v2、不升版本、不撤销“不发布”结论。

`SHA256SUMS` 覆盖此目录除清单自身外所有归档文件。可运行 `shasum -a 256 -c SHA256SUMS` 检查完整性。
