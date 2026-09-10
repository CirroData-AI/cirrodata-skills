# Doris Patch-Ready Flow

> Current Makefile runs are isolated under `.skill-runs/runs/<RUN_ID>/`. Paths below that start with `.skill-runs/` describe the v0.1 logical layout and should be interpreted relative to the current `RUN_DIR`.

## Purpose

Use this workflow when evidence is strong enough to attempt a small, controlled Doris/CirroData patch.

This workflow prepares the patch boundary. It does not mean the Agent may freely edit the repository.

## When to use

Use this workflow only when `patch_planner.py` returns one of:

- `patch_allowed`
- `human_required` with explicit approval

For wrong-result, crash, or performance issues, one of the following must be true:

- `evidence.reproduction.status = reproduced`
- `evidence.reproduction.status = imported_from_issue`

## Inputs

Required:

- `.skill-runs/patch-plan.json`
- `.skill-runs/context-pack/context-pack.json`
- `.skill-runs/evidence.yaml`
- `CIRRODATA_REPO`
- `QUERY`

Recommended future inputs:

- `.skill-runs/spec-change/spec-change.json`
- issue/CI evidence imported through `import_issue_evidence.py`

## Commands

Staged sequence:

```bash
make cirrodata-patch-plan \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="..."

make cirrodata-context-pack \
  CIRRODATA_REPO=/path/to/doris
```

Combined entry:

```bash
make cirrodata-patch-ready-flow \
  CIRRODATA_REPO=/path/to/doris \
  BASE_REF=origin/branch-3.1 \
  QUERY="..." \
  ISSUE_EVIDENCE=.skill-runs/issue-evidence.md
```

## Required checks before patching

Before code modification, verify:

```bash
python3 - <<'PY'
import json
p = json.load(open('.skill-runs/patch-plan.json'))
print(p.get('patch_permission', {}))
PY
```

Allowed:

```text
patch_permission.status = patch_allowed
```

Requires explicit human approval:

```text
patch_permission.status = human_required
```

Blocked:

```text
patch_permission.status = investigation_only
patch_permission.status = blocked
```

## Patch boundary rules

The Agent may only propose edits to files listed as primary or high-confidence production candidates in the context pack.

The Agent must not edit:

- generated files
- third-party code
- unrelated regression tests
- BE runtime files unless BE evidence exists
- files outside the patch manifest

## `apply_patch_plan.py` output

The next implementation should produce:

```text
.skill-runs/patch-apply-plan.md
.skill-runs/patch-edit-manifest.json
```

Suggested manifest:

```json
{
  "permission": "patch_allowed",
  "allowed_files": [],
  "forbidden_files": [],
  "required_tests": [],
  "edit_intent": [],
  "review_focus": [],
  "evidence_summary": {}
}
```

## Agent rules

The Agent must:

- Start from `patch-plan.md`, not from intuition.
- Respect `patch-edit-manifest.json` once available.
- Prefer minimal semantic changes.
- Add or update regression tests only when required by evidence.
- Keep patch scope smaller than the context pack scope.

The Agent must not:

- Convert `not_reproduced` into `patch_allowed`.
- Invent expected/actual results.
- Patch based only on code similarity.
- Broaden the patch to multiple layers without explicit evidence.

## Exit criteria

This workflow exits when:

- an edit manifest is produced, or
- a human-approved patch has been prepared, or
- the flow is downgraded back to investigation because evidence is insufficient.

## Next workflow

When the manifest is executable:

1. Run `make candidate-patch-prepare`.
2. Use the `doris-candidate-patch` Skill to write only the current run's candidate artifacts.
3. Run `make candidate-patch-finalize`.
4. Require both a `ready_for_review` proposal and a `passed` Candidate Quality Gate.
5. Review the bound artifacts and run patch executor preflight.

The pre-candidate manifest is the editable upper bound. Do not regenerate it from the candidate patch in the normal flow; the proposal and executor bind the exact patch paths and hashes. After authorized source application, run `post-patch-check.md`.
