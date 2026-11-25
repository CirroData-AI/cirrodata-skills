"""Score a prelocked paired first-pass batch. Never selects samples or runs retrieval."""
from __future__ import annotations

from collections import Counter
from datetime import timedelta
import hashlib
import re
from pathlib import Path

from cirrodata_skills.prospective_journal import (
    ARMS, BASELINE, INDEX_FILES, LIMITS, PROFILE, PROTOCOL_SHA, Evidence,
    digest, is_hash, read_json, relative_path, require, timestamp, validate_identity,
    validate_report, verify_command, verify_release, wheel_payload_digest,
)
from cirrodata_skills.repair_cycle_bootstrap import sha256_file, sha256_object
from evaluation.investigation_scoring import bound_test_evidence, is_test_path, score_separated

DOMAINS = ("FE analysis/rewrite", "BE scalar/execution", "LOAD/protocol", "storage/recovery",
           "catalog/schema-change", "auth/transaction")
SCORED_SEATS = 12
ERRORS = (OSError, TypeError, ValueError, KeyError, AttributeError, IndexError, UnicodeError)


def tree_blobs(raw, expected):
    """Prove path-to-blob bindings against the exact Git tree without reading source text."""
    trees = {"": []}
    blobs = {}
    seen = set()
    require(raw.endswith(b"\0"), "Git tree inventory must be NUL terminated")
    for row in raw[:-1].split(b"\0"):
        head, name = row.split(b"\t", 1)
        mode, kind, sha = head.decode("ascii").split(" ")
        path = name.decode("utf-8")
        relative_path(path)
        require(path not in seen and is_hash(sha, 40), "duplicate or malformed Git tree entry")
        seen.add(path)
        directory, _, leaf = path.rpartition("/")
        require(directory in trees, "parent tree missing or out of order")
        require((mode, kind) in {("040000", "tree"), ("100644", "blob"), ("100755", "blob"),
                                 ("120000", "blob"), ("160000", "commit")}, "unexpected tree entry")
        trees[directory].append((leaf.encode("utf-8"), mode, bytes.fromhex(sha)))
        if kind == "tree":
            trees[path] = []
        if mode in ("100644", "100755"):
            blobs[path] = sha
    computed = {}
    for directory in reversed(trees):
        data = bytearray()
        for leaf, mode, sha in sorted(trees[directory], key=lambda row: row[0] + (b"/" if row[1] == "040000" else b"")):
            if mode == "040000":
                child = directory + "/" + leaf.decode() if directory else leaf.decode()
                require(computed[child] == sha, "subtree hash mismatch")
            data.extend(mode.lstrip("0").encode() + b" " + leaf + b"\0" + sha)
        computed[directory] = hashlib.sha1(f"tree {len(data)}\0".encode() + data).digest()
    require(computed[""].hex() == expected, "Doris tree inventory hash mismatch")
    return blobs


class FrozenIndexes:
    def __init__(self, evidence):
        self.evidence = evidence
        self.files = {}
        self.bytes = 0

    def verify(self, refs, locked):
        require(set(refs) == INDEX_FILES, "five exact index originals required")
        base = {key: value for key, value in locked["index_sha256"].items() if key != "summary.json"}
        for name, ref in refs.items():
            require(set(ref) == {"path", "sha256"} and locked["index_sha256"][name] == ref["sha256"],
                    f"frozen index binding drift: {name}")
            path = self.evidence.at(ref["path"])
            require(path.is_file() and not path.is_symlink(), "index original missing")
            if path not in self.files:
                size = path.stat().st_size
                self.bytes += size
                require(size <= 128 * 1024 * 1024 and self.bytes <= 2 * 1024**3, "index evidence byte limit exceeded")
                self.files[path] = sha256_file(path)
            require(self.files[path] == ref["sha256"], "index original hash mismatch")
        summary = self.evidence.read(refs["summary.json"])["repository_binding"]
        require(summary["schema_version"] == "cirrodata.repository-index-binding/v2"
                and summary["status"] == "bound"
                and summary["head_sha"] == locked["doris_commit"] and summary["tree_sha"] == locked["doris_tree"]
                and summary["index_files_sha256"] == base
                and sha256_object(summary["extraction_config"]) == locked["index_config_sha256"],
                "original index metadata disagrees with the locked case")

    def reverify(self):
        for path, expected in self.files.items():
            require(path.resolve() == path and path.stat().st_size <= 128 * 1024 * 1024
                    and sha256_file(path) == expected, "index changed during scoring")


