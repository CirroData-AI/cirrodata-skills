# v0.16.1 发布检查清单

本页是操作模板；0.16.1 当前收敛进度见[发布验收](v0.16.1-release-acceptance.md)，尚未发布。

## 自动门禁

- [ ] `VERSION`、wheel metadata、CLI `--version` 和 release manifest 版本一致。
- [ ] 5 个发布 Skill 通过产品结构校验。
- [ ] `localization-rules/v2` schema、真实 Doris checkout 路径校验和定位债务门禁通过。
- [ ] 项目配置、issue draft v2/v1 兼容、分类化缺失项检查、脱敏诊断、任务列表和阶段感知恢复测试通过。
- [ ] 全量单元测试通过。
- [ ] wheel 不包含虚拟环境、运行产物、测试或缓存。
- [ ] wheel 在隔离目录安装后可发现控制面，以 Codex、Hermes、Claude Code 和 generic 四种 profile 安装 Skill，并运行无仓库校验。
- [ ] 用户级 wheel 的 `site.getuserbase()/share/cirrodata-skills` 布局可由 CLI 自动发现，无需 `CIRRODATA_SKILLS_ROOT`。
- [ ] 正式 wheel 的四种 profile 均通过安装 smoke，既有 `doctor` / 只读 `status` 恢复契约不回退。
- [ ] Hermes Skill 副本声明 `terminal/file/skills` toolset 前置条件；隔离 bootstrap 拒绝 dirty repo、跨 run evidence 和隐式 run 复用。
- [ ] `release-manifest.json` 中的文件名、大小和 SHA-256 与 wheel 一致。
- [ ] Python 3.10、3.11、3.12、3.13、3.14 CI 矩阵全部通过，release-package 在 Python 3.14 构建。
- [ ] release archive 成员固定，`release-checksums.txt` 与 wheel、manifest、archive 一致。
- [ ] `release-package` 可在尚未审批、尚无派生 team-trial report 时一次生成完整候选包。

统一执行：

```bash
make release-check
```

## 人工门禁

- [ ] 阅读 `CHANGELOG.md`、兼容矩阵、已知限制和案例目录。
- [ ] 正式发布前从干净提交重建，确认 release manifest 的 `source_dirty=false`。
- [ ] 确认本次没有扩大自动 commit、push 或 upstream 权限。
- [ ] 确认兼容入口仍为 explicit-only，且修复契约语义未变化。
- [ ] 由发布负责人核对建议 tag `v0.16.1` 与 `VERSION=0.16.1` 的映射，审批前不创建。
- [ ] 保存 wheel 和 `release-manifest.json`，确认存在可回滚的上一版本产物。
- [ ] F1–F6/F8 冻结补丁逐项核销，clean 1671c70 FE/BE Manifest 及原 a636bf3 历史闭环分别保留绑定；F7/完整评估器仍延期，不冒称本轮新运行。
- [ ] 核对解释列表跨 seed 修复正反例，保留旧失败，不声称所有元数据字节确定或真实宽查询普遍降噪。
- [ ] 确认发布声明不声称多人易用性、新的 held-out、整分支或未观察平台资格。
- [ ] 四项 0.16.1 场景均有精确 validation_kind、operator 和仓库内 evidence，并取得本版本双角色审批。
- [ ] trial plan 的 candidate_binding、逐角色 candidate_binding_sha256 与获批候选一致；冻结场景证据摘要不变。
- [ ] 独立重算 scenario-SHA256SUMS 的实际摘要，与 trial plan checksums_sha256 和获批记录比较；不把声明字段冒充 readiness 自动校验。
- [ ] 若声明 Hermes runtime validated，至少完成一个独立 worktree 的真实 issue 试用；仅通过安装态 smoke 时保持 `packaging-supported`。
- [ ] 确认 3.1/4.0/4.1 的既有观察 run 资格不因本版评估工具扩展；不声明整分支支持或定位精度提升。
- [ ] 确认项目配置与问题草稿 Schema 包含在 wheel 中，README 和操作指南的 `project`、`issue`、`tasks`、bootstrap/status 示例符合当前 CLI。
- [ ] FE nullable-view 与 BE modulo 历史闭环保持原始标签，没有被重新解释为 held-out。
- [ ] 复核 `evaluation/commitments/0.6.0.yaml` 的历史发布声明与排除声明均未被扩大。
- [ ] `release-readiness.json` 为 `ready_for_human_release` 且 `automatic_release_authorized=false`。
- [ ] readiness 已自动生成与当前计划一致的 `team-trial-report.json`。
- [ ] 发布 tag 后 `make validate-release-state` 通过，README、CLAUDE、脚本版本清单和 released 验收文档无漂移。

打 tag 和发布 Release 始终是后续人工动作；CirroData 只生成可审计的就绪报告。
