from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import subprocess
import sys

import pytest

from cirrodata_skills.prospective_journal import (
    ARMS, LIMITS, PROFILE, PROTOCOL_SHA, Evidence, PairJournal, cli_args, digest, execution_env, json_bytes,
    seal, snapshot, installation_digest, wheel_payload_digest,
)
from cirrodata_skills.repair_cycle_bootstrap import create_contract
from evaluation import prospective_quality as assess
from evaluation import prospective_readiness as readiness
from scripts.build_repo_index import build_index
from tests.prospective_source_fixture import revised_archives

T0 = datetime(2026, 11, 22, tzinfo=timezone.utc)
SOURCE = "src/value.cpp"
TEST = "tests/value.cpp"
NOISE = "other/math.cpp"


def stamp(seconds):
    return (T0 + timedelta(seconds=seconds)).isoformat()


def git(path, *argv):
    return subprocess.check_output(["git", "-C", str(path), *argv], stderr=subprocess.PIPE)


@pytest.fixture
def common(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    for name in (SOURCE, TEST, NOISE):
        path = repo / name
        path.parent.mkdir()
        path.write_text("int sample_value(int x) { return x + 1; }\n")
    git(repo, "init", "-q")
    git(repo, "add", ".")
    git(repo, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-qm", "synthetic")
    index = tmp_path / "index"
    build_index(repo, index, 512, False, [], True)
    evidence = Evidence(tmp_path)
    locked = snapshot(repo, index)
    blobs = assess.tree_blobs(git(repo, "ls-tree", "-rtz", "--full-tree", "HEAD"), locked["doris_tree"])
    tree = tmp_path / "tree"
    tree.write_bytes(git(repo, "ls-tree", "-rtz", "--full-tree", "HEAD"))
    assert set(blobs) == {SOURCE, TEST, NOISE}
    return evidence, repo, index, locked, blobs


def make_ref(evidence, name, value):
    path = evidence.root / name
    seal(path, value)
    return evidence.reference(path)


def relative_ref(journal, name, value):
    return make_ref(journal.evidence, (journal.path / name).relative_to(journal.evidence.root).as_posix(), value)


def fake_command(journal, folder, stage, argv, fd=0, *, install=None, release=None, at=4, report=None, stdout=None):
    relative = folder.relative_to(journal.path).as_posix()
    data = [("intent.json", {"argv": argv, "started_at": stamp(at), "release": release,
                             "environment": execution_env(install), "cwd": str(folder), "timeout_seconds": 300}),
            ("stdout", (stdout or b"") if report is None else json_bytes(report)), ("stderr", b"")]
    refs = {name.split(".")[0]: relative_ref(journal, f"{relative}/{stage}.{name}", value)
            for name, value in data}
    record = {**refs, "exit_status": 0, "termination": "process_exit", "wall_seconds": 0.01, "finished_at": stamp(at + 1)}
    relative_ref(journal, f"{relative}/{stage}.exit.json", record)
    return record


def stage_pair(common, case_id="syn-001", *, identity=None, targets=None, payloads=None, batch_id="batch-synthetic"):
    top, repo, index, exact, blobs = common
    journal = PairJournal(top.root / case_id, export_root=top.root)
    input_raw = f"Synthetic adjustment of sample_value for case {case_id}\n".encode()
    case = {**exact, "case_id": case_id, "batch_id": batch_id, "query": "Synthetic sample_value calculation",
            "profile": PROFILE, "protocol_sha256": PROTOCOL_SHA, "scope": "synthetic", "limits": LIMITS,
            "repo": str(repo), "index": str(index), "input_sha256": digest(input_raw),
            "arms": {arm: {**(identity or {}).get(arm, {"commit": "1" * 40, "version": "0.18.fixture"}),
                          "wheel": str(top.root / f"{arm}.whl")} for arm in ARMS},
            "input_suffix": ".yaml", "environment": {"executable": "python", "variables": execution_env()},
            "registered_at": stamp(2)}
    relative_ref(journal, "input.original", input_raw)
    case_ref = relative_ref(journal, "case.json", case)
    for arm in targets if targets is not None else ARMS:
        path, run_id = f"{arm}/first", f"first-{arm}"
        folder = journal.path / path
        reg_ref = relative_ref(journal, path + "/registration.json",
                           {"case": case_ref, "arm": arm, "attempt": "first", "registered_at": stamp(3),
                            "parent": None, "run_id": run_id, "snapshot": exact})
        raw = relative_ref(journal, f"{path}/workspace/inputs/{run_id}/issue.yaml", input_raw)
        contract = create_contract(workspace_value=str(folder / "workspace"), run_id=run_id, repo_value=str(repo),
                                   base_ref=exact["doris_commit"], query=case["query"],
                                   evidence_values=[str(journal.evidence.at(raw["path"]))],
                                   control_root_value=str(Path(__file__).resolve().parents[1]))
        copied = relative_ref(journal, path + "/contract.original.json", contract.read_bytes())
        install = folder / "installed"
        seal(install / "fixture", b"fixture")
        prepare = {"registration": reg_ref, "input": raw, "contract": copied, "run_id": run_id, "sealed_at": stamp(5),
                   "original_workspace_contract_sha256": copied["sha256"], "snapshot": exact,
                   "installation_sha256": installation_digest(install),
                   "wheel_payload_sha256": (payloads or {}).get(arm, "b" * 64), "commands": {}}
        for name in ("install", "root", "bootstrap"):
            output, target = b"", install
            if name == "install":
                argv = ["python", "-m", "pip", "install", "--no-index", "--no-deps", "--disable-pip-version-check",
                        "--target", str(install), case["arms"][arm]["wheel"]]
                target = None
            elif name == "root":
                argv = ["python", *cli_args("root", "--json")[1:]]
                output = json_bytes({"root": str(install / "share/cirrodata-skills"), "version": case["arms"][arm]["version"]})
            else:
                argv = ["python", *cli_args("bootstrap", "--workspace", str(folder / "workspace"), "--run-id", run_id,
                        "--repo", str(repo), "--base-ref", exact["doris_commit"], "--query", case["query"],
                        "--evidence", str(journal.evidence.at(raw["path"])))[1:]]
                output = (json_bytes({"results": [{"path": str(contract), "status": "pass", "errors": []}]})
                          + f"Repair-cycle input ready: {contract}\n".encode())
            fake_command(journal, folder, name, argv, at=3, stdout=output, install=target)
            prepare["commands"][name] = journal.evidence.reference(folder / (name + ".exit.json"))
        relative_ref(journal, path + "/prepared.json", prepare)
    return journal, case


def report_for(case, prepared, arm, blobs, *, hit, empty=False):
    paths = [] if empty else [SOURCE, NOISE, *([TEST] if hit else [])]
    return {
        "schema_version": "cirrodata.localization-investigation/v2", "mode": "investigation_only",
        "run_id": prepared["run_id"], "baseline_commit": case["doris_commit"], "input_sha256": prepared["contract"]["sha256"],
        "automatic_mutation_authorized": False, "allowed_files": [], "allowed_test_files": [], "required_tests": [],
        "search_terms": ["sample_value"], "files": [
            {"path": path, "blob_id": blobs[path], "kind": "test" if path == TEST else "source", "editable": False}
            for path in paths],
        "problem_features": {"query_source": {"sha256": case["input_sha256"]}},
        "relation_binding": {"relations_sha256": case["index_sha256"]["relations.jsonl"]},
        "budget": {**LIMITS, "selected_files": len(paths), "inspected_files": len(paths), "inspected_bytes": len(paths) * 42,
                   "golden_files": 0, "golden_bytes": 0, "total_search_probes": 1,
                   "native_companions": {"files_sha256": case["index_sha256"]["files.jsonl"]},
                   "business_navigation": {"symbols_sha256": case["index_sha256"]["symbols.jsonl"]}},
    }


def finish_pair(common, journal, case, *, hit, empty=False):
    top, _, _, exact, blobs = common
    ref = journal.evidence.reference(journal.path / "case.json")
    arms = {arm: journal.evidence.reference(journal.path / arm / "first/prepared.json") for arm in ARMS}
    release = relative_ref(journal, "released.json", {"case": ref, "arms": arms, "released_at": stamp(6)})
    outcomes = {}
    for arm in ARMS:
        folder = journal.path / arm / "first"
        prepared = journal.evidence.read(arms[arm])
        report = report_for(case, prepared, arm, blobs, hit=hit and arm == "candidate", empty=empty)
        argv = cli_args("replay", "investigate-v2", "--workspace", str(folder / "workspace"),
                        "--run-id", prepared["run_id"], "--index-dir", case["index"], "--max-files", "11", "--max-terms", "12")
        argv[0] = "python"
        receipt = fake_command(journal, folder, "first-pass", argv, release=release, install=folder/"installed", at=7, report=report)
        outcomes[arm] = relative_ref(journal, f"{arm}/first/outcome.json", {
            "arm": arm, "attempt": "first", "status": "report_produced", "cost_status": "measured",
            "registration": prepared["registration"], "cost": report["budget"], "report": receipt["stdout"],
            "execution": journal.evidence.reference(folder / "first-pass.exit.json"),
            "finalized_at": stamp(9), "snapshot": exact,
        })
    published = relative_ref(journal, "published.json", {"published_at": stamp(10), "release": release, "outcomes": outcomes})
    return published


@pytest.mark.parametrize("present", ["baseline", "candidate"])
def test_both_first_originals_required_and_block_receipt_is_durable(common, monkeypatch, present):
    journal, case = stage_pair(common, targets=[present])
    monkeypatch.setattr(journal, "assert_snapshot", lambda _: {})
    result = journal.release()
    assert result["status"] == "blocked"
    blocked = journal.evidence.read(result["receipt"])
    assert blocked["gaps"][0]["arm"] in set(ARMS) - {present}
    with pytest.raises((ValueError, FileNotFoundError)):
        journal.run(present)
    recovered = journal.recover(present)
    state = journal.evidence.read(recovered["receipt"])
    assert state["cost_status"] == "known_not_started" and state["cost"]["inspected_bytes"] == 0
    exported = journal.publish()
    assert exported["status"] == "blocked" and journal.publish() == exported
    publication = journal.evidence.read(exported["receipt"])
    assert publication["arm_states"][present]["stage"] == "prepared"
    assert all(value["source_bytes"] == 0 for value in publication["arm_states"].values())
    assert not list(journal.path.glob("*/first/first-pass.*"))
    case_ref = journal.evidence.reference(journal.path / "case.json")
    prefix = case_ref["path"].removesuffix("case.json")
    with pytest.raises(assess.BlockedPair, match="no paired first-pass release") as error:
        assess.read_pre_release_failure(journal.evidence, publication, case, {"case": case_ref}, prefix)
    assert error.value.arms[present]["cost_status"] == "known_not_started"
    with pytest.raises(ValueError, match="already published"):
        journal.release()


def test_concurrent_release_and_unknown_cost_recovery_do_not_overwrite(common, monkeypatch):
    journal, case = stage_pair(common)
    monkeypatch.setattr(journal, "assert_snapshot", lambda _: common[3])
    with ThreadPoolExecutor(max_workers=4) as pool:
        attempts = list(pool.map(lambda _: journal.release(), range(4)))
    assert len({result["receipt"]["sha256"] for result in attempts}) == 1
    out = journal.path / "baseline/first/first-pass.stdout"
    seal(out, b"partial output")
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: journal.recover("baseline"), range(2)))
    assert results[0] == results[1]
    record = journal.evidence.read(results[0]["receipt"])
    assert record["status"] == "blocked" and record["cost_status"] == "unknown" and record["cost"] is None
    assert out.read_bytes() == b"partial output"
    with pytest.raises(ValueError, match="finalized"):
        journal.run("baseline")


