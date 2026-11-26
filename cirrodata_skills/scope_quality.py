"""Evidence consumption for the four approved 0.19.0 gates (release checkout only)."""

from pathlib import Path
from datetime import datetime
import re

import yaml

from . import scope_proposal as scope
from .release_binding import candidate_binding, git
from .repair_cycle_bootstrap import sha256_file
from .qualification import document
from .localization_review import inside

PROFILE = "0.19.0-reviewed-scope/v1"
# Historical input identities belong to the release evaluator, never the retriever.
SQL41 = "5dbec55b399c2c4323f565bb2c6745cacb574416"
STORAGE = "0c29961f45ee976ef61c6a5dfe7b38b40a6ec131"
SEATS = {
    "68714": (
        SQL41,
        "4b50c732e5d0a262c24165a813bf8245224c58a84db2be5248afefb723888cba",
    ),
    "68749": (
        SQL41,
        "8eeed5d471605e78793459ca962aa654f3df6f781d9cee4397f6c84e26038f9f",
    ),
    "68715": (
        STORAGE,
        "bf0ecf0f76f1039906bde5fd4904b60b80f78b33be2882e6a03ad67fd426b453",
    ),
    "68716": (
        SQL41,
        "c18d0b231a137b5d58fe50b660ca221be82553d34bb901c493c0d92f28241bda",
    ),
}
PROPOSALS = {"68714", "68749", "68715"}
RUNS = {"68716", "68715"}
OLD_SCORE = "85409a0ec76c9898c78d2d39d0951ff647bdce3f8c3264ed72587ff45c16ebeb"
OLD_ARM = "7b5af7254b24cdd7c411719a5af61d0535dcf75fe1b3d705c86d9f572ee43e07"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def check_launch(reader, ref, commit, wheel, report, contract_sha):
    record = reader.read(ref)
    argv = record["argv"]
    require_cmd = [
        "-I",
        "-m",
        "cirrodata_skills.cli",
        "replay",
        "investigate-v2",
        "--workspace",
    ]
    check(
        len(argv) == 12
        and argv[1:7] == require_cmd
        and argv[8:11] == ["--run-id", report["run_id"], "--index-dir"]
        and record["run_id"] == report["run_id"]
        and record["candidate_commit"] == commit
        and record["wheel_sha256"] == wheel
        and record["exit"] == 0
        and record["contract_sha256"] == contract_sha
        and report["input_sha256"] == contract_sha,
        "candidate first-run command or evidence binding differs",
    )
    start, end = [datetime.fromisoformat(record[k]) for k in ("started", "finished")]
    check(
        start.utcoffset() is not None and end.utcoffset() is not None and start <= end,
        "invalid run interval",
    )
    directory = Path(ref["path"]).parent
    stdout = reader.read(
        {"path": str(directory / "stdout.json"), "sha256": record["stdout_sha256"]}
    )
    reader.read(
        {"path": str(directory / "stderr.log"), "sha256": record["stderr_sha256"]},
        raw=True,
    )
    check(stdout == report, "report differs from actual candidate stdout")
    return end


def nine(reader, refs, commit, wheel):
    from evaluation.investigation_arms import load_arm
    from evaluation.investigation_scoring import score_separated

    check(
        refs["old_score"]["sha256"] == OLD_SCORE
        and refs["old_arm"]["sha256"] == OLD_ARM,
        "original nine require the frozen historical score and attempts",
    )
    history = reader.read(refs["old_score"])
    past = reader.read(refs["old_arm"])["cases"]
    cases, labels, prior = {}, {}, {}
    for row in history["cases"]:
        if (
            row["cohort"] != "original"
            or row["assistance"] != "autonomous"
            or not row["candidate"]
        ):
            continue
        cid = row["case_id"]
        attempt = past[cid]
        prior[cid] = reader.read(attempt["report"])
        cases[cid] = {
            "baseline_commit": prior[cid]["baseline_commit"],
            "input_sha256": attempt["input"]["sha256"],
        }
        labels[cid] = row["candidate"]
    check(len(cases) == 9, "original nine inventory differs")
    name, attempts = load_arm(
        reader, refs["candidate_arm"], cases, include_test_evidence=True
    )
    check(name == "candidate", "expected first-round candidate arm")
    entries = reader.read(refs["candidate_arm"])["cases"]
    check(set(refs["launches"]) == set(cases), "nine actual launch receipts required")
    hits = {}
    for cid, arm in attempts.items():
        check(
            arm["control_commit"] == commit and arm["outcome"] == "report_produced",
            "fresh accurate arm required: " + cid,
        )
        entry = entries[cid]
        check_launch(
            reader,
            refs["launches"][cid],
            commit,
            wheel,
            reader.read(entry["report"]),
            entry["contract"]["sha256"],
        )
        old_contract = reader.read(past[cid]["contract"])
        check(
            arm["query"] == old_contract["query"]
            and all(v == prior[cid]["budget"][k] for k, v in arm["budget"].items()),
            "first-round query or budget changed",
        )
        repo = Path(refs["repositories"][cases[cid]["baseline_commit"]])
        observed = arm["context"] + arm["test_evidence"]
        blobs = {
            x["path"]: git(repo, "rev-parse", arm["baseline_commit"] + ":" + x["path"])
            .decode()
            .strip()
            for x in observed
        }
        check(
            all(blobs[x["path"]] == x["blob_id"] for x in observed),
            "candidate context blob drift",
        )
        groups = [
            {
                "required_files": a["necessary_source_paths"],
                "required_companions": a["necessary_test_paths"],
            }
            for a in labels[cid]["alternatives"]
        ]
        hits[cid] = score_separated(
            {
                "source_blobs": blobs,
                "unrelated_paths": [],
                "responsibility_groups": groups,
            },
            arm,
            5,
        )["complete_responsibility_hit"]
        check(
            hits[cid] or not labels[cid]["complete_responsibility_hit"],
            "lost historical hit: " + cid,
        )
    return hits


