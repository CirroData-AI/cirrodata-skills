# CirroData Agent Patch Loop Next Actions

Status: `ready_for_human_or_agent_patch`

Primary next action: Apply a constrained patch only within allowed_files, then run make cirrodata-post-patch-check and make cirrodata-case-card-full.

## Recommended sequence

1. Review `patch-instructions.md`.
2. Apply a small patch only within `allowed_files`.
3. Run `make cirrodata-post-patch-check`.
4. Run `make failure-log-analyzer` if validation fails.
5. Run `make cirrodata-case-card-full` to archive the outcome.
