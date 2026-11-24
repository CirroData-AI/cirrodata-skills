"""Verify a one-way product, protocol, proof, acceptance and approval chain."""
from __future__ import annotations

from pathlib import Path
import re
from subprocess import TimeoutExpired

from cirrodata_skills.prospective_journal import (
    ARMS, BASELINE, PROFILE, PROTOCOL_SHA, Evidence, is_hash, read_json, require, timestamp,
    validate_identity, verify_command,
)
from cirrodata_skills.release_binding import bundled_worktree_errors, git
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


def implementation(root, *, revised=False, supplement=False, linked_fix=False):
    files = IMPLEMENTATION_FILES + (("evaluation/prospective_source.py",) if revised or supplement or linked_fix else ())
    if supplement or linked_fix:
        files += ("evaluation/prospective_supplement.py",)
    if linked_fix:
        files += ("evaluation/prospective_linked_fix.py", "evaluation/linked_fix_source.py",
                  "evaluation/linked_fix_collect.py", "evaluation/linked_fix_isolation.py", "evaluation/linked_fix_docker.py")
    return {path: sha256_file(root / path) for path in files}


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
    from evaluation import prospective_linked_fix, prospective_source, prospective_supplement

    revision = product.get("sampling_revision")
    supplemental = revision is not None and revision.get("sha256") == prospective_supplement.REVISION_SHA
    linked = revision is not None and revision.get("sha256") == prospective_linked_fix.REVISION_SHA
    if revision is not None:
        verifiers = {prospective_supplement.REVISION_SHA: prospective_supplement,
                     prospective_linked_fix.REVISION_SHA: prospective_linked_fix}
        verifiers.get(revision["sha256"], prospective_source).verify_revision(evidence, revision)
    require(product["implementation"] == implementation(root, revised=revision is not None,
                                                        supplement=supplemental, linked_fix=linked),
            "running assessment implementation differs")
    actual = {arm: identity(evidence, product["arms"][arm], exact if arm == "candidate" else None) for arm in ARMS}
    if product["scope"] == "prospective":
        require(all(actual["baseline"][key] == value for key, value in BASELINE.items()), "wrong frozen baseline")
    return product, actual


def verify_proof(evidence, reference, product_ref, product, actual, *, accepted_at=None):
    proof = evidence.read(reference)
    require(proof["format"] == "cirrodata.prospective-proof/v1" and proof["product"] == product_ref
            and proof["profile"] == PROFILE, "proof references a wrong product or profile")
    batch = evidence.read(proof["batch"])
    require(batch.get("sampling_revision") == product.get("sampling_revision")
            and ("sampling_revision" in batch) == ("sampling_revision" in product)
            and batch["protocol"] == product["protocol"] and batch["arms"] == actual and batch["scope"] == product["scope"]
            and timestamp(batch["locked_at"]) >= timestamp(product["frozen_at"]), "proof is not bound to a product frozen before selection")
    expected = evidence.read(proof["quality"])
    recomputed = score(evidence, proof["batch"], proof["results"])
    require(expected == recomputed and recomputed["status"] == "passed", "prospective score does not verify as passed")
    roles, executions, intents, destinations, original_outputs = set(), set(), set(), set(), set()
    require(len(proof["cold_recomputations"]) == 2, "two cold scoring receipts required")
    sealed_at = timestamp(evidence.read(proof["results"])["sealed_at"])
    for ref in proof["cold_recomputations"]:
        record = evidence.read(ref)
        reviewer = record["reviewer"]
        require(isinstance(reviewer, str) and reviewer.strip() and reviewer.casefold() not in roles
                and record["independent"] is True and record["quality"] == proof["quality"]
                and record["batch"] == proof["batch"] and record["results"] == proof["results"]
                and record["product"] == product_ref and record["implementation"] == product["implementation"],
                "cold recomputation binding drift")
        receipt = verify_command(evidence, record["execution"])
        intent = evidence.read(receipt["intent"])
        root = Path(record["execution_root"])
        recorded_output = Path(record["execution_output"])
        expected_argv = ["-m", "evaluation.prospective_quality", "--evidence", str(root),
                         "--batch", proof["batch"]["path"], "--batch-sha256", proof["batch"]["sha256"],
                         "--results", proof["results"]["path"], "--results-sha256", proof["results"]["sha256"],
                         "--output", str(recorded_output)]
        require(root.is_absolute() and recorded_output.is_absolute()
                and intent["argv"][1:] == expected_argv and bool(intent["argv"][0])
                and receipt["exit_status"] == 0 and receipt["termination"] == "process_exit",
                "cold scoring command or successful execution receipt missing")
        require(sealed_at <= timestamp(intent["started_at"]) <= timestamp(receipt["finished_at"])
                == timestamp(record["completed_at"]), "cold recomputation predates the sealed batch results")
        require(accepted_at is None or timestamp(record["completed_at"]) <= timestamp(accepted_at),
                "acceptance predates its cold recomputation evidence")
        require(record["output"]["sha256"] == proof["quality"]["sha256"]
                and evidence.read(record["output"]) == expected,
                "cold recomputation output differs from the recomputed quality proof")
        for observed, key in (
            (executions, record["execution"]["sha256"]),
            (intents, receipt["intent"]["sha256"]),
            (destinations, record["output"]["path"]),
            (original_outputs, str(root / recorded_output)),
        ):
            require(key not in observed, "cold scoring receipts reused an execution, intent or output")
            observed.add(key)
        roles.add(reviewer.casefold())
    return recomputed


