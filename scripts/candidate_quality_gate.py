#!/usr/bin/env python3
"""Evaluate a candidate proposal before a patch approval token can be issued."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    from scripts.candidate_failure_contract import (
        blocker_detail as classified_blocker,
        failure_summary,
        repair_eligible,
    )
    from scripts.artifact_metadata import (
        attach_artifact_metadata,
        atomic_write_json,
        atomic_write_text,
        sha256_file,
        validate_artifact_lineage,
    )
    from scripts.patch_executor import parse_patch_paths, validate_manifest
except ImportError:
    from candidate_failure_contract import (  # type: ignore
        blocker_detail as classified_blocker,
        failure_summary,
        repair_eligible,
    )
    from artifact_metadata import (  # type: ignore
        attach_artifact_metadata,
        atomic_write_json,
        atomic_write_text,
        sha256_file,
        validate_artifact_lineage,
    )
    from patch_executor import parse_patch_paths, validate_manifest  # type: ignore


VERSION = "2026-10-30-v2.9-conditional-golden-order"
SCHEMA_VERSION = "cirrodata.candidate-quality/v2"
LEGACY_SCHEMA_VERSION = "cirrodata.candidate-quality/v1"
TEST_MARKERS = ("/test/", "/tests/", "regression-test/", "_test.", "test_")
SELF_EVIDENCE_PREFIXES = (
    "candidate/",
    "patch-proposal/",
    "candidate-quality/",
    "patch-execution/",
    "patch-verification/",
    "commit-plan/",
    "delivery-status/",
)


class CandidateQualityError(RuntimeError):
    pass


def blocker_detail(check_name: str, message: str) -> Dict[str, str]:
    return classified_blocker(check_name, message)


def read_object(path: Path) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CandidateQualityError(f"cannot read JSON object {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise CandidateQualityError(f"JSON root must be an object: {path}")
    return value


def strings(value: Any) -> List[str]:
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(str(item).strip() for item in value if str(item).strip()))


def is_test_path(path: str) -> bool:
    lowered = f"/{path.lower()}"
    return any(marker in lowered for marker in TEST_MARKERS)


def resolve_evidence_ref(
    raw: str,
    *,
    run_dir: Path,
    run_id: str,
    repo: Path,
    repository_paths: set[str],
) -> Tuple[str, Optional[Path], str]:
    value = str(raw or "").strip()
    run_prefix = f".skill-runs/runs/{run_id}/"
    if value.startswith(run_prefix):
        relative = value[len(run_prefix):]
        if relative.startswith(SELF_EVIDENCE_PREFIXES):
            return "invalid", None, "candidate or downstream artifacts cannot justify the candidate root cause"
        target = (run_dir / relative).resolve()
        try:
            target.relative_to(run_dir.resolve())
        except ValueError:
            return "invalid", None, "current-run evidence escapes run directory"
        return "current_run", target, ""
    candidate = Path(value).expanduser()
    if candidate.is_absolute():
        target = candidate.resolve()
        try:
            relative = target.relative_to(run_dir.resolve()).as_posix()
            if relative.startswith(SELF_EVIDENCE_PREFIXES):
                return "invalid", target, "candidate or downstream artifacts cannot justify the candidate root cause"
            return "current_run", target, ""
        except ValueError:
            pass
        try:
            relative = target.relative_to(repo.resolve()).as_posix()
        except ValueError:
            return "invalid", None, "absolute evidence is outside current run and repository"
        if relative not in repository_paths:
            return "invalid", target, "repository evidence is outside manifest context"
        return "repository", target, ""
    normalized = Path(value).as_posix().removeprefix("./")
    if normalized in repository_paths:
        return "repository", (repo / normalized).resolve(), ""
    target = (run_dir / normalized).resolve()
    try:
        target.relative_to(run_dir.resolve())
    except ValueError:
        return "invalid", None, "relative evidence escapes current run"
    relative = target.relative_to(run_dir.resolve()).as_posix()
    if relative.startswith(SELF_EVIDENCE_PREFIXES):
        return "invalid", target, "candidate or downstream artifacts cannot justify the candidate root cause"
    return "current_run", target, ""


def check(name: str, passed: bool, detail: str) -> Dict[str, Any]:
    return {"name": name, "status": "pass" if passed else "fail", "detail": detail}


def build_report(
    proposal: Dict[str, Any],
    manifest: Dict[str, Any],
    patch_path: Path,
    *,
    proposal_path: Path,
    manifest_path: Path,
    repo: Path,
    run_dir: Path,
) -> Dict[str, Any]:
    scope = validate_manifest(manifest)
    proposal_schema = str(proposal.get("schema_version") or "")
    attempt_aware = proposal_schema == "cirrodata.patch-proposal/v3"
    metadata = proposal.get("artifact_metadata") if isinstance(proposal.get("artifact_metadata"), dict) else {}
    run_id = str(metadata.get("run_id") or scope.get("run_id") or "")
    blockers: List[str] = []
    checks: List[Dict[str, Any]] = []

    proposal_ready = proposal.get("status") == "ready_for_review" and not proposal.get("blockers")
    checks.append(check("proposal_ready", proposal_ready, str(proposal.get("status") or "missing")))
    if not proposal_ready:
        blockers.append("candidate proposal is not ready for review")

    lineage_errors = validate_artifact_lineage(metadata)
    lineage_ok = not lineage_errors and metadata.get("lineage_status") == "bound"
    checks.append(check("proposal_lineage", lineage_ok, "; ".join(lineage_errors) or str(metadata.get("lineage_status") or "missing")))
    if not lineage_ok:
        blockers.append("proposal lineage is not bound and valid")

    patch_paths = parse_patch_paths(patch_path.read_text(encoding="utf-8"))
    allowed = set(scope.get("allowed_files") or [])
    unauthorized = [path for path in patch_paths if path not in allowed]
    checks.append(check("manifest_scope", not unauthorized, "exact patch paths are manifest-authorized" if not unauthorized else ", ".join(unauthorized)))
    if unauthorized:
        blockers.append("patch paths outside manifest: " + ", ".join(unauthorized))

    proposal_paths = [str(item.get("path") or "") for item in proposal.get("modifications") or [] if isinstance(item, dict)]
    path_correspondence = proposal_paths == patch_paths
    checks.append(check("proposal_patch_correspondence", path_correspondence, f"proposal={proposal_paths}, patch={patch_paths}"))
    if not path_correspondence:
        blockers.append("proposal modification paths must exactly match patch order and paths")

    root_cause = str(proposal.get("root_cause") or "").strip()
    root_cause_ok = len(root_cause) >= 40
    checks.append(check("root_cause_specificity", root_cause_ok, f"characters={len(root_cause)}"))
    if not root_cause_ok:
        blockers.append("root cause is too vague to justify an executable patch")

    repository_paths = allowed | set(strings(manifest.get("review_context_files"))) | set(strings(manifest.get("required_tests")))
    evidence_results: List[Dict[str, Any]] = []
    current_run_count = 0
    repository_count = 0
    for raw in strings(proposal.get("evidence_refs")):
        kind, target, error = resolve_evidence_ref(
            raw,
            run_dir=run_dir,
            run_id=run_id,
            repo=repo,
            repository_paths=repository_paths,
        )
        exists = bool(target and target.is_file())
        if kind == "current_run" and exists:
            current_run_count += 1
        if kind == "repository" and exists:
            repository_count += 1
        evidence_results.append({"ref": raw, "kind": kind, "exists": exists, "error": error or ("" if exists else "file not found")})
    evidence_refs_valid = bool(evidence_results) and all(
        item["exists"] and not item["error"] for item in evidence_results
    )
    evidence_ok = current_run_count > 0 and repository_count > 0 and evidence_refs_valid
    evidence_check = (
        "root_cause_evidence_missing"
        if evidence_refs_valid and (current_run_count == 0 or repository_count == 0)
        else "root_cause_evidence"
    )
    checks.append(check(evidence_check, evidence_ok, f"current_run={current_run_count}, repository={repository_count}"))
    if not evidence_ok:
        blockers.append("root cause must reference existing current-run evidence and manifest-bounded repository evidence")

    modifications = proposal.get("modifications") if isinstance(proposal.get("modifications"), list) else []
    weak_intents = [str(item.get("path") or "") for item in modifications if isinstance(item, dict) and len(str(item.get("intent") or "").strip()) < 12]
    checks.append(check("per_file_intent", not weak_intents, "all patch paths have concrete intent" if not weak_intents else ", ".join(weak_intents)))
    if weak_intents:
        blockers.append("missing or vague per-file intent: " + ", ".join(weak_intents))

    semantic = proposal.get("semantic_change") if isinstance(proposal.get("semantic_change"), dict) else {}
    before = str(semantic.get("before") or "").strip()
    after = str(semantic.get("after") or "").strip()
    invariants = strings(semantic.get("invariants"))
    semantic_ok = len(before) >= 12 and len(after) >= 12 and bool(invariants)
    checks.append(check("semantic_contract", semantic_ok, f"before={len(before)}, after={len(after)}, invariants={len(invariants)}"))
    if not semantic_ok:
        blockers.append("semantic before/after and at least one invariant are required")

    expected_tests = strings(proposal.get("expected_tests"))
    required_tests = strings(manifest.get("required_tests"))
    exact_tests = expected_tests == required_tests
    modified_tests = [path for path in patch_paths if is_test_path(path)]
    regression_policy = manifest.get("regression_test_policy") if isinstance(manifest.get("regression_test_policy"), dict) else {}
    regression_action = str(regression_policy.get("action") or "")
    regression_targets = strings(regression_policy.get("test_files"))
    if regression_policy.get("golden_output") == "required":
        regression_targets += strings(regression_policy.get("expected_output_files"))
    regression_change_ok = True
    if regression_action in {"modify_existing", "create_new"}:
        regression_change_ok = bool(regression_targets) and set(regression_targets).issubset(set(patch_paths))
    elif regression_action == "required":
        regression_change_ok = False
    elif regression_action == "not_required":
        waiver = regression_policy.get("waiver") if isinstance(regression_policy.get("waiver"), dict) else {}
        regression_change_ok = (
            len(str(waiver.get("reason") or "").strip()) >= 20
            and bool(waiver.get("reviewer"))
            and bool(waiver.get("reviewed_at"))
        )
    checks.append(check(
        "regression_test_authoring",
        regression_change_ok,
        f"action={regression_action or 'legacy'}, targets={len(regression_targets)}, modified={len(set(regression_targets).intersection(patch_paths))}",
    ))
    if not regression_change_ok:
        blockers.append("candidate must implement the manifest regression-test authoring contract")
    if manifest.get('reviewed_assertions') or manifest.get('reviewed_exceptions'):
        try:
            from cirrodata_skills.reviewed_assertions import check_reviewed_assertions
            reviewed = check_reviewed_assertions(Path(__file__).resolve().parents[1], manifest, patch_path, repo)
            checks.append(check('reviewed_assertion_contract', reviewed['status'] == 'passed', json.dumps(reviewed, sort_keys=True)))
        except (OSError, ValueError, KeyError, RuntimeError) as exc:
            checks.append(check('reviewed_assertion_contract', False, str(exc)))
            blockers.append('candidate does not implement the approved SQL/golden assertion plan')
    declared_coverage = proposal.get("test_coverage") if isinstance(proposal.get("test_coverage"), list) else []
    coverage: List[Dict[str, Any]] = []
    semantic_items = proposal.get("semantic_items") if isinstance(proposal.get("semantic_items"), list) else []
    semantic_ids = {
        str(item.get("id") or "").strip()
        for item in semantic_items
        if isinstance(item, dict) and str(item.get("id") or "").strip()
    }
    if declared_coverage:
        for item in declared_coverage:
            if not isinstance(item, dict):
                continue
            coverage_item = {
                "tests": strings(item.get("tests")),
                "rationale": str(item.get("rationale") or "").strip(),
                "source": "declared",
            }
            coverage_item["semantic_ref" if attempt_aware else "semantic"] = str(
                item.get("semantic_ref") or item.get("semantic") or ""
            ).strip()
            coverage.append(coverage_item)
    elif modified_tests and not attempt_aware:
        test_intents = [str(item.get("intent") or "").strip() for item in modifications if isinstance(item, dict) and str(item.get("path") or "") in modified_tests]
        rationale = " ".join(item for item in test_intents if item)
        for semantic_text in [after, *invariants]:
            coverage.append({"semantic": semantic_text, "tests": expected_tests, "rationale": rationale, "source": "derived_from_modified_test_intent"})
    covered_tests_valid = bool(coverage) and all(
        str(item.get("semantic_ref") or item.get("semantic") or "")
        and item["rationale"]
        and item["tests"]
        and set(item["tests"]).issubset(set(expected_tests))
        for item in coverage
    )
    if attempt_aware:
        covered_semantics = {str(item.get("semantic_ref") or "") for item in coverage}
        covered_tests = {test for item in coverage for test in item["tests"]}
        coverage_complete = bool(semantic_ids) and semantic_ids.issubset(covered_semantics) and set(expected_tests).issubset(covered_tests)
    else:
        coverage_complete = True
    test_ok = exact_tests and bool(expected_tests) and covered_tests_valid and coverage_complete
    checks.append(check("semantic_test_coverage", test_ok, f"required={len(required_tests)}, coverage={len(coverage)}, modified_tests={len(modified_tests)}"))
    if not test_ok:
        blockers.append("key semantics must map to exact manifest tests with a concrete rationale")

    modification_correspondence_ok = True
    if attempt_aware:
        modification_correspondence_ok = bool(semantic_ids) and all(
            bool(strings(item.get("semantic_refs")))
            and set(strings(item.get("semantic_refs"))).issubset(semantic_ids)
            for item in modifications
            if isinstance(item, dict)
        )
    checks.append(check(
        "modification_semantic_correspondence",
        modification_correspondence_ok,
        "all modifications map to declared semantic items" if modification_correspondence_ok else "missing or unknown semantic_refs",
    ))
    if not modification_correspondence_ok:
        blockers.append("every modification must map to declared semantic items")

    source_policy = proposal.get("source_policy") if isinstance(proposal.get("source_policy"), dict) else {}
    source_ok = source_policy.get("historical_fix_used") is False and source_policy.get("prior_run_candidate_used") is False
    checks.append(check("candidate_source_policy", source_ok, json.dumps(source_policy, sort_keys=True)))
    if not source_ok:
        blockers.append("candidate source policy is contaminated")

    proposal_binding = proposal.get("binding") if isinstance(proposal.get("binding"), dict) else {}
    hashes_ok = (
        proposal_binding.get("manifest_sha256") == sha256_file(manifest_path)
        and proposal_binding.get("candidate_patch_sha256") == sha256_file(patch_path)
    )
    checks.append(check("artifact_hash_binding", hashes_ok, "proposal binds current manifest and patch" if hashes_ok else "proposal hash binding mismatch"))
    if not hashes_ok:
        blockers.append("proposal does not bind the current manifest and candidate patch")

    attempt = proposal.get("attempt") if isinstance(proposal.get("attempt"), dict) else {}
    attempt_ok = True
    if attempt_aware:
        attempt_id = str(attempt.get("attempt_id") or "")
        attempt_number = int(attempt.get("attempt_number") or 0)
        repairs_used = int(attempt.get("repairs_used") or 0)
        previous_sha = str(attempt.get("previous_attempt_sha256") or "")
        budget_ok = (
            (attempt_number == 1 and repairs_used == 0 and not previous_sha)
            or (
                attempt_number == 2
                and repairs_used == 1
                and len(previous_sha) == 64
                and all(char in "0123456789abcdef" for char in previous_sha)
            )
        )
        attempt_ok = (
            len(attempt_id) == 64
            and all(char in "0123456789abcdef" for char in attempt_id)
            and attempt.get("manifest_sha256") == sha256_file(manifest_path)
            and attempt.get("max_repairs") == 1
            and budget_ok
        )
    checks.append(check("candidate_attempt", attempt_ok, "attempt identity and budget are valid" if attempt_ok else "attempt identity, manifest, or repair budget mismatch"))
    if not attempt_ok:
        blockers.append("candidate attempt identity, manifest binding, or repair budget is invalid")

    failed_checks = [item["name"] for item in checks if item["status"] == "fail"]
    unique_blockers = list(dict.fromkeys(blockers))
    blocker_details = [
        blocker_detail(name, blockers[index] if index < len(blockers) else f"quality check failed: {name}")
        for index, name in enumerate(failed_checks)
    ]
    repairs_used = int(attempt.get("repairs_used") or 0)
    max_repairs = int(attempt.get("max_repairs") or 1)
    repairable = (
        attempt_aware
        and bool(blocker_details)
        and repair_eligible(blocker_details)
        and repairs_used < max_repairs
    )
    repairability = "none" if not blocker_details else ("repair_once" if repairable else "terminal")

    return {
        "gate_version": VERSION,
        "status": "passed" if not blockers else "blocked",
        "run_id": run_id,
        "repository": {"path": str(repo.resolve()), "base_ref": str(proposal_binding.get("base_ref") or ""), "head_sha": str(proposal_binding.get("head_sha") or "")},
        "proposal": {"path": str(proposal_path), "sha256": sha256_file(proposal_path), "status": proposal.get("status")},
        "manifest": {"path": str(manifest_path), "sha256": sha256_file(manifest_path)},
        "candidate_patch": {"path": str(patch_path), "sha256": sha256_file(patch_path), "paths": patch_paths},
        "checks": checks,
        "evidence": evidence_results,
        "semantic_test_coverage": coverage,
        "attempt": attempt if attempt_aware else {},
        "decision": {
            "executor_allowed": not blockers,
            "human_review_required": True,
            "repairability": repairability,
        },
        "failure_summary": failure_summary(blocker_details),
        "blocker_details": blocker_details,
        "blockers": unique_blockers,
        "inputs": {},
    }


def render_markdown(report: Dict[str, Any]) -> str:
    summary = report.get("failure_summary") or {}
    lines = ["# Candidate Quality Gate", "", f"- Status: `{report['status']}`", f"- Executor allowed: `{report['decision']['executor_allowed']}`", f"- Failure category: `{summary.get('dominant_category', 'none')}`", f"- Pre-execution repair eligible: `{summary.get('repair_eligible', False)}`", "", "## Checks", ""]
    lines.extend(f"- `{item['status']}` {item['name']}: {item['detail']}" for item in report["checks"])
    if report["blockers"]:
        lines += ["", "## Blockers", ""] + [f"- {item}" for item in report["blockers"]]
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gate a candidate patch on evidence, scope, semantics, and tests.")
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--proposal", required=False, default="")
    parser.add_argument("--manifest", required=False, default="")
    parser.add_argument("--patch", required=False, default="")
    parser.add_argument("--output-dir", default=".skill-runs/candidate-quality")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_json = output_dir / "candidate-quality-report.json"
    output_md = output_dir / "candidate-quality-report.md"
    if not args.force and (output_json.exists() or output_md.exists()):
        print(f"ERROR: output exists, pass --force to overwrite: {output_json}", file=sys.stderr)
        return 2
    try:
        proposal_path = Path(args.proposal).expanduser().resolve()
        manifest_path = Path(args.manifest).expanduser().resolve()
        patch_path = Path(args.patch).expanduser().resolve()
        for label, path in (("proposal", proposal_path), ("manifest", manifest_path), ("patch", patch_path)):
            if not path.is_file():
                raise CandidateQualityError(f"{label} not found: {path}")
        proposal = read_object(proposal_path)
        manifest = read_object(manifest_path)
        metadata = proposal.get("artifact_metadata") if isinstance(proposal.get("artifact_metadata"), dict) else {}
        run_manifest = Path(str(metadata.get("run_manifest") or "")).expanduser().resolve()
        if not run_manifest.is_file():
            raise CandidateQualityError("proposal does not reference an existing run manifest")
        run_dir = run_manifest.parent
        report = build_report(
            proposal,
            manifest,
            patch_path,
            proposal_path=proposal_path,
            manifest_path=manifest_path,
            repo=Path(args.repo_dir).expanduser().resolve(),
            run_dir=run_dir,
        )
        report["inputs"] = {"proposal": str(proposal_path), "manifest": str(manifest_path), "candidate_patch": str(patch_path)}
        output_schema = (
            SCHEMA_VERSION
            if proposal.get("schema_version") == "cirrodata.patch-proposal/v3"
            else LEGACY_SCHEMA_VERSION
        )
        report = attach_artifact_metadata(
            report,
            schema_version=output_schema,
            artifact_type="candidate_quality_report",
            producer_name="candidate_quality_gate.py",
            producer_version=VERSION,
            output_path=output_json,
            parent_paths=[str(proposal_path), str(manifest_path), str(patch_path)],
        )
        atomic_write_json(output_json, report)
        atomic_write_text(output_md, render_markdown(report))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Candidate quality status: {report['status']}")
    print(f"Candidate quality report: {output_json}")
    return 0 if report["status"] == "passed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
