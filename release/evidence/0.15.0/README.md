# 0.15.0 候选发布证据

本版只声明评估治理与只读定位诊断。四个既有发布场景标识保持不变，场景说明明确本版验证方式：安装 smoke、冻结证据只读消费、受控环境门禁回归、既有闭环只读兼容复核。

`consumer-report.json` 来自干净 2d2b498 的 11 次导入/诊断，原始首次结果和源码工作树均未变。9 条规划阻断和 2 条范围歧义不是成功定位，也不是 11 个 held-out 案例。

`existing-closure-assessment.json` 只读重验 0.14.0 已关闭的 4.1 BE modulo run。它不表示 0.15.0 新执行了修复、编译、部署或回归，不授予更广分支资格。环境阻断仅声明受控测试覆盖。

scenario-01 在本版 wheel 的隔离 smoke 通过后才置 passed；预提交 smoke 与最终干净提交产物分开记录。最终 package、readiness 与 CI 须绑定候选提交。本版 approvals 初始均为 pending，旧版审批不沿用；2026-10-17 两位角色明确批准 0.15.0，记录见 approvals.json 及 team-trial plan。

五份评价标签仍未获人工批准，未用于本版精度验收。公开污染拒收报告见 docs/v0.15.0-held-out-screening-v1.md 和 v2.md；独立 held-out 保持 not_evaluated。

本目录是发布审计摘要，不作为 Candidate 输入。SHA256SUMS 绑定本目录全部文件（除该校验文件自身）。
