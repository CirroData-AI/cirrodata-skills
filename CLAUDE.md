# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 0.18.0 当前范围与历史冻结

唯一执行规划入口为[工程演进主计划当前路线](docs/v0.18.0-evolution-plan-2026-11-16.md#current-route)。R3准确包验收提交31d6e96c，R2准确行为快照仍203ef415；1,136项测试、release-package、标准安装smoke及包内helper/委托/缓存/新进程恢复通过，首轮原九例7/9、噪声39/84，固定20例文件/顺序/断言/假设/读取量与5561d71一致。最新冻结状态与成本在`evaluation/r2-helper-chain-20261117-v1/`。VERSION保持0.17.0，正式0.18.0仍不发布。

R2已从已读SQL生成准确跨文件helper请求并记录条件形参、执行/比较调用，复用原片段/缓存/恢复链。首轮与后续分开，不能把#64803追记为首轮8/9；receiver/重载、JDBC/比较器实现、运行及独立缺陷覆盖未确认，后续上下文独立分类单列。目录输出增加与已加载元数据成本已记录，不能声称全部上下文输出或磁盘I/O不变。

R3-A/B/C已完成并作一次内部使用决策。当前汇总`evaluation/v0.18.0-current-readiness.json`，原始包、日志、成本、失败及脚本纠正记录在`evaluation/r3-release-consolidation-20261117/`。209个产品/配置文件不变；首次演练bootstrap输出解析错误发生在调查读取前，包外脚本修正后通过，没有重跑打包链或Doris开发集。准确包属于31d6e96c，后续文档/汇总提交不自动继承其全部发布证据。

领域、覆盖与独立有效性继续并行，缺结果明确pending/未执行；CI和新双角色批准未执行。不要再把R3-A/B当成待办，也不因独立材料未到重复工程验收。本轮上限4小时、0新行为候选、0真实案例、0Doris预测已遵守；未绑定helper与首轮质量缺口仍按主计划另列未来范围。

已经完成：五文件独立分类（1相关只读、4无关）；#62746冻结三臂独立评分（source/test/complete均false、无未知）。不重复请求、重签、重跑或读取私有标签；#62746是历史适用未命中，单列不并入原九例，不用于调参。历史#51008三项未知和#66024原始证据是其他任务，不能误标为这五项待审。

原4b13e25的evaluated_failed/closed_no_release、S0–S4及后续R1/上下文选择的失败和停止结果保留。R2明确新授权下的2/2快照也已用完，不自动追加第三个；旧计划中的“不进入R2”“活动恢复d5cadfc0”“待五项分类”只描述当时状态，当前以本节和主计划为准。历史总账不覆盖，冻结输入/预测/阈值/批准与哈希不改写。

没有明确的新行为范围时，不因质量blocked新增关系类型、问题族、解析分支或复核表。正式门槛、只读权限不放宽，不按已见答案路径特判，不隐藏读取成本；Manifest新授权路径留到0.19.0。缺独立结果如实pending/blocked，继续能独立完成的工程任务，到阶段上限作一次结论。readiness只证明其准确版本与绑定协议，旧包/CI/批准不转移；推送、tag、Release分别按用户明确授权。

## What this repository is

`cirrodata-skills` is an **evidence-gated workflow control plane** for agent-assisted Apache Doris /
CirroData database-kernel repair. It is not an unattended auto-fixer. Its purpose is to make every
step of a kernel bug repair produce a hash-bound artifact, and to refuse to advance when the
evidence for the next step is missing.

Two things follow from that, and they shape almost every change made here:

- **The product is the contract, not the code.** Most `scripts/*.py` files are artifact *producers*.
  Their observable output — a JSON/YAML artifact matching a schema in `schemas/` — is the API. Tests
  assert on artifact shape and routing decisions, not on internal helpers.
- **Gates must not be weakened as a side effect.** Several stages exist specifically to block
  progress (reproduction evidence, Candidate Quality, executor token, commit token). A change that
  makes a pipeline "work" by letting an unbound artifact through is a regression even if all tests
  pass.

## Development commands

Bootstrap (from the README):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e '.[dev]'
```

Every `make` target takes `PYTHON=` — pass the venv interpreter, since `PYTHON ?= python3`:

```bash
make test PYTHON=.venv/bin/python                            # unittest discover -s tests -p 'test_*.py' -v
make validate-skills PYTHON=.venv/bin/python                 # Skill product/shape gate
make validate-no-repo PYTHON=.venv/bin/python                # knowledge-map validation, no Doris checkout needed
make evaluate-localization-baseline PYTHON=.venv/bin/python   # source checkout only; labels are never bundled
make help                                                     # the real target surface, grouped by stage
make verify-tools PYTHON=.venv/bin/python                     # --print-version of each producer script
```

Single test — **must run from the repository root** (`from scripts import X` resolves via the repo
root on `sys.path`; running from any other cwd fails with `ModuleNotFoundError: No module named
'scripts'`, and bare `pytest` without `-m` does too):

```bash
.venv/bin/python -m unittest tests.test_patch_planner -v
.venv/bin/python -m unittest tests.test_patch_planner.PatchPlannerRootCauseTest.test_scalar_function_return_semantics_route_to_be_execution -v
.venv/bin/python -m pytest tests/test_patch_planner.py -q
.venv/bin/python -m pytest "tests/test_patch_planner.py::PatchPlannerRootCauseTest::test_scalar_function_return_semantics_route_to_be_execution" -q
```

`unittest` is canonical (that is what `make test` and CI run); `pytest` works and is more convenient
for single tests.

There is **no linter or formatter configured**. CI's static check is a compile pass, so run it before
declaring work done:

```bash
.venv/bin/python -m compileall -q cirrodata_skills scripts tests
```

Release gates (`make release-check` includes Skill, script-version, localization-debt, test and smoke
checks; `release-package` adds archive validation) build a real wheel and install it into a temporary
prefix. `release-readiness` additionally checks evidence and this version's human approvals; packaging
does not imply release authorization. They are slow — run them when touching packaging, `setup.py`,
`skills/`, or `VERSION`.

## Architecture

### The Makefile is the control plane

`Makefile` (~120 targets) is the execution surface, not a convenience wrapper. Each stage is a target
that invokes one `scripts/*.py` producer with explicit paths; multi-stage flows are targets that
`$(MAKE)` the stage targets in a fixed order and validate an artifact profile at the end. To
understand what a stage actually does, read its target body first — the script's `--help` alone will
not tell you where its inputs come from.

Key variables: `CIRRODATA_REPO` (defaults to `../cirrodata`), `BASE_REF` (`origin/branch-3.1`),
`RUNS_ROOT` (`./.skill-runs/runs`), `RUN_DIR` = `$(RUNS_ROOT)/$(RUN_ID)`, `INDEX_DIR`
(`./.generated/repo-index`), `ARTIFACT_PROFILE` (`core`).

**`RUN_ID` is regenerated on every `make` invocation** (`date -u +...` + 8 hex chars). Any sequence of
separate `make` calls that must share state has to pass the same `RUN_ID=<id>` explicitly, or each
call writes into a fresh, empty run directory and lineage validation fails.

### Artifact lineage is a hash chain

`scripts/artifact_metadata.py` is the mechanism the whole design rests on. Every artifact embeds
`artifact_metadata` carrying `run_id`, producer identity, parent artifact SHA-256 + size, and
`lineage_status: bound|unbound`. `build_artifact_metadata()` raises `ArtifactMetadataError` when
`$RUN_ID` conflicts with the run manifest or when a parent's `run_id` differs;
`validate_artifact_lineage()` re-verifies parents on read. Writes go through
`atomic_write_json` / `atomic_write_text` (temp file + fsync + replace).

Practical consequence: **you cannot hand-edit an artifact and expect the next stage to accept it.**
Cross-run mixing, hash drift, and `RUN_ID` conflicts all hard-fail by design.

### Schemas and validation profiles

`schemas/` holds JSON Schema files keyed by `schema_version` strings (`cirrodata.patch-plan/v1`,
`cirrodata.patch-verification/v3`, …). `scripts/validate_artifact_contract.py` is the registry: it
maps each `schema_version` to its file, lists the run-relative artifact paths, and defines the ten
strict profiles (`core`, `patch-ready`, `post-patch`, `full-chain`, `patch-proposed`,
`patch-executed`, `test-runtime-ready`, `patch-verified`, `commit-ready`, `run-closed`) — a profile is
just "these artifacts must exist and validate."

When adding a producer or artifact you must touch three places together: the schema file, the
registry in `validate_artifact_contract.py` (including `FALLBACK_REQUIRED`, used when `jsonschema`
is absent — PyYAML is the only runtime dependency), and the relevant profile lists.
`tests/test_artifact_contracts.py` enforces that every registered schema requires `artifact_metadata`.

### The repair pipeline and its gates

```
reviewed issue evidence -> patch plan + repo index -> bounded context pack
  -> spec change + patch edit manifest -> Candidate Patch -> Candidate Quality Gate
  -> human executor token -> manifest-constrained apply -> runtime preflight + exact tests
  -> before/after issue verification -> human commit token -> local delivery closure
```

Invariants worth knowing before changing anything in the middle of it:

- A context pack can never raise patch permission; the evidence gate in `patch_planner.py` decides
  `patch_allowed` vs `investigation_only`.
- Patches may only touch files on the manifest allowlist. The Candidate stage must not mutate the
  Doris worktree at all.
- Required tests passing *without* before/after evidence yields only `contractually_verified`. Only
  `issue_verified` may reach commit planning.
- The Candidate cycle allows exactly **one** bounded repair (`repair_once`), restricted to
  pre-execution Candidate-artifact defects; `failure_summary.phase` is fixed at `pre_execution`.
  Post-execution, localization, environment, and policy failures are terminal.
- Post-patch regression evidence must never overwrite imported `evidence.yaml` — it writes
  `post-patch-evidence.yaml` (see the comment near the top of the Makefile).
- Delivery states are mutually exclusive: `committed_local` (the default terminus), `pushed_fork`,
  `submitted_upstream`. Push, tag, and upstream PR are never automated.

`docs/candidate-quality-and-delivery-contract.md` has the eight Quality Gate checks and the six
blocker categories; `docs/operator-guide.md` is the day-to-day flow, including ambiguous-localization
resolution (`make apply-patch-plan RUN_ID=<id> LOCALIZATION_GROUP=<reviewed-group-id>`).

### Read-only install, caller-owned workspace

`cirrodata_skills/` is the small installed product wrapping the bundled control plane. `setup.py`
ships `docs examples knowledge-map release schemas scripts skills workflows` plus `Makefile`,
`VERSION`, `VERSIONS.md`, `CHANGELOG.md`, `README.md` as `data_files` under
`share/cirrodata-skills`; `evaluation/` is deliberately excluded from wheels.

- `cli.py` — `root`, `validate`, `project`, `issue`, `tasks`, `bootstrap`, `bootstrap-check`, `doctor`,
  `status`, `make`, `install-skills`. `candidate_roots()` searches `$CIRRODATA_SKILLS_ROOT`, then the source root, then
  `share/cirrodata-skills` under the source root, `site.getuserbase()`, `sys.prefix`, and
  `sys.base_prefix`. `command_make` shells out with `-C <root>` and redirects all writable state into
  the caller's `--workspace`.
- `run_status.py` — read-only stage resolver. It reads artifacts in **reverse** pipeline order
  (delivery → commit → verification → runtime → execution → candidate → manifest → run manifest) so
  the furthest-advanced artifact wins, then emits one `authoritative_stage`, one `next_command`, and
  the `human_token` / `worktree_mutation_allowed` flags. Any artifact whose `run_id` differs from the
  requested run is rejected as `artifact_identity_drift`.
- `doctor.py` — read-only environment diagnostics.
- `repair_cycle_bootstrap.py` — binds explicit clean inputs; the Makefile's
  `check-repair-cycle-bootstrap` enforces it when `REQUIRE_REPAIR_BOOTSTRAP=1`.

### Skills are a validated product shape

`skills/` contains five published Agent Skills, declared in `skills/skill-product.yaml`
(`default_entry: doris-repair-cycle`; public: `doris-repair-cycle`, `doris-candidate-patch`;
compatibility: `doris-patch-plan`, `doris-context-pack`, `doris-regression-evidence`).

`scripts/validate_skill_product.py` (via `make validate-skills`) is strict about shape, and these
rules are easy to break accidentally when editing a `SKILL.md`:

- frontmatter must be exactly `{name, description}`;
- every `SKILL.md` must contain `CIRRODATA_SKILLS_ROOT`, `make -C "$CIRRODATA_SKILLS_ROOT"`, and
  `cirrodata-skills root` — invocations must be cwd-independent;
- no `python3 scripts/...` invocations anywhere;
- compatibility skills must not use cwd-relative `.skill-runs/`, must set
  `allow_implicit_invocation: false`; public skills must allow implicit invocation;
- `agents/openai.yaml` `interface.short_description` is 25–64 chars and `default_prompt` must mention
  `$<name>`;
- the declared inventory must exactly equal the on-disk `skills/*/SKILL.md` set.

### Two independent version namespaces

- `VERSION` (currently `0.17.0`, released stable on 2026-10-30) is the **only** source of product SemVer. `setup.py` reads it;
  `cirrodata_skills/__init__.py` reads it, falling back to installed package metadata.
- Each `scripts/*.py` carries its own date-based producer contract version
  (`VERSION = "2026-09-07-v1.12-schema-change-ddl-routing"`), recorded in `scripts/VERSIONS.md`. These
  are artifact-producer contract versions and move independently of product SemVer.

Maintenance rule from `scripts/VERSIONS.md`: a producer version change and its `scripts/VERSIONS.md`
row must land in the same commit. Product-level changes go in root `CHANGELOG.md` under
`## Unreleased`.

### Offline localization evaluation

0.15.0 evaluation intake and read-only `replay diagnose` development acceptance is complete;
that version was released with both release-role approvals and passing final clean-commit gates. The authoritative
scope is `docs/v0.15.0-acceptance-review.md`: label proposals are not human-approved, and
prospective community cases with public solutions are excluded from held-out claims.

0.16.0 was released from the frozen 0.15.0 baseline, with explicit
dual-role approval and passing final clean-commit gates on 2026-10-21. Tag `v0.16.0` binds
`d27839c0547369c9dbcbc314eac76338aaa23a0f`. `replay investigate` is a separate read-only Git-tree identifier-clue report, not a
Context Pack or Manifest. It must not grant editable files, infer test assertion coverage,
replace first predictions, or bypass existing planning/Executor gates. See
`docs/v0.16.0-release-acceptance.md` and `docs/v0.16.0-release-notes.md` for bounded acceptance and known limits.
Clean comparison found non-deterministic explanation-list ordering, not changes to structured scope,
scores, tests or authorization. Do not claim byte-identical explanations or new held-out generalization.
The path-free `knowledge-map/investigation-semantics.yaml` projects bounded SQL features for
investigation only. Text co-occurrence, dynamically discovered symbols and test-review clues
must never be copied into an editable Manifest or treated as confirmed required-test coverage.

`evaluation/` holds a source-only evaluator with hard isolation between inputs, sealed labels, and
frozen predictions. Labels must never appear in a Candidate's `allowed_read_roots`, and historical
upstream fix patches are forbidden as Candidate inputs — the point is to measure localization without
leaking the answer. Do not retroactively edit a sealed label or a frozen prediction to make a number
look better; the known misses are recorded in `CHANGELOG.md` instead.

## Tests

0.17.0 development acceptance is reconciled in `docs/v0.17.0-plan-audit.md`; current VERSION is
0.17.0, released from `v0.17.0@2745a48610d5e9d015c7dd817ddb0b26aea3e095`. Material commit `2f30a02` preserves 1,427 checksum
entries; clean reconsumption verifies the actual #68716 v6 issue_verified reports. #69490 remains
baseline-inapplicable/blocked per explicit user-approved correction, never a second successful repair.
571 development tests, nine-case repository non-regression and affected 3.1/4.0/4.1 Manifest replays passed;
the release adds a catalog boundary guard, for 572 passing tests.
Disclose the historical Cloud blocker accuracy 8/9 and non-identical diagnostic counters. No fresh
held-out or whole-branch claim. Fresh candidate-bound dual-role approvals, final clean package/readiness
and Python 3.10–3.14/JDK 17 CI passed; all six published assets were downloaded and hash-verified;
see `docs/v0.17.0-release-acceptance.md`. Do not reuse old release approvals or commit Doris.

0.16.1 contract patch development is scoped in `docs/v0.16.1-scope-freeze.md`; product VERSION is
0.16.1, released on 2026-10-23 from `v0.16.1@3b9e8329e7d408e5cf77e5445ae97c7ad81c7d53`.
Fresh a42f617 candidate approvals, 532 tests, Python 3.10–3.14/JDK 17 CI and final clean package/readiness passed.
Clean 1671c70 FE/BE Manifest replay passed; no new runtime or held-out claim.
Bound workflows reject legacy/stale indexes, and new release readiness
requires candidate-bound role receipts. Do not rewrite 0.16.0 archives to retrofit these new contracts.

`tests/` uses standalone unittest modules with no `__init__.py` and no `conftest.py`. The prevailing style:

```python
from scripts import patch_planner            # producer imported as a module

args = types.SimpleNamespace(...)            # CLI args built as SimpleNamespace
with tempfile.TemporaryDirectory() as tmp:   # filesystem fixtures, no mocking layer
    ...
```

Routing tests (`test_patch_planner.py`, `test_context_pack.py`) assert both directions: the surface
that *should* be selected and the plausible-but-wrong surface that must **not** be (`assertNotIn`).
Keep that shape — a routing fix that only adds a positive assertion tends to re-broaden the very
over-matching it was meant to remove.

## CI

`.github/workflows/ci.yml`: `control-plane-ci` across Python 3.10/3.11/3.12/3.13 runs
`pip install -e '.[dev]'`, `compileall`, `make validate-skills`, `make test`,
`make evaluate-localization-baseline`, and `make validate-no-repo` with an out-of-tree `RUN_DIR`.
A second job runs `make release-package`.

## Conventions

- Commits follow Conventional Commits (`feat:`, `fix:`, `chore:`, `docs:`).
- Generated state under `.skill-runs/` and `.generated/` is git-ignored and must stay that way.
- Docs, README, and Skill prose are written in Chinese; code, identifiers, and artifact keys in
  English.
