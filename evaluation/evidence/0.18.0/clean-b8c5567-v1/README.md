# b8c5567：17 例提交绑定调查对照

控制面为干净提交 `b8c55672d446dbe1eb01c442a641add26f63f828`。
在独立临时工作区重建准确 3.1/4.1 源码索引，使用原 15 输入和权限/事务扩展 2 输入。
源码和控制工作树在开始、预测后重消费及结束检查均未变化；未运行 Doris 服务或应用补丁。

| 分组 | 7e7b6d1 | b8c5567 |
| --- | --- | --- |
| 原 15 例 | 11 clues_found / 4 evidence_required | 13 clues_found / 2 evidence_required |
| 另列扩展 2 例 | 2 clues_found | 2 clues_found |

两项状态变化为 #51188 和 #66419，由 LOAD grammar 词法导航增加源码线索。
仍不足的 #51008、#51168 继续保留 evidence_required，不用人工根因提示追认成功。
这些状态不等于职责正确或修复成功；#69490 原基线不适用、#66024 首次路由缺段、
#55729 当前基线已有检查等既有适用性限制不变。

17 份报告通过 v2 schema；原始输入字节哈希、准确基线、query 和首轮预算上限均与旧报告一致。
所有调查报告 allowed_files、allowed_test_files、required_tests 均为空，文件 editable 均为 false。
comparison.json 明列展示路径增删，不把无关上下文或召回率写成通过；独立职责标签仍未齐全。

对 #51008、#51168、#51188、#66419 各选程序生成的第一条问题，没有人工路径追加。
显式准备、追加行动、读取片段，再由调用者提交 inconclusive；每例三次独立 CLI 进程检查
待读 → 待解释 → assessed_unreviewed，另一次重消费复核历史。没有自动判根因或授予编辑权限。
这是四例正常进程恢复衔接，不是新增的主动中断/性能改善验收；原中断证据仍单列保留。

第一次比较编排错误使用不存在的 features 字段，在所有预测与四例行动完成之后失败。
prediction-orchestrator-v1-failure.txt 和脚本原文保留。finalize-v2.py 只重消费这些既有报告，
按原始 contract 重新核对输入/基线/query/预算，再产生比较与汇总；没有重跑或覆盖预测。
inventory.json 逐文件绑定证据；summary.json 同时绑定原编排脚本与重消费器。

本次只证明提交绑定、输入/预算/权限约束及恢复链接，不构成 held-out、独立定位质量、
领域运行资格或发布通过。634 项干净控制面测试及门禁的日志另存 checks/，
旧九完整 repository replay 与三分支六项选择非回退另见 cross-branch-b8c5567-v1。
