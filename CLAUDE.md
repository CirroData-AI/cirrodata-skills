# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 0.18.0 冻结状态

0.18.0 已完成候选 `4b13e25` 的固定收尾，结论为不发布，VERSION 保持 0.17.0。
没有新的明确范围授权时，不新增关系类型、问题族、解析分支或复核表，不因质量 blocked 自动继续开发。
原质量门槛和未完成能力保留，旧批准不重签；见 `docs/v0.18.0-final-freeze-2026-11-12.md`。
2026-11-13 补齐独立审查后质量门槛为“已评估，未通过”（命中 0.56 < 0.8），按原门槛结项；见 `docs/v0.18.0-quality-evaluated-failed-2026-11-13.md`。

2026-11-16 后续工作主入口为 [0.18.0 工程演进主计划](docs/v0.18.0-evolution-plan-2026-11-16.md)。
原有界实验已用完两个候选，目标未达到；其结果不可改写。新里程碑 S1 已按明确授权完成，第一个候选为 `7da0be2`：原九例完整命中 6/9，旧五例保留，1088 项单元测试通过。
S2 候选 `c535f2e` 已验证延期测试片段、缓存及新进程恢复；首轮20例与S1相同，1092项单元测试通过。#64803 helper声明/断言语义仍未解，不能计作完整命中；见[结果](evaluation/evolution-20261116/s2-fragments/README.md)。
S3/S4已收束，准确快照 `607efc2`：1100项测试、恢复、安装包调查及本地非回退验证完成；正式质量blocked，独立使用有效性未验证。已用3/3候选，停止本轮行为开发，不自动追加closeout；见[最终验收](docs/v0.18.0-evolution-final-acceptance-2026-11-16.md)与[总账](evaluation/evolution-20261116/ledger.json)。仅处理冻结材料的独立审查，不撤销不发布结论。
迁移验证不再作为开发前置；原质量阈值、只读权限和发布授权边界不变。
提交前审查仅收紧发布质量证明的领域/预算检查，原S4快照与SHA清单不改写，不能将其验收转移给新提交。后续发布缺项见[审查与发布状态](docs/v0.18.0-review-and-release-status-2026-11-16.md)。
用户随后授权的[发布缺项实验](docs/v0.18.0-release-gap-plan-2026-11-16.md)首轮曾收束，总账在`evaluation/release-gap-20261116/ledger.json`：R0诊断完成，R1首候选b341d99通过1104项测试，但新增完整命中0、噪声上界47/96未满足<=46/96，触发预先停止条件。活动产品已恢复d5cadfc0，未启动第二候选/R2；剩余候选次数不构成继续开发授权。失败实现、两轮执行成本与可恢复bundle完整保留。#62746独立导出已核验，三臂source/test/complete均false，无未知项；只作单例验证，不并入原九例或自动补计领域，不能用于失败后调参。私有标签未读取，用户在冻结后披露职责名的暴露记录保留。其他独立结果、领域证据、v1门槛和新批准不能由开发方自批。
用户“继续修复R1”的授权记录在`evaluation/release-gap-20261116/r1-resume-20261116.json`，未重置20小时/2候选上限。第二且最后一个候选`8ec7f58`已验证：1106项测试及工程门禁通过，完整命中仍6/9，旧六例保留、新增0，无关上下文上界47/96未满足<=46/96。限定类型元数据过滤消除了已知错误目标的读取，但BindExpression排队时剩余59763字节小于其62095字节正文；不能计作完整命中。2/2候选已用完，活动产品已恢复d5cadfc0，不进入R2、不自动追加第三候选。失败预测、读取流水及可恢复bundle保留，正式不发布结论不变。
用户随后要求直接修复剩余R1；后续两份行为快照单列于`evaluation/r1-scheduling-fix-20261116/`，旧停止/失败不改写。最终`0cbd9286`已修复采样→读取→最终排序的优先级传播，1112项测试及工程门禁通过；#51168新增完整命中，原九例7/9、旧六例保留。活动工作区保留该实现待审查（Git HEAD仍d5cadfc0），不再误称已恢复旧代码。已知无关43、未知8、上下文96，噪声上界51/96未通过<=46/96；整体进展/正式发布仍未通过。新增五文件的独立分类材料在`review-context/`，不得开发方自填标签或调排名规避未知。#62746不重跑/调参、不读私有答案，R2尚未启动。
2026-11-17 用户授权审查提交及处理新增上下文分类。当前入口：`evaluation/r1-context-review-20261117/README.md`，提供准确源码、调用行号、空白原文回复模板和绑定消费工具；不重签原适用性/职责，不读#62746私有标签。20项接收/增量复核测试通过，未收到真实独立结论时仍43已知无关+8未知/96、上界51/96，release_ready=false。旧段落中的HEAD与停止状态是历史记录，本次提交以Git日志为准；产品行为仍绑定0cbd9286，未重跑预测。
最新独立分类已完成：gaotianpeng确认1相关只读（BindRelation）、4无关、0证据不足。当前状态以`evaluation/r1-context-review-20261117/CURRENT.json`为准；保留旧pending/status/冻结结果。完整命中仍7/9；已知无关47、未知3/96，范围47/96～50/96，下界已超过46/96，R1噪声条件确定失败。新旧三项未知完全相同，相对S4噪声确定增加4/96；不再请求这五项分类，也不能靠补其余三项解除本次失败。下一步如继续应改通用上下文选择，禁止按已见文件名排除或改标签凑门禁；本次未改产品、未重跑预测或启动Doris，原职责/必要测试及#62746独立结果不变，不发版。
用户随后明确授权通用上下文选择改进，当前工程状态以`evaluation/context-selection-20261117-v1/status.json`为准；旧分类CURRENT仅对应旧快照。最终0857fd45保留7/9，已知无关39/84=46.43%，当前主展示未知0，全部20例读取量/必要测试/后续假设计划保持不变，通过预定保守上界条件。1126项测试及工程门禁通过；首候选HTTP入口回退原样保留并已修正，已用2/2行为快照，不自动进入R2。定义支持展示与可追溯后续引用分开，禁止按已见文件名排除、扩大预算、隐藏读取或把引用自动标无关。旧三项未知未被重分类，正式v1质量/领域/有效性和发布批准仍不足，VERSION保持0.17.0。

用户现已明确授权并完成R2 helper／断言证据链，最新入口为`evaluation/r2-helper-chain-20261117-v1/status.json`；前述“不自动进入R2”仅指旧范围。准确最终快照203ef415，相对5561d71原七个首轮命中全部保留、噪声39/84，20例首轮文件/顺序/断言/计划与读取量一致。后续从已读SQL生成准确跨文件helper请求、条件形参委托与调用事实，复用已有片段/缓存/恢复链；首轮和后续严格分开，#64803不得记成首轮8/9。首候选签名/形参污染缺陷及修复留档，2/2快照用完，不自动追加第三个。导航元数据增加的输出字节另记，不隐瞒成本；源码/读取上限不变，运行/receiver/比较器实现与缺陷覆盖未确认，后续上下文独立分类单列。领域及独立审查并行，不作开发前置；五文件分类和#62746三臂历史评分已完成，不重复索取或读取私有标签。正式阈值、只读权限和VERSION不变，不发版。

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
