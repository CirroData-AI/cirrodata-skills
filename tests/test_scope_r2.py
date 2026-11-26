from pathlib import Path
import difflib
import json
import tempfile
import unittest

from cirrodata_skills import (
    scope_ddl,
    scope_parity,
    scope_runtime_evidence as runtime,
    scope_proposal as scope,
)
from cirrodata_skills.reviewed_assertions import check_reviewed_assertions
from cirrodata_skills.localization_review import narrow_manifest
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.qualification import QualificationError
from tests import test_localization_investigation as investigation

ROOT = Path(__file__).resolve().parents[1]


class EvidenceTest(unittest.TestCase):
    def test_ddl_scope_without_golden(self):
        with tempfile.TemporaryDirectory() as td:
            suite = "regression-test/suites/demo/types.groovy"
            prod = "be/src/decimal.cpp"
            old = 'suite("types") {\n sql "DROP TABLE IF EXISTS t"\n}\n'
            ws, repo = investigation.LocalizationInvestigationTest().fixture(
                Path(td),
                "decimal_shift rejects a column",
                {suite: old, prod: "int decimal_shift(int n) { return n; }\n"},
            )
            run = ws / "runs/test-run"
            orig = {
                "mode": "investigation_only",
                "blocked_reasons": [scope.NO_SOURCE],
                "artifact_metadata": {"run_id": run.name, "lineage_status": "bound"},
                "allowed_files": [],
                "allowed_test_files": [suite],
                "required_tests": [suite],
                "review_context_files": [],
                "forbidden_files": [],
                "path_selection_policy": {
                    "max_allowed_files": 4,
                    "max_allowed_test_files": 4,
                },
                "patch_permission": {"status": "patch_allowed"},
                "evidence_state": {"status": "reproduced"},
                "regression_test_policy": {
                    "action": "modify_existing",
                    "test_files": [suite],
                    "expected_output_files": [],
                },
            }
            parents = {
                "patch_plan": {"patch_permission": orig["patch_permission"]},
                "evidence": {"reproduction": orig["evidence_state"]},
                "spec_change": {},
                "context_pack": {},
            }
            orig["inputs"] = {}
            for k, val in parents.items():
                p = run / (k + ".json")
                p.write_text(json.dumps(val))
                orig["inputs"][k] = str(p)
            from tests.test_new_scope import native_metadata

            native_metadata(run, repo, orig)
            (run / "patch-apply").mkdir()
            (run / "patch-apply/patch-edit-manifest.json").write_text(json.dumps(orig))
            report = run / "first.json"
            report.write_text(json.dumps(investigate_run(ws, run.name)))
            reason = "The proposed production responsibility is bound to this exact numeric implementation."
            cite = {"line_start": 1, "line_end": 1, "rationale": reason}
            error = "Distribution is unsupported for custom_key of type BLOB"
            ddl = {
                "ddl_template": "CREATE TABLE t (custom_key {type}) DISTRIBUTED BY HASH(custom_key)",
                "accepted_type": "INT",
                "rejected_type": "BLOB",
                "expected_error": error,
                "cause_terms": ["custom_key", "BLOB"],
            }
            sel = {
                "proposer": "Synthetic operator",
                "counterevidence": "Check rejection of a specific type and acceptance of an ordinary key.",
                "source_reviews": [{"path": prod, **cite}],
                "test_reviews": [
                    {
                        "path": suite,
                        **cite,
                        "coverage_decision": "authoring_required",
                        "expected_behavior": reason,
                        "planned_exception": ddl,
                    }
                ],
            }
            selection = run / "selection.json"
            selection.write_text(json.dumps(sel))
            token = scope.prepare(ROOT, ws, run.name, report, selection)["token"]
            receipt = scope.approve(ROOT, ws, run.name, token, "Synthetic reviewer")
            m = narrow_manifest(ROOT, orig, receipt, repo)
            self.assertEqual([suite], m["allowed_test_files"])
            self.assertEqual("none", m["regression_test_policy"]["golden_output"])
            from scripts.artifact_metadata import parent_artifacts

            m["artifact_metadata"] = {
                **m["artifact_metadata"],
                "parent_artifacts": parent_artifacts(
                    [*orig["inputs"].values(), str(receipt)]
                ),
            }
            pair = m["reviewed_exceptions"][0]
            code = f'test {{ sql "{pair["rejected_sql"]}"\nexception "{error}" }}\nsql "{pair["accepted_sql"]}"'
            for name, added, good in [
                ("valid", code, True),
                ("generic", code.replace(error, "error"), False),
                ("dynamic", "if (ready) { " + code + " }", False),
                ("no_positive", code.split("}\nsql")[0] + "}", False),
                (
                    "wrong_type",
                    code.replace("custom_key INT", "custom_key BLOB"),
                    False,
                ),
            ]:
                with self.subTest(name=name):
                    new = old[: old.rindex("}")] + added + "\n}\n"
                    patch = run / "change.patch"
                    patch.write_text(
                        "".join(
                            difflib.unified_diff(
                                old.splitlines(True),
                                new.splitlines(True),
                                fromfile="a/" + suite,
                                tofile="b/" + suite,
                            )
                        )
                    )
                    if good:
                        self.assertEqual(
                            "passed",
                            check_reviewed_assertions(ROOT, m, patch, repo)["status"],
                        )
                    else:
                        with self.assertRaises(QualificationError):
                            check_reviewed_assertions(ROOT, m, patch, repo)
            bad = {
                **sel["test_reviews"][0],
                "planned_exception": {
                    **ddl,
                    "cause_terms": ["error", "type"],
                    "expected_error": "some generic type error",
                },
            }
            with self.assertRaises(QualificationError):
                scope_ddl.plan(bad, old)

    def test_only_native_run_and_matching_attempt(self):
        commit = "a" * 40
        run = {
            "id": 120,
            "run_attempt": 2,
            "path": ".github/workflows/ci.yml",
            "head_sha": commit,
            "conclusion": "success",
            "repository": {"full_name": "CirroData-AI/cirrodata-skills"},
            "status": "completed",
        }
        jobs = {
            "total_count": 6,
            "jobs": [
                {
                    "id": i,
                    "name": n,
                    "run_id": 120,
                    "run_attempt": 2,
                    "head_sha": commit,
                    "status": "completed",
                    "conclusion": "success",
                }
                for i, n in enumerate(
                    ["release-package"]
                    + ["test (3." + str(v) + ")" for v in range(10, 15)]
                )
            ],
        }
        runtime.ci_run(run, jobs, commit)
        for key, v in [
            ("run_id", 121),
            ("run_attempt", 1),
            ("head_sha", "b" * 40),
            ("name", "other"),
            ("conclusion", "failure"),
        ]:
            with self.assertRaises(ValueError):
                runtime.ci_run(
                    run,
                    {**jobs, "jobs": [{**jobs["jobs"][0], key: v}] + jobs["jobs"][1:]},
                    commit,
                )

    def test_parity_requires_both_production_bodies_same_input_and_oracle(self):
        fe = "fe/core/src/main/java/demo/Example.java"
        be = "be/src/cast.cpp"
        with tempfile.TemporaryDirectory() as td:
            _, repo = investigation.LocalizationInvestigationTest().fixture(
                Path(td),
                "decimal_shift returns wrong result",
                {
                    fe: "int truth(int n) { return n != 0; }\n",
                    be: "bool convert(int n) { return n != 0; }\n",
                },
            )
            cite = [{"path": path, "line_start": 1, "line_end": 1} for path in (fe, be)]
            v = {
                "fe": {"path": fe, "symbol": "truth"},
                "be": {"path": be, "symbol": "convert"},
                "table": "t",
                "column": "v",
                "operand": "CAST('0.01' AS DOUBLE)",
                "expression": "CAST({operand} AS BOOLEAN)",
                "suite": "t.groovy",
                "literal_tag": "a",
                "column_tag": "b",
                "faulty_rows": [["0"]],
                "setup_sql": "INSERT INTO t (v) VALUES (CAST('0.01' AS DOUBLE))",
            }
            tests = [
                {
                    "path": "t.groovy",
                    "planned_assertions": [
                        {
                            "tag": "a",
                            "sql": "SELECT CAST(CAST('0.01' AS DOUBLE) AS BOOLEAN)",
                            "expected_rows": [["1"]],
                        },
                        {
                            "tag": "b",
                            "sql": "SELECT CAST(v AS BOOLEAN) FROM t",
                            "expected_rows": [["1"]],
                        },
                    ],
                }
            ]
            self.assertEqual(v, scope_parity.bind(repo, "HEAD", v, cite, tests))
            for bad in (
                {"be": {"path": "be/test/cast.cpp", "symbol": "convert"}},
                {"be": {"path": "be/docs/cast.md", "symbol": "convert"}},
                {"column": "noise"},
                {"faulty_rows": [["1"]]},
                {"fe": {"path": fe, "symbol": "missing"}},
            ):
                with self.assertRaises(QualificationError):
                    scope_parity.bind(repo, "HEAD", {**v, **bad}, cite, tests)
            code = 'sql "' + v["setup_sql"] + '"\nqt_a "a"\nqt_b "b"'
            scope_parity.check_setup(code, v)
            with self.assertRaises(QualificationError):
                scope_parity.check_setup("// " + code, v)

    def test_proc_identity_must_match_open_inode_and_digest(self):
        rec = {
            "backend": "proc",
            "role": "fe",
            "pid": 42,
            "run_id": "a",
            "phase": "after",
            "point": "end",
            "ps": "Thu Nov 26 12:00:00 2026 java org.apache.doris.DorisFE",
            "artifact": "/lib/doris-fe.jar",
            "dev": 3,
            "inode": 5,
            "sha256": "a" * 64,
            "captured": "2026-11-26T15:00:00+00:00",
            "host": "fixture",
            "fds": [{"name": "/lib/doris-fe.jar", "ino": 5, "dev": 3}],
            "maps": "",
        }
        runtime.verify_process(rec, "fe", "a", "after", "end", "a" * 64)
        for k, v in [
            ("inode", 6),
            ("sha256", "b" * 64),
            ("ps", "sleep 5"),
            ("phase", "before"),
            ("fds", []),
        ]:
            with self.assertRaises(ValueError):
                runtime.verify_process(
                    {**rec, k: v}, "fe", "a", "after", "end", "a" * 64
                )

    def test_native_assertion_identifies_target_and_failure(self):
        def log(phase, query="SELECT 2", reason="golden, line 1 mismatch."):
            outcome = (
                "Check tag 'value' failed:\n" + reason + "\n"
                if phase == "before"
                else ""
            )
            result = "failed" if phase == "before" else "succeed"
            return (
                f"2026-11-26 10:00:00 (ScriptContext.groovy:10) - Run sample in /work/sample.groovy\n"
                f"2026-11-26 10:00:01 (Suite.groovy:20) - Execute tag: value, sql: {query}\n"
                f"2026-11-26 10:00:02 {outcome}Run sample in /work/sample.groovy {result}\n"
            )

        for phase in ("before", "after"):
            runtime.native_assertion(
                log(phase), phase, "value", "SELECT 2", "sample.groovy"
            )
        for bad in (
            log("before", reason="could not connect"),
            log("before", query="SELECT 9"),
            log("before").replace("Check tag 'value'", "Check tag 'other'"),
            log("before").replace("Execute tag: value", "Execute tag: setup"),
        ):
            with self.assertRaises(ValueError):
                runtime.native_assertion(
                    bad, "before", "value", "SELECT 2", "sample.groovy"
                )

    def test_same_target_native_profile_pair(self):
        from types import SimpleNamespace

        query = "SELECT a FROM t WHERE a=0"
        ids = ["1" * 16 + "-" + "2" * 16, "3" * 16 + "-" + "4" * 16]
        rows = {"run_id": "sample", "phase": "before", "audit": "audit"}
        data = {"rows": rows}
        log = "2026-11-26 10:00:00 (ScriptContext.groovy:10) - Run sample in /w/sample.groovy\n"
        audit = ""
        for i, mode in enumerate(("off", "on")):
            rows[mode] = {"tag": mode, "query_id": ids[i], "profile": mode}
            log += f"2026-11-26 10:00:01 (Suite.groovy:6) - Execute sql: SET enable_inverted_index_query={i}\n"
            log += f"2026-11-26 10:00:02 (Suite.groovy:6) - Execute tag: {mode}, sql: {query}\n"
            audit += f"event|QueryId={ids[i]}|Stmt={query}|Db=test|Client=local\n"
            data[mode] = (
                f"- Profile ID: {ids[i]}\n- Profile Completion State: COMPLETE\n- Task State: OK\n"
                f"- Sql Statement: {query}\n- Default Db: test\n- Start Time: 2026-11-26 10:00:02\n"
                f"- RowsInvertedIndexFiltered: {i}\n- InvertedIndexQueryTime: {i}ns\n"
            ).encode()
        log += "2026-11-26 10:00:03 END\n"
        data["audit"] = audit.encode()

        def verify():
            runtime.profile_observations(
                SimpleNamespace(read=lambda ref, **kw: data[ref]),
                "rows",
                "sample",
                "before",
                log,
                {"on": query, "off": query},
                0,
                "sample.groovy",
                runtime.window(log, 0),
                "on",
            )

        verify()
        for key, old, new in [
            ("on", b"Filtered: 1", b"Filtered: 0"),
            ("audit", ids[0].encode(), ids[1].encode()),
            ("off", b"Time: 0ns", b"Time: 4ns"),
            ("on", b"a=0", b"a=9"),
        ]:
            original = data[key]
            data[key] = original.replace(old, new)
            with self.assertRaises(ValueError):
                verify()
            data[key] = original
