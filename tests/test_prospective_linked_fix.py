"""Synthetic offline census, admission, seal and score for the linked-fix revision."""

from base64 import b64decode, b64encode
from datetime import date, timedelta
from pathlib import Path
import subprocess
import sys

import pytest

from cirrodata_skills.prospective_journal import ARMS, LIMITS, PROFILE, digest
from evaluation import linked_fix_source as source
from evaluation import prospective_linked_fix as linked
from evaluation import prospective_quality as quality, prospective_readiness as readiness
from evaluation.linked_fix_isolation import ROLE_CHECKS, export_shallow, verify_shallow
from tests.test_prospective_intake import common as shared_common, git, make_ref, stamp
from tests.test_prospective_supplement import cli_args, make_supplement

ROOT = Path(__file__).resolve().parents[1]
FIRST_CREATE = "2025-11-25T00:00:00Z"
ISSUE_CREATE = "2025-11-20T12:00:00Z"
MERGED = ("2025-12-03T12:00:00Z", "2025-12-04T12:00:00Z", "2026-01-12T12:00:00Z",
          "2026-01-13T12:00:00Z", "2026-01-14T12:00:00Z", "2026-01-15T12:00:00Z")
FORM = "### Version\nsynthetic 0.0.1\n### What's Wrong?\nSynthetic counter incorrectly returns 2\n### What You Expected?\nOne."


@pytest.fixture
def fixture(tmp_path, monkeypatch):
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(name, "2025-11-21T10:00:00+00:00")
    return shared_common.__wrapped__(tmp_path)


def git_commit(tree, parent, message):
    parent_line = f"parent {parent}\n" if parent else ""
    return (f"tree {tree}\n{parent_line}author Fictional <test@example.invalid> 1764410400 +0000\n"
            "committer Fictional <test@example.invalid> 1764410400 +0000\n\n" + message + "\n").encode()


def blob_row(raw):
    return {"oid": source.oid(raw), "base64": b64encode(raw).decode()}


