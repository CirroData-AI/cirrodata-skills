"""Run-bound review of newly discovered Doris implementation files."""

from __future__ import annotations

from pathlib import Path
import json
import os
import tempfile

from .localization_review import (
    bind_planned_assertions,
    bound_contract,
    citation,
    digest,
    inside,
    output_paths,
    tree_text,
)
from . import scope_parity, scope_ddl
from .qualification import QualificationError, document, validate_document
from .repair_cycle_bootstrap import now_iso, sha256_file, verify_contract
from .replay_workflow import run_directory

FORMAT = "cirrodata.new-scope/v1"
NO_SOURCE = "no high-confidence allowed production files were found"
NO_POLICY = "regression_test_authoring_required: declarative policy is missing or requires human selection"
PARENTS = ("patch_plan", "context_pack", "spec_change", "evidence")


def require(condition, message):
    if not condition:
        raise QualificationError(message)


def seal(run, name, value):
    target = inside(run, run / "scope-review" / name)
    target.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent) as temp:
        temp.write(json.dumps(value, ensure_ascii=False, indent=2).encode())
        temp.flush()
        os.link(temp.name, target)
    return target


def authority_fields(manifest):
    return {
        k: v
        for k, v in manifest.items()
        if k not in {"artifact_metadata", "generated_at"}
    }


def investigation(root, run, contract, report_path):
    version = document(report_path).get("schema_version")
    schemas = {
        "cirrodata.localization-investigation/v1": "localization-investigation.schema.json",
        "cirrodata.localization-investigation/v2": "localization-investigation-v2.schema.json",
    }
    require(version in schemas, "bound investigation required")
    report = validate_document(root, report_path, schemas[version])
    require(
        report["run_id"] == run.name
        and report["baseline_commit"] == contract["repository"]["base_sha"]
        and report["input_sha256"] == sha256_file(run / "repair-cycle-input.json"),
        "investigation belongs to another run, input or baseline",
    )
    return report


def parent_bindings(run, contract, source, approved_path=None, *, producer_state=None):
    # Check the claims made at production time, before deriving any new digest.
    md = source["artifact_metadata"]
    path = inside(run, Path(md.get("run_manifest") or "."))
    require(path == run / "run-manifest.json", "original run manifest missing")
    record = document(path)
    base = contract["repository"]
    state = record["repo"] if producer_state is None else producer_state
    require(
        md.get("artifact_type") == "patch_edit_manifest"
        and md.get("producer", {}).get("name") == "apply_patch_plan.py"
        and md.get("lineage_status") == "bound"
        and md.get("run_id") == record["run_id"] == run.name
        and state["path"] == base["path"]
        and state["base_sha"] == base["base_sha"]
        and md.get("repo_state_sha256")
        and md["repo_state_sha256"] == state["state_sha256"],
        "original Manifest producer, run, repository or base differs",
    )
    paths = {k: inside(run, Path(source["inputs"][k])) for k in PARENTS}
    if approved_path is not None:
        paths["localization_review"] = inside(run, approved_path)
    entries = md.get("parent_artifacts", [])
    require(
        len(set(paths.values())) == len(entries) == len(paths),
        "incomplete original parent bindings",
    )
    receipts = {row["path"]: row for row in entries}
    require(
        set(receipts) == {str(p) for p in paths.values()},
        "original parent paths differ",
    )
    for path in paths.values():
        row = receipts[str(path)]
        require(
            row.get("exists") is True
            and path.is_file()
            and row.get("size") == path.stat().st_size
            and row.get("sha256") == sha256_file(path)
            and row.get("run_id", run.name) == run.name,
            "original Manifest parent missing or changed: " + path.name,
        )
    if producer_state is not None:
        for key in PARENTS:
            metadata = document(paths[key])["artifact_metadata"]
            require(
                metadata["run_id"] == run.name
                and metadata["run_manifest"] == str(run / "run-manifest.json")
                and metadata["repo_state_sha256"] == state["state_sha256"]
                and metadata["lineage_status"] == "bound",
                "original Manifest parent belongs to another producer state: " + key,
            )
    return {k: receipts[str(p)]["sha256"] for k, p in paths.items()}


