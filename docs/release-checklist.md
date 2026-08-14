# v0.4 发布检查清单

## 自动门禁

- [ ] `VERSION`、wheel metadata、CLI `--version` 和 release manifest 版本一致。
- [ ] 5 个发布 Skill 通过产品结构校验。
- [ ] 全量单元测试通过。
- [ ] wheel 不包含虚拟环境、运行产物、测试或缓存。
- [ ] wheel 在隔离目录安装后可发现控制面、安装 Skill 并运行无仓库校验。
- [ ] `release-manifest.json` 中的文件名、大小和 SHA-256 与 wheel 一致。

统一执行：

```bash
make release-check
```

## 人工门禁

- [ ] 阅读 `CHANGELOG.md`、兼容矩阵、已知限制和案例目录。
- [ ] 正式发布前从干净提交重建，确认 release manifest 的 `source_dirty=false`。
- [ ] 确认本次没有扩大自动 commit、push 或 upstream 权限。
- [ ] 确认兼容入口仍为 explicit-only，且修复契约语义未变化。
- [ ] 由发布负责人核对 tag `v0.4.0-rc1` 与 `VERSION=0.4.0rc1` 的映射。
- [ ] 保存 wheel 和 `release-manifest.json`，确认存在可回滚的上一版本产物。

Batch 3 只生成候选发布产物；打 tag、发布 Release 和团队试用批准属于后续人工动作。
