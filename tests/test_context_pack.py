from __future__ import annotations

import unittest

from scripts import context_pack


class ContextPackSemanticProfileTest(unittest.TestCase):
    def test_tokenize_preserves_compound_identifiers_from_prose(self) -> None:
        tokens = context_pack.tokenize("Inspect FunctionSplitByString and split_by_string")

        self.assertIn("function_split_by_string", tokens)
        self.assertIn("split_by_string", tokens)

    def test_tokenize_unwraps_function_and_test_identifier_prefixes(self) -> None:
        implementation_tokens = context_pack.tokenize("FunctionSplitByString")
        test_tokens = context_pack.tokenize("test_split_by_string.groovy")

        self.assertIn("split_by_string", implementation_tokens)
        self.assertIn("split_by_string", test_tokens)

    def test_exact_identifiers_only_come_from_user_query(self) -> None:
        plan = {
            "task": {
                "query": "Fix wrong result in split_by_string",
                "inferred_modules": ["BEVectorizedFunctions"],
            }
        }

        self.assertEqual(
            {"split_by_string"},
            context_pack.query_exact_identifiers(plan),
        )

    def test_exact_identifier_outranks_broad_test_directory_hint(self) -> None:
        plan = {"task": {"query": "Fix split_by_string wrong result"}}
        tokens = context_pack.tokenize(plan["task"]["query"])
        entries = [{"path": "be/test/", "bucket": "tests", "priority": "medium"}]

        exact = context_pack.score_file(
            "regression-test/suites/query_p0/test_split_by_string.groovy",
            {"module": "RegressionTest", "language": "groovy", "tokens": []},
            entries, tokens, [], {}, plan,
        )
        broad = context_pack.score_file(
            "be/test/vec/exec/unrelated_test.cpp",
            {"module": "BE", "language": "cpp", "tokens": []},
            entries, tokens, [], {}, plan,
        )

        self.assertGreater(exact[0], broad[0])

    def test_execution_preferences_do_not_activate_aggregate_profile(self) -> None:
        plan = {
            "task": {
                "query": "Wrong SQL result in split_by_string vectorized function",
                "task_type": "wrong_result_bugfix",
                "risk_level": "high",
                "inferred_modules": ["SQLCorrectness", "BEVectorizedFunctions"],
            },
            "candidate_root_causes": [
                {
                    "id": "be_vectorized_function_execution",
                    "layer": "BE Vectorized Function",
                    "reason": "Inspect the named scalar function implementation.",
                    "required_next_evidence": ["targeted function test"],
                }
            ],
            "recommended_actions": ["Add a targeted SQL regression."],
            "evidence": {"missing": []},
        }

        tokens = context_pack.collect_plan_tokens(plan)
        active = context_pack.active_semantic_profiles(tokens, plan)

        self.assertNotIn("aggregate", tokens)
        self.assertNotIn("aggregate_semantics", active)
        self.assertIn("execution_engine", active)


if __name__ == "__main__":
    unittest.main()