def runtime(root, run, contract, report_path, expected_manifest, reader, row):
    from scripts.patch_verifier import build_report
    from scripts.validate_artifact_contract import validate_path

    check(
        validate_path(report_path, root / "schemas")["status"] == "pass",
        "invalid strict verifier report",
    )
    result = document(report_path)
    check(
        result["artifact_metadata"]["run_id"] == run.name
        and result["status"] == "issue_verified",
        "strict verification incomplete",
    )
    inputs = {
        k: inside(run, Path(result["inputs"][k]))
        for k in (
            "manifest",
            "execution_report",
            "test_runtime_report",
            "test_execution_report",
        )
    }
    check(
        inputs["manifest"] == expected_manifest,
        "runtime must consume same run Manifest",
    )
    parents = {
        p["path"]: p["sha256"]
        for p in result["artifact_metadata"]["parent_artifacts"]
        if p.get("exists")
    }
    check(
        all(parents.get(str(p)) == sha256_file(p) for p in inputs.values()),
        "strict verifier parents changed",
    )
    manifest, execution, env, tests = (document(p) for p in inputs.values())
    base = contract["repository"]["base_sha"]
    phases = tests["issue_reproduction"]
    before, after = phases["before"], phases["after"]
    check(
        before["command"] == after["command"]
        and before["test_path"] == after["test_path"]
        and before["base_ref"] == after["base_ref"] == base
        and before["log_path"] != after["log_path"]
        and before["candidate_patch_sha256"]
        == after["candidate_patch_sha256"]
        == execution["patch"]["sha256"],
        "before/after test or patch binding differs",
    )
    deployment = reader.read(row["deployment"])
    check(
        deployment["candidate_binding"] == row["candidate_binding"]
        and deployment["wheel_sha256"] == row["wheel_sha256"]
        and deployment["run_id"] == run.name
        and deployment["base_commit"] == base,
        "deployment receipt belongs to another candidate or run",
    )
    phases_deployed = []
    for phase in (before, after):
        log = Path(phase["log_path"])
        check(
            log.is_file()
            and not log.is_symlink()
            and log.stat().st_size > 0
            and sha256_file(log) == phase["log_sha256"],
            "original runtime log missing or changed",
        )
        summary = re.findall(
            rb"Test (\d+) suites, failed (\d+) suites, fatal (\d+) scripts, skipped (\d+) scripts",
            log.read_bytes(),
        )
        expected = b"1" if phase is before else b"0"
        check(
            summary == [(b"1", expected, b"0", b"0")],
            "expected exactly one suite and the recorded assertion outcome",
        )
        materials = deployment[phase["phase"]]
        check(
            materials["log_sha256"] == phase["log_sha256"]
            and materials["test_path"] == phase["test_path"],
            "deployment and verifier observations disagree",
        )
        fingerprints = {}
        for key in (
            "suite",
            "golden",
            "runner",
            "configuration",
            "deployed_fe",
            "deployed_be",
        ):
            ref = materials[key]
            asset = Path(ref["path"])
            check(
                asset.is_file()
                and not asset.is_symlink()
                and sha256_file(asset) == ref["sha256"],
                "missing or changed deployment artifact: " + key,
            )
            fingerprints[key] = ref["sha256"]
        phases_deployed.append(fingerprints)
    pre, post = phases_deployed
    changed = {k for k in pre if pre[k] != post[k]}
    expected_change = "deployed_fe" if row["issue"] == "68716" else "deployed_be"
    check(
        changed == {expected_change},
        "same test, oracle, runner and configuration with only target binary changed required",
    )
    repo = Path(contract["repository"]["path"])
    replay = build_report(
        repo=repo,
        manifest=manifest,
        execution=execution,
        runtime_report=env,
        test_report=tests,
    )
    check(
        replay["status"] == "issue_verified"
        and all(replay[k] == result[k] for k in replay if k != "inputs"),
        "strict verifier cold replay differs",
    )