def by_case(items):
    require(isinstance(items, list) and len(items) <= SCORED_SEATS, "expected at most 12 locked seats")
    rows = {}
    for item in items:
        cid = item["case_id"]
        require(isinstance(cid, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{2,127}", cid)
                and cid not in rows, "ambiguous seat identity")
        rows[cid] = item
    return rows


def independent_review(value, *, role):
    require(isinstance(value["reviewer"], str) and value["reviewer"].strip()
            and value["participated_in_development"] is False and value["saw_rankings"] is False
            and value["saw_arm_identities"] is False, f"independent blind {role} declaration required")
    return timestamp(value["reviewed_at"])


def approved_label(label, seat, tree, claim):
    when = independent_review(label, role="label")
    verify_label_duties(label, seat, tree, claim)
    return when


def verify_label_duties(label, seat, tree, claim):
    require(seat["case_id"] == label["case_id"] and label["domain"] == seat["domain"]
            and label["problem_family"] == seat["problem_family"] and label["doris_tree"] == seat["doris_tree"]
            and label["input_sha256"] == seat["input_sha256"]
            and label["applicability"] == "applicable" and label["assistance"] == "autonomous"
            and label["unresolved_disagreement"] is False,
            "independent label differs from the locked autonomous seat")
    require(all(type(label[key]) is bool for key in ("cross_layer", "without_dedicated_path_rule"))
            and isinstance(label["basis"], str) and bool(label["basis"].strip()), "coverage classification missing")
    groups = label["responsibility_groups"]
    require(isinstance(groups, list) and 1 <= len(groups) <= 32, "bounded responsibility alternatives required")
    for group in groups:
        paths = group["required_files"] + group["required_companions"]
        require(isinstance(group["required_files"], list) and bool(group["required_files"])
                and isinstance(group["required_companions"], list) and 2 <= len(set(paths)) == len(paths) <= 64
                and all(not is_test_path(path) for path in group["required_files"])
                and any(is_test_path(path) for path in paths), "each approved alternative needs production and test duties")
        require(all(path in tree and label["source_blobs"].get(path) == tree[path] for path in paths),
                "label path/blob differs from the exact Git tree")
    require(label["scope"] == claim["scope"], "label scope differs from the batch")


def first_pass(evidence, locked, publish, arm, prepared, release):
    ref = publish["outcomes"][arm]
    expected = release["arms"][arm]["path"].removesuffix("prepared.json")
    require(ref["path"] == expected + "outcome.json", "first outcome cannot be replaced by a retry")
    outcome = evidence.read(ref)
    require(outcome["arm"] == arm and outcome["attempt"] == "first"
            and outcome["registration"] == prepared["registration"], "outcome registration drift")
    if outcome["status"] != "report_produced":
        for original in outcome.get("retained", {}).values():
            evidence.read(original, raw=True)
        raise ValueError(arm + " first pass blocked: " + outcome.get("reason", "unknown cost or absent report"))
    require(outcome["execution"]["path"] == expected + "first-pass.exit.json", "wrong first execution receipt")
    receipt = verify_command(evidence, outcome["execution"])
    require(receipt["intent"]["path"] == expected + "first-pass.intent.json"
            and receipt["stderr"]["path"] == expected + "first-pass.stderr"
            and receipt["stdout"]["path"] == expected + "first-pass.stdout", "first-pass originals differ")
    intent = evidence.read(receipt["intent"])
    cmd = intent["argv"]
    run_id = prepared["run_id"]
    workspace = evidence.read(prepared["contract"])["workspace"]
    require(cmd[1:3] == ["-c", "import sys; sys.path.pop(0); from cirrodata_skills.cli import main; raise SystemExit(main())"]
            and cmd[3:] == ["replay", "investigate-v2", "--workspace", workspace, "--run-id", run_id,
                            "--index-dir", locked["index"], "--max-files", "11", "--max-terms", "12"]
            and cmd[0] == locked["environment"]["executable"]
            and intent["cwd"] == str(Path(workspace).parent)
            and intent["environment"] == dict(locked["environment"]["variables"],
                                               PYTHONPATH=str(Path(workspace).parent / "installed"))
            and receipt["exit_status"] == 0 and receipt["termination"] == "process_exit"
            and intent["release"] == publish["release"] and outcome["report"] == receipt["stdout"],
            "first pass command, release or raw output binding drift")
    require(timestamp(release["released_at"]) <= timestamp(intent["started_at"]) <= timestamp(receipt["finished_at"])
            <= timestamp(outcome["finalized_at"]) <= timestamp(publish["published_at"]), "pair timestamps are out of order")
    require(all(locked[key] == value for key, value in outcome["snapshot"].items())
            and set(outcome["snapshot"]) == {"doris_commit", "doris_tree", "index_sha256",
                                              "index_config_sha256", "git_index_sha256"}, "post-run snapshot drift")
    report = evidence.read(outcome["report"])
    budget = validate_report(report, locked, run_id, prepared["contract"]["sha256"])
    require(outcome["cost_status"] == "measured" and outcome["cost"] == budget, "physical read costs unknown or drifted")
    return report


def context_for(report, blobs):
    context = []
    seen = set()
    for item in report["files"]:
        path = item["path"]
        require(path not in seen and path in blobs and blobs[path] == item["blob_id"]
                and item["editable"] is False and item["kind"] in ("source", "test"), "invalid context or blob")
        seen.add(path)
        context.append({key: item[key] for key in ("path", "kind", "blob_id")})
    goldens = bound_test_evidence(report["files"])
    require(all(blobs.get(item["path"]) == item["blob_id"] for item in goldens), "golden blob drift")
    return {"context": context, "test_evidence": goldens}


class BlockedPair(ValueError):
    def __init__(self, reason, arms):
        super().__init__(reason)
        self.arms = arms


def read_pre_release_failure(evidence, publication, locked, entry, prefix):
    require(publication["case"] == entry["case"] and set(publication["arm_states"]) == set(ARMS),
            "blocked publication does not identify its original arms")
    require(not evidence.at(prefix + "released.json").exists(), "blocked publication conflicts with a release")
    details = {}
    for arm, state in publication["arm_states"].items():
        originals = state["originals"]
        folder = prefix + f"{arm}/first/"
        require(all(ref["path"].startswith(folder) and
                    (key == "staged_input" or ref["path"] == folder + key) for key, ref in originals.items()),
                "blocked arm references a foreign original")
        for ref in originals.values():
            evidence.read(ref, raw=True)
        started = any(evidence.at(folder + "first-pass." + suffix).exists()
                      for suffix in ("intent.json", "exit.json", "stdout", "stderr"))
        require((state["cost_status"], state["source_bytes"]) ==
                (("unknown", None) if started else ("known_not_started", 0)), "blocked cost does not match start evidence")
        stage = state["stage"]
        require(stage in ("not_registered", "incomplete_preparation", "prepared")
                and (stage == "not_registered") == ("registration.json" not in originals),
                "blocked preparation state differs from originals")
        if stage == "prepared":
            from cirrodata_skills.prospective_journal import verify_prepared

            verify_prepared(evidence, originals["prepared.json"], locked, arm, case_ref=entry["case"])
        details[arm] = {key: state[key] for key in ("stage", "cost_status", "source_bytes", "reason")}
    reasons = []
    for ref in publication["release_blocks"]:
        require(ref["path"].startswith(prefix + "release-blocks/"), "foreign release blocker")
        blocked = evidence.read(ref)
        require(blocked["case_id"] == locked["case_id"] and blocked["status"] == "blocked"
                and timestamp(blocked["at"]) <= timestamp(publication["published_at"]),
                "blocked case release receipt has wrong binding")
        reasons.extend(f"{gap['arm']}: {gap['reason']}" for gap in blocked["gaps"])
    if not reasons:
        reasons.extend(f"{arm}: {row['reason']}" for arm, row in details.items())
    raise BlockedPair("no paired first-pass release; " + "; ".join(reasons), details)


def summarize_released_failure(evidence, locked, publish, release):
    details = {}
    reason = []
    all_reports = True
    for arm in ARMS:
        prepared = evidence.read(release["arms"][arm])
        outcome_ref = publish["outcomes"][arm]
        folder = release["arms"][arm]["path"].removesuffix("prepared.json")
        try:
            require(outcome_ref["path"] == folder + "outcome.json", "not the original outcome")
            outcome = evidence.read(outcome_ref)
            require(outcome["arm"] == arm and outcome["attempt"] == "first"
                    and outcome["registration"] == prepared["registration"]
                    and timestamp(evidence.read(prepared["registration"])["registered_at"])
                    <= timestamp(outcome["finalized_at"]) <= timestamp(publish["published_at"]),
                    "outcome registration or time changed")
            if outcome["status"] == "report_produced":
                report = first_pass(evidence, locked, publish, arm, prepared, release)
                budget = report["budget"]
                details[arm] = {"status": "report_produced", "cost_status": "measured", "cost": budget,
                                "source_bytes": budget["inspected_bytes"], "outcome": outcome_ref}
            else:
                require(outcome["status"] == "blocked", "unsupported first attempt outcome")
                files = outcome.get("retained", {})
                for name, ref in files.items():
                    require(ref["path"] == folder + name, "blocked outcome original escaped its attempt")
                    evidence.read(ref, raw=True)
                if "execution" in outcome:
                    require(outcome["execution"]["path"] == folder + "first-pass.exit.json", "foreign exit receipt")
                    verify_command(evidence, outcome["execution"])
                started = any(evidence.at(folder + name).exists() for name in
                              ("first-pass.intent.json", "first-pass.exit.json", "first-pass.stdout", "first-pass.stderr"))
                if started:
                    require(outcome["cost_status"] == "unknown" and outcome["cost"] is None,
                            "interrupted attempt must retain unknown physical costs")
                else:
                    require(outcome["cost_status"] == "known_not_started" and
                            outcome["cost"] == {"inspected_bytes": 0, "inspected_files": 0, "golden_files": 0,
                                               "golden_bytes": 0, "total_search_probes": 0},
                            "unstarted arm must retain the verified zero cost")
                all_reports = False
                message = outcome["reason"]
                reason.append(f"{arm}: {message}")
                details[arm] = {"status": "blocked", "cost_status": outcome["cost_status"], "cost": outcome["cost"],
                                "source_bytes": None if started else 0, "reason": message, "outcome": outcome_ref}
        except ERRORS as exc:
            all_reports = False
            reason.append(f"{arm}: {exc}")
            details[arm] = {"status": "invalid_evidence", "cost_status": "unknown",
                            "cost": None, "source_bytes": None, "reason": str(exc), "outcome": outcome_ref}
    require(not all_reports, "blocked pair incorrectly marks two measurable first passes")
    raise BlockedPair("paired first pass blocked; " + "; ".join(reason), details)


def score_case(evidence, indexes, seat, entry, claim, lock_at, payload_hashes, sealed_at, *, joint_sealed_at=None):
    locked = evidence.read(entry["case"])
    require(all(locked[field] == seat[field] for field in ("case_id", "doris_commit", "doris_tree",
                "input_sha256", "index_sha256", "index_config_sha256", "query"))
            and locked["profile"] == PROFILE and locked["protocol_sha256"] == PROTOCOL_SHA
            and locked["scope"] == claim["scope"] and locked["batch_id"] == claim["batch_id"]
            and locked["limits"] == LIMITS and lock_at <= timestamp(locked["registered_at"]),
            "case registration differs from the locked seat")
    for arm in ARMS:
        require(all(locked["arms"][arm][key] == value for key, value in claim["arms"][arm].items()),
                "paired product identity drift")
    path = entry["case"]["path"].removesuffix("case.json")
    require(entry["published"]["path"] == path + "published.json", "wrong published record")
    publish = evidence.read(entry["published"])
    require(timestamp(publish["published_at"]) <= sealed_at, "result was sealed before the first outcome")
    if publish.get("status") == "blocked_before_release":
        read_pre_release_failure(evidence, publish, locked, entry, path)
    require(publish["release"]["path"] == path + "released.json" and set(publish["outcomes"]) == set(ARMS),
            "two published first attempts required")
    release = verify_release(evidence, publish["release"], locked)
    require(release["case"] == entry["case"] and all(release["arms"][arm]["path"] == path + arm + "/first/prepared.json"
                                                    for arm in ARMS), "pair metadata path drift")
    require(joint_sealed_at is None or joint_sealed_at <= timestamp(release["released_at"]),
            "first-pass release predates the joint twelve-seat label seal")
    if publish.get("status") == "blocked_after_release":
        summarize_released_failure(evidence, locked, publish, release)
    require(publish.get("status", "published") == "published", "unknown publication state")
    indexes.verify(entry["indexes"], locked)
    blobs = tree_blobs(evidence.read(entry["tree"], raw=True), locked["doris_tree"])
    label = evidence.read(entry["label"])
    require(lock_at <= approved_label(label, seat, blobs, claim) <= timestamp(release["released_at"]),
            "labels must be fixed before first-pass release")
    reports = {}
    for arm in ARMS:
        prepared = evidence.read(release["arms"][arm])
        require(prepared["wheel_payload_sha256"] == payload_hashes[arm], "sealed payload differs from exact wheel")
        reports[arm] = first_pass(evidence, locked, publish, arm, prepared, release)
    contexts = {arm: context_for(report, blobs) for arm, report in reports.items()}
    review = evidence.read(entry["context_review"])
    require(timestamp(publish["published_at"]) <= independent_review(review, role="context") <= sealed_at
            and review["case_id"] == seat["case_id"] and review["published_sha256"] == entry["published"]["sha256"]
            and review["unresolved_disagreement"] is False, "context review is not bound or is disputed")
    expected = {item["path"] for result in contexts.values() for item in result["context"]}
    classifications = review["files"]
    require(isinstance(classifications, dict) and set(classifications) == expected
            and all(item["classification"] in ("relevant", "unrelated") and item["blob_id"] == blobs[path]
                    and isinstance(item["basis"], str) and item["basis"].strip() for path, item in classifications.items()),
            "context classification incomplete, insufficient or incorrect")
    relevant = {p for group in label["responsibility_groups"]
                for p in group["required_files"] + group["required_companions"]}
    unrelated = {path for path, item in classifications.items() if item["classification"] == "unrelated"}
    require(not unrelated & relevant, "context review conflicts with the duty label")
    row = {arm: score_separated(dict(label, unrelated_paths=unrelated), context, 5)
           for arm, context in contexts.items()}
    return dict(row, case_id=seat["case_id"], domain=label["domain"], problem_family=label["problem_family"],
                cross_layer=label["cross_layer"], without_dedicated_path_rule=label["without_dedicated_path_rule"],
                cost={arm: reports[arm]["budget"] for arm in ARMS})


def verify_sampling(evidence, claim, seats, lock_at):
    from evaluation.prospective_source import verify_revised_sources
    rules = evidence.read(claim["sampling_lock"])
    revised = "sampling_revision" in claim
    require(revised == ("revised_public_source" in rules)
            and (not revised or "bug_label" not in rules), "mixed or missing sampling revision")
    require(timestamp(rules["locked_at"]) <= lock_at and rules["scope"] == claim["scope"]
            and rules["selector_independent"] is True, "independently registered sampling inventory required")
    require("source_inventory" not in rules, "sampling rules may not pre-reference a future export")
    inventory = evidence.read(claim["source_inventory"])
    after, before = timestamp(rules["closed_from"]), timestamp(rules["closed_until"])
    require(before - after == timedelta(days=90) and before <= timestamp(rules["locked_at"]),
            "sampling lock requires a completed 90-day UTC window")
    require((revised or (isinstance(rules["bug_label"], str) and bool(rules["bug_label"].strip())))
            and isinstance(rules["query"], str) and bool(rules["query"].strip())
            and rules["domains"] == list(DOMAINS), "sampling rules must fix query, label and domains")
    already = evidence.read(rules["seen_lock"])
    require(timestamp(already["locked_at"]) <= timestamp(rules["locked_at"])
            and isinstance(already["issue_ids"], list) and isinstance(already["fixes"], list),
            "previously seen inventory must be locked before sampling rules")
    require(inventory["sampling_lock"] == claim["sampling_lock"] and inventory["query"] == rules["query"],
            "source export is not bound to the earlier rules")
    if revised:
        verify_revised_sources(evidence, rules, claim, inventory, lock_at)
    else:
        pages = inventory["pages"]
        require(inventory["reported_total"] == sum(len(evidence.read(ref)["items"]) for ref in pages)
                and [item for ref in pages for item in evidence.read(ref)["items"]] ==
                [{key: item[key] for key in ("issue", "closed_at", "labels")} for item in inventory["items"]]
                and all(evidence.read(ref)["page"] == position and evidence.read(ref)["query"] == rules["query"]
                        for position, ref in enumerate(pages, 1)),
                "raw pagination and selected source list differ")
    require(inventory["format"] == "cirrodata.prospective-source-inventory/v1"
            and type(inventory["reported_total"]) is int
            and isinstance(inventory["items"], list)
            and inventory["reported_total"] == len(inventory["items"]) <= 20000
            and inventory["pagination_complete"] is True
            and timestamp(rules["locked_at"]) <= timestamp(inventory["exported_at"]) <= lock_at,
            "sampling source export is incomplete or out of order")
    seen_issue_ids, admitted = set(), {domain: [] for domain in DOMAINS}
    for item in inventory["items"]:
        issue = item["issue"]
        require(type(issue) is int and issue > 0 and issue not in seen_issue_ids, "duplicated source issue")
        seen_issue_ids.add(issue)
        require(after <= timestamp(item["closed_at"]) < before and (revised or rules["bug_label"] in item["labels"]),
                "exported issue lies outside frozen UTC window or label")
        if item["decision"] == "eligible":
            require(issue not in already["issue_ids"] and not set(item.get("fixes", [])) & set(already["fixes"])
                    and item["domain"] in admitted and item["case_id"]
                    and all(item[key] is False for key in ("previously_seen", "assisted", "duplicate_or_same_fix")),
                    "eligible source has an unresolved exclusion")
            admitted[item["domain"]].append((timestamp(item["closed_at"]), issue, item))
        else:
            require(item["decision"] == "excluded" and isinstance(item["basis"], str) and item["basis"].strip(),
                    "exclusion reason missing")
    selected = {item["case_id"]: item
                for options in admitted.values() for _, _, item in sorted(options, key=lambda x: x[:2])[:2]}
    require(len(selected) == sum(min(len(options), 2) for options in admitted.values())
            and set(seats) == set(selected), "locked seats differ from deterministic domain selection")
    fields = ("issue", "domain", "doris_commit", "doris_tree", "input_sha256")
    if revised:
        fields += ("query",)
    for case_id, seat in seats.items():
        require(all(seat[key] == selected[case_id][key] for key in fields),
                "locked seat differs from source inventory")


def batch_inputs(evidence, claim, *, nomination_only=False):
    from evaluation import prospective_linked_fix as linked_fix, prospective_supplement as supplement

    require(claim["format"] == "cirrodata.prospective-batch/v1" and claim["profile"] == PROFILE
            and claim["protocol"]["sha256"] == PROTOCOL_SHA and claim["scope"] in ("synthetic", "prospective"),
            "unknown or mixed evaluation profile")
    evidence.read(claim["protocol"], raw=True)
    require(set(claim["arms"]) == set(ARMS), "two isolated arm identities required")
    for item in claim["arms"].values():
        validate_identity(item)
    if claim["scope"] == "prospective":
        require(all(claim["arms"]["baseline"][key] == value for key, value in BASELINE.items()), "unapproved baseline wheel")
    require(set(claim["arm_artifacts"]) == set(ARMS), "missing archived arm wheels")
    payload_hashes = {}
    for arm, ref in claim["arm_artifacts"].items():
        require(ref["sha256"] == claim["arms"][arm]["wheel_sha256"], "archived wheel identity differs")
        payload_hashes[arm] = wheel_payload_digest(evidence.read(ref, raw=True))
    lock_at = timestamp(claim["locked_at"])
    seats = by_case(claim["cases"])
    revised = claim.get("sampling_revision", {}).get("sha256") == supplement.REVISION_SHA
    linked = claim.get("sampling_revision", {}).get("sha256") == linked_fix.REVISION_SHA
    require(revised == (claim["batch_id"] == supplement.BATCH_ID) and
            linked == (claim["batch_id"] == linked_fix.BATCH_ID), "supplement batch or revision cannot be substituted")
    require(not nomination_only or linked, "source-only entry belongs to the linked-fix protocol")
    sampling = None
    if linked:
        sampling = linked_fix.verify_sampling(evidence, claim, seats, lock_at, DOMAINS, nomination_only=nomination_only)
    elif revised:
        sampling = supplement.verify_sampling(evidence, claim, seats, lock_at, DOMAINS)
    else:
        verify_sampling(evidence, claim, seats, lock_at)
    require(len({(seat["doris_commit"], seat["input_sha256"]) for seat in seats.values()}) == len(seats),
            "duplicate locked input identity")
    return seats, lock_at, payload_hashes, sampling


def verify_source_lock(evidence, claim_ref):
    claim = evidence.read(claim_ref)
    _, _, _, report = batch_inputs(evidence, claim, nomination_only=True)
    evidence.verify()
    return {"format": "cirrodata.linked-fix-source-check/v1", "batch": claim_ref, "scope": claim["scope"],
            "automatic_mutation_authorized": False, **report}


def verify_lock(evidence, claim_ref, labels_ref, run_ref=None):
    """Read-only joint verification; linked-fix run approval remains separately bound."""
    from evaluation import prospective_linked_fix as linked_fix, prospective_supplement as supplement
    from cirrodata_skills.prospective_journal import now

    claim = evidence.read(claim_ref)
    seats, lock_at, _, sampling = batch_inputs(evidence, claim)
    require(sampling is not None, "joint label preflight requires the approved 9+3 revision")
    is_linked = claim["sampling_revision"]["sha256"] == linked_fix.REVISION_SHA
    verifier = linked_fix if is_linked else supplement
    labels, sealed = verifier.verify_label_seal(evidence, claim, claim_ref, seats, sampling, labels_ref, lock_at)
    extra = {}
    if is_linked:
        extra = {"run_gate": run_ref, "run_gate_verified": run_ref is not None,
                 "approved_to_start": run_ref is not None and claim["scope"] == "prospective"}
        if run_ref is not None:
            linked_fix.verify_run_gate(evidence, claim, claim_ref, labels_ref, sealed, run_ref, seats, timestamp(now()))
    else:
        require(run_ref is None, "old protocol cannot consume the new run gate")
    evidence.verify()
    return {"format": "cirrodata.prospective-preflight/v1", "status": "verified",
            "batch": claim_ref, "labels": labels_ref, "scope": claim["scope"],
            "registered_seats": len(seats), "sealed_at": labels["sealed_at"],
            "strata": sampling["strata"], "automatic_mutation_authorized": False, **extra}


def evaluate(evidence, claim_ref, results_ref):
    """The batch lock is the denominator. Preserve every seat and every blocking reason."""
    from evaluation import prospective_linked_fix as linked_fix, prospective_supplement as supplement

    claim, results = evidence.read(claim_ref), evidence.read(results_ref)
    require(results["format"] == "cirrodata.prospective-results/v1" and results["batch"] == claim_ref,
            "returns do not bind the batch lock")
    seats, lock_at, payload_hashes, sampling = batch_inputs(evidence, claim)
    sealed_at = timestamp(results["sealed_at"])
    require(sealed_at >= lock_at, "batch result seal predates inputs")
    entries = by_case(results["cases"])
    require(set(entries) <= set(seats), "foreign or substituted seat")
    require((sampling is not None) == ("label_lock" in results), "mixed or missing joint label seal")
    joint, joint_sealed_at = None, None
    is_linked = claim.get("sampling_revision", {}).get("sha256") == linked_fix.REVISION_SHA
    require(is_linked == ("run_gate" in results), "linked-fix results require a separately approved isolation run gate")
    if sampling is not None:
        verifier = linked_fix if is_linked else supplement
        joint, joint_sealed_at = verifier.verify_label_seal(
            evidence, claim, claim_ref, seats, sampling, results["label_lock"], lock_at,
        )
        require(joint_sealed_at <= sealed_at, "results predate joint seal")
        if is_linked:
            joint_sealed_at = linked_fix.verify_run_gate(
                evidence, claim, claim_ref, results["label_lock"], joint_sealed_at, results["run_gate"], seats, sealed_at,
            )
    indexes = FrozenIndexes(evidence)
    rows, scored, gaps = [], [], []
    for cid, seat in seats.items():
        try:
            require(seat["domain"] in DOMAINS and seat["applicability"] == "applicable"
                    and seat["assistance"] == "autonomous" and seat["unresolved_disagreement"] is False,
                    "locked seat lacks autonomous eligibility")
            require(cid in entries, "missing first-pass pair or label")
            entry = entries[cid]
            if joint is not None:
                require(all(entry[key] == joint["labels"][cid][key] for key in ("indexes", "tree", "label")),
                        "result label, index or tree differs from the joint seal")
            row = score_case(evidence, indexes, seat, entry, claim, lock_at, payload_hashes, sealed_at,
                             joint_sealed_at=joint_sealed_at)
            scored.append(row)
            rows.append(row)
        except ERRORS as exc:
            failure = {"case_id": cid, "domain": seat.get("domain"), "status": "blocked", "reason": str(exc)}
            if isinstance(exc, BlockedPair):
                failure["arm_states"] = exc.arms
            rows.append(failure)
            gaps.append(f"{cid}: {exc}")
    coverage = Counter(row["domain"] for row in scored)
    metrics = {arm: {"complete_hits": sum(row[arm]["complete_responsibility_hit"] for row in scored),
                     "unrelated_files": sum(row[arm]["unrelated_files"] for row in scored),
                     "context_denominator": sum(row[arm]["context_files"] for row in scored)}
               for arm in ARMS}
    left, right = (metrics[arm] for arm in ARMS)
    complete = len(scored) == len(seats) == SCORED_SEATS
    eligible_domains = complete and all(coverage[domain] == 2 for domain in DOMAINS)
    if not eligible_domains:
        gaps.append("requires 12 autonomous seats with exactly two per domain")
    nonzero_noise = all(metric["context_denominator"] > 0 for metric in metrics.values())
    if not nonzero_noise:
        gaps.append("context noise fraction has a zero denominator")
    for metric in metrics.values():
        metric["case_denominator"] = SCORED_SEATS
        metric["complete_recall"] = metric["complete_hits"] / SCORED_SEATS if complete else None
        count = metric["context_denominator"]
        metric["unrelated_context_fraction"] = metric["unrelated_files"] / count if complete and count else None
    families = sorted({row["problem_family"] for row in scored if row["without_dedicated_path_rule"]})
    useful = sorted({row["problem_family"] for row in scored
                     if row["without_dedicated_path_rule"] and row["candidate"]["complete_responsibility_hit"]})
    cross = sorted({row["problem_family"] for row in scored if row["cross_layer"]})
    checks = {
        "recall_at_least_10": right["complete_hits"] >= 10 if complete else None,
        "recall_non_regression": right["complete_hits"] >= left["complete_hits"] if complete else None,
        "noise_non_regression": (right["unrelated_files"] * left["context_denominator"] <=
                                 left["unrelated_files"] * right["context_denominator"]) if complete and nonzero_noise else None,
        "three_rule_uncovered_families": len(families) >= 3 if complete else None,
        "three_useful_rule_uncovered_families": len(useful) >= 3 if complete else None,
        "one_cross_layer_family": bool(cross) if complete else None,
    }
    indexes.reverify()
    evidence.verify()
    status = "blocked" if gaps else ("passed" if all(checks.values()) else "failed")
    strata = {}
    if sampling is not None:
        for row in rows:
            row["stratum"] = "retained" if row["case_id"] in sampling["retained"] else "supplement"
        strata = {"sampling_revision": claim["sampling_revision"], "label_lock": results["label_lock"],
                  "strata": supplement.summarize(rows, sampling)}
    return {"format": "cirrodata.prospective-quality/v1", "profile": PROFILE, "protocol_sha256": PROTOCOL_SHA,
            "batch": claim_ref, "results": results_ref, "scope": claim["scope"], "status": status,
            "attempt_denominator": SCORED_SEATS, "registered_seats": len(seats), "scored": len(scored),
            "domain_counts": dict(sorted(coverage.items())), "metrics": metrics, "checks": checks,
            "rule_uncovered_families": families, "useful_rule_uncovered_families": useful,
            "cross_layer_families": cross, "gaps": gaps, "cases": rows, "automatic_mutation_authorized": False, **strata}


def main():
    import argparse
    from pathlib import Path
    from cirrodata_skills.prospective_journal import seal

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--batch", required=True, help="batch JSON path relative to --evidence")
    parser.add_argument("--batch-sha256", required=True, help="SHA-256 of the batch JSON")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--results", help="score frozen paired results; also supply --results-sha256")
    mode.add_argument("--verify-label-lock", help="verify the joint seal; also supply --label-lock-sha256")
    mode.add_argument("--verify-source-lock", action="store_true", help="verify linked-fix nominations from the batch JSON")
    parser.add_argument("--run-gate", help="verify the separate run approval with --verify-label-lock and --run-gate-sha256")
    parser.add_argument("--run-gate-sha256")
    parser.add_argument("--results-sha256")
    parser.add_argument("--label-lock-sha256")
    parser.add_argument("--output", type=Path, required=True, help="new report path; blocked reports include gaps here")
    args = parser.parse_args()
    if args.results and (not args.results_sha256 or args.label_lock_sha256):
        parser.error("--results requires --results-sha256")
    if args.verify_label_lock and (not args.label_lock_sha256 or args.results_sha256):
        parser.error("--verify-label-lock requires --label-lock-sha256")
    if bool(args.run_gate) != bool(args.run_gate_sha256) or (args.run_gate and not args.verify_label_lock):
        parser.error("--run-gate and --run-gate-sha256 require --verify-label-lock")
    try:
        evidence, batch = Evidence(args.evidence), {"path": args.batch, "sha256": args.batch_sha256}
        if args.verify_source_lock:
            report = verify_source_lock(evidence, batch)
            code = 0 if report["status"] == "nominated" else 2
        elif args.verify_label_lock:
            run = {"path": args.run_gate, "sha256": args.run_gate_sha256} if args.run_gate else None
            report = verify_lock(evidence, batch, {"path": args.verify_label_lock, "sha256": args.label_lock_sha256}, run)
            code = 0
        else:
            report = evaluate(evidence, batch, {"path": args.results, "sha256": args.results_sha256})
            code = {"passed": 0, "failed": 1, "blocked": 2}[report["status"]]
    except ERRORS as exc:
        kind = "preflight" if args.verify_label_lock else "quality"
        report_format = ("cirrodata.linked-fix-source-check/v1" if args.verify_source_lock
                         else f"cirrodata.prospective-{kind}/v1")
        report = {"format": report_format, "profile": PROFILE, "status": "blocked",
                  "attempt_denominator": SCORED_SEATS, "gaps": [str(exc)]}
        code = 2
    seal(args.output, report)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