def test_verified_report_after_exit_can_finish_without_replay(common, monkeypatch):
    journal, case = stage_pair(common)
    monkeypatch.setattr(journal, "assert_snapshot", lambda _: common[3])
    release = journal.release()["receipt"]
    folder = journal.path / "candidate/first"
    prepared = journal.read("candidate/first/prepared.json")
    fake_command(journal, folder, "first-pass", ["captured synthetic invoker"], release=release,
                 report=report_for(case, prepared, "candidate", common[-1], hit=True))
    result = journal.recover("candidate")
    assert result["status"] == "report_produced"
    outcome = journal.evidence.read(result["receipt"])
    assert outcome["recovered"] and outcome["cost_status"] == "measured"
    assert journal.recover("candidate") == result


def identity_for(evidence, arm, commit):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("cirrodata_skills/cli.py", f"# only synthetic {arm}")
        archive.writestr("synthetic.data/data/share/cirrodata-skills/VERSION", "0.18.0rc1")
    wheel = make_ref(evidence, f"{arm}.whl", stream.getvalue())
    manifest = make_ref(evidence, f"{arm}.manifest.json", {"product_version": "0.18.0rc1",
                        "source_commit": commit, "source_dirty": False, "artifacts": [{"sha256": wheel["sha256"]}]})
    return {"identity": {"commit": commit, "tree": "4" * 40, "version": "0.18.0rc1",
                         "wheel_sha256": wheel["sha256"], "manifest_sha256": manifest["sha256"]},
            "wheel": wheel, "manifest": manifest}


