from __future__ import annotations

import unittest

from scripts import candidate_failure_contract as contract


class CandidateFailureContractTest(unittest.TestCase):
    def test_categories_distinguish_candidate_failure_domains(self) -> None:
        expected = {
            "manifest_scope_violation": "localization_error",
            "semantic_contract_incomplete": "semantic_incomplete",
            "required_test_uncovered": "test_coverage_missing",
            "patch_apply_check_failed": "patch_apply_or_compile_issue",
            "compile_error": "patch_apply_or_compile_issue",
            "environment_blocked": "environment_issue",
            "attempt_manifest_drift": "contract_or_policy_violation",
        }
        self.assertEqual(
            expected,
            {code: contract.category_for_code(code) for code in expected},
        )

    def test_only_candidate_artifact_failures_are_repairable(self) -> None:
        repairable = [
            contract.blocker_detail("semantic_contract_incomplete", "missing after"),
            contract.blocker_detail("required_test_uncovered", "missing test"),
            contract.blocker_detail("patch_apply_check_failed", "does not apply"),
        ]
        self.assertTrue(contract.repair_eligible(repairable))
        self.assertFalse(contract.repair_eligible([
            contract.blocker_detail("manifest_scope_violation", "wrong file"),
        ]))
        self.assertFalse(contract.repair_eligible([
            contract.blocker_detail("compile_error", "compiler rejected patch"),
        ]))
        self.assertFalse(contract.repair_eligible([
            contract.blocker_detail("environment_blocked", "JDK missing"),
        ]))

    def test_category_is_authoritative_over_claimed_repairability(self) -> None:
        detail = contract.normalize_detail({
            "code": "attempt_manifest_drift",
            "failure_category": "contract_or_policy_violation",
            "classification": "repairable",
            "message": "manifest changed",
        })
        self.assertEqual("terminal", detail["classification"])

    def test_summary_is_explicitly_pre_execution(self) -> None:
        summary = contract.failure_summary([
            contract.blocker_detail("required_test_uncovered", "missing test"),
            contract.blocker_detail("semantic_contract_incomplete", "missing semantic"),
        ])
        self.assertEqual("pre_execution", summary["phase"])
        self.assertEqual("semantic_incomplete", summary["dominant_category"])
        self.assertTrue(summary["repair_eligible"])


if __name__ == "__main__":
    unittest.main()
