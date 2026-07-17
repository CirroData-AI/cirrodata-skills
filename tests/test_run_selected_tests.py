from __future__ import annotations

import unittest

from scripts import run_selected_tests


class RunSelectedTestsFailureClassificationTest(unittest.TestCase):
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
