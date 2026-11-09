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
    def test_argument_conversion_retained_but_does_not_preempt_outer_function(self):
        for function in ('remainder_value', 'custom_nullable_value'):
            sql = f'SELECT {function}(CAST(x AS INT), CAST(-1 AS TINYINT));'
            features = project_problem(sql, POLICY, [], sql_text=sql, focus_text='Wrong boundary result')
            operation = features['operations'][0]
            self.assertEqual([function], features['function_calls'])
            self.assertEqual(['int', 'tinyint'], features['conversion_target_types'])
            self.assertEqual(1, operation['retrieval_priority'])
            self.assertEqual([function], operation['argument_parent_calls'])

    def test_main_explicit_or_unknown_conversion_is_not_demoted(self):
        for sql, focus in (
            ('SELECT CAST(CAST(x AS INT) AS DOUBLE);', 'Wrong result'),
            ('SELECT custom_value(CAST(x AS INT)), CAST(y AS INT);', 'Wrong result'),
            ('SELECT custom_value(CAST(x AS INT));', 'CAST returns the wrong type'),
            ('SELECT custom_value(CAST(x AS INT);', 'Wrong result'),
        ):
            with self.subTest(sql=sql, focus=focus):
                operation = project_problem(sql, POLICY, [], sql_text=sql, focus_text=focus)['operations'][0]
                self.assertEqual(0, operation['retrieval_priority'])

    def test_optional_qualified_object_column_lists_are_not_function_calls(self):
        for sql in ('CREATE TABLE IF NOT EXISTS db.sample_table(k INT);',
                    'CREATE TABLE IF NOT EXISTS `db`.`sample_table`(k INT);',
                    'CREATE TABLE db.sample_table(k INT);',
                    'INSERT INTO db.sample_table(k) VALUES(1);'):
            with self.subTest(sql=sql):
                self.assertNotIn('sample_table', self.features(sql)['function_calls'])
        actual = self.features('SELECT sample_table(k) FROM db.t;')
        self.assertIn('sample_table', actual['function_calls'])
        self.assertIn('sample_table', self.features('SELECT * FROM sample_table(k);')['function_calls'])

    def test_setup_priority_is_description_bound_and_never_discards_ddl(self):
        sql = 'CREATE TABLE t(c DOUBLE) DISTRIBUTED BY HASH(c); SELECT CAST(c AS BOOLEAN) FROM t;'
        def priorities(description):
            return {r['id']: r['retrieval_priority'] for r in
                    project_problem(description + '\n' + sql, POLICY, [], sql_text=sql,
                                    focus_text=description)['operations']}
        self.assertEqual({'type_conversion': 0, 'distribution_definition': 1},
                         priorities('DOUBLE literal casts disagree with column casts'))
        self.assertEqual({'type_conversion': 0, 'distribution_definition': 0},
                         priorities('CREATE TABLE accepts an unsupported distribution key'))
        self.assertEqual({'type_conversion': 0, 'distribution_definition': 0}, priorities('Wrong result'))
        only_ddl = project_problem('CREATE TABLE has a bug', POLICY, [],
            sql_text='CREATE TABLE t(k INT) DISTRIBUTED BY HASH(k);', focus_text='CREATE TABLE has a bug')
        self.assertEqual(0, only_ddl['operations'][0]['retrieval_priority'])

    def test_domain_word_only_does_not_identify_specific_local_protocol(self):
        features = self.features("LOAD DATA LOCAL INFILE '/tmp/input' INTO TABLE t;")
        lookup = {'load': {'src/BackendLoadStatistic.java', 'src/LocalLoad.java', 'src/MysqlLoad.java'},
                  'column': set(), 'packet': set()}
        proposals, _ = operation_candidates(features, lambda term: lookup.get(term, set()), budget=3)
        self.assertNotIn('src/BackendLoadStatistic.java', proposals)
        self.assertIn('src/LocalLoad.java', proposals)
        self.assertIn('src/MysqlLoad.java', proposals)

    def test_by_before_parenthesized_sql_list_is_not_a_function(self):
        for sql in ("LOAD DATA LOCAL INFILE '/tmp/data.csv' INTO TABLE t LINES TERMINATED BY '\\n' (id,name);",
                    "SELECT value FROM t ORDER BY (value);",
                    "SELECT value FROM t GROUP BY (value);"):
            with self.subTest(sql=sql):
                self.assertNotIn('by', self.features(sql)['function_calls'])
                self.assertNotIn('by', self.features(sql)['direct_terms'])
        self.assertIn('nearby', self.features('SELECT nearby(value) FROM t;')['function_calls'])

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

    def test_version_prose_outside_statements_is_not_a_callable(self):
        features = self.features('Version master (reported); SELECT custom_value(x) FROM t; expected consistent (reported)')
        self.assertEqual(['custom_value'], features['function_calls'])
        self.assertNotIn('master', features['direct_terms'])
        self.assertNotIn('consistent', features['direct_terms'])
        self.assertEqual(['master'], self.features('SELECT master(x) FROM t')['function_calls'])

    def test_explicit_sql_ignores_description_calls_but_keeps_sql_comments_separate(self):
        sql = '-- note(ignored)\nSELECT substring_index(s, d, -1) FROM t;'
        features = project_problem('Version release(candidate) has a mismatch', POLICY, [], sql_text=sql)
        self.assertEqual(['substring_index'], features['function_calls'])
        self.assertNotIn('release', features['function_calls'])
        self.assertEqual([], project_problem('Version release(candidate)', POLICY, [], sql_text='SELECT 1')['function_calls'])

    def test_subquery_operator_projection_and_adjacent_non_subquery_controls(self):
        query = 'SELECT k FROM a WHERE EXISTS (SELECT 1 FROM b WHERE a.k=b.k LIMIT 1 OFFSET 1);'
        features = self.features(query)
        self.assertEqual(['subquery_limit'], [o['id'] for o in features['operations']])
        self.assertEqual([], features['function_calls'])
        self.assertEqual([], self.features('SELECT (SELECT k FROM b LIMIT 1) FROM a')['function_calls'])
        ordered = self.features('SELECT k FROM a WHERE x IN (SELECT v FROM b WHERE a.k=b.k ORDER BY v LIMIT 1)')
        self.assertEqual(['subquery_limit', 'subquery_order'], [o['id'] for o in ordered['operations']])
        for control in ('SELECT x FROM t WHERE x IN (1,2) LIMIT 1',
                        'SELECT x FROM t ORDER BY x LIMIT 1',
                        'SELECT 1; SELECT x FROM t WHERE x IN (1,2) LIMIT 1',
                        "SELECT 'SELECT EXISTS LIMIT ORDER BY' FROM t",
                        '-- SELECT EXISTS (SELECT 1 LIMIT 0)\nSELECT 1'):
            with self.subTest(control=control):
                self.assertEqual([], self.features(control)['operations'])

    def test_relational_retrieval_requires_all_operation_tokens_and_respects_budget(self):
        features = self.features('SELECT k FROM a WHERE EXISTS (SELECT 1 FROM b LIMIT 0)')
        lookup = {'limit': {'src/LimitUnderApply.java', 'src/LimitOnly.java'},
                  'apply': {'src/LimitUnderApply.java', 'src/ApplyOnly.java'}}
        proposals, probes = operation_candidates(features, lambda term: lookup[term], budget=2)
        self.assertEqual({'src/LimitUnderApply.java'}, set(proposals))
        self.assertEqual(['limit', 'apply'], probes)
        self.assertEqual(({}, ['limit']), operation_candidates(features, lambda term: lookup[term], budget=1))
