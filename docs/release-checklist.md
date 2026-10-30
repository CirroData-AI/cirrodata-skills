# v0.17.0 发布检查清单

状态：`released`，2026-10-30。
发布绑定：`v0.17.0@2745a48610d5e9d015c7dd817ddb0b26aea3e095`。

本页下方是可复用的操作模板，空复选框不是本版实际结果。
本版已完成结果与原始证据见[发布验收](v0.17.0-release-acceptance.md)。

## 自动门禁

- [ ] VERSION、case catalog、trial plan、wheel、CLI 与 release manifest 同为 0.17.0。
- [ ] 5 个 Skill、48 producer 双语清单、定位债务、Schema 和完整测试通过。
- [ ] 干净提交核对冻结证据/Git blob；旧预测、失败、审批原字节不变。
- [ ] 九案例与受影响 3.1/4.0/4.1 FE/BE Manifest 非回退通过；不将静态回放当作九例运行。
- [ ] 记录历史 Cloud blocker 8/9、诊断计数及跨分支许可排列差异，不声称满分或字节全等。
- [ ] 独立目录执行 release-package，四 profile 各五 Skill 安装、CLI/doctor、wheel/archive/checksums 通过。
- [ ] Python 3.10–3.14 CI 及显式 JDK 17 release-package 全部通过；不复用旧 CI。
- [ ] package 不依赖人工审批或事先存在的派生 trial report。

```bash
make release-package
```

## 场景与人工门禁

- [ ] 审查 CHANGELOG、README、兼容矩阵、案例目录及 0.17.0 原计划核销。
- [ ] 仅声明 68716 严格 issue_verified + 69490 基线不适用阻断；不声称两例修复或 held-out。
- [ ] 不宣称完整 Maven 重建、Doris 交付、整分支或新 Linux/Cloud 数据库运行资格。
- [ ] 四场景如实记录 validation_kind、operator、时间及持久收据，不冒充多人试用。
- [ ] 核心场景清单及其实际摘要冻结，独立核对 trial plan 的 checksums_sha256。
- [ ] 从干净候选 manifest 原样记录 candidate_binding 及摘要；旧 approved 状态不转移。
- [ ] pilot_operator/kingstar158 与 release_owner/jijiawei 明确批准同一新候选。
- [ ] 产品/场景/核心证据改变则重新冻结和审批；不把 pending 摘要当作批准。
- [ ] 最终干净提交 readiness=ready_for_human_release 且 automatic_release_authorized=false。
- [ ] 派生 team-trial report 与当前计划一致，原 blocked/readiness 记录保留。

```bash
make release-readiness
```

## 发布与回滚

- [ ] 单独取得推送候选权限，再检查准确提交的真实 CI。
- [ ] 明确发布授权和双角色审批齐全，最终干净门禁通过后才创建 v0.17.0 tag/Release。
- [ ] 重新下载附件，核对精确 tag 提交和所有 SHA-256。
- [ ] 追加真实发布绑定，README/VERSIONS/CLAUDE/验收状态及 validate-release-state 无漂移。
- [ ] 保留 0.16.1 发布产物供回滚；失败、旧批准和先前版本资料不覆盖。

不自动提交、推送或创建上游 PR；不因本页清单而操作 Doris 主服务。
