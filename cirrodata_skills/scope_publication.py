"""Serialize native Manifest production and cold-verify completed publications."""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from . import scope_proposal as scope, scope_resume
from .localization_review import inside
from .qualification import document, QualificationError
from .repair_cycle_bootstrap import sha256_file

STAGES = (
    "cirrodata-patch-plan",
    "cirrodata-context-pack",
    "spec-change",
    "apply-patch-plan",
    "validate-artifacts-strict",
)
PUBLICATION = "scope-review/publication.json"
MANIFEST = "patch-apply/patch-edit-manifest.json"
LOCK = "scope-review/publishing"
OUTPUTS = (
    "patch-plan.json",
    "patch-plan.md",
    "context-pack",
    "spec-change",
    "patch-apply",
    "scope-review/native-source.json",
)
NONCE = "CIRRODATA_SCOPE_PUBLICATION_NONCE"


def require_writer(run):
    owner = inside(run, run / LOCK / "owner")
    value = os.environ.get(NONCE)
    scope.require(
        value and owner.is_file() and owner.read_text() == value,
        "generate the native parents together with cirrodata-reviewed-patch-ready",
    )


def require_published(run, manifest, approval):
    receipt = document(inside(run, run / PUBLICATION))
    path = inside(run, run / MANIFEST)
    scope.require(
        receipt["format"] == "cirrodata.scope-publication/v1"
        and receipt["run_id"] == run.name
        and receipt["approval_sha256"] == sha256_file(approval)
        and receipt["manifest_sha256"] == sha256_file(path)
        and document(path) == manifest,
        "published Manifest or approval drift",
    )


def external_parents(run, manifest):
    """Recheck the producer's recorded index and optional input identities on reuse."""
    rows = {}
    for key in scope.PARENTS:
        path = inside(run, Path(manifest["inputs"][key]))
        for item in document(path)["artifact_metadata"]["parent_artifacts"]:
            source = Path(item["path"])
            if item["exists"]:
                scope.require(
                    source.is_file()
                    and not source.is_symlink()
                    and source.stat().st_size == item["size"]
                    and sha256_file(source) == item["sha256"],
                    f"native {key} parent changed: {source}",
                )
            else:
                scope.require(
                    not source.exists() and not source.is_symlink(),
                    f"previously absent native input now exists: {source}",
                )
            rows[str(source)] = item.get("sha256") if item["exists"] else None
    return rows


def publish(make, root, run, repo, approval, outputs):
    run, repo, approval = run.resolve(), repo.resolve(), approval.resolve()
    bound_run, _, proposal = scope_resume.approved(root, approval, repo)
    scope.require(
        run == bound_run and proposal.get("origin") == scope_resume.KIND,
        "publication requires this exact run and approved case",
    )
    scope.require(
        [p.resolve() for p in outputs]
        == [inside(run, run / item) for item in OUTPUTS[:-1]],
        "native outputs must use the canonical destinations in this approved run",
    )
    lock = inside(run, run / LOCK)
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise QualificationError(
            "native publication active or interrupted; inspect the existing lock before retry"
        ) from exc
    owner = lock / "owner"
    nonce = uuid4().hex
    try:
        owner.write_text(nonce)
        # Expand effective native recipes without executing a producer. Make inherits
        # the caller's command-line overrides via MAKEFLAGS. Bind the physical inputs
        # separately so a stable command string cannot hide changed file bytes.
        cmd = [make, "--no-print-directory", "ARTIFACT_PROFILE=patch-ready"]
        dry = subprocess.run(
            [*cmd, "-n", *STAGES], cwd=root, check=True, capture_output=True
        )
        invocation = hashlib.sha256(dry.stdout).hexdigest()
        marker = inside(run, run / PUBLICATION)
        manifest = inside(run, run / MANIFEST)
        if marker.exists():
            saved = document(marker)
            scope.require(
                saved["invocation_sha256"] == invocation,
                "effective native invocation changed",
            )
            current = document(manifest)
            scope.check_consumed(root, current, approval)
            scope.require(
                external_parents(run, current) == saved["parents"],
                "native input set differs",
            )
            print("Reused verified native Manifest:", manifest)
            return
        outputs = [inside(run, run / item) for item in OUTPUTS]
        scope.require(
            not any(p.exists() for p in outputs),
            "unpublished native outputs already exist; preserve this attempt",
        )
        try:
            env = {**os.environ, NONCE: nonce}
            for stage in STAGES:
                subprocess.run([*cmd, stage], cwd=root, env=env, check=True)
            current = document(manifest)
            scope._check_native_consumption(root, current, approval, publishing=True)
            parents = external_parents(run, current)
            scope.seal(
                run,
                marker.name,
                {
                    "format": "cirrodata.scope-publication/v1",
                    "run_id": run.name,
                    "invocation_sha256": invocation,
                    "approval_sha256": sha256_file(approval),
                    "manifest_sha256": sha256_file(manifest),
                    "parents": parents,
                },
            )
        except BaseException:
            # Nothing at these destinations existed on entry. Move only new products;
            # retain failure receipts, reproduction evidence, selection and approval.
            if not marker.exists():
                for p in outputs:
                    if p.exists():
                        dest = (
                            run
                            / "scope-review"
                            / "attempts"
                            / nonce
                            / p.relative_to(run)
                        )
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        p.rename(dest)
            raise
    finally:
        owner.unlink(missing_ok=True)
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("run", "repo", "approval"):
        parser.add_argument("--" + flag, required=True, type=Path)
    parser.add_argument("--outputs", nargs=5, type=Path, required=True)
    parser.add_argument("--make", required=True)
    args = parser.parse_args()
    try:
        publish(args.make, Path.cwd(), args.run, args.repo, args.approval, args.outputs)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.CalledProcessError,
    ) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
