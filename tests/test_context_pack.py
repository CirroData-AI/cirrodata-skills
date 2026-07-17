from __future__ import annotations

import unittest

from scripts import context_pack


class ContextPackSemanticProfileTest(unittest.TestCase):
    def test_tokenize_preserves_compound_identifiers_from_prose(self) -> None:
        tokens = context_pack.tokenize("Inspect FunctionSplitByString and split_by_string")

        self.assertIn("function_split_by_string", tokens)
        self.assertIn("split_by_string", tokens)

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
