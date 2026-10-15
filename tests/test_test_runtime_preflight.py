from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from scripts import test_runtime_preflight


class TestRuntimePreflightTest(unittest.TestCase):
    def args(self, repo: Path, java_home: Path) -> SimpleNamespace:
        return SimpleNamespace(
            repo_dir=str(repo), java_home=str(java_home), regression_framework_jar="",
            be_health_url="http://127.0.0.1:8040/api/health", timeout_sec=3,
            mysql_client="mysql", fe_host="127.0.0.1", fe_query_port=9030,
            mysql_user="root", mysql_password_env="DORIS_MYSQL_PASSWORD", sql="SELECT 1",
            runtime_root="", build_fe_artifact="", deployed_fe_artifact="",
            build_fe_common_artifact="", deployed_fe_common_artifact="",
            build_be_artifact="", deployed_be_artifact="",
            source_commit="", deployed_source_commit="",
            deployed_fe_version="", deployed_be_version="",
            fe_start_time="", be_start_time="",
            require_deployment_provenance=False,
        )

    def runtime_artifacts(self, repo: Path, module: str, *, same_hash: bool = True, stale: bool = False) -> tuple[Path, dict]:
        runtime_root = repo / "deployed"
        source_rel = "fe/src/Example.java" if module == "fe" else "be/src/example.cpp"
        build_rel = "output/fe/lib/doris-fe.jar" if module == "fe" else "be/output/lib/doris_be"
        deployed_rel = "fe/lib/doris-fe.jar" if module == "fe" else "be/lib/doris_be"
        source = repo / source_rel
        build = repo / build_rel
        deployed = runtime_root / deployed_rel
        for path in (source, build, deployed):
            path.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("source", encoding="utf-8")
        build.write_text("artifact", encoding="utf-8")
        deployed.write_text("artifact" if same_hash else "old-artifact", encoding="utf-8")
        source_time = 3_000_000_000 if stale else 1_000_000_000
        os.utime(source, ns=(source_time, source_time))
        os.utime(build, ns=(2_000_000_000, 2_000_000_000))
        os.utime(deployed, ns=(2_000_000_000, 2_000_000_000))
        return runtime_root, {"patch": {"paths": [source_rel]}}

    @mock.patch("scripts.test_runtime_preflight.urllib.request.urlopen")
    @mock.patch("scripts.test_runtime_preflight.command_result")
    def test_ready_when_jdk_jar_and_endpoints_are_available(self, command: mock.Mock, urlopen: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            jar = repo / "output/regression-test/lib/regression-test-1.jar"
            jar.parent.mkdir(parents=True)
            jar.write_text("jar", encoding="utf-8")
            java_home = repo / "jdk17"
            (java_home / "bin").mkdir(parents=True)
            response = mock.MagicMock(status=200)
            response.read.return_value = b'{"status":"OK"}'
            urlopen.return_value.__enter__.return_value = response
            command.side_effect = [
                {"returncode": 0, "output": 'openjdk version "17.0.18"'},
                {"returncode": 0, "output": "1"},
            ]
            report = test_runtime_preflight.build_report(self.args(repo, java_home), {"required_tests": ["regression-test/suites/a.groovy"]})
        self.assertEqual("ready", report["status"], report)

    @mock.patch("scripts.test_runtime_preflight.command_result")
    def test_missing_jar_is_environment_blocked(self, command: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            java_home = repo / "jdk17"
            command.return_value = {"returncode": 0, "output": 'openjdk version "17.0.18"'}
            args = self.args(repo, java_home)
            args.be_health_url = "bad://health"
            report = test_runtime_preflight.build_report(args, {"required_tests": ["regression-test/suites/a.groovy"]})
        self.assertEqual("environment_blocked", report["status"])
        self.assertTrue(any(item["name"] == "regression_framework_jar" and item["status"] == "failure" for item in report["checks"]))

    @mock.patch("scripts.test_runtime_preflight.command_result")
    def test_fe_hash_and_freshness_are_ready_without_requiring_be(self, command: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            java_home = repo / "jdk17"
            command.return_value = {"returncode": 0, "output": 'openjdk version "17.0.18"'}
            runtime_root, execution = self.runtime_artifacts(repo, "fe")
            args = self.args(repo, java_home)
            args.runtime_root = str(runtime_root)
            report = test_runtime_preflight.build_report(args, {"required_tests": []}, execution)

        self.assertEqual("ready", report["status"], report)
        self.assertEqual(["fe"], report["patch_scope"]["modules"])
        self.assertEqual({"fe"}, set(report["artifacts"]))
        self.assertTrue(report["artifacts"]["fe"]["hash_match"])
        self.assertTrue(report["artifacts"]["fe"]["fresh"])

    @mock.patch("scripts.test_runtime_preflight.command_result")
    def test_deployed_hash_mismatch_is_environment_blocked(self, command: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            java_home = repo / "jdk17"
            command.return_value = {"returncode": 0, "output": 'openjdk version "17.0.18"'}
            runtime_root, execution = self.runtime_artifacts(repo, "be", same_hash=False)
            args = self.args(repo, java_home)
            args.runtime_root = str(runtime_root)
            report = test_runtime_preflight.build_report(args, {"required_tests": []}, execution)

        self.assertEqual("environment_blocked", report["status"])
        self.assertIn("deployed_artifact_mismatch", report["blocker_codes"])
        self.assertEqual(["be"], report["patch_scope"]["modules"])

    @mock.patch("scripts.test_runtime_preflight.command_result")
    def test_fe_common_patch_checks_its_separate_deployable_jar(self, command: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            java_home = repo / "jdk17"
            command.return_value = {"returncode": 0, "output": 'openjdk version "17.0.18"'}
            source = repo / "fe/fe-common/src/main/java/Example.java"
            build = repo / "output/fe/lib/fe-common-1.2-SNAPSHOT.jar"
            deployed = repo / "deployed/fe/lib/fe-common-1.2-SNAPSHOT.jar"
            for path in (source, build, deployed):
                path.parent.mkdir(parents=True, exist_ok=True)
            source.write_text("source", encoding="utf-8")
            build.write_text("new-common", encoding="utf-8")
            deployed.write_text("old-common", encoding="utf-8")
            os.utime(source, ns=(1_000_000_000, 1_000_000_000))
            os.utime(build, ns=(2_000_000_000, 2_000_000_000))
            args = self.args(repo, java_home)
            args.runtime_root = str(repo / "deployed")
            execution = {"patch": {"paths": ["fe/fe-common/src/main/java/Example.java"]}}
            report = test_runtime_preflight.build_report(args, {"required_tests": []}, execution)

        self.assertEqual("environment_blocked", report["status"])
        self.assertEqual(["fe"], report["patch_scope"]["modules"])
        self.assertEqual(["fe_common"], report["patch_scope"]["deployables"])
        self.assertEqual({"fe_common"}, set(report["artifacts"]))
        self.assertIn("deployed_artifact_mismatch", report["blocker_codes"])

    @mock.patch("scripts.test_runtime_preflight.command_result")
    def test_source_newer_than_build_is_stale(self, command: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            java_home = repo / "jdk17"
            command.return_value = {"returncode": 0, "output": 'openjdk version "17.0.18"'}
            runtime_root, execution = self.runtime_artifacts(repo, "fe", stale=True)
            args = self.args(repo, java_home)
            args.runtime_root = str(runtime_root)
            report = test_runtime_preflight.build_report(args, {"required_tests": []}, execution)

        self.assertEqual("environment_blocked", report["status"])
        self.assertIn("stale_build", report["blocker_codes"])

    @mock.patch("scripts.test_runtime_preflight.command_result")
    def test_required_deployment_provenance_binds_node_to_source(self, command: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            java_home = repo / "jdk17"
            command.return_value = {"returncode": 0, "output": 'openjdk version "17.0.18"'}
            runtime_root, execution = self.runtime_artifacts(repo, "fe")
            args = self.args(repo, java_home)
            args.runtime_root = str(runtime_root)
            args.require_deployment_provenance = True
            args.source_commit = args.deployed_source_commit = "a" * 40
            args.deployed_fe_version = "3.1.9"
            args.fe_start_time = "2026-09-11T10:20:30+08:00"
            report = test_runtime_preflight.build_report(args, {"required_tests": []}, execution)

        self.assertEqual("ready", report["status"], report)
        self.assertTrue(report["deployment_provenance"]["commit_match"])
        self.assertTrue(report["deployment_provenance"]["nodes"]["fe"]["start_time_valid"])

    @mock.patch("scripts.test_runtime_preflight.command_result")
    def test_required_deployment_provenance_reports_exact_blockers(self, command: mock.Mock) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            java_home = repo / "jdk17"
            command.return_value = {"returncode": 0, "output": 'openjdk version "17.0.18"'}
            runtime_root, execution = self.runtime_artifacts(repo, "be")
            args = self.args(repo, java_home)
            args.runtime_root = str(runtime_root)
            args.require_deployment_provenance = True
            args.source_commit = "a" * 40
            args.deployed_source_commit = "b" * 40
            report = test_runtime_preflight.build_report(args, {"required_tests": []}, execution)

        self.assertEqual("environment_blocked", report["status"])
        self.assertEqual(
            {"missing_node_version", "missing_process_start_time", "deployed_source_commit_mismatch"},
            set(report["blocker_codes"]),
        )

    def test_process_start_time_must_include_timezone(self) -> None:
        self.assertTrue(test_runtime_preflight.timezone_aware_timestamp("2026-09-11T10:20:30Z"))
        self.assertFalse(test_runtime_preflight.timezone_aware_timestamp("2026-09-11T10:20:30"))

    @mock.patch("scripts.test_runtime_preflight.urllib.request.urlopen")
    @mock.patch("scripts.test_runtime_preflight.command_result")
    def test_topology_and_suite_udf_block_before_runner(self, command, health):
        response = health.return_value.__enter__.return_value
        response.status = 200
        response.read.return_value = b"OK"
        nodes = "Alive\tVersion\ntrue\tdoris-4.1.4.1--abcdef123\n"
        command.side_effect = lambda cmd, **kwargs: {"returncode": 0, "output": nodes if cmd[-1] in {"SHOW FRONTENDS", "SHOW BACKENDS"} else 'openjdk version "17.0.18"'}
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            args = self.args(repo, repo / "jdk")
            jar = repo / "framework.jar"
            jar.write_text("jar")
            args.regression_framework_jar = str(jar)
            args.check_topology = True
            args.expected_runtime_commit = "abcdef123"
            test = "regression-test/suites/example/test.groovy"
            suite = repo / test
            suite.parent.mkdir(parents=True)
            suite.write_text('def jar = "${context.config.suitePath}/javaudf/jars/test.jar"')
            report = test_runtime_preflight.build_report(args, {"required_tests": [test]})
            self.assertIn("missing_udf_dependency", report["blocker_codes"])
            dependency = repo / "regression-test/suites/javaudf/jars/test.jar"
            dependency.parent.mkdir(parents=True)
            dependency.write_text("built artifact")
            report = test_runtime_preflight.build_report(args, {"required_tests": [test]})
            self.assertEqual("ready", report["status"], report)
            command.side_effect = lambda cmd, **kwargs: {"returncode": 0, "output": nodes + "false\tdoris-4.0.8--123456789\n" if cmd[-1] == "SHOW BACKENDS" else nodes if cmd[-1] == "SHOW FRONTENDS" else 'openjdk version "17.0.18"'}
            report = test_runtime_preflight.build_report(args, {"required_tests": [test]})
            self.assertIn("inactive_registered_node", report["blocker_codes"])

    @mock.patch("scripts.test_runtime_preflight.command_result")
    def test_shallow_history_is_not_reported_as_proven_non_ancestry(self, command):
        command.side_effect = lambda cmd, **kwargs: ({"returncode": 1, "output": ""} if "merge-base" in cmd else {"returncode": 0, "output": "true"} if "--is-shallow-repository" in cmd else {"returncode": 0, "output": 'openjdk version "17.0.18"'})
        with tempfile.TemporaryDirectory() as tmp:
            args = self.args(Path(tmp), Path(tmp) / "jdk")
            args.release_commit = "a" * 40
            args.baseline_commit = "b" * 40
            report = test_runtime_preflight.build_report(args, {"required_tests": []})
            self.assertIn("git_history_incomplete", report["blocker_codes"])


if __name__ == "__main__":
    unittest.main()
