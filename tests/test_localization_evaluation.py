import tempfile
import unittest
from pathlib import Path

import yaml

from scripts import evaluate_localization


class LocalizationEvaluationTest(unittest.TestCase):
    def test_case_catalog_separates_metric_members_from_record_only_cases(self) -> None:
        root = Path(__file__).resolve().parents[1]
        catalog = yaml.safe_load((root / "examples/case-catalog.yaml").read_text(encoding="utf-8"))
        roles = {item["case_id"]: item["evaluation_role"] for item in catalog["cases"]}
        self.assertEqual("cohort_member", roles["issue-51062-modulo-boundary"])
        self.assertEqual("cohort_member", roles["issue-50939-numeric-date-cast"])
        self.assertEqual("cohort_member", roles["issue-66419-mysql-load-reserved-identifier"])
        self.assertEqual("record_only", roles["issue-51204-local-load-string-length"])
        dataset = yaml.safe_load((root / "evaluation/datasets/regression-v1/dataset.yaml").read_text(encoding="utf-8"))
        self.assertEqual(len(catalog["cases"]), len(roles), "case IDs must remain unique")
        self.assertEqual({item["case_id"] for item in dataset["cases"]},
                         {case_id for case_id, role in roles.items() if role == "cohort_member"})
        self.assertEqual(9, sum(role == "cohort_member" for role in roles.values()))
        self.assertEqual({"issue-51000-window-expression-sort", "issue-51001-add-months-null-expression",
                          "issue-51204-local-load-string-length", "development-68716-41-v6",
                          "development-69490-41-v4"},
                         {case_id for case_id, role in roles.items() if role == "record_only"})

    def test_v017_record_only_cases_preserve_distinct_verified_and_blocked_outcomes(self) -> None:
        catalog = yaml.safe_load((self.root / "examples/case-catalog.yaml").read_text(encoding="utf-8"))
        dataset = yaml.safe_load((self.root / "evaluation/datasets/regression-v1/dataset.yaml").read_text(encoding="utf-8"))
        metric_ids = {item["case_id"] for item in dataset["cases"]}
        cases = {item["case_id"]: item for item in catalog["cases"]}
        expected = {"development-68716-41-v6": "issue_verified",
                    "development-69490-41-v4": "baseline_inapplicable_blocked"}
        for case_id, outcome in expected.items():
            with self.subTest(case_id=case_id):
                self.assertEqual("record_only", cases[case_id]["evaluation_role"])
                self.assertEqual(outcome, cases[case_id]["outcome"])
                self.assertNotIn(case_id, metric_ids)
                self.assertNotIn("evaluation_cohort", cases[case_id])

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
        self.assertEqual("development", contaminated["issue-66419-mysql-load-reserved-identifier"])
        self.assertEqual(7, len(contaminated))
        self.assertNotIn("held_out", contaminated.values())

    def test_development_cohort_covers_every_frozen_domain(self) -> None:
        dataset = yaml.safe_load(
            (self.root / "evaluation/datasets/regression-v1/dataset.yaml").read_text(encoding="utf-8")
        )
        results = []
        for item in dataset["cases"]:
            label = yaml.safe_load(
                (self.root / "evaluation/datasets/regression-v1/labels" / item["label"]).read_text(
                    encoding="utf-8"
                )
            )
            results.append({
                "split": item["split"],
                "evaluation_domains": label["expected_domain"]["evaluation_domains"],
            })
        self.assertEqual([], evaluate_localization.development_cohort_errors(dataset, results))

    def test_development_cohort_rejects_missing_domain(self) -> None:
        dataset = {"development_policy": {"required_cases": 1, "required_domains": ["load"]}}
        errors = evaluate_localization.development_cohort_errors(
            dataset,
            [{"split": "development", "evaluation_domains": ["be_vectorized"]}],
        )
        self.assertEqual(["development cohort is missing required domains: load"], errors)

    @property
    def root(self) -> Path:
        return Path(__file__).resolve().parents[1]

    def test_frozen_051_baseline_records_known_test_selection_gap(self):
        dataset = self.root / "evaluation/baselines/0.5.1/dataset.yaml"
        predictions = self.root / "evaluation/baselines/0.5.1/predictions"
        labels = self.root / "evaluation/datasets/regression-v1/labels"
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
        dataset = self.root / "evaluation/baselines/0.5.1/dataset.yaml"
        report = evaluate_localization.evaluate(
            dataset,
            self.root / "evaluation/baselines/0.5.1/predictions",
            self.root / "evaluation/datasets/regression-v1/labels",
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

    def test_mixed_replay_provenance_is_rejected(self):
        errors = evaluate_localization.generation_consistency_errors({
            "control_plane_commits": ["a" * 40],
            "control_plane_state_sha256": ["b" * 64],
            "localization_rules_sha256": ["c" * 64, "d" * 64],
            "generator_versions": ["v1"],
        })
        self.assertEqual(1, len(errors))
        self.assertIn("mixed localization_rules_sha256", errors[0])


if __name__ == "__main__":
    unittest.main()
