# 干净 758b02e 提交的正式源码回放

控制面：`758b02e8b77eb5ce85a75cd193e1212326a3e6c6`，从独立干净 checkout 执行。
本目录是提交绑定的 source-only 工程证据，不是独立质量指标、运行资格或新 held-out。
不覆盖后续未提交的结构化消费器和同目录问题区分修正。

## 已完成

- 17 个原字节冻结输入均产出 v2 调查报告，输入、query、准确 baseline 与首轮预算上限与 b8c5567 相同。
  原 15 例仍为 13 clues_found / 2 evidence_required；扩展两例单列为 clues_found。
- 四例生成问题经过新进程的计划、片段读取和 inconclusive 解释，消费本版源报告绑定反馈。
  原问题不再被默认推荐，没有形成根因、required-tests 或编辑许可。
- 两次真实源码恢复通过，其中 4.1 主动 SIGSTOP/SIGKILL；已死亡自有子进程的空残留锁由操作人留痕保存。
  相同请求再次恢复新增 Git blob 读取为 0，原失败成本与初始报告不覆盖；这是 assisted 恢复，不是自主定位。
- 九案例完整 repository replay、严格 patch-ready 消费及非回退比较通过。
- 准确 3.1/4.0/4.1 上 FE/BE 六项源码选择、诊断、companion 与预算对照一致。

## 原失败保留与续接

17 份报告和四次行动均完成后，调查脚本在写 summary 时因循环变量 source 覆盖输入目录而失败。
原日志、原脚本保留；finalize-v2 只重读原报告/合同并修正汇总，不重新预测。

跨分支首次编排在九案例及 3.1 完成后，发现原临时 4.0 路径不再是 Git checkout。
原失败保留；从现有本地对象另建准确 `bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36` 的隔离源码，
续接只执行 4.0/4.1，九案例及 3.1 的已完成文件按哈希原字节复用，不覆盖或重新生成。
没有修改用户的 Doris 仓库，也没有编译、部署、启停服务或执行 SQL。

## 归档范围

investigation/ 保存报告、合同、比较及四次行动的完整工作区；recovery/ 保存两次恢复与原始账本/缓存；
non-regression/ 保存九案例报告与六项对照；nine-case-workspace/ 保存输入、预测和各 run 的原始材料。
orchestration/ 保留失败与续接日志/脚本。外层 inventory 绑定全部归档文件。
省略可从准确源码重建的完整 repo-index 缓存与整份控制/source checkout。
原始绝对路径、父哈希和源码绑定不改写，移动后的归档不是可直接 advance/resume 的活工作区。
离线核对文件哈希不能替代在原工作区执行完整谱系校验；正式运行时的严格消费日志另行保留。

独立标签未被调查程序消费，召回率、无关上下文比例及六领域质量资格没有因此通过。
VERSION 未变，未授予编辑、Executor、Doris 提交或发布权限。