def derive(root, run, contract, source, report_path, selection, *, producer_state=None):
    repo, base = (
        Path(contract["repository"]["path"]),
        contract["repository"]["base_sha"],
    )
    report_path = inside(run, Path(report_path))
    report = investigation(root, run, contract, report_path)
    refs = parent_bindings(run, contract, source, producer_state=producer_state)
    blockers = set(source["blocked_reasons"])
    require(
        (source["mode"] == "patch_manifest" and not blockers)
        or (
            source["mode"] == "investigation_only"
            and blockers
            and blockers <= {NO_SOURCE, NO_POLICY}
        ),
        "independent reproduction, budget, ambiguity or permission blocker remains",
    )
    require(
        not source.get("semantic_review")
        and not source["inputs"].get("candidate_patch")
        and source["regression_test_policy"]["action"]
        in {"required", "modify_existing"},
        "ineligible original scope",
    )
    plan = document(Path(source["inputs"]["patch_plan"]))
    evidence = document(Path(source["inputs"]["evidence"]))
    reproduction = evidence.get("evidence", evidence).get("reproduction", {})
    require(
        source.get("patch_permission") == plan.get("patch_permission")
        and source.get("patch_permission", {}).get("status")
        in {"patch_allowed", "allowed", "ready_for_patch"}
        and source.get("evidence_state", {}).get("status") == reproduction.get("status")
        and reproduction.get("status") in {"reproduced", "imported_from_issue"},
        "source permission or reproduction is missing or differs from its bound inputs",
    )
    context = document(Path(source["inputs"]["context_pack"]))
    reserved = {
        x["path"] for x in context.get("read_only_context", {}).get("files", [])
    }
    reserved.update(
        x["path"]
        for x in context.get("context_files", [])
        if x.get("source") == "explicit-read-only-context"
    )
    require(
        not context.get("localization_rules", {}).get("semantic_review_required"),
        "dedicated review required",
    )
    production, test_reviews, context_reviews, edits, outputs, parity = selection_facts(
        repo,
        base,
        report,
        selection,
        source["path_selection_policy"],
        source["allowed_files"],
    )
    suites = [t["path"] for t in test_reviews]
    require(
        not reserved.intersection(edits)
        and not any(
            p == f or p.startswith(f.rstrip("/") + "/")
            for p in edits
            for f in source["forbidden_files"]
        ),
        "explicitly protected path",
    )
    policy = source["regression_test_policy"]
    require(
        set(source["required_tests"]) <= set(suites)
        and set(policy["test_files"]) <= set(suites)
        and set(policy["expected_output_files"]) <= outputs,
        "required companion or test would be dropped",
    )
    return {
        "baseline_commit": base,
        "input_sha256": report["input_sha256"],
        "investigation_sha256": sha256_file(report_path),
        "parent_sha256": refs,
        "source_reviews": production,
        "test_reviews": test_reviews,
        "context_reviews": context_reviews,
        "parity": parity,
    }


def selection_facts(repo, base, report, selection, limit, existing):
    clues = {
        (x["path"], x["blob_id"])
        for x in report["files"]
        if x["kind"] == "source" and x.get("inspection_status") == "inspected_lexically"
    }
    sources = selection["source_reviews"]
    tests = selection["test_reviews"]
    require(
        1 <= len(sources) <= min(8, limit["max_allowed_files"])
        and 1 <= len(tests) <= 2,
        "selection outside source/test budget",
    )
    require(
        isinstance(selection["proposer"], str)
        and selection["proposer"].strip()
        and len(selection["counterevidence"].strip()) >= 30,
        "proposer and competing explanation required",
    )
    production, test_reviews, context_reviews = [], [], []
    for item in sources:
        record = citation(repo, base, item)
        require(
            (record["path"], record["blob_id"]) in clues
            and scope_parity.layer(record["path"]) is not None,
            "production citation lacks inspected evidence on this run: "
            + record["path"]
            + "; capture a bounded read and retain it separately. A deferred index reference does not grant editable scope.",
        )
        production.append(record)
    companions = selection.get("context_reviews", [])
    require(
        isinstance(companions, list) and len(companions) <= 8,
        "bounded list of read-only companions required",
    )
    for item in companions:
        context_reviews.append(citation(repo, base, item))
    context_paths = [record["path"] for record in context_reviews]
    require(len(set(context_paths)) == len(context_paths), "duplicate companion")
    for item in tests:
        record = citation(repo, base, item)
        require(
            record["path"].startswith("regression-test/suites/")
            and record["path"].endswith(".groovy")
            and len(item["expected_behavior"].strip()) >= 20,
            "suite and distinguishing oracle required",
        )
        record.update(
            expected_behavior=item["expected_behavior"],
            coverage_decision="authoring_required",
        )
        if "planned_exception" in item:
            _, baseline_text = tree_text(repo, base, item["path"])
            record["planned_exception"] = scope_ddl.plan(item, baseline_text)
        else:
            if any(
                isinstance(a, dict) and "expected_error_contains" in a
                for a in item.get("planned_assertions", [])
            ):
                raise QualificationError(
                    "use planned_exception with exact expected_error, cause_terms and a positive DDL control; see docs/v0.19.0-scope-review.md"
                )
            record["planned_assertions"] = bind_planned_assertions(repo, base, item)
        test_reviews.append(record)
    files = [x["path"] for x in production]
    suites = [x["path"] for x in test_reviews]
    outputs = output_paths(test_reviews)
    edits = set(files + suites) | outputs
    require(
        len(set(files)) == len(files)
        and len(set(suites)) == len(suites)
        and len(set(suites) | outputs) <= limit["max_allowed_test_files"]
        and set(files) - set(existing),
        "duplicate, oversized or previously declared selection",
    )
    require(
        not set(context_paths).intersection(edits), "read-only companion overlaps edits"
    )
    parity = scope_parity.bind(
        repo, base, selection.get("parity"), production + context_reviews, test_reviews
    )
    return production, test_reviews, context_reviews, edits, outputs, parity


