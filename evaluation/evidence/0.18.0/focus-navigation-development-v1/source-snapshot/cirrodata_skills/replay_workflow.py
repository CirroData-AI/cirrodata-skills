"""Guide one existing repair run through its authoritative next control-plane step."""
from __future__ import annotations

import json
import shlex
import time
from pathlib import Path

from .qualification import QualificationError, assess_run, document, selected_overlay, validate_document
from .repair_cycle_bootstrap import RUN_ID_PATTERN, atomic_write, now_iso, sha256_file, verify_contract
from .run_status import build_status

AUTOMATED_TARGETS = {
    "cirrodata-investigation-flow", "cirrodata-patch-ready-flow", "patch-executor-preflight",
    "test-runtime-preflight", "patch-executor-verify-flow", "commit-plan-preflight",
    "repo-index", "cirrodata-patch-plan", "cirrodata-context-pack", "spec-change", "apply-patch-plan",
    "candidate-cycle",
}
RUNTIME_OPTIONS = {
    "JAVA_HOME", "REGRESSION_FRAMEWORK_JAR", "RUNTIME_ROOT", "BUILD_FE_ARTIFACT",
    "DEPLOYED_FE_ARTIFACT", "BUILD_BE_ARTIFACT", "DEPLOYED_BE_ARTIFACT", "SOURCE_COMMIT",
    "DEPLOYED_SOURCE_COMMIT", "DEPLOYED_FE_VERSION", "DEPLOYED_BE_VERSION", "FE_START_TIME",
    "BE_START_TIME", "REQUIRE_DEPLOYMENT_PROVENANCE", "TEST_RUNTIME_ARGS",
    "ISSUE_REPRODUCTION_BEFORE", "ISSUE_REPRODUCTION_AFTER", "INDEX_DIR", "COMMIT_MESSAGE",
}


def run_directory(workspace: Path, run_id: str) -> Path:
    if not RUN_ID_PATTERN.fullmatch(run_id):
        raise QualificationError("invalid RUN_ID")
    run = workspace.resolve() / "runs" / run_id
    if run.is_symlink() or not run.resolve().is_relative_to(workspace.resolve()):
        raise QualificationError("run is outside caller workspace")
    return run


def replay_status(root: Path, workspace: Path, run_id: str) -> dict:
    run = run_directory(workspace, run_id)
    contract = document(run / "repair-cycle-input.json")
    verify_contract(workspace_value=str(workspace), run_id=run_id,
                    repo_value=contract["repository"]["path"], base_ref=contract["repository"]["base_ref"],
                    allow_post_execution=True, allow_descendant_head=True)
    status = build_status(workspace, run_id)
    plan = document(run / "patch-plan.json") if (run / "patch-plan.json").is_file() else {}
    branch = plan.get("task", {}).get("target_branch", "")
    baseline = contract["repository"]["base_sha"]
    profiles = document(root / "knowledge-map/branch-capabilities.yaml")["branches"]
    overlays = document(root / "knowledge-map/branch-overlays.yaml")
    matches = [name for name, profile in profiles.items() if baseline == profile["source_commit"]
               or baseline in overlays["branches"].get(name, {}).get("baselines", {})]
    if len(matches) == 1:
        if branch and branch != matches[0]:
            raise QualificationError("plan branch differs from the bound registered baseline; preserve this run and review routing")
        branch = matches[0]
    runtime_file = run / "test-runtime/test-runtime-preflight.json"
    runtime = document(runtime_file) if runtime_file.is_file() else {}
    result = {**status, "runtime": {"status": runtime.get("status", "not_checked"),
        "blocker_codes": runtime.get("blocker_codes", []), "checks": runtime.get("checks", [])},
        "branch": branch, "baseline_commit": contract["repository"]["base_sha"],
        "automatic_mutation_authorized": False,
        "preflight_guidance": "For regression, pass TEST_RUNTIME_ARGS with --check-topology and --expected-runtime-commit; standard suite UDF JARs are checked automatically."}
    if branch:
        result["mapping"] = selected_overlay(root, overlays, branch, result["baseline_commit"])
    return result


def validate_options(options: list[str]) -> None:
    seen = set()
    for option in options:
        key, separator, value = option.partition("=")
        if key in seen or not separator or key not in RUNTIME_OPTIONS or not value or any(char in value for char in "$`;\n\r\x00|&<>"):
            raise QualificationError(f"unsupported or duplicate replay option: {key}")
        seen.add(key)


def configure_runtime(root: Path, workspace: Path, run_id: str, options: list[str], replace: bool = False) -> Path:
    report = replay_status(root, workspace, run_id)
    validate_options(options)
    path = run_directory(workspace, run_id) / "replay-runtime-options.json"
    if path.exists() and not replace:
        raise QualificationError("runtime profile exists; review and explicitly replace it")
    atomic_write(path, {"schema_version": "cirrodata.replay-runtime-options/v1", "run_id": run_id, "baseline_commit": report["baseline_commit"],
                        "make_options": options, "configured_at": now_iso()})
    return path


