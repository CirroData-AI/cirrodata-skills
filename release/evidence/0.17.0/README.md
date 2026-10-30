# 0.17.0 发布证据

状态：released，2026-10-30。`v0.17.0` 绑定 `2745a48610d5e9d015c7dd817ddb0b26aea3e095`。
本版准确候选双角色批准、最终干净门禁及六项 CI 完成，六个附件下载校验通过。
开发声明限定为 68716 严格 issue_verified + 69490 基线不适用阻断；不宣称两例修复、
独立 held-out、整分支资格或 Doris 提交交付。

`material-commit-recheck/` 保存验收材料干净提交的库存与严格消费复核。
`preparation-v1-blocked/` 保留陈旧 record-only 计数测试失败；
`preparation-v2-blocked/` 保留完整测试通过后因本目录必需骨架缺失而被包校验阻断的结果。
所有失败原字节保留，不把准备尝试写成 package 通过。

`SHA256SUMS` 是发布证据快照；后续收敛只追加新结果，历史报告不覆盖。
四场景完成后另以 `scenario-SHA256SUMS` 冻结核心收据及实际摘要，再绑定准确候选，
等待 pilot_operator / release_owner 的本版新批准。候选推送和 tag/Release 均需独立权限。

2026-10-30：`approvals.json` 记录用户对 3239a2f / 9816b33f… 的两位准确候选新批准。
`preapproval/` 保留干净 8542bf2 的审批前 package/readiness 和六项实际成功 CI；当时
readiness 仅因两位 pending 而 blocked。新批准不改核心场景清单，也不授权 Doris 操作。

`final/` 是最终准确发布提交的 CI、package/readiness、真实发布元数据与六附件下载核对，
由独立 `final/SHA256SUMS` 绑定；不覆盖准备阶段或核心场景库存。
tag 之后的发布文档收尾不改变已发布附件及其源提交。
