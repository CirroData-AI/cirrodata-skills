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
)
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


def derive(root, run, contract, source, report_path, selection):
    repo, base = (
        Path(contract["repository"]["path"]),
        contract["repository"]["base_sha"],
    )
    report_path = inside(run, Path(report_path))
    version = document(report_path).get("schema_version")
    schema = {
        "cirrodata.localization-investigation/v1": "localization-investigation.schema.json",
        "cirrodata.localization-investigation/v2": "localization-investigation-v2.schema.json",
    }
    require(version in schema, "bound investigation required")
    report = validate_document(root, report_path, schema[version])
    metadata = source["artifact_metadata"]
    require(
        metadata["lineage_status"] == "bound"
        and metadata["run_id"] == report["run_id"] == run.name
        and report["baseline_commit"] == base
        and report["input_sha256"] == sha256_file(run / "repair-cycle-input.json"),
        "scope parents belong to another run or baseline",
    )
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
    refs = {k: sha256_file(inside(run, Path(source["inputs"][k]))) for k in PARENTS}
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
    clues = {
        (x["path"], x["blob_id"])
        for x in report["files"]
        if x["kind"] == "source" and x.get("inspection_status") == "inspected_lexically"
    }
    sources = selection["source_reviews"]
    tests = selection["test_reviews"]
    limit = source["path_selection_policy"]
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
        p = Path(record["path"])
        require(
            (record["path"], record["blob_id"]) in clues
            and (
                record["path"].startswith("be/src/")
                or "/src/main/java/" in record["path"]
                and p.parts[0] == "fe"
            )
            and p.suffix in {".cpp", ".cc", ".c", ".h", ".hpp", ".java"},
            "inspected production blob required",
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
            planned_assertions=bind_planned_assertions(repo, base, item),
        )
        test_reviews.append(record)
    files = [x["path"] for x in production]
    suites = [x["path"] for x in test_reviews]
    outputs = output_paths(test_reviews)
    edits = set(files + suites) | outputs
    require(
        len(set(files)) == len(files)
        and len(set(suites)) == len(suites)
        and len(set(suites) | outputs) <= limit["max_allowed_test_files"]
        and set(files) - set(source["allowed_files"]),
        "duplicate, oversized or previously declared selection",
    )
    require(
        not set(context_paths).intersection(edits), "read-only companion overlaps edits"
    )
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


def verify(root, workspace, run_id, token, *, post_execution=False):
    run, contract = scope_contract(workspace, run_id, post_execution)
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
    bound = derive(
        root,
        run,
        contract,
        proposal["original"],
        proposal["investigation"],
        proposal["selection"],
    )
    require(bound == proposal["bindings"], "proposal evidence drift")
    return proposal


def approve(root, workspace, run_id, token, reviewer):
    proposal = verify(root, workspace, run_id, token)
    current = document(
        inside(
            run_directory(workspace, run_id),
            run_directory(workspace, run_id) / "patch-apply/patch-edit-manifest.json",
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
    return seal(run, "approved.json", receipt)


def materialize(root, manifest, path, repo, *, post_execution=False):
    receipt = document(path)
    binding = receipt["payload"]
    workspace, run_id = Path(binding["workspace"]), binding["run_id"]
    run, contract = scope_contract(workspace, run_id, post_execution)
    require(
        path.resolve() == inside(run, run / "scope-review/approved.json")
        and repo
        and Path(repo).resolve() == Path(contract["repository"]["path"]).resolve(),
        "wrong receipt or repository",
    )
    proposal = verify(
        root, workspace, run_id, receipt["token"], post_execution=post_execution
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
    original = proposal["original"]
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
        for plan in t["planned_assertions"]
    ]
    policy = {
        **original["regression_test_policy"],
        "action": "modify_existing",
        "decision_source": "operator_declared",
        "test_files": suites,
        "expected_output_files": outputs,
        "golden_output": "required",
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
        "scope_proposal_token": receipt["token"],
        "inputs": {
            **manifest["inputs"],
            "localization_review": str(path.resolve()),
            "localization_review_sha256": sha256_file(path),
        },
    }


def check_consumed(root, manifest, path, *, post_execution=False):
    binding = document(path)["payload"]
    workspace, run_id = Path(binding["workspace"]), binding["run_id"]
    run, contract = scope_contract(workspace, run_id, post_execution)
    original = document(inside(run, run / "scope-review/proposal.json"))["original"]
    expected = materialize(
        root,
        original,
        path,
        Path(contract["repository"]["path"]),
        post_execution=post_execution,
    )
    metadata = manifest.get("artifact_metadata", {})
    require(
        metadata.get("run_id") == run_id
        and metadata.get("lineage_status") == "bound"
        and authority_fields(manifest) == authority_fields(expected),
        "consumed scope differs from approved Manifest",
    )
    return expected["reviewed_assertions"]
