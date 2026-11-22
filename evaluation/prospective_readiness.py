"""Verify a one-way product, protocol, proof, acceptance and approval chain."""
from __future__ import annotations

from pathlib import Path
import re

from cirrodata_skills.prospective_journal import (
    ARMS, BASELINE, PROFILE, PROTOCOL_SHA, Evidence, is_hash, require, timestamp, validate_identity,
)
from cirrodata_skills.release_binding import git
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from evaluation.prospective_quality import ERRORS, evaluate as score
from evaluation.prospective_regressions import engineering, quality
from scripts.validate_team_trial import REQUIRED_APPROVALS, REQUIRED_SCENARIOS

FORMAT = "cirrodata.prospective-acceptance/v1"
REVIEWERS = {"pilot_operator": "kingstar158", "release_owner": "jijiawei"}
CI_VERSIONS = {"3.10", "3.11", "3.12", "3.13", "3.14"}
IMPLEMENTATION_FILES = ("evaluation/prospective_quality.py", "evaluation/investigation_scoring.py",
                        "cirrodata_skills/prospective_journal.py", "evaluation/prospective_regressions.py",
                        "evaluation/prospective_readiness.py", "scripts/release_readiness.py")


def implementation(root):
    return {path: sha256_file(root / path) for path in IMPLEMENTATION_FILES}


def identity(evidence, entry, expected=None):
    validate_identity(entry["identity"])
    observed = entry["identity"]
    for name in ("wheel", "manifest"):
        ref = entry[name]
        evidence.read(ref, raw=True)
        require(ref["sha256"] == observed[name + "_sha256"], f"product {name} identity drift")
    manifest = evidence.read(entry["manifest"])
    require(manifest["source_commit"] == observed["commit"] and manifest["source_dirty"] is False
            and manifest["product_version"] == observed["version"]
            and any(artifact["sha256"] == observed["wheel_sha256"] for artifact in manifest["artifacts"]),
            "release manifest differs from product identity")
    require(expected is None or observed == expected, "proof does not bind this candidate's wheel or source")
    return observed


def verify_product(evidence, reference, root, exact):
    product = evidence.read(reference)
    require(product["format"] == "cirrodata.prospective-product/v1" and product["profile"] == PROFILE
            and set(product["arms"]) == set(ARMS) and product["scope"] in ("synthetic", "prospective"),
            "unsupported prospective product profile")
    require(product["protocol"]["sha256"] == PROTOCOL_SHA, "prospective protocol hash mismatch")
    evidence.read(product["protocol"], raw=True)
    require(product["implementation"] == implementation(root), "running assessment implementation differs")
    actual = {arm: identity(evidence, product["arms"][arm], exact if arm == "candidate" else None) for arm in ARMS}
    if product["scope"] == "prospective":
        require(all(actual["baseline"][key] == value for key, value in BASELINE.items()), "wrong frozen baseline")
    return product, actual


def verify_proof(evidence, reference, product_ref, product, actual):
    proof = evidence.read(reference)
    require(proof["format"] == "cirrodata.prospective-proof/v1" and proof["product"] == product_ref
            and proof["profile"] == PROFILE, "proof references a wrong product or profile")
    batch = evidence.read(proof["batch"])
    require(batch["protocol"] == product["protocol"] and batch["arms"] == actual and batch["scope"] == product["scope"]
            and timestamp(batch["locked_at"]) >= timestamp(product["frozen_at"]), "proof is not bound to a product frozen before selection")
    expected = evidence.read(proof["quality"])
    recomputed = score(evidence, proof["batch"], proof["results"])
    require(expected == recomputed and recomputed["status"] == "passed", "prospective score does not verify as passed")
    roles = set()
    require(len(proof["cold_recomputations"]) == 2, "two cold scoring receipts required")
    for ref in proof["cold_recomputations"]:
        record = evidence.read(ref)
        reviewer = record["reviewer"]
        require(isinstance(reviewer, str) and reviewer.strip() and reviewer not in roles and record["independent"] is True
                and record["quality"] == proof["quality"] and record["batch"] == proof["batch"]
                and record["results"] == proof["results"] and record["product"] == product_ref
                and record["implementation"] == product["implementation"], "cold recomputation binding drift")
        for artifact in ("stdout", "stderr", "command"):
            evidence.read(record[artifact], raw=True)
        require(record["exit_status"] == 0 and timestamp(record["completed_at"]) >= timestamp(batch["locked_at"]),
                "invalid cold recomputation receipt")
        roles.add(reviewer)
    return recomputed


def receipt(evidence, reference, kind, product_ref, scope):
    item = evidence.read(reference)
    require(item["format"] == kind and item["product"] == product_ref and item["scope"] == scope
            and item["status"] == "passed", f"invalid or blocked {kind} receipt")
    require(item["evidence"] and len(item["evidence"]) <= 48, "original receipt material required")
    for ref in item["evidence"]:
        evidence.read(ref, raw=True)
    return item


