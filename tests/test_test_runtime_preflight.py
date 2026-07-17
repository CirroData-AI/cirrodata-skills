from __future__ import annotations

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
        )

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


if __name__ == "__main__":
    unittest.main()