def intake_budget(report):
    keys = (
        "max_files",
        "matched_files",
        "selected_files",
        "files_truncated",
        "inspected_bytes",
        "max_source_bytes",
    )
    return {key: report["budget"].get(key) for key in keys}


def intake(
    root,
    workspace,
    run_id,
    report_path,
    selection_path=None,
    report_sha256=None,
    *,
    preview=False,
):
    """Inspect or lodge a read-only proposal even when the planner has no branch mapping."""
    run, contract = bound_contract(workspace, run_id)
    if report_sha256:
        path = Path(report_path)
        path = path if path.is_absolute() else inside(run, path)
        require(
            path.is_file()
            and not path.is_symlink()
            and sha256_file(path) == report_sha256,
            "archived report digest differs",
        )
    else:
        path = inside(run, Path(report_path))
    report = investigation(root, run, contract, path)
    inspected = [
        {"path": r["path"], "blob_id": r["blob_id"]}
        for r in report["files"]
        if r["kind"] == "source"
        and r.get("inspection_status") == "inspected_lexically"
        and scope_parity.layer(r["path"])
    ]
    payload = {
        "format": "cirrodata.read-only-scope-intake/v1",
        "run_id": run_id,
        "baseline_commit": report["baseline_commit"],
        "input_sha256": report["input_sha256"],
        "investigation_sha256": sha256_file(path),
        "inspected_production": inspected,
        "budget": intake_budget(report),
        "allowed_files": [],
        "allowed_test_files": [],
        "execution_authorized": False,
        "next_action": "Review inspected source and exact test citations. Missing evidence needs a bounded follow-up. Editable scope requires a separate eligible native Manifest and independent approval.",
    }
    if selection_path is None:
        return {"status": "read_only_evidence", **payload}
    selection = document(inside(run, Path(selection_path)))
    production, tests, context, _, _, parity = selection_facts(
        Path(contract["repository"]["path"]),
        report["baseline_commit"],
        report,
        selection,
        {"max_allowed_files": 8, "max_allowed_test_files": 4},
        [],
    )
    payload.update(
        selection=selection,
        source_reviews=production,
        test_reviews=tests,
        context_reviews=context,
        parity=parity,
    )
    token = digest(payload)
    if preview:
        return {"status": "read_only_proposal_checked", "token": token, **payload}
    file = seal(run, "intake-" + token + ".json", payload)
    return {
        "status": "read_only_proposal_received",
        "receipt": str(file),
        "token": token,
        "allowed_files": [],
        "execution_authorized": False,
    }


def prepare(root, workspace, run_id, investigation, selection):
    run, contract = bound_contract(workspace, run_id)
    original = document(inside(run, run / "patch-apply/patch-edit-manifest.json"))
    selection = document(inside(run, Path(selection)))
    report = inside(run, Path(investigation))
    facts = derive(root, run, contract, original, report, selection)
    payload = {
        "format": FORMAT,
        "run_id": run_id,
        "workspace": str(workspace.resolve()),
        "baseline_commit": facts["baseline_commit"],
        "original": original,
        "selection": selection,
        "investigation": str(report),
        "bindings": facts,
        "allowed_files": [],
        "allowed_test_files": [],
        "execution_authorized": False,
    }
    seal(run, "proposal.json", payload)
    return {
        "status": "awaiting_independent_review",
        "token": digest(payload),
        "allowed_files": [],
    }


