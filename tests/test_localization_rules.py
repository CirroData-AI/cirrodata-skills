import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from scripts import context_pack, localization_rules, patch_planner


class LocalizationRulesCompatibilityTest(unittest.TestCase):
    def legacy_payload(self) -> dict:
        return {
            "schema_version": "cirrodata.localization-rules/v1",
            "rules": [{
                "id": "legacy_scalar_semantics",
                "priority": 10,
                "match": {"modules_all": ["BE"], "keywords_any": ["nullable scalar"]},
                "hypothesis": {
                    "layer": "BE Scalar",
                    "confidence": "medium",
                    "reason": "Historical rule",
                    "required_next_evidence": ["targeted test"],
                    "suggested_context": [
                        "be/src/vec/functions/function.cpp",
                        "be/src/vec/functions/",
                        "be/test/vec/function/function_test.cpp",
                        "regression-test/suites/query_p0/test_scalar.groovy",
                    ],
                },
            }],
        }

    def test_v1_is_normalized_for_reading_without_editable_directories(self):
        normalized = localization_rules.normalize_v1(self.legacy_payload())
        self.assertEqual("cirrodata.localization-rules/v2", normalized["schema_version"])
        self.assertEqual("cirrodata.localization-rules/v1", normalized["source_schema_version"])
        rule = normalized["rules"][0]
        self.assertEqual(
            ["be/src/vec/functions/function.cpp"],
            [item["path"] for item in rule["production_candidates"]],
        )
        self.assertEqual(["be/src/vec/functions/"], rule["review_context"])
        self.assertEqual(
            [
                "be/test/vec/function/function_test.cpp",
                "regression-test/suites/query_p0/test_scalar.groovy",
            ],
            [item["path"] for item in rule["test_candidates"]],
        )
        self.assertEqual(
            ["be_incremental", "be_incremental"],
            [item["build_cost_class"] for item in rule["test_candidates"]],
        )

    def test_consumers_read_v1_but_current_rule_map_remains_v2(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rules.yaml"
            path.write_text(yaml.safe_dump(self.legacy_payload()), encoding="utf-8")
            context_pack.load_localization_rules.cache_clear()
            loaded = context_pack.load_localization_rules(path)
            self.assertEqual("read_only_v1", loaded["compatibility_mode"])
            with mock.patch.object(patch_planner, "LOCALIZATION_RULES", path):
                cause = patch_planner.knowledge_map_root_cause(
                    "bugfix", ["BE"], "nullable scalar returns wrong value"
                )
            self.assertIsNotNone(cause)
            self.assertEqual("legacy_scalar_semantics", cause.id)
        current = localization_rules.load(Path("knowledge-map/localization-rules.yaml"))
        self.assertEqual("cirrodata.localization-rules/v2", current["schema_version"])
        self.assertNotIn("compatibility_mode", current)

    def test_legacy_input_can_be_explicitly_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rules.yaml"
            path.write_text(yaml.safe_dump(self.legacy_payload()), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unsupported localization rules schema"):
                localization_rules.load(path, allow_legacy=False)

    def test_current_rules_expose_declarative_regression_authoring_policy(self):
        current = localization_rules.load(Path("knowledge-map/localization-rules.yaml"))
        modulo = next(rule for rule in current["rules"] if rule["id"] == "be_integer_modulo_boundary")
        self.assertEqual("modify_existing", modulo["regression_authoring"]["default_action"])

        plan = {"candidate_root_causes": [{"id": "be_integer_modulo_boundary"}]}
        contract = context_pack.localization_contract(plan)
        self.assertEqual(
            [{
                "rule_id": "be_integer_modulo_boundary", "requirement": "required",
                "default_action": "modify_existing", "golden_output": "auto",
            }],
            contract["regression_authoring"],
        )


if __name__ == "__main__":
    unittest.main()
