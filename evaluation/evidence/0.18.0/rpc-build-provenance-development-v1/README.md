# RPC 实现与构建来源：开发态检查

本包不是干净提交验收、独立质量、实际 CMake 配置、测试覆盖、Doris 运行或发布批准。
`before-query-continuation/` 保留首轮，`latest/` 保留后续精确锚点继续查询后的同输入结果。
每轮十七例、两次真实源码片段跟进，空权限；本轮与 clean-570fb18 的路径变化单独记录，不自动判为改善。
RPC 示例为显式 generic-service / override / 方法正文的词法签名链，不是运行时派发。
构建示例保留变量定义、glob 候选、条件与排除，不表示当前平台实际编译或测试这些文件。
完整导航示例 Git blob 独立保存；不向预测注入职责标签、旧补丁或人工路径提示。
`logs/` 保留开发过程模块放置及 schema 未同步的失败、修正后检查；没有删除旧报告。

便携复核（只读归档，不跟随报告中的本机临时路径）：

```sh
.venv/bin/python -B -m evaluation.operators.archive_v018_rpc_build_provenance consume --path evaluation/evidence/0.18.0/rpc-build-provenance-development-v1
```