def scope_contract(workspace, run_id, post_execution):
    if not post_execution:
        return bound_contract(workspace, run_id)
    run = run_directory(workspace, run_id)
    contract = document(inside(run, run / "repair-cycle-input.json"))
    repo = contract["repository"]
    verify_contract(
        workspace_value=str(workspace),
        run_id=run_id,
        repo_value=repo["path"],
        base_ref=repo["base_ref"],
        allow_post_execution=True,
    )
    return run, contract


def verify(root, workspace, run_id, token, *, producer_state=None):
    run, contract = scope_contract(workspace, run_id, producer_state is not None)
    proposal = document(inside(run, run / "scope-review/proposal.json"))
    require(
        proposal["format"] == FORMAT
        and proposal["run_id"] == run_id
        and proposal["workspace"] == str(workspace.resolve())
        and proposal["baseline_commit"] == contract["repository"]["base_sha"]
        and digest(proposal) == token
        and proposal["allowed_files"] == proposal["allowed_test_files"] == []
        and proposal["execution_authorized"] is False,
        "proposal identity, digest or authority mismatch",
    )
    if proposal.get("origin"):
        from . import scope_resume

        require(proposal["origin"] in (scope_resume.KIND, scope_resume.LEGACY_KIND), "unknown proposal origin")
        bound = scope_resume.facts(root, run, contract, proposal, producer_state=producer_state)
    else:
        bound = derive(
            root,
            run,
            contract,
            proposal["original"],
            proposal["investigation"],
            proposal["selection"],
            producer_state=producer_state,
        )
    require(bound == proposal["bindings"], "proposal evidence drift")
    return proposal


def approve(root, workspace, run_id, token, reviewer, resolution=None):
    proposal = verify(root, workspace, run_id, token)
    run, _ = bound_contract(workspace, run_id)
    decision = None
    if proposal.get("origin"):
        from .scope_resume import reviewer_decision

        require(
            resolution is not None, "provide --resolution with independent findings"
        )
        decision = document(inside(run, Path(resolution)))
        reviewer_decision(proposal, reviewer, decision)
    else:
        current = document(
            inside(
                run_directory(workspace, run_id),
                run_directory(workspace, run_id)
                / "patch-apply/patch-edit-manifest.json",
            )
        )
        require(current == proposal["original"], "source Manifest changed before approval")
    require(
        reviewer.strip()
        and reviewer.strip().casefold()
        != proposal["selection"]["proposer"].strip().casefold(),
        "independent named reviewer required",
    )
    run, _ = bound_contract(workspace, run_id)
    receipt = {
        "format": FORMAT,
        "payload": {k: proposal[k] for k in ("workspace", "run_id", "baseline_commit")},
        "token": token,
        "reviewer": reviewer.strip(),
        "approved_at": now_iso(),
    }
    if decision is not None:
        receipt["resolution"]=decision
    return seal(run, "approved.json", receipt)


