# CirroData Skills 0.16.0 阶段性全工程复盘

日期：2026-10-21。审查基线：`4a90184a0122d725b4aa52944c88982f67de0a4c`。
发布 tag：`v0.16.0@d27839c0547369c9dbcbc314eac76338aaa23a0f`。

## 结论

控制面、权限隔离、历史修复闭环、分支资格和证据归档已经形成可用基础；其成熟度高于
未知问题定位质量的独立证明。后续不宜继续以新增个别 issue 路由或等待新鲜 issue 作为主线。
应先修门禁与一致性，再建立能观察真实 Context Pack/Manifest 的评估，最后扩展需求开发。

本轮确认五项 P1 缺陷/门禁覆盖缺口与三项 P2 问题。没有执行 Candidate/Executor、Doris
编译、部署、启停或提交；没有改动工程源码、已发布附件、旧预测或 evaluator 标签。
反例只写在临时目录，不属于正式 release/held-out 资格证据。本复盘不是逐行穷举安全审计。

## 验证范围和结果

- 当前主分支 CI 成功：<https://github.com/CirroData-AI/cirrodata-skills/actions/runs/39528072818>。
- 本轮重新执行 515 项测试、5 个 Skill、48 个脚本版本、定位债务和发布后状态检查，全部通过。
- 重新执行九案例非回退、4 项受控索引、两问题族/8 主观察/2 反例的线索对照，全部通过。
- 只读检查发行记录、CLI/status、Manifest 排序/歧义、Context Pack/索引、审批/readiness、
  评估比较器、分支配置和职责/SQL 断言审查路径；使用临时夹具复现关键边界。
- 未重新进行真实数据库回归；历史 FE/BE 仍保留原 a636bf3 的同一测试 before/after 和运行绑定。
- 工作树保持干净。当前发布的两位 reviewer 不同，产品代码在获批候选与发布提交间未改变，
  tag/manifest/readiness 与六附件哈希均有已提交记录；没有证据表明本次发布错绑或需要撤回。

## 已确认问题

### F1 / P1：文件上限可隐藏定位歧义

`collect_prod_from_ranked` 在构造定位组、检查歧义之前执行 `prod[:max_items]`。
两份同分实现候选，用相同输入和测试：上限 6 时 `ambiguous/investigation_only`；
仅把上限改为 1，结果变为 `resolved/patch_manifest`，没有 force 或人工组选择。
缩小授权预算不能当作消除竞争证据的依据。此反例只证明 Manifest 构造行为，不声称已绕过
Executor，也没有对真实仓库应用补丁。

代码：[裁剪点](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/scripts/apply_patch_plan.py:1051)、
[后置歧义判断](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/scripts/apply_patch_plan.py:1414)。

修正：在完整合格候选池上判断竞争组，再限制获准组的文件数量；上下文预算/目录配额使
竞争证据未被完整检查时显式阻断，不得制造唯一解。保留人工组选择及独立 Executor token。

### F2 / P1：旧索引没有准确基线绑定

索引 summary 不记录源码 commit；恢复判断只核对 repo 路径与四文件存在。
Context Pack 不消费 summary 的基线信息，metadata 父项也未绑定 files/symbols 内容哈希。
受控 summary 声明错误分支和全零 commit，恢复仍认可，Context Pack 仍成功生成。
同一路径切换源码基线后，会有旧符号/路径影响新任务、漏掉新文件或竞争候选的风险。

代码：[索引摘要](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/scripts/build_repo_index.py:985)、
[恢复判断](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/cirrodata_skills/run_status.py:88)、
[Context Pack 读取](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/scripts/context_pack.py:1990)。

修正：绑定准确 commit/tree、索引内容哈希、提取配置/producer；消费与恢复均核验，漂移时
给出重建命令。旧索引不能静默升级为已绑定资格，正式回放必须可追溯。

### F3 / P1：发布审批没有机器强制的候选内容绑定

team-trial 检查角色/status/时间和证据哈希；readiness 检查当前 manifest 与当前 HEAD，
却不检查旧审批究竟批准哪个候选/产品内容。受控临时 Git 仓库中，代码在旧候选获批后变化，
同版本重建 manifest/archive，readiness 仍返回 ready。`automatic_release_authorized=false`
仍有效，因此不是自动发布漏洞；但机器未拒收陈旧人工批准，仍需人工额外检查才能兜底。

代码：[readiness](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/scripts/release_readiness.py:37)、
[trial 校验](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/scripts/validate_team_trial.py:117)。

