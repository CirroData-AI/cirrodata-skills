from __future__ import annotations

import unittest
from pathlib import Path

import yaml

from scripts import compare_localization_reports, generate_localization_predictions


ROOT = Path(__file__).resolve().parents[1]


class LocalizationNonRegressionTest(unittest.TestCase):
    def report(self, recalled: bool, unrelated: list[str]) -> dict:
        return {
            "schema_version": "cirrodata.localization-evaluation-report/v1",
            "status": "evaluated",
            "dataset_id": "development-v1",
            "errors": [],
            "metrics": {
                "root_cause_group_recall": 1.0 if recalled else 0.0,
                "unrelated_allowed_files": len(unrelated),
            },
            "provenance": {
                "control_plane_commits": ["a" * 40],
                "localization_rules_sha256": ["b" * 64],
                "dataset_sha256": "c" * 64,
                "repository": {"project": "apache/doris", "base_ref": "d" * 40},
            },
            "case_results": [
                {
                    "case_id": "case-1",
                    "root_cause_group_recalled": recalled,
                    "unrelated_allowed_files": unrelated,
                }
            ],
        }

    def test_comparison_accepts_equal_or_better_localization(self) -> None:
        self.assertEqual([], compare_localization_reports.compare(self.report(True, []), self.report(True, [])))

    def test_comparison_rejects_per_case_recall_and_scope_regressions(self) -> None:
        errors = compare_localization_reports.compare(self.report(True, []), self.report(False, ["extra.cpp"]))
        self.assertIn("case-1: root-cause group recall regressed", errors)
        self.assertIn("case-1: unrelated allowed files increased from 0 to 1", errors)
        self.assertIn("cohort root_cause_group_recall regressed", errors)
        self.assertIn("cohort unrelated_allowed_files increased", errors)

    def test_comparison_rejects_blocked_or_replaced_cohort(self) -> None:
        baseline = self.report(True, [])
        current = self.report(True, [])
        current["status"] = "blocked"
        current["errors"] = ["missing required domain"]
        current["dataset_id"] = "replacement-v2"
        current["case_results"].append({
            "case_id": "case-2",
            "root_cause_group_recalled": True,
            "unrelated_allowed_files": [],
        })
        errors = compare_localization_reports.compare(baseline, current)
        self.assertIn("current evaluation report is not successful", errors)
        self.assertIn("baseline and current reports use different dataset_id values", errors)
        self.assertIn("current report contains cases outside the frozen baseline: case-2", errors)

    def test_current_prediction_is_generated_from_input_and_rules(self) -> None:
        input_path = ROOT / "evaluation/datasets/regression-v1/inputs/issue-51062-modulo-boundary.yaml"
        value = yaml.safe_load(input_path.read_text(encoding="utf-8"))
        prediction = generate_localization_predictions.predict(
            "issue-51062-modulo-boundary",
            value,
            root=ROOT,
            repository={"project": "apache/doris", "base_ref": "frozen-ref"},
        )
        self.assertEqual("current_label_blind_routing_replay", prediction["prediction_kind"])
        self.assertFalse(prediction["source_policy"]["labels_read_before_prediction"])
        self.assertEqual(["be_integer_modulo_boundary"], prediction["generation"]["selected_rule_ids"])
        self.assertIn("be/src/vec/functions/modulo.cpp", prediction["manifest"]["allowed_files"])
        self.assertEqual("frozen-ref", prediction["generation"]["repository"]["base_ref"])

    def test_prediction_requires_explicit_task_type(self) -> None:
        value = {
            "schema_version": "cirrodata.localization-input/v1",
            "case_id": "case-1",
            "description": "wrong result",
            "reproduction": {"sql": "select 1"},
            "source_policy": {"labels_available": False, "historical_patch_available": False},
        }
        with self.assertRaisesRegex(ValueError, "task_type"):
            generate_localization_predictions.predict("case-1", value, root=ROOT)


if __name__ == "__main__":
    unittest.main()
