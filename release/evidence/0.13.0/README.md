# 0.13.0 候选验收证据

本目录保存本版四项发布场景记录、脱敏 FE/BE 历史闭环归档、环境阻断归档及固定 4.1
发布树路径/blob 盘点。SHA256SUMS 绑定全部证据文件；旧版本证据及审批未被覆盖。

代码验收控制面为 e0eeb78；后续发布提交只改变产品版本、发布材料与验收记录。
4.0 资格限定本次 observed run、准确基线与 coupled/macOS ARM 环境；FE 历史 Git ancestry
已核验。4.1 只做源码盘点，未运行 Manifest、测试或修复闭环。没有新的 held-out 声明。

tar.gz 是非权威脱敏审计副本，可使用 `cirrodata-skills evidence verify --archive ...` 校验，
不能恢复 Executor/commit token 或作为可执行授权输入。分享日志前仍需人工脱敏复核。

scenario-01 在本版候选安装 smoke 通过后才置为 passed；最终发布产物必须从干净提交重建。
release/team-trial-plan.yaml 已记录本版 release_owner jijiawei 与 pilot_operator kingstar158
于 2026-10-14 的明确审批。正式包/readiness 仍须绑定审批提交，审批不授权扩大资格声明。