def materialize(root, manifest, path, repo, *, producer_state=None):
    receipt = document(path)
    binding = receipt["payload"]
    workspace, run_id = Path(binding["workspace"]), binding["run_id"]
    run, contract = scope_contract(workspace, run_id, producer_state is not None)
    require(
        path.resolve() == inside(run, run / "scope-review/approved.json")
        and repo
        and Path(repo).resolve() == Path(contract["repository"]["path"]).resolve(),
        "wrong receipt or repository",
    )
    proposal = verify(
        root, workspace, run_id, receipt["token"], producer_state=producer_state
    )
    require(
        receipt["format"] == FORMAT
        and binding["baseline_commit"] == proposal["baseline_commit"]
        and receipt["approved_at"]
        and receipt["reviewer"].strip()
        and receipt["reviewer"].strip().casefold()
        != proposal["selection"]["proposer"].strip().casefold(),
        "invalid independent approval",
    )
    if proposal.get("origin"):
        from . import scope_resume

        scope_resume.approved(root, path, repo, producer_state=producer_state)
        original = document(inside(run, run / "scope-review/native-source.json"))
        scope_resume.check_native(
            root, run, contract, proposal, original, path, producer_state=producer_state
        )
    else:
        original=proposal["original"]
    candidate = dict(manifest)
    if (
        candidate.get("schema_version") == "1.1"
        and "artifact_metadata" not in candidate
    ):
        candidate["schema_version"] = "cirrodata.patch-edit-manifest/v2"
    require(
        authority_fields(candidate) == authority_fields(original),
        "regenerated source Manifest drift",
    )
    facts = proposal["bindings"]
    files = [x["path"] for x in facts["source_reviews"]]
    suites = [x["path"] for x in facts["test_reviews"]]
    outputs = sorted(output_paths(facts["test_reviews"]))
    plans = [
        {"test_path": t["path"], **plan}
        for t in facts["test_reviews"]
        for plan in t.get("planned_assertions", [])
    ]
    policy = {
        **original["regression_test_policy"],
        "action": "modify_existing",
        "decision_source": "operator_declared",
        "test_files": suites,
        "expected_output_files": outputs,
        "golden_output": "required" if outputs else "none",
        "validation": "same_test_fail_before_pass_after",
    }
    localization = {}
    if "localization" in manifest:
        group = "localization-" + receipt["token"][:12]
        localization["localization"] = {
            **manifest["localization"],
            "decision": "human_selected",
            "selected_group_id": group,
            "human_selection_required": False,
            "candidate_groups": [
                {
                    "group_id": group,
                    "group_key": "independent_scope_review",
                    "score": 0,
                    "score_gap_from_top": 0,
                    "files": files,
                    "reasons": [receipt["token"]],
                    "authoritative_root_cause": False,
                }
            ],
        }
        if "localization_trace" in manifest:
            trace = manifest["localization_trace"]
            localization["localization_trace"] = {
                **trace,
                "source_symbols": [
                    r for r in trace["source_symbols"] if r["path"] in files
                ],
                "candidate_group_ids": [group],
                "selected_group_id": group,
                "unmapped_required_tests": [],
                "required_test_mappings": [
                    {
                        "test_path": s,
                        "group_ids": [group],
                        "source_files": files,
                        "semantic_identifiers": [],
                        "reasons": ["Independent scope and planned assertion review"],
                    }
                    for s in suites
                ],
            }
    companions = [item["path"] for item in facts["context_reviews"]]
    return {
        **manifest,
        **localization,
        "mode": "patch_manifest",
        "blocked_reasons": [],
        "allowed_files": files,
        "allowed_test_files": suites + outputs,
        "required_tests": suites,
        "regression_test_policy": policy,
        "review_context_files": [
            p
            for p in dict.fromkeys(
                original["review_context_files"]
                + original["allowed_files"]
                + companions
            )
            if p not in files + suites + outputs
        ],
        "reviewed_assertions": plans,
        "reviewed_parity": facts["parity"],
        "reviewed_exceptions": [
            {"test_path": t["path"], **t["planned_exception"]}
            for t in facts["test_reviews"]
            if "planned_exception" in t
        ],
        "scope_proposal_token": receipt["token"],
        "inputs": {
            **manifest["inputs"],
            "localization_review": str(path.resolve()),
            "localization_review_sha256": sha256_file(path),
        },
    }


def check_consumed(root, manifest, path, *, execution_report=None):
    return _check_native_consumption(
        root, manifest, path, execution_report=execution_report
    )


def _check_native_consumption(root, manifest, path, *, execution_report=None, publishing=False):
    binding = document(path)["payload"]
    workspace, run_id = Path(binding["workspace"]), binding["run_id"]
    run, contract = scope_contract(workspace, run_id, execution_report is not None)
    proposal = document(inside(run, run / "scope-review/proposal.json"))
    from . import scope_publication, scope_resume

    producer_state = None
    if execution_report is not None:
        from .scope_execution import pre_apply_state

        producer_state = pre_apply_state(run, contract, manifest, execution_report)
    if proposal.get("origin") == scope_resume.KIND and not publishing:
        scope_publication.require_published(run, manifest, path)
    original = (document(inside(run,run/"scope-review/native-source.json")) if proposal.get("origin") else proposal["original"])
    parent_bindings(run, contract, manifest, path, producer_state=producer_state)
    expected = materialize(
        root,
        original,
        path,
        Path(contract["repository"]["path"]),
        producer_state=producer_state,
    )
    metadata = manifest.get("artifact_metadata", {})
    require(
        metadata.get("run_id") == run_id
        and metadata.get("lineage_status") == "bound"
        and authority_fields(manifest) == authority_fields(expected),
        "consumed scope differs from approved Manifest",
    )
    return expected["reviewed_assertions"]