def receipt(evidence, reference, kind, product_ref, scope):
    item = evidence.read(reference)
    require(item["format"] == kind and item["product"] == product_ref and item["scope"] == scope
            and item["status"] == "passed", f"invalid or blocked {kind} receipt")
    require(item["evidence"] and len(item["evidence"]) <= 48, "original receipt material required")
    for ref in item["evidence"]:
        evidence.read(ref, raw=True)
    return item


def command(evidence, ref, *, contains):
    receipt = verify_command(evidence, ref)
    intent = evidence.read(receipt["intent"])
    argv = intent["argv"]
    require(isinstance(argv, list) and argv and all(isinstance(arg, str) for arg in argv)
            and any(tuple(argv[i:i + len(contains)]) == contains for i in range(len(argv))),
            "wrong original command for prerequisite")
    return (receipt, intent, evidence.read(receipt["stdout"], raw=True), evidence.read(receipt["stderr"], raw=True))


def flags(argv, key):
    return argv[argv.index(key) + 1]


def readonly(value):
    return (value["allowed_files"] == [] and value["required_tests"] == []
            and value["automatic_mutation_authorized"] is False)


def ledger(evidence, ref, status, input_sha):
    rows = [read_json(line) for line in evidence.read(ref, raw=True).splitlines()]
    require(all(row["input_sha256"] == input_sha and type(row["bytes"]) is int and row["bytes"] >= 0
                and type(row.get("cache_bytes", 0)) is int and row.get("cache_bytes", 0) >= 0 for row in rows),
            "invalid original recovery ledger")
    require(sum(row["bytes"] for row in rows) == status["charged_read_bytes"]
            and sum(row.get("cache_bytes", 0) for row in rows) == status["charged_cache_read_bytes"],
            "recovery state and ledger costs differ")
    return rows


