# 正式 0.18.0 六域覆盖口径 v1

发布负责人于 2026-11-25 批准单项修订。六个规范主域各需一个独立审查、可评分的自主案例，总计至少 12 个不同案例。每例按获准主域计一次，重复案例编号或重复冻结输入均不可重复计量。覆盖数量为 1 的领域列入报告的 `limited_sample_domains`，发布说明须标明这些领域样本有限。

[覆盖策略](coverage-policy-0.18.0-v1.json)的 SHA-256 为 `2b1b258c069cdbaf954ed7fdf57c3ade6316f568a3641f3a3eda7fd3664e31f0`。本决定发生在 RC1 测量之后。原 [thresholds-v1](thresholds-v1.json)、[评分协议 v2](scoring-protocol-v2.json)、原始尝试和历史结果继续保留。规则外首轮有用族仍需至少三个，所有获支持案例仍须可消费，包括 #66024。原锁与扩展、自主与辅助分层同原协议。前瞻配对仍使用原来的显式 profile 和证据流程。

## 评分

将覆盖策略原文件加入证据根，使用现有配对评分参数并追加以下选项。

```sh
--product-version 0.18.0 \
--coverage-policy "$EVIDENCE/coverage-policy-0.18.0-v1.json" \
--coverage-policy-sha256 2b1b258c069cdbaf954ed7fdf57c3ade6316f568a3641f3a3eda7fd3664e31f0 \
--historical-proof "$EVIDENCE/archived-rc1/proof.json" \
--historical-proof-sha256 5245f73fb3ef3cc2cc97fec6b52c55d569d8c724aedbc81b619fc8ec314840f0
```

`archived-rc1/proof.json` 指已独立复核的 RC1 `quality-v1/proof.json`。恢复它及其引用的原件时保留相对路径。正式评分按原证明绑定的三份锁逐案验证 20 个冻结身份，并核对获准的审查摘要、批次、签回、扩展登记和冻结对照。删掉由独立审查支持的 #66024 或扩展行、换审查快照、补造旧预测原件均须阻断。#66024 的冻结旧报告散列为 `c99b2e88528cbb220404ef62b920331dade384f69abc1cf1df766ff34ee540db`，引用的原契约散列为 `caa372606bbd10c976665746ecb2c9994020fc4817fe217dca2bd583d5953979`。原尝试仍标为 unavailable。以后若找回原契约或取得新审查证据，需独立核验并以另行批准的增量绑定接入。

已有 `--thresholds`、`--thresholds-sha256` 仍指向 v1，仍需传入已批准的 `--scoring-protocol` 和 SHA-256。默认评分入口继续用于重算 v1。正式报告含版本、覆盖策略散列、各域数量、逐域案例编号和样本有限领域。任何域样本为零或合计低于 12，覆盖前置条件失败。

## 正式发布校验

准确检出的 `VERSION` 为 `0.18.0` 时，常规 `release-readiness` 的 `investigation_quality` 证明另需这些字段。引用形状沿用 `{"path": "...", "sha256": "..."}`。

| 字段 | 绑定 |
| --- | --- |
| `coverage_policy` | 导出证据目录内的批准策略原件。 |
| `coverage_replay.historical_proof` | 证据目录内准确的 RC1 历史证明引用。 |
| `coverage_replay.packet_root` | 相对于证明文件目录的审查包目录，例如 `reference/label-packet`。 |
| `coverage_replay.repositories` | Doris 基线准确提交到本地检出路径的映射。相对路径以证明文件目录为根，绝对路径也可用。 |
| `coverage_replay.structured_labels`、`coverage_replay.coverage` | 如评分使用了这两个输入，分别指向相对于证明文件目录的准确原件。结构化标签引用同时列入证明的 `labels`。 |
| `coverage_replay.review_batch`、`coverage_replay.review_receipt`、`coverage_replay.extension_inventory` | 如评分使用了相应输入，填相对于审查包目录的准确引用。 |

原证明的两臂、锁、标签、阈值、准确候选及报告散列照常保留。本入口从已封存的两臂输出和独立审查材料重新跑评分器，报告必须与重算一致。缺少本地准确源码、独立准入或已绑定原件时发布校验保持阻断。评分重算不启动 Doris、不重新生成预测。0.18.0rc1 等其他 0.18 版本无法消费正式策略。

## 离线边界验证

```sh
python3 -m pytest -q tests/test_release_investigation_quality.py -k synthetic_raw_arms
```

上述正控从临时 Git 源码、虚构审查原件和两臂报告逐层验证。测试为虚构的冻结包替换 v1 阈值、历史证明及 #66024 两个旧原件的硬编码摘要。覆盖策略、分离评分协议、标签消费、三份锁、成对原件和发布冷复算均走实际代码。真实读取的合成材料满足六域、总量和规则外要求，整份质量仍因模拟的 #66024 缺件阻断。测试还拒绝裁剪 #66024、裁剪扩展、替换审查签回以及补写旧对照。
