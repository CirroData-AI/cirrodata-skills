from __future__ import annotations

import unittest

from cirrodata_skills.scope_test_assessment import assess_scope_and_tests


def candidate(path, kind="source", evidence="function_definition", term="decimal_shift", direct=True):
    return {"path": path, "blob_id": "a" * 40, "kind": kind,
            "direct_term_matches": [term] if direct else [],
            "operation_evidence": {} if direct else {"score": 100},
            "symbol_evidence": [{"term": term, "kind": evidence, "line": 1, "confidence": "lexical_only"}]}


class ScopeTestAssessmentTest(unittest.TestCase):
    def assess(self, files, incomplete=False, sql=False):
        return assess_scope_and_tests(files, {"sql_context": sql}, incomplete=incomplete)

    def test_unique_definition_and_assertion_are_review_seeds_only(self):
        report = self.assess([candidate("src/Decimal.cpp"),
                              candidate("test/Decimal.cpp", "test", "assertion_reference")])
        self.assertEqual(["src/Decimal.cpp"], report["scope"]["minimum_review_files"])
        self.assertEqual(["test/Decimal.cpp"], report["tests"]["minimum_review_tests"])
        self.assertEqual("review_only", report["authority"])
        self.assertEqual("unreviewed", report["scope"]["scope_completeness"])
        self.assertEqual("unreviewed", report["tests"]["assertion_coverage"])
        self.assertFalse(report["tests"]["automatic_waiver"])

    def test_ambiguous_owners_never_expand_scope(self):
        report = self.assess([candidate("src/A.cpp"), candidate("src/B.cpp")])
        self.assertEqual("ambiguous", report["scope"]["decision"])
        self.assertEqual([], report["scope"]["minimum_review_files"])
        self.assertEqual("scope_blocked", report["tests"]["decision"])

    def test_incomplete_search_cannot_claim_unique_owner(self):
        report = self.assess([candidate("src/A.cpp")], incomplete=True)
        self.assertEqual("evidence_required", report["scope"]["decision"])
        self.assertEqual([], report["scope"]["minimum_review_files"])

    def test_direct_definition_precedes_semantic_peer_but_not_other_direct_owner(self):
        files = [candidate("src/Explicit.cpp"), candidate("src/Generic.cpp", direct=False)]
        self.assertEqual(["src/Explicit.cpp"], self.assess(files)["scope"]["minimum_review_files"])
        files.append(candidate("src/Other.cpp"))
        self.assertEqual("ambiguous", self.assess(files)["scope"]["decision"])

    def test_references_forward_declarations_and_comments_are_not_owners(self):
        for kind in ("code_reference", "type_declaration", "comment_reference", "string_reference"):
            with self.subTest(kind=kind):
                self.assertEqual("evidence_required", self.assess([candidate("src/A.cpp", evidence=kind)])["scope"]["decision"])

    def test_equal_tests_require_selection_not_alphabetic_fallback(self):
        report = self.assess([candidate("src/A.cpp"), candidate("test/A.cpp", "test", "assertion_reference"),
                              candidate("test/B.cpp", "test", "assertion_reference")])
        self.assertEqual("human_selection_required", report["tests"]["decision"])
        self.assertEqual([], report["tests"]["minimum_review_tests"])

    def test_unrelated_assertions_and_plain_references_do_not_become_required(self):
        report = self.assess([candidate("src/A.cpp"), candidate("test/A.cpp", "test", "code_reference"),
                              candidate("test/B.cpp", "test", "assertion_reference", term="other")])
        self.assertEqual("assertion_evidence_required", report["tests"]["decision"])
        self.assertEqual([], report["tests"]["minimum_review_tests"])

    def test_sql_still_requires_regression_and_golden_evidence(self):
        report = self.assess([candidate("src/A.cpp"), candidate("test/A.cpp", "test", "assertion_reference")], sql=True)
        self.assertEqual("assertion_and_golden_binding_required", report["tests"]["sql_regression"])
        self.assertEqual("review_existing_assertions_before_authoring", report["tests"]["authoring_decision"])

    def test_java_type_family_uses_definition_not_imports(self):
        report = self.assess([candidate("src/CheckInputType.java", evidence="type_definition", term="CheckInputType"),
                              candidate("src/Caller.java", evidence="dependency_reference", term="CheckInputType"),
                              candidate("test/AnalysisTest.java", "test", "assertion_reference", term="CheckInputType")])
        self.assertEqual(["src/CheckInputType.java"], report["scope"]["minimum_review_files"])
        self.assertEqual(["test/AnalysisTest.java"], report["tests"]["minimum_review_tests"])


if __name__ == "__main__":
    unittest.main()
