#!/usr/bin/env python3
"""Bind a coding-agent patch proposal to the reviewed manifest and candidate patch."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

try:
    from scripts.apply_patch_plan import parse_candidate_patch_paths
    from scripts.artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text, sha256_file, validate_artifact_lineage
except ImportError:
    from apply_patch_plan import parse_candidate_patch_paths  # type: ignore
    from artifact_metadata import attach_artifact_metadata, atomic_write_json, atomic_write_text, sha256_file, validate_artifact_lineage  # type: ignore


VERSION = "2026-07-17-v1-agent-patch-proposal-contract"
SCHEMA_VERSION = "cirrodata.patch-proposal/v1"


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


def build_proposal(draft: Dict[str, Any], manifest: Dict[str, Any], patch_path: Path) -> Dict[str, Any]:
    patch_paths = parse_candidate_patch_paths(str(patch_path))
    allowed = strings(manifest.get("allowed_files")) + strings(manifest.get("allowed_test_files"))
    required_tests = strings(manifest.get("required_tests"))
    modifications = draft.get("modifications") if isinstance(draft.get("modifications"), list) else []
    intents: Dict[str, str] = {}
    for item in modifications:
        if isinstance(item, dict) and str(item.get("path") or "").strip():
            intents[str(item["path"]).strip()] = str(item.get("intent") or "").strip()
    expected_tests = strings(draft.get("expected_tests"))
    semantic = draft.get("semantic_change") if isinstance(draft.get("semantic_change"), dict) else {}
    root_cause = str(draft.get("root_cause") or "").strip()

    unauthorized = [path for path in patch_paths if path not in allowed]
    missing_intents = [path for path in patch_paths if not intents.get(path)]
    extra_intents = [path for path in intents if path not in patch_paths]
    missing_tests = [path for path in required_tests if path not in expected_tests]
    extra_tests = [path for path in expected_tests if path not in required_tests]
    missing_semantics = [key for key in ("before", "after") if not str(semantic.get(key) or "").strip()]
    blockers: List[str] = []
    if not root_cause:
        blockers.append("root_cause is required")
    if unauthorized:
        blockers.append("patch paths outside manifest: " + ", ".join(unauthorized))
    if missing_intents:
        blockers.append("missing per-file intent: " + ", ".join(missing_intents))
    if extra_intents:
        blockers.append("proposal intents not present in patch: " + ", ".join(extra_intents))
    if missing_tests or extra_tests:
        blockers.append(f"expected_tests must exactly match manifest required_tests; missing={missing_tests}, extra={extra_tests}")
    if missing_semantics:
        blockers.append("semantic_change missing: " + ", ".join(missing_semantics))

    return {
        "proposal_version": VERSION,
        "status": "ready_for_review" if not blockers else "blocked",
        "root_cause": root_cause,
        "modifications": [{"path": path, "intent": intents.get(path, "")} for path in patch_paths],
        "semantic_change": {
            "before": str(semantic.get("before") or "").strip(),
            "after": str(semantic.get("after") or "").strip(),
            "invariants": strings(semantic.get("invariants")),
        },
        "expected_tests": expected_tests,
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
        "candidate_patch": {"path": str(patch_path.resolve()), "sha256": sha256_file(patch_path)},
        "human_review_required": True,
        "blockers": blockers,
        "inputs": {},
    }


def render_markdown(report: Dict[str, Any]) -> str:
    lines = ["# Candidate Patch Proposal", "", f"- Status: `{report['status']}`", f"- Root cause: {report['root_cause']}", "", "## Modifications", ""]
    lines.extend(f"- `{item['path']}`: {item['intent']}" for item in report["modifications"])
    lines += ["", "## Semantic Change", "", f"- Before: {report['semantic_change']['before']}", f"- After: {report['semantic_change']['after']}", "", "## Expected Tests", ""]
    lines.extend(f"- `{path}`" for path in report["expected_tests"])
    if report["blockers"]:
        lines += ["", "## Blockers", ""] + [f"- {item}" for item in report["blockers"]]
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate a coding-agent patch proposal against a manifest and candidate patch.")
    parser.add_argument("--print-version", action="store_true")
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
        if not args.proposal_input or not args.patch:
            raise ProposalError("--proposal-input and --patch are required")
        draft_path = Path(args.proposal_input).expanduser().resolve()
        manifest_path = Path(args.manifest).expanduser().resolve()
        patch_path = Path(args.patch).expanduser().resolve()
        manifest = read_object(manifest_path)
        if manifest.get("schema_version") != "cirrodata.patch-edit-manifest/v1" or manifest.get("mode") != "patch_manifest":
            raise ProposalError("manifest must be an executable cirrodata.patch-edit-manifest/v1")
        lineage_errors = validate_artifact_lineage(manifest.get("artifact_metadata"))
        if lineage_errors:
            raise ProposalError("manifest lineage invalid: " + "; ".join(lineage_errors))
        report = build_proposal(read_object(draft_path), manifest, patch_path)
        report["inputs"] = {"proposal_input": str(draft_path), "manifest": str(manifest_path), "candidate_patch": str(patch_path)}
        report = attach_artifact_metadata(
            report,
            schema_version=SCHEMA_VERSION,
            artifact_type="patch_proposal",
            producer_name="patch_proposal.py",
            producer_version=VERSION,
            output_path=output_json,
            parent_paths=[str(draft_path), str(manifest_path), str(patch_path)],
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
