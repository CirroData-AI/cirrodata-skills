from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import run_selected_tests


class RunSelectedTestsFailureClassificationTest(unittest.TestCase):
    def test_relative_python_env_is_resolved_before_repo_cwd_change(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            launch_dir = Path(tmp)
            python = launch_dir / ".venv" / "bin" / "python"
            python.parent.mkdir(parents=True)
            python.write_text("", encoding="utf-8")
            env = {"PYTHON": ".venv/bin/python"}

            resolved = run_selected_tests.resolve_relative_tool_env(env, launch_dir)

        self.assertEqual(env["PYTHON"], str(python.resolve()))
        self.assertEqual(resolved, {"PYTHON": str(python.resolve())})

    def test_workflow_make_overrides_are_not_propagated_to_doris(self) -> None:
        env = {
            "MAKEFLAGS": "-- PYTHON=.venv/bin/python RUN_ID=test",
            "MAKEOVERRIDES": "PYTHON RUN_ID",
            "MFLAGS": "-j4",
            "PYTHON": "/absolute/python",
        }

        overrides = run_selected_tests.isolate_recursive_make_env(env)

        self.assertEqual(env["PYTHON"], "/absolute/python")
        self.assertEqual(env["MAKEFLAGS"], "")
        self.assertEqual(env["MAKEOVERRIDES"], "")
        self.assertEqual(env["MFLAGS"], "")
        self.assertEqual(overrides, {"MAKEFLAGS": "", "MAKEOVERRIDES": "", "MFLAGS": ""})

    def test_jdk17_banner_does_not_hide_rpc_environment_failure(self) -> None:
        summary = run_selected_tests.classify_failure(
            "Java version: 17.0.18\nRpcException, msg: timeout when waiting for send fragments rpc",
            returncode=1,
            timed_out=False,
        )

        self.assertEqual("environment_or_external_dependency", summary.type)

    def test_non_jdk17_banner_is_toolchain_error(self) -> None:
        summary = run_selected_tests.classify_failure(
            "Java version: 23.0.2\nBUILD FAILURE",
            returncode=1,
            timed_out=False,
        )

        self.assertEqual("toolchain_env_error", summary.type)


if __name__ == "__main__":
    unittest.main()
