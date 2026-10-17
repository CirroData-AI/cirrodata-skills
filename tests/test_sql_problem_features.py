from __future__ import annotations

import unittest
from pathlib import Path

import yaml
import jsonschema
import json

from cirrodata_skills.localization_investigation import identifier_terms
from cirrodata_skills.sql_problem_features import project_problem, identifier_parts
from cirrodata_skills.semantic_retrieval import operation_candidates
from cirrodata_skills.source_clues import operation_symbols

ROOT = Path(__file__).resolve().parents[1]
POLICY = yaml.safe_load((ROOT / "knowledge-map/investigation-semantics.yaml").read_text())


class SqlProblemFeaturesTest(unittest.TestCase):
    def features(self, query: str) -> dict:
        return project_problem(query, POLICY, identifier_terms(query))

    def test_nested_numeric_and_string_conversion_share_operation_not_paths(self):
        for query, types in (
            ("literal differs from column: SELECT CAST(CAST(1e38 AS DOUBLE) AS LARGEINT) FROM t", ["double", "largeint"]),
            ("SELECT CAST(raw_value AS DECIMAL(18,4)) FROM t", ["decimal"]),
        ):
            with self.subTest(query=query):
                features = self.features(query)
                self.assertEqual("type_conversion", features["operations"][0]["id"])
                self.assertEqual(types, features["conversion_target_types"])
                self.assertEqual([], features["direct_terms"])
                self.assertFalse(any("path" in key for key in features["operations"][0]))

    def test_ddl_config_aliases_and_strings_are_not_native_symbol_queries(self):
        query = ("CREATE TABLE sample_table(raw_value VARCHAR(20), n INT, INDEX idx_name(raw_value)) "
                 "DISTRIBUTED BY HASH(n) PROPERTIES('replication_num'='1'); "
                 "SET enable_sql_cache=false; SELECT CAST(raw_value AS DOUBLE) AS via_double FROM sample_table;")
        features = self.features(query)
        self.assertEqual([], features["direct_terms"])
        self.assertNotIn("idx_name", features["function_calls"])
        self.assertIn("enable_sql_cache", features["excluded_background_identifiers"])
        self.assertEqual([], self.features("SELECT 'CheckInputType CAST(x AS DOUBLE)' FROM t")["direct_terms"])

    def test_real_sql_function_and_explicit_source_symbol_remain_searchable(self):
        features = self.features("CheckInputType fails SELECT custom_nullable_value(x) FROM t")
        self.assertEqual(["CheckInputType", "custom_nullable_value"], features["direct_terms"])
        self.assertEqual([], features["operations"])

    def test_comments_and_substrings_do_not_activate_conversion(self):
        for query in ("SELECT broadcast_value(x) FROM t", "SELECT cast_result FROM t", "-- CAST(x AS DOUBLE)\nSELECT x FROM t"):
            self.assertEqual([], self.features(query)["operations"])
        self.assertEqual([], self.features("SELECT CAST(someAS DOUBLE) FROM t")["conversion_target_types"])

    def test_operation_candidates_require_text_or_filename_evidence_and_respect_budget(self):
        features = self.features("literal differs: SELECT CAST(x AS DOUBLE) FROM t")
        lookup = {"cast": {"src/ValueLiteral.java", "src/Transport.java"}, "convert": set(),
                  "double": {"src/ValueLiteral.java"}}
        observed = []

        def search(term):
            observed.append(term)
            return lookup.get(term, set())

        proposals, probes = operation_candidates(features, search, budget=3)
        self.assertIn("src/ValueLiteral.java", proposals)
        self.assertNotIn("src/Transport.java", proposals)
        self.assertEqual(3, len(probes))
        self.assertEqual(3, len(observed))
        proposals, probes = operation_candidates(features, search, budget=0)
        self.assertEqual({}, proposals)
        self.assertEqual([], probes)

    def test_native_symbols_are_discovered_not_fixed_and_ignore_broadcast(self):
        text = "long uncheckedCastTo(int n) { return n; }\nlong broadcastValue(int n) { return n; }\n// convertHidden(x)"
        self.assertEqual(["uncheckedCastTo"], operation_symbols(text, ["cast", "convert"]))
        self.assertEqual({"fractional", "literal"}, identifier_parts("FractionalLiteral"))

    def test_policy_contract_rejects_issue_or_source_path_routing(self):
        schema = json.loads((ROOT / "schemas/investigation-semantics.schema.json").read_text())
        jsonschema.Draft202012Validator(schema).validate(POLICY)
        bad = {**POLICY, "issue_paths": {"12345": "src/Fix.cpp"}}
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.Draft202012Validator(schema).validate(bad)

    def test_ddl_hash_and_range_do_not_suppress_scalar_functions(self):
        ddl = self.features("CREATE TABLE t(k INT) PARTITION BY RANGE(k) () DISTRIBUTED BY HASH(k)")
        self.assertEqual([], ddl["function_calls"])
        scalar = self.features("SELECT HASH(k), IF(k>0,1,0), f(k), RANGE(k) FROM t")
        self.assertEqual(["f", "hash", "if", "range"], scalar["function_calls"])
