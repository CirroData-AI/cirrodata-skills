#!/usr/bin/env python3
"""Bind a coding-agent candidate decision to one reviewed manifest and repository state."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

try:
    from scripts.artifact_metadata import (
        attach_artifact_metadata,
        atomic_write_json,
        atomic_write_text,
        sha256_file,
    )
    from scripts.patch_executor import (
        PatchExecutorError,
        dirty_paths,
        git_apply_check,
        parse_patch_paths,
        validate_manifest,
        validate_repo,
        validate_repo_binding,
    )
except ImportError:
    from artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text, sha256_file  # type: ignore
    from patch_executor import (  # type: ignore
        PatchExecutorError,
        dirty_paths,
        git_apply_check,
        parse_patch_paths,
        validate_manifest,
        validate_repo,
        validate_repo_binding,
    )


VERSION = "2026-08-01-v2.1-quality-coverage-contract"
SCHEMA_VERSION = "cirrodata.patch-proposal/v2"
DECISIONS = {"propose_patch", "blocked"}


class ProposalError(RuntimeError):
    pass


def read_object(path: Path) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProposalError(f"cannot read JSON object {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ProposalError(f"JSON root must be an object: {path}")
    return value


def strings(values: Any) -> List[str]:
    if not isinstance(values, list):
        return []
    return list(dict.fromkeys(str(value).strip() for value in values if str(value).strip()))


def build_proposal(
    draft: Dict[str, Any],
    manifest: Dict[str, Any],
    patch_path: Optional[Path],
    *,
    repository_binding: Optional[Dict[str, Any]] = None,
    manifest_sha256: str = "",
) -> Dict[str, Any]:
    decision = str(draft.get("decision") or "propose_patch").strip()
    allowed = strings(manifest.get("allowed_files")) + strings(manifest.get("allowed_test_files"))
    required_tests = strings(manifest.get("required_tests"))
    modifications = draft.get("modifications") if isinstance(draft.get("modifications"), list) else []
    intents: Dict[str, str] = {}
    for item in modifications:
        if isinstance(item, dict) and str(item.get("path") or "").strip():
            intents[str(item["path"]).strip()] = str(item.get("intent") or "").strip()
    semantic = draft.get("semantic_change") if isinstance(draft.get("semantic_change"), dict) else {}
    root_cause = str(draft.get("root_cause") or "").strip()
    expected_tests = strings(draft.get("expected_tests"))
    evidence_refs = strings(draft.get("evidence_refs"))
    source_policy = draft.get("source_policy") if isinstance(draft.get("source_policy"), dict) else {}
    declared_blockers = strings(draft.get("blockers"))
    test_coverage = []
    for item in draft.get("test_coverage") or []:
        if isinstance(item, dict):
            test_coverage.append({
                "semantic": str(item.get("semantic") or "").strip(),
                "tests": strings(item.get("tests")),
                "rationale": str(item.get("rationale") or "").strip(),
            })
    blockers: List[str] = []

    if decision not in DECISIONS:
        blockers.append(f"decision must be one of {sorted(DECISIONS)}")
    if not root_cause:
        blockers.append("root_cause is required")
    if not evidence_refs:
        blockers.append("evidence_refs is required")
    if source_policy.get("historical_fix_used") is not False:
        blockers.append("source_policy.historical_fix_used must be false")
    if source_policy.get("prior_run_candidate_used") is not False:
        blockers.append("source_policy.prior_run_candidate_used must be false")

    patch_paths: List[str] = []
    candidate_patch: Optional[Dict[str, Any]] = None
    if patch_path is not None and patch_path.is_file():
        patch_paths = parse_patch_paths(patch_path.read_text(encoding="utf-8"))
        candidate_patch = {"path": str(patch_path.resolve()), "sha256": sha256_file(patch_path)}

    unauthorized = [path for path in patch_paths if path not in allowed]
    missing_intents = [path for path in patch_paths if not intents.get(path)]
    extra_intents = [path for path in intents if path not in patch_paths]
    missing_tests = [path for path in required_tests if path not in expected_tests]
    extra_tests = [path for path in expected_tests if path not in required_tests]

    if decision == "propose_patch":
        if candidate_patch is None:
            blockers.append("candidate.patch is required for propose_patch")
        if unauthorized:
            blockers.append("patch paths outside manifest: " + ", ".join(unauthorized))
        if missing_intents:
            blockers.append("missing per-file intent: " + ", ".join(missing_intents))
        if extra_intents:
            blockers.append("proposal intents not present in patch: " + ", ".join(extra_intents))
        if missing_tests or extra_tests:
            blockers.append(f"expected_tests must exactly match manifest required_tests; missing={missing_tests}, extra={extra_tests}")
        missing_semantics = [key for key in ("before", "after") if not str(semantic.get(key) or "").strip()]
        if missing_semantics:
            blockers.append("semantic_change missing: " + ", ".join(missing_semantics))
        if declared_blockers:
            blockers.extend(declared_blockers)
    elif decision == "blocked":
        if candidate_patch is not None:
            blockers.append("blocked decision must not include candidate.patch")
        if not declared_blockers:
            blockers.append("blocked decision requires at least one blocker")
        blockers.extend(declared_blockers)

    binding = repository_binding or {}
    return {
        "proposal_version": VERSION,
        "decision": decision,
        "status": "ready_for_review" if decision == "propose_patch" and not blockers else "blocked",
        "root_cause": root_cause,
        "evidence_refs": evidence_refs,
        "source_policy": {
            "historical_fix_used": source_policy.get("historical_fix_used"),
            "prior_run_candidate_used": source_policy.get("prior_run_candidate_used"),
        },
        "modifications": [{"path": path, "intent": intents.get(path, "")} for path in patch_paths],
        "semantic_change": {
            "before": str(semantic.get("before") or "").strip(),
            "after": str(semantic.get("after") or "").strip(),
            "invariants": strings(semantic.get("invariants")),
        },
        "expected_tests": expected_tests,
        "test_coverage": test_coverage,
        "correspondence": {
            "patch_paths": patch_paths,
            "manifest_allowed_paths": allowed,
            "required_tests": required_tests,
            "unauthorized_paths": unauthorized,
            "missing_intents": missing_intents,
            "extra_intents": extra_intents,
            "missing_tests": missing_tests,
            "extra_tests": extra_tests,
        },
        "binding": {
            "run_id": str(binding.get("run_id") or ""),
            "repo_path": str(binding.get("path") or ""),
            "base_ref": str(binding.get("base_ref") or ""),
            "head_sha": str(binding.get("head_sha") or ""),
            "repo_state_sha256": str(binding.get("state_sha256") or ""),
            "manifest_sha256": manifest_sha256,
            "candidate_patch_sha256": str((candidate_patch or {}).get("sha256") or ""),
        },
        "candidate_patch": candidate_patch,
        "human_review_required": True,
        "blockers": list(dict.fromkeys(blockers)),
        "inputs": {},
    }


def render_markdown(report: Dict[str, Any]) -> str:
    lines = [
        "# Candidate Patch Proposal",
        "",
        f"- Status: `{report['status']}`",
        f"- Decision: `{report['decision']}`",
        f"- Root cause: {report['root_cause']}",
        "",
        "## Modifications",
        "",
    ]
    lines.extend(f"- `{item['path']}`: {item['intent']}" for item in report["modifications"])
    if not report["modifications"]:
        lines.append("- None")
    lines += [
        "",
        "## Semantic Change",
        "",
        f"- Before: {report['semantic_change']['before']}",
        f"- After: {report['semantic_change']['after']}",
        "",
        "## Expected Tests",
        "",
    ]
    lines.extend(f"- `{path}`" for path in report["expected_tests"])
    if report["blockers"]:
        lines += ["", "## Blockers", ""] + [f"- {item}" for item in report["blockers"]]
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate a coding-agent candidate decision against a manifest and repository state.")
    parser.add_argument("--print-version", action="store_true")
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--proposal-input", required=False, default="")
    parser.add_argument("--manifest", required=False, default=".skill-runs/patch-apply/patch-edit-manifest.json")
    parser.add_argument("--patch", required=False, default="")
    parser.add_argument("--output-dir", default=".skill-runs/patch-proposal")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.print_version:
        print(VERSION)
        return 0
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_json = output_dir / "patch-proposal.json"
    output_md = output_dir / "patch-proposal.md"
    if not args.force and (output_json.exists() or output_md.exists()):
        print(f"ERROR: output exists, pass --force to overwrite: {output_json}", file=sys.stderr)
        return 2
    try:
        if not args.proposal_input:
            raise ProposalError("--proposal-input is required")
        draft_path = Path(args.proposal_input).expanduser().resolve()
        manifest_path = Path(args.manifest).expanduser().resolve()
        patch_path = Path(args.patch).expanduser().resolve() if args.patch else None
        draft = read_object(draft_path)
        manifest = read_object(manifest_path)
        scope = validate_manifest(manifest)
        repo = validate_repo(args.repo_dir)
        repository_binding = {"path": str(repo), **validate_repo_binding(repo, scope)}
        decision = str(draft.get("decision") or "propose_patch").strip()
        if decision == "propose_patch" and (patch_path is None or not patch_path.is_file()):
            raise ProposalError("--patch is required for propose_patch")
        if decision == "blocked" and patch_path is not None and patch_path.is_file():
            raise ProposalError("--patch must be omitted for a blocked decision")
        report = build_proposal(
            draft,
            manifest,
            patch_path,
            repository_binding=repository_binding,
            manifest_sha256=sha256_file(manifest_path),
        )
        if report["status"] == "ready_for_review" and patch_path is not None:
            dirty = dirty_paths(repo, report["correspondence"]["patch_paths"])
            if dirty:
                report["blockers"].append("patch target files are already dirty: " + ", ".join(dirty))
            try:
                git_apply_check(repo, patch_path)
            except PatchExecutorError as exc:
                report["blockers"].append(f"git apply check failed: {exc}")
            if report["blockers"]:
                report["status"] = "blocked"
        report["inputs"] = {
            "proposal_input": str(draft_path),
            "manifest": str(manifest_path),
            "candidate_patch": str(patch_path) if patch_path is not None else "",
        }
        parent_paths = [str(draft_path), str(manifest_path)]
        if patch_path is not None:
            parent_paths.append(str(patch_path))
        report = attach_artifact_metadata(
            report,
            schema_version=SCHEMA_VERSION,
            artifact_type="patch_proposal",
            producer_name="patch_proposal.py",
            producer_version=VERSION,
            output_path=output_json,
            parent_paths=parent_paths,
        )
        atomic_write_json(output_json, report)
        atomic_write_text(output_md, render_markdown(report))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Patch proposal status: {report['status']}")
    print(f"Patch proposal written to: {output_json}")
    return 0 if report["status"] == "ready_for_review" else 2


if __name__ == "__main__":
    raise SystemExit(main())
