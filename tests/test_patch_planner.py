from __future__ import annotations

import unittest

from scripts import patch_planner


class PatchPlannerRootCauseTest(unittest.TestCase):
    def test_vectorized_function_wrong_result_does_not_expand_to_aggregation(self) -> None:
        query = (
            "Wrong query result in split_by_string FunctionSplitByString "
            "vectorized function and Nereids constant folding"
        )
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes(
            "wrong_result_bugfix", modules, [], [], query
        )

        ids = {cause.id for cause in causes}
        contexts = {
            path
            for cause in causes
            for path in cause.suggested_context
        }
        self.assertIn("BEVectorizedFunctions", modules)
        self.assertIn("be_vectorized_function_execution", ids)
        self.assertNotIn("be_execution_or_aggregation", ids)
        self.assertFalse(any("aggregat" in cause.reason.lower() for cause in causes))
        self.assertIn("be/src/exprs/function/", contexts)
        self.assertNotIn("be/src/vec/aggregate_functions/", contexts)

    def test_aggregate_wrong_result_keeps_aggregate_hypothesis(self) -> None:
        query = "Wrong query result for count distinct aggregate execution"
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes(
            "wrong_result_bugfix", modules, [], [], query
        )

        self.assertIn("be_execution_or_aggregation", {cause.id for cause in causes})

    def test_backup_restore_bug_routes_state_replica_and_targeted_tests(self) -> None:
        query = (
            "Fix cloud restore reserve_replica allocation and persist it through FE restart"
        )
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes("bugfix", modules, [], [], query)

        self.assertIn("BackupRestore", modules)
        self.assertEqual(
            ["backup_restore_state_and_replica_semantics"],
            [cause.id for cause in causes],
        )
        context = patch_planner.build_context(modules, [], causes, "")
        test_paths = {item["path"] for item in context["tests"]}
        self.assertIn("fe/fe-core/src/test/java/org/apache/doris/backup/", test_paths)
        self.assertIn("regression-test/suites/restore_p0/", test_paths)


if __name__ == "__main__":
    unittest.main()
