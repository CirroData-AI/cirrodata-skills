#!/usr/bin/env python3
"""Apply a unified diff only when a bound patch-edit manifest authorizes every path."""
from __future__ import annotations

import argparse
import hashlib
import json
import shlex
import stat
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

try:
    from scripts.artifact_metadata import (
        attach_artifact_metadata,
        atomic_write_json,
        atomic_write_text,
        sha256_file,
        validate_artifact_lineage,
    )
    from scripts.run_manifest import collect_repo_state, create_or_refresh_manifest
except ImportError:
    from artifact_metadata import (  # type: ignore
        attach_artifact_metadata,
        atomic_write_json,
        atomic_write_text,
        sha256_file,
        validate_artifact_lineage,
    )
    from run_manifest import collect_repo_state, create_or_refresh_manifest  # type: ignore


VERSION = "2026-10-27-v1.10-consumed-semantic-review"
SCHEMA_VERSION = "cirrodata.patch-execution/v1"
MANIFEST_SCHEMA_VERSIONS = {"cirrodata.patch-edit-manifest/v1", "cirrodata.patch-edit-manifest/v2"}
ALLOWED_PERMISSION_STATUSES = {"patch_allowed", "allowed", "ready"}
HARD_FORBIDDEN_PREFIXES = (".git", ".gitmodules", ".skill-runs", ".generated")
UNSUPPORTED_PATCH_MARKERS = (
    "GIT binary patch",
    "Binary files ",
    "deleted file mode ",
    "rename from ",
    "rename to ",
    "copy from ",
    "copy to ",
    "old mode ",
    "new mode ",
)


class PatchExecutorError(RuntimeError):
    pass


