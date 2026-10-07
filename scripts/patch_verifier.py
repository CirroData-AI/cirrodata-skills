#!/usr/bin/env python3
"""Verify an applied patch against its manifest, repository state, and required tests."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any, Dict, Iterable, List, Optional, Sequence

try:
    from scripts.artifact_metadata import (
        attach_artifact_metadata,
        atomic_write_json,
        atomic_write_text,
        sha256_file,
        validate_artifact_lineage,
    )
    from scripts.run_manifest import collect_repo_state
    from scripts.validate_artifact_contract import validate_path
except ImportError:
    from artifact_metadata import (  # type: ignore
        attach_artifact_metadata,
        atomic_write_json,
        atomic_write_text,
        sha256_file,
        validate_artifact_lineage,
    )
    from run_manifest import collect_repo_state  # type: ignore
    from validate_artifact_contract import validate_path  # type: ignore


VERSION = "2026-10-06-v3.5-regression-command-binding"
SCHEMA_VERSION = "cirrodata.patch-verification/v3"
MANIFEST_SCHEMA_VERSIONS = {"cirrodata.patch-edit-manifest/v1", "cirrodata.patch-edit-manifest/v2"}
EXECUTION_SCHEMA_VERSION = "cirrodata.patch-execution/v1"
TEST_SCHEMA_VERSIONS = {"cirrodata.test-execution/v1", "cirrodata.test-execution/v2"}
RUNTIME_SCHEMA_VERSION = "cirrodata.test-runtime/v2"


class PatchVerifierError(RuntimeError):
    pass


def read_json_object(path: Path) -> Dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PatchVerifierError(f"cannot read JSON object {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise PatchVerifierError(f"JSON root must be an object: {path}")
    return payload


def normalize_repo_path(raw: Any) -> str:
    value = str(raw or "").strip().replace("\\", "/")
    while value.startswith("./"):
        value = value[2:]
    path = PurePosixPath(value)
    if not value or path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise PatchVerifierError(f"unsafe repository path: {raw!r}")
    return path.as_posix()


def normalized_paths(values: Any, label: str) -> List[str]:
    if not isinstance(values, list):
        raise PatchVerifierError(f"{label} must be an array")
    result: List[str] = []
    for value in values:
        if not isinstance(value, str):
            raise PatchVerifierError(f"{label} entries must be strings")
        path = normalize_repo_path(value)
        if path not in result:
            result.append(path)
    return result


def artifact_run_id(payload: Dict[str, Any], label: str) -> str:
    metadata = payload.get("artifact_metadata")
    errors = validate_artifact_lineage(metadata)
    if errors:
        raise PatchVerifierError(f"{label} lineage invalid: {'; '.join(errors)}")
    if not isinstance(metadata, dict) or metadata.get("lineage_status") != "bound":
        raise PatchVerifierError(f"{label} must be bound to a run manifest")
    return str(metadata.get("run_id") or "")


def environment_failure(test_report: Dict[str, Any]) -> bool:
    failure_types = (test_report.get("summary") or {}).get("failure_types") or {}
    tokens: List[str] = []
    if isinstance(failure_types, dict):
        tokens.extend(str(key).lower() for key, count in failure_types.items() if count)
    for result in test_report.get("results") or []:
        if not isinstance(result, dict):
            continue
        summary = result.get("failure_summary") or {}
        tokens.append(str(summary.get("type") or "").lower())
    return any(
        marker in token
        for token in tokens
        for marker in ("environment", "external_dependency", "connection", "dependency_setup", "toolchain")
    )


def current_file_hashes(repo: Path, paths: Iterable[str]) -> List[Dict[str, Any]]:
    snapshots: List[Dict[str, Any]] = []
    for rel in paths:
        target = repo / rel
        snapshots.append({
            "path": rel,
            "exists": target.is_file() and not target.is_symlink(),
            "sha256": sha256_file(target) if target.is_file() and not target.is_symlink() else "",
        })
    return snapshots


def worktree_status_paths(repo: Path) -> List[str]:
    proc = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain=v1", "-z", "--untracked-files=all"],
        text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if proc.returncode != 0:
        raise PatchVerifierError(proc.stderr.strip() or "cannot inspect repository status")
    paths: List[str] = []
    for record in proc.stdout.split("\0"):
        if not record:
            continue
        value = record[3:] if len(record) > 3 else record
        path = normalize_repo_path(value)
        if path not in paths:
            paths.append(path)
    return paths


def accepted_compatibility_drift(
    repo: Path,
    execution: Dict[str, Any],
    patch_paths: Sequence[str],
    declaration: Optional[Dict[str, Any]],
) -> tuple[bool, Dict[str, Any]]:
    """Validate an exact, human-declared compatibility-only worktree delta."""
    result: Dict[str, Any] = {"status": "not_declared", "reviewer": "", "entries": [], "errors": []}
    if declaration is None:
        return False, result
    if declaration.get("schema_version") != "cirrodata.repository-drift-declaration/v1":
        result["errors"].append("unsupported declaration schema_version")
        return False, result
    reviewer = str(declaration.get("reviewer") or "").strip()
    entries = declaration.get("entries")
    if not reviewer or not isinstance(entries, list) or not entries:
        result["errors"].append("declaration requires reviewer and non-empty entries")
        return False, result
    result["reviewer"] = reviewer

    expected_items = (execution.get("repository") or {}).get("post_worktree")
    if not isinstance(expected_items, list):
        result["errors"].append("execution report lacks post_worktree snapshots")
        return False, result
    expected = {
        normalize_repo_path(item.get("path")): str(item.get("sha256") or "")
        for item in expected_items if isinstance(item, dict) and item.get("path")
    }
    declared: Dict[str, Dict[str, str]] = {}
    base_ref = str((execution.get("repository") or {}).get("base_ref") or "")
    for item in entries:
        if not isinstance(item, dict):
            result["errors"].append("declaration entries must be objects")
            continue
        try:
            path = normalize_repo_path(item.get("path"))
        except PatchVerifierError as exc:
            result["errors"].append(str(exc))
            continue
        entry = {
            "path": path,
            "disposition": str(item.get("disposition") or ""),
            "expected_sha256": str(item.get("expected_sha256") or ""),
            "current_sha256": str(item.get("current_sha256") or ""),
            "reason": str(item.get("reason") or "").strip(),
        }
        if path in patch_paths:
            result["errors"].append(f"declared path overlaps Candidate patch: {path}")
        if entry["disposition"] != "declared_compatibility_change":
            result["errors"].append(f"invalid disposition for {path}")
        if not entry["reason"]:
            result["errors"].append(f"missing reason for {path}")
        for key in ("expected_sha256", "current_sha256"):
            digest = entry[key]
            if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
                result["errors"].append(f"invalid {key} for {path}")
        if path in expected and expected[path] != entry["expected_sha256"]:
            result["errors"].append(f"expected hash is not bound to executor snapshot: {path}")
        elif path not in expected:
            baseline = subprocess.run(
                ["git", "-C", str(repo), "show", f"{base_ref}:{path}"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            baseline_sha = hashlib.sha256(baseline.stdout).hexdigest() if baseline.returncode == 0 else ""
            if baseline_sha != entry["expected_sha256"]:
                result["errors"].append(f"expected hash is not bound to executor base: {path}")
        declared[path] = entry
        result["entries"].append(entry)

    current_paths = worktree_status_paths(repo)
    current = {item["path"]: item["sha256"] for item in current_file_hashes(repo, current_paths)}
    allowed_paths = set(expected) | set(declared)
    unexpected = sorted(set(current) - allowed_paths)
    missing = sorted(set(expected) - set(current))
    changed_existing = sorted(
        path for path, digest in expected.items()
        if path in current and path not in declared and current[path] != digest
    )
    declared_mismatches = sorted(
        path for path, item in declared.items()
        if current.get(path) != item["current_sha256"]
    )
    if unexpected:
        result["errors"].append("undeclared worktree paths: " + ", ".join(unexpected))
    if missing:
        result["errors"].append("executor worktree paths disappeared: " + ", ".join(missing))
    if changed_existing:
        result["errors"].append("undeclared hash changes: " + ", ".join(changed_existing))
    if declared_mismatches:
        result["errors"].append("declared current hash mismatch: " + ", ".join(declared_mismatches))
    result["status"] = "accepted" if not result["errors"] else "rejected"
    return not result["errors"], result


def build_report(
    *,
    repo: Path,
    manifest: Dict[str, Any],
    execution: Dict[str, Any],
    runtime_report: Dict[str, Any],
    test_report: Dict[str, Any],
    drift_declaration: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    errors: List[str] = []
    checks: List[Dict[str, Any]] = []

    def record(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "status": "pass" if passed else "failure", "detail": detail})
        if not passed:
            errors.append(f"{name}: {detail}")

    try:
        if manifest.get("schema_version") not in MANIFEST_SCHEMA_VERSIONS:
            raise PatchVerifierError(f"manifest schema_version must be one of {sorted(MANIFEST_SCHEMA_VERSIONS)}")
        if execution.get("schema_version") != EXECUTION_SCHEMA_VERSION:
            raise PatchVerifierError(f"execution schema_version must be {EXECUTION_SCHEMA_VERSION}")
        if test_report.get("schema_version") not in TEST_SCHEMA_VERSIONS:
            raise PatchVerifierError(f"test report schema_version must be one of {sorted(TEST_SCHEMA_VERSIONS)}")
        if runtime_report.get("schema_version") != RUNTIME_SCHEMA_VERSION:
            raise PatchVerifierError(f"runtime report schema_version must be {RUNTIME_SCHEMA_VERSION}")
        run_ids = {
            artifact_run_id(manifest, "manifest"),
            artifact_run_id(execution, "execution report"),
            artifact_run_id(runtime_report, "runtime report"),
            artifact_run_id(test_report, "test report"),
        }
        record("artifact_run_binding", len(run_ids) == 1 and "" not in run_ids, f"run_ids={sorted(run_ids)}")
    except PatchVerifierError as exc:
        record("artifact_contract", False, str(exc))

    execution_ready = (
        execution.get("status") == "applied"
        and execution.get("execute_requested") is True
        and (execution.get("approval") or {}).get("matched") is True
        and not execution.get("errors")
    )
    record("patch_execution_applied", execution_ready, f"status={execution.get('status')}")

    execution_repo = Path(str((execution.get("repository") or {}).get("path") or "")).expanduser().resolve()
    runtime_repo = Path(str(runtime_report.get("repository") or "")).expanduser().resolve()
    test_repo = Path(str(test_report.get("repo_dir") or "")).expanduser().resolve()
    record(
        "repository_binding",
        execution_repo == repo and runtime_repo == repo and test_repo == repo,
        f"expected={repo}, execution={execution_repo}, runtime={runtime_repo}, tests={test_repo}",
    )

    required_tests: List[str] = []
    patch_paths: List[str] = []
    try:
        required_tests = normalized_paths(manifest.get("required_tests"), "manifest.required_tests")
        patch_paths = normalized_paths((execution.get("patch") or {}).get("paths"), "execution.patch.paths")
        manifest_allowed = normalized_paths(manifest.get("allowed_files"), "manifest.allowed_files")
        manifest_allowed += normalized_paths(manifest.get("allowed_test_files"), "manifest.allowed_test_files")
        record("patch_scope", set(patch_paths).issubset(set(manifest_allowed)), f"patch_paths={patch_paths}")
        record("required_tests_present", bool(required_tests), f"required_tests={required_tests}")
    except PatchVerifierError as exc:
        record("manifest_scope", False, str(exc))

    runtime_scope_paths: List[str] = []
    try:
        runtime_scope_paths = normalized_paths((runtime_report.get("patch_scope") or {}).get("paths"), "runtime.patch_scope.paths")
        record("runtime_patch_scope", set(runtime_scope_paths) == set(patch_paths), f"runtime={runtime_scope_paths}, patch={patch_paths}")
    except PatchVerifierError as exc:
        record("runtime_patch_scope", False, str(exc))
    runtime_ready = (
        runtime_report.get("status") == "ready"
        and (runtime_report.get("decision") or {}).get("can_execute_required_tests") is True
        and not runtime_report.get("errors")
        and not runtime_report.get("blocker_codes")
    )
    record("runtime_preflight_ready", runtime_ready, f"status={runtime_report.get('status')}, blockers={runtime_report.get('blocker_codes') or []}")
    expected_modules = sorted({module for module, prefix in {"fe": "fe/", "be": "be/"}.items() if any(path.startswith(prefix) for path in patch_paths)})
    runtime_modules = sorted(str(module) for module in (runtime_report.get("patch_scope") or {}).get("modules") or [])
    artifacts = runtime_report.get("artifacts") if isinstance(runtime_report.get("artifacts"), dict) else {}
    artifact_failures = [
        module for module in expected_modules
        if not isinstance(artifacts.get(module), dict)
        or not artifacts[module].get("hash_match")
        or not artifacts[module].get("fresh")
    ]
    record(
        "runtime_artifact_provenance",
        runtime_modules == expected_modules and not artifact_failures,
        f"expected_modules={expected_modules}, runtime_modules={runtime_modules}, failures={artifact_failures}",
    )

    expected_after = {
        str(item.get("path") or ""): str(item.get("sha256") or "")
        for item in execution.get("after") or []
        if isinstance(item, dict)
    }
    current_after = current_file_hashes(repo, patch_paths)
    hash_mismatches = [
        item["path"] for item in current_after
        if not item["exists"] or not expected_after.get(item["path"]) or item["sha256"] != expected_after[item["path"]]
    ]
    record("applied_file_hashes", not hash_mismatches, f"mismatches={hash_mismatches}")

    expected_state = str((execution.get("repository") or {}).get("post_state_sha256") or "")
    actual_state = ""
    try:
        base_ref = str((execution.get("repository") or {}).get("base_ref") or "")
        if not base_ref:
            raise PatchVerifierError("execution.repository.base_ref is missing")
        actual_state = str(collect_repo_state(str(repo), base_ref).get("state_sha256") or "")
    except Exception as exc:
        record("repository_state", False, str(exc))

    compatibility_drift: Dict[str, Any] = {"status": "not_declared", "reviewer": "", "entries": [], "errors": []}
    if actual_state:
        state_matches = bool(expected_state) and actual_state == expected_state
        drift_accepted = False
        if not state_matches:
            try:
                drift_accepted, compatibility_drift = accepted_compatibility_drift(
                    repo, execution, patch_paths, drift_declaration
                )
            except Exception as exc:
                compatibility_drift = {
                    "status": "rejected", "reviewer": "", "entries": [], "errors": [str(exc)]
                }
        record(
            "repository_state",
            state_matches or drift_accepted,
            f"expected={expected_state}, actual={actual_state}, compatibility_drift={compatibility_drift['status']}",
        )

    results = test_report.get("results") if isinstance(test_report.get("results"), list) else []
    observed = [normalize_repo_path(item.get("path")) for item in results if isinstance(item, dict) and item.get("path")]
    invalid_roles = [
        str(item.get("path") or "") for item in results
        if test_report.get("schema_version") == "cirrodata.test-execution/v2"
        and isinstance(item, dict) and item.get("role") != "required_test"
    ]
    duplicate_tests = sorted({path for path in observed if observed.count(path) > 1})
    unexpected_tests = sorted(set(observed) - set(required_tests))
    missing_tests = sorted(set(required_tests) - set(observed))
    valid_test_subset = not duplicate_tests and not unexpected_tests and not invalid_roles
    exact_tests = valid_test_subset and not missing_tests and len(observed) == len(required_tests)
    record(
        "required_test_set",
        valid_test_subset,
        f"required={required_tests}, observed={observed}, unexpected={unexpected_tests}, duplicates={duplicate_tests}, invalid_roles={invalid_roles}",
    )
    record("required_test_completion", exact_tests, f"missing={missing_tests}")

    summary = test_report.get("summary") if isinstance(test_report.get("summary"), dict) else {}
    result_failures = [
        str(item.get("path") or "") for item in results
        if isinstance(item, dict) and item.get("status") != "passed"
    ]
    tests_passed = (
        test_report.get("dry_run") is False
        and not test_report.get("preflight_only", False)
        and summary.get("status") == "passed"
        and int(summary.get("total_executed") or 0) == len(required_tests)
        and not result_failures
        and exact_tests
    )
    record("required_tests_passed", tests_passed, f"summary={summary.get('status')}, failures={result_failures}")

    reproduction = test_report.get("issue_reproduction") if isinstance(test_report.get("issue_reproduction"), dict) else {}
    before = reproduction.get("before") if isinstance(reproduction.get("before"), dict) else {}
    after = reproduction.get("after") if isinstance(reproduction.get("after"), dict) else {}
    reproduction_provided = reproduction.get("status") == "captured"
    reproduction_sources = {
        str(observation.get("source") or "") for observation in (before, after) if observation.get("source")
    }
    parent_paths = {
        str(item.get("path") or "")
        for item in ((test_report.get("artifact_metadata") or {}).get("parent_artifacts") or [])
        if isinstance(item, dict) and item.get("exists") is True
    }
    parent_hashes = {
        str(item.get("path") or ""): str(item.get("sha256") or "")
        for item in ((test_report.get("artifact_metadata") or {}).get("parent_artifacts") or [])
        if isinstance(item, dict) and item.get("exists") is True
    }
    reproduction_bound = reproduction_provided and len(reproduction_sources) == 2 and reproduction_sources.issubset(parent_paths)
    same_case = bool(reproduction.get("case_id")) and reproduction.get("case_id") == before.get("case_id") == after.get("case_id")
    before_reproduced = before.get("phase") == "before" and before.get("status") == "reproduced"
    after_resolved = after.get("phase") == "after" and after.get("status") == "resolved"
    evidence_complete = all(
        observation.get(key)
        for observation in (before, after)
        for key in ("command", "expected", "actual", "evidence_refs", "source")
    ) if reproduction_provided else False
    issue_reproduction_verified = reproduction_bound and same_case and before_reproduced and after_resolved and evidence_complete
    reproduction_environment_blocked = any(
        observation.get("status") == "environment_blocked" for observation in (before, after)
    )
    reproduction_failed = reproduction_provided and not issue_reproduction_verified and not reproduction_environment_blocked
    checks.append({
        "name": "issue_reproduction",
        "status": "pass" if issue_reproduction_verified else ("not_run" if not reproduction_provided else "failure"),
        "detail": (
            f"case_id={reproduction.get('case_id')}, before={before.get('status')}, after={after.get('status')}, "
            f"evidence_complete={evidence_complete}"
        ),
    })
    if reproduction_provided:
        record(
            "reproduction_input_binding",
            reproduction_bound,
            f"sources={sorted(reproduction_sources)}, bound_parents={sorted(reproduction_sources & parent_paths)}",
        )

    regression_policy = manifest.get("regression_test_policy") if isinstance(manifest.get("regression_test_policy"), dict) else {}
    regression_action = str(regression_policy.get("action") or "")
    if regression_action in {"modify_existing", "create_new"}:
        regression_targets = normalized_paths(
            regression_policy.get("test_files", []), "manifest.regression_test_policy.test_files"
        )
        record(
            "regression_test_patch",
            bool(regression_targets) and set(regression_targets).issubset(set(patch_paths)),
            f"action={regression_action}, targets={regression_targets}, patch_paths={patch_paths}",
        )
        lifecycle = test_report.get("regression_lifecycle") if isinstance(test_report.get("regression_lifecycle"), dict) else {}
        lifecycle_before = lifecycle.get("before") if isinstance(lifecycle.get("before"), dict) else {}
        lifecycle_after = lifecycle.get("after") if isinstance(lifecycle.get("after"), dict) else {}
        lifecycle_path = str(lifecycle.get("test_path") or "")
        lifecycle_sources = {
            str(item.get("source") or "") for item in (lifecycle_before, lifecycle_after) if item.get("source")
        }
        lifecycle_logs = {
            str(item.get("log_path") or "") for item in (lifecycle_before, lifecycle_after) if item.get("log_path")
        }
        result_for_test = next(
            (item for item in results if isinstance(item, dict) and item.get("path") == lifecycle_path), {}
        )
        lifecycle_command = str(lifecycle.get("command") or "")
        reproduction_commands = {
            str(item.get("command") or "")
            for item in (before, after)
            if isinstance(item, dict)
        }
        execution_repository = execution.get("repository") or {}
        accepted_base_refs = {
            str(execution_repository.get(key) or "")
            for key in ("base_ref", "head_sha")
            if execution_repository.get(key)
        }
        lifecycle_valid = (
            lifecycle.get("status") == "captured"
            and lifecycle_path in regression_targets
            and lifecycle_path in required_tests
            and lifecycle_before.get("status") == "failed"
            and lifecycle_after.get("status") == "passed"
            # The frozen before/after command may intentionally select a broader
            # suite than the control-plane rerun. Bind it to both reproduction
            # observations instead of requiring byte-for-byte equality with the
            # selector's normalized command.
            and bool(lifecycle_command)
            and reproduction_commands == {lifecycle_command}
            and result_for_test.get("status") == "passed"
            # A reproduction may freeze the resolved commit while the executor
            # records the symbolic branch name. Both identify the same base when
            # the resolved commit equals the executor's pre-apply HEAD.
            and str(lifecycle.get("base_ref") or "") in accepted_base_refs
            and lifecycle.get("candidate_patch_sha256") == (execution.get("patch") or {}).get("sha256")
            and len(lifecycle_sources) == 2
            and lifecycle_sources.issubset(parent_paths)
            and len(lifecycle_logs) == 2
            and lifecycle_logs.issubset(parent_paths)
            and all(
                len(str(item.get("log_sha256") or "")) == 64
                and parent_hashes.get(str(item.get("log_path") or "")) == item.get("log_sha256")
                for item in (lifecycle_before, lifecycle_after)
            )
        )
        record(
            "regression_test_fail_before_pass_after",
            lifecycle_valid,
            (
                f"path={lifecycle_path}, before={lifecycle_before.get('status')}, "
                f"after={lifecycle_after.get('status')}, frozen_command={lifecycle_command}, "
                f"control_command={result_for_test.get('command')}"
            ),
        )

    check_failures = {item["name"] for item in checks if item["status"] == "failure"}
    contract_failures = {
        "artifact_contract",
        "artifact_run_binding",
        "patch_execution_applied",
        "repository_binding",
        "manifest_scope",
        "patch_scope",
        "required_tests_present",
        "required_test_set",
        "reproduction_input_binding",
        "runtime_patch_scope",
    }
    environment_checks = {"runtime_preflight_ready", "runtime_artifact_provenance"}
    drifted = bool({"applied_file_hashes", "repository_state"} & check_failures)
    contract_verified = not errors
    if contract_verified and issue_reproduction_verified:
        status = "issue_verified"
    elif contract_verified and not reproduction_provided:
        status = "contractually_verified"
    elif contract_verified and reproduction_environment_blocked:
        status = "environment_blocked"
    elif contract_verified and reproduction_failed:
        status = "validation_failed"
    elif contract_failures & check_failures:
        status = "blocked"
    elif drifted:
        status = "repository_drifted"
    elif environment_checks & check_failures:
        status = "environment_blocked"
    elif "required_tests_passed" in check_failures and environment_failure(test_report):
        status = "environment_blocked"
    elif "required_tests_passed" in check_failures and exact_tests:
        status = "validation_failed"
    else:
        status = "blocked"

    return {
        "verifier_version": VERSION,
        "status": status,
        "repository": {
            "path": str(repo),
            "base_ref": str((execution.get("repository") or {}).get("base_ref") or ""),
            "expected_state_sha256": expected_state,
            "actual_state_sha256": actual_state,
        },
        "inputs": {},
        "checks": checks,
        "required_tests": required_tests,
        "observed_tests": observed,
        "issue_reproduction": reproduction,
        "file_snapshots": current_after,
        "compatibility_drift": compatibility_drift,
        "decision": {
            "contract_verified": contract_verified,
            "issue_reproduction_verified": issue_reproduction_verified,
            "patch_verified": status == "issue_verified",
            "commit_allowed": status == "issue_verified",
            "human_review_required": status != "issue_verified",
            "next_action": (
                "Required tests and issue before/after reproduction are verified; human commit review may proceed."
                if status == "issue_verified"
                else "Required tests passed, but issue reproduction is not bound; do not create a commit plan."
                if status == "contractually_verified"
                else (
                    "Provide the required runtime and execute the missing manifest tests; do not change production code."
                    if status == "environment_blocked"
                    else "Review failed checks; use the executor rollback artifact if the patch must be reverted."
                )
            ),
        },
        "rollback": execution.get("rollback") if isinstance(execution.get("rollback"), dict) else {},
        "errors": errors,
    }


def render_markdown(report: Dict[str, Any]) -> str:
    lines = [
        "# Post-Patch Verification",
        "",
        f"- Status: `{report.get('status')}`",
        f"- Repository: `{(report.get('repository') or {}).get('path', '')}`",
        f"- Patch verified: `{str((report.get('decision') or {}).get('patch_verified', False)).lower()}`",
        f"- Contract verified: `{str((report.get('decision') or {}).get('contract_verified', False)).lower()}`",
        "",
        "## Checks",
        "",
    ]
    lines.extend(f"- `{item['status']}` {item['name']}: {item['detail']}" for item in report.get("checks", []))
    lines += ["", "## Required Tests", ""]
    lines.extend(f"- `{path}`" for path in report.get("required_tests", []))
    if report.get("errors"):
        lines += ["", "## Errors", ""]
        lines.extend(f"- {error}" for error in report["errors"])
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify an applied patch and its exact required-test execution contract.")
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--manifest", required=False, default=".skill-runs/patch-apply/patch-edit-manifest.json")
    parser.add_argument("--execution-report", required=False, default=".skill-runs/patch-execution/patch-execution-report.json")
    parser.add_argument("--test-runtime-report", required=False, default=".skill-runs/test-runtime/test-runtime-preflight.json")
    parser.add_argument("--test-execution-report", required=False, default=".skill-runs/test-runs/test-execution-report.json")
    parser.add_argument("--repository-drift-declaration", default="")
    parser.add_argument("--output-dir", default=".skill-runs/patch-verification")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    output_dir = Path(args.output_dir).expanduser().resolve()
    report_path = output_dir / "patch-verification-report.json"
    markdown_path = output_dir / "patch-verification-report.md"
    if not args.force and (report_path.exists() or markdown_path.exists()):
        print(f"ERROR: output exists, pass --force to overwrite: {report_path}", file=sys.stderr)
        return 2
    try:
        repo = Path(args.repo_dir).expanduser().resolve()
        if not repo.is_dir():
            raise PatchVerifierError(f"repository directory does not exist: {repo}")
        manifest_path = Path(args.manifest).expanduser().resolve()
        execution_path = Path(args.execution_report).expanduser().resolve()
        runtime_path = Path(args.test_runtime_report).expanduser().resolve()
        test_path = Path(args.test_execution_report).expanduser().resolve()
        drift_path = Path(args.repository_drift_declaration).expanduser().resolve() if args.repository_drift_declaration else None
        if drift_path:
            validation = validate_path(drift_path, Path(__file__).resolve().parents[1] / "schemas")
            if validation["status"] != "pass":
                raise PatchVerifierError(
                    "repository drift declaration failed schema validation: " + "; ".join(validation["errors"])
                )
        report = build_report(
            repo=repo,
            manifest=read_json_object(manifest_path),
            execution=read_json_object(execution_path),
            runtime_report=read_json_object(runtime_path),
            test_report=read_json_object(test_path),
            drift_declaration=read_json_object(drift_path) if drift_path else None,
        )
        report["inputs"] = {
            "manifest": str(manifest_path),
            "execution_report": str(execution_path),
            "test_runtime_report": str(runtime_path),
            "test_execution_report": str(test_path),
            "repository_drift_declaration": str(drift_path) if drift_path else "",
        }
        report = attach_artifact_metadata(
            report,
            schema_version=SCHEMA_VERSION,
            artifact_type="patch_verification",
            producer_name="patch_verifier.py",
            producer_version=VERSION,
            output_path=report_path,
            parent_paths=[
                str(manifest_path), str(execution_path), str(runtime_path), str(test_path),
                *([str(drift_path)] if drift_path else []),
            ],
        )
        atomic_write_json(report_path, report)
        atomic_write_text(markdown_path, render_markdown(report))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Patch verification status: {report['status']}")
    print(f"JSON report written to: {report_path}")
    print(f"Markdown report written to: {markdown_path}")
    for error in report.get("errors", []):
        print(f"ERROR: {error}", file=sys.stderr)
    return 0 if report["status"] in {"issue_verified", "contractually_verified"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
