# 显式 Java 成员导航：开发态对照

本包不是干净提交验收、独立标签、质量指标、Doris 运行或发布批准。
`latest/` 保存同输入 v4；`rejected-broad-member/` 保存泛词引入成员线索的 v3；
`history/` 保留 v2 摘要与初版构建源码。v2 全报告未重复收录。
两个完整 probe 各自 inventory 校验原始字节；外层 inventory 校验全部归档。
准确 3.1/4.1 索引只收录摘要、绑定与计数，不含大体积索引数据。
复核源码和报告不依赖临时目录存活；重新执行仍需准备准确源码并重建索引。

复核入口（仓库根）：

```sh
.venv/bin/python -B -m evaluation.operators.archive_v018_member_navigation consume --path evaluation/evidence/0.18.0/member-navigation-development-v1
```
