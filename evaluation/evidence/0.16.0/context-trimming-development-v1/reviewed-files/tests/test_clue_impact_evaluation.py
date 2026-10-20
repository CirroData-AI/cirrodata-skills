import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "evaluation/clue-impact-v1"
SPEC = importlib.util.spec_from_file_location("controlled_clue_comparison", DIRECTORY / "evaluate.py")
comparison = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(comparison)


class ClueImpactEvaluationTest(unittest.TestCase):
    def test_unbound_public_wrapper_keeps_report_in_caller_workspace(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            env = dict(os.environ, CIRRODATA_SKILLS_ROOT=str(ROOT))
            # This is a separate caller invocation, not a recursive Make job.
            # Parent test-run output overrides must not retarget its report.
            for name in ("MAKEFLAGS", "MFLAGS", "MAKEOVERRIDES", "CIRRODATA_WORKSPACE", "CLUE_IMPACT_REPORT"):
                env.pop(name, None)
            result = subprocess.run([sys.executable, "-m", "cirrodata_skills.cli", "make", "--workspace", str(workspace),
                                     "evaluate-clue-impact"], cwd=ROOT, env=env, capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            report = json.loads((workspace / "evaluation/clue-impact-current.json").read_text())
            self.assertEqual("passed", report["status"])
            self.assertFalse(report["authorization_evaluated"])

    def run_comparison(self, dataset=None, labels=None):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            data_path = directory / "dataset.yaml"
            labels_path = directory / "labels.yaml"
            data_path.write_text(yaml.safe_dump(dataset or yaml.safe_load((DIRECTORY / "dataset.yaml").read_text())))
            labels_path.write_text(yaml.safe_dump(labels or yaml.safe_load((DIRECTORY / "labels.yaml").read_text())))
            return comparison.evaluate(ROOT, data_path, labels_path)

    def test_two_families_four_clues_and_generic_include_counterexamples(self):
        report = self.run_comparison()
        self.assertEqual("passed", report["status"])
        self.assertEqual((2, 8, 2), (report["families"], report["primary_observations"], report["counterexamples"]))
        self.assertEqual("after_all_predictions_frozen", report["label_loading_order"])
        self.assertFalse(report["automatic_mutation_authorized"])
        self.assertFalse(report["independent_held_out"])
        self.assertFalse(report["authorization_evaluated"])
        self.assertEqual([], report["allowed_files"])
        metrics = {(item["family"], item["variant"]): item for item in report["metrics"]}
        for family in ("fe-scope-binding", "be-nullable-scalar"):
            self.assertEqual(1, metrics[family, "exact_diagnostic"]["owner_rank"])
            self.assertEqual(1, metrics[family, "sql_function"]["owner_rank"])
            self.assertEqual("ambiguous", metrics[family, "generic_terms"]["ranking_decision"])
            self.assertEqual([], metrics[family, "generic_include_counterexample"]["include_added"])
        self.assertEqual(["be/src/common/operation_policy.h"], metrics["be-nullable-scalar", "include_expansion"]["include_added"])
        self.assertEqual([], metrics["fe-scope-binding", "include_expansion"]["include_added"])
        self.assertTrue(all(row["context_files"] <= 11 and row["context_bytes"] <= 262144 for row in report["metrics"]))

    def test_changed_expectation_fails_without_changing_predictions(self):
        baseline = self.run_comparison()
        labels = yaml.safe_load((DIRECTORY / "labels.yaml").read_text())
        labels["families"]["be-nullable-scalar"]["owner"] = "be/src/comments/example.cpp"
        wrong = self.run_comparison(labels=labels)
        self.assertEqual("failed", wrong["status"])
        self.assertEqual(baseline["predictions_sha256"], wrong["predictions_sha256"])

    def test_include_does_not_duplicate_a_header_already_in_the_context(self):
        dataset = yaml.safe_load((DIRECTORY / "dataset.yaml").read_text())
        family = dataset["families"][1]
        family["background_terms"] = []
        header = next(item for item in family["files"] if item["path"] == "be/src/common/operation_policy.h")
        header["content"] = "// nullable_adjust(x)\n" + header["content"]
        report = self.run_comparison(dataset=dataset)
        self.assertEqual("passed", report["status"])
        metric = next(item for item in report["metrics"] if item["family"] == family["id"] and item["variant"] == "include_expansion")
        self.assertEqual([], metric["include_added"])

    def test_unsafe_paths_budget_growth_and_scope_override_are_rejected(self):
        original = yaml.safe_load((DIRECTORY / "dataset.yaml").read_text())
        mutations = (lambda data: data["families"][0]["files"][0].update(path="../escape.java"),
                     lambda data: data["budget"].update(max_files=12),
                     lambda data: data["families"][0].update(allowed_files=["fake.cpp"]),
                     lambda data: data["families"][0]["files"].append(data["families"][0]["files"][0]),
                     lambda data: data["families"][0]["files"][0].update(content="x" * 65537))
        for mutate in mutations:
            dataset = json.loads(json.dumps(original))
            mutate(dataset)
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                self.run_comparison(dataset=dataset)

    def test_fixed_dataset_produces_deterministic_rankings_and_does_not_change_files(self):
        before = {name: (DIRECTORY / name).read_bytes() for name in ("dataset.yaml", "labels.yaml")}
        first = self.run_comparison()
        second = self.run_comparison()
        self.assertEqual(first["predictions"], second["predictions"])
        self.assertEqual(first["metrics"], second["metrics"])
        self.assertEqual(before, {name: (DIRECTORY / name).read_bytes() for name in before})


if __name__ == "__main__":
    unittest.main()
