from __future__ import annotations

import unittest

from cirrodata_skills.source_clues import source_clues, clue_strength


class SourceCluesTest(unittest.TestCase):
    def test_bare_same_named_variable_or_assertion_message_is_not_callable_evidence(self):
        for text in ('EXPECT_EQ(mod, 1);', 'assert(mod == 1);', 'EXPECT_EQ(1, 1) << "mod";'):
            with self.subTest(text=text):
                clues = source_clues(text, ['mod'], test=True)
                self.assertFalse(any(c['kind'] == 'assertion_reference' for c in clues))
        for text in ('EXPECT_EQ(mod(1, 2), 1);', 'EXPECT_EQ(NumberTraits::apply(1, 2), 1);'):
            term = 'NumberTraits' if 'NumberTraits' in text else 'mod'
            self.assertTrue(any(c['kind'] == 'assertion_reference' for c in source_clues(text, [term], test=True)))

    def test_function_definition_and_type_definition_are_lexical_evidence(self):
        for text, term, expected in (
            ("int decimal_shift(int n) { return n; }", "decimal_shift", "function_definition"),
            ("public final class CheckInputType { }", "CheckInputType", "type_definition"),
            ("public static long evaluateValue(long n) throws Exception { return n; }", "evaluateValue", "function_definition"),
        ):
            with self.subTest(term=term):
                clues = source_clues(text, [term], test=False)
                self.assertEqual(expected, clues[0]["kind"])
                self.assertEqual("lexical_only", clues[0]["confidence"])

    def test_comments_and_strings_cannot_forge_definitions(self):
        text = '// class CheckInputType {}\nString example = "class CheckInputType {}";\n'
        clues = source_clues(text, ["CheckInputType"], test=False)
        self.assertEqual({"comment_reference", "string_reference"}, {item["kind"] for item in clues})
        self.assertLess(clue_strength(clues), 5)

    def test_forward_declaration_is_not_an_implementation_definition(self):
        clues = source_clues("class CheckInputType;\nclass Unrelated {}", ["CheckInputType"], test=False)
        self.assertEqual("type_declaration", clues[0]["kind"])
        self.assertLess(clue_strength(clues), 5)
        clues = source_clues("template <class CheckInputType> void f() {}", ["CheckInputType"], test=False)
        self.assertFalse(any(item["kind"] == "type_definition" for item in clues))

    def test_assertion_reference_is_same_line_only_and_not_coverage(self):
        clues = source_clues("EXPECT_EQ(decimal_shift(1), 1);\nrun(decimal_shift(2));", ["decimal_shift"], test=True)
        self.assertEqual(["assertion_reference", "code_reference"], [item["kind"] for item in clues])
        self.assertTrue(all(item["confidence"] == "lexical_only" for item in clues))

    def test_import_and_include_are_dependency_references_not_definitions(self):
        for text in ('#include "CheckInputType.h"', 'import example.CheckInputType;'):
            clues = source_clues(text, ["CheckInputType"], test=False)
            self.assertEqual("dependency_reference", clues[0]["kind"])

    def test_java_import_does_not_consume_following_same_line_code(self):
        text='import shared.Widget; class User { void use() { Widget.run(); } }'
        clues=source_clues(text,['Widget'],test=False)
        self.assertEqual({'dependency_reference','code_reference'},{c['kind'] for c in clues})
        body=source_clues('import shared.Guard; class Web { int read() { return 0; } }',['read'],test=False)
        self.assertEqual('code_reference',body[0]['kind'])

    def test_line_numbers_survive_multiline_comment_masking(self):
        clues = source_clues("/* CheckInputType\nclass CheckInputType {} */\nclass CheckInputType {}", ["CheckInputType"], test=False)
        self.assertEqual("type_definition", clues[0]["kind"])
        self.assertEqual(3, clues[0]["line"])

    def test_sql_comment_mode_does_not_treat_cpp_decrement_as_comment(self):
        clues = source_clues("-- decimal_shift(0)\nSELECT decimal_shift(1);", ["decimal_shift"], test=True, sql=True)
        self.assertEqual({"comment_reference", "code_reference"}, {item["kind"] for item in clues})
        clues = source_clues("i--; decimal_shift(1);", ["decimal_shift"], test=False)
        self.assertEqual("code_reference", clues[0]["kind"])
