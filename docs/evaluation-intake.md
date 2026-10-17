# Evaluation intake (0.15.0)

This is an audit workflow, not permission to execute a Candidate or a held-out pass.
Product VERSION is 0.15.0 in release convergence. Select the explicitly frozen comparison baseline; the historical 0.14.0 baseline must not be rewritten. Do not tune routes during first prediction collection.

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
