# Clean control replay: 2f4a3a1, attempt v1

15 unchanged frozen development inputs; exact 3.1/4.1 Git baselines; no runtime,
Candidate, patch, labels or historical patch consumed by prediction. Control and
source worktrees were verified clean before and after replay.

Results: 9 clues_found, 5 evidence_required, 1 blocked by a producer TypeError.
The failure is #50939: YAML interpreted an unquoted date as a date object and
behavior projection could not serialize it. Preserve this attempt; any corrected
replay must use a new committed control and a separate archive.

The two previous input-blocked cases now yield evidence_required. This is input
compatibility, not verified localization success. #69490 remains baseline
inapplicable for repair even though lexical clues are found.

Independent labels remain unapproved (0); four source citations verified. Recall,
unrelated-context quality and release acceptance remain not evaluated/blocked.
`inventory.json` covers the replay's generated evidence files; supplementary
orchestrator/log/preflight/README are tracked by Git. Summary binds orchestrator
SHA-256. Full input lock and old baseline outcomes are unchanged.
