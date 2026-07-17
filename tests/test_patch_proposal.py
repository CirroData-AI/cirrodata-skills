from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import patch_proposal


class PatchProposalTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.patch = Path(self.temp.name) / "candidate.patch"
        self.patch.write_text("diff --git a/be/src/a.cpp b/be/src/a.cpp\n", encoding="utf-8")
        self.manifest = {
            "allowed_files": ["be/src/a.cpp"],
            "allowed_test_files": [],
            "required_tests": ["regression-test/suites/a.groovy"],
        }

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_complete_proposal_is_ready(self) -> None:
        draft = {
            "root_cause": "empty input bypasses element emission",
            "modifications": [{"path": "be/src/a.cpp", "intent": "emit the semantic empty element"}],
            "semantic_change": {"before": "returns []", "after": "returns [empty]", "invariants": ["null unchanged"]},
            "expected_tests": ["regression-test/suites/a.groovy"],
        }
        report = patch_proposal.build_proposal(draft, self.manifest, self.patch)
        self.assertEqual("ready_for_review", report["status"], report)

    def test_missing_intent_and_test_mismatch_are_blocked(self) -> None:
        draft = {"root_cause": "cause", "modifications": [], "semantic_change": {"before": "a", "after": "b"}, "expected_tests": []}
        report = patch_proposal.build_proposal(draft, self.manifest, self.patch)
        self.assertEqual("blocked", report["status"])
        self.assertTrue(any("missing per-file intent" in item for item in report["blockers"]))
        self.assertTrue(any("expected_tests" in item for item in report["blockers"]))


if __name__ == "__main__":
    unittest.main()
