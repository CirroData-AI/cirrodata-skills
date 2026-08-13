from __future__ import annotations

import unittest

from scripts import failure_log_analyzer


class FailureLogAnalyzerClassificationTest(unittest.TestCase):
    def test_asan_build_mode_compile_error_is_not_runtime_crash(self) -> None:
        findings = failure_log_analyzer.classify_text(
            "build.log",
            "Build type is ASAN_UT\n-fsanitize=address\n"
            "metrics.h:88:45: error: no member named 'fetch_add'\n"
            "ninja: build stopped: subcommand failed.",
        )

        self.assertIn("compile failure", [finding.category for finding in findings])
        self.assertNotIn("runtime crash", [finding.category for finding in findings])

    def test_compile_failure_summary_is_promoted_from_test_report(self) -> None:
        report = {
            "summary": {"status": "failed", "total_executed": 1, "failed": 1},
            "results": [{
                "path": "be/test/example_test.cpp",
                "status": "failed",
                "returncode": 1,
                "failure_summary": {"type": "compile_error", "top_errors": ["error: incomplete type"]},
            }],
        }

        findings = failure_log_analyzer.collect_findings_from_test_execution_report(
            failure_log_analyzer.Path("test-execution-report.json"),
            report,
        )

        self.assertEqual(["compile failure"], [finding.category for finding in findings])


if __name__ == "__main__":
    unittest.main()
