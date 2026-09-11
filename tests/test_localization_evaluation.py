import tempfile
import unittest
from pathlib import Path

import yaml

from scripts import evaluate_localization


class LocalizationEvaluationTest(unittest.TestCase):
    def test_checked_in_dataset_records_irreversible_contamination_tiers(self) -> None:
        root = Path(__file__).resolve().parents[1]
        dataset = yaml.safe_load(
            (root / "evaluation/datasets/regression-v1/dataset.yaml").read_text(encoding="utf-8")
        )
        tiers = {item["case_id"]: item["tier"] for item in dataset["cases"]}
        self.assertEqual("regression", tiers["issue-51062-modulo-boundary"])
        self.assertEqual("regression", tiers["issue-50939-numeric-date-cast"])
        contaminated = {item["case_id"]: item["tier"] for item in dataset["contaminated_source_cases"]}
        self.assertEqual("development", contaminated["issue-51168-create-view-analysis"])
        self.assertEqual("development", contaminated["issue-51188-mysql-local-infile"])
        self.assertNotIn("held_out", contaminated.values())

    @property
    def root(self) -> Path:
        return Path(__file__).resolve().parents[1]

    def test_frozen_051_baseline_records_known_test_selection_gap(self):
        dataset = self.root / "evaluation/datasets/regression-v1/dataset.yaml"
        predictions = self.root / "evaluation/baselines/0.5.1/predictions"
        labels = dataset.parent / "labels"
        report = evaluate_localization.evaluate(
            dataset,
            predictions,
            labels,
            source_root=self.root,
            require_acceptance=False,
        )
        self.assertEqual("evaluated", report["status"])
        self.assertEqual([], report["errors"])
        self.assertEqual(1.0, report["metrics"]["root_cause_group_recall"])
        self.assertEqual(0, report["metrics"]["unrelated_allowed_files"])
        self.assertEqual(0.5, report["metrics"]["required_tests_exact_rate"])
        self.assertEqual(0, report["metrics"]["context_bytes_recorded_cases"])

    def test_regression_dataset_cannot_masquerade_as_held_out_acceptance(self):
        dataset = self.root / "evaluation/datasets/regression-v1/dataset.yaml"
        report = evaluate_localization.evaluate(
            dataset,
            self.root / "evaluation/baselines/0.5.1/predictions",
            dataset.parent / "labels",
            source_root=self.root,
            require_acceptance=True,
        )
        self.assertEqual("blocked", report["status"])
        self.assertTrue(any("held-out acceptance" in error for error in report["errors"]))

    def test_source_provenance_hash_is_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact = root / "manifest.json"
            artifact.write_text("{}\n", encoding="utf-8")
            errors = evaluate_localization.validate_source_artifacts(
                "case-1",
                {"source_artifacts": [{"path": "manifest.json", "sha256": "0" * 64}]},
                root,
            )
            self.assertEqual(["case-1: source artifact SHA-256 mismatch: manifest.json"], errors)

    def test_empty_denominator_does_not_create_false_perfect_score(self):
        self.assertEqual(0.0, evaluate_localization.ratio(0, 0))


if __name__ == "__main__":
    unittest.main()
