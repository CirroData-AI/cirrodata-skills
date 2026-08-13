from __future__ import annotations

import tempfile
import unittest
import json
from pathlib import Path

from scripts import run_selected_tests


class RunSelectedTestsFailureClassificationTest(unittest.TestCase):
    def test_load_issue_reproduction_binds_matching_pair(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for phase, status in (("before", "reproduced"), ("after", "resolved")):
                path = Path(tmp) / f"{phase}.json"
                path.write_text(json.dumps({
                    "phase": phase, "case_id": "issue-1", "status": status,
                    "command": "select 1", "expected": "ok", "actual": "ok",
                    "evidence_refs": [f"{phase}.log"],
                }), encoding="utf-8")
                paths.append(str(path))

            result = run_selected_tests.load_issue_reproduction(*paths)

        self.assertEqual("captured", result["status"])
        self.assertEqual("issue-1", result["case_id"])

    def test_load_issue_reproduction_rejects_incomplete_pair(self) -> None:
        with self.assertRaisesRegex(ValueError, "requires both"):
            run_selected_tests.load_issue_reproduction("before.json", None)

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

    def test_asan_build_flags_do_not_hide_compile_error(self) -> None:
        summary = run_selected_tests.classify_failure(
            "Build type is ASAN_UT\n-fsanitize=address\nmetrics.h:88:45: error: no member named 'fetch_add'\n"
            "ninja: build stopped: subcommand failed.",
            returncode=1,
            timed_out=False,
        )

        self.assertEqual("compile_error", summary.type)

    def test_real_address_sanitizer_report_is_asan_error(self) -> None:
        summary = run_selected_tests.classify_failure(
            "ERROR: AddressSanitizer: heap-use-after-free on address 0x1234",
            returncode=1,
            timed_out=False,
        )

        self.assertEqual("asan_error", summary.type)

    def test_empty_arm_march_is_toolchain_error(self) -> None:
        summary = run_selected_tests.classify_failure(
            "clang-16: error: unsupported argument '' to option '-march='",
            returncode=1,
            timed_out=False,
        )

        self.assertEqual("toolchain_env_error", summary.type)


if __name__ == "__main__":
    unittest.main()
