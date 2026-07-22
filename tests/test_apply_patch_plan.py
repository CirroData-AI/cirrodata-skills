from __future__ import annotations

import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace

from scripts import apply_patch_plan


class ApplyPatchPlanRankingTest(unittest.TestCase):
    def test_context_score_is_preserved_for_manifest_ranking(self) -> None:
        context = {
            "context_files": [
                {
                    "path": "be/test/exprs/function/function_string_test.cpp",
                    "score": 160.0,
                    "priority": "high",
                    "bucket": "tests",
                    "reason": "Exact identifier overlap: function_string_test",
                },
                {
                    "path": "be/test/exprs/function/function_other_test.cpp",
                    "score": 20.0,
                    "priority": "medium",
                    "bucket": "tests",
                },
            ]
        }

        ranked = apply_patch_plan.collect_ranked_paths({}, context, {})

        target = ranked["be/test/exprs/function/function_string_test.cpp"]
        other = ranked["be/test/exprs/function/function_other_test.cpp"]
        self.assertGreater(target.score, other.score)
        self.assertIn("context relevance score=160", target.reasons)
        self.assertEqual(
            ["be/test/exprs/function/function_string_test.cpp"],
            apply_patch_plan.collect_tests_from_ranked(ranked, max_items=12),
        )

    def test_exact_identifier_calls_focus_required_tests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            paths = {
                "regression-test/suites/query_p0/test_direct.groovy": 10,
                "regression-test/suites/nereids_p0/test_fold.groovy": 7,
                "regression-test/suites/load_p0/test_incidental.groovy": 2,
            }
            ranked = {}
            for index, (path, count) in enumerate(paths.items()):
                target = repo / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(
                    "\n".join(["sql \"select split_by_string('', ',')\""] * count),
                    encoding="utf-8",
                )
                ranked[path] = apply_patch_plan.PathHit(
                    path=path,
                    origin="context_pack",
                    key=f"context_files[{index}].path",
                    score=200 - index,
                    upstream_exact=True,
                )

            selected = apply_patch_plan.collect_tests_from_ranked(
                ranked,
                max_items=12,
                repo_dir=repo,
                exact_identifiers=["split_by_string"],
            )

        self.assertEqual(
            [
                "regression-test/suites/query_p0/test_direct.groovy",
                "regression-test/suites/nereids_p0/test_fold.groovy",
            ],
            selected,
        )

    def test_selected_groovy_suite_adds_existing_expected_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            output = repo / "regression-test/data/query_p0/test_split.out"
            output.parent.mkdir(parents=True)
            output.write_text("-- expected", encoding="utf-8")

            selected = apply_patch_plan.add_paired_regression_outputs(
                ["regression-test/suites/query_p0/test_split.groovy"],
                repo,
            )

        self.assertEqual(
            [
                "regression-test/suites/query_p0/test_split.groovy",
                "regression-test/data/query_p0/test_split.out",
            ],
            selected,
        )

    def test_identifier_counter_keeps_sql_literals_without_counting_comment_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.groovy"
            path.write_text(
                "sql \"select '/*'\"\n"
                "// sql \"select split_by_string('', ',')\"\n"
                "/*\n"
                "sql \"select split_by_string('', ',')\"\n"
                "*/\n"
                "testFoldConst(\"select split_by_string('', ',')\")\n",
                encoding="utf-8",
            )

            count = apply_patch_plan.active_identifier_call_count(path, ["split_by_string"])

        self.assertEqual(1, count)

    def test_candidate_patch_paths_are_exact_and_include_expected_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            patch = Path(tmp) / "candidate.patch"
            patch.write_text(
                "diff --git a/be/src/vec/functions/function_string.h b/be/src/vec/functions/function_string.h\n"
                "diff --git a/regression-test/data/query_p0/test.out b/regression-test/data/query_p0/test.out\n",
                encoding="utf-8",
            )
            self.assertEqual(
                [
                    "be/src/vec/functions/function_string.h",
                    "regression-test/data/query_p0/test.out",
                ],
                apply_patch_plan.parse_candidate_patch_paths(str(patch)),
            )
            self.assertTrue(apply_patch_plan.is_test_artifact_path("regression-test/data/query_p0/test.out"))

    def test_candidate_patch_rejects_rename(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            patch = Path(tmp) / "candidate.patch"
            patch.write_text("diff --git a/be/src/old.cpp b/be/src/new.cpp\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "rename is not supported"):
                apply_patch_plan.parse_candidate_patch_paths(str(patch))


if __name__ == "__main__":
    unittest.main()
