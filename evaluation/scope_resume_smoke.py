"""Public read-only control-plane exercise using an independent, disposable Git fixture."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path


def exercise(root, work, installed=False):
    root = root.resolve()
    work = work.resolve()
    work.mkdir(parents=True, exist_ok=True)

    ws = work / "ws"
    run_id = "ordinary"
    run = ws / "runs" / run_id
    src = work / "repo"
    src.mkdir()
    inp = ws / "inputs" / run_id
    inp.mkdir(parents=True)
    prod = "be/src/review.cpp"
    suite = "regression-test/suites/demo/value.groovy"
    gold = "regression-test/data/demo/value.out"
    env = {
        key: value
        for key, value in os.environ.items()
        if key
        not in {
            "PYTHONPATH",
            "RUN_MANIFEST",
            "RUN_ID",
            "CIRRODATA_WORKSPACE",
            "CIRRODATA_SKILLS_ROOT",
            "SCOPE_REVIEW",
        }
    }
    if not installed:
        env.update(PYTHONPATH=str(root), CIRRODATA_SKILLS_ROOT=str(root))
    cli = [sys.executable, *(["-I"] if installed else []), "-m", "cirrodata_skills.cli"]

    def cmd(label, argv, code=0):
        cp = subprocess.run(
            list(map(str, argv)), cwd=work, env=env, text=True, capture_output=True
        )
        (work / (label + ".json")).write_text(
            json.dumps(
                {
                    "argv": list(map(str, argv)),
                    "exit": cp.returncode,
                    "stdout": cp.stdout,
                    "stderr": cp.stderr,
                },
                indent=2,
            )
        )
        if cp.returncode != code:
            raise RuntimeError(
                (label, cp.returncode, cp.stdout[-2100:], cp.stderr[-1100:])
            )
        return cp.stdout

    def write(p, text):
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(text)

    def file(name, value):
        (run / name).write_text(json.dumps(value))

    for p, s in [
        (prod, "int decimal_shift(int n) { return n; }\n"),
        (suite, 'suite("value") {\n qt_basic "select 1"\n}\n'),
        (gold, "-- !basic --\n1\n\n"),
    ]:
        write(src / p, s)
    cmd("git-init", ["git", "-C", src, "init", "-q"])
    cmd("git-add", ["git", "-C", src, "add", "."])
    cmd(
        "git-commit",
        [
            "git",
            "-C",
            src,
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@localhost",
            "commit",
            "-qm",
            "synthetic",
        ],
    )
    base = cmd("base", ["git", "-C", src, "rev-parse", "HEAD"]).strip()
    query = "Wrong result for decimal_shift on a negative decimal column"
    for n, text in [
        ("issue.md", query),
        ("sql.txt", "SELECT decimal_shift(-2)"),
        ("actual.txt", "-2"),
        ("expected.txt", "-1"),
    ]:
        write(inp / n, text)
    issue_file = inp / "issue.yaml"
    issue_file.write_text(
        json.dumps(
            {
                "schema_version": "cirrodata.localization-input/v1",
                "source_policy": {
                    "labels_available": False,
                    "historical_patch_available": False,
                },
                "issue_ref": "apache/doris#42",
                "description": query,
                "task_type": "wrong_result_bugfix",
                "reproduction": {
                    "sql": "SELECT decimal_shift(-2)",
                    "actual": "-2",
                    "expected": "-1",
                },
            }
        )
    )
    common = ["--workspace", ws, "--run-id", run_id]
    cmd(
        "bootstrap",
        cli
        + [
            "bootstrap",
            *common,
            "--repo",
            src,
            "--base-ref",
            base,
            "--query",
            query,
            "--evidence",
            issue_file,
        ],
    )
    cmd(
        "index",
        [
            sys.executable,
            root / "scripts/build_repo_index.py",
            "--repo-dir",
            src,
            "--output-dir",
            work / "index",
        ],
    )
    (run / "first.json").write_text(
        cmd(
            "first",
            cli + ["replay", "investigate-v2", *common, "--index-dir", work / "index"],
        )
    )
    make = lambda goal: (
        cli
        + [
            "make",
            "--workspace",
            ws,
            goal,
            "RUN_ID=" + run_id,
            "CIRRODATA_REPO=" + str(src),
            "BASE_REF=" + base,
            "TARGET_BRANCH=master",
            "INDEX_DIR=" + str(work / "index"),
            "QUERY=" + query,
            "ISSUE_EVIDENCE=" + str(inp / "issue.md"),
            "REPRO_SQL=" + str(inp / "sql.txt"),
            "ACTUAL_RESULT=" + str(inp / "actual.txt"),
            "EXPECTED_RESULT=" + str(inp / "expected.txt"),
        ]
    )
    cmd("native-failure", make("cirrodata-patch-ready-flow"), 2)
    failure = run / "patch-planning-failure.json"
    failure_sha = hashlib.sha256(failure.read_bytes()).hexdigest()
    assert json.loads(failure.read_bytes())["code"] in {
        "BRANCH_MAPPING_PENDING",
        "BRANCH_SEMANTICS_UNMATCHED",
    }
    assert not (run / "patch-apply/patch-edit-manifest.json").exists()
    cite = {
        "line_start": 1,
        "line_end": 1,
        "rationale": "The numeric expression returns the supplied input instead of propagating the expected adjusted value.",
    }
    file(
        "selection.json",
        {
            "proposer": "Synthetic operator",
            "counterevidence": "An unchanged positive control would distinguish the sign-sensitive case from a general conversion failure.",
            "source_reviews": [{"path": prod, **cite}],
            "test_reviews": [
                {
                    "path": suite,
                    **cite,
                    "expected_behavior": "The negative value returns the independently declared adjusted integer.",
                    "coverage_decision": "authoring_required",
                    "planned_assertions": [
                        {
                            "tag": "shift",
                            "sql": "select decimal_shift(-2)",
                            "expected_rows": [["-1"]],
                        }
                    ],
                }
            ],
        },
    )
    args = ["--selection", "selection.json", "--investigation", "first.json"]
    intake = json.loads(
        cmd("intake", cli + ["replay", "scope-intake", *common, *args])
    )["token"]
    token = json.loads(
        cmd(
            "prepare",
            cli + ["replay", "scope-prepare", *common, *args, "--intake-token", intake],
        )
    )["token"]
    assert intake != token
    assert (
        json.loads(
            cmd(
                "prepare-retry",
                cli
                + ["replay", "scope-prepare", *common, *args, "--intake-token", intake],
            )
        )["token"]
        == token
    )
    cmd(
        "intake-is-not-approval",
        cli + ["replay", "scope-check", *common, "--approval-token", intake],
        2,
    )
    original = (inp / "actual.txt").read_bytes()
    (inp / "actual.txt").write_bytes(original + b"changed")
    cmd(
        "drift-before-check",
        cli + ["replay", "scope-check", *common, "--approval-token", token],
        2,
    )
    (inp / "actual.txt").write_bytes(original)
    cmd("check", cli + ["replay", "scope-check", *common, "--approval-token", token])
    assert not (run / "patch-apply/patch-edit-manifest.json").exists()
    approve = cli + [
        "replay",
        "scope-approve",
        *common,
        "--approval-token",
        token,
        "--reviewer",
        "Synthetic reviewer",
        "--resolution",
        "resolution.json",
    ]
    resolution = {
        "reviewer": "Synthetic reviewer",
        "approval_token": token,
        "unresolved": ["alternative still open"],
        "reviewed_source_paths": [prod],
        "reviewed_test_paths": [suite],
        "files_truncated": json.loads((run / "first.json").read_bytes())["budget"][
            "files_truncated"
        ],
        "reason": "The exact numeric body and control distinguish this site from a general cast failure.",
    }
    file("resolution.json", resolution)
    cmd("unresolved-rejected", approve, 2)
    resolution["unresolved"] = []
    file("resolution.json", resolution)
    approval = json.loads(cmd("approve", approve))["approved_review"]
    cmd(
        "wrong-branch",
        make("cirrodata-reviewed-patch-ready")
        + ["SCOPE_REVIEW=" + approval, "TARGET_BRANCH=branch-4.1"],
        2,
    )
    assert not (run / "patch-apply/patch-edit-manifest.json").exists()
    resumed = make("cirrodata-reviewed-patch-ready") + ["SCOPE_REVIEW=" + approval]
    assert json.loads(failure.read_bytes())["task_type"] == "wrong_result_bugfix"
    cmd("changed-classification", resumed + ["TASK_TYPE=performance_regression"], 2)
    cmd(
        "failed-after-planning",
        resumed + ["APPLY_PATCH_ARGS=--regression-golden-output none"],
        2,
    )
    assert list((run / "scope-review/attempts").glob("*/patch-plan.json"))
    assert not (run / "patch-apply/patch-edit-manifest.json").exists()
    cmd(
        "native-resume",
        make("cirrodata-reviewed-patch-ready") + ["SCOPE_REVIEW=" + approval],
    )
    assert (
        json.loads((run / "patch-plan.json").read_bytes())["task"]["task_type"]
        == "wrong_result_bugfix"
    )
    manifest_path = run / "patch-apply/patch-edit-manifest.json"
    publication = run / "scope-review/publication.json"
    parents = [
        Path(value)
        for key, value in json.loads(manifest_path.read_bytes())["inputs"].items()
        if key in ("patch_plan", "context_pack", "spec_change", "evidence")
    ]
    stable = {p: p.read_bytes() for p in [manifest_path, publication, *parents]}
    assert "Reused verified" in cmd("native-repeat", resumed)
    cmd("changed-budget", resumed + ["CONTEXT_MAX_FILES=1"], 2)
    cmd(
        "redirect-refused", resumed + ["CONTEXT_PACK_DIR=" + str(work / "elsewhere")], 2
    )
    assert not (work / "elsewhere").exists()
    simultaneous = [
        subprocess.Popen(
            list(map(str, resumed)),
            cwd=work,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        for _ in range(2)
    ]
    outcomes = []
    for index, child in enumerate(simultaneous):
        stdout, stderr = child.communicate(timeout=90)
        outcomes.append(child.returncode)
        (work / f"concurrent-{index}.json").write_text(
            json.dumps({"exit": child.returncode, "stdout": stdout, "stderr": stderr})
        )
        assert (child.returncode == 0 and "Reused verified" in stdout) or (
            child.returncode == 2 and "publication active or interrupted" in stderr
        )
    assert 0 in outcomes
    lock = run / "scope-review/publishing"
    lock.mkdir()
    try:
        cmd("concurrent-rejected", resumed, 2)
    finally:
        lock.rmdir()
    index_source = work / "index/summary.json"
    original_index = index_source.read_bytes()
    try:
        index_source.write_bytes(original_index + b"\n")
        cmd("index-drift", resumed, 2)
    finally:
        index_source.write_bytes(original_index)
    assert "Reused verified" in cmd("verified-again", resumed)
    assert all(p.read_bytes() == raw for p, raw in stable.items())
    saved_marker = publication.with_suffix(".withheld")
    publication.rename(saved_marker)
    try:
        cmd("unpublished-consumption-rejected", make("candidate-cycle-prepare"), 2)
    finally:
        saved_marker.rename(publication)
    assert "ready_for_human_or_agent_patch" in cmd(
        "consumed-after-repeat", make("candidate-cycle-prepare")
    )
    m = json.loads((run / "patch-apply/patch-edit-manifest.json").read_bytes())
    assert (
        m["mode"] == "patch_manifest"
        and m["allowed_files"] == [prod]
        and m["required_tests"] == [suite]
        and m["scope_proposal_token"] == token
    )
    assert hashlib.sha256(failure.read_bytes()).hexdigest() == failure_sha
    assert not cmd("unchanged", ["git", "-C", src, "status", "--porcelain"])
    from cirrodata_skills.qualification import QualificationError
    from cirrodata_skills.scope_proposal import check_consumed
    from scripts.patch_executor import PatchExecutorError

    manifest_path = run / "patch-apply/patch-edit-manifest.json"
    approval = run / "scope-review/approved.json"
    execution = run / "patch-execution/patch-execution-report.json"
    candidate = run / "candidate/candidate.patch"
    native = run / "run-manifest.json"
    modified = {
        prod: "int decimal_shift(int n) { return n < 0 ? n + 1 : n; }\n",
        suite: 'suite("value") {\n qt_shift "select decimal_shift(-2)"\n qt_basic "select 1"\n}\n',
        gold: "-- !shift --\n-1\n\n-- !basic --\n1\n\n",
    }

    @contextmanager
    def substituted(path, raw):
        saved = path.read_bytes()
        try:
            path.write_bytes(raw)
            yield
        finally:
            path.write_bytes(saved)

    with_original = {path: (src / path).read_bytes() for path in modified}
    try:
        for path, contents in modified.items():
            write(src / path, contents)
        write(
            candidate,
            cmd("candidate-diff", ["git", "-C", src, "diff", "--", *modified]),
        )
    finally:
        for path, raw in with_original.items():
            (src / path).write_bytes(raw)
    file(
        "candidate/patch-proposal-input.json",
        {
            "decision": "propose_patch",
            "root_cause": "The decimal helper returns the input without the required adjustment.",
            "evidence_refs": [prod, suite, "first.json"],
            "source_policy": {
                "historical_fix_used": False,
                "prior_run_candidate_used": False,
            },
            "semantic_change": {
                "before": "No adjustment",
                "after": "Adjust negative inputs",
                "invariants": ["Non-negative inputs keep their existing value."],
            },
            "semantic_items": [
                {
                    "id": "adjust",
                    "kind": "behavior",
                    "description": "Adjust negative inputs",
                }
            ],
            "modifications": [
                {
                    "path": path,
                    "intent": "Implement or verify the negative input behavior",
                    "semantic_refs": ["adjust"],
                }
                for path in modified
            ],
            "expected_tests": [suite],
            "test_coverage": [
                {
                    "semantic_ref": "adjust",
                    "tests": [suite],
                    "rationale": "The negative input produces the independently specified result.",
                }
            ],
        },
    )
    assert check_consumed(root, m, approval)
    assert "review_executor" in cmd(
        "candidate-finalize", make("candidate-cycle-finalize")
    )
    patch_option = "PATCH_INPUT=" + str(candidate)
    cmd("executor-preflight", make("patch-executor-preflight") + [patch_option])
    preflight = json.loads(execution.read_bytes())
    executor_token = preflight["approval"]["expected_token"]
    assert preflight["status"] == "ready"
    (work / "executor-preflight-report.json").write_bytes(execution.read_bytes())
    cmd(
        "executor-apply",
        make("patch-executor-apply")
        + [patch_option, "PATCH_EXECUTOR_APPROVAL_TOKEN=" + executor_token],
    )
    actual = json.loads(execution.read_bytes())
    assert actual["status"] == "applied"
    verified = check_consumed(root, m, approval, execution_report=execution)
    assert [row["tag"] for row in verified] == ["shift"]

    controls = {}

    def reject(label, expected):
        try:
            check_consumed(root, m, approval, execution_report=execution)
        except (QualificationError, PatchExecutorError) as exc:
            assert expected in str(exc), str(exc)
            controls[label] = str(exc)
        else:
            raise AssertionError(label + " was accepted")

    with substituted(candidate, candidate.read_bytes() + b"\n"):
        reject("four_artifact_replaced", "Executor input digests")
    parent = Path(m["inputs"]["evidence"])
    with substituted(parent, parent.read_bytes() + b"\n"):
        reject("native_parent_replaced", "sha256 mismatch")
    foreign_path = src / "unapproved.txt"
    foreign_path.write_text("a change outside the applied patch\n")
    try:
        reject("unauthorized_worktree_change", "authorized post-apply state")
    finally:
        foreign_path.unlink()
    foreign = json.loads(execution.read_bytes())
    foreign["artifact_metadata"]["run_id"] = "different-run"
    with substituted(execution, json.dumps(foreign).encode()):
        reject("foreign_execution_receipt", "same-run applied native Executor")
    wrong_checkpoint = json.loads(native.read_bytes())
    wrong_checkpoint["repo_checkpoints"][0]["repo"]["path"] = str(work / "foreign-tree")
    changed_native = json.dumps(wrong_checkpoint).encode()
    anchored = {
        **actual,
        "manifest": {
            **actual["manifest"],
            "current_sha256": hashlib.sha256(changed_native).hexdigest(),
        },
    }
    with (
        substituted(native, changed_native),
        substituted(execution, json.dumps(anchored).encode()),
    ):
        reject("foreign_checkpoint", "pre-apply checkpoint")
    assert check_consumed(root, m, approval, execution_report=execution) == verified
    (work / "post-apply-controls.json").write_text(
        json.dumps(
            {
                "status": "passed",
                "assertions": verified,
                "rejections": controls,
                "pre_state": actual["repository"]["state_sha256"],
                "post_state": actual["repository"]["post_state_sha256"],
            },
            indent=2,
        )
        + "\n"
    )

    return {
        "passed": True,
        "evidence": str(work),
        "native_failure": failure_sha,
        "allowed_files": m["allowed_files"],
        "required_tests": m["required_tests"],
        "real_business_runs": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        required=True,
        help="Candidate checkout or installed control-plane root",
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="New, empty fixture directory"
    )
    parser.add_argument(
        "--installed",
        action="store_true",
        help="Use this Python's isolated installed CLI",
    )
    args = parser.parse_args()
    if args.output.exists():
        parser.error("--output must be a new directory")
    sys.path.insert(0, str(args.root.resolve()))
    print(json.dumps(exercise(args.root, args.output, args.installed)))