def verify_restore(evidence, row, install_root=None):
    reads = []
    for state, subcommand in (("before_status", "fragment-status"), ("before_read", "inspect-fragments"),
                              ("resumed_status", "fragment-status"), ("resumed_read", "inspect-fragments"),
                              ("after_status", "fragment-status")):
        result, intent, stdout, _ = command(evidence, row[state], contains=("replay", subcommand))
        verify_installed(intent, install_root)
        require(result["exit_status"] == 0, "recovery command exited unsuccessfully")
        value = read_json(stdout)
        if subcommand == "inspect-fragments":
            if "report" in value:
                wrapped = value
                raw_report = evidence.read(row[state + "_original"])
                require(wrapped["sha256"] == row[state + "_original"]["sha256"] and wrapped["report"] == raw_report,
                        "CLI fragment result differs from the persisted report")
                value = raw_report
        require(readonly(value) and value["run_id"] == flags(intent["argv"], "--run-id"),
                "recovery changed authority or run")
        reads.append((value, intent["argv"], timestamp(result["finished_at"])))
    before, first, resumed, repeat, after = [item[0] for item in reads]
    require([item[2] for item in reads] == sorted(item[2] for item in reads)
            and len({flags(item[1], "--workspace") for item in reads}) == 1
            and len({item[0]["run_id"] for item in reads}) == 1, "recovery command order or workspace drifted")
    require(first["input_sha256"] == repeat["input_sha256"] and first["baseline_commit"] == repeat["baseline_commit"]
            and first["request_sha256"] == repeat["request_sha256"]
            and first["sequence"] == before["completed_rounds"] + 1
            and repeat["sequence"] == resumed["completed_rounds"] + 1
            and after["completed_rounds"] == repeat["sequence"]
            and repeat["parent_sha256"] == resumed["parent_sha256"]
            and [(f["path"], f["blob_id"], f["offset"], f["length"], f["excerpt_sha256"]) for f in first["fragments"]]
            == [(f["path"], f["blob_id"], f["offset"], f["length"], f["excerpt_sha256"]) for f in repeat["fragments"]]
            and bool(first["fragments"]) and repeat["round_read_bytes"] == 0,
            "recovered fragments or repeated source reads differ")
    original = ledger(evidence, row["ledger_before"], resumed, first["input_sha256"])
    final = ledger(evidence, row["ledger_after"], after, first["input_sha256"])
    require(final[:len(original)] == original and all(item["bytes"] == 0 for item in final[len(original):])
            and after["charged_read_bytes"] == resumed["charged_read_bytes"], "recovery rewrote or reread original source")
    return first["input_sha256"]


def worktree(evidence, captures, *, same_commit=True):
    def state(ref):
        value = evidence.read(ref)
        require(is_hash(value["head"], 40) and is_hash(value["tree"], 40)
                and value["porcelain"] == "", "required worktree state was not clean")
        result, _, stdout, _ = command(evidence, value["identity_command"], contains=("rev-parse", "HEAD", "HEAD^{tree}"))
        require(result["exit_status"] == 0 and stdout.decode().splitlines() == [value["head"], value["tree"]],
                "original Git identity output differs")
        result, _, stdout, _ = command(evidence, value["status_command"], contains=("status", "--porcelain"))
        require(result["exit_status"] == 0 and not stdout, "original Git worktree status differs")
        return value["head"], value["tree"]
    before = state(captures["before"])
    after = state(captures["after"])
    if same_commit:
        require(before == after, "scenario mutated source worktree")
    return after


def verify_installed(intent, install_root):
    if install_root is not None:
        require(intent["environment"]["PYTHONPATH"] == install_root, "scenario command did not use exact installation")
        embedded = [arg for arg in intent["argv"] if arg.endswith(".py") and Path(arg).is_absolute()]
        require(all(Path(arg).is_relative_to(Path(install_root)) for arg in embedded),
                "scenario script belongs to another installation")


