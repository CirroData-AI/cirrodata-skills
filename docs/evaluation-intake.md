# Evaluation intake (0.15.0 stable / 0.16.0 development)

This is an audit workflow, not permission to execute a Candidate or a held-out pass.
Product VERSION is 0.15.0 (released). Select the explicitly frozen comparison baseline; the historical 0.14.0 baseline must not be rewritten. Do not tune routes during first prediction collection.

## Order of operations

1. Review source exposure and reproduction quality. Create an admission JSON matching `schemas/evaluation-admission.schema.json`. Record the exact Doris commit, branch, semantic problem family, reviewer and review evidence. A public root-cause explanation or fix makes the case historical qualification, even when the patch is omitted from the input.
2. Prepare a label-free `cirrodata.localization-input/v1` with issue description and reproduction only. Freeze it before running the clean baseline producer.
3. Use the existing repository replay control plane to produce the first prediction. Keep producer checkout clean at the exact baseline commit and retain its source workspace.
4. Import the first prediction. Input and source artifact hashes, timestamps, lineage, source baseline, rule/overlay hashes and Context Pack limits are checked. Imports never overwrite a first record.
   If planning stops before a Manifest exists, use `freeze-blocker` to preserve the bound `patch-planning-failure.json` and verify its source input/repository contract. The blocker occupies the same exclusive first-result slot; it cannot later be replaced by a successful prediction. Reports distinguish recorded attempts from generated predictions.
5. If any case is used to improve routing, record development exposure. The summary downgrades every registered branch replay in that problem family. The API has no undo operation.

```sh
cirrodata-skills evaluation freeze-input --workspace /caller/evaluation \
  --admission /caller/admission.json --input /caller/input.yaml \
  --baseline evaluation/baselines/0.15.0/control.json
cirrodata-skills evaluation freeze-prediction --workspace /caller/evaluation \
  --case-id CASE --prediction /caller/prediction.json \
  --source-workspace /caller/replay --producer-repo /caller/clean-control
cirrodata-skills evaluation mark-development --workspace /caller/evaluation \
  --case-id CASE --reason "Used to adjust shared routing"
cirrodata-skills evaluation summary --workspace /caller/evaluation
cirrodata-skills evaluation freeze-blocker --workspace /caller/evaluation \
  --case-id CASE --source-workspace /caller/replay --producer-repo /caller/clean-control
cirrodata-skills replay diagnose --workspace /caller/replay --run-id CASE
```

Paths and CASE are explicit operator placeholders. The baseline example is a source-checkout asset; installed users must provide a reviewed copy. Receipts are stored under the caller workspace, never inside the installation. They contain issue input, so review sensitive information before sharing them.

## Interpretation and limits

- A registered but unpredicted or blocked case stays in the denominator.
- Cross-branch copies count as one problem family, not multiple independent samples.
- `independent_candidate` means screened eligibility only. Human source-exposure attestations are not proof against prior model exposure.
- Receipt hashes detect accidental alteration; they are not a trusted timestamp service or protection against a malicious operator rewriting all local records.
- Candidate attempts and repair budgets remain controlled by existing gates. This importer does not evaluate execution, compilation or regression success.
- Diagnosis reports recorded environment blockers, missing evidence and scope ambiguity. It does not infer true root cause or semantic correctness from scores.
- Sealed evaluation remains the only source of held-out acceptance claims. Real community intake and clean-commit formal qualification are separate pending milestones.

## 0.16.0：首次结果后的追加准入审查

此功能保留在原定 P1 范围内。它只更新评估资格的审查结论，不重跑或修正首次预测，不改变
Manifest、Candidate、Executor、运行资格或发布审批。尚未发布的开发入口不属于 0.15.0 wheel。

先冻结 `input.json` 和首份 `prediction.json`（成功预测或规划 blocker 均可），再由操作者审查
公开污染、原冻结复现是否充分，以及**原准确仓库提交**上的版本适用性。不得把新 SQL 或
历史 patch 加进冻结 Candidate 输入。事实无法确认时保留 `unknown`，不要由 Agent 代填肯定结论。

1. 用 `evaluation summary` 读取该 case 的 `admission_review`，取得原输入、首次结果和最新审查
   的收据 SHA-256。首次审查的 `previous_review_receipt_sha256` 为 `null`。
2. 将人工审查结论保存为 `cirrodata.evaluation-admission-review/v1`，见下方结构。证据引用为
   相对该 JSON 文件的安全路径及原始字节 SHA-256；不接受 URL 代替已冻结的证据文件。
3. 显式调用 `review-admission`。它追加 `admission-reviews/000001.json` 等排号收据，绑定三项
   父哈希并保存证据文本快照。重复或并发请求不会覆盖旧记录，也不会自动改用新的父记录重试。
4. 再读取 summary。`initial_admission` 始终保留初始事实；`effective_admission` 显示最新有效
   审查，`admission_review` 显示记录数及最新收据哈希。首次 decision/blocker 和统计分母不变。

```json
{
  "schema_version": "cirrodata.evaluation-admission-review/v1",
  "case_id": "CASE",
  "input_receipt_sha256": "<input.json 原始字节 SHA-256>",
  "first_result_receipt_sha256": "<prediction.json 原始字节 SHA-256>",
  "previous_review_receipt_sha256": null,
  "exposure": "public_solution",
  "reproduction_ready": true,
  "version_applicability": "confirmed",
  "reviewer": "<实际审查人>",
  "rationale": "<公开污染与准确分支提交适用性的审查理由>",
  "evidence": [{"path": "public-review.md", "sha256": "<证据原始字节 SHA-256>"}]
}
```

```sh
cirrodata-skills evaluation review-admission --workspace /caller/evaluation \
  --case-id CASE --review /caller/reviews/admission-review.json
cirrodata-skills evaluation summary --workspace /caller/evaluation
```

尖括号内容均为人工待填占位符，不能直接执行。最多 8 份 UTF-8 文本证据，每份 256 KiB、
总计 1 MiB；路径穿越、符号链接、重复引用、哈希/链条漂移和缺号均拒收。源证据后续不再
保留时，内嵌快照仍可校验；这些快照含评估侧信息，不得转交 Candidate 作为输入。

审查可以追加修正版本适用性或复现充分性的判断，但公开解法/开发暴露不可撤销。任一分支
确认的公开污染或开发使用会保守传递到整个问题族，不能通过另一分支的 clean 审查洗白。
`not_applicable` 显示为 `version_inapplicable`（开发/受控来源仍保留其来源分类）；版本仍未知
或复现不足时保持 `admission_pending`。未审查的历史 v1 数据保持原分类，同时明确标记
`not_reviewed`，不伪造已有后续审查。

全部结果的 `held_out_acceptance` 仍为 `not_evaluated`；独立候选只表示准入资格，不是泛化
通过。哈希链是本地审计完整性机制，不是签名、可信时间戳或对恶意重写全部记录的防护。