def read_json_object(path: Path) -> Dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PatchExecutorError(f"cannot read JSON object {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise PatchExecutorError(f"JSON root must be an object: {path}")
    return payload


def normalize_repo_path(raw: str) -> str:
    value = str(raw or "").strip().replace("\\", "/")
    while value.startswith("./"):
        value = value[2:]
    path = PurePosixPath(value)
    if not value or path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise PatchExecutorError(f"unsafe repository path: {raw!r}")
    normalized = path.as_posix()
    lowered = normalized.casefold()
    if any(lowered == prefix or lowered.startswith(prefix + "/") for prefix in HARD_FORBIDDEN_PREFIXES):
        raise PatchExecutorError(f"hard-forbidden repository path: {normalized}")
    if any(character in normalized for character in "*?[]"):
        raise PatchExecutorError(f"glob patterns are not allowed in executable paths: {normalized}")
    if "\x00" in normalized or "\n" in normalized or "\r" in normalized:
        raise PatchExecutorError(f"invalid repository path: {raw!r}")
    return normalized


def strip_diff_prefix(raw: str, prefix: str) -> str:
    if not raw.startswith(prefix):
        raise PatchExecutorError(f"patch path must start with {prefix}: {raw}")
    return normalize_repo_path(raw[len(prefix):])


def parse_patch_paths(text: str) -> List[str]:
    if not text.strip():
        raise PatchExecutorError("patch file is empty")
    for marker in UNSUPPORTED_PATCH_MARKERS:
        if any(line.startswith(marker) for line in text.splitlines()):
            raise PatchExecutorError(f"unsupported patch operation: {marker.strip()}")
    paths: List[str] = []
    for line in text.splitlines():
        if line.startswith("new file mode "):
            mode = line.removeprefix("new file mode ").strip()
            if mode not in {"100644", "100755"}:
                raise PatchExecutorError(f"new patch target must be a regular file, got mode {mode}")
        if not line.startswith("diff --git "):
            continue
        try:
            parts = shlex.split(line)
        except ValueError as exc:
            raise PatchExecutorError(f"invalid diff header: {line}") from exc
        if len(parts) != 4:
            raise PatchExecutorError(f"invalid diff header: {line}")
        old_path = strip_diff_prefix(parts[2], "a/")
        new_path = strip_diff_prefix(parts[3], "b/")
        if old_path != new_path:
            raise PatchExecutorError(f"rename/copy is not supported: {old_path} -> {new_path}")
        if old_path not in paths:
            paths.append(old_path)
    if not paths:
        raise PatchExecutorError("patch contains no 'diff --git' file sections")
    return paths


def normalized_manifest_paths(values: Any, label: str) -> List[str]:
    if not isinstance(values, list):
        raise PatchExecutorError(f"manifest {label} must be an array")
    result: List[str] = []
    for value in values:
        if not isinstance(value, str):
            raise PatchExecutorError(f"manifest {label} entries must be strings")
        path = normalize_repo_path(value)
        if path not in result:
            result.append(path)
    return result


def is_forbidden(path: str, forbidden: Iterable[str]) -> bool:
    return any(path == item or path.startswith(item.rstrip("/") + "/") for item in forbidden)


def validate_manifest(manifest: Dict[str, Any]) -> Dict[str, Any]:
    try:
        if str(Path(__file__).resolve().parents[1]) not in sys.path:
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from cirrodata_skills.localization_review import validate_consumed_review
        validate_consumed_review(Path(__file__).resolve().parents[1], manifest)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        raise PatchExecutorError("invalid consumed semantic review: " + str(exc)) from exc
    return manifest_scope(manifest)


def manifest_scope(manifest: Dict[str, Any]) -> Dict[str, Any]:
    errors: List[str] = []
    if manifest.get("schema_version") not in MANIFEST_SCHEMA_VERSIONS:
        errors.append(f"schema_version must be one of {sorted(MANIFEST_SCHEMA_VERSIONS)}")
    if manifest.get("mode") != "patch_manifest":
        errors.append("manifest mode must be patch_manifest")
    permission = manifest.get("patch_permission") if isinstance(manifest.get("patch_permission"), dict) else {}
    if permission.get("status") not in ALLOWED_PERMISSION_STATUSES:
        errors.append(f"patch permission is not executable: {permission.get('status') or 'missing'}")
    blocked = manifest.get("blocked_reasons")
    if blocked:
        errors.append("manifest contains blocked_reasons")
    localization = manifest.get("localization") if isinstance(manifest.get("localization"), dict) else {}
    if localization and localization.get("decision") not in {
        "resolved", "human_selected", "legacy_candidate_patch_scope",
        "required_compound_scope",
    }:
        errors.append(
            "manifest localization is not executable: "
            + str(localization.get("decision") or "missing")
        )
    trace = manifest.get("localization_trace") if isinstance(manifest.get("localization_trace"), dict) else {}
    required_tests = normalized_manifest_paths(manifest.get("required_tests"), "required_tests")
    if trace:
        unmapped = normalized_manifest_paths(
            trace.get("unmapped_required_tests"), "localization_trace.unmapped_required_tests"
        )
        if unmapped:
            errors.append("manifest has unmapped required tests: " + ", ".join(unmapped))
        mappings = trace.get("required_test_mappings") if isinstance(trace.get("required_test_mappings"), list) else []
        mapped_tests = [
            str(item.get("test_path") or "")
            for item in mappings
            if isinstance(item, dict) and str(item.get("test_path") or "")
        ]
        if mapped_tests != required_tests:
            errors.append(
                "localization trace test mapping must exactly match required_tests"
            )
    metadata = manifest.get("artifact_metadata")
    errors.extend(validate_artifact_lineage(metadata))
    if not isinstance(metadata, dict) or metadata.get("lineage_status") != "bound":
        errors.append("patch manifest must be bound to a run manifest")

    allowed_prod = normalized_manifest_paths(manifest.get("allowed_files"), "allowed_files")
    allowed_tests = normalized_manifest_paths(manifest.get("allowed_test_files"), "allowed_test_files")
    forbidden = normalized_manifest_paths(manifest.get("forbidden_files"), "forbidden_files")
    allowed = list(dict.fromkeys([*allowed_prod, *allowed_tests]))
    regression_policy = manifest.get("regression_test_policy") if isinstance(manifest.get("regression_test_policy"), dict) else {}
    regression_action = str(regression_policy.get("action") or "")
    regression_targets = normalized_manifest_paths(
        regression_policy.get("test_files", []), "regression_test_policy.test_files"
    )
    regression_outputs = normalized_manifest_paths(
        regression_policy.get("expected_output_files", []), "regression_test_policy.expected_output_files"
    )
    if regression_policy.get("golden_output") == "required":
        regression_targets = list(dict.fromkeys([*regression_targets, *regression_outputs]))
    unauthorized_regression_targets = [path for path in regression_targets if path not in allowed_tests]
    if unauthorized_regression_targets:
        errors.append(
            "regression-test policy targets are outside allowed_test_files: "
            + ", ".join(unauthorized_regression_targets)
        )
    if regression_action == "required":
        errors.append("regression-test authoring decision is unresolved")
    if manifest.get("schema_version") == "cirrodata.patch-edit-manifest/v2" and not regression_policy:
        errors.append("manifest v2 requires regression_test_policy")
    if regression_action == "not_required":
        waiver = regression_policy.get("waiver") if isinstance(regression_policy.get("waiver"), dict) else {}
        if len(str(waiver.get("reason") or "").strip()) < 20 or not waiver.get("reviewer") or not waiver.get("reviewed_at"):
            errors.append("regression-test not_required requires a reviewed waiver")
    if not allowed:
        errors.append("manifest has no allowed files")
    conflicts = [path for path in allowed if is_forbidden(path, forbidden)]
    if conflicts:
        errors.append("allowed/forbidden path conflict: " + ", ".join(conflicts))
    if errors:
        raise PatchExecutorError("; ".join(errors))
    return {
        "allowed_files": allowed,
        "allowed_production_files": allowed_prod,
        "allowed_test_files": allowed_tests,
        "forbidden_files": forbidden,
        "run_id": metadata.get("run_id"),
        "run_manifest": metadata.get("run_manifest"),
        "repo_state_sha256": metadata.get("repo_state_sha256"),
    }


def validate_proposal(
    proposal: Dict[str, Any],
    proposal_path: Path,
    manifest_path: Path,
    patch_path: Path,
    manifest_scope: Dict[str, Any],
) -> Dict[str, Any]:
    errors: List[str] = []
    schema_version = str(proposal.get("schema_version") or "")
    if schema_version not in {"cirrodata.patch-proposal/v1", "cirrodata.patch-proposal/v2", "cirrodata.patch-proposal/v3"}:
        errors.append("proposal schema_version must be cirrodata.patch-proposal/v1, v2, or v3")
    if proposal.get("status") != "ready_for_review":
        errors.append(f"proposal status is not executable: {proposal.get('status') or 'missing'}")
    if proposal.get("human_review_required") is not True:
        errors.append("proposal must require human review")
    if proposal.get("blockers"):
        errors.append("proposal contains blockers")

    metadata = proposal.get("artifact_metadata") if isinstance(proposal.get("artifact_metadata"), dict) else {}
    errors.extend(validate_artifact_lineage(metadata))
    if metadata.get("lineage_status") != "bound":
        errors.append("patch proposal must be bound to a run manifest")
    if metadata.get("run_id") != manifest_scope.get("run_id"):
        errors.append("patch proposal run_id does not match manifest run_id")

    manifest_sha = sha256_file(manifest_path)
    patch_sha = sha256_file(patch_path)
    candidate = proposal.get("candidate_patch") if isinstance(proposal.get("candidate_patch"), dict) else {}
    if candidate.get("sha256") != patch_sha:
        errors.append("proposal candidate patch SHA-256 does not match patch input")

    parents = metadata.get("parent_artifacts") if isinstance(metadata.get("parent_artifacts"), list) else []
    parent_hashes: Dict[Path, str] = {}
    for item in parents:
        if isinstance(item, dict) and item.get("path"):
            parent_hashes[Path(str(item["path"])).expanduser().resolve()] = str(item.get("sha256") or "")
    if parent_hashes.get(manifest_path.resolve()) != manifest_sha:
        errors.append("proposal is not bound to the current manifest SHA-256")
    if parent_hashes.get(patch_path.resolve()) != patch_sha:
        errors.append("proposal is not bound to the current patch SHA-256")

    if schema_version in {"cirrodata.patch-proposal/v2", "cirrodata.patch-proposal/v3"}:
        binding = proposal.get("binding") if isinstance(proposal.get("binding"), dict) else {}
        if proposal.get("decision") != "propose_patch":
            errors.append("proposal decision must be propose_patch")
        expected = {
            "run_id": manifest_scope.get("run_id"),
            "repo_state_sha256": manifest_scope.get("repo_state_sha256"),
            "manifest_sha256": manifest_sha,
            "candidate_patch_sha256": patch_sha,
        }
        for key, value in expected.items():
            if binding.get(key) != value:
                errors.append(f"proposal binding mismatch for {key}")
        source_policy = proposal.get("source_policy") if isinstance(proposal.get("source_policy"), dict) else {}
        if source_policy.get("historical_fix_used") is not False or source_policy.get("prior_run_candidate_used") is not False:
            errors.append("proposal source policy permits contaminated candidate inputs")

    attempt = proposal.get("attempt") if isinstance(proposal.get("attempt"), dict) else {}
    if schema_version == "cirrodata.patch-proposal/v3":
        attempt_id = str(attempt.get("attempt_id") or "")
        if len(attempt_id) != 64 or any(char not in "0123456789abcdef" for char in attempt_id):
            errors.append("proposal attempt_id must be a lowercase SHA-256 digest")
        if attempt.get("manifest_sha256") != manifest_sha:
            errors.append("proposal attempt manifest SHA-256 mismatch")
        attempt_number = int(attempt.get("attempt_number") or 0)
        repairs_used = int(attempt.get("repairs_used") or 0)
        previous_sha = str(attempt.get("previous_attempt_sha256") or "")
        budget_valid = (
            attempt.get("max_repairs") == 1
            and (
                (attempt_number == 1 and repairs_used == 0 and not previous_sha)
                or (
                    attempt_number == 2
                    and repairs_used == 1
                    and len(previous_sha) == 64
                    and all(char in "0123456789abcdef" for char in previous_sha)
                )
            )
        )
        if not budget_valid:
            errors.append("proposal attempt budget is invalid")

    if errors:
        raise PatchExecutorError("; ".join(errors))
    return {
        "path": str(proposal_path),
        "sha256": sha256_file(proposal_path),
        "schema_version": schema_version,
        "status": proposal.get("status"),
        "run_id": metadata.get("run_id"),
        "attempt_id": str(attempt.get("attempt_id") or ""),
    }


def validate_quality_report(
    quality: Dict[str, Any],
    quality_path: Path,
    proposal_path: Path,
    manifest_path: Path,
    patch_path: Path,
    manifest_scope: Dict[str, Any],
    proposal_scope: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    errors: List[str] = []
    quality_schema = str(quality.get("schema_version") or "")
    if quality_schema not in {"cirrodata.candidate-quality/v1", "cirrodata.candidate-quality/v2"}:
        errors.append("candidate quality schema_version must be cirrodata.candidate-quality/v1 or v2")
    if quality.get("status") != "passed":
        errors.append(f"candidate quality status is not executable: {quality.get('status') or 'missing'}")
    if not (quality.get("decision") or {}).get("executor_allowed"):
        errors.append("candidate quality gate does not allow executor")
    if quality.get("blockers"):
        errors.append("candidate quality report contains blockers")
    metadata = quality.get("artifact_metadata") if isinstance(quality.get("artifact_metadata"), dict) else {}
    errors.extend(validate_artifact_lineage(metadata))
    if metadata.get("lineage_status") != "bound":
        errors.append("candidate quality report must be bound to current artifacts")
    if metadata.get("run_id") != manifest_scope.get("run_id") or quality.get("run_id") != manifest_scope.get("run_id"):
        errors.append("candidate quality run_id does not match manifest run_id")

    expected = {
        proposal_path.resolve(): sha256_file(proposal_path),
        manifest_path.resolve(): sha256_file(manifest_path),
        patch_path.resolve(): sha256_file(patch_path),
    }
    parents = metadata.get("parent_artifacts") if isinstance(metadata.get("parent_artifacts"), list) else []
    actual = {
        Path(str(item.get("path") or "")).expanduser().resolve(): str(item.get("sha256") or "")
        for item in parents
        if isinstance(item, dict) and item.get("path")
    }
    for path, digest in expected.items():
        if actual.get(path) != digest:
            errors.append(f"candidate quality report is not bound to current artifact: {path}")
    if str((quality.get("proposal") or {}).get("sha256") or "") != expected[proposal_path.resolve()]:
        errors.append("candidate quality proposal SHA-256 mismatch")
    if str((quality.get("manifest") or {}).get("sha256") or "") != expected[manifest_path.resolve()]:
        errors.append("candidate quality manifest SHA-256 mismatch")
    if str((quality.get("candidate_patch") or {}).get("sha256") or "") != expected[patch_path.resolve()]:
        errors.append("candidate quality patch SHA-256 mismatch")
    if quality_schema == "cirrodata.candidate-quality/v2":
        attempt = quality.get("attempt") if isinstance(quality.get("attempt"), dict) else {}
        if str(attempt.get("attempt_id") or "") != str((proposal_scope or {}).get("attempt_id") or ""):
            errors.append("candidate quality attempt_id does not match proposal")
        if attempt.get("manifest_sha256") != expected[manifest_path.resolve()]:
            errors.append("candidate quality attempt manifest SHA-256 mismatch")
        if (quality.get("decision") or {}).get("repairability") != "none":
            errors.append("passed candidate quality report must have repairability=none")
    if errors:
        raise PatchExecutorError("; ".join(errors))
    return {
        "path": str(quality_path),
        "sha256": sha256_file(quality_path),
        "schema_version": quality_schema,
        "status": quality.get("status"),
        "run_id": quality.get("run_id"),
    }


def run_git(repo: Path, args: Sequence[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip() or f"git {' '.join(args)} failed"
        raise PatchExecutorError(detail)
    return proc


def validate_repo(repo_dir: str) -> Path:
    repo = Path(repo_dir).expanduser().resolve()
    if not repo.is_dir():
        raise PatchExecutorError(f"repository directory does not exist: {repo}")
    root = run_git(repo, ["rev-parse", "--show-toplevel"]).stdout.strip()
    if Path(root).resolve() != repo:
        raise PatchExecutorError(f"--repo-dir must be the Git worktree root: {root}")
    return repo


def validate_repo_binding(repo: Path, manifest_scope: Dict[str, Any]) -> Dict[str, Any]:
    run_manifest_raw = str(manifest_scope.get("run_manifest") or "")
    if not run_manifest_raw:
        raise PatchExecutorError("patch manifest does not reference a run manifest")
    run_manifest_path = Path(run_manifest_raw).expanduser().resolve()
    run_manifest = read_json_object(run_manifest_path)
    run_repo = run_manifest.get("repo") if isinstance(run_manifest.get("repo"), dict) else {}
    if Path(str(run_repo.get("path") or "")).expanduser().resolve() != repo:
        raise PatchExecutorError("repository path does not match run manifest")
    if run_manifest.get("run_id") != manifest_scope.get("run_id"):
        raise PatchExecutorError("patch manifest run_id does not match run manifest")
    base_ref = str(run_repo.get("base_ref") or "")
    if not base_ref:
        raise PatchExecutorError("run manifest repo.base_ref is missing")
    current_state = collect_repo_state(str(repo), base_ref)
    expected_state = str(manifest_scope.get("repo_state_sha256") or "")
    if current_state.get("state_sha256") != expected_state:
        raise PatchExecutorError(
            "repository state drifted after manifest generation: "
            f"expected={expected_state or '(missing)'}, current={current_state.get('state_sha256')}"
        )
    return {
        "run_manifest": str(run_manifest_path),
        "run_id": run_manifest.get("run_id"),
        "base_ref": base_ref,
        "head_sha": current_state.get("head_sha"),
        "state_sha256": current_state.get("state_sha256"),
        "workflow": run_manifest.get("workflow"),
        "query": run_manifest.get("query"),
    }


def validate_filesystem_paths(repo: Path, paths: Iterable[str]) -> None:
    repo_real = repo.resolve()
    for rel in paths:
        target = repo / rel
        current = repo
        for part in PurePosixPath(rel).parts:
            current = current / part
            if current.exists() or current.is_symlink():
                if current.is_symlink():
                    raise PatchExecutorError(f"symlink path component is not editable: {rel}")
        resolved_parent = target.parent.resolve()
        try:
            resolved_parent.relative_to(repo_real)
        except ValueError as exc:
            raise PatchExecutorError(f"path resolves outside repository: {rel}") from exc
        if target.exists() and not target.is_file():
            raise PatchExecutorError(f"patch target is not a regular file: {rel}")


def dirty_paths(repo: Path, paths: Sequence[str]) -> List[str]:
    if not paths:
        return []
    proc = run_git(repo, ["status", "--porcelain=v1", "-z", "--untracked-files=all", "--", *paths])
    result: List[str] = []
    for record in proc.stdout.split("\0"):
        if not record:
            continue
        value = record[3:] if len(record) > 3 else record
        if value and value not in result:
            result.append(value)
    return result


def all_status_paths(repo: Path) -> Set[str]:
    proc = run_git(repo, ["status", "--porcelain=v1", "-z", "--untracked-files=all"])
    result: Set[str] = set()
    for record in proc.stdout.split("\0"):
        if record:
            result.add(record[3:] if len(record) > 3 else record)
    return result


def file_snapshot(repo: Path, rel: str) -> Dict[str, Any]:
    path = repo / rel
    if not path.exists():
        return {"path": rel, "exists": False}
    info = path.stat()
    return {
        "path": rel,
        "exists": True,
        "sha256": sha256_file(path),
        "size": info.st_size,
        "mode": stat.S_IMODE(info.st_mode),
    }


def approval_token(manifest_sha256: str, proposal_sha256: str, quality_sha256: str, patch_sha256: str) -> str:
    return hashlib.sha256(
        f"{manifest_sha256}:{proposal_sha256}:{quality_sha256}:{patch_sha256}".encode("ascii")
    ).hexdigest()


def git_apply_check(repo: Path, patch_path: Path) -> None:
    run_git(repo, ["apply", "--check", "--whitespace=error-all", str(patch_path)])


def rollback_patch(repo: Path, patch_path: Path) -> Tuple[bool, str]:
    check = run_git(repo, ["apply", "-R", "--check", str(patch_path)], check=False)
    if check.returncode != 0:
        return False, check.stderr.strip() or "reverse patch check failed"
    applied = run_git(repo, ["apply", "-R", "--whitespace=nowarn", str(patch_path)], check=False)
    return applied.returncode == 0, applied.stderr.strip()


def render_markdown(report: Dict[str, Any]) -> str:
    lines = [
        "# Manifest-Constrained Patch Execution",
        "",
        f"- Status: `{report.get('status')}`",
        f"- Execute requested: `{report.get('execute_requested')}`",
        f"- Approval token: `{report.get('approval', {}).get('expected_token', '')}`",
        f"- Repository: `{report.get('repository', {}).get('path', '')}`",
        "",
        "## Patch Paths",
        "",
    ]
    lines.extend(f"- `{path}`" for path in report.get("patch", {}).get("paths", []))
    if report.get("errors"):
        lines += ["", "## Errors", ""]
        lines.extend(f"- {error}" for error in report["errors"])
    lines += ["", "## Rollback", ""]
    lines.append(str(report.get("rollback", {}).get("instruction") or "Not applicable."))
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Apply a unified diff within patch-edit-manifest allowlists.")
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("--repo-dir", required=False, default=".")
    parser.add_argument("--manifest", required=False, default=".skill-runs/patch-apply/patch-edit-manifest.json")
    parser.add_argument("--proposal", required=False, default=".skill-runs/patch-proposal/patch-proposal.json")
    parser.add_argument("--quality-report", required=False, default=".skill-runs/candidate-quality/candidate-quality-report.json")
    parser.add_argument("--patch", required=False, default="")
    parser.add_argument("--output-dir", default=".skill-runs/patch-execution")
    parser.add_argument("--execute", action="store_true", help="Apply the patch after all checks pass.")
    parser.add_argument("--approval-token", default="", help="Exact token printed by a successful preflight report.")
    parser.add_argument("--force", action="store_true", help="Overwrite executor reports and patch artifacts.")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0

    output_dir = Path(args.output_dir).expanduser().resolve()
    report_path = output_dir / "patch-execution-report.json"
    markdown_path = output_dir / "patch-execution-report.md"
    applied_patch_path = output_dir / "applied.patch"
    rollback_patch_path = output_dir / "rollback.patch"
    outputs = [report_path, markdown_path, applied_patch_path, rollback_patch_path]
    if report_path.is_file():
        try:
            existing_report = read_json_object(report_path)
        except PatchExecutorError:
            existing_report = {}
        if existing_report.get("status") == "applied":
            print(
                "ERROR: refusing to overwrite an applied patch execution report; "
                "archive or explicitly clean the prior patch-execution artifacts before starting a new attempt",
                file=sys.stderr,
            )
            return 2
    if not args.force and any(path.exists() for path in outputs):
        print(f"ERROR: output exists, pass --force to overwrite: {next(path for path in outputs if path.exists())}", file=sys.stderr)
        return 2

    manifest_path = Path(args.manifest).expanduser().resolve()
    proposal_path = Path(args.proposal).expanduser().resolve()
    quality_path = Path(args.quality_report).expanduser().resolve()
    patch_path = Path(args.patch).expanduser().resolve() if args.patch else Path()
    report: Dict[str, Any] = {
        "executor_version": VERSION,
        "status": "blocked",
        "execute_requested": bool(args.execute),
        "repository": {"path": str(Path(args.repo_dir).expanduser().resolve())},
        "manifest": {"path": str(manifest_path)},
        "proposal": {"path": str(proposal_path)},
        "quality_gate": {"path": str(quality_path)},
        "patch": {"path": str(patch_path) if args.patch else "", "paths": []},
        "approval": {"provided": bool(args.approval_token), "matched": False, "expected_token": ""},
        "policy": {
            "target_files_must_be_clean": True,
            "repo_state_must_match_run_manifest": True,
            "renames_deletes_binary_and_mode_changes_allowed": False,
            "symlink_components_allowed": False,
        },
        "before": [],
        "after": [],
        "rollback": {},
        "errors": [],
    }
    source_applied = False
    recovery_repo: Optional[Path] = None
    recovery_binding: Dict[str, Any] = {}

    try:
        if not manifest_path.is_file():
            raise PatchExecutorError(f"patch manifest not found: {manifest_path}")
        if not proposal_path.is_file():
            raise PatchExecutorError(f"patch proposal not found: {proposal_path}")
        if not quality_path.is_file():
            raise PatchExecutorError(f"candidate quality report not found: {quality_path}")
        if not args.patch or not patch_path.is_file():
            raise PatchExecutorError(f"patch file not found: {args.patch or '(missing)'}")
        repo = validate_repo(args.repo_dir)
        recovery_repo = repo
        manifest = read_json_object(manifest_path)
        scope = validate_manifest(manifest)
        proposal = read_json_object(proposal_path)
        proposal_scope = validate_proposal(proposal, proposal_path, manifest_path, patch_path, scope)
        quality = read_json_object(quality_path)
        quality_scope = validate_quality_report(
            quality, quality_path, proposal_path, manifest_path, patch_path, scope, proposal_scope
        )
        binding = validate_repo_binding(repo, scope)
        recovery_binding = binding
        patch_text = patch_path.read_text(encoding="utf-8")
        patch_paths = parse_patch_paths(patch_text)
        allowed = set(scope["allowed_files"])
        forbidden = scope["forbidden_files"]
        unauthorized = [path for path in patch_paths if path not in allowed]
        if unauthorized:
            raise PatchExecutorError("patch touches files outside manifest allowlist: " + ", ".join(unauthorized))
        forbidden_hits = [path for path in patch_paths if is_forbidden(path, forbidden)]
        if forbidden_hits:
            raise PatchExecutorError("patch touches forbidden files: " + ", ".join(forbidden_hits))
        validate_filesystem_paths(repo, patch_paths)
        dirty = dirty_paths(repo, patch_paths)
        if dirty:
            raise PatchExecutorError("patch target files are already dirty: " + ", ".join(dirty))
        git_apply_check(repo, patch_path)

        manifest_sha = sha256_file(manifest_path)
        patch_sha = sha256_file(patch_path)
        proposal_sha = sha256_file(proposal_path)
        quality_sha = sha256_file(quality_path)
        token = approval_token(manifest_sha, proposal_sha, quality_sha, patch_sha)
        before = [file_snapshot(repo, path) for path in patch_paths]
        status_before = all_status_paths(repo)
        report.update({
            "status": "ready",
            "repository": {"path": str(repo), **binding},
            "manifest": {"path": str(manifest_path), "approved_sha256": manifest_sha, "run_id": scope["run_id"]},
            "proposal": {**proposal_scope, "approved_sha256": proposal_sha},
            "quality_gate": {**quality_scope, "approved_sha256": quality_sha},
            "patch": {"path": str(patch_path), "sha256": patch_sha, "paths": patch_paths},
            "approval": {"provided": bool(args.approval_token), "matched": args.approval_token == token, "expected_token": token},
            "scope": scope,
            "before": before,
        })

        if args.execute:
            if args.approval_token != token:
                raise PatchExecutorError("approval token is missing or does not match the reviewed manifest, proposal, quality gate, and patch")
            atomic_write_text(applied_patch_path, patch_text)
            atomic_write_text(rollback_patch_path, patch_text)
            run_git(repo, ["apply", "--whitespace=nowarn", str(patch_path)])
            source_applied = True
            after = [file_snapshot(repo, path) for path in patch_paths]
            unchanged = [item["path"] for item, prior in zip(after, before) if item == prior]
            status_after = all_status_paths(repo)
            unexpected = sorted((status_after - status_before) - set(patch_paths))
            if unchanged or unexpected:
                rolled_back, detail = rollback_patch(repo, patch_path)
                source_applied = not rolled_back
                report["status"] = "rolled_back" if rolled_back else "failed"
                report["rollback"] = {"automatic": True, "succeeded": rolled_back, "detail": detail}
                raise PatchExecutorError(
                    "post-apply verification failed"
                    + (f"; unchanged={','.join(unchanged)}" if unchanged else "")
                    + (f"; unexpected={','.join(unexpected)}" if unexpected else "")
                )
            try:
                refreshed_manifest = create_or_refresh_manifest(
                    Path(binding["run_manifest"]),
                    str(binding["run_id"]),
                    str(binding.get("workflow") or ""),
                    str(binding.get("query") or ""),
                    str(repo),
                    str(binding["base_ref"]),
                )
            except Exception as refresh_error:
                rolled_back, detail = rollback_patch(repo, patch_path)
                source_applied = not rolled_back
                report["status"] = "rolled_back" if rolled_back else "failed"
                report["rollback"] = {"automatic": True, "succeeded": rolled_back, "detail": detail}
                raise PatchExecutorError(f"failed to refresh run manifest after apply: {refresh_error}") from refresh_error
            report["status"] = "applied"
            report["after"] = after
            report["repository"]["post_state_sha256"] = refreshed_manifest["repo"]["state_sha256"]
            report["repository"]["post_worktree"] = [
                file_snapshot(repo, path) for path in sorted(status_after)
            ]
            report["manifest"]["current_sha256"] = sha256_file(Path(binding["run_manifest"]))
            report["rollback"] = {
                "automatic": False,
                "patch": str(rollback_patch_path),
                "patch_sha256": sha256_file(rollback_patch_path),
                "instruction": f"Review current worktree, run: git -C {shlex.quote(str(repo))} apply -R {shlex.quote(str(rollback_patch_path))}; then refresh the same run with make init-run.",
            }
    except Exception as exc:
        report["errors"].append(str(exc))
        if source_applied and recovery_repo is not None and args.patch:
            rolled_back, detail = rollback_patch(recovery_repo, patch_path)
            source_applied = not rolled_back
            if rolled_back:
                try:
                    create_or_refresh_manifest(
                        Path(recovery_binding["run_manifest"]),
                        str(recovery_binding["run_id"]),
                        str(recovery_binding.get("workflow") or ""),
                        str(recovery_binding.get("query") or ""),
                        str(recovery_repo),
                        str(recovery_binding["base_ref"]),
                    )
                except Exception as refresh_error:
                    detail = f"{detail}; run manifest recovery failed: {refresh_error}"
            report["status"] = "rolled_back" if rolled_back else "failed"
            report["rollback"] = {"automatic": True, "succeeded": rolled_back, "detail": detail}
        elif report.get("status") == "ready":
            report["status"] = "blocked"

    try:
        report = attach_artifact_metadata(
            report,
            schema_version=SCHEMA_VERSION,
            artifact_type="patch_execution",
            producer_name="patch_executor.py",
            producer_version=VERSION,
            output_path=report_path,
            parent_paths=[str(manifest_path), str(proposal_path), str(quality_path), str(patch_path) if args.patch else None],
        )
        atomic_write_text(markdown_path, render_markdown(report))
        atomic_write_json(report_path, report)
    except Exception as exc:
        if source_applied and recovery_repo is not None and args.patch:
            rolled_back, detail = rollback_patch(recovery_repo, patch_path)
            if rolled_back:
                source_applied = False
                try:
                    create_or_refresh_manifest(
                        Path(recovery_binding["run_manifest"]),
                        str(recovery_binding["run_id"]),
                        str(recovery_binding.get("workflow") or ""),
                        str(recovery_binding.get("query") or ""),
                        str(recovery_repo),
                        str(recovery_binding["base_ref"]),
                    )
                except Exception as refresh_error:
                    detail = f"{detail}; run manifest recovery failed: {refresh_error}"
            report["status"] = "rolled_back" if rolled_back else "failed"
            report["rollback"] = {"automatic": True, "succeeded": rolled_back, "detail": detail}
            report["errors"].append(f"final report write failed: {exc}")
            try:
                atomic_write_json(report_path, report)
            except Exception:
                pass
        print(f"ERROR: failed to write executor report: {exc}", file=sys.stderr)
        return 2

    print(f"Patch executor status: {report['status']}")
    if report.get("approval", {}).get("expected_token"):
        print(f"Approval token: {report['approval']['expected_token']}")
    print(f"JSON report written to: {report_path}")
    print(f"Markdown report written to: {markdown_path}")
    if report["errors"]:
        for error in report["errors"]:
            print(f"ERROR: {error}", file=sys.stderr)
    return 0 if report["status"] in {"ready", "applied"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