修正：审批绑定候选与产品内容指纹；审批记录/发布状态文档的允许增量明列白名单，任何产品
代码、规则、Schema、Makefile 或执行契约变化必须重批。应同时测试允许的审批记录增量和
被拒绝的行为变化，不以“要求 HEAD 与被审批提交完全相等”制造自引用死循环。

### F4 / P1：额外角色可使双人不同校验失效

不同 reviewer 的检查仅在 approved_reviewers 数量恰好为 2 时执行。加入第三个已批准的
未知角色后，release_owner 与 pilot_operator 可以是同一 reviewer，且 trial 返回零错误。

代码：[校验条件](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/scripts/validate_team_trial.py:181)。

修正：拒绝未知及重复角色，单独比较两个必需角色；场景 ID 也应做唯一性和允许集合校验。
不能依赖总条数偶然触发安全约束。

### F5 / P1：cohort 比较没有守住最小测试等本版核心指标

当前比较器主要拦根因组召回和无关授权文件数量退化，不比较 required-tests exact 或
Executor 前不变率。把临时报告副本中的预测测试清空、exact 与不变率置 0，比较器仍通过。
这不是说真实执行器已修改工作树，而是说明这个门禁没有观察/拒收对应退化。

此外 CI 默认 prediction writer 是规则级模拟输出，不是实际 Context Pack/Manifest 链路；
它将 outcome 写成 not_executed、context bytes 写成 null、不变标志固定为 true。
因此不能靠这项九案例绿灯证明上下文裁剪和真实歧义逻辑没有退化。

代码：[比较器](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/scripts/compare_localization_reports.py:58)、
[规则级写入器](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/scripts/generate_localization_predictions.py:96)。

修正：补 required-tests、正确阻断、不变性及证据覆盖的正反门禁；区分 routing-only、repository
replay 和 runtime observation。缺失观测使用明确的 not_observed/coverage，不能混成运行失败率。

### F6 / P2：人类可读说明仍不稳定

0.16.0 已披露；集合迭代后拼接 exact identifier / semantic symbol 列表，跨进程可能产生不同
reason 字节。已观察冻结样本的结构化选择与分数不变，但复核噪声和父产物哈希漂移增加。

代码：[symbol reason](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/scripts/context_pack.py:1092)。
修正：输出规范排序，做多 hash-seed 的核心 payload 比较；生成时间等元数据独立处理。
不得重写旧冻结结果来制造历史一致。

### F7 / P2：新的审查阶段尚未纳入统一恢复摘要

status 不读取 localization-review 的 proposal/approved receipt；受控夹具中加入待人工审查
proposal，前后 status 完全相同，仍推荐 candidate-cycle。不是放宽编辑许可，但使用者需要
额外记住审查、重新生成 Manifest 和旧 token 失效的步骤，容易走回旧范围。

代码：[status 产物清单](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/cirrodata_skills/run_status.py:160)。
修正：统一显示“待审查/已批准未消费/已消费/已漂移”，下一命令使用现有控制面与权限门禁。
审查 token、Executor token 和 release 审批继续分开，不能因改善体验减少必要授权。

### F8 / P2：当前操作指南仍有开发态漂移，文档门禁覆盖不全

`v0.16.0-localization-review.md` 仍称历史 FE/BE 待验收、等待 Executor、当前不升版发布，
与正式 release acceptance 冲突。knowledge-map README 也保留 investigation 的开发态措辞。
发布后状态检查只核对部分文字与“某份 released 文档”，不能全面约束当前操作指南和 scope。
冻结原计划/历史过程中的旧状态应保留，不能简单全仓替换它们。

代码：[操作指南](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/docs/v0.16.0-localization-review.md:75)、
[状态检查](/Users/kingstar158/workspace/llm-agents/cirrodata-skills/scripts/validate_release_state.py:35)。

修正：区分 current operator docs 与 immutable historical evidence，建立当前文档清单和状态
来源，补正反漂移测试；不改旧计划、旧预测和历史日志。

## 能力边界：不是本轮新发现的实现 bug

1. 未知问题泛化未获独立证明。九案例是已知 development/regression；新鲜 held-out 仍没有
   合格新结果。1.0 根因召回/required-tests exact 只能说明该开发集回归，不代表通用成功率。
2. 重新执行的规则级报告：9 cases、根因召回 1.0、无关文件 0、required-tests exact 1.0；
   compile/regression observed 均 0，context bytes 覆盖 0。blocker accuracy 0.888889 与
   verification accuracy 0.111111 不是本版真实运行分类准确率。
