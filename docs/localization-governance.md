# Localization governance

Specialized semantic routing belongs in `knowledge-map/localization-rules.yaml`, not in Python `elif`
branches. Each rule declares signals, one root-cause hypothesis, reviewable source/test context, and a
priority. `patch_planner.py` consumes the highest-priority match; `context_pack.py` consumes the resulting
structured root-cause context from the patch plan.

Every declarative rule must have a scenario in `tests/fixtures/localization-routing-cases.yaml`. That matrix
also contains neighboring controls (currently scalar NULL semantics and aggregation), so adding one route
cannot silently replace those routes. This is deterministic routing regression coverage, not held-out
generalization evidence.

The sealed evaluator remains the only source of held-out acceptance claims. A release may report a narrower
qualification result when its commitment explicitly excludes fresh held-out generalization. It must not
reinterpret corrected cases as blind cases or turn failed thresholds into a passing cohort.

## New community issue admission

For a new community issue, freeze and hash the issue body and reproduction before reading evaluator labels,
root-cause comments, or linked patches. Generate and hash the first prediction before diagnosis. Reject the
case from `held_out` if a public comment or PR names the root-cause files or repair, if the target runtime is
incompatible, or if the reproduction is not deterministic. A rejected case may still enter `development`
with an explicit contamination reason. Any case used to tune routing is permanently development or
qualification, even if its identifier or storage location later changes.

The removed `knowledge-map/domain-skills/` files were zero-byte placeholders with no consumer. New domain
knowledge should extend a validated, consumed map rather than recreate an unreferenced packaged tree.
