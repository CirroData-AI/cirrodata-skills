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

The removed `knowledge-map/domain-skills/` files were zero-byte placeholders with no consumer. New domain
knowledge should extend a validated, consumed map rather than recreate an unreferenced packaged tree.