def advance_arguments(root: Path, workspace: Path, run_id: str, options: list[str]) -> list[str]:
    report = replay_status(root, workspace, run_id)
    if report["status"] != "ready" or report.get("human_token", {}).get("required"):
        raise QualificationError(f"replay requires review: {report['authoritative_stage']}; {report['next_action']}")
    words = shlex.split(report.get("next_command", ""))
    prefix = ["cirrodata-skills", "make", "--workspace", str(workspace.resolve())]
    if words[:4] != prefix or len(words) < 5 or words[4] not in AUTOMATED_TARGETS:
        raise QualificationError("next stage requires its existing explicit operator/Agent entry")
    if words[4] == "candidate-cycle" and "CANDIDATE_CYCLE_ACTION=prepare" not in words:
        raise QualificationError("Candidate generation, repair and finalize use the existing Agent review entry")
    branch = report.get("branch", "")
    if words[4] in {"cirrodata-investigation-flow", "cirrodata-patch-ready-flow", "cirrodata-patch-plan"} and not branch:
        raise QualificationError("baseline is not a unique registered branch; explicitly review branch mapping before planning")
    if branch:
        declared = next((word.split("=", 1)[1] for word in words[5:] if word.startswith("TARGET_BRANCH=")), branch)
        if declared != branch:
            raise QualificationError("next command changes the bound branch")
        words.append(f"TARGET_BRANCH={branch}")
    validate_options(options)
    profile = run_directory(workspace, run_id) / "replay-runtime-options.json"
    saved = {}
    if profile.exists():
        if profile.is_symlink():
            raise QualificationError("runtime profile cannot be a symlink")
        data = validate_document(root, profile, "replay-runtime-options.schema.json")
        if data.get("run_id") != run_id or data.get("baseline_commit") != report.get("baseline_commit"):
            raise QualificationError("runtime profile is not bound to this run baseline")
        validate_options(data["make_options"])
        saved = dict(option.split("=", 1) for option in data["make_options"])
    saved.update(option.split("=", 1) for option in options)
    if words[4] in {"test-runtime-preflight", "patch-executor-verify-flow"}:
        runtime_args = shlex.split(saved.get("TEST_RUNTIME_ARGS", ""))
        expected = report.get("baseline_commit", "")
        declared_commits = []
        for index, value in enumerate(runtime_args):
            if value == "--expected-runtime-commit":
                declared_commits.append(runtime_args[index + 1] if index + 1 < len(runtime_args) else "")
            elif value.startswith("--expected-runtime-commit="):
                declared_commits.append(value.partition("=")[2])
        if declared_commits and declared_commits != [expected]:
            raise QualificationError("runtime commit must occur once and match the bound baseline")
        if not declared_commits:
            runtime_args.extend(["--expected-runtime-commit", expected])
        if "--check-topology" not in runtime_args:
            runtime_args.append("--check-topology")
        saved["TEST_RUNTIME_ARGS"] = shlex.join(runtime_args)
        saved["REQUIRE_DEPLOYMENT_PROVENANCE"] = "1"
    return words[4:] + [f"{key}={value}" for key, value in saved.items()]