def make_linked(fixture, fault=None, products=None, old_product=None, origin_product=None):
    evidence, repo, _, exact, _ = fixture
    legacy, base_labels, base_results, products, protocol = make_supplement(
        fixture, batch_id=linked.BATCH_ID, products=products, old_product=old_product,
    )
    claim, old_labels, returns = map(evidence.read, (legacy, base_labels, base_results))
    legacy_sampling = evidence.read(claim["sampling_lock"])

    def ref(name, material):
        return make_ref(evidence, "linked/" + name, material)

    ordinal = 0

    def request(operation, params, payload, when, **extra):
        nonlocal ordinal
        ordinal += 1
        stem = f"exchange/{ordinal:03}"
        return [ref(stem + ".receipt.json", {"operation": operation, "params": params, "started_at": stamp(when),
            "finished_at": stamp(when), "http_status": 200, "exit_status": 0,
            "response": ref(stem + ".response.json", payload), **extra})]

    revision = ref("protocol.md", (ROOT / "evaluation/protocols/doris-linked-fix-00aacfcd.md").read_bytes())
    design_review = ref("design-review.md", (ROOT / "evaluation/protocols/doris-linked-fix-00aacfcd-review.md").read_bytes())
    claim["sampling_revision"] = revision
    counters = ref("fictional-original-evidence.json", {"fictional": True})
    occupied_numbers = [*range(1, 13), 999]
    previous = ref("previous-exposure.json", {"number_records": [{"number": n} for n in occupied_numbers],
                   "separate_known_pr_numbers": []})
    prior_window = ref("prior-window.json", {"rows": [{"number": 999}, {"number": 211}]})
    original_seen = evidence.read(legacy_sampling["seen_lock"])
    seen = ref("seen.json", {**original_seen, "issue_ids": occupied_numbers + [211], "pr_numbers": [],
                "fixes": original_seen["fixes"] + (["apache/doris:pr:1001"] if fault == "exposure_family" else []),
                "originals": [counters]})
    orig = git(repo, "cat-file", "commit", exact["doris_commit"])
    original = blob_row(orig)
    assert original["oid"] == exact["doris_commit"]
    messages = ("No issue link", "Fixes #106", "Fix #150\n\ncherry-pick #1001", "See #111", "Ancillary", "Off main")
    chain = []
    for msg in messages[:-1]:
        if fault == "deleted_body_with_commit" and msg == "Ancillary":
            msg = "Fixes #112"
        chain.append(blob_row(git_commit(exact["doris_tree"], chain[-1]["oid"] if chain else original["oid"], msg)))
    off = blob_row(git_commit(exact["doris_tree"], original["oid"], messages[-1]))
    objects = chain + [off]
    master = chain[-1]["oid"]
    master_ref = request("GET /git/ref/heads/master", {}, {"ref": "refs/heads/master",
                         "object": {"type": "commit", "sha": master}}, .64)
    opening = ref("opening-review.json", {"reviewer": "opening reviewer", "independent": True, "saw_predictions": False,
        "reviewed_at": stamp(.62), "pool_unopened": True, "exposure_verified": True, "collector_independent": True,
        "independent_candidate_review_passed": True, "historical_regressions_passed": True,
        "synthetic_verification_passed": True, "seen_lock": seen, "collector": counters,
        "arms": claim["arms"], "protocol": revision, "originals": [counters]})
    opening_approval = ref("opening-approval.json", {"scope": "synthetic", "batch_id": linked.BATCH_ID,
        "status": "approved", "purpose": "open_linked_fix_pool", "release_owner": "jijiawei", "approved_at": stamp(.63),
        "protocol": revision, "arms": claim["arms"], "master_oid": master, "seen_lock": seen})
    retention_review = ref("retention-review.json", {"reviewer": "retention reviewer", "independent": True,
        "saw_predictions": False, "saw_fix": False, "verified_unchanged": True, "reviewed_at": stamp(.91),
        "protocol": revision, "arms": claim["arms"], "prior": legacy_sampling["prior"],
        "original_labels": evidence.read(old_labels["retained_confirmation"])["retained"], "evidence": [counters]})
    prelock = ref("prelock.json", {"format": "cirrodata.linked-fix-prelock/v1", "scope": "synthetic",
        "batch_id": linked.BATCH_ID, "protocol": revision, "arms": claim["arms"], "query_template": source.TEMPLATE,
        "start": source.START, "end": source.END, "domains": list(quality.DOMAINS), "quota": linked.QUOTAS,
        "pool_opened": False, "seats_locked": 0, "arms_started": 0, "prepared_at": stamp(.61), "locked_at": stamp(.65),
        "master_oid": master, "master_ref": master_ref, "review": design_review, "collector": counters,
        "collector_algorithm": counters, "opening_review": opening, "opening_approval": opening_approval, "seen_lock": seen,
        "prior": legacy_sampling["prior"], "origin_4ee": origin_product or products["candidate"],
        "history": {"previous_exposure": previous, "prior_window": prior_window, "prior_decision": counters}})

    numbers = list(range(1000, 1006))
    start, end = date.fromisoformat(source.START), date.fromisoformat(source.END)
    boundary = start + timedelta(days=(end - start).days // 2)

    def search(a, b, subset, when, split=False):
        items = [{"number": n, "id": n * 10, "state": "closed", "url": f"{source.API}/issues/{n}",
                "pull_request": {"url": f"{source.API}/pulls/{n}", "merged_at": MERGED[n - 1000]}} for n in subset]
        data = {"total_count": len(items), "incomplete_results": split, "items": items}
        env = {"q": source.query(a, b), "sort": "updated", "order": "asc", "per_page": 100, "page": 1}
        successful = request("GET /search/issues", env, data, when)
        if fault == "retry_bytes":
            failed = request("GET /search/issues", env, b"", when,
                             stderr=ref(f"transport-error-{ordinal}", b"timeout\n"))
            row = evidence.read(failed[0])
            failed = [ref(f"exchange/failed-{ordinal}.json", {**row, "http_status": None, "exit_status": 28})]
            successful = failed + successful
        return {"start": a.isoformat(), "end": b.isoformat(),
                "pages": [successful]}

    def capture(when):
        top = search(start, end, numbers, when, split=True)
        top["children"] = [search(start, boundary, numbers[:2], when + .001),
                           search(boundary, end, numbers[2:], when + .001)]
        if fault == "shard" and when >= .7:
            top["children"].pop()
        details = {}
        for n in numbers:
            details[str(n)] = request(f"GET /pulls/{n}", {}, {"number": n, "id": n * 12,
                "url": f"{source.API}/pulls/{n}", "merged": True, "created_at": FIRST_CREATE,
                "merged_at": MERGED[n - 1000],
                "merge_commit_sha": objects[(n - 1000) if not (fault == "cold" and when >= .7 and n == 1000) else 1]["oid"]},
                when + .002)
        return {"search": top, "details": details, "completed_at": stamp(when + .003), "started_at": stamp(when)}

    def connection(name, number, field, stable, values, *, incomplete=False):
        blob = {"number": number, **stable, field: {"totalCount": len(values),
                "nodes": values, "pageInfo": {"hasNextPage": incomplete, "endCursor": "cursor" if values else None}}}
        return [request("graphql." + name,
             {"owner": "apache", "repo": "doris", "number": number, "first": 100, "after": None},
             {"data": {"repository": {"pullRequest": blob}}}, .75)]

    def relationships(n):
        links = [{"number": 111, "url": f"{source.GITHUB}/issues/111",
                  "repository": {"nameWithOwner": "apache/doris"}}] if n == 1003 else []
        close = connection("closing_issues", n, "closingIssuesReferences",
                           {"mergeCommit": {"oid": objects[n-1000]["oid"]}}, links,
                           incomplete=fault == "missing_cursors" and n == 1003)
        edited = n == 1004
        initial = "Resolves #112"
        current = "Fixes #999" if edited else ""
        updated = "2026-03-01T00:00:00Z" if edited else None
        edits = [{"editedAt": moment, "deletedAt": None, "diff": text}
                 for moment, text in [(FIRST_CREATE, initial), (updated, current)]] if edited else []
        if fault == "missing_edit" and edited:
            edits.pop(0)
        if fault == "deleted_body_with_commit" and edited:
            edits[0]["deletedAt"] = updated
            edits[0]["diff"] = None
        history = connection("pr_body_history", n, "userContentEdits",
                             {"createdAt": FIRST_CREATE, "body": current, "lastEditedAt": updated,
                              "includesCreatedEdit": edited}, edits)
        events = {}
        if n == 1003:
            commit = objects[n-1000]["oid"]
            time = "2026-02-01T00:00:00Z" if fault == "late_event" else (
                MERGED[n-1000][:-3] + "01Z" if fault == "next_second" else MERGED[n-1000])
            events["111"] = [request("GET /issues/111/timeline", {"page": 1, "per_page": 100},
                 [{"id": 1, "event": "closed", "commit_id": commit, "commit_url": f"{source.API}/commits/{commit}",
                   "created_at": time}], .76, link="")]
        if fault == "missing_event" and n == 1003:
            events.clear()
        return {"closing_references": close, "body_history": history, "events": events}

    def issue_original(n):
        url = f"{source.GITHUB}/issues/{n}"
        title = "Defect in fictional counter"
        empty = {"nodes": [], "totalCount": 0, "pageInfo": {"hasNextPage": False}}
        created = "2025-12-01T00:00:00Z" if fault == "issue_after_pr" and n == 106 else ISSUE_CREATE
        return {"rest": request(f"GET /issues/{n}", {}, {"number": n, "created_at": created,
                    "url": f"{source.API}/issues/{n}", "html_url": url, "labels": [{"name": "kind/bug"}]}, .75),
                "creation": request("graphql.issue_creation", {"owner": "apache", "repo": "doris", "number": n},
                    {"data": {"repository": {"issue": {"number": n, "url": url, "title": title, "body": FORM,
                    "createdAt": created, "timelineItems": empty, "userContentEdits": empty,
                    "includesCreatedEdit": False, "lastEditedAt": None}}}}, .76)}

    first = list(reversed(chain)) + [original]
    if fault == "first_parent":
        first.pop()
    inventory = ref("inventory.json", {"format": "cirrodata.linked-fix-source/v1", "prelock": prelock,
        "capture": capture(.67), "cold_capture": capture(.70), "exported_at": stamp(.8),
        "first_parent": [ref("chain.json", first)], "off_chain": [ref("off-chain.json", [off])],
        "relationships": {str(n): relationships(n) for n in numbers[:-1]},
        "issues": {str(n): issue_original(n) for n in (106, 111, 112, 150)}})
    row_by_issue = {row["issue"]: row for row in claim["cases"]}
    entries = {row["case_id"]: row for row in returns["cases"]}
    commit_ref = ref("pre-fix.raw", orig)
    date_binding = ref("affected-release.txt", b"Fictional affected release mapped to an exact prior commit")
    ledger = []
    for rank, (n, issue) in enumerate(zip(numbers, (None, 106, 150, 111, 112, None)), 1):
        base = {"rank": rank, "pr": n, "issue": issue, "merged_at": MERGED[n-1000], "basis": "synthetic assessment"}
        if issue is None:
            ledger.append(dict(base, source_decision="no_related_issue" if n == 1000 else "outside_first_parent",
                               measurement_decision="not_applicable"))
            continue
        family = [f"repair:{n}"]
        seat = row_by_issue.get(issue)
        domain = seat["domain"] if seat else "auth/transaction"
        source_body = {"reviewer": "source investigator", "independent": True, "saw_predictions": False,
            "reviewed_at": stamp(.86), "batch_id": linked.BATCH_ID, "inventory": inventory,
            "pr": n, "issue": issue, "merge_oid": objects[n-1000]["oid"], "basis": base["basis"],
            "body_sha256": digest(FORM.encode()), "title_sha256": digest(b"Defect in fictional counter"),
            "initial_body_sha256": digest(FORM.encode()),
            "initial_title_sha256": digest(b"Defect in fictional counter"),
            "domain": domain, "possible_domains": [domain],
            "decision": "eligible", "overlap_reviewed": True, "fixes": family, "direct_locator": False,
            "autonomous": True, "real_defect": True, "support_or_enhancement": False, "route": "label",
            "disagreement_resolved": not (fault == "dispute" and n == 1001), "decisions_resolved": True,
            "evidence": [counters], "commit_object": commit_ref, "tree_basis": "affected_release",
            "affected_version_confirmed": True, "version_evidence": [date_binding]}
        row = dict(base, source_decision="eligible", domain=domain, possible_domains=[domain], fixes=family)
        if not seat:
            ledger.append(dict(row, source_review=ref(f"source-{n}.json", source_body),
                               measurement_decision="eligible" if fault == "family_duplicate" else "not_applicable"))
            continue
        cid = seat["case_id"]
        input_ref = evidence.reference(evidence.root / cid / "input.original")
        source_body.update(doris_commit=seat["doris_commit"], doris_tree=seat["doris_tree"], case_id=cid,
                           sanitized_input=input_ref, sanitized_query_sha256=digest(seat["query"].encode()),
                           version_excerpt="0.0.1", symptom_excerpt="counter incorrectly returns 2")
        if fault == "tree" and n == 1001:
            source_body["tree_basis"] = "first_parent"
        source_review = ref(f"source-{n}.json", source_body)
        entry = entries[cid]
        measurement = "eligible"
        if (fault == "shortage" and n == 1004) or (fault == "exposure_family" and n == 1001):
            measurement = "missing_same_tree_test" if fault == "shortage" else "not_applicable"
        label = evidence.read(entry["label"])
        for k in ("batch", "arms"):
            label.pop(k)
        blind = ref(f"blind-{n}.json", {**label, "reviewed_at": stamp(.83),
                "reviewer": "source investigator" if fault == "leak" and n == 1001 else "blind label reader",
                "independent": True, "saw_predictions": False, "saw_fix": False, "saw_source_review": False,
                "original_sha256": source_body["body_sha256"]})
        sanitizer = ref(f"sanitize-{n}.json", {"reviewed_at": stamp(.82), "reviewer": "blind sanitizer",
             "independent": True, "saw_predictions": False, "saw_fix": False, "saw_source_review": False,
             "original_sha256": source_body["body_sha256"], "only_original": True,
             "input": input_ref, "query_sha256": source_body["sanitized_query_sha256"], "evidence": [counters]})
        reviewed = ref(f"measurement-{n}.json", {"reviewed_at": stamp(.87), "reviewer": "independent reconciler",
             "independent": True, "saw_predictions": False, "batch_id": linked.BATCH_ID, "source_review": source_review,
             "preseat_label": blind, "blind_label": blind, "sanitizer": sanitizer, "disagreement_resolved": True,
             "decision": measurement, "domain": domain, "tree": entry["tree"], "sensitive": False, "evidence": [counters]})
        ledger.append(dict(seat, **row, measurement_decision=measurement, source_review=source_review, measurement_review=reviewed))
    if fault == "order":
        ledger[1], ledger[2] = ledger[2], ledger[1]
    claim.update(sampling_lock=prelock, source_inventory=inventory, retention_review=retention_review, source_adjudications=ref("ledger.json", {
                 "inventory": inventory, "prelock": prelock, "scope": "synthetic", "sealed_at": stamp(.95), "rows": ledger}))
    nom = ref("nomination.json", {**{k: v for k, v in claim.items() if k != "retention_review"}, "cases": []})
    batch = ref("batch.json", claim)
    labels = {}
    linked_by_case = {row["case_id"]: row for row in ledger if "case_id" in row}
    for cid, entry in entries.items():
        label = evidence.read(entry["label"])
        label.update(batch=batch, protocol=revision, arms=claim["arms"])
        if cid in linked_by_case:
            label["preseat_label"] = evidence.read(linked_by_case[cid]["measurement_review"])["blind_label"]
            label["human_signed"] = not (fault == "new_missing_sign" and cid == "syn-005")
            label["signed_at"] = label["reviewed_at"]
        entry["label"] = ref(f"signbacks/{cid}.json", label)
        labels[cid] = {key: entry[key] for key in ("label", "indexes", "tree")}
    retained_confirmation = evidence.read(old_labels["retained_confirmation"])
    confirmation = ref("retained-confirmation.json", dict(retained_confirmation, batch=batch, protocol=revision, prior=legacy_sampling["prior"],
                                  human_signed=True, signed_at=retained_confirmation["reviewed_at"]))
    joint = ref("joint.json", {**old_labels, "format": "cirrodata.linked-fix-labels/v1",
        "protocol": revision, "batch": batch, "labels": labels, "retained_confirmation": confirmation})

    policy = ref("fixture-policy.sb", b"(deny network*)")
    out = ref("sandbox.stdout", {"format": "cirrodata.linked-fix-isolation-probe/v1", "status": "passed",
        "fixture_only": True, "actual": False, "arms": {
             arm: {"status": "passed", "policy_sha256": policy["sha256"], "exit": 0,
                   "checks": {key: (key != "network_denied" or fault != "open_network") for key in ROLE_CHECKS}}
             for arm in ARMS}})
    intent = ref("sandbox.intent.json", {"argv": ["python", "-m", "evaluation.linked_fix_isolation", "probe"],
        "cwd": "/fictional", "started_at": stamp(5.51)})
    execution = ref("sandbox.exit.json", {"exit_status": 0, "termination": "process_exit", "finished_at": stamp(5.52),
        "stdout": out, "stderr": ref("sandbox.stderr", b""), "intent": intent})
    iso = ref("isolation.json", {"format": "cirrodata.linked-fix-isolation/v1", "batch": batch,
        "reviewer": "fixture sandbox evaluator", "products": claim["arms"], "tested_at": stamp(5.53), "independent": True,
        "execution": execution, "policies": dict.fromkeys(ARMS, policy)})
    mounts = {}
    for seat in claim["cases"]:
        cid = seat["case_id"]
        mounts[cid] = {arm: ref(f"mount/{cid}-{arm}.json", {"case_id": cid, "arm": arm, "batch": batch,
                "product": claim["arms"][arm], "commit": seat["doris_commit"], "tree": seat["doris_tree"],
                "input_sha256": seat["input_sha256"], "index_sha256": seat["index_sha256"], "persistent_evidence": True,
                "context_id": cid + arm, "output_identity": cid if fault == "shared_out" else cid + arm,
                "readonly_inputs": True, "separate_permissions": True, "snapshot_verified": True}) for arm in ARMS}
    authorized = ref("run-approval.json", {"scope": "synthetic", "batch_id": linked.BATCH_ID, "status": "approved",
        "purpose": "release_linked_fix_first_attempts", "release_owner": "jijiawei", "approved_at": stamp(6.5 if fault == "early_arm" else 5.8),
        "protocol": revision, "batch": batch, "labels": joint, "arms": claim["arms"], "same_budget": LIMITS,
        "isolation": iso, "mounts": mounts})
    gate = ref("run-gate.json", {"format": "cirrodata.linked-fix-run-gate/v1", "approval": authorized,
                                 "isolation": iso, "mounts": mounts})
    returns.update(batch=batch, label_lock=joint, run_gate=gate)
    if fault == "no_run_approval":
        returns.pop("run_gate")
    return nom, batch, joint, gate, ref("results.json", returns), products, protocol


def read_case(evidence, name):
    return evidence.read(evidence.reference(evidence.root / name))


def test_linked_fix_normal_entry_and_independent_recompute(fixture):
    evidence = fixture[0]
    nom, batch, joint, gate, results, products, protocol = make_linked(fixture)
    call = cli_args(evidence, nom, "--verify-label-lock", joint, "source.json")
    call[-6:-2] = ["--verify-source-lock"]
    subprocess.run(call, check=True)
    assert read_case(evidence, "source.json")["status"] == "nominated"
    assert read_case(evidence, "source.json")["formal_seats"] == 0
    assert quality.verify_lock(evidence, batch, joint)["approved_to_start"] is False
    preflight = quality.verify_lock(evidence, batch, joint, gate)
    assert preflight["run_gate_verified"] is True and preflight["approved_to_start"] is False
    for name in ("first.json", "second.json"):
        subprocess.run(cli_args(evidence, batch, "--results", results, name), check=True)
    score = read_case(evidence, "first.json")
    assert (evidence.root / "first.json").read_bytes() == (evidence.root / "second.json").read_bytes()
    assert score["status"] == "passed" and score["scored"] == 12
    assert score["strata"]["retained"]["scored_pairs"] == 9 and score["strata"]["supplement"]["scored_pairs"] == 3
    assert score["strata"]["supplement"]["eligibility_counts"]["exposed_or_same_family"] == 1
    product = make_ref(evidence, "linked-product.json", {"format": "cirrodata.prospective-product/v1", "profile": PROFILE,
        "scope": "synthetic", "arms": products, "protocol": protocol, "sampling_revision": evidence.read(batch)["sampling_revision"],
        "implementation": readiness.implementation(ROOT, linked_fix=True), "frozen_at": stamp(-2)})
    readiness.verify_product(evidence, product, ROOT, products["candidate"]["identity"])


@pytest.mark.parametrize(("fault", "reason"), [
    ("shard", "invalid shard split"), ("cold", "cold census disagrees"), ("first_parent", "chain incomplete"),
    ("missing_cursors", "pagination"), ("missing_event", "closing event lists missing"),
    ("late_event", "mechanical source exclusion"), ("missing_edit", "could conceal a closing relationship"),
    ("issue_after_pr", "mechanical source exclusion"), ("order", "adjudication order"),
    ("tree", "parent or affected release"), ("leak", "leaked or drifted"),
    ("family_duplicate", "same-fix"), ("dispute", "earlier material source dispute"),
    ("shortage", "quota shortage"), ("exposure_family", "quota shortage"), ("new_missing_sign", "human sign-back"),
])
def test_source_and_seal_fail_closed(fixture, fault, reason):
    evidence = fixture[0]
    nom, batch, joint, _, _, *_ = make_linked(fixture, fault=fault)
    done = subprocess.run(cli_args(evidence, batch, "--verify-label-lock", joint, "blocked.json"), check=False)
    assert done.returncode == 2
    assert reason in read_case(evidence, "blocked.json")["gaps"][0]
    if fault == "shortage":
        source_only = quality.verify_source_lock(evidence, nom)
        assert source_only["status"] == "blocked" and source_only["formal_seats"] == 0


@pytest.mark.parametrize("shape", ["retry_bytes", "next_second", "deleted_body_with_commit"])
def test_known_archive_variations_keep_legitimate_rows(fixture, shape):
    evidence = fixture[0]
    _, batch, joint, _, _, *_ = make_linked(fixture, fault=shape)
    result = quality.verify_lock(evidence, batch, joint)
    assert result["approved_to_start"] is False


def test_legacy_exposure_and_exact_closed_batch_fix_identities():
    decision = {"supplement_window": {"common_fix_exclusions": {
        "60634": {"fix": 61050}, "60971": {"fix": 60854}, "61787": {"fix": 61788},
    }}}
    seen = {"fixes": ["apache/doris:commit:" + "a" * 40]}
    previous = {"fixes": ["apache/doris:pr:31999"], "separate_known_pr_numbers": [32000]}
    exposure = linked.exposed_fixes(seen, previous, decision)
    assert exposure == {"oid:" + "a" * 40, "pr:31999", "pr:32000",
                        *("pr:" + str(n) for n in decision_fix_numbers(decision)),
                        *("oid:" + value for value in linked.PRIOR_MERGES.values())}


def decision_fix_numbers(decision):
    return [row["fix"] for row in decision["supplement_window"]["common_fix_exclusions"].values()]


def test_collector_rebuilds_from_unindexed_raw_capture(fixture):
    evidence = fixture[0]
    nomination, *_ = make_linked(fixture, fault="retry_bytes")
    claim = evidence.read(nomination)
    expected = evidence.read(claim["source_inventory"])
    prelock = evidence.read(claim["sampling_lock"])
    archive = []
    no_stderr = make_ref(evidence, "transport/empty-stderr", b"")

    def attempts(refs):
        for ref in refs:
            row = evidence.read(ref)
            archive.append({**row, "stderr": row.get("stderr", no_stderr)})

    def walk(node):
        for refs in node["pages"]:
            attempts(refs)
        for child in node.get("children", []):
            walk(child)

    for capture in (expected["capture"], expected["cold_capture"]):
        walk(capture["search"])
        for refs in capture["details"].values():
            attempts(refs)
    issues = iter((106, 150, 111, 112))
    for number, rel in expected["relationships"].items():
        for name in ("closing_references", "body_history"):
            for refs in rel[name]:
                attempts(refs)
        for pages in rel["events"].values():
            for refs in pages:
                attempts(refs)
        if number != "1000":
            record = expected["issues"][str(next(issues))]
            attempts(record["rest"])
            attempts(record["creation"])
    objects = {}
    for ref in expected["first_parent"] + expected["off_chain"]:
        for row in evidence.read(ref):
            objects[row["oid"]] = make_ref(evidence, "transport/objects/" + row["oid"], b64decode(row["base64"]))
    transcript = make_ref(evidence, "transport/transcript.json", {"format": "cirrodata.linked-fix-raw-transcript/v1",
        "prelock": claim["sampling_lock"], "scope": "synthetic", "requests": archive, "objects": objects})
    subprocess.run([sys.executable, "-m", "evaluation.linked_fix_collect", "--evidence-root", str(evidence.root),
                    "--prelock", claim["sampling_lock"]["path"], "--prelock-sha256", claim["sampling_lock"]["sha256"],
                    "--transcript", transcript["path"], "--transcript-sha256", transcript["sha256"], "--out", "collected"],
                   check=True, cwd=ROOT)
    receipt = read_case(evidence, "collected/receipt.json")
    generated = evidence.read(receipt["inventory"])
    opened = source.timestamp(prelock["locked_at"])
    assert receipt["status"] == "verified" and len(receipt["requests"]) == len(archive)
    assert receipt["source_rows"] == 6 and len(receipt["read_set"]) > 2 * len(archive)
    assert source.verify_catalog(evidence, prelock, expected, opened, source.timestamp(expected["exported_at"])) == (
        source.verify_catalog(evidence, prelock, generated, opened, source.timestamp(generated["exported_at"])))


@pytest.mark.parametrize(("fault", "reason"), [
    ("open_network", "boundary check"), ("shared_out", "context or write destination"),
    ("no_run_approval", "separately approved"), ("early_arm", "predates"),
])
def test_score_does_not_consume_unreleased_pairs(fixture, fault, reason):
    evidence = fixture[0]
    _, batch, _, _, results, *_ = make_linked(fixture, fault=fault)
    done = subprocess.run(cli_args(evidence, batch, "--results", results, "blocked.json"), check=False)
    assert done.returncode == 2
    assert reason in read_case(evidence, "blocked.json")["gaps"][0]


def test_git_export_drops_extra_objects(fixture):
    _, repo, _, exact, _ = fixture
    (repo / "src/value.cpp").write_text("synthetic future\n")
    git(repo, "add", "src/value.cpp")
    git(repo, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", "commit", "-qm", "future")
    out = repo.parent / "one"
    tree = export_shallow(repo, exact["doris_commit"], out)
    verify_shallow(out, exact["doris_commit"], tree)
    assert len(git(out, "rev-list", "HEAD").splitlines()) == 1
    assert b"synthetic future" not in (out / "src/value.cpp").read_bytes()


def test_explicit_close_only_from_repository_prose():
    assert source.close_numbers(
        "Fixes: #17 and apache/doris#18\nResolves https://github.com/apache/doris/issues/19.\n"
        "Closes others/project#90.\nMentions #91.\n\n```\nFixes #20\n```\n\n`Fixes #21`\n<!-- closes #22 -->") == {17, 18, 19}
