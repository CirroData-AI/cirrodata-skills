# v0.16.1 人工发布操作手册

本流程只准备发布，不授权自动打 tag、推送 Release 或提交社区 PR。

## 1. 合并并重建

从干净的 `main` 提交执行：

```bash
make release-package PYTHON=.venv/bin/python RELEASE_BUILD_PYTHON=python3
```

`release-package` 只构建并校验候选发布包，不依赖人工审批，也不要求预先存在派生的
team-trial report。这样可以先得到可试用产物，再完成审批；它本身不表示允许发布。

确认 `dist/release-manifest.json` 中：

```text
product_version = 0.16.1
source_dirty = false
source_commit = 当前 HEAD
```

## 2. 执行团队试用

本次计划核对 0.16.1 隔离安装、clean 1671c70 FE/BE Manifest 静态回放、受控环境/审批
阻断与既有 a636bf3 FE/BE 历史闭环的只读审计及持久证据。旧闭环不算本轮新修复；不声明通用定位精度、
独立 held-out、整分支或更广平台运行资格。Candidate 次数及人工权限语义保持不变。
本版双角色审批必须重新取得，不能复用历史版本审批。
0.16.1 控制面补丁要求审批与候选内容绑定：从干净提交生成的 `release-manifest.json` 中取
`approval_candidate`，原样记录到 trial plan 的 `candidate_binding`，再请求本版双角色审批。
每个批准条目的 `candidate_binding_sha256` 必须等于 manifest 的 `approval_candidate_sha256`；
不得为沿用的旧 `approved` 状态自动补填新摘要。
此处的 manifest 指首次冻结请求审批的候选 manifest。仅有允许的发布状态/审批增量时，
后续重建 manifest 的 source_commit 绑定新 HEAD，但 trial plan 保持原冻结 candidate_binding，
通过相同产品/场景指纹验证允许的后继提交；不要随每次文档重建自动移动批准对象或摘要。
pending 条目中的摘要只标识本次请求对象，不等于审批。发布前独立重算 `scenario-SHA256SUMS`
的 SHA-256，核对 trial plan 的 `evidence_archive.checksums_sha256` 及获批记录；readiness 会验清单
成员，但当前不会自动消费这个额外摘要字段。不能跳过操作者的独立摘要复核。
只允许追加审批记录、当前版本发布证据及明确列出的发布状态文档；源码、规则、Schema、
构建/执行契约或 trial 场景声明变化均须重新冻结候选并重批。旧无绑定审批仍可作历史审计，
不能进入新的 readiness。不要修改旧 release/evidence 来追认绑定。
本版修复已观察的说明列表排序，原 0.16.0 字节失败仍保留；不能将此项外推成所有元数据
字节确定或泛化改善。详见 `docs/v0.16.1-release-notes.md`。不要以新结果覆盖旧失败。
使用独立 `RELEASE_DIST_DIR=dist/0.16.1-candidate` 与新建的专用 `RELEASE_SMOKE_DIR`，
保留旧稳定包；smoke 会清理该专用目录，不得指向真实服务或用户 workspace。

```bash
make team-trial-gate
```

## 3. 生成发布就绪报告

```bash
make release-readiness
```

该命令会根据当前试用计划自动生成并归档 `dist/team-trial-report.json`；审批未完成时，
readiness 与派生报告都明确返回 `blocked`。只有报告为 `ready_for_human_release` 时才进入人工发布。报告始终包含
`automatic_release_authorized=false`。

## 4. 人工发布

发布负责人核对 wheel、archive、checksums、Changelog 和兼容矩阵后，人工创建建议 tag：

```text
v0.16.1
```

随后由具有仓库权限的人员按团队制度推送 tag、创建 Release 并上传 `dist/` 中的发布产物。
上述动作不属于 CirroData 自动化范围。

tag 和发布说明落地后执行 `make validate-release-state`。该门禁核对产品版本、README、
CLAUDE、双语脚本版本清单、released scope/acceptance 绑定以及 tag 提交关系。

## 5. 回滚

保留上一版 wheel、archive 和 checksums。试用或发布后发现阻断问题时，停止分发新版本，
恢复上一版 Skill 链接，并保留失败 readiness 与试用证据供复盘。