def verify_scenario(evidence, item, exact, install_root=None):
    sid = item["id"]
    if sid == "fresh_install_and_skill_discovery":
        result, intent, _, _ = command(evidence, item["install"], contains=("pip", "install", "--no-index"))
        require(result["exit_status"] == 0 and item["wheel_sha256"] == exact["wheel_sha256"],
                "candidate offline install did not verify")
        require(evidence.read(item["wheel"], raw=True) and item["wheel"]["sha256"] == exact["wheel_sha256"]
                and Path(intent["argv"][-1]).name == Path(item["wheel"]["path"]).name,
                "actual install argv did not identify the released wheel")
        result, root_intent, stdout, _ = command(evidence, item["root"], contains=("root", "--json"))
        verify_installed(root_intent, flags(intent["argv"], "--target"))
        discovered = read_json(stdout)
        require(result["exit_status"] == 0 and discovered["version"] == exact["version"]
                and discovered["root"] == str(Path(flags(intent["argv"], "--target")) / "share/cirrodata-skills"),
                "installed CLI did not discover its own bundle")
        result, validation_intent, _, _ = command(evidence, item["skill_validation"], contains=("validate",))
        verify_installed(validation_intent, flags(intent["argv"], "--target"))
        require(result["exit_status"] == 0, "installed Skill validation failed")
        return flags(intent["argv"], "--target")
    elif sid == "candidate_prepare_without_worktree_mutation":
        worktree(evidence, item["source"])
        result, intent, _, _ = command(evidence, item["preparation"], contains=("candidate-cycle", "CANDIDATE_CYCLE_ACTION=prepare"))
        verify_installed(intent, install_root)
        state = evidence.read(item["loop_state"])
        binding = state["candidate_generation"]
        require(result["exit_status"] == 0 and binding["attempt"]["status"] == "prepared"
                and binding["attempt"]["manifest_immutable"] is True
                and binding["policy"]["target_worktree_mutation_allowed"] is False,
                "candidate prepare did not preserve the execution boundary")
    elif sid == "environment_blocked_stops_commit":
        worktree(evidence, item["source"])
        runtime = evidence.read(item["runtime_report"])
        verification = evidence.read(item["verification_report"])
        result, intent, _, _ = command(evidence, item["commit_attempt"], contains=("--execute",))
        verify_installed(intent, install_root)
        denied = evidence.read(item["denied_plan"])
        require(result["exit_status"] != 0 and runtime["status"] == verification["status"] == "environment_blocked"
                and any(Path(arg).name == "commit_planner.py" for arg in intent["argv"])
                and denied["status"] == "failed" and denied["commit"]["sha"] == "" and not denied["approval"]["provided"]
                and denied["verification"]["sha256"] == item["verification_report"]["sha256"]
                and any("environment_blocked" in blocker for blocker in denied["blockers"]),
                "environment guard did not stop commit")
    else:
        result, intent, _, _ = command(evidence, item["delivery_plan"], contains=("--verification-report",))
        verify_installed(intent, install_root)
        verification = evidence.read(item["verification_report"])
        plan = evidence.read(item["plan_report"])
        snapshots = evidence.read(item["historical_snapshots"])
        require(result["exit_status"] == 0 and "--execute" not in intent["argv"]
                and any(Path(arg).name == "commit_planner.py" for arg in intent["argv"])
                and verification["status"] == "issue_verified" and all(verification["checks"].values())
                and plan["verification"]["sha256"] == item["verification_report"]["sha256"]
                and plan["status"] == "ready" and plan["commit"]["sha"] == "" and not plan["blockers"]
                and plan["approval"]["required"] is True and plan["approval"]["provided"] is False
                and snapshots["before"] == snapshots["after"] and snapshots["execution_requested"] is False,
                "historical issue verification and exact read-only delivery planning differ")