def verify_quality(root, plan_path):
    try:
        from evaluation.investigation_arms import BoundReader

        plan = yaml.safe_load(plan_path.read_bytes())
        check(
            plan.get("product_version") == "0.19.0"
            and plan.get("scope_quality_policy") == PROFILE
            and not {
                "release_quality_exception",
                "release_quality_exception_decision",
                "investigation_quality",
                "patch_quality_policy",
            }.intersection(plan),
            "0.19.0 needs its own reviewed-scope policy",
        )
        reader = BoundReader(plan_path.parent, strict_json=True)
        proof = reader.read(plan["scope_quality"])
        binding = candidate_binding(root, root / "release/team-trial-plan.yaml")
        check(
            proof["profile"] == PROFILE
            and proof["candidate_binding"] == plan["candidate_binding"] == binding
            and proof["wheel_sha256"] == plan["trial_wheel_sha256"],
            "quality proof candidate or wheel mismatch",
        )
        check(
            set(proof["seats"]) == set(SEATS),
            "three proposals and two runs with the agreed overlap required",
        )
        seen = set()
        for number, ref in proof["seats"].items():
            row = reader.read(ref)
            check(
                row["candidate_binding"] == binding
                and row["wheel_sha256"] == proof["wheel_sha256"]
                and row["issue"] == number
                and row["operator"].strip()
                and row["reviewer"].strip()
                and row["operator"].strip().casefold()
                != row["reviewer"].strip().casefold(),
                "independent per-seat receipt required",
            )
            workspace = Path(row["workspace"])
            run, contract = scope.scope_contract(workspace, row["run_id"], True)
            base, input_hash = SEATS[number]
            check(
                run not in seen
                and contract["repository"]["base_sha"] == base
                and [x["sha256"] for x in contract["evidence"]] == [input_hash],
                "frozen seat identity mismatch",
            )
            seen.add(run)
            manifest_path = inside(run, run / "patch-apply/patch-edit-manifest.json")
            check(
                sha256_file(manifest_path) == row["manifest_sha256"],
                "seat manifest drift",
            )
            report = reader.read(row["first_report"])
            launch_end = check_launch(
                reader,
                row["launch"],
                binding["candidate_commit"],
                proof["wheel_sha256"],
                report,
                sha256_file(run / "repair-cycle-input.json"),
            )
            check(
                report["run_id"] == run.name and report["baseline_commit"] == base,
                "seat launch differs from contract",
            )
            if number in PROPOSALS:
                manifest = document(manifest_path)
                path = inside(run, run / "scope-review/approved.json")
                receipt = document(path)
                check(
                    sha256_file(path) == row["approval_sha256"]
                    and receipt["reviewer"] == row["reviewer"],
                    "seat approval binding differs",
                )
                scope.check_consumed(root, manifest, path, post_execution=True)
                proposal = document(run / "scope-review/proposal.json")
                check(
                    report == document(Path(proposal["investigation"]))
                    and datetime.fromisoformat(receipt["approved_at"]) >= launch_end,
                    "scope review predates this launch",
                )
                check(
                    proposal["selection"]["proposer"] == row["operator"],
                    "proposal operator differs",
                )
                if number == "68714":
                    sides = {
                        x["path"].split("/")[0]
                        for x in proposal["bindings"]["source_reviews"]
                        + proposal["bindings"]["context_reviews"]
                    }
                    check(
                        {"fe", "be"} <= sides,
                        "cross-layer proposal requires both implementation citations",
                    )
            if number in RUNS:
                path = inside(
                    run, run / "patch-verification/patch-verification-report.json"
                )
                check(
                    sha256_file(path) == row["strict_report_sha256"],
                    "strict report digest differs",
                )
                check(
                    datetime.fromisoformat(
                        document(path)["artifact_metadata"]["generated_at"]
                    )
                    >= launch_end,
                    "historical strict verification predates current launch",
                )
                runtime(root, run, contract, path, manifest_path, reader, row)
        hits = nine(
            reader,
            proof["nine_case_regression"],
            binding["candidate_commit"],
            proof["wheel_sha256"],
        )
        jobs = reader.read(proof["ci_jobs"])
        records = jobs["jobs"]
        check(
            jobs["head_sha"] == binding["candidate_commit"]
            and len(records) == 6
            and {j["name"] for j in records}
            == {"test (" + v + ")" for v in ("3.10", "3.11", "3.12", "3.13", "3.14")}
            | {"release-package"}
            and all(
                j["head_sha"] == jobs["head_sha"] and j["conclusion"] == "success"
                for j in records
            ),
            "six successful exact-candidate CI jobs required",
        )
        reader.verify()
        return {
            "profile": PROFILE,
            "status": "passed",
            "errors": [],
            "first_round": hits,
            "reviewed_proposals": 3,
            "strict_runs": 2,
        }
    except (
        KeyError,
        ImportError,
        IndexError,
        AttributeError,
        TypeError,
        ValueError,
        OSError,
        RuntimeError,
        yaml.YAMLError,
    ) as exc:
        return {
            "profile": PROFILE,
            "status": "blocked",
            "errors": ["0.19.0 scope evidence: " + str(exc)],
        }
