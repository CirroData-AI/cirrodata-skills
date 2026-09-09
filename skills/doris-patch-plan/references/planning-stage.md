# Planning stage reference

The plan classifies the task, summarizes evidence, ranks root-cause areas, and computes patch permission.

- `blocked`: required input, environment, or policy gate is missing.
- `investigation_only`: collect evidence; source mutation remains forbidden.
- `patch_allowed`: downstream Manifest generation may continue, but this is not direct edit permission.
- `human_required`: stop for the named human decision.

Wrong-result, crash, and performance-sensitive work requires a bound reproduction with actual and expected
behavior. `not_reproduced`, `environment_missing`, `skipped`, or incomplete behavior keeps planning blocked.
Re-run the stage when evidence or test execution changes. Treat heuristic candidates as hypotheses.
