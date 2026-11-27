"""Review a single unmapped planning attempt and resume its native producers."""

from __future__ import annotations

from pathlib import Path
import re

from .localization_review import bound_contract, digest, inside
from .qualification import document, safe_file
from .repair_cycle_bootstrap import sha256_file
from . import scope_proposal as scope

LEGACY_KIND = "cirrodata.failed-planner-scope/v1"
KIND = "cirrodata.failed-planner-scope/v2"
MAPPING = {"BRANCH_MAPPING_PENDING", "BRANCH_SEMANTICS_UNMATCHED"}


def report_location(run, contract, path):
    input_root = Path(contract["input_root"])
    if path.is_absolute() and path.is_relative_to(input_root):
        return inside(input_root, path)
    return inside(run, path)


def prepare(root, workspace, run_id, token, report_path, selection, *, preview=False):
    run, contract = bound_contract(workspace, run_id)
    scope.require(
        not (run / "patch-apply/patch-edit-manifest.json").exists(),
        "use the existing native Manifest for normal scope review",
    )
    scope.require(
        isinstance(token, str) and re.fullmatch("[a-f0-9]{64}", token),
        "invalid intake token",
    )
    report_path = report_location(run, contract, Path(report_path))
    selection = inside(run, Path(selection))
    proposal = {
        "format": scope.FORMAT,
        "origin": KIND,
        "intake_token": token,
        "run_id": run_id,
        "workspace": str(workspace.resolve()),
        "baseline_commit": contract["repository"]["base_sha"],
        "investigation": str(report_path),
        "selection_path": str(selection),
        "selection": document(selection),
        "allowed_files": [],
        "allowed_test_files": [],
        "execution_authorized": False,
    }
    proposal["bindings"] = facts(root, run, contract, proposal)
    if preview:
        return {
            "status": "proposal_checked_for_submission",
            "token": digest(proposal),
            "allowed_files": [],
        }
    target = run / "scope-review/proposal.json"
    if target.exists():
        scope.require(
            document(inside(run, target)) == proposal,
            "different proposal already sealed",
        )
    else:
        scope.seal(run, "proposal.json", proposal)
    return {
        "status": "awaiting_independent_review",
        "token": digest(proposal),
        "allowed_files": [],
    }


