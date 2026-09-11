# v0.8.0 人工发布操作手册

本流程只准备发布，不授权自动打 tag、推送 Release 或提交社区 PR。

## 1. 合并并重建

从干净的 `main` 提交执行：

```bash
make release-package PYTHON=.venv/bin/python RELEASE_BUILD_PYTHON=python3
```

确认 `dist/release-manifest.json` 中：

```text
product_version = 0.8.0
source_dirty = false
source_commit = 当前 HEAD
```

## 2. 执行团队试用

本次计划绑定 0.8.0 声明式定位规则、分类 Context Pack/Manifest 范围、required-tests
契约、分支阻断和定位债务门禁证据。Candidate 次数、Executor、提交和发布权限语义保持不变，
也不新增 held-out 泛化声明。

```bash
make team-trial-gate
```

## 3. 生成发布就绪报告

```bash
make release-readiness
```

只有报告为 `ready_for_human_release` 时才进入人工发布。报告始终包含
`automatic_release_authorized=false`。

## 4. 人工发布

发布负责人核对 wheel、archive、checksums、Changelog 和兼容矩阵后，人工创建建议 tag：

```text
v0.8.0
```

随后由具有仓库权限的人员按团队制度推送 tag、创建 Release 并上传 `dist/` 中的发布产物。
上述动作不属于 CirroData 自动化范围。

## 5. 回滚

保留上一版 wheel、archive 和 checksums。试用或发布后发现阻断问题时，停止分发新版本，
恢复上一版 Skill 链接，并保留失败 readiness 与试用证据供复盘。
