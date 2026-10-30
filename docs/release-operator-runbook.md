# v0.17.0 人工发布操作手册

状态：`released`，2026-10-30。
发布绑定：`v0.17.0@2745a48610d5e9d015c7dd817ddb0b26aea3e095`。

下方流程是可复用的门禁说明，不自动授权推送、tag/Release 或 Doris 提交。
本版 0.17.0 已经独立批准并完成发布；实际结果见[本版发布验收](v0.17.0-release-acceptance.md)。

## 1. 从干净候选构建

```bash
make release-package PYTHON=.venv/bin/python RELEASE_BUILD_PYTHON=python3
```

`release-package` 只构建和校验候选，不依赖人工审批或预先存在的派生 trial report。
确认 manifest 的 product_version=0.17.0、source_dirty=false、source_commit 为本次 HEAD。
使用独立 RELEASE_DIST_DIR 和新建专用 RELEASE_SMOKE_DIR；smoke 会清理其专用目录，
不得指向真实服务、用户 workspace 或旧稳定包。JDK 必须为 17，不放宽 doctor。

## 2. 冻结有界场景与声明

四场景如实标注 validation_kind：新候选隔离安装、提交绑定的静态范围回放、受控
环境/审批阻断、当前 development 68716 严格验证和 69490 适用性阻断审计。
后两者不是多人试用、Cloud 故障注入或 Doris 本地提交交付。
本版只声明 68716 issue_verified + 69490 基线不适用阻断；不得声称两例修复或 held-out。
保留历史九案例 blocker 8/9、索引计数及跨分支许可排列差异。

```bash
make team-trial-gate
```

场景收据、核心清单及其实际 SHA-256 均须冻结。readiness 核验清单成员，
但操作者仍须独立核对 trial plan 的 checksums_sha256，不能把声明字段当成自动校验。

## 3. 绑定候选、CI 与新审批

从全部核心场景已纳管的干净 package manifest 取 approval_candidate，原样写入
trial plan 的 candidate_binding。每位角色明确批准的摘要必须等于
approval_candidate_sha256；pending 条目中的摘要只标识请求对象，不等于批准。
不得为旧 approved 自动补新摘要。推送候选需单独授权，并等待五个 Python 版本及
release-package CI 通过，不能用本地单版本替代。

```bash
make release-readiness
```

该命令重建包和派生 team-trial report；审批前须 blocked。仅有候选绑定、全部场景和
两位新批准有效时才可 ready_for_human_release，且 automatic_release_authorized=false。
后续仅允许明确列出的发布状态/审批增量；产品、场景或核心证据变化须重新冻结并重批。

## 4. 最终发布及回滚

从最终干净提交重新核对包、CI、readiness、候选指纹、Changelog 与兼容矩阵。
在明确发布授权和双角色审批齐全后，才创建精确绑定提交的 v0.17.0 tag 和 Release。
重新下载附件核对哈希，追加真实 tag/提交绑定，再执行 make validate-release-state。
保留上一稳定版 0.16.1 的 wheel/archive/checksums 供回滚；失败报告和旧批准不覆盖。