def batch_for(common, *, hits=10, empty=False, products=None, revised=False, fault=None, batch_id="batch-synthetic"):
    evidence, _, index, exact, blobs = common
    if products is None:
        products = {arm: identity_for(evidence, arm, str(n + 1) * 40) for n, arm in enumerate(ARMS)}
    identities = {arm: value["identity"] for arm, value in products.items()}
    payloads = {arm: wheel_payload_digest(evidence.read(product["wheel"], raw=True)) for arm, product in products.items()}
    protocol = make_ref(evidence, "protocol.md", (Path(__file__).resolve().parents[1] /
                                                "evaluation/protocols/doris-prospective-12.v1.md").read_bytes())
    official, seats, results = [], [], []
    for number in range(12):
        cid = f"syn-{number:03}"
        journal, case = stage_pair(common, cid, identity=identities, payloads=payloads, batch_id=batch_id)
        published = finish_pair(common, journal, case, hit=number < hits, empty=empty)
        seat = {key: case[key] for key in ("case_id", "doris_commit", "doris_tree", "input_sha256", "query",
                                             "index_config_sha256", "index_sha256")}
        seat.update(issue=number + 1, domain=assess.DOMAINS[number // 2], problem_family=f"synthetic-{number // 2}",
                    applicability="applicable", assistance="autonomous", unresolved_disagreement=False)
        seats.append(seat)
        official.append({**seat, "decision": "eligible", "previously_seen": False, "assisted": False,
                         "duplicate_or_same_fix": False, "closed_at": stamp(-100), "labels": ["bug"]})
        disclosure = {"case_id": cid, "unresolved_disagreement": False, "reviewer": "fixture-reviewer",
                      "participated_in_development": False, "saw_rankings": False, "saw_arm_identities": False}
        label = {**seat, **disclosure, "reviewed_at": stamp(4), "without_dedicated_path_rule": True,
                 "cross_layer": number < 2, "basis": "synthetic fixture", "scope": "synthetic",
                 "source_blobs": blobs, "responsibility_groups": [{"required_files": [SOURCE], "required_companions": [TEST]}]}
        classifications = {}
        if not empty:
            paths = [SOURCE, NOISE, *([TEST] if number < hits else [])]
            classifications = {path: {"blob_id": blobs[path], "basis": "fixture classification",
                                       "classification": "unrelated" if path == NOISE else "relevant"} for path in paths}
        context = {**disclosure, "reviewed_at": stamp(11), "published_sha256": published["sha256"], "files": classifications}
        results.append({"case_id": cid, "case": evidence.reference(journal.path / "case.json"),
                        "published": published, "label": make_ref(evidence, f"{cid}/label.json", label),
                        "context_review": make_ref(evidence, f"{cid}/context.json", context),
                        "indexes": {name: {"path": f"index/{name}", "sha256": sha}
                                    for name, sha in exact["index_sha256"].items()},
                        "tree": evidence.reference(evidence.root / "tree")})
    seen = make_ref(evidence, "seen.json", {"locked_at": stamp(-20), "issue_ids": [], "fixes": []})
    rules = {"scope": "synthetic", "selector_independent": True, "locked_at": stamp(-1),
             "seen_lock": seen, "domains": list(assess.DOMAINS), "bug_label": "bug",
             "query": "synthetic fixture", "closed_until": stamp(-10), "closed_from": stamp(-10 - 90 * 86400)}
    page = make_ref(evidence, "page.json", {"page": 1, "query": "synthetic fixture",
                      "items": [{key: item[key] for key in ("issue", "closed_at", "labels")} for item in official]})
    inventory_body = {"format": "cirrodata.prospective-source-inventory/v1", "query": "synthetic fixture", "pages": [page],
                      "items": official, "reported_total": len(official), "pagination_complete": True, "exported_at": stamp(0)}
    extra = {}
    if revised:
        extra["sampling_revision"] = revised_archives(evidence, make_ref, official, rules, inventory_body, stamp, fault=fault)
        if fault == "shortfall":
            seats.pop()
            results.pop()
    sampling = make_ref(evidence, "sampling.json", rules)
    inventory = make_ref(evidence, "inventory.json", dict(inventory_body, sampling_lock=sampling))
    claim = make_ref(evidence, "batch.json", {"format": "cirrodata.prospective-batch/v1", "profile": PROFILE,
                     "scope": "synthetic", "batch_id": batch_id, "protocol": protocol,
                     "arms": identities, "arm_artifacts": {arm: product["wheel"] for arm, product in products.items()},
                     "locked_at": stamp(1), "sampling_lock": sampling, "source_inventory": inventory, "cases": seats, **extra})
    result = make_ref(evidence, "results.json", {"format": "cirrodata.prospective-results/v1", "batch": claim, "cases": results, "sealed_at": stamp(12)})
    return claim, result, products, protocol


@pytest.mark.parametrize("hits,empty,status", [(10, False, "passed"), (9, False, "failed"), (0, True, "blocked")])
def test_twelve_seat_numbers_and_empty_context(common, hits, empty, status):
    evidence = common[0]
    claim, result, _, _ = batch_for(common, hits=hits, empty=empty)
    score = assess.evaluate(evidence, claim, result)
    assert score["status"] == status and score["attempt_denominator"] == score["scored"] == 12
    assert sorted(score["domain_counts"].values()) == [2] * 6
    assert score["metrics"]["candidate"]["complete_hits"] == hits
    if empty:
        assert score["metrics"]["candidate"]["complete_recall"] == 0
        assert score["metrics"]["candidate"]["unrelated_context_fraction"] is None


def test_missing_receipts_insufficient_and_assisted_stay_in_denominator(common):
    evidence = common[0]
    claim, result, _, _ = batch_for(common)
    payload = evidence.read(result)
    payload["cases"].pop()
    first = payload["cases"][0]
    context = evidence.read(first["context_review"])
    context["files"][SOURCE]["classification"] = "insufficient"
    first["context_review"] = make_ref(evidence, "context-insufficient.json", context)
    second = payload["cases"][1]
    label = evidence.read(second["label"])
    label["assistance"] = "assisted"
    second["label"] = make_ref(evidence, "label-assisted.json", label)
    third = payload["cases"][2]
    label = evidence.read(third["label"])
    label["source_blobs"][SOURCE] = "7" * 40
    third["label"] = make_ref(evidence, "label-wrong-blob.json", label)
    altered = make_ref(evidence, "results-gap.json", payload)
    score = assess.evaluate(evidence, claim, altered)
    assert score["status"] == "blocked" and score["attempt_denominator"] == 12 and score["scored"] == 8
    assert score["metrics"]["candidate"]["complete_recall"] is None
    for text in ("insufficient", "autonomous", "path/blob", "missing first-pass"):
        assert any(text in gap for gap in score["gaps"])


def full_acceptance_fixture(common, *, products=None, artifacts=None, regressions=None, cold_subprocess=False, revised=False):
    evidence = common[0]
    source = Path(__file__).resolve().parents[1]
    claim, result, products, protocol = batch_for(common, products=products, revised=revised)
    claim_body = evidence.read(claim)
    quality = make_ref(evidence, "quality.json", assess.evaluate(evidence, claim, result))
    product = make_ref(evidence, "product.json", {"format": "cirrodata.prospective-product/v1", "profile": PROFILE,
                       "arms": products, "protocol": protocol, "scope": "synthetic", "frozen_at": stamp(-2),
                       "implementation": readiness.implementation(source, revised=revised),
                       **({"sampling_revision": claim_body["sampling_revision"]} if revised else {})})
    exact = products["candidate"]["identity"]
    output = make_ref(evidence, "synthetic-output.txt", b"frozen synthetic receipt")
    recompute = []
    completed = stamp(15)
    for number in (1, 2):
        result_file = evidence.root / f"recomputed-{number}.json"
        argv = [sys.executable, "-m", "evaluation.prospective_quality", "--evidence", str(evidence.root),
                "--batch", claim["path"], "--batch-sha256", claim["sha256"],
                "--results", result["path"], "--results-sha256", result["sha256"], "--output", str(result_file)]
        if cold_subprocess:
            start = datetime.now(timezone.utc).isoformat()
            result_run = subprocess.run(argv, cwd=source, capture_output=True, check=True)
            completed = datetime.now(timezone.utc).isoformat()
            stdout, stderr = result_run.stdout, result_run.stderr
        else:
            start, completed = stamp(14), stamp(15)
            stdout, stderr = b"", b""
            seal(result_file, evidence.read(quality, raw=True))
        stem = f"recompute-{number}"
        intent = make_ref(evidence, stem + ".intent.json", {"argv": argv, "cwd": str(source), "started_at": start})
        receipt = make_ref(evidence, stem + ".exit.json", {"intent": intent, "exit_status": 0, "termination": "process_exit",
                           "finished_at": completed, "stdout": make_ref(evidence, stem + ".stdout", stdout),
                           "stderr": make_ref(evidence, stem + ".stderr", stderr)})
        recompute.append(make_ref(evidence, stem + ".json", {"reviewer": f"fixture-{number}", "independent": True,
                                   "quality": quality, "batch": claim, "results": result, "product": product,
                                   "implementation": readiness.implementation(source, revised=revised), "completed_at": completed,
                                   "execution_root": str(evidence.root), "execution_output": str(result_file),
                                   "execution": receipt, "output": evidence.reference(result_file)}))
    proof = make_ref(evidence, "proof.json", {"format": "cirrodata.prospective-proof/v1", "profile": PROFILE, "product": product,
                     "batch": claim, "results": result, "quality": quality, "cold_recomputations": recompute})
    receipt = {"product": product, "scope": "synthetic", "status": "passed", "evidence": [output]}
    command_count = 0

    def command(argv, value=None, *, stderr=b"", exit_status=0):
        nonlocal command_count
        command_count += 1
        location = f"scenario-commands/{command_count}"
        intent = make_ref(evidence, location + ".intent.json", {"argv": argv, "started_at": stamp(12), "cwd": "/fixture",
                         "environment": {"PYTHONPATH": "/fixture-install"}})
        if value is None:
            value = b""
        if not isinstance(value, bytes):
            value = json_bytes(value)
        return make_ref(evidence, location + ".json", {"intent": intent, "exit_status": exit_status, "finished_at": stamp(13),
                        "stdout": make_ref(evidence, location + ".stdout", value),
                        "stderr": make_ref(evidence, location + ".stderr", stderr)})

    state = make_ref(evidence, "git-state.json", {"head": exact["commit"], "tree": exact["tree"], "porcelain": "",
            "identity_command": command(["git", "rev-parse", "HEAD", "HEAD^{tree}"],
                                        (exact["commit"] + "\n" + exact["tree"] + "\n").encode()),
            "status_command": command(["git", "status", "--porcelain"])})
    scenario_details = {
        "fresh_install_and_skill_discovery": {
            "install": command(["python", "-m", "pip", "install", "--no-index", "--target", "/fixture-install", Path(products["candidate"]["wheel"]["path"]).name]),
            "root": command(["fixture-cli", "root", "--json"], {"root": "/fixture-install/share/cirrodata-skills", "version": exact["version"]}),
            "skill_validation": command(["fixture-cli", "validate"]),
            "wheel": products["candidate"]["wheel"], "wheel_sha256": exact["wheel_sha256"],
        },
        "candidate_prepare_without_worktree_mutation": {
            "source": {"before": state, "after": state},
            "preparation": command(["fixture-cli", "make", "candidate-cycle", "CANDIDATE_CYCLE_ACTION=prepare"]),
            "loop_state": make_ref(evidence, "loop-state.json", {"candidate_generation": {
                "attempt": {"status": "prepared", "manifest_immutable": True}, "policy": {"target_worktree_mutation_allowed": False}}}),
        },
    }
    verification = make_ref(evidence, "verification-blocked.json", {"status": "environment_blocked"})
    scenario_details["environment_blocked_stops_commit"] = {
        "source": {"before": state, "after": state},
        "commit_attempt": command(["python", "/fixture-install/commit_planner.py", "--execute"], exit_status=2),
        "runtime_report": make_ref(evidence, "runtime-blocked.json", {"status": "environment_blocked"}),
        "verification_report": verification,
        "denied_plan": make_ref(evidence, "plan-blocked.json", {"status": "failed", "commit": {"sha": ""},
                     "approval": {"provided": False}, "verification": {"sha256": verification["sha256"]},
                     "blockers": ["environment_blocked"]}),
    }
    verified = make_ref(evidence, "historically-verified.json", {"status": "issue_verified", "checks": {"fixture": True}})
    scenario_details["issue_verified_local_delivery"] = {
        "delivery_plan": command(["python", "/fixture-install/commit_planner.py", "--verification-report", "fixture.json"]),
        "verification_report": verified,
        "historical_snapshots": make_ref(evidence, "historical-snapshots.json",
                                         {"before": "fixture", "after": "fixture", "execution_requested": False}),
        "plan_report": make_ref(evidence, "plan-ready.json", {"status": "ready", "commit": {"sha": ""},
                         "approval": {"provided": False, "required": True}, "verification": {"sha256": verified["sha256"]},
                         "blockers": []}),
    }
    scenarios = {name: make_ref(evidence, name + ".json", {**receipt, "format": "cirrodata.prospective-scenario/v1",
                 "operator": "fixture-operator", "completed_at": stamp(13), "id": name, **scenario_details[name]})
                 for name in readiness.REQUIRED_SCENARIOS}
    restores = []
    for n in (1, 2):
        run_id = f"synthetic-restore-{n}"
        src = {"run_id": run_id, "allowed_files": [], "required_tests": [], "automatic_mutation_authorized": False}
        input_sha = str(n) * 64
        def status(rounds):
            return {**src, "completed_rounds": rounds, "charged_read_bytes": 20 if rounds else 0,
                    "charged_cache_read_bytes": 20 if rounds == 2 else 0, "parent_sha256": "b" * 64}
        def fragment(round_no):
            return {**src, "sequence": round_no, "parent_sha256": "b" * 64, "round_read_bytes": 20 if round_no == 1 else 0,
                    "input_sha256": input_sha, "baseline_commit": exact["commit"], "request_sha256": "d" * 64,
                    "fragments": [{"path": SOURCE, "offset": 1, "length": 1, "blob_id": "e" * 40, "excerpt_sha256": "f" * 64}]}
        def cli(method, value):
            return command(["fixture-cli", "replay", method, "--workspace", "/fixture", "--run-id", run_id], value)
        original_ledger = json_bytes({"input_sha256": input_sha, "bytes": 20})
        restores.append({"id": run_id, "before_status": cli("fragment-status", status(0)), "before_read": cli("inspect-fragments", fragment(1)),
                         "resumed_status": cli("fragment-status", status(1)), "resumed_read": cli("inspect-fragments", fragment(2)),
                         "after_status": cli("fragment-status", status(2)),
                         "ledger_before": make_ref(evidence, f"{run_id}-before.jsonl", original_ledger),
                         "ledger_after": make_ref(evidence, f"{run_id}-after.jsonl",
                                                  original_ledger + json_bytes({"input_sha256": input_sha, "bytes": 0, "cache_bytes": 20}))})
    binding = make_ref(evidence, "negative-binding.json", {"doris_commit": exact["commit"], "doris_tree": exact["tree"],
                       "input_sha256": "6" * 64, "original_outcome_sha256": "7" * 64})
    engineering = make_ref(evidence, "engineering.json", {**receipt, "format": "cirrodata.prospective-engineering/v1",
                           "restore_comparisons": restores, "binding_drift_negatives": [
                               {"kind": kind, "before": binding, "after": binding,
                                "command": command(["fixture-cli", "replay", "investigate-v2"],
                                                   stderr=marker, exit_status=2)}
                               for kind, marker in (("source", b"INDEX_BASELINE_MISMATCH"), ("index", b"INDEX_CONTENT_MISMATCH"))]})
    ci = make_ref(evidence, "ci.json", {**receipt, "format": "cirrodata.prospective-ci/v1", "commit": exact["commit"],
                  "wheel_sha256": exact["wheel_sha256"], "python": {v: "success" for v in readiness.CI_VERSIONS}, "package": "success"})
    if artifacts is None:
        artifacts = {"archive_sha256": "4" * 64, "checksums_sha256": "5" * 64}
    accepted_at = datetime.now(timezone.utc).isoformat() if cold_subprocess else stamp(20)
    approval_at = datetime.now(timezone.utc).isoformat() if cold_subprocess else stamp(21)
    acceptance = make_ref(evidence, "acceptance.json", {"format": readiness.FORMAT, "profile": PROFILE, "scope": "synthetic",
                          "sealed_at": accepted_at, "release_artifacts": artifacts, "product": product, "proof": proof,
                          "scenarios": scenarios, "ci": ci, "engineering": engineering,
                          "historical_regressions": regressions if regressions is not None else {"engineering": {}, "quality": {}}})
    approvals = {}
    for role in readiness.REQUIRED_APPROVALS:
        approvals[role] = make_ref(evidence, f"{role}.json", {"format": "cirrodata.prospective-release-approval/v1",
                                   "scope": "synthetic", "role": role, "decision": "approved", "acceptance": acceptance,
                                   "candidate": exact, "reviewer": f"test-{role}", "reviewed_at": approval_at})
    return acceptance, approvals, exact, artifacts


@pytest.mark.parametrize("revised", [False, True])
def test_release_chain_wrong_product_stale_and_same_human_and_synthetic_scope(common, monkeypatch, revised):
    source = Path(__file__).resolve().parents[1]
    evidence = common[0]
    acceptance, approvals, exact, artifacts = full_acceptance_fixture(common, revised=revised)
    # The historical comparators are exercised separately against untouched real reports.
    monkeypatch.setattr(readiness, "engineering", lambda *a, **kw: {"status": "passed"})
    monkeypatch.setattr(readiness, "quality", lambda *a, **kw: {"status": "passed"})
    outcome = readiness.check(source, evidence, acceptance, approvals, exact, artifacts)
    assert outcome["status"] == "synthetic_only" and outcome["errors"]
    with pytest.raises(ValueError, match="this candidate"):
        readiness.check(source, evidence, acceptance, approvals, {**exact, "wheel_sha256": "0" * 64}, artifacts)
    role = "pilot_operator"
    invalid = evidence.read(approvals[role])
    invalid["reviewer"] = evidence.read(approvals["release_owner"])["reviewer"]
    approvals[role] = make_ref(evidence, "same-human.json", invalid)
    with pytest.raises(ValueError, match="same-person"):
        readiness.verify_approvals(evidence, approvals, acceptance, evidence.read(acceptance), exact)
    invalid["reviewer"] = "test-separate-user"
    invalid["reviewed_at"] = stamp(10)
    approvals[role] = make_ref(evidence, "stale-human.json", invalid)
    with pytest.raises(ValueError, match="stale"):
        readiness.verify_approvals(evidence, approvals, acceptance, evidence.read(acceptance), exact)


def test_cold_receipts_require_command_output_and_post_seal_time(common):
    source = Path(__file__).resolve().parents[1]
    evidence = common[0]
    acceptance, _, exact, _ = full_acceptance_fixture(common)
    root = evidence.read(acceptance)
    proof = evidence.read(root["proof"])
    product, actual = readiness.verify_product(evidence, root["product"], source, exact)
    same = evidence.read(proof["cold_recomputations"][0])
    same["reviewer"] = "separate-label-same-execution"
    duplicate = make_ref(evidence, "duplicate-execution.json", dict(
        proof, cold_recomputations=[proof["cold_recomputations"][0], make_ref(evidence, "same.json", same)]))
    with pytest.raises(ValueError, match="reused an execution"):
        readiness.verify_proof(evidence, duplicate, root["product"], product, actual)
    for fault in ("empty_command", "too_early", "changed_output"):
        forged = evidence.read(proof["cold_recomputations"][0])
        exit_receipt = evidence.read(forged["execution"])
        intent = evidence.read(exit_receipt["intent"])
        if fault == "empty_command":
            intent["argv"] = []
        if fault == "too_early":
            intent["started_at"] = stamp(1)
            exit_receipt["finished_at"] = forged["completed_at"] = stamp(2)
        if fault == "changed_output":
            forged["output"] = make_ref(evidence, "wrong-cold-result.json", {"status": "passed"})
        exit_receipt["intent"] = make_ref(evidence, f"{fault}.intent.json", intent)
        forged["execution"] = make_ref(evidence, f"{fault}.exit.json", exit_receipt)
        refs = [make_ref(evidence, f"{fault}.json", forged), proof["cold_recomputations"][1]]
        current = make_ref(evidence, f"{fault}.proof.json", dict(proof, cold_recomputations=refs))
        with pytest.raises(ValueError, match="cold scor|cold recomputation"):
            readiness.verify_proof(evidence, current, root["product"], product, actual)


@pytest.mark.parametrize("interrupted", [False, True])
def test_released_failed_arm_does_not_hide_measured_peer(common, monkeypatch, interrupted):
    evidence = common[0]
    journal, case = stage_pair(common)
    case_ref = journal.evidence.reference(journal.path / "case.json")
    refs = {arm: journal.evidence.reference(journal.path / arm / "first/prepared.json") for arm in ARMS}
    released = relative_ref(journal, "released.json", {"case": case_ref, "arms": refs, "released_at": stamp(6)})
    monkeypatch.setattr(journal, "assert_snapshot", lambda _: common[3])
    workspace = journal.path / "candidate/first/workspace"
    prepared = journal.evidence.read(refs["candidate"])
    argv = cli_args("replay", "investigate-v2", "--workspace", str(workspace), "--run-id", prepared["run_id"],
                    "--index-dir", case["index"], "--max-files", "11", "--max-terms", "12")
    argv[0] = "python"
    fake_command(journal, workspace.parent, "first-pass", argv, install=workspace.parent / "installed",
                 release=released, at=7, report=report_for(case, prepared, "candidate", common[-1], hit=True))
    assert journal.recover("candidate")["status"] == "report_produced"
    if interrupted:
        relative_ref(journal, "baseline/first/first-pass.stdout", b"interrupted partial output")
    assert journal.recover("baseline")["status"] == "blocked"
    published = journal.publish()
    assert published["status"] == "blocked" and published["archive_status"] == "sealed"
    assert not published["measurable"] and journal.publish() == published
    report = journal.evidence.read(published["receipt"])
    with pytest.raises(assess.BlockedPair, match="paired first pass blocked") as error:
        assess.summarize_released_failure(journal.evidence, case, report, journal.evidence.read(released))
    detail = error.value.arms
    assert detail["candidate"]["cost_status"] == "measured"
    assert detail["candidate"]["source_bytes"] > 0
    assert detail["baseline"]["source_bytes"] == (None if interrupted else 0)
    assert detail["baseline"]["cost_status"] == ("unknown" if interrupted else "known_not_started")


@pytest.mark.parametrize("fault,message", [
    ("missing_initial", "recoverable initial report"),
    ("rewritten_title", "recoverable initial report"),
    ("fictional_label", "original GitHub label"),
    ("locator", "direct locator"),
    ("hash_drift", "evidence hash or size mismatch"),
    ("shortfall", None),
])
def test_revised_source_validation_does_not_promote_missing_or_assisted_cases(common, fault, message):
    evidence = common[0]
    claim, result, _, _ = batch_for(common, revised=True, fault=fault)
    if message:
        with pytest.raises(ValueError, match=message):
            assess.evaluate(evidence, claim, result)
    else:
        score = assess.evaluate(evidence, claim, result)
        assert score["status"] == "blocked"
        assert score["attempt_denominator"] == 12 and score["scored"] == 11
