from __future__ import annotations

import json
import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace

from scripts import context_pack


class ContextPackSemanticProfileTest(unittest.TestCase):
    def test_mandatory_paths_require_both_source_and_index_membership(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            path = "be/src/vec/functions/modulo.cpp"
            source = repo / path
            source.parent.mkdir(parents=True)
            source.write_text("struct ModuloImpl {};\n")
            entries = [{"path": path, "source": "root-cause", "priority": "high", "bucket": "primary"}]
            plan = {"task": {"query": "modulo wrong result"}}
            with self.assertRaisesRegex(ValueError, "CONTEXT_MANDATORY_PATH_MISSING"):
                context_pack.select_candidate_files(repo, [], entries, {"modulo"}, [], {}, plan, 4, 4096)
            records = [{"path": path, "tokens": ["modulo"]}]
            selected = context_pack.select_candidate_files(repo, records, entries, {"modulo"}, [], {}, plan, 4, 4096)
            self.assertEqual([path], [item[0] for item in selected])
            source.unlink()
            with self.assertRaisesRegex(ValueError, "CONTEXT_MANDATORY_PATH_MISSING"):
                context_pack.select_candidate_files(repo, records, entries, {"modulo"}, [], {}, plan, 4, 4096)

    def test_empty_file_index_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            index = root / "index"
            index.mkdir()
            (index / "files.jsonl").write_text("")
            plan = root / "plan.json"
            plan.write_text("{}")
            with self.assertRaisesRegex(ValueError, "CONTEXT_INDEX_EMPTY"):
                context_pack.build_context_pack(SimpleNamespace(
                    repo_dir=tmp, patch_plan=str(plan), index_dir=str(index), max_total_context_bytes=4096))

    def test_build_context_pack_records_enforced_global_budget(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            index = root / "index"
            output = root / "context"
            source = repo / "be/src/vec/functions/modulo.cpp"
            source.parent.mkdir(parents=True)
            source.write_text(
                "\n".join(["struct ModuloImpl {};", "void register_function_modulo();"] * 80),
                encoding="utf-8",
            )
            index.mkdir()
            (index / "files.jsonl").write_text(
                json.dumps({"path": "be/src/vec/functions/modulo.cpp", "tokens": ["modulo"]}) + "\n",
                encoding="utf-8",
            )
            (index / "symbols.jsonl").write_text(
                json.dumps({
                    "path": "be/src/vec/functions/modulo.cpp",
                    "name": "ModuloImpl",
                    "kind": "struct",
                    "line_start": 1,
                }) + "\n",
                encoding="utf-8",
            )
            (index / "tests.jsonl").write_text("", encoding="utf-8")
            plan = root / "patch-plan.json"
            plan.write_text(json.dumps({
                "task": {"query": "mod(INT32_MIN, -1) wrong result", "task_type": "bugfix"},
                "patch_permission": {"status": "patch_allowed"},
                "validation_plan": {"fast": [], "medium": [], "heavy": []},
            }), encoding="utf-8")
            args = SimpleNamespace(
                repo_dir=str(repo),
                patch_plan=str(plan),
                index_dir=str(index),
                changed_files=[],
                changed_files_file=None,
                base_ref=None,
                output_dir=str(output),
                max_files=4,
                max_symbols_per_file=4,
                max_snippets_per_file=3,
                snippet_lines=36,
                max_file_bytes=4096,
                max_total_context_bytes=2048,
                max_production_expansion_files=4,
            )

            pack = context_pack.build_context_pack(args)

        self.assertLessEqual(pack.context_budget["used_total_bytes"], 2048)
        self.assertEqual(
            pack.context_budget["used_total_bytes"],
            sum(item.payload_bytes for item in pack.context_files),
        )
        self.assertEqual(len(pack.context_files), pack.context_budget["files_included"])
        self.assertEqual(1, pack.context_budget["ranked_files_considered"])
        self.assertEqual(pack.context_budget["used_total_bytes"], pack.summary["context_total_bytes"])

    def test_context_file_budget_trims_snippets_before_dropping_file(self) -> None:
        context_file = context_pack.ContextFile(
            path="be/src/vec/functions/modulo.cpp",
            score=100,
            bucket="primary",
            priority="high",
            source="heuristic",
            reason="named operator",
            snippets=[
                context_pack.Snippet(1, 2, "first", "a" * 400),
                context_pack.Snippet(3, 4, "second", "b" * 400),
            ],
        )
        full_size = context_pack.context_file_payload_bytes(context_file)

        fitted, trimmed = context_pack.fit_context_file_to_budget(
            context_file, full_size - 1
        )

        self.assertIsNotNone(fitted)
        self.assertTrue(trimmed)
        self.assertEqual(1, len(fitted.snippets))
        self.assertLessEqual(fitted.payload_bytes, full_size - 1)

    def test_context_file_budget_drops_metadata_that_cannot_fit(self) -> None:
        context_file = context_pack.ContextFile(
            path="be/src/a.cpp",
            score=1,
            bucket="supporting",
            priority="low",
            source="heuristic",
            reason="broad match",
        )

        fitted, _ = context_pack.fit_context_file_to_budget(context_file, 1)

        self.assertIsNone(fitted)

    def test_decimal_to_date_cast_activates_typed_conversion_profile(self) -> None:
        plan = {
            "task": {
                "query": "SELECT CAST(1.01 AS DATE); fractional numeric input returns a date",
                "task_type": "bugfix",
            }
        }
        tokens = context_pack.collect_plan_tokens(plan)

        active = context_pack.active_semantic_profiles(tokens, plan)
        bonus, reasons = context_pack.semantic_path_bonus(
            "be/src/vec/functions/function_cast.h", tokens, plan, "primary"
        )

        self.assertIn("typed_date_conversion", active)
        self.assertNotIn("cast", context_pack.query_exact_identifiers(plan))
        self.assertGreaterEqual(bonus, 75.0)
        self.assertTrue(any("cast,function" in reason for reason in reasons))
        category, _ = context_pack.classify_production_candidate(
            "be/src/vec/functions/function_cast.h",
            [],
            {"sql_hints": [], "terms": []},
            plan,
        )
        self.assertEqual("direct_hint_match", category)

    def test_plain_date_cast_does_not_activate_decimal_conversion_profile(self) -> None:
        plan = {"task": {"query": "CAST(date_col AS DATETIME)", "task_type": "bugfix"}}

        active = context_pack.active_semantic_profiles(
            context_pack.collect_plan_tokens(plan), plan
        )

        self.assertNotIn("typed_date_conversion", active)

    def test_natural_language_modulo_adds_repository_operator_aliases(self) -> None:
        plan = {
            "task": {
                "query": "signed modulo INT32_MIN by -1 raises INVALID_ARGUMENT",
                "task_type": "bugfix",
            }
        }

        identifiers = context_pack.query_exact_identifiers(plan)
        active = context_pack.active_semantic_profiles(
            context_pack.collect_plan_tokens(plan), plan
        )

        self.assertIn("mod", identifiers)
        self.assertIn("modulo", identifiers)
        self.assertNotIn("int32_min", identifiers)
        self.assertIn("arithmetic_semantics", active)

    def test_modulo_source_outranks_unrelated_integer_boundary_test(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            modulo = repo / "be/src/vec/functions/modulo.cpp"
            unrelated = repo / "be/test/util/byte_stream_split_test.cpp"
            modulo.parent.mkdir(parents=True)
            unrelated.parent.mkdir(parents=True)
            modulo.write_text(
                "struct ModuloImpl {};\nvoid register_function_modulo();\n",
                encoding="utf-8",
            )
            unrelated.write_text("int value = INT32_MIN;\n", encoding="utf-8")
            plan = {
                "task": {
                    "query": "signed modulo INT32_MIN by -1 raises INVALID_ARGUMENT",
                    "task_type": "bugfix",
                }
            }
            records = [
                {"path": "be/src/vec/functions/modulo.cpp", "tokens": ["modulo"]},
                {"path": "be/test/util/byte_stream_split_test.cpp", "tokens": ["int32_min"]},
            ]

            selected = context_pack.select_candidate_files(
                repo,
                records,
                [],
                context_pack.collect_plan_tokens(plan),
                [],
                {},
                plan,
                max_files=2,
                max_file_bytes=4096,
            )

        self.assertEqual("be/src/vec/functions/modulo.cpp", selected[0][0])
        self.assertIn("modulo", selected[0][2][4])

    def test_tokenize_preserves_compound_identifiers_from_prose(self) -> None:
        tokens = context_pack.tokenize("Inspect FunctionSplitByString and split_by_string")

        self.assertIn("function_split_by_string", tokens)
        self.assertIn("split_by_string", tokens)

    def test_tokenize_unwraps_function_and_test_identifier_prefixes(self) -> None:
        implementation_tokens = context_pack.tokenize("FunctionSplitByString")
        test_tokens = context_pack.tokenize("test_split_by_string.groovy")

        self.assertIn("split_by_string", implementation_tokens)
        self.assertIn("split_by_string", test_tokens)

    def test_exact_identifiers_only_come_from_user_query(self) -> None:
        plan = {
            "task": {
                "query": "Fix wrong result in split_by_string",
                "inferred_modules": ["BEVectorizedFunctions"],
            }
        }

        self.assertEqual(
            {"split_by_string"},
            context_pack.query_exact_identifiers(plan),
        )

    def test_short_sql_callable_is_an_exact_identifier(self) -> None:
        plan = {"task": {"query": "SELECT mod(int_1, tiny_1)"}}

        self.assertIn("mod", context_pack.query_exact_identifiers(plan))

    def test_date_interval_dialect_alias_adds_repository_identifier(self) -> None:
        plan = {"task": {"query": "add_months(date_col, nullable_months) returns NULL"}}

        identifiers = context_pack.query_exact_identifiers(plan)

        self.assertIn("add_months", identifiers)
        self.assertIn("months_add", identifiers)

    def test_generic_diagnostic_is_not_an_exact_identifier(self) -> None:
        plan = {"task": {"query": "mod(a,b) fails with INVALID_ARGUMENT"}}

        identifiers = context_pack.query_exact_identifiers(plan)

        self.assertIn("mod", identifiers)
        self.assertNotIn("invalid_argument", identifiers)

    def test_exact_identifier_outranks_broad_test_directory_hint(self) -> None:
        plan = {"task": {"query": "Fix split_by_string wrong result"}}
        tokens = context_pack.tokenize(plan["task"]["query"])
        entries = [{"path": "be/test/", "bucket": "tests", "priority": "medium"}]

        exact = context_pack.score_file(
            "regression-test/suites/query_p0/test_split_by_string.groovy",
            {"module": "RegressionTest", "language": "groovy", "tokens": []},
            entries, tokens, [], {}, plan,
        )
        broad = context_pack.score_file(
            "be/test/vec/exec/unrelated_test.cpp",
            {"module": "BE", "language": "cpp", "tokens": []},
            entries, tokens, [], {}, plan,
        )

        self.assertGreater(exact[0], broad[0])

    def test_explicit_class_basename_outranks_diagnostic_failure_site(self) -> None:
        plan = {
            "task": {
                "query": (
                    "ClassCastException in PhysicalPlanTranslator; investigate "
                    "NormalizeSort and ExtractAndNormalizeWindowExpression"
                )
            }
        }
        normalize = context_pack.score_file(
            "fe/fe-core/src/main/java/x/NormalizeSort.java",
            {"tokens": [], "is_test": False}, [], set(), [], {}, plan,
        )
        normalize_test = context_pack.score_file(
            "fe/fe-core/src/test/java/x/NormalizeSortTest.java",
            {"tokens": [], "is_test": True}, [], set(), [], {}, plan,
        )
        failure_site = context_pack.score_file(
            "fe/fe-core/src/main/java/x/LegacyTranslator.java",
            {"tokens": [], "is_test": False}, [], set(), [], {}, plan,
            exact_diagnostic_phrases=["class cast exception"],
        )

        self.assertGreater(normalize[0], failure_site[0])
        self.assertEqual("primary", normalize[1])
        self.assertEqual("tests", normalize_test[1])
        self.assertIn("explicit class basename", normalize[4])

    def test_exact_identifier_content_matches_property_and_camel_case_field(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            snake = Path(tmp) / "restore.groovy"
            snake.write_text('properties("reserve_replica" = "true")\n', encoding="utf-8")
            camel = Path(tmp) / "RestoreJob.java"
            camel.write_text("private boolean reserveReplica = false;\n", encoding="utf-8")

            snake_matches = context_pack.active_exact_identifier_matches(
                snake, {"reserve_replica"}, 4096
            )
            camel_matches = context_pack.active_exact_identifier_matches(
                camel, {"reserve_replica"}, 4096
            )

        self.assertEqual(["reserve_replica"], snake_matches)
        self.assertEqual(["reserve_replica"], camel_matches)

    def test_exact_root_cause_source_survives_broad_directory_match(self) -> None:
        path = "fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java"
        entries = [
            {
                "path": path,
                "bucket": "primary",
                "priority": "high",
                "source": "root-cause",
                "reason": "Exact root-cause candidate.",
            },
            {
                "path": "fe/fe-core/src/main/java/org/apache/doris/load/",
                "bucket": "primary",
                "priority": "medium",
                "source": "heuristic",
                "reason": "Broad module context.",
            },
        ]

        scored = context_pack.score_file(
            path,
            {"module": "Load", "language": "java", "tokens": []},
            entries,
            {"load", "mysql"},
            [],
            {},
            {"task": {"query": "LOAD DATA LOCAL"}},
        )

        self.assertEqual("root-cause+heuristic", scored[3])

    def test_prepare_snippets_dir_removes_stale_generated_snippets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            snippets = Path(tmp) / "snippets"
            snippets.mkdir()
            (snippets / "stale.txt").write_text("old", encoding="utf-8")
            (snippets / "keep.json").write_text("{}", encoding="utf-8")

            context_pack.prepare_snippets_dir(snippets)

            self.assertFalse((snippets / "stale.txt").exists())
            self.assertTrue((snippets / "keep.json").exists())

    def test_direct_repository_header_is_kept_with_exact_cpp_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            source = repo / "be/src/vec/functions/int_div.cpp"
            header = repo / "be/src/vec/functions/int_div.h"
            source.parent.mkdir(parents=True)
            source.write_text(
                '#include "vec/functions/int_div.h"\nvoid register_int_divide();\n',
                encoding="utf-8",
            )
            header.write_text("struct DivideIntegralImpl {};\n", encoding="utf-8")
            selected = [(
                "be/src/vec/functions/int_div.cpp",
                {"path": "be/src/vec/functions/int_div.cpp"},
                (
                    175.0,
                    "supporting",
                    "high",
                    "heuristic",
                    "Exact identifier overlap: int_divide (file content)",
                    ["int_divide"],
                    "",
                ),
            )]
            records = {
                "be/src/vec/functions/int_div.cpp": selected[0][1],
                "be/src/vec/functions/int_div.h": {
                    "path": "be/src/vec/functions/int_div.h"
                },
            }

            expanded, companions = context_pack.expand_direct_cpp_include_companions(
                repo,
                selected,
                records,
                max_files=4,
                max_file_bytes=4096,
            )

        self.assertEqual(
            [
                "be/src/vec/functions/int_div.cpp",
                "be/src/vec/functions/int_div.h",
            ],
            [item[0] for item in expanded],
        )
        self.assertEqual(
            [{
                "source": "be/src/vec/functions/int_div.cpp",
                "path": "be/src/vec/functions/int_div.h",
            }],
            companions,
        )
        self.assertEqual("direct-include-companion", expanded[1][2][3])

    def test_execution_preferences_do_not_activate_aggregate_profile(self) -> None:
        plan = {
            "task": {
                "query": "Wrong SQL result in split_by_string vectorized function",
                "task_type": "wrong_result_bugfix",
                "risk_level": "high",
                "inferred_modules": ["SQLCorrectness", "BEVectorizedFunctions"],
            },
            "candidate_root_causes": [
                {
                    "id": "be_vectorized_function_execution",
                    "layer": "BE Vectorized Function",
                    "reason": "Inspect the named scalar function implementation.",
                    "required_next_evidence": ["targeted function test"],
                }
            ],
            "recommended_actions": ["Add a targeted SQL regression."],
            "evidence": {"missing": []},
        }

        tokens = context_pack.collect_plan_tokens(plan)
        active = context_pack.active_semantic_profiles(tokens, plan)

        self.assertNotIn("aggregate", tokens)
        self.assertNotIn("aggregate_semantics", active)
        self.assertIn("execution_engine", active)

    def test_create_view_cte_activates_sql_analysis_profile(self) -> None:
        plan = {
            "task": {
                "query": "CREATE VIEW CTE SELECT star has an invalid qualifier",
                "task_type": "bugfix",
                "inferred_modules": ["SQLAnalysis"],
            }
        }

        active = context_pack.active_semantic_profiles(
            context_pack.collect_plan_tokens(plan),
            plan,
        )

        self.assertIn("sql_analysis", active)
        self.assertNotIn("aggregate_semantics", active)
        self.assertNotIn("execution_engine", active)
        self.assertTrue(context_pack.production_path_allowed(
            "fe/fe-core/src/main/java/org/apache/doris/nereids/"
            "trees/plans/commands/info/BaseViewInfo.java",
            active,
        ))

    def test_modify_distribution_column_activates_schema_change_profile(self) -> None:
        plan = {
            "task": {
                "query": (
                    "ALTER TABLE MODIFY COLUMN must reject changing VARCHAR length "
                    "of a DISTRIBUTED BY HASH distribution column"
                ),
                "task_type": "bugfix",
                "inferred_modules": ["FE", "SQLAnalysis", "Catalog"],
            },
            "evidence": {"missing": [{"id": "selected_tests", "detail": "regression required"}]},
        }

        tokens = context_pack.collect_plan_tokens(plan)
        active = context_pack.active_semantic_profiles(tokens, plan)

        self.assertEqual(["schema_change_ddl"], active)
        self.assertTrue(context_pack.production_path_allowed(
            "fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java",
            active,
        ))
        self.assertFalse(context_pack.production_path_allowed(
            "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java",
            active,
        ))

        handler = context_pack.semantic_path_bonus(
            "fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java",
            tokens,
            plan,
            "primary",
        )[0]
        nereids = context_pack.semantic_path_bonus(
            "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java",
            tokens,
            plan,
            "primary",
        )[0]
        self.assertGreater(handler, nereids)

    def test_mysql_local_load_does_not_activate_sql_profiles(self) -> None:
        plan = {
            "task": {
                "query": (
                    "LOAD DATA LOCAL into missing partition disconnects the "
                    "MySQL connection"
                ),
                "task_type": "bugfix",
                "inferred_modules": ["Load", "FE", "Catalog"],
            }
        }

        active = context_pack.active_semantic_profiles(
            context_pack.collect_plan_tokens(plan),
            plan,
        )

        self.assertIn("load_ingestion", active)
        self.assertNotIn("sql_correctness", active)
        self.assertNotIn("sql_analysis", active)
        self.assertTrue(context_pack.production_path_allowed(
            "fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java",
            active,
        ))
        self.assertTrue(context_pack.production_path_allowed(
            "fe/fe-common/src/main/java/org/apache/doris/common/io/"
            "ByteBufferNetworkInputStream.java",
            active,
        ))

    def test_local_load_content_drift_activates_only_load_profile(self) -> None:
        plan = {
            "task": {
                "query": "LOCAL LOAD changes VARCHAR content length under strict_mode",
                "task_type": "bugfix",
                "inferred_modules": ["Load", "FE"],
            }
        }

        active = context_pack.active_semantic_profiles(
            context_pack.collect_plan_tokens(plan),
            plan,
        )

        self.assertIn("load_ingestion", active)
        self.assertNotIn("sql_correctness", active)
        self.assertNotIn("sql_analysis", active)

    def test_compound_diagnostic_prefers_most_specific_type_basename(self) -> None:
        plan = {
            "task": {
                "query": "LOGICAL_SORT can not contains WindowExpression expression",
                "task_type": "bugfix",
            }
        }
        tokens = context_pack.collect_plan_tokens(plan)

        named = context_pack.score_file(
            "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/"
            "ExtractAndNormalizeWindowExpression.java",
            {"module": "Nereids", "language": "java", "tokens": []},
            [], tokens, [], {}, plan, ["window_expression"],
        )
        incidental = context_pack.score_file(
            "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/"
            "AdjustAggregateNullableForEmptySet.java",
            {"module": "Nereids", "language": "java", "tokens": []},
            [], tokens, [], {}, plan, ["logical_sort", "window_expression"],
        )

        self.assertEqual("window_expression", context_pack.compound_diagnostic_basename_match(
            "ExtractAndNormalizeWindowExpression.java", plan
        ))
        self.assertGreater(named[0], incidental[0])
        self.assertIn("compound diagnostic basename", named[4])

    def test_exact_diagnostic_producer_outranks_type_basename(self) -> None:
        plan = {
            "task": {
                "query": "ERROR: LOGICAL_SORT can not contains WindowExpression expression",
                "task_type": "bugfix",
            }
        }
        tokens = context_pack.collect_plan_tokens(plan)
        with tempfile.TemporaryDirectory() as tmp:
            producer = Path(tmp) / "CheckAnalysis.java"
            producer.write_text(
                'throw new AnalysisException(plan.getType() + " can not contains " + type);\n',
                encoding="utf-8",
            )
            phrases = context_pack.active_diagnostic_phrase_matches(producer, plan, 4096)
            producer_score = context_pack.score_file(
                "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/CheckAnalysis.java",
                {"module": "Nereids", "language": "java", "tokens": []},
                [], tokens, [], {}, plan, ["logical_sort", "window_expression"], phrases,
            )
            named_score = context_pack.score_file(
                "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/"
                "ExtractAndNormalizeWindowExpression.java",
                {"module": "Nereids", "language": "java", "tokens": []},
                [], tokens, [], {}, plan, ["window_expression"], [],
            )

        self.assertEqual(["can not contains"], phrases)
        self.assertGreater(producer_score[0], named_score[0])
        self.assertIn("Exact diagnostic phrase overlap", producer_score[4])

    def test_diagnostic_java_source_keeps_same_basename_unit_test(self) -> None:
        source = "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/CheckAnalysis.java"
        test = "fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/CheckAnalysisTest.java"
        selected = [(
            source,
            {"path": source},
            (
                500.0,
                "primary",
                "high",
                "repo-index",
                "Exact diagnostic phrase overlap: can not contains (active file content)",
                ["contains"],
                "",
            ),
        )]
        records = {source: selected[0][1], test: {"path": test, "is_test": True}}

        expanded, companions = context_pack.expand_diagnostic_java_test_companions(
            selected, records, max_files=4
        )

        self.assertEqual([source, test], [item[0] for item in expanded])
        self.assertEqual([{"source": source, "path": test}], companions)
        self.assertEqual("diagnostic-test-companion", expanded[1][2][3])


if __name__ == "__main__":
    unittest.main()