3. 分支支持仍固定在准确基线和领域。4.0/4.1 各仅有 3 条主映射，观察运行资格不能外推至
   任意 4.x commit、Cloud、Linux 或完整存储恢复。扩分支应是每版横向验收，不是不断发
   一个笼统“支持 4.1”的新版本。
4. 只读调查仍是有界词法/方法局部和字面量 SQL/golden 绑定。动态 Groovy/SQL、自定义数据
   目录、跨文件语义与完整调用图没有全覆盖；缺证据阻断是正确行为，不能为提通过率取消。
5. 审查只收窄已有可用 Manifest；不能将缺映射或 blocked 调查直接变成编辑许可。这条安全
   边界合理，但未知 4.x 问题找到线索后仍需明确的人工映射流程，不是端到端自动修复。
6. knowledge-map 不是整体未使用。localization、semantics、branch overlay/capabilities 有
   真实消费者；其余若干文件明确属于参考治理资料。没有理由再整目录删除。
7. 需求→设计→开发验收尚未形成完整追溯契约；已有 spec-change 不等同于完整需求工程。
8. 大脚本/Makefile 和两套调查/授权证据消费增加维护成本，但不应为拆文件单独延期修补。

## 建议路线：先补丁，后评估与使用闭环，再需求开发

| 版本 | 冻结主目标 | 主要验收条件 |
| --- | --- | --- |
| 0.16.1 | 契约与一致性补丁 | 优先 F1–F4；补 F5 已有指标比较，修 F6/F8；全部受控反例改为正确拒收，增加相邻正例，现有九案例/4 项索引/两族线索与准确 FE/BE Manifest 回放不退化。不新增语义路由、不扩大编辑许可 |
| 0.17.0 | 真实定位评估闭环 | 让评估消费实际 Patch Plan→Context Pack→Manifest，分开静态与运行指标；固定 3.1/4.0/4.1 准确基线；新增建议 6–8 个历史/外部回归问题族覆盖 FE/BE/LOAD，先盘点再冻结。开发族不得重新变 held-out；新鲜未污染问题机会性单列 |
| 0.18.0 | 调查、审查与恢复一体化 | 处理 F7，统一问题输入、调查报告、映射差异提案、审查消费及恢复下一步；新范围/映射必须人工审查，不靠分数自动放权。2–3 次真实团队使用，包含一次中断与一次缺证据，记录手工补充、重复操作和耗时 |
| 0.19.0 | 需求与设计契约 | 需求条目→设计决策→影响范围→风险→验收测试贯通；检查未覆盖需求/无依据修改和设计变更，不立即承诺执行复杂内核功能 |
| 0.20.0 | 小需求真实交付 | 选择参数校验、局部 SQL 语义等两个小需求，在既有准确分支/环境中验证设计到测试交付；继续独立审批。存储格式、分布式协议和大规模优化器改造不在首批 |

这些是建议的新范围，不改写 0.16.0 原计划或声称旧规划中的需求设计已完成。兼容性作为
每个版本的测试维度持续维护，只有要提高泛化声明时才把独立 held-out 设为相应发布条件。

案例来源应固定分工：历史失败基线验证完整修复；已有 suite 验证分支语义与 runner；受控
反例验证阻断/漂移；团队小需求验证设计开发；新鲜 held-out 单独度量独立定位泛化。
不能因为社区没有新单子而停止门禁、恢复体验和需求契约建设。

## 0.16.1 前的临时操作约束

- 不通过调小 max-allowed-files 来“消除歧义”；人工核对完整候选组。
- 不同准确基线使用独立 workspace/index，主动重建，不依赖当前路径相等检查。
- 同版本产品代码变动后重新取得发布审批；人工核对候选 diff 和两个 reviewer，拒收额外角色。
- required tests、断言与 golden 仍独立人工复核；cohort 绿灯不能替代真实链路结果。

## 诊断证据

- `controlled-findings.json` / `probes.py`：审批候选漂移、额外角色、索引绑定反例。
- `additional-findings.json` / `additional_probes.py`：文件上限歧义、比较器覆盖和 status 反例。
- `engineering-checks.log`、`localization-current.json`、`non-regression.json`、`index-ranking.json`、
  `clue-impact.json`：本轮当前干净提交的工程与静态开发门禁。

本轮没有实现修复、提交或推送；后续应先冻结 0.16.1 范围再执行开发。
