"""Derive the next safe repair-cycle action from existing run artifacts only."""

from __future__ import annotations

import json
import shlex
from pathlib import Path
from typing import Any


class StatusError(RuntimeError):
    pass


def read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise StatusError(f"cannot read run artifact {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise StatusError(f"run artifact must contain a JSON object: {path}")
    return value


def make_command(workspace: Path, run_id: str, repo: str, base_ref: str, target: str, *values: str) -> str:
    parts = [
        "cirrodata-skills", "make", "--workspace", str(workspace), target,
        f"RUN_ID={run_id}", f"CIRRODATA_REPO={repo}", f"BASE_REF={base_ref}", *values,
    ]
    return " ".join(shlex.quote(part) for part in parts)


def blockers_from(report: dict[str, Any], *keys: str) -> list[str]:
    values: list[str] = []
    for key in keys:
        raw = report.get(key)
        if isinstance(raw, list):
            values.extend(str(item) for item in raw if str(item))
    return values


def candidate_blockers(report: dict[str, Any]) -> list[str]:
    generation = report.get("candidate_generation")
    attempt = generation.get("attempt") if isinstance(generation, dict) else {}
    details = attempt.get("quality_blockers") if isinstance(attempt, dict) else []
    values: list[str] = []
    for item in details if isinstance(details, list) else []:
        if not isinstance(item, dict):
            continue
        category = str(item.get("failure_category") or "unclassified")
        code = str(item.get("code") or "unknown")
        message = str(item.get("message") or "candidate quality blocker")
        values.append(f"{category}/{code}: {message}")
    return values or blockers_from(report, "blockers")


def runtime_make_values(report: dict[str, Any]) -> list[str]:
    """Recover the explicit runtime inputs needed when verification reruns preflight."""
    values: list[str] = []
    environment = report.get("environment") if isinstance(report.get("environment"), dict) else {}
    java_home = str(environment.get("java_home") or "")
    regression_jar = str(environment.get("regression_framework_jar") or "")
    if java_home:
        values.append(f"JAVA_HOME={java_home}")
    if regression_jar:
        values.append(f"REGRESSION_FRAMEWORK_JAR={regression_jar}")

    artifacts = report.get("artifacts") if isinstance(report.get("artifacts"), dict) else {}
    runtime_roots: set[Path] = set()
    for artifact in artifacts.values():
        if not isinstance(artifact, dict):
            continue
        deployed = artifact.get("deployed") if isinstance(artifact.get("deployed"), dict) else {}
        deployed_path = str(deployed.get("resolved_path") or deployed.get("path") or "")
        if not deployed_path:
            continue
        path = Path(deployed_path)
        # Standard Doris deployables live below <runtime-root>/{fe,be}/lib/.
        if len(path.parents) >= 3 and path.parents[1].name in {"fe", "be"}:
            runtime_roots.add(path.parents[2])
    if len(runtime_roots) == 1:
        values.append(f"RUNTIME_ROOT={next(iter(runtime_roots))}")
    return values


def repo_index_matches(workspace: Path, repo: str, baseline: str | None = None) -> bool:
    index_dir = workspace / "repo-index"
    required = ("files.jsonl", "symbols.jsonl", "tests.jsonl", "summary.json")
    if not all((index_dir / name).is_file() for name in required):
        return False
    from .index_binding import validate_index, IndexBindingError
    try:
        validate_index(Path(repo).expanduser().resolve(), index_dir, baseline)
        return True
    except IndexBindingError:
        return False


def patch_permission_status(report: dict[str, Any] | None) -> str:
    if report is None:
        return ""
    permission = report.get("patch_permission")
    if isinstance(permission, dict):
        return str(permission.get("status") or "")
    status = str(report.get("status") or "")
    return status if status in {"patch_allowed", "investigation_only", "blocked", "human_required"} else ""


def patch_permission_blockers(report: dict[str, Any] | None) -> list[str]:
    if report is None:
        return []
    permission = report.get("patch_permission")
    if not isinstance(permission, dict):
        return []
    required = permission.get("required_before_patch")
    return [str(item) for item in required] if isinstance(required, list) else []


def build_status(workspace: Path, run_id: str) -> dict[str, Any]:
    workspace = workspace.expanduser().resolve()
    run_dir = workspace / "runs" / run_id
    contract = read_json(run_dir / "repair-cycle-input.json")
    base = {
        "schema_version": "cirrodata.run-status-output/v1",
        "run_id": run_id,
        "workspace": str(workspace),
        "run_dir": str(run_dir),
        "read_only": True,
        "completed_gates": [],
        "blockers": [],
        "human_token": {"required": False, "kind": "none"},
        "worktree_mutation_allowed": False,
    }
    if contract is None:
        return {
            **base,
            "status": "input_blocked",
            "authoritative_stage": "unbound_inputs",
            "blockers": [f"repair-cycle-input.json is missing for run {run_id}"],
            "next_action": "Create an explicit repair-cycle input contract.",
            "next_command": "cirrodata-skills bootstrap --workspace ... --run-id ... --repo ... --base-ref ... --query ... --evidence ...",
        }
    if contract.get("run_id") != run_id or Path(str(contract.get("workspace") or "")).resolve() != workspace:
        return {
            **base,
            "status": "input_blocked",
            "authoritative_stage": "input_drift",
            "blockers": ["repair-cycle input identity does not match --workspace and --run-id"],
            "next_action": "Correct the explicit workspace/run selection; do not modify the run.",
            "next_command": "",
        }
    repository = contract.get("repository") if isinstance(contract.get("repository"), dict) else {}
    repo = str(repository.get("path") or "")
    base_ref = str(repository.get("base_ref") or "")
    base["repository"] = {"path": repo, "base_ref": base_ref, "recorded_head": repository.get("head_sha", "")}
    completed = ["inputs_bound"]

    paths = {
        "delivery": run_dir / "delivery-status/delivery-status.json",
        "commit": run_dir / "commit-plan/commit-plan.json",
        "verification": run_dir / "patch-verification/patch-verification-report.json",
        "runtime": run_dir / "test-runtime/test-runtime-preflight.json",
        "execution": run_dir / "patch-execution/patch-execution-report.json",
        "candidate_decision_2": run_dir / "agent-patch-loop/attempts/attempt-02-decision.json",
        "candidate_prepared_2": run_dir / "agent-patch-loop/attempts/attempt-02-prepared.json",
        "candidate_decision_1": run_dir / "agent-patch-loop/attempts/attempt-01-decision.json",
        "candidate": run_dir / "agent-patch-loop/loop-state.json",
        "manifest": run_dir / "patch-apply/patch-edit-manifest.json",
        "spec": run_dir / "spec-change/spec-change.json",
        "context": run_dir / "context-pack/context-pack.json",
        "plan": run_dir / "patch-plan.json",
        "planning_failure": run_dir / "patch-planning-failure.json",
        "run_manifest": run_dir / "run-manifest.json",
    }
    reports = {name: read_json(path) for name, path in paths.items()}
    for name, report in reports.items():
        if report is None:
            continue
        metadata = report.get("artifact_metadata")
        artifact_run_id = metadata.get("run_id") if isinstance(metadata, dict) else None
        if artifact_run_id and artifact_run_id != run_id:
            return {
                **base,
                "completed_gates": completed,
                "status": "input_blocked",
                "authoritative_stage": "artifact_identity_drift",
                "next_action": "Stop and inspect the current run artifact identity; do not reuse another run.",
                "next_command": "",
                "blockers": [f"{paths[name].relative_to(run_dir)} belongs to run {artifact_run_id}"],
            }

    if (run_dir / "evidence.yaml").is_file():
        completed.append("evidence_imported")
    for report_name, gate_name in (
        ("plan", "patch_plan_ready"),
        ("context", "context_pack_ready"),
        ("spec", "spec_change_ready"),
        ("manifest", "manifest_ready"),
    ):
        if reports[report_name] is not None:
            completed.append(gate_name)

    delivery = reports["delivery"]
    if delivery is not None:
        completed += ["candidate_reviewed", "patch_executed", "runtime_ready", "tests_verified", "commit_approved"]
        closed = delivery.get("status") == "closed"
        return {
            **base, "completed_gates": completed,
            "status": "closed" if closed else "blocked",
            "authoritative_stage": "delivery",
            "blockers": blockers_from(delivery, "blockers"),
            "next_action": "Run is closed at local delivery." if closed else "Resolve delivery blockers without changing repair evidence.",
            "next_command": "",
        }

    commit = reports["commit"]
    if commit is not None:
        completed += ["candidate_reviewed", "patch_executed", "runtime_ready", "tests_verified"]
        commit_status = str(commit.get("status") or "")
        if commit_status == "committed":
            command = make_command(workspace, run_id, repo, base_ref, "delivery-status")
            return {**base, "completed_gates": completed + ["commit_approved"], "status": "ready", "authoritative_stage": "commit_complete", "next_action": "Record local delivery closure.", "next_command": command, "blockers": []}
        if commit_status == "ready":
            command = make_command(workspace, run_id, repo, base_ref, "commit-plan-execute", "COMMIT_APPROVAL_TOKEN=<reviewed-token>")
            return {**base, "completed_gates": completed, "status": "human_approval_required", "authoritative_stage": "commit_review", "next_action": "Review the verified commit plan and provide its token.", "next_command": command, "human_token": {"required": True, "kind": "commit"}, "blockers": []}
        return {**base, "completed_gates": completed, "status": "blocked", "authoritative_stage": "commit_planning", "next_action": "Resolve commit-plan blockers; do not stage unrelated files.", "next_command": "", "blockers": blockers_from(commit, "blockers")}

    verification = reports["verification"]
    if verification is not None:
        completed += ["candidate_reviewed", "patch_executed"]
        verification_status = str(verification.get("status") or "")
        if verification_status == "issue_verified":
            return {**base, "completed_gates": completed + ["runtime_ready", "tests_verified"], "status": "ready", "authoritative_stage": "verified", "next_action": "Generate the manifest-constrained commit plan.", "next_command": make_command(workspace, run_id, repo, base_ref, "commit-plan-preflight"), "blockers": []}
        if verification_status == "validation_failed":
            rollback = verification.get("rollback") if isinstance(verification.get("rollback"), dict) else {}
            rollback_path = str(rollback.get("patch") or "")
            check_command = ""
            if rollback_path:
                check_command = " ".join(shlex.quote(part) for part in (
                    "git", "-C", repo, "apply", "--check", "-R", rollback_path,
                ))
            return {
                **base,
                "completed_gates": completed + ["runtime_ready"],
                "status": "blocked",
                "authoritative_stage": "verification_failed",
                "next_action": "Review the failed test evidence and check whether the executor rollback patch can be applied; actual rollback still requires explicit human approval.",
                "next_command": check_command,
                "blockers": blockers_from(verification, "errors"),
            }
        classification = "environment_blocked" if verification_status == "environment_blocked" else "blocked"
        return {**base, "completed_gates": completed, "status": classification, "authoritative_stage": "verification", "next_action": "Resolve the reported verification blocker; do not refine source outside a new Candidate cycle.", "next_command": make_command(workspace, run_id, repo, base_ref, "test-runtime-preflight") if classification == "environment_blocked" else "", "blockers": blockers_from(verification, "errors")}

    runtime = reports["runtime"]
    execution = reports["execution"]
    patch_applied = execution is not None and execution.get("status") == "applied"
    if runtime is not None and runtime.get("status") == "ready" and not patch_applied:
        # An early environment check is advisory, not evidence of an approved apply.
        completed.append("runtime_prechecked")
        runtime = None
    if runtime is not None:
        if patch_applied:
            completed += ["candidate_reviewed", "patch_executed"]
        if runtime.get("status") == "ready":
            return {**base, "completed_gates": completed + ["runtime_ready"], "status": "ready", "authoritative_stage": "runtime_ready", "next_action": "Execute exactly the manifest-required tests and verify the patch.", "next_command": make_command(workspace, run_id, repo, base_ref, "patch-executor-verify-flow", *runtime_make_values(runtime)), "blockers": []}
        runtime_errors = blockers_from(runtime, "errors")
        blocker_codes = blockers_from(runtime, "blocker_codes")
        retry_values: list[str] = []
        if any(error.startswith("regression_framework_jar:") for error in runtime_errors):
            retry_values.append("REGRESSION_FRAMEWORK_JAR=<regression-framework-jar>")
        if any(code in {"missing_deployed_artifact", "deployed_artifact_mismatch"} for code in blocker_codes):
            retry_values.append("RUNTIME_ROOT=<deployed-runtime-root>")
        manual_steps: list[str] = []
        if any(code in {"missing_build_artifact", "stale_build"} for code in blocker_codes):
            manual_steps.append("build the affected Doris module")
        if any(code in {"missing_deployed_artifact", "deployed_artifact_mismatch"} for code in blocker_codes):
            manual_steps.append("deploy the matching artifact")
        next_action = "Repair the runtime environment and rerun preflight."
        if manual_steps:
            next_action = "Manually " + " and ".join(manual_steps) + "; then rerun runtime preflight."
        return {
            **base,
            "completed_gates": completed,
            "status": "environment_blocked",
            "authoritative_stage": "runtime",
            "next_action": next_action,
            "next_command": make_command(workspace, run_id, repo, base_ref, "test-runtime-preflight", *retry_values),
            "blockers": runtime_errors + blocker_codes,
        }

    if execution is not None:
        completed.append("candidate_reviewed")
        execution_status = str(execution.get("status") or "")
        if execution_status == "applied":
            return {**base, "completed_gates": completed + ["patch_executed"], "status": "ready", "authoritative_stage": "patch_applied", "next_action": "Check the test runtime before running tests.", "next_command": make_command(workspace, run_id, repo, base_ref, "test-runtime-preflight"), "blockers": []}
        if execution_status == "ready":
            command = make_command(workspace, run_id, repo, base_ref, "patch-executor-apply", "PATCH_INPUT=" + str(run_dir / "candidate/candidate.patch"), "PATCH_EXECUTOR_APPROVAL_TOKEN=<reviewed-token>")
            return {**base, "completed_gates": completed, "status": "human_approval_required", "authoritative_stage": "executor_review", "next_action": "Review the manifest-bound executor plan and provide its token. Worktree mutation remains forbidden until that token is supplied to the executor.", "next_command": command, "human_token": {"required": True, "kind": "executor"}, "worktree_mutation_allowed": False, "blockers": []}
        return {**base, "completed_gates": completed, "status": "blocked", "authoritative_stage": "execution", "next_action": "Follow rollback or failure evidence; do not apply again implicitly.", "next_command": "", "blockers": blockers_from(execution, "errors")}

    candidate = next((reports[name] for name in ("candidate_decision_2", "candidate_prepared_2", "candidate_decision_1", "candidate") if reports[name] is not None), None)
    if candidate is not None:
        next_action = str(candidate.get("next_action") or "")
        attempt = ((candidate.get("candidate_generation") or {}).get("attempt") or {}) if isinstance(candidate.get("candidate_generation"), dict) else {}
        attempt_status = str(attempt.get("status") or candidate.get("status") or "")
        if next_action == "review_executor" or attempt_status == "ready":
            command = make_command(workspace, run_id, repo, base_ref, "patch-executor-preflight", "PATCH_INPUT=" + str(run_dir / "candidate/candidate.patch"))
            return {**base, "completed_gates": completed + ["candidate_generated"], "status": "ready", "authoritative_stage": "candidate_ready", "next_action": "Generate the executor preflight and review its token.", "next_command": command, "blockers": []}
        if next_action == "repair_once":
            return {**base, "completed_gates": completed, "status": "ready", "authoritative_stage": "candidate_repair", "next_action": "Run the single bounded Candidate repair.", "next_command": make_command(workspace, run_id, repo, base_ref, "candidate-cycle", "CANDIDATE_CYCLE_ACTION=repair"), "blockers": candidate_blockers(candidate)}
        if next_action == "terminal_blocked" or attempt_status in {"quality_blocked_terminal", "exhausted"}:
            return {**base, "completed_gates": completed, "status": "blocked", "authoritative_stage": "candidate_blocked", "next_action": "Stop this Candidate cycle and review its failure evidence.", "next_command": "", "blockers": candidate_blockers(candidate)}
        candidate_patch = run_dir / "candidate/candidate.patch"
        if candidate_patch.is_file():
            command = make_command(workspace, run_id, repo, base_ref, "candidate-cycle", "CANDIDATE_CYCLE_ACTION=finalize")
            action = "Finalize the current Candidate artifacts."
        else:
            command = "doris-candidate-patch"
            action = "Invoke the Candidate Patch Skill for this run; it must not edit the Doris worktree."
        return {**base, "completed_gates": completed, "status": "ready", "authoritative_stage": "candidate_generation", "next_action": action, "next_command": command, "blockers": []}

    if reports["manifest"] is not None:
        manifest = reports["manifest"]
        localization = manifest.get("localization") if isinstance(manifest.get("localization"), dict) else {}
        if localization.get("decision") == "ambiguous":
            command = make_command(
                workspace,
                run_id,
                repo,
                base_ref,
                "apply-patch-plan",
                "LOCALIZATION_GROUP=<reviewed-group-id>",
            )
            return {
                **base,
                "completed_gates": completed,
                "status": "blocked",
                "authoritative_stage": "localization_review",
                "next_action": "Review the Manifest candidate groups and select exactly one group ID; do not combine scopes.",
                "next_command": command,
                "blockers": blockers_from(manifest, "blocked_reasons"),
            }
        manifest_mode = str(manifest.get("mode") or "")
        if manifest_mode == 'semantic_review_required':
            return {**base, 'completed_gates': completed, 'status': 'human_approval_required',
                    'authoritative_stage': 'semantic_review',
                    'next_action': 'Prepare source/assertion citations, review the exact token, then regenerate this mapped Manifest. No edits are authorized.',
                    'next_command': 'cirrodata-skills replay review-prepare --workspace ' + str(workspace)
                    + ' --run-id ' + run_id + ' --investigation <run-investigation.json> --selection <run-selection.json>',
                    'worktree_mutation_allowed': False, 'blockers': blockers_from(manifest, 'blocked_reasons')}
        if manifest_mode not in {"patch_manifest", "patch_manifest_for_human_review"}:
            return {
                **base,
                "completed_gates": completed,
                "status": "blocked",
                "authoritative_stage": "manifest_blocked",
                "next_action": "Improve the bounded production-file evidence; do not guess or expand manifest scope.",
                "next_command": "",
                "blockers": blockers_from(manifest, "blocked_reasons"),
            }
        return {**base, "completed_gates": completed, "status": "ready", "authoritative_stage": "manifest_ready", "next_action": "Prepare the bounded Candidate cycle.", "next_command": make_command(workspace, run_id, repo, base_ref, "candidate-cycle", "CANDIDATE_CYCLE_ACTION=prepare"), "blockers": []}

    if reports["run_manifest"] is not None:
        query = str(contract.get("query") or "")
        evidence_entries = contract.get("evidence") if isinstance(contract.get("evidence"), list) else []
        source_evidence = str(evidence_entries[0].get("path") or "") if evidence_entries and isinstance(evidence_entries[0], dict) else ""
        evidence_file = run_dir / "evidence.yaml"
        if not evidence_file.is_file():
            command = make_command(
                workspace, run_id, repo, base_ref, "import-issue-evidence",
                f"QUERY={query}", f"ISSUE_EVIDENCE={source_evidence}",
            )
            stage, action = "evidence_import", "Import the explicitly bound issue evidence."
        elif reports["plan"] is None:
            failure = reports["planning_failure"]
            metadata = (failure or {}).get("artifact_metadata") or {}
            if failure and metadata.get("lineage_status") == "bound" and metadata.get("run_id") == run_id:
                guidance = {}
                if failure.get('code') in {'BRANCH_MAPPING_PENDING', 'BRANCH_SEMANTICS_UNMATCHED', 'BRANCH_PATH_MISSING'}:
                    guidance = {'investigation_guidance': {
                        'read_only': True, 'automatic_execution': False,
                        'command': shlex.join(['cirrodata-skills', 'replay', 'investigation-status',
                                              '--workspace', str(workspace), '--run-id', run_id]),
                        'purpose': 'Verify pending actions, evidence and separate resume hashes before selecting an explicit action; repair remains blocked.'}}
                return {**base, **guidance, "completed_gates": completed, "status": "blocked",
                        "authoritative_stage": "patch_planning", "next_command": "",
                        "next_action": failure.get("action") or "Review the planning failure before retrying.",
                        "blockers": [str(failure.get("code") or "PLANNING_FAILED") + ": " + str(failure.get("message") or "") ]}
            command = make_command(workspace, run_id, repo, base_ref, "cirrodata-patch-plan", f"QUERY={query}")
            stage, action = "patch_planning", "Generate the conservative patch plan."
        elif reports["context"] is None:
            if repo_index_matches(workspace, repo, repository.get('base_sha')):
                command = make_command(workspace, run_id, repo, base_ref, "cirrodata-context-pack", f"QUERY={query}")
                stage, action = "context_pack", "Generate the bounded context pack."
            else:
                command = make_command(workspace, run_id, repo, base_ref, "repo-index")
                stage, action = "repo_index", "Build the workspace repository index required by Context Pack."
        elif patch_permission_status(reports["plan"]) in {"investigation_only", "blocked", "human_required"}:
            investigation_plan = run_dir / "investigation-plan.json"
            permission_blockers = patch_permission_blockers(reports["plan"])
            if investigation_plan.is_file():
                return {
                    **base,
                    "completed_gates": completed + ["investigation_planned"],
                    "status": "blocked",
                    "authoritative_stage": "investigation_required",
                    "next_action": "Collect the missing reproduction evidence listed in investigation-plan.json; source patching remains forbidden.",
                    "next_command": "",
                    "blockers": permission_blockers,
                }
            command = make_command(workspace, run_id, repo, base_ref, "investigation-note")
            stage, action = "investigation_planning", "Generate the investigation plan for the missing pre-patch evidence."
        elif reports["spec"] is None:
            command = make_command(workspace, run_id, repo, base_ref, "spec-change", f"QUERY={query}")
            stage, action = "spec_change", "Generate the spec-change contract."
        else:
            command = make_command(workspace, run_id, repo, base_ref, "apply-patch-plan")
            stage, action = "manifest_generation", "Generate the manifest-constrained patch plan."
        return {
            **base, "completed_gates": completed, "status": "ready", "authoritative_stage": stage,
            "next_action": action, "next_command": command, "blockers": [],
        }

    return {
        **base, "completed_gates": completed, "status": "input_blocked", "authoritative_stage": "inputs_bound",
        "next_action": "Choose investigation or patch-ready flow from the reviewed evidence.",
        "next_command": "",
        "blockers": ["No workflow has been selected; status will not guess evidence completeness."],
    }
