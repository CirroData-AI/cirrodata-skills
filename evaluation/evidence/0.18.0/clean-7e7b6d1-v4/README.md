# 干净提交调查对照 v4

控制提交 `7e7b6d1dda27a39adc2dc17a0e927043a963f69e`。原 15 份输入及两份独立扩展输入均保持冻结字节。
准确 3.1/4.1 源码 checkout 与控制面在回放前后保持干净；索引按新 producer 重建。
17 份报告 schema 通过，编辑/测试允许列表均为空，未执行 Doris 服务或 Candidate。

原 15 例：11 clues_found / 4 evidence_required；扩展两例：2 clues_found。
#60213 的显式 reserve_replica 常量现可导航到 RestoreStmt 声明；这证明导航线索增加，
不证明 RestoreJob 的实现职责或原缺陷仍存在。#51008/#51168 的大文件锚点形成显式片段请求，
原单轮预算不变。#51188/#66419 的通用 LOAD/protocol 调查仍有缺口。

比较见 comparison.json。原始预测、v1/v2/v3 及程序失败均保留。
所有正确性指标仍待独立标签。扩展 #66024 的路由错误与 #55729 已有错误处理的限制继续有效。
本轮不能支持 held-out、修复通过或发布就绪声明。