def verify_engineering(evidence, acceptance, exact, scope):
    product = acceptance["product"]
    regressions = acceptance["historical_regressions"]
    require(engineering(evidence, **regressions["engineering"], commit=exact["commit"])["status"] == "passed",
            "engineering nine-case regression failed")
    require(quality(evidence, **regressions["quality"], commit=exact["commit"])["status"] == "passed",
            "original quality nine-case regression failed")
    restore = receipt(evidence, acceptance["engineering"], "cirrodata.prospective-engineering/v1", product, scope)
    require(restore["automatic_edit_count"] == restore["evidence_mismatch_count"] == restore["overwritten_first_attempt_count"] == 0
            and type(restore["automatic_edit_count"]) is type(restore["evidence_mismatch_count"])
            is type(restore["overwritten_first_attempt_count"]) is int, "engineering safety gate failed")
    resumes = restore["restore_comparisons"]
    require(isinstance(resumes, list) and 2 <= len(resumes) <= 64
            and len({row["id"] for row in resumes}) == len(resumes), "two distinct restore comparisons required")
    for row in resumes:
        before, after = (evidence.read(row[key], raw=True) for key in ("before", "after"))
        require(before == after and type(row["repeated_blob_reads"]) is int and row["repeated_blob_reads"] == 0,
                "recovery result or physical reading drift")
    checks = restore["binding_drift_negatives"]
    require(isinstance(checks, list) and 1 <= len(checks) <= 64, "binding drift checks missing")
    for ref in checks:
        require(evidence.read(ref)["rejected"] is True, "binding drift was accepted")

    scenarios = acceptance["scenarios"]
    require(set(scenarios) == REQUIRED_SCENARIOS, "exact four scenario receipts required")
    for name, ref in scenarios.items():
        item = receipt(evidence, ref, "cirrodata.prospective-scenario/v1", product, scope)
        require(item["id"] == name and isinstance(item["operator"], str) and item["operator"].strip()
                and timestamp(item["completed_at"]) <= timestamp(acceptance["sealed_at"]),
                "scenario has a missing operator or wrong identity")
    ci = receipt(evidence, acceptance["ci"], "cirrodata.prospective-ci/v1", product, scope)
    require(ci["commit"] == exact["commit"] and ci["wheel_sha256"] == exact["wheel_sha256"]
            and set(ci["python"]) == CI_VERSIONS and all(value == "success" for value in ci["python"].values())
            and ci["package"] == "success", "CI does not cover this exact commit and wheel")
    if scope == "prospective":
        require(ci["provider"] == "github-actions" and type(ci["run_id"]) is int and ci["run_id"] > 0,
                "remote CI receipt required for an actual release")
        run = evidence.read(ci["run"])
        require(run["head_sha"] == exact["commit"] and run["id"] == ci["run_id"] and run["conclusion"] == "success",
                "raw GitHub run receipt differs")
        jobs = evidence.read(ci["jobs"])["jobs"]
        for name in {"release-package", *(f"test ({version})" for version in CI_VERSIONS)}:
            require(sum(job["name"] == name and job["conclusion"] == "success" for job in jobs) == 1,
                    f"CI job absent or unsuccessful: {name}")


def verify_approvals(evidence, refs, acceptance_ref, acceptance, exact):
    require(set(refs) == REQUIRED_APPROVALS, "exact two separate human approvals required")
    identities = set()
    for role, ref in refs.items():
        row = evidence.read(ref)
        reviewer = row["reviewer"]
        require(row["format"] == "cirrodata.prospective-release-approval/v1"
                and row["scope"] == acceptance["scope"] and row["role"] == role and row["decision"] == "approved"
                and row["acceptance"] == acceptance_ref and row["candidate"] == exact
                and isinstance(reviewer, str) and reviewer.strip() and reviewer.casefold() not in identities
                and timestamp(row["reviewed_at"]) >= timestamp(acceptance["sealed_at"]), "missing, stale or same-person approval")
        if acceptance["scope"] == "prospective":
            require(reviewer == REVIEWERS[role], "actual release approvals must come from the authorized human roles")
        identities.add(reviewer.casefold())


def check(root, evidence, acceptance_ref, approvals, exact, release_artifacts):
    acceptance = evidence.read(acceptance_ref)
    require(acceptance["format"] == FORMAT and acceptance["profile"] == PROFILE
            and acceptance["release_artifacts"] == release_artifacts, "acceptance profile or release artifacts differ")
    product, actual = verify_product(evidence, acceptance["product"], root, exact)
    require(acceptance["scope"] == product["scope"]
            and timestamp(acceptance["sealed_at"]) >= timestamp(product["frozen_at"]), "acceptance predates frozen product")
    score_result = verify_proof(evidence, acceptance["proof"], acceptance["product"], product, actual)
    verify_engineering(evidence, acceptance, exact, acceptance["scope"])
    verify_approvals(evidence, approvals, acceptance_ref, acceptance, exact)
    evidence.verify()
    synthetic = acceptance["scope"] == "synthetic"
    return {"status": "synthetic_only" if synthetic else "passed",
            "errors": ["synthetic evidence cannot authorize a real release"] if synthetic else [],
            "profile": PROFILE, "acceptance_sha256": acceptance_ref["sha256"],
            "score": {"checks": score_result["checks"], "metrics": score_result["metrics"]},
            "synthetic_chain_valid": synthetic, "candidate_commit": exact["commit"]}


def validate(root, directory, ref, approval_ref, *, wheel, manifest, archive, checksums):
    try:
        require(re.match(r"^0\.18(?:\.|$)", (root / "VERSION").read_text().strip()) is not None,
                "prospective profile is limited to 0.18 candidates")
        evidence = Evidence(directory)
        approval_list = evidence.read(approval_ref)
        require(approval_list["format"] == "cirrodata.prospective-approval-index/v1"
                and approval_list["acceptance"] == ref, "approval index does not identify acceptance")
        exact = {"commit": git(root, "rev-parse", "HEAD").decode().strip(),
                 "tree": git(root, "rev-parse", "HEAD^{tree}").decode().strip(),
                 "wheel_sha256": sha256_file(wheel), "manifest_sha256": sha256_file(manifest),
                 "version": (root / "VERSION").read_text().strip()}
        files = {"archive_sha256": sha256_file(archive), "checksums_sha256": sha256_file(checksums)}
        return check(root, evidence, ref, approval_list["approvals"], exact, files)
    except ERRORS as exc:
        return {"status": "blocked", "profile": PROFILE, "errors": [f"prospective acceptance: {exc}"]}
