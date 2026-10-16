import argparse
import tempfile
import unittest
import json
from pathlib import Path
from unittest import mock

from cirrodata_skills import cli, replay_workflow
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.runtime_diagnostics import parse_node_table, topology_checks, suite_udf_dependencies, verified_topology_report
from cirrodata_skills.index_evaluation import evaluate
import yaml


class ReplayWorkflowTest(unittest.TestCase):
    def test_diagnosis_preserves_bound_planning_failure_and_remediation(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary).resolve()
            run = workspace / "runs/test"
            run.mkdir(parents=True)
            failure = {"schema_version": "cirrodata.planning-failure/v1", "status": "blocked",
                       "code": "PLANNING_FAILED", "message": "No applicable branch mapping",
                       "action": "Review declared mappings", "artifact_metadata": {
                           "run_id": "test", "lineage_status": "bound"}}
            path = run / "patch-planning-failure.json"
            path.write_text(json.dumps(failure))
            status = {"branch": "branch-4.1", "baseline_commit": "a" * 40, "runtime": {}}
            with mock.patch.object(replay_workflow, "replay_status", return_value=status):
                before = path.read_bytes()
                report = replay_workflow.diagnose_run(root, workspace, "test")
                self.assertEqual(report["observations"][0]["category"], "planning_blocked")
                self.assertEqual(report["planning_failure"]["action"], failure["action"])
                self.assertIn("planning_failure", report["report_hashes"])
                self.assertEqual(path.read_bytes(), before)
                failure["artifact_metadata"]["lineage_status"] = "unbound"
                path.write_text(json.dumps(failure))
                with self.assertRaisesRegex(QualificationError, "bound evidence"):
                    replay_workflow.diagnose_run(root, workspace, "test")

    def test_controlled_index_benchmark_detects_changed_expectation(self):
        root = Path(__file__).resolve().parents[1]
        dataset = root / "evaluation/index-ranking-v1/dataset.yaml"
        self.assertEqual("passed", evaluate(root, dataset)["status"])
        payload = yaml.safe_load(dataset.read_text())
        payload["cases"][0]["expected_top"] = "fe/src/GenericException.java"
        with tempfile.TemporaryDirectory() as temporary:
            modified = Path(temporary) / "dataset.yaml"
            modified.write_text(yaml.safe_dump(payload))
            self.assertEqual("failed", evaluate(root, modified)["status"])

    def test_topology_reports_stale_and_mixed_nodes_before_regression(self):
        fe = "Alive\tVersion\ntrue\tdoris-4.1.4.1--abcdef123\n"
        good = "Alive\tVersion\ntrue\tdoris-4.1.4.1--abcdef123\n"
        self.assertTrue(all(item["passed"] for item in topology_checks(fe, good, "abcdef123")))
        stale = good + "false\tdoris-4.0.8--123456789\n"
        self.assertIn("inactive_registered_node", [item["code"] for item in topology_checks(fe, stale) if not item["passed"]])
        mixed = good.replace("abcdef123", "123456789")
        self.assertIn("node_version_mismatch", [item["code"] for item in topology_checks(fe, mixed) if not item["passed"]])
        self.assertFalse(topology_checks("truncated", good)[0]["passed"])
        self.assertIn("missing_live_node", [item["code"] for item in topology_checks(fe, "") if not item["passed"]])
        with self.assertRaises(ValueError):
            parse_node_table("Alive\tVersion\ntrue")
        self.assertEqual("", parse_node_table("Alive\tVersion\tErrMsg\ntrue\tdoris-abcdef123\t")[0]["ErrMsg"])

    def test_41_runtime_qualification_requires_observed_matching_topology(self):
        report = {"environment": {"topology": {"checked": True, "expected_commit": "a" * 40}},
                  "checks": [{"name": name, "status": "pass", "required": True} for name in
                             ("fe_live_nodes", "be_live_nodes", "fe_inactive_nodes", "be_inactive_nodes", "node_source_versions")]}
        self.assertTrue(verified_topology_report(report, "a" * 40))
        self.assertFalse(verified_topology_report(report, "b" * 40))
        report["checks"][-1]["status"] = "failure"
        self.assertFalse(verified_topology_report(report, "a" * 40))
        self.assertFalse(verified_topology_report({}, "a" * 40))

    def test_runtime_profile_is_bound_and_scope_overrides_rejected(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary).resolve()
            run = workspace / "runs/test"
            run.mkdir(parents=True)
            report = {"status": "ready", "authoritative_stage": "runtime_ready", "next_action": "verify",
                      "human_token": {"required": False}, "baseline_commit": "a" * 40,
                      "next_command": f"cirrodata-skills make --workspace {workspace} test-runtime-preflight RUN_ID=test"}
            with mock.patch.object(replay_workflow, "replay_status", return_value=report):
                path = replay_workflow.configure_runtime(root, workspace, "test", ["JAVA_HOME=/jdk"])
                args = replay_workflow.advance_arguments(root, workspace, "test", [])
                self.assertIn("JAVA_HOME=/jdk", args)
                self.assertIn("REQUIRE_DEPLOYMENT_PROVENANCE=1", args)
                self.assertTrue(any("--check-topology" in value for value in args))
                with self.assertRaises(QualificationError):
                    replay_workflow.configure_runtime(root, workspace, "test", ["CIRRODATA_REPO=/other"], True)
                data = json.loads(path.read_text())
                data["baseline_commit"] = "b" * 40
                path.write_text(json.dumps(data))
                with self.assertRaises(QualificationError):
                    replay_workflow.advance_arguments(root, workspace, "test", [])

    def test_registered_41_baseline_is_explained_before_plan_and_wrong_plan_is_rejected(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary).resolve()
            run = workspace / "runs/test"
            run.mkdir(parents=True)
            contract = {"run_id": "test", "workspace": str(workspace), "repository": {
                "path": "/tmp/doris", "base_ref": "4.1.4.1", "base_sha": "5dbec55b399c2c4323f565bb2c6745cacb574416"}}
            (run / "repair-cycle-input.json").write_text(json.dumps(contract))
            with mock.patch.object(replay_workflow, "verify_contract"):
                self.assertEqual("branch-4.1", replay_workflow.replay_status(root, workspace, "test")["branch"])
                (run / "patch-plan.json").write_text(json.dumps({"task": {"target_branch": "branch-3.1"}}))
                with self.assertRaises(QualificationError):
                    replay_workflow.replay_status(root, workspace, "test")

    def test_runtime_commit_cannot_be_overridden_by_repeated_or_equals_options(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary).resolve()
            report = {"status": "ready", "authoritative_stage": "runtime_ready", "next_action": "verify",
                      "human_token": {"required": False}, "baseline_commit": "a" * 40,
                      "next_command": f"cirrodata-skills make --workspace {workspace} test-runtime-preflight RUN_ID=test"}
            with mock.patch.object(replay_workflow, "replay_status", return_value=report):
                accepted = replay_workflow.advance_arguments(root, workspace, "test", [
                    "TEST_RUNTIME_ARGS=--expected-runtime-commit=" + "a" * 40])
                self.assertTrue(any("--expected-runtime-commit=" in value for value in accepted))
                for value in ("--expected-runtime-commit=" + "b" * 40,
                              "--expected-runtime-commit " + "a" * 40 + " --expected-runtime-commit " + "b" * 40,
                              "--expected-runtime-commit=" + "a" * 40 + " --expected-runtime-commit=" + "a" * 40,
                              "--expected-runtime-commit"):
                    with self.assertRaises(QualificationError):
                        replay_workflow.advance_arguments(root, workspace, "test", ["TEST_RUNTIME_ARGS=" + value])

    def test_udf_dependency_is_derived_from_selected_suite_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            suite = root / "regression-test/suites/x/test.groovy"
            suite.parent.mkdir(parents=True)
            suite.write_text('def jar = "${context.config.suitePath}/javaudf_p0/jars/test.jar"')
            found = suite_udf_dependencies(root, [str(suite.relative_to(root))])
            self.assertEqual([root.resolve() / "regression-test/suites/javaudf_p0/jars/test.jar"], found)
            self.assertEqual([], suite_udf_dependencies(root, []))
            suite.write_text('def jar = "${context.config.suitePath}/../../../outside.jar"')
            with self.assertRaises(ValueError):
                suite_udf_dependencies(root, [str(suite.relative_to(root))])

    def test_advance_reuses_one_safe_stage_and_rejects_scope_or_shell_overrides(self):
        workspace = Path('/tmp/replay-test').resolve()
        report = {"status": "ready", "authoritative_stage": "runtime_ready", "next_action": "verify",
                  "human_token": {"required": False},
                  "next_command": f"cirrodata-skills make --workspace {workspace} patch-executor-verify-flow RUN_ID=test"}
        with mock.patch.object(replay_workflow, "replay_status", return_value=report):
            args = replay_workflow.advance_arguments(Path('.'), workspace, "test", ["JAVA_HOME=/jdk"])
            self.assertEqual("patch-executor-verify-flow", args[0])
            for option in ("CIRRODATA_REPO=/other", "COMMIT_APPROVAL_TOKEN=x", "TEST_RUNTIME_ARGS=$(touch /tmp/x)"):
                with self.assertRaises(QualificationError):
                    replay_workflow.advance_arguments(Path('.'), workspace, "test", [option])
            report["human_token"]["required"] = True
            with self.assertRaises(QualificationError):
                replay_workflow.advance_arguments(Path('.'), workspace, "test", [])
            report["human_token"]["required"] = False
            report["next_command"] = report["next_command"].replace("patch-executor-verify-flow", "patch-executor-apply")
            with self.assertRaises(QualificationError):
                replay_workflow.advance_arguments(Path('.'), workspace, "test", [])

    def test_advance_default_is_preview_and_execute_records_single_step(self):
        args = argparse.Namespace(workspace='/tmp/replay-test', run_id='test', make_option=[], execute=False)
        with mock.patch.object(cli, "advance_arguments", return_value=["test-runtime-preflight", "RUN_ID=test"]), \
                mock.patch.object(cli, "command_make", return_value=0) as execute, \
                mock.patch.object(cli, "record_advance") as record:
            self.assertEqual(0, cli.command_replay_advance(args))
            execute.assert_not_called()
            args.execute = True
            self.assertEqual(0, cli.command_replay_advance(args))
            execute.assert_called_once()
            record.assert_called_once()


if __name__ == '__main__':
    unittest.main()