def verify_engineering(evidence, acceptance, exact, scope, history_sources):
    product = acceptance["product"]
    regressions = acceptance["historical_regressions"]
    require(engineering(evidence, **regressions["engineering"], commit=exact["commit"])["status"] == "passed",
            "engineering nine-case regression failed")
    require(quality(evidence, **regressions["quality"], commit=exact["commit"], sources=history_sources)["status"] == "passed",
            "original quality nine-case regression failed")
    restore = receipt(evidence, acceptance["engineering"], "cirrodata.prospective-engineering/v1", product, scope)
    scenarios = acceptance["scenarios"]
    require(set(scenarios) == REQUIRED_SCENARIOS, "exact four scenario receipts required")
    by_name = {}
    for name, ref in scenarios.items():
        item = receipt(evidence, ref, "cirrodata.prospective-scenario/v1", product, scope)
        require(item["id"] == name and isinstance(item["operator"], str) and item["operator"].strip()
                and timestamp(item["completed_at"]) <= timestamp(acceptance["sealed_at"]),
                "scenario has a missing operator or wrong identity")
        by_name[name] = item
    fresh = "fresh_install_and_skill_discovery"
    install_root = verify_scenario(evidence, by_name.pop(fresh), exact)
    for item in by_name.values():
        verify_scenario(evidence, item, exact, install_root)

    restores = restore["restore_comparisons"]
    require(isinstance(restores, list) and 2 <= len(restores) <= 64
            and len({row["id"] for row in restores}) == len(restores), "two distinct restore comparisons required")
    restored_runs = [verify_restore(evidence, row, install_root) for row in restores]
    require(len(set(restored_runs)) == len(restored_runs), "distinct recovery runs required")
    checks = restore["binding_drift_negatives"]
    require(isinstance(checks, list) and {row["kind"] for row in checks} >= {"source", "index"}
            and len(checks) <= 64, "source and index binding drift checks required")
    for row in checks:
        result, intent, stdout, stderr = command(evidence, row["command"], contains=("replay", "investigate-v2"))
        verify_installed(intent, install_root)
        marker = b"INDEX_BASELINE_MISMATCH" if row["kind"] == "source" else b"INDEX_CONTENT_MISMATCH"
        before, after = (evidence.read(row[key]) for key in ("before", "after"))
        require(result["exit_status"] != 0 and not stdout and marker in stderr and before == after
                and is_hash(before["doris_commit"], 40) and is_hash(before["doris_tree"], 40)
                and is_hash(before["input_sha256"]) and is_hash(before["original_outcome_sha256"]),
                "binding drift was not rejected with original binding evidence")
    ci = receipt(evidence, acceptance["ci"], "cirrodata.prospective-ci/v1", product, scope)
    verify_ci(evidence, ci, exact, scope)


def verify_ci(evidence, ci, exact, scope):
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


def check(root, evidence, acceptance_ref, approvals, exact, release_artifacts, history_sources=None):
    acceptance = evidence.read(acceptance_ref)
    require(acceptance["format"] == FORMAT and acceptance["profile"] == PROFILE
            and acceptance["release_artifacts"] == release_artifacts, "acceptance profile or release artifacts differ")
    product, actual = verify_product(evidence, acceptance["product"], root, exact)
    require(acceptance["scope"] == product["scope"]
            and timestamp(acceptance["sealed_at"]) >= timestamp(product["frozen_at"]), "acceptance predates frozen product")
    score_result = verify_proof(evidence, acceptance["proof"], acceptance["product"], product, actual,
                                accepted_at=acceptance["sealed_at"])
    verify_engineering(evidence, acceptance, exact, acceptance["scope"], history_sources)
    verify_approvals(evidence, approvals, acceptance_ref, acceptance, exact)
    evidence.verify()
    synthetic = acceptance["scope"] == "synthetic"
    return {"status": "synthetic_only" if synthetic else "passed",
            "errors": ["synthetic evidence cannot authorize a real release"] if synthetic else [],
            "profile": PROFILE, "acceptance_sha256": acceptance_ref["sha256"],
            "score": {"checks": score_result["checks"], "metrics": score_result["metrics"]},
            "synthetic_chain_valid": synthetic, "candidate_commit": exact["commit"]}


def validate(root, directory, ref, approval_ref, *, wheel, manifest, archive, checksums, history_sources=None):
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
        require(not bundled_worktree_errors(root, root / "release/team-trial-plan.yaml"), "packaged worktree drift")
        files = {"archive_sha256": sha256_file(archive), "checksums_sha256": sha256_file(checksums)}
        return check(root, evidence, ref, approval_list["approvals"], exact, files, history_sources)
    except ERRORS + (TimeoutExpired,) as exc:
        return {"status": "blocked", "profile": PROFILE, "errors": [f"prospective acceptance: {exc}"]}