def facts(root, run, contract, p, *, producer_state=None):
    token = p["intake_token"]
    scope.require(re.fullmatch("[a-f0-9]{64}", token), "invalid intake token")
    intake_path = inside(run, run / "scope-review" / ("intake-" + token + ".json"))
    intake = document(intake_path)
    report_path = report_location(run, contract, Path(p["investigation"]))
    selection = inside(run, Path(p["selection_path"]))
    repo = contract["repository"]
    report = scope.investigation(root, run, contract, report_path)
    scope.require(
        digest(intake) == token
        and intake["format"] == "cirrodata.read-only-scope-intake/v1"
        and intake["selection"] == document(selection) == p["selection"]
        and intake["investigation_sha256"] == sha256_file(report_path)
        and intake["run_id"] == run.name
        and intake["baseline_commit"] == repo["base_sha"]
        and intake["input_sha256"] == report["input_sha256"]
        and intake["budget"] == scope.intake_budget(report)
        and intake["allowed_files"] == intake["allowed_test_files"] == []
        and intake["execution_authorized"] is False,
        "intake, selection or investigation changed",
    )
    failure_path = inside(run, run / "patch-planning-failure.json")
    failure = document(failure_path)
    md = failure["artifact_metadata"]
    manifest_path = inside(run, run / "run-manifest.json")
    native = document(manifest_path)
    state = native["repo"] if producer_state is None else producer_state
    evidence_path = inside(run, run / "evidence.yaml")
    evidence = document(evidence_path)
    parents = md["parent_artifacts"]
    scope.require(
        failure["status"] == "blocked"
        and failure["code"] in MAPPING
        and failure["repository"] == repo["path"]
        and failure["base_ref"] == repo["base_ref"]
        and md["producer"]["name"] == "patch_planner.py"
        and md["artifact_type"] == "planning_failure"
        and md["lineage_status"] == "bound"
        and md["run_id"] == native["run_id"] == run.name
        and md["run_manifest"] == str(manifest_path)
        and native["repo"]["base_sha"] == repo["base_sha"]
        and native["repo"]["path"] == repo["path"]
        and md["repo_state_sha256"] == state["state_sha256"]
        and len(parents) == 1
        and parents[0]["exists"] is True
        and parents[0]["path"] == str(evidence_path)
        and parents[0]["sha256"] == sha256_file(evidence_path)
        and parents[0]["size"] == evidence_path.stat().st_size
        and parents[0].get("run_id") == run.name,
        "missing or changed native failed planning attempt",
    )
    source = evidence["evidence"]
    evidence_root = Path(contract["input_root"])
    for item in source["source_artifacts"]:
        path = Path(item["path"])
        bound = safe_file(evidence_root, path.relative_to(evidence_root).as_posix())
        scope.require(
            sha256_file(bound) == item["sha256"], "original reproduction input changed"
        )
    production, tests, companions, _, _, parity = scope.selection_facts(
        Path(repo["path"]),
        repo["base_sha"],
        report,
        p["selection"],
        {"max_allowed_files": 8, "max_allowed_test_files": 4},
        [],
    )
    # Test/golden order is part of eligibility before requesting a signature.
    from .localization_review import tree_text
    from .reviewed_assertions import check_golden_order
    from .sql_assertion_evidence import golden_path

    for suite in tests:
        if suite.get("planned_assertions"):
            path = suite["path"]
            _, text = tree_text(Path(repo["path"]), repo["base_sha"], path)
            _, output = tree_text(
                Path(repo["path"]), repo["base_sha"], golden_path(path)
            )
            try:
                check_golden_order(text, output)
            except scope.QualificationError as exc:
                raise scope.QualificationError(
                    f"{path}: {exc}. Select an existing straight-line suite "
                    "and its matching golden on this baseline, then submit the revised citations."
                ) from exc
    scope.require(
        [production, tests, companions, parity]
        == [
            intake[k]
            for k in ("source_reviews", "test_reviews", "context_reviews", "parity")
        ],
        "cold intake citations differ",
    )
    if p["origin"] == KIND:
        from .bound_issue_source import declared_task_type

        declared = declared_task_type(Path(p["workspace"]), contract)
        scope.require(
            not declared or failure.get("task_type") == declared,
            "initial planner did not use the versioned input task type; retain the attempt and start a fresh public run",
        )
    return {
        "source_reviews": production,
        "test_reviews": tests,
        "context_reviews": companions,
        "parity": parity,
        "failure_code": failure["code"],
        **({"original_task_type":failure["task_type"]} if p["origin"]==KIND and "task_type" in failure else {}),
        "failure_sha256": sha256_file(failure_path),
        "input_sha256": report["input_sha256"],
        "investigation_sha256": sha256_file(report_path),
        "selection_sha256": sha256_file(selection),
        "intake_sha256": sha256_file(intake_path),
        "evidence_sha256": sha256_file(evidence_path),
        "budget": intake["budget"],
    }


def reviewer_decision(p, reviewer, decision):
    scope.require(
        isinstance(decision, dict)
        and decision.get("reviewer") == reviewer
        and decision.get("approval_token") == digest(p)
        and decision.get("unresolved") == []
        and decision.get("reviewed_source_paths")
        == [r["path"] for r in p["bindings"]["source_reviews"]]
        and decision.get("reviewed_test_paths")
        == [r["path"] for r in p["bindings"]["test_reviews"]]
        and decision.get("files_truncated")
        is p["bindings"]["budget"]["files_truncated"]
        and isinstance(decision.get("reason"), str)
        and len(decision["reason"].strip()) >= 30,
        "independent resolution must bind exact token, source/test scope, truncation and resolved alternatives",
    )


def approved(root, path, repo, *, producer_state=None):
    path = Path(path).resolve()
    receipt = document(path)
    binding = receipt["payload"]
    ws, run_id = Path(binding["workspace"]), binding["run_id"]
    run, contract = scope.scope_contract(ws, run_id, producer_state is not None)
    scope.require(
        path == inside(run, run / "scope-review/approved.json")
        and Path(repo).resolve() == Path(contract["repository"]["path"]).resolve(),
        "wrong review path or repository",
    )
    proposal = scope.verify(
        root, ws, run_id, receipt["token"], producer_state=producer_state
    )
    scope.require(
        proposal.get("origin") in (KIND, LEGACY_KIND)
        and receipt["format"] == scope.FORMAT
        and binding
        == {k: proposal[k] for k in ("workspace", "run_id", "baseline_commit")}
        and receipt["approved_at"]
        and receipt["reviewer"].strip()
        and receipt["reviewer"].strip().casefold()
        != proposal["selection"]["proposer"].strip().casefold(),
        "independent review receipt required",
    )
    reviewer_decision(proposal, receipt["reviewer"], receipt.get("resolution"))
    return run, contract, proposal


