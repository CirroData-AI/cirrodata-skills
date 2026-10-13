from __future__ import annotations

import unittest
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace

from scripts import apply_patch_plan


class ApplyPatchPlanRankingTest(unittest.TestCase):
    def test_manifest_checks_source_existence_and_explicit_test_permission(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source_path = "be/src/vec/functions/fixture.cpp"
            test_path = "be/test/fixture_test.cpp"
            plan = root / "plan.json"
            context = root / "context.json"
            spec = root / "spec.json"
            evidence = root / "evidence.yaml"
            plan.write_text(json.dumps({"inputs": {"repo_dir": tmp}, "task": {"query": "fixture bug"}, "patch_permission": {"status": "patch_allowed"}}))
            context.write_text(json.dumps({"context_files": [{"path": source_path, "score": 300, "source": "root-cause", "reason": "authoritative root cause"}]}))
            spec.write_text("{}")
            evidence.write_text("evidence:\n  reproduction:\n    status: imported_from_issue\n")
            args = SimpleNamespace(patch_plan=str(plan), context_pack=str(context), spec_change=str(spec), evidence=str(evidence),
                candidate_patch=None, max_allowed_files=6, min_allowed_file_score=35, max_allowed_test_files=12,
                allow_test_only=False, force_allow_manifest=True, required_test=[test_path], ambiguity_score_gap=10,
                select_localization_group="")
            with self.assertRaisesRegex(ValueError, "MANIFEST_PRODUCTION_PATH_MISSING"):
                apply_patch_plan.build_manifest(args)
            source = root / source_path
            source.parent.mkdir(parents=True)
            source.write_text("// fixture\n")
            with self.assertRaisesRegex(ValueError, "MANIFEST_REQUIRED_TEST_MISSING"):
                apply_patch_plan.build_manifest(args)
            test = root / test_path
            test.parent.mkdir(parents=True)
            test.write_text("// test fixture\n")
            manifest = apply_patch_plan.build_manifest(args)
            self.assertIn(source_path, manifest["allowed_files"])
            self.assertIn(test_path, manifest["allowed_test_files"])
            self.assertIn(test_path, manifest["required_tests"])

    def test_new_regression_suite_and_output_are_authorized_atomically(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            args = SimpleNamespace(
                regression_test_action="create_new",
                regression_test_path=["regression-test/suites/query_p0/test_issue_2.groovy"],
                regression_not_required_reason="",
                regression_waiver_reviewer="",
                regression_waiver_reviewed_at="",
                regression_golden_output="none",
            )
            policy, allowed, blockers = apply_patch_plan.build_regression_test_policy(
                args, [], [], repo, {}
            )

        self.assertEqual([], blockers)
        self.assertEqual("create_new", policy["action"])
        self.assertEqual(
            [
                "regression-test/suites/query_p0/test_issue_2.groovy",
            ],
            allowed,
        )

    def test_declarative_policy_selects_existing_regression_without_query_heuristics(self) -> None:
        path = "regression-test/suites/query_p0/test_scalar.groovy"
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            target = repo / path
            target.parent.mkdir(parents=True)
            target.write_text("suite('scalar') {}\n", encoding="utf-8")
            args = SimpleNamespace(
                regression_test_action="auto", regression_test_path=[],
                regression_not_required_reason="", regression_waiver_reviewer="",
                regression_waiver_reviewed_at="", regression_golden_output="",
            )
            context = {"localization_rules": {"regression_authoring": [{
                "rule_id": "scalar_semantics", "requirement": "required",
                "default_action": "modify_existing", "golden_output": "none",
            }]}}
            policy, allowed, blockers = apply_patch_plan.build_regression_test_policy(
                args, [path], [], repo, context
            )

        self.assertEqual([], blockers)
        self.assertEqual("declarative_rule", policy["decision_source"])
        self.assertEqual("modify_existing", policy["action"])
        self.assertEqual([path], allowed)

    def test_reviewed_waiver_requires_complete_human_binding(self) -> None:
        args = SimpleNamespace(
            regression_test_action="not_required", regression_test_path=[],
            regression_not_required_reason="This documentation-only change cannot affect runtime behavior.",
            regression_waiver_reviewer="reviewer-1",
            regression_waiver_reviewed_at="2026-09-16T10:00:00+08:00",
            regression_golden_output="none",
        )
        policy, _, blockers = apply_patch_plan.build_regression_test_policy(args, [], [], None, {})

        self.assertEqual([], blockers)
        self.assertEqual("reviewer-1", policy["waiver"]["reviewer"])

    def test_correctness_bug_without_regression_decision_is_blocked(self) -> None:
        args = SimpleNamespace(
            regression_test_action="auto",
            regression_test_path=[],
            regression_not_required_reason="",
            regression_waiver_reviewer="",
            regression_waiver_reviewed_at="",
            regression_golden_output="",
        )
        policy, _, blockers = apply_patch_plan.build_regression_test_policy(
            args, [], [], None, {}
        )

        self.assertEqual("required", policy["action"])
        self.assertTrue(blockers)

    def test_explicit_regression_waiver_requires_a_concrete_reason(self) -> None:
        args = SimpleNamespace(
            regression_test_action="not_required",
            regression_test_path=[],
            regression_not_required_reason="too hard",
            regression_waiver_reviewer="",
            regression_waiver_reviewed_at="",
            regression_golden_output="",
        )
        _, _, blockers = apply_patch_plan.build_regression_test_policy(
            args, [], [], None, {}
        )

        self.assertIn("at least 20 characters", blockers[0])

    def test_declarative_test_candidates_narrow_required_tests(self) -> None:
        declared = "regression-test/suites/schema_change_p0/test_alter_table_modify_column.groovy"
        unrelated = "regression-test/suites/query_p0/test_unrelated.groovy"
        context_pack = {
            "localization_rules": {
                "test_candidates": [{"path": declared, "executable": True}]
            },
            "context_files": [{"path": declared}],
        }

        self.assertEqual(
            [declared],
            apply_patch_plan.required_tests_from_contract(
                [unrelated, declared], context_pack
            ),
        )

    def test_missing_declarative_test_candidate_is_rejected(self) -> None:
        declared = "regression-test/suites/schema_change_p0/test_alter_table_modify_column.groovy"
        context_pack = {
            "localization_rules": {
                "test_candidates": [{"path": declared, "executable": True}]
            }
        }

        with self.assertRaisesRegex(ValueError, "missing from Context Pack"):
            apply_patch_plan.required_tests_from_contract([], context_pack)

    def test_required_compound_scope_excludes_review_context(self) -> None:
        query = (
            "the complete fix must cover CheckAnalysis and "
            "ExtractAndNormalizeWindowExpression; NormalizeSort is review context"
        )
        ranked = {
            path: apply_patch_plan.PathHit(
                path=path,
                origin="context_pack",
                key=path,
                score=100,
                upstream_exact=True,
            )
            for path in [
                "fe/fe-core/src/main/java/x/CheckAnalysis.java",
                "fe/fe-core/src/main/java/x/ExtractAndNormalizeWindowExpression.java",
                "fe/fe-core/src/main/java/x/NormalizeSort.java",
            ]
        }

        self.assertEqual(
            [
                "fe/fe-core/src/main/java/x/CheckAnalysis.java",
                "fe/fe-core/src/main/java/x/ExtractAndNormalizeWindowExpression.java",
            ],
            apply_patch_plan.required_compound_paths(query, ranked),
        )

    def test_camel_case_diagnostic_identifier_is_preserved(self) -> None:
        patch_plan = {
            "task": {
                "query": (
                    "LOGICAL_SORT can not contains WindowExpression expression"
                )
            }
        }

        identifiers = apply_patch_plan.query_exact_identifiers(patch_plan, {})

        self.assertIn("logical_sort", identifiers)
        self.assertIn("window_expression", identifiers)

    def test_compound_plan_expression_diagnostic_focuses_named_rule_and_test(self) -> None:
        query = "LOGICAL_SORT can not contains WindowExpression expression"
        identifiers = apply_patch_plan.query_exact_identifiers(
            {"task": {"query": query}}, {}
        )
        ranked = {
            path: apply_patch_plan.PathHit(
                path=path,
                origin="context_pack",
                key=f"context_files[{index}].path",
                score=score,
                upstream_exact=upstream_exact,
            )
            for index, (path, score, upstream_exact) in enumerate([
                (
                    "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java",
                    250,
                    True,
                ),
                (
                    "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/logical/LogicalSort.java",
                    105,
                    False,
                ),
                (
                    "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/ExtractAndNormalizeWindowExpression.java",
                    102,
                    False,
                ),
                (
                    "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SimplifyWindowExpression.java",
                    91,
                    False,
                ),
                (
                    "fe/fe-core/src/test/java/org/apache/doris/nereids/rules/rewrite/ExtractAndNormalizeWindowExpressionTest.java",
                    80,
                    False,
                ),
                (
                    "fe/fe-core/src/test/java/org/apache/doris/nereids/rules/rewrite/EliminateOrderByKeyTest.java",
                    245,
                    True,
                ),
            ])
        }

        allowed, review, _ = apply_patch_plan.collect_prod_from_ranked(
            ranked,
            max_items=6,
            min_score=35,
            exact_identifiers=identifiers,
            query_hint=query,
        )
        tests = apply_patch_plan.collect_tests_from_ranked(
            ranked,
            max_items=4,
            exact_identifiers=identifiers,
        )

        self.assertEqual(
            [
                "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/ExtractAndNormalizeWindowExpression.java",
                "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/SimplifyWindowExpression.java",
            ],
            allowed,
        )
        self.assertIn(
            "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/BindExpression.java",
            review,
        )
        self.assertEqual(
            [
                "fe/fe-core/src/test/java/org/apache/doris/nereids/rules/rewrite/ExtractAndNormalizeWindowExpressionTest.java"
            ],
            tests,
        )

    def test_diagnostic_producer_precedes_compound_type_basename(self) -> None:
        producer = (
            "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/analysis/"
            "CheckAnalysis.java"
        )
        producer_test = (
            "fe/fe-core/src/test/java/org/apache/doris/nereids/rules/analysis/"
            "CheckAnalysisTest.java"
        )
        named_rule = (
            "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/rewrite/"
            "ExtractAndNormalizeWindowExpression.java"
        )
        regression = (
            "regression-test/suites/nereids_rules_p0/simplify_window_expression/"
            "simplify_window_expression.groovy"
        )
        context = {
            "context_files": [
                {
                    "path": producer,
                    "score": 500,
                    "priority": "high",
                    "reason": "Exact diagnostic phrase overlap: can not contains (active file content)",
                },
                {
                    "path": producer_test,
                    "score": 499.5,
                    "priority": "high",
                    "source": "diagnostic-test-companion",
                    "reason": "Same-basename unit test for exact diagnostic producer",
                },
                {
                    "path": named_rule,
                    "score": 456,
                    "priority": "high",
                    "reason": "Exact identifier overlap: window_expression (compound diagnostic basename)",
                },
                {
                    "path": regression,
                    "score": 368,
                    "priority": "high",
                    "reason": "Exact identifier overlap: window_expression",
                },
            ]
        }
        ranked = apply_patch_plan.collect_ranked_paths({}, context, {})

        allowed, review, _ = apply_patch_plan.collect_prod_from_ranked(
            ranked,
            max_items=6,
            min_score=35,
            exact_identifiers=["logical_sort", "window_expression"],
            query_hint="LOGICAL_SORT can not contains WindowExpression expression",
        )
        tests = apply_patch_plan.collect_tests_from_ranked(
            ranked,
            3,
            exact_identifiers=["logical_sort", "window_expression"],
        )

        self.assertEqual([producer], allowed)
        self.assertIn(named_rule, review)
        self.assertEqual([producer_test, regression], tests)

    def test_root_cause_unit_test_does_not_hide_exact_sql_regression(self) -> None:
        unit = apply_patch_plan.PathHit(
            path="be/test/vec/function/function_json_test.cpp",
            origin="context_pack",
            key="context_files[0]",
            score=250,
            upstream_source="root-cause",
        )
        regression = apply_patch_plan.PathHit(
            path="regression-test/suites/query_p0/sql_functions/json_functions/test_json_function.groovy",
            origin="context_pack",
            key="context_files[1]",
            score=240,
            upstream_exact=True,
            upstream_source="heuristic",
        )

        selected = apply_patch_plan.collect_tests_from_ranked(
            {unit.path: unit, regression.path: regression},
            4,
            exact_identifiers=["json_extract"],
        )

        self.assertEqual([unit.path, regression.path], selected)

    def test_exact_function_test_keeps_feature_directory_peer(self) -> None:
        exact = apply_patch_plan.PathHit(
            path="regression-test/suites/query_p0/sql_functions/json_functions/test_json_extract.groovy",
            origin="context_pack", key="context_files[0]", score=260,
            upstream_exact=True,
        )
        peer = apply_patch_plan.PathHit(
            path="regression-test/suites/query_p0/sql_functions/json_functions/test_json_function.groovy",
            origin="context_pack", key="context_files[1]", score=250,
            upstream_exact=True,
        )
        unrelated = apply_patch_plan.PathHit(
            path="regression-test/suites/mv_p0/test_tcu/test_tcu.groovy",
            origin="context_pack", key="context_files[2]", score=300,
            upstream_exact=True,
        )

        selected = apply_patch_plan.collect_tests_from_ranked(
            {hit.path: hit for hit in (exact, peer, unrelated)},
            4,
            exact_identifiers=["json_extract"],
        )

        self.assertEqual([exact.path, peer.path], selected)

    def test_minimum_required_tests_excludes_helpers_and_prefers_regression(self) -> None:
        allowed = [
            "be/test/vec/function/function_arithmetic_test.cpp",
            "be/test/vec/function/function_test_util.h",
            "regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy",
            "regression-test/data/query_p0/sql_functions/math_functions/test_mod.out",
        ]

        required = apply_patch_plan.minimum_required_tests(allowed)

        self.assertEqual(
            ["regression-test/suites/query_p0/sql_functions/math_functions/test_mod.groovy"],
            required,
        )

    def test_minimum_required_tests_keeps_feature_peer_review_only(self) -> None:
        focused = "regression-test/suites/query_p0/sql_functions/json_functions/test_json_extract.groovy"
        peer = "regression-test/suites/query_p0/sql_functions/json_functions/test_json_function.groovy"

        required = apply_patch_plan.minimum_required_tests(
            [focused, peer], exact_identifiers=["json_extract"]
        )

        self.assertEqual([focused], required)

    def test_localization_trace_binds_semantics_symbols_files_and_tests(self) -> None:
        production = "be/src/vec/functions/modulo.cpp"
        test = "regression-test/suites/query_p0/test_mod.groovy"
        ranked = {
            production: apply_patch_plan.PathHit(
                path=production,
                origin="context_pack",
                key="context_files[0]",
                score=180,
                reasons=["exact identifier context match"],
            ),
            test: apply_patch_plan.PathHit(
                path=test,
                origin="context_pack",
                key="context_files[1]",
                score=170,
                reasons=["test path"],
            ),
        }
        groups = apply_patch_plan.build_localization_groups([production], ranked)
        localization = {
            "decision": "resolved",
            "selected_group_id": groups[0]["group_id"],
            "candidate_groups": groups,
        }
        context = {
            "context_files": [{
                "path": production,
                "matched_terms": ["mod", "modulo"],
                "symbols": [{"name": "ModuloImpl"}],
            }],
            "production_expansion": {"active_profiles": ["arithmetic_semantics"]},
            "context_budget": {"used_total_bytes": 4096},
        }

        trace = apply_patch_plan.build_localization_trace(
            query_hint="mod(INT32_MIN, -1)",
            exact_identifiers=["mod", "modulo"],
            context_pack=context,
            ranked=ranked,
            localization=localization,
            allowed_prod=[production],
            required_tests=[test],
            repo_dir=None,
        )

        self.assertEqual(["ModuloImpl"], trace["source_symbols"][0]["symbols"])
        self.assertEqual(groups[0]["group_id"], trace["required_test_mappings"][0]["group_ids"][0])
        self.assertEqual([production], trace["required_test_mappings"][0]["source_files"])
        self.assertEqual([], trace["unmapped_required_tests"])
        self.assertEqual(4096, trace["context_budget"]["used_total_bytes"])
    def test_cast_syntax_is_not_treated_as_exact_callable_identifier(self) -> None:
        patch_plan = {
            "task": {"query": "SELECT CAST(1.01 AS DATE); fractional decimal is invalid"}
        }

        self.assertNotIn(
            "cast", apply_patch_plan.query_exact_identifiers(patch_plan, {})
        )

    def test_typed_date_conversion_focuses_manifest_on_function_cast(self) -> None:
        ranked = {
            path: apply_patch_plan.PathHit(
                path=path,
                origin="context_pack",
                key=f"context_files[{index}].path",
                score=200 - index,
                upstream_exact=True,
            )
            for index, path in enumerate([
                "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/DateFunctionRewrite.java",
                "be/src/vec/functions/function_cast.h",
            ])
        }

        allowed, review, _ = apply_patch_plan.collect_prod_from_ranked(
            ranked,
            max_items=6,
            min_score=35,
            query_hint="CAST fractional decimal numeric AS DATE returns a value",
        )

        self.assertEqual(["be/src/vec/functions/function_cast.h"], allowed)
        self.assertIn(
            "fe/fe-core/src/main/java/org/apache/doris/nereids/rules/DateFunctionRewrite.java",
            review,
        )

    def test_natural_language_modulo_focuses_manifest_on_named_operator(self) -> None:
        patch_plan = {
            "task": {
                "query": "signed modulo INT32_MIN by -1 raises INVALID_ARGUMENT",
            }
        }
        identifiers = apply_patch_plan.query_exact_identifiers(patch_plan, {})
        ranked = {
            "be/src/vec/functions/modulo.cpp": apply_patch_plan.PathHit(
                path="be/src/vec/functions/modulo.cpp",
                origin="context_pack",
                key="context_files[0].path",
                score=180,
                upstream_exact=True,
            ),
            "be/src/util/pretty_printer.h": apply_patch_plan.PathHit(
                path="be/src/util/pretty_printer.h",
                origin="context_pack",
                key="context_files[1].path",
                score=190,
                upstream_exact=True,
            ),
            "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java": (
                apply_patch_plan.PathHit(
                    path="fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java",
                    origin="context_pack",
                    key="context_files[2].path",
                    score=200,
                    upstream_exact=True,
                )
            ),
        }

        allowed, review, _ = apply_patch_plan.collect_prod_from_ranked(
            ranked,
            max_items=6,
            min_score=35,
            exact_identifiers=identifiers,
            query_hint=patch_plan["task"]["query"],
        )

        self.assertIn("mod", identifiers)
        self.assertEqual(["be/src/vec/functions/modulo.cpp"], allowed)
        self.assertIn("be/src/util/pretty_printer.h", review)
        self.assertIn(
            "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java",
            review,
        )

    def test_context_score_is_preserved_for_manifest_ranking(self) -> None:
        context = {
            "context_files": [
                {
                    "path": "be/test/exprs/function/function_string_test.cpp",
                    "score": 160.0,
                    "priority": "high",
                    "bucket": "tests",
                    "reason": "Exact identifier overlap: function_string_test",
                },
                {
                    "path": "be/test/exprs/function/function_other_test.cpp",
                    "score": 20.0,
                    "priority": "medium",
                    "bucket": "tests",
                },
            ]
        }

        ranked = apply_patch_plan.collect_ranked_paths({}, context, {})

        target = ranked["be/test/exprs/function/function_string_test.cpp"]
        other = ranked["be/test/exprs/function/function_other_test.cpp"]
        self.assertGreater(target.score, other.score)
        self.assertIn("context relevance score=160", target.reasons)
        self.assertEqual(
            ["be/test/exprs/function/function_string_test.cpp"],
            apply_patch_plan.collect_tests_from_ranked(ranked, max_items=12),
        )

    def test_exact_identifier_calls_focus_required_tests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            paths = {
                "regression-test/suites/query_p0/test_direct.groovy": 10,
                "regression-test/suites/nereids_p0/test_fold.groovy": 7,
                "regression-test/suites/load_p0/test_incidental.groovy": 2,
            }
            ranked = {}
            for index, (path, count) in enumerate(paths.items()):
                target = repo / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(
                    "\n".join(["sql \"select split_by_string('', ',')\""] * count),
                    encoding="utf-8",
                )
                ranked[path] = apply_patch_plan.PathHit(
                    path=path,
                    origin="context_pack",
                    key=f"context_files[{index}].path",
                    score=200 - index,
                    upstream_exact=True,
                )

            selected = apply_patch_plan.collect_tests_from_ranked(
                ranked,
                max_items=12,
                repo_dir=repo,
                exact_identifiers=["split_by_string"],
            )

        self.assertEqual(
            [
                "regression-test/suites/query_p0/test_direct.groovy",
                "regression-test/suites/nereids_p0/test_fold.groovy",
            ],
            selected,
        )

    def test_date_interval_alias_is_available_to_manifest_test_selection(self) -> None:
        patch_plan = {
            "task": {
                "query": "add_months(date_col, nullable_months) returns NULL"
            }
        }

        identifiers = apply_patch_plan.query_exact_identifiers(patch_plan, {})

        self.assertIn("add_months", identifiers)
        self.assertIn("months_add", identifiers)

    def test_named_scalar_prefers_nereids_sql_function_regression(self) -> None:
        tests = [
            "regression-test/suites/nereids_function_p0/scalar_function/M.groovy",
            "regression-test/suites/query_p0/sql_functions/datetime_functions/test_date_function.groovy",
            "regression-test/suites/nereids_p0/sql_functions/datetime_functions/test_date_function.groovy",
            "pytest/qe/palo2/src/test_query_datetime_function.py",
        ]

        required = apply_patch_plan.minimum_required_tests(
            tests,
            exact_identifiers=["add_months", "months_add"],
        )

        self.assertEqual(
            ["regression-test/suites/nereids_p0/sql_functions/datetime_functions/test_date_function.groovy"],
            required,
        )

    def test_short_callable_keeps_function_unit_and_best_named_regression(self) -> None:
        ranked = {
            "be/src/vec/functions/modulo.cpp": apply_patch_plan.PathHit(
                path="be/src/vec/functions/modulo.cpp", origin="context_pack",
                key="context_files[0].path", score=180, upstream_exact=True,
            ),
            "be/test/vec/function/function_arithmetic_test.cpp": apply_patch_plan.PathHit(
                path="be/test/vec/function/function_arithmetic_test.cpp", origin="context_pack",
                key="context_files[1].path", score=190, upstream_exact=True,
            ),
            "be/test/util/bit_stream_utils_test.cpp": apply_patch_plan.PathHit(
                path="be/test/util/bit_stream_utils_test.cpp", origin="context_pack",
                key="context_files[2].path", score=195, upstream_exact=True,
            ),
            "regression-test/suites/query_p0/test_mod.groovy": apply_patch_plan.PathHit(
                path="regression-test/suites/query_p0/test_mod.groovy", origin="context_pack",
                key="context_files[3].path", score=200, upstream_exact=True,
            ),
            "regression-test/suites/correctness_p0/test_orderby_mod.groovy": apply_patch_plan.PathHit(
                path="regression-test/suites/correctness_p0/test_orderby_mod.groovy", origin="context_pack",
                key="context_files[4].path", score=210, upstream_exact=True,
            ),
        }

        selected = apply_patch_plan.collect_tests_from_ranked(
            ranked, max_items=12, exact_identifiers=["mod"]
        )

        self.assertEqual([
            "be/test/vec/function/function_arithmetic_test.cpp",
            "regression-test/suites/query_p0/test_mod.groovy",
        ], selected)

    def test_short_callable_manifest_rejects_incidental_production_matches(self) -> None:
        ranked = {
            path: apply_patch_plan.PathHit(
                path=path,
                origin="context_pack",
                key=f"context_files[{index}].path",
                score=220 - index,
                upstream_exact=True,
            )
            for index, path in enumerate([
                "be/src/vec/functions/modulo.cpp",
                "fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java",
                "be/src/service/arrow_flight/flight_sql_info.cpp",
                "be/src/util/pretty_printer.h",
                "be/src/vec/functions/url/tldLookup.generated.cpp",
            ])
        }

        allowed, review, _ = apply_patch_plan.collect_prod_from_ranked(
            ranked,
            max_items=6,
            min_score=35,
            exact_identifiers=["mod"],
            query_hint="Issue 51062 BE vectorized arithmetic: mod(int_1, tiny_1) fails",
        )

        self.assertEqual(["be/src/vec/functions/modulo.cpp"], allowed)
        self.assertIn("fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java", review)
        self.assertIn("be/src/service/arrow_flight/flight_sql_info.cpp", review)

    def test_explicit_root_cause_paths_focus_manifest_scope(self) -> None:
        context = {
            "context_files": [
                {
                    "path": "fe/fe-core/src/main/java/org/apache/doris/nereids/"
                            "trees/plans/commands/info/BaseViewInfo.java",
                    "score": 180.0,
                    "priority": "high",
                    "source": "root-cause",
                },
                {
                    "path": "fe/fe-core/src/main/java/org/apache/doris/nereids/"
                            "rules/analysis/NormalizeAggregate.java",
                    "score": 170.0,
                    "priority": "high",
                    "source": "repo-index",
                },
                {
                    "path": "regression-test/suites/ddl_p0/create_view_nereids/"
                            "test_create_view_nereids.groovy",
                    "score": 160.0,
                    "priority": "high",
                    "source": "root-cause",
                },
                {
                    "path": "fe/fe-core/src/test/java/org/apache/doris/nereids/"
                            "rules/analysis/NormalizeAggregateTest.java",
                    "score": 150.0,
                    "priority": "high",
                    "source": "repo-index",
                },
            ]
        }

        ranked = apply_patch_plan.collect_ranked_paths({}, context, {})
        allowed, review, _ = apply_patch_plan.collect_prod_from_ranked(
            ranked, max_items=6, min_score=35
        )
        tests = apply_patch_plan.collect_tests_from_ranked(ranked, max_items=12)

        self.assertEqual(
            [
                "fe/fe-core/src/main/java/org/apache/doris/nereids/"
                "trees/plans/commands/info/BaseViewInfo.java"
            ],
            allowed,
        )
        self.assertIn(
            "fe/fe-core/src/main/java/org/apache/doris/nereids/"
            "rules/analysis/NormalizeAggregate.java",
            review,
        )
        self.assertEqual(
            [
                "regression-test/suites/ddl_p0/create_view_nereids/"
                "test_create_view_nereids.groovy"
            ],
            tests,
        )

    def test_selected_groovy_suite_adds_existing_expected_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            output = repo / "regression-test/data/query_p0/test_split.out"
            output.parent.mkdir(parents=True)
            output.write_text("-- expected", encoding="utf-8")

            selected = apply_patch_plan.add_paired_regression_outputs(
                ["regression-test/suites/query_p0/test_split.groovy"],
                repo,
            )

        self.assertEqual(
            [
                "regression-test/suites/query_p0/test_split.groovy",
                "regression-test/data/query_p0/test_split.out",
            ],
            selected,
        )

    def test_identifier_counter_keeps_sql_literals_without_counting_comment_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.groovy"
            path.write_text(
                "sql \"select '/*'\"\n"
                "// sql \"select split_by_string('', ',')\"\n"
                "/*\n"
                "sql \"select split_by_string('', ',')\"\n"
                "*/\n"
                "testFoldConst(\"select split_by_string('', ',')\")\n",
                encoding="utf-8",
            )

            count = apply_patch_plan.active_identifier_occurrence_count(path, ["split_by_string"])

        self.assertEqual(1, count)

    def test_identifier_counter_matches_property_key_and_camel_case_field(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "RestoreJob.java"
            path.write_text(
                'properties.put("reserve_replica", "true");\n'
                "private boolean reserveReplica = false;\n",
                encoding="utf-8",
            )

            count = apply_patch_plan.active_identifier_occurrence_count(
                path, ["reserve_replica"]
            )

        self.assertEqual(2, count)

    def test_exact_production_keeps_directly_related_unit_test(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            regression_path = "regression-test/suites/restore_p0/test_restore.groovy"
            regression = repo / regression_path
            regression.parent.mkdir(parents=True)
            regression.write_text('"reserve_replica" = "true"\n', encoding="utf-8")
            unit_path = "fe/fe-core/src/test/java/org/apache/doris/backup/RestoreJobTest.java"
            unit = repo / unit_path
            unit.parent.mkdir(parents=True)
            unit.write_text("class RestoreJobTest {}\n", encoding="utf-8")
            ranked = {
                "fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java":
                    apply_patch_plan.PathHit(
                        path="fe/fe-core/src/main/java/org/apache/doris/backup/RestoreJob.java",
                        origin="context_pack",
                        key="context_files[0].path",
                        score=200,
                        upstream_exact=True,
                    ),
                regression_path: apply_patch_plan.PathHit(
                    path=regression_path,
                    origin="context_pack",
                    key="context_files[1].path",
                    score=190,
                    upstream_exact=True,
                ),
                unit_path: apply_patch_plan.PathHit(
                    path=unit_path,
                    origin="context_pack",
                    key="context_files[2].path",
                    score=100,
                ),
            }

            selected = apply_patch_plan.collect_tests_from_ranked(
                ranked,
                max_items=12,
                repo_dir=repo,
                exact_identifiers=["reserve_replica"],
            )

        self.assertEqual([unit_path, regression_path], selected)

    def test_exact_production_keeps_direct_include_companion_editable(self) -> None:
        context = {
            "context_files": [
                {
                    "path": "be/src/vec/functions/int_div.cpp",
                    "score": 175.0,
                    "priority": "high",
                    "source": "heuristic",
                    "reason": "Exact identifier overlap: int_divide (file content)",
                },
                {
                    "path": "be/src/vec/functions/int_div.h",
                    "score": 174.5,
                    "priority": "high",
                    "source": "direct-include-companion",
                    "reason": (
                        "Direct repository header included by "
                        "be/src/vec/functions/int_div.cpp"
                    ),
                },
                {
                    "path": "fe/fe-core/src/main/java/org/apache/doris/analysis/"
                            "ArithmeticExpr.java",
                    "score": 160.0,
                    "priority": "high",
                    "source": "repo-index",
                },
            ]
        }

        ranked = apply_patch_plan.collect_ranked_paths({}, context, {})
        allowed, review, _ = apply_patch_plan.collect_prod_from_ranked(
            ranked,
            max_items=6,
            min_score=35,
        )

        self.assertEqual(
            [
                "be/src/vec/functions/int_div.cpp",
                "be/src/vec/functions/int_div.h",
            ],
            allowed,
        )
        self.assertIn(
            "fe/fe-core/src/main/java/org/apache/doris/analysis/ArithmeticExpr.java",
            review,
        )

    def test_candidate_patch_paths_are_exact_and_include_expected_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            patch = Path(tmp) / "candidate.patch"
            patch.write_text(
                "diff --git a/be/src/vec/functions/function_string.h b/be/src/vec/functions/function_string.h\n"
                "diff --git a/regression-test/data/query_p0/test.out b/regression-test/data/query_p0/test.out\n",
                encoding="utf-8",
            )
            self.assertEqual(
                [
                    "be/src/vec/functions/function_string.h",
                    "regression-test/data/query_p0/test.out",
                ],
                apply_patch_plan.parse_candidate_patch_paths(str(patch)),
            )
            self.assertTrue(apply_patch_plan.is_test_artifact_path("regression-test/data/query_p0/test.out"))

    def test_candidate_patch_rejects_rename(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            patch = Path(tmp) / "candidate.patch"
            patch.write_text("diff --git a/be/src/old.cpp b/be/src/new.cpp\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "rename is not supported"):
                apply_patch_plan.parse_candidate_patch_paths(str(patch))

    def test_source_and_header_form_one_localization_group(self) -> None:
        ranked = {
            "be/src/vec/functions/int_div.cpp": apply_patch_plan.PathHit(
                path="be/src/vec/functions/int_div.cpp",
                origin="context_pack",
                key="context_files[0].path",
                score=180,
            ),
            "be/src/vec/functions/int_div.h": apply_patch_plan.PathHit(
                path="be/src/vec/functions/int_div.h",
                origin="context_pack",
                key="context_files[1].path",
                score=178,
            ),
            "be/src/vec/functions/other.cpp": apply_patch_plan.PathHit(
                path="be/src/vec/functions/other.cpp",
                origin="context_pack",
                key="context_files[2].path",
                score=150,
            ),
        }

        allowed, review, decision = apply_patch_plan.resolve_localization(
            list(ranked), ranked, ambiguity_score_gap=10
        )

        self.assertEqual(
            ["be/src/vec/functions/int_div.cpp", "be/src/vec/functions/int_div.h"],
            allowed,
        )
        self.assertEqual(["be/src/vec/functions/other.cpp"], review)
        self.assertEqual("resolved", decision["decision"])
        self.assertEqual(2, len(decision["candidate_groups"]))

    def test_close_implementation_groups_block_editable_scope(self) -> None:
        ranked = {
            path: apply_patch_plan.PathHit(
                path=path,
                origin="context_pack",
                key=f"context_files[{index}].path",
                score=score,
            )
            for index, (path, score) in enumerate([
                ("be/src/vec/functions/modulo.cpp", 180),
                ("fe/fe-core/src/main/java/org/apache/doris/nereids/trees/expressions/Mod.java", 174),
            ])
        }

        allowed, review, decision = apply_patch_plan.resolve_localization(
            list(ranked), ranked, ambiguity_score_gap=10
        )

        self.assertEqual([], allowed)
        self.assertEqual(set(ranked), set(review))
        self.assertEqual("ambiguous", decision["decision"])
        self.assertTrue(decision["human_selection_required"])
        self.assertEqual(2, len(decision["ambiguous_group_ids"]))

    def test_human_group_selection_resolves_only_reviewed_group(self) -> None:
        ranked = {
            "be/src/a.cpp": apply_patch_plan.PathHit(
                path="be/src/a.cpp", origin="context_pack", key="a", score=100
            ),
            "be/src/b.cpp": apply_patch_plan.PathHit(
                path="be/src/b.cpp", origin="context_pack", key="b", score=99
            ),
        }
        groups = apply_patch_plan.build_localization_groups(list(ranked), ranked)
        selected = groups[1]["group_id"]

        allowed, review, decision = apply_patch_plan.resolve_localization(
            list(ranked),
            ranked,
            ambiguity_score_gap=10,
            selected_group_id=selected,
        )

        self.assertEqual(groups[1]["files"], allowed)
        self.assertEqual(groups[0]["files"], review)
        self.assertEqual("human_selected", decision["decision"])
        self.assertFalse(decision["human_selection_required"])

    def test_declared_root_cause_files_form_one_authoritative_group(self) -> None:
        ranked = {
            path: apply_patch_plan.PathHit(
                path=path,
                origin="context_pack",
                key=f"context_files[{index}].path",
                score=180 - index,
                upstream_source="root-cause",
            )
            for index, path in enumerate([
                "fe/fe-core/src/main/java/org/apache/doris/A.java",
                "fe/fe-core/src/main/java/org/apache/doris/B.java",
            ])
        }

        allowed, review, decision = apply_patch_plan.resolve_localization(
            list(ranked), ranked, ambiguity_score_gap=10
        )

        self.assertEqual(list(ranked), allowed)
        self.assertEqual([], review)
        self.assertEqual("resolved", decision["decision"])
        self.assertEqual(1, len(decision["candidate_groups"]))

    def test_unknown_human_group_selection_is_rejected(self) -> None:
        ranked = {
            "be/src/a.cpp": apply_patch_plan.PathHit(
                path="be/src/a.cpp", origin="context_pack", key="a", score=100
            )
        }
        with self.assertRaisesRegex(ValueError, "unknown --select-localization-group"):
            apply_patch_plan.resolve_localization(
                list(ranked),
                ranked,
                ambiguity_score_gap=10,
                selected_group_id="localization-does-not-exist",
            )

    def test_manifest_blocks_ambiguous_groups_and_clears_allowed_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            patch_plan = root / "patch-plan.json"
            context_pack = root / "context-pack.json"
            spec_change = root / "spec-change.json"
            evidence = root / "evidence.yaml"
            patch_plan.write_text(
                '{"task":{"query":"wrong result in expression evaluation"},'
                '"patch_permission":{"status":"patch_allowed"}}',
                encoding="utf-8",
            )
            context_pack.write_text(
                '{"context_files":['
                '{"path":"be/src/vec/functions/a.cpp","score":100,'
                '"reason":"Exact identifier overlap: expression"},'
                '{"path":"be/src/vec/functions/b.cpp","score":92,'
                '"reason":"Exact identifier overlap: expression"}]}',
                encoding="utf-8",
            )
            spec_change.write_text("{}", encoding="utf-8")
            evidence.write_text(
                "evidence:\n  reproduction:\n    status: imported_from_issue\n",
                encoding="utf-8",
            )
            args = SimpleNamespace(
                patch_plan=str(patch_plan),
                context_pack=str(context_pack),
                spec_change=str(spec_change),
                evidence=str(evidence),
                candidate_patch=None,
                max_allowed_files=6,
                min_allowed_file_score=35,
                max_allowed_test_files=12,
                allow_test_only=False,
                force_allow_manifest=False,
                required_test=[],
                ambiguity_score_gap=10,
                select_localization_group="",
            )

            manifest = apply_patch_plan.build_manifest(args)
            args.force_allow_manifest = True
            args.allow_test_only = True
            forced_manifest = apply_patch_plan.build_manifest(args)

        self.assertEqual("investigation_only", manifest["mode"])
        self.assertEqual([], manifest["allowed_files"])
        self.assertEqual("ambiguous", manifest["localization"]["decision"])
        self.assertTrue(
            any(reason.startswith("localization_ambiguous:") for reason in manifest["blocked_reasons"])
        )
        self.assertEqual(
            {"be/src/vec/functions/a.cpp", "be/src/vec/functions/b.cpp"},
            set(manifest["review_context_files"]),
        )
        self.assertEqual("investigation_only", forced_manifest["mode"])
        self.assertEqual([], forced_manifest["allowed_files"])


if __name__ == "__main__":
    unittest.main()
