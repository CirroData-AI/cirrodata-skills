#!/usr/bin/env python3
"""Evaluate whether a CirroData candidate is ready for human tag and release actions."""

from __future__ import annotations

import argparse
import json
import re
import zipfile
import subprocess
import sys
from pathlib import Path

import yaml

try:
    from .release_archive import sha256, validate_archive
    from .validate_team_trial import validate as validate_team_trial
except ImportError:
    from release_archive import sha256, validate_archive
    from validate_team_trial import validate as validate_team_trial


VERSION = "2026-11-28-v8-agent-handoff-binding"
ROOT = Path(__file__).resolve().parents[1]


def approval_matches_patch(approval, candidate_digest, trial_digest, artifact_digest):
    return (approval.get("candidate_binding_sha256") == candidate_digest
            and approval.get("release_artifact_set_sha256") == artifact_digest
            and approval.get("trial_sha256") == trial_digest)


def recommended_tag(product_version: str) -> str:
    return "v" + re.sub(r"(a|b|rc)(\d+)$", r"-\1\2", product_version)


def git_result(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        text=True,
        capture_output=True,
        check=False,
    )


def evaluate(
    *,
    root: Path,
    wheel: Path,
    manifest_path: Path,
    archive_path: Path,
    checksums: Path,
    team_trial_plan: Path,
    prospective: tuple[Path, dict, dict, Path | None] | None = None,
) -> dict:
    errors = validate_archive(wheel, manifest_path, archive_path, checksums, root)
    archive_valid = not errors
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    product_version = (root / "VERSION").read_text(encoding="utf-8").strip()
    patch = product_version in {"0.18.1", "0.19.0", "0.19.1", "0.19.2"}
    trial_snapshot = sha256(team_trial_plan) if patch and team_trial_plan.is_file() else None
    if patch and prospective is not None:
        errors.append("patch cannot select prospective acceptance")
        prospective = None
    if prospective is None:
        from cirrodata_skills.release_binding import validate_binding
        from cirrodata_skills.release_investigation_quality import validate_quality

        trial_errors, trial = validate_team_trial(team_trial_plan, root / "VERSION", require_passed=True)
        errors.extend(trial_errors)
        if not patch:
            errors.extend(validate_binding(root, team_trial_plan))
        if product_version in {"0.19.1", "0.19.2"}:
            quality_assets = {"wheel": wheel, "manifest": manifest_path, "archive": archive_path,
                              "checksums": checksums} if archive_valid else None
            investigation_quality = validate_quality(root, team_trial_plan, fragment_assets=quality_assets)
        else:
            investigation_quality = validate_quality(root, team_trial_plan)
    else:
        from evaluation.prospective_readiness import validate

        directory, acceptance, approvals, history_sources = prospective
        trial = {"source": "external_prospective_acceptance"}
        if team_trial_plan.resolve() != (root / "release/team-trial-plan.yaml").resolve():
            errors.append("prospective acceptance and a separate legacy trial plan cannot be mixed")
        investigation_quality = validate(root, directory, acceptance, approvals, wheel=wheel,
                                         manifest=manifest_path, archive=archive_path, checksums=checksums,
                                         history_sources=history_sources)
    errors.extend(investigation_quality["errors"])
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        manifest = {}
        errors.append(f"cannot read release manifest: {exc}")
    if manifest.get("product_version") != product_version:
        errors.append("release manifest product_version does not match VERSION")
    if manifest.get("source_dirty") is not False:
        errors.append("release manifest was not built from a clean source tree")
    if investigation_quality["status"] == "passed_with_exception":
        from cirrodata_skills.release_binding import SCHEMA, binding_digest

        exception = investigation_quality['release_exception']
        expected_binding = {'schema_version': SCHEMA, 'candidate_commit': investigation_quality['candidate_commit'],
                            'product_fingerprint': exception['product_fingerprint']}
        if manifest.get('approval_candidate') != expected_binding:
            errors.append('release artifacts do not bind the exact exception candidate')
        try:
            plan = yaml.safe_load(team_trial_plan.read_text())
            artifact_set = binding_digest({k: sha256(path) for k, path in (
                ('wheel', wheel), ('manifest', manifest_path), ('archive', archive_path), ('checksums', checksums))})
            exception['artifact_set_sha256'] = artifact_set
            for approval in plan['approvals']:
                if approval['status'] == 'approved' and approval.get('release_artifact_set_sha256') != artifact_set:
                    errors.append(f"approval {approval['role']} does not bind the exception release artifacts")
        except (OSError, ValueError, TypeError, AttributeError, KeyError, yaml.YAMLError):
            errors.append('cannot verify approval bindings for the exception release artifacts')
    if patch:
        from cirrodata_skills.release_binding import binding_digest, candidate_binding, bundled_worktree_errors
        from scripts.validate_release_bundle import validate_manifest, validate_wheel

        patch_errors = []
        valid_roles = 0
        try:
            tracked = root / "release/team-trial-plan.yaml"
            binding = candidate_binding(root, tracked)
            patch_errors.extend(bundled_worktree_errors(root, tracked))
            plan = yaml.safe_load(team_trial_plan.read_bytes())
            if prospective is not None or plan.get("candidate_binding") != binding or manifest.get("approval_candidate") != binding:
                patch_errors.append("patch trial and manifest must bind the exact candidate")
            template = yaml.safe_load(tracked.read_bytes())
            if {r["id"]: r["description"] for r in template["scenarios"]} != {
                    r["id"]: r["description"] for r in plan["scenarios"]}:
                patch_errors.append("trial scenario descriptions differ from the frozen plan")
            wheel_errors, metadata = validate_wheel(wheel)
            patch_errors.extend(wheel_errors)
            patch_errors.extend(validate_manifest(manifest_path, wheel, product_version))
            if metadata.get("product_version") != product_version:
                patch_errors.append("patch wheel version mismatch")
            artifacts = binding_digest({key: sha256(path) for key, path in (
                ("wheel", wheel), ("manifest", manifest_path), ("archive", archive_path), ("checksums", checksums))})
            trial_digest = binding_digest({key: value for key, value in plan.items() if key != "approvals"})
            if trial_snapshot != sha256(team_trial_plan):
                patch_errors.append("trial plan changed during verification")
            trial["trial_sha256"] = trial_digest
            trial["release_artifact_set_sha256"] = artifacts
            if plan.get("trial_wheel_sha256") != sha256(wheel):
                patch_errors.append("trial wheel digest mismatch")
            valid_subject = not patch_errors and archive_valid and not [e for e in trial_errors if not e.endswith(" is not approved")]
            if product_version in {"0.19.1", "0.19.2"} and investigation_quality["status"] != "passed":
                valid_subject = False
            for approval in plan["approvals"]:
                if approval.get("status") == "approved" and not approval_matches_patch(
                        approval, binding_digest(binding), trial_digest, artifacts):
                    patch_errors.append("patch approval must bind candidate, trial and assets: " + approval["role"])
                elif approval.get("status") == "approved" and valid_subject:
                    valid_roles += 1
        except (OSError, ValueError, KeyError, AttributeError, TypeError, zipfile.BadZipFile, yaml.YAMLError) as exc:
            patch_errors.append("invalid patch release binding: " + str(exc))
        if not archive_valid:
            patch_errors.append("invalid release artifact set")
        errors.extend(patch_errors)
        trial_errors.extend(patch_errors)
        trial["approved_roles"] = valid_roles
    head = git_result(root, "rev-parse", "HEAD")
    status = git_result(root, "status", "--porcelain")
    head_sha = head.stdout.strip() if head.returncode == 0 else None
    if not head_sha:
        errors.append("cannot determine source HEAD")
    elif manifest.get("source_commit") != head_sha:
        errors.append("release manifest source_commit does not match current HEAD")
    if status.returncode != 0:
        errors.append("cannot inspect source tree status")
    elif status.stdout.strip():
        errors.append("source tree is not clean")
    return {
        "schema_version": "cirrodata.release-readiness/v1",
        "status": "ready_for_human_release" if not errors else "blocked",
        "product_version": product_version,
        "recommended_tag": recommended_tag(product_version),
        "source_commit": head_sha,
        "archive": str(archive_path),
        "checksums": str(checksums),
        "team_trial": trial,
        "team_trial_errors": trial_errors if prospective is None else investigation_quality["errors"],
        "investigation_quality": investigation_quality,
        "errors": errors,
        "automatic_release_authorized": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--wheel", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--checksums", required=True, type=Path)
    parser.add_argument("--team-trial-plan", required=True, type=Path)
    parser.add_argument("--team-trial-report", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--quality-profile", help="Explicit versioned prospective profile")
    parser.add_argument("--acceptance-root", type=Path)
    parser.add_argument("--acceptance")
    parser.add_argument("--acceptance-sha256")
    parser.add_argument("--approval-index")
    parser.add_argument("--approval-index-sha256")
    parser.add_argument("--history-sources", type=Path)
    args = parser.parse_args()
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    arguments = (args.quality_profile, args.acceptance_root, args.acceptance, args.acceptance_sha256,
                 args.approval_index, args.approval_index_sha256)
    prospective = None
    if any(value is not None for value in arguments) or args.history_sources is not None:
        from cirrodata_skills.prospective_journal import PROFILE

        if args.quality_profile != PROFILE or not all(arguments):
            parser.error("approved prospective profile, evidence root and both hash-bound references required")
        prospective = (args.acceptance_root, {"path": args.acceptance, "sha256": args.acceptance_sha256},
                       {"path": args.approval_index, "sha256": args.approval_index_sha256}, args.history_sources)
    inputs = (args.wheel, args.manifest, args.archive, args.checksums, args.team_trial_plan)
    outputs = [args.output] + ([args.team_trial_report] if args.team_trial_report else [])
    for index, output in enumerate(outputs):
        for other in (*inputs, *outputs[:index]):
            if output.resolve() == other.resolve() or (output.exists() and other.exists() and output.samefile(other)):
                parser.error("report output must be separate from release inputs and other reports")
    report = evaluate(
        root=args.root.resolve(),
        wheel=args.wheel.resolve(),
        manifest_path=args.manifest.resolve(),
        archive_path=args.archive.resolve(),
        checksums=args.checksums.resolve(),
        team_trial_plan=args.team_trial_plan.resolve(),
        prospective=prospective,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.team_trial_report:
        trial_errors = report.get("team_trial_errors", report["errors"])
        trial_details = report["team_trial"]
        trial_report = {
            "status": "passed" if not trial_errors else "blocked",
            "errors": trial_errors,
            **trial_details,
        }
        args.team_trial_report.parent.mkdir(parents=True, exist_ok=True)
        args.team_trial_report.write_text(json.dumps(trial_report, indent=2) + "\n", encoding="utf-8")
    print(f"Release readiness: {report['status']}")
    print(f"Report written: {args.output}")
    for error in report["errors"]:
        print(f"ERROR: {error}")
    return 0 if report["status"] == "ready_for_human_release" else 1


if __name__ == "__main__":
    raise SystemExit(main())
