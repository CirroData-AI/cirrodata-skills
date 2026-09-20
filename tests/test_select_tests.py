import json
import tempfile
import unittest
from pathlib import Path

from scripts import select_tests


class SelectTestsManifestContractTest(unittest.TestCase):
    def test_mysql_local_load_does_not_infer_sql_analysis_from_mysql(self) -> None:
        modules = select_tests.infer_modules(
            "LOAD DATA LOCAL into missing partition disconnects MySQL connection",
            [
                "fe/fe-core/src/main/java/org/apache/doris/load/loadv2/"
                "MysqlLoadManager.java",
            ],
        )

        self.assertIn("Load", modules)
        self.assertNotIn("SQLAnalysis", modules)

    def test_local_load_phrase_does_not_infer_sql_analysis(self) -> None:
        modules = select_tests.infer_modules(
            "LOCAL LOAD changes loaded string length under strict_mode",
            [
                "fe/fe-core/src/main/java/org/apache/doris/load/loadv2/"
                "MysqlLoadManager.java",
            ],
        )

        self.assertIn("Load", modules)
        self.assertNotIn("SQLAnalysis", modules)

    def test_required_tests_take_precedence_over_allowed_test_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "patch-edit-manifest.json"
            manifest.write_text(json.dumps({
                "required_tests": ["be/test/exprs/function/function_string_test.cpp"],
                "allowed_test_files": [
                    "be/test/exprs/function/function_string_test.cpp",
                    "fe/fe-core/src/test/java/org/apache/doris/UnrelatedTest.java",
                ],
            }), encoding="utf-8")

            paths, status = select_tests.load_patch_manifest(str(manifest))

        self.assertEqual(paths, ["be/test/exprs/function/function_string_test.cpp"])
        self.assertIn("manifest_selection_scope:required_tests", status)

    def test_manifest_tests_suppress_ranked_filler_candidates(self) -> None:
        required = "be/test/exprs/function/function_string_test.cpp"
        unrelated = "be/test/exprs/aggregate/aggregate_function_test.cpp"
        tests = [
            select_tests.synthetic_test_record(required),
            select_tests.synthetic_test_record(unrelated),
        ]

        plan = select_tests.select_tests(
            tests,
            query="split_by_string wrong result vectorized function aggregate",
            changed_files=["be/src/exprs/function/function_string_search.cpp"],
            max_per_tier=8,
            manifest_tests=[required],
        )

        selected = [
            item["path"]
            for tier in plan["selected_tests"].values()
            for item in tier
        ]
        self.assertEqual(selected, [required])
        self.assertEqual(
            plan["patch_manifest_evidence"]["selection_mode"],
            "manifest_constrained",
        )
        self.assertEqual(
            plan["selected_tests"]["fast"][0]["suggested_command"],
            "./run-be-ut.sh --run --filter=function_string_test.*",
        )

    def test_manifest_tests_are_not_truncated_by_tier_limit(self) -> None:
        required = [
            f"regression-test/suites/backup_restore/test_case_{index}.groovy"
            for index in range(10)
        ]

        plan = select_tests.select_tests(
            [select_tests.synthetic_test_record(path) for path in required],
            query="backup restore",
            changed_files=[],
            max_per_tier=8,
            manifest_tests=required,
        )

        selected = [
            item["path"]
            for tier in plan["selected_tests"].values()
            for item in tier
        ]
        self.assertCountEqual(selected, required)

    def test_allowed_tests_are_fallback_for_legacy_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "patch-edit-manifest.json"
            manifest.write_text(json.dumps({
                "required_tests": [],
                "allowed_test_files": [
                    "regression-test/suites/query_p0/test_case.groovy",
                ],
            }), encoding="utf-8")

            paths, status = select_tests.load_patch_manifest(str(manifest))

        self.assertEqual(paths, ["regression-test/suites/query_p0/test_case.groovy"])
        self.assertIn("manifest_selection_scope:allowed_test_files_fallback", status)

    def test_canonical_commands_override_stale_index_commands(self) -> None:
        path = "regression-test/suites/query_p0/test_case.groovy"
        record = select_tests.synthetic_test_record(path)
        record["suggested_command"] = f"./run-regression-test.sh --run {path}"

        plan = select_tests.select_tests(
            [record],
            query="query wrong result",
            changed_files=[],
            max_per_tier=8,
            manifest_tests=[path],
        )

        self.assertEqual(
            plan["selected_tests"]["medium"][0]["suggested_command"],
            "./run-regression-test.sh --run "
            "-d regression-test/suites/query_p0 -s test_case",
        )


if __name__ == "__main__":
    unittest.main()