def record_advance(workspace: Path, run_id: str, stage: str, returncode: int, started: float, option_count: int = 0) -> None:
    run = run_directory(workspace, run_id)
    event = {"at": now_iso(), "stage": stage, "returncode": returncode,
             "elapsed_seconds": round(time.monotonic() - started, 3), "command_count": 1,
             "explicit_runtime_option_count": option_count}
    with (run / "replay-events.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(event) + "\n")


def explain_run(root: Path, workspace: Path, run_id: str) -> dict:
    run = run_directory(workspace, run_id)
    status = replay_status(root, workspace, run_id)
    reports = {}
    for name, relative in {"plan": "patch-plan.json", "context": "context-pack/context-pack.json",
                           "manifest": "patch-apply/patch-edit-manifest.json", "tests": "selected-tests.json",
                           "planning_failure": "patch-planning-failure.json"}.items():
        path = run / relative
        if path.is_symlink():
            raise QualificationError(f"diagnostic report cannot be a symlink: {relative}")
        if path.is_file():
            reports[name] = {"sha256": sha256_file(path), "data": document(path)}
    context = reports.get("context", {}).get("data", {})
    manifest = reports.get("manifest", {}).get("data", {})
    failure = reports.get("planning_failure", {}).get("data", {})
    if failure and (failure.get("schema_version") != "cirrodata.planning-failure/v1"
                    or failure.get("artifact_metadata", {}).get("run_id") != run_id
                    or failure.get("artifact_metadata", {}).get("lineage_status") != "bound"):
        raise QualificationError("planning failure diagnosis requires bound evidence for this run")
    allowed = set(manifest.get("allowed_files", [])) | set(manifest.get("allowed_test_files", []))
    files = [{**{key: item.get(key) for key in ("path", "score", "source", "reason", "rule_ids", "matched_terms")},
              "editable": item.get("path") in allowed} for item in context.get("context_files", [])]
    return {"run_id": run_id, "branch": status["branch"], "baseline_commit": status["baseline_commit"],
            "mapping": status.get("mapping", {}), "files": files,
            "required_tests": manifest.get("required_tests", []),
            "permission": manifest.get("patch_permission", {}),
            "localization": manifest.get("localization", {}),
            "planning_failure": {key: failure.get(key) for key in ("status", "code", "message", "action")} if failure else {},
            "context_budget": context.get("context_budget", {}),
            "report_hashes": {name: item["sha256"] for name, item in reports.items()},
            "claim": "Read-only explanation of original rule, index scores, selection and test evidence; no edit authorization."}


def diagnose_run(root: Path, workspace: Path, run_id: str) -> dict:
    explanation = explain_run(root, workspace, run_id)
    status = replay_status(root, workspace, run_id)
    missing = [name for name in ("plan", "context", "manifest", "tests")
               if name not in explanation["report_hashes"]]
    decision = explanation.get("localization", {}).get("decision")
    runtime = status.get("runtime", {})
    observations = []
    if explanation.get("planning_failure"):
        observations.append({"category": "planning_blocked", "evidence": explanation["planning_failure"]})
    if runtime.get("blocker_codes"):
        observations.append({"category": "environment_blocked", "evidence": runtime["blocker_codes"]})
    if missing:
        observations.append({"category": "evidence_incomplete", "evidence": missing})
    if decision in {"ambiguous", "insufficient"}:
        observations.append({"category": "scope_" + decision, "evidence": explanation["localization"]})
    return {**explanation, "observations": observations,
            "authoritative_stage": status.get("authoritative_stage"),
            "next_action": status.get("next_action"),
            "automatic_mutation_authorized": False,
            "semantic_correctness": "not_evaluated",
            "claim": "Read-only evidence diagnosis. Scores do not prove root cause; no labels read and no edit authorization granted."}


def qualification_summary(root: Path, workspace: Path, run_ids: list[str]) -> dict:
    rows = []
    for run_id in dict.fromkeys(run_ids):
        run = run_directory(workspace, run_id)
        missing = [name for name in ("patch-plan.json", "repair-cycle-input.json") if not (run / name).is_file()]
        if missing:
            rows.append({"run_id": run_id, "status": "input_blocked", "blocker": "missing " + ", ".join(missing),
                         "next_action": "Use replay status to prepare the bound source/Manifest evidence."})
            continue
        plan = document(run / "patch-plan.json")
        branch = plan.get("task", {}).get("target_branch", "")
        contract = document(run / "repair-cycle-input.json")
        overlay = selected_overlay(root, document(root / "knowledge-map/branch-overlays.yaml"),
                                   branch, contract["repository"]["base_sha"])
        ids = {item["id"] for item in plan.get("candidate_root_causes", [])}
        domains = {item["domain"] for item in overlay["mappings"] if item["rule_id"] in ids}
        runtime_path = run / "test-runtime/test-runtime-preflight.json"
        runtime = document(runtime_path) if runtime_path.is_file() else {}
        for domain in sorted(domains):
            row = {"run_id": run_id, "branch": branch, "domain": domain,
                   "platform": runtime.get("environment", {}).get("platform", "unrecorded"),
                   "baseline_commit": contract["repository"]["base_sha"]}
            try:
                row.update(assess_run(root, workspace, run_id, branch, domain))
                pending = [name for name, value in row["levels"].items() if value != "passed"]
                row["pending_levels"] = pending
                row["next_action"] = f"Complete {pending[0]} using matching source/runtime evidence." if pending else "Observed repair run closed; preserve its evidence and qualification scope."
                row["evidence"] = {relative: sha256_file(run / relative) for relative in (
                    "patch-apply/patch-edit-manifest.json", "test-runtime/test-runtime-preflight.json",
                    "test-runs/test-execution-report.json", "delivery-status/delivery-status.json") if (run / relative).is_file()}
            except QualificationError as exc:
                row.update(status="blocked", blocker=str(exc), next_action="Resolve the recorded qualification gate and reassess this run.")
            rows.append(row)
        if not domains:
            rows.append({"run_id": run_id, "branch": branch, "status": "blocked",
                         "blocker": "no domain mapping for selected rules", "next_action": "Review the explicit branch overlay."})
    return {"rows": rows, "claim": "Observed run qualifications only; rows do not combine into whole-branch support."}
