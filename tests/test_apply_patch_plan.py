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