def case_mapping(proposal):
    """Project the cold-checked, single-run decision into the planner's native format."""
    bindings = proposal["bindings"]
    return {
        "id": "reviewed-" + proposal["intake_token"][:12],
        "hypothesis": {
            "layer": "case_scope",
            "confidence": "medium",
            "reason": "Independent scope review of this run",
        },
        "production_candidates": bindings["source_reviews"],
        "test_candidates": bindings["test_reviews"],
        "review_context": [row["path"] for row in bindings["context_reviews"]],
    }


def check_native(root, run, contract, proposal, manifest, approval, *, producer_state=None):
    refs = scope.parent_bindings(run, contract, manifest, producer_state=producer_state)
    receipt_path = str(approval.resolve())
    plan = document(Path(manifest["inputs"]["patch_plan"]))
    scope.require(
        plan["inputs"].get("scope_review") == receipt_path
        and plan["inputs"]["source_commit"] == contract["repository"]["base_sha"]
        and plan["task"]["query"] == contract["query"]
        and plan["artifact_metadata"]["run_id"] == run.name
        and plan["artifact_metadata"]["producer"]["name"] == "patch_planner.py"
        and any(
            x["path"] == receipt_path and x.get("sha256") == sha256_file(approval)
            for x in plan["artifact_metadata"]["parent_artifacts"]
        )
        and refs["evidence"] == proposal["bindings"]["evidence_sha256"],
        "native plan must consume this exact case approval and reproduction evidence",
    )
    scope.require(
        manifest["mode"] == "patch_manifest"
        and not manifest["blocked_reasons"]
        and manifest["patch_permission"] == plan["patch_permission"]
        and plan["patch_permission"]["status"] == "patch_allowed"
        and not plan["patch_permission"]["required_before_patch"]
        and manifest["evidence_state"]["status"]
        in {"reproduced", "imported_from_issue"}
        and not manifest["inputs"].get("candidate_patch")
        and not manifest.get("semantic_review"),
        "native planning, reproduction or localization is blocked: "
        + str(manifest["blocked_reasons"]),
    )
    facts = proposal["bindings"]
    files = {r["path"] for r in facts["source_reviews"]}
    suites = {r["path"] for r in facts["test_reviews"]}
    outputs = scope.output_paths(facts["test_reviews"])
    policy = manifest["regression_test_policy"]
    scope.require(
        set(manifest["allowed_files"]) == files
        and set(manifest["required_tests"]) == suites
        and set(policy["expected_output_files"]) == outputs
        and set(policy["test_files"]) == suites
        and policy["action"] == "modify_existing"
        and len(files) <= manifest["path_selection_policy"]["max_allowed_files"]
        and len(suites | outputs)
        <= manifest["path_selection_policy"]["max_allowed_test_files"],
        "native localization or mandatory test policy differs from reviewed scope",
    )
    native_inputs = {
        key: inside(run, Path(manifest["inputs"][key])) for key in scope.PARENTS
    }
    edges = {
        "patch_plan": ("patch_planner.py", ["evidence"]),
        "context_pack": ("context_pack.py", ["patch_plan"]),
        "spec_change": ("spec_change.py", ["patch_plan", "context_pack", "evidence"]),
    }
    for key, (producer, parents) in edges.items():
        metadata = document(native_inputs[key])["artifact_metadata"]
        listed = {r["path"]: r for r in metadata["parent_artifacts"]}
        scope.require(
            metadata["producer"]["name"] == producer
            and metadata["run_id"] == run.name
            and all(
                listed.get(str(native_inputs[parent]), {}).get("sha256") == refs[parent]
                for parent in parents
            ),
            "native " + key + " ancestry differs",
        )
    context = document(native_inputs["context_pack"])
    forbidden = {
        x["path"] for x in context.get("read_only_context", {}).get("files", [])
    }
    forbidden.update(
        x["path"]
        for x in context.get("context_files", [])
        if x.get("source") == "explicit-read-only-context"
    )
    scope.require(
        not forbidden.intersection(files | suites | outputs)
        and not context.get("localization_rules", {}).get("semantic_review_required"),
        "protected context or dedicated review conflicts with case scope",
    )
