from __future__ import annotations

import unittest
import tempfile
from unittest.mock import patch
from pathlib import Path

import yaml

from scripts import patch_planner


ROOT = Path(__file__).resolve().parents[1]


class PatchPlannerRootCauseTest(unittest.TestCase):
    def test_qualified_branch_checks_rule_paths_before_plan_generation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            args = patch_planner.parse_args([
                "--query", "mod(-2147483648,-1) wrong result", "--task-type", "bugfix",
                "--repo-dir", tmp, "--base-ref", "branch-3.1", "--target-branch", "branch-3.1"])
            with patch.object(patch_planner, "run_git", return_value=""):
                with self.assertRaisesRegex(ValueError, "BRANCH_PATH_MISSING"):
                    patch_planner.build_plan(args)
                rules = patch_planner.load_rule_map(patch_planner.LOCALIZATION_RULES, target_branch="branch-3.1")
                rule = next(item for item in rules["rules"] if item["id"] == "be_integer_modulo_boundary")
                for field in ("production_candidates", "test_candidates"):
                    for item in rule[field]:
                        target = Path(tmp) / item["path"]
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_text("// fixture\n")
                plan = patch_planner.build_plan(args)
                self.assertNotIn("index_dir", plan.inputs)

    def test_return_instead_of_phrase_is_wrong_result(self) -> None:
        task_type, _ = patch_planner.infer_task_type(
            "split_by_string empty input returns an empty array instead of one empty string",
            "",
            [],
            {},
        )
        self.assertEqual("wrong_result_bugfix", task_type)

    def test_branch_scope_is_enforced_before_fallback(self) -> None:
        with self.assertRaisesRegex(ValueError, "branch-2.1"):
            patch_planner.build_root_causes(
                "bugfix", [], [], [], "localized code change", "branch-2.1"
            )

    def test_unmapped_semantics_are_diagnosed_without_inheriting_editable_paths(self) -> None:
        query = 'json_extract returns JSON text null instead of SQL NULL for a nullable scalar function argument'
        modules = patch_planner.infer_modules(query, [])
        with self.assertRaisesRegex(ValueError, 'BRANCH_MAPPING_PENDING:.*branch-4.1.*be_vectorized_function_execution'):
            patch_planner.build_root_causes('wrong_result_bugfix', modules, [], [], query, 'branch-4.1')
        self.assertIsNone(patch_planner.knowledge_map_root_cause('wrong_result_bugfix', modules, query, 'branch-4.1'))
        # Existing explicitly mapped neighboring family stays authorized as before.
        mapped = patch_planner.build_root_causes('wrong_result_bugfix', ['BE'], [], [], 'mod(-3,-1) wrong result', 'branch-4.1')
        self.assertEqual('be_integer_modulo_boundary', mapped[0].id)

    def test_no_semantic_match_is_distinct_from_a_missing_mapping(self) -> None:
        with self.assertRaisesRegex(ValueError, 'BRANCH_SEMANTICS_UNMATCHED:.*branch-4.1'):
            patch_planner.build_root_causes('bugfix', [], [], [], 'unclassified metadata issue', 'branch-4.1')

    def test_target_branch_normalizes_remote_ref(self) -> None:
        self.assertEqual(
            "branch-3.1",
            patch_planner.normalize_target_branch("origin/branch-3.1"),
        )

    def test_explicit_target_branch_is_separate_from_repository_base_ref(self) -> None:
        args = patch_planner.parse_args([
            "--base-ref", "7f5ba43de6c7f148e1dacdb7cb838394d2ec1537",
            "--target-branch", "branch-3.1",
        ])
        self.assertEqual("7f5ba43de6c7f148e1dacdb7cb838394d2ec1537", args.base_ref)
        self.assertEqual("branch-3.1", args.target_branch)

    def test_explicit_task_type_is_preserved_by_cli_contract(self) -> None:
        args = patch_planner.parse_args(["--task-type", "wrong_result_bugfix"])
        self.assertEqual("wrong_result_bugfix", args.task_type)

    def test_legacy_planner_signal_excludes_nereids_create_view_rule(self) -> None:
        query = (
            "legacy planner CREATE VIEW with CTE select star has unknown column; "
            "Nereids off"
        )
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes("bugfix", modules, [], [], query)
        self.assertNotEqual("create_view_sql_rewrite", causes[0].id)

    def test_integer_divide_signal_does_not_route_to_modulo(self) -> None:
        query = "int_divide minimal BIGINT by minus one causes BE SIGFPE"
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes(
            "crash_or_memory_bugfix", modules, [], [], query
        )
        self.assertEqual("be_integer_division_boundary", causes[0].id)
        self.assertNotEqual("be_integer_modulo_boundary", causes[0].id)

    def test_declarative_rules_have_cross_route_regression_cases(self) -> None:
        fixture = yaml.safe_load((ROOT / "tests/fixtures/localization-routing-cases.yaml").read_text(encoding="utf-8"))
        rules = yaml.safe_load(patch_planner.LOCALIZATION_RULES.read_text(encoding="utf-8"))["rules"]
        covered: set[str] = set()
        rule_ids = {rule["id"] for rule in rules}
        for case in fixture["cases"]:
            modules = patch_planner.infer_modules(case["query"], [])
            actual = [cause.id for cause in patch_planner.build_root_causes(
                case["task_type"], modules, [], [], case["query"],
                case.get('target_branch', 'branch-3.1'), case.get('source_commit')
            )]
            self.assertEqual(case["expected_hypotheses"], actual, case["id"])
            covered.update(actual)
        self.assertEqual(rule_ids, covered & rule_ids)

    def test_regression_word_without_performance_signal_routes_to_bugfix(self) -> None:
        query = (
            "Issue 51062: mod(INT32_MIN, TINYINT -1) raises INVALID_ARGUMENT; "
            "avoid Decimal256 ambiguous literal and strict-patch whitespace regressions"
        )

        task_type, reasons = patch_planner.infer_task_type(query, "", [], {})

        self.assertEqual("bugfix", task_type)
        self.assertIn("bugfix keywords detected", reasons)

    def test_performance_regression_still_requires_profile_or_benchmark_route(self) -> None:
        for query in (
            "query latency regression after planner change",
            "performance regression in hash aggregation",
            "throughput regression requires a benchmark",
        ):
            with self.subTest(query=query):
                task_type, reasons = patch_planner.infer_task_type(query, "", [], {})
                self.assertEqual("performance_regression", task_type)
                self.assertIn("performance/profile keywords detected", reasons)

    def test_vectorized_function_wrong_result_does_not_expand_to_aggregation(self) -> None:
        query = (
            "Wrong query result in split_by_string FunctionSplitByString "
            "vectorized function and Nereids constant folding"
        )
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes(
            "wrong_result_bugfix", modules, [], [], query
        )

        ids = {cause.id for cause in causes}
        contexts = {
            path
            for cause in causes
            for path in cause.suggested_context
        }
        self.assertIn("BEVectorizedFunctions", modules)
        self.assertIn("be_string_split_return_semantics", ids)
        self.assertNotIn("be_execution_or_aggregation", ids)
        self.assertFalse(any("aggregat" in cause.reason.lower() for cause in causes))
        self.assertIn("be/src/vec/functions/", contexts)
        self.assertNotIn("be/src/vec/aggregate_functions/", contexts)

    def test_aggregate_wrong_result_keeps_aggregate_hypothesis(self) -> None:
        query = "Wrong query result for count distinct aggregate execution"
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes(
            "wrong_result_bugfix", modules, [], [], query
        )

        self.assertIn("be_execution_or_aggregation", {cause.id for cause in causes})

    def test_scalar_function_return_semantics_route_to_be_execution(self) -> None:
        query = (
            "json_extract valid JSON with an empty path returns JSON text null "
            "instead of SQL NULL"
        )

        task_type, _ = patch_planner.infer_task_type(query, "", [], {})
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes(task_type, modules, [], [], query)
        context = patch_planner.build_context(modules, [], causes)

        self.assertEqual("wrong_result_bugfix", task_type)
        self.assertIn("BEVectorizedFunctions", modules)
        self.assertNotIn("SQLAnalysis", modules)
        self.assertNotIn("Catalog", modules)
        self.assertNotIn("Load", modules)
        self.assertIn("be_vectorized_function_execution", {cause.id for cause in causes})
        self.assertNotIn("nereids_plan_generation", {cause.id for cause in causes})
        self.assertNotIn("expression_type_or_null_semantics", {cause.id for cause in causes})
        self.assertIn(
            "regression-test/suites/",
            {item["path"] for item in context["tests"]},
        )

    def test_named_scalar_nullable_expression_routes_to_be_execution(self) -> None:
        query = (
            "add_months returns a real date instead of NULL when its second "
            "argument is an arithmetic expression over a nullable integer column"
        )

        task_type, _ = patch_planner.infer_task_type(query, "", [], {})
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes(task_type, modules, [], [], query)

        self.assertEqual("wrong_result_bugfix", task_type)
        self.assertIn("BEVectorizedFunctions", modules)
        self.assertNotIn("SQLAnalysis", modules)
        self.assertEqual(
            ["be_datetime_scalar_null_semantics"],
            [cause.id for cause in causes],
        )
        self.assertIn(
            "be/src/vec/functions/function_date_or_datetime_computation.cpp",
            causes[0].suggested_context,
        )

    def test_imported_datetime_null_bugfix_still_routes_to_be_execution(self) -> None:
        query = (
            "BE scalar date function add_months returns a non-NULL date when nullable "
            "expression argument is NULL under WHERE and GROUP BY"
        )

        task_type, _ = patch_planner.infer_task_type(query, "", [], {})
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes(task_type, modules, [], [], query)

        self.assertEqual("wrong_result_bugfix", task_type)
        self.assertIn("BEVectorizedFunctions", modules)
        self.assertEqual(
            ["be_datetime_scalar_null_semantics"],
            [cause.id for cause in causes],
        )
        self.assertEqual(
            [
                "be/src/vec/functions/function_date_or_datetime_computation.cpp",
                "be/src/vec/functions/function_date_or_datetime_computation.h",
            ],
            causes[0].production_candidates,
        )

    def test_math_invalid_input_null_semantics_route_fe_and_be_parity(self) -> None:
        query = (
            "cot and cosec trigonometric functions return inf for invalid zero input "
            "instead of SQL NULL; FE constant folding and BE execution must agree"
        )

        task_type, _ = patch_planner.infer_task_type(query, "", [], {})
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes(task_type, modules, [], [], query)

        self.assertEqual("wrong_result_bugfix", task_type)
        self.assertEqual(
            ["fe_be_math_function_invalid_input_semantics"],
            [cause.id for cause in causes],
        )
        self.assertEqual(
            {
                "be/src/vec/functions/math.cpp",
                "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/executable/NumericArithmetic.java",
                "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/Cot.java",
                "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/functions/scalar/Cosec.java",
            },
            set(causes[0].production_candidates),
        )
        self.assertEqual(
            {
                "be/test/vec/function/function_math_test.cpp",
                "fe/fe-core/src/test/java/org/apache/doris/nereids/rules/expression/FoldConstantTest.java",
                "regression-test/suites/query_p0/sql_functions/math_functions/test_triangle.groovy",
                "regression-test/suites/nereids_p0/expression/fold_constant/fold_constant_numeric_arithmatic.groovy",
            },
            set(causes[0].test_candidates),
        )

    def test_backup_restore_bug_routes_state_replica_and_targeted_tests(self) -> None:
        query = (
            "Fix cloud restore reserve_replica allocation and persist it through FE restart"
        )
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes("bugfix", modules, [], [], query)

        self.assertIn("BackupRestore", modules)
        self.assertEqual(
            ["backup_restore_state_and_replica_semantics"],
            [cause.id for cause in causes],
        )
        context = patch_planner.build_context(modules, [], causes)
        review_paths = {item["path"] for item in context["supporting"]}
        self.assertIn("fe/fe-core/src/test/java/org/apache/doris/backup/", review_paths)
        self.assertIn("regression-test/suites/restore_p0/", review_paths)

    def test_create_view_unknown_column_routes_to_fe_sql_analysis(self) -> None:
        query = (
            "CREATE VIEW with a CTE SELECT star persists the outer qualifier "
            "and querying the column fails with Unknown column in AGGREGATE clause"
        )

        task_type, _ = patch_planner.infer_task_type(query, "", [], {})
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes(task_type, modules, [], [], query)
        context = patch_planner.build_context(modules, [], causes)

        self.assertEqual("bugfix", task_type)
        self.assertIn("SQLAnalysis", modules)
        self.assertNotIn("BEExecution", modules)
        self.assertIn("create_view_sql_rewrite", {cause.id for cause in causes})
        primary_paths = {item["path"] for item in context["primary"]}
        test_paths = {item["path"] for item in context["tests"]}
        self.assertIn(
            "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java",
            primary_paths,
        )
        self.assertIn(
            "regression-test/suites/ddl_p0/create_view_nereids/test_create_view_nereids.groovy",
            test_paths,
        )

    def test_modify_distribution_column_routes_to_schema_change_validation(self) -> None:
        query = (
            "ALTER TABLE MODIFY COLUMN changes VARCHAR length for a "
            "DISTRIBUTED BY HASH distribution column"
        )

        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes("bugfix", modules, [], [], query)
        context = patch_planner.build_context(modules, [], causes)

        self.assertIn("SchemaChange", modules)
        self.assertNotIn("SQLAnalysis", modules)
        self.assertEqual(
            ["fe_schema_change_column_validation"],
            [cause.id for cause in causes],
        )
        self.assertIn(
            "fe/fe-core/src/main/java/org/apache/doris/alter/SchemaChangeHandler.java",
            {item["path"] for item in context["primary"]},
        )
        self.assertIn(
            "regression-test/suites/schema_change_p0/test_alter_table_modify_column.groovy",
            {item["path"] for item in context["tests"]},
        )

    def test_mysql_local_load_disconnect_routes_to_packet_lifecycle(self) -> None:
        query = (
            "Fix LOAD DATA LOCAL into a missing partition: MySQL connection "
            "probabilistically disconnects instead of returning Unknown partition"
        )

        task_type, _ = patch_planner.infer_task_type(query, "", [], {})
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes(task_type, modules, [], [], query)
        context = patch_planner.build_context(modules, [], causes)

        self.assertEqual("bugfix", task_type)
        self.assertIn("Load", modules)
        self.assertIn("FE", modules)
        self.assertNotIn("SQLAnalysis", modules)
        self.assertNotIn("SQLCorrectness", modules)
        self.assertEqual(
            ["mysql_local_infile_packet_lifecycle"],
            [cause.id for cause in causes],
        )
        primary_paths = {item["path"] for item in context["primary"]}
        test_paths = {item["path"] for item in context["tests"]}
        self.assertIn(
            "fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java",
            primary_paths,
        )
        self.assertIn(
            "fe/fe-common/src/main/java/org/apache/doris/common/io/ByteBufferNetworkInputStream.java",
            primary_paths,
        )
        self.assertNotIn(
            "fe/fe-core/src/test/java/org/apache/doris/load/loadv2/MysqlLoadManagerTest.java",
            test_paths,
        )

    def test_mysql_local_load_content_drift_routes_to_request_semantics(self) -> None:
        query = (
            "MYSQL LOCAL LOAD with strict_mode changes loaded VARCHAR content "
            "length when escape and enclose are not specified; the previous "
            "version returns the full value from CLOB_1G"
        )

        task_type = "bugfix"
        modules = patch_planner.infer_modules(query, [])
        causes = patch_planner.build_root_causes(task_type, modules, [], [], query)
        context = patch_planner.build_context(modules, [], causes)

        self.assertEqual("bugfix", task_type)
        self.assertIn("Load", modules)
        self.assertNotIn("BEVectorizedFunctions", modules)
        self.assertNotIn("SQLAnalysis", modules)
        self.assertNotIn("SQLCorrectness", modules)
        self.assertEqual(
            ["mysql_local_load_request_semantics"],
            [cause.id for cause in causes],
        )
        self.assertEqual(
            ["fe/fe-core/src/main/java/org/apache/doris/load/loadv2/MysqlLoadManager.java"],
            causes[0].production_candidates,
        )
        self.assertEqual(
            ["regression-test/suites/load_p0/mysql_load/test_mysql_load.groovy"],
            causes[0].test_candidates,
        )
        self.assertIn(
            "regression-test/suites/load_p0/mysql_load/test_mysql_load.groovy",
            {item["path"] for item in context["tests"]},
        )


if __name__ == "__main__":
    unittest.main()
