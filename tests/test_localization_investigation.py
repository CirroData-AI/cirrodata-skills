from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
import contextlib
import io
from unittest import mock
from pathlib import Path

import jsonschema

from cirrodata_skills import cli
from cirrodata_skills.localization_investigation import identifier_terms, investigate_run
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.repair_cycle_bootstrap import BootstrapError, create_contract
from scripts.validate_artifact_contract import validate_path, fallback_validate
from cirrodata_skills import localization_investigation as investigation

ROOT = Path(__file__).resolve().parents[1]


class LocalizationInvestigationTest(unittest.TestCase):
    def fixture(self, root: Path, query: str, extra_sources: dict | None = None) -> tuple[Path, Path]:
        repo = root / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        for key, value in (("user.name", "Test"), ("user.email", "test@example.com")):
            subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)
        sources = {"src/Decimal.cpp": "int decimal_shift(int n) { return n; }\n",
                   "test/DecimalTest.cpp": "assert(decimal_shift(0) == 0);\n",
                   "src/CheckInputType.java": "class CheckInputType {}\n",
                   "src/Noise.cpp": "int generic_error = 0;\n"}
        sources.update(extra_sources or {})
        for relative, text in sources.items():
            path = repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "baseline"], check=True)
        workspace = root / "workspace"
        evidence = workspace / "inputs/test-run/issue.md"
        evidence.parent.mkdir(parents=True)
        evidence.write_text(query)
        create_contract(workspace_value=str(workspace), run_id="test-run", repo_value=str(repo),
                        base_ref="HEAD", query=query, evidence_values=[str(evidence)], control_root_value=str(ROOT))
        return workspace, repo

    def test_two_symbol_families_are_read_only_and_do_not_need_a_plan(self):
        for query, expected in (("decimal_shift(0) returns wrong value", "src/Decimal.cpp"),
                                ("CheckInputType rejects a valid input", "src/CheckInputType.java")):
            with self.subTest(query=query), tempfile.TemporaryDirectory() as temporary:
                workspace, repo = self.fixture(Path(temporary), query)
                before = {str(p): p.read_bytes() for p in workspace.rglob("*") if p.is_file()}
                report = investigate_run(workspace, "test-run")
                self.assertIn(expected, [item["path"] for item in report["files"]])
                self.assertNotIn("src/Noise.cpp", [item["path"] for item in report["files"]])
                self.assertEqual([], report["required_tests"])
                self.assertEqual([], report["allowed_files"])
                self.assertFalse(report["automatic_mutation_authorized"])
                self.assertTrue(all(not item["editable"] for item in report["files"]))
                jsonschema.Draft202012Validator(json.loads((ROOT / "schemas/localization-investigation.schema.json").read_text())).validate(report)
                self.assertEqual(before, {str(p): p.read_bytes() for p in workspace.rglob("*") if p.is_file()})
                self.assertEqual(b"", subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain"]))

    def test_generic_prose_does_not_manufacture_a_scope(self):
        self.assertEqual([], identifier_terms("wrong result after loading data"))
        with tempfile.TemporaryDirectory() as temporary:
            workspace, _ = self.fixture(Path(temporary), "wrong result after loading data")
            report = investigate_run(workspace, "test-run")
            self.assertEqual("evidence_required", report["status"])
            self.assertEqual([], report["files"])

    def structured_fixture(self, temporary: str, values: list[dict]) -> tuple[Path, Path]:
        root = Path(temporary)
        repo = root / 'repo'
        repo.mkdir()
        subprocess.run(['git', 'init', '-q', str(repo)], check=True)
        for key, value in (('user.name', 'Test'), ('user.email', 'test@example.com')):
            subprocess.run(['git', '-C', str(repo), 'config', key, value], check=True)
        (repo / 'LimitUnderApply.java').write_text('class LimitUnderApply { Plan build() { return logicalApply(logicalLimit()); } }\n')
        (repo / 'Noise.java').write_text('class Noise { void master(int reported) {} }\n')
        subprocess.run(['git', '-C', str(repo), 'add', '.'], check=True)
        subprocess.run(['git', '-C', str(repo), 'commit', '-qm', 'baseline'], check=True)
        workspace = root / 'workspace'
        inputs = workspace / 'inputs/test-run'
        inputs.mkdir(parents=True)
        paths = []
        for index, value in enumerate(values):
            path = inputs / f'input-{index}.json'
            path.write_text(json.dumps(value))
            paths.append(str(path))
        create_contract(workspace_value=str(workspace), run_id='test-run', repo_value=str(repo), base_ref='HEAD',
                        query='master (reported); -- flattened comment SELECT hidden(x)',
                        evidence_values=paths, control_root_value=str(ROOT))
        return workspace, repo

    def structured_input(self) -> dict:
        return {'schema_version': 'cirrodata.localization-input/v1', 'case_id': 'example',
                'description': 'Correlated subquery returns extra rows',
                'reproduction': {'version': 'master (reported)', 'sql': '-- comment\nSELECT k FROM a WHERE EXISTS (SELECT 1 FROM b LIMIT 0);'},
                'source_policy': {'labels_available': False, 'historical_patch_available': False}}

    def test_bound_structured_sql_preserves_lines_and_does_not_consume_version_prose(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, repo = self.structured_fixture(temporary, [self.structured_input()])
            before = {str(p): p.read_bytes() for p in workspace.rglob('*') if p.is_file()}
            report = investigate_run(workspace, 'test-run')
            self.assertEqual('bound_localization_input', report['problem_features']['query_source']['kind'])
            self.assertNotIn('master', report['search_terms'])
            self.assertIn('LimitUnderApply.java', [f['path'] for f in report['files']])
            self.assertNotIn('Noise.java', [f['path'] for f in report['files']])
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])
            self.assertEqual(before, {str(p): p.read_bytes() for p in workspace.rglob('*') if p.is_file()})
            self.assertEqual(b'', subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain']))

    def test_ambiguous_or_label_bearing_structured_inputs_are_rejected(self):
        for kind in ('multiple', 'labels', 'missing_sql'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                value = self.structured_input()
                if kind == 'labels':
                    value['root_cause_files'] = ['LimitUnderApply.java']
                if kind == 'missing_sql':
                    del value['reproduction']['sql']
                workspace, _ = self.structured_fixture(temporary, [value, value] if kind == 'multiple' else [value])
                with self.assertRaises(QualificationError):
                    investigate_run(workspace, 'test-run')

    def test_sql_callable_alias_discovery_is_case_and_separator_neutral_not_a_fixed_symbol(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, _ = self.fixture(Path(temporary), 'SELECT example_operation(1)', {
                'src/Callable.java': 'class Callable {\n  @Name("example_operation")\n  int exampleOperation(int n) { return n; }\n}\n'})
            report = investigate_run(workspace, 'test-run')
            item = next(f for f in report['files'] if f['path'] == 'src/Callable.java')
            self.assertIn('exampleOperation', item['native_symbol_candidates'])
            self.assertTrue(any(c['kind'] == 'function_definition' for c in item['symbol_evidence']))
            self.assertEqual([], report['allowed_files'])

    def test_assessment_uses_pool_before_display_truncation(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, _ = self.fixture(Path(temporary), "decimal_shift(1)", {
                "src/Other.cpp": "int decimal_shift(int n) { return n + 1; }\n"})
            report = investigate_run(workspace, "test-run", max_files=1)
            self.assertEqual(1, len(report["files"]))
            assessment = report["review_assessment"]
            self.assertEqual("ambiguous", assessment["scope"]["decision"])
            self.assertEqual(2, len(assessment["scope"]["candidate_groups"]))
            self.assertEqual([], assessment["scope"]["minimum_review_files"])
            self.assertEqual([], report["allowed_files"])

    def test_minimum_review_seed_does_not_authorize_required_tests(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, _ = self.fixture(Path(temporary), "decimal_shift(1)")
            report = investigate_run(workspace, "test-run", max_files=1)
            assessment = report["review_assessment"]
            self.assertEqual(["src/Decimal.cpp"], assessment["scope"]["minimum_review_files"])
            self.assertEqual(["test/DecimalTest.cpp"], assessment["tests"]["minimum_review_tests"])
            self.assertEqual([], report["required_tests"])
            self.assertEqual([], report["allowed_test_files"])
            schema = json.loads((ROOT / "schemas/localization-investigation.schema.json").read_text())
            jsonschema.Draft202012Validator(schema).validate(report)
            assessment["tests"]["automatic_waiver"] = True
            with self.assertRaises(jsonschema.ValidationError):
                jsonschema.Draft202012Validator(schema).validate(report)
            assessment["tests"]["automatic_waiver"] = False
            assessment["scope"]["decision"] = "ambiguous"
            with self.assertRaises(jsonschema.ValidationError):
                jsonschema.Draft202012Validator(schema).validate(report)

    def test_sql_literal_and_golden_bind_exact_tree_without_authorizing_tests(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, repo = self.fixture(Path(temporary), "select decimal_shift(1)", {
                "regression-test/suites/functions/decimal.groovy": 'qt_value "select decimal_shift(1)"\n',
                "regression-test/data/functions/decimal.out": '-- !value --\n1\n'})
            report = investigate_run(workspace, "test-run")
            assessment = report["review_assessment"]["tests"]
            self.assertEqual("static_binding_review_required", assessment["sql_regression"])
            self.assertEqual(["test/DecimalTest.cpp", "regression-test/suites/functions/decimal.groovy"],
                             assessment["minimum_review_tests"])
            evidence = assessment["sql_assertion_candidates"][0]["evidence"][0]
            self.assertEqual("bound_static", evidence["golden"]["status"])
            self.assertEqual("unreviewed", evidence["coverage"])
            self.assertEqual(40, len(evidence["golden"]["blob_id"]))
            self.assertEqual([], report["required_tests"])
            schema = json.loads((ROOT / "schemas/localization-investigation.schema.json").read_text())
            jsonschema.Draft202012Validator(schema).validate(report)
            removed = evidence["golden"].pop("block_sha256")
            with self.assertRaises(jsonschema.ValidationError):
                jsonschema.Draft202012Validator(schema).validate(report)
            evidence["golden"]["block_sha256"] = removed
            (repo / "regression-test/data/functions/decimal.out").write_text('-- !value --\n999\n')
            with self.assertRaises(BootstrapError):
                investigate_run(workspace, "test-run")

    def test_late_unique_relevant_sql_binding_survives_setup_and_duplicate_tags(self):
        with tempfile.TemporaryDirectory() as temporary:
            suite = ''.join(f'qt_setup{i} "select 1"\n' for i in range(9))
            suite += ''.join('qt_repeated "select decimal_shift(0)"\n' for _ in range(9))
            suite += 'qt_late "select decimal_shift(1)"\n'
            workspace, _ = self.fixture(Path(temporary), 'select decimal_shift(1)', {
                'regression-test/suites/functions/decimal.groovy': suite,
                'regression-test/data/functions/decimal.out': '-- !late --\n1\n-- !repeated --\n0\n',
            })
            report = investigate_run(workspace, 'test-run')
            row = next(r for r in report['files'] if r['path'].endswith('decimal.groovy'))
            self.assertEqual('late', row['sql_assertion_evidence'][0]['tag'])
            self.assertEqual('bound_static', row['sql_assertion_evidence'][0]['golden']['status'])
            self.assertTrue(all(r['golden']['status'] == 'ambiguous_tag' for r in row['sql_assertion_evidence'][1:]))
            self.assertLessEqual(len(row['sql_assertion_evidence']), 8)
            self.assertEqual([], report['required_tests'])
            self.assertFalse(report['automatic_mutation_authorized'])

    def test_sql_missing_duplicate_or_over_budget_golden_remains_blocked(self):
        for golden, expected in ((None, "file_missing"), ('-- !wrong --\n1\n', "tag_missing"),
                                 ('-- !value --\n1\n-- !value --\n2\n', "ambiguous_tag"),
                                 ('-- !value --\n' + 'x' * 65536, "deferred_budget")):
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as temporary:
                extra = {"regression-test/suites/functions/decimal.groovy": 'qt_value "select decimal_shift(1)"\n'}
                if golden is not None:
                    extra["regression-test/data/functions/decimal.out"] = golden
                workspace, _ = self.fixture(Path(temporary), "select decimal_shift(1)", extra)
                report = investigate_run(workspace, "test-run")
                tests = report["review_assessment"]["tests"]
                self.assertEqual(expected, tests["sql_assertion_candidates"][0]["evidence"][0]["golden"]["status"])
                self.assertEqual("assertion_evidence_required", tests["decision"])
                self.assertEqual([], tests["minimum_review_tests"])

    def test_semantic_owner_requires_types_inside_the_operation_method(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, _ = self.fixture(Path(temporary), "select cast(1 as largeint)", {
                "src/ValueCast.cpp": 'Value castValue(Type t) { return LargeIntValue(1); }\n',
                "src/NoiseCast.cpp": 'Value castValue(Type t) { return value; }\n'
                                     'Value other() { return LargeIntValue(1); }\n'})
            report = investigate_run(workspace, "test-run")
            scope = report["review_assessment"]["scope"]
            self.assertEqual(["src/ValueCast.cpp"], scope["minimum_review_files"])
            self.assertEqual(["largeint"], scope["candidate_groups"][0]["responsibility_evidence"][0]["conversion_target_types"])

    def test_test_references_are_not_assertion_coverage(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, _ = self.fixture(Path(temporary), "decimal_shift(1) wrong")
            report = investigate_run(workspace, "test-run", max_files=1)
            self.assertTrue(report["budget"]["files_truncated"])
            report = investigate_run(workspace, "test-run")
            self.assertIn("test/DecimalTest.cpp", report["test_review_candidates"])
            self.assertEqual([], report["allowed_test_files"])
            self.assertEqual([], report["required_tests"])

    def test_dirty_source_and_input_drift_still_block(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, repo = self.fixture(Path(temporary), "decimal_shift(1)")
            (repo / "src/Noise.cpp").write_text("changed\n")
            with self.assertRaises(BootstrapError):
                investigate_run(workspace, "test-run")
        with tempfile.TemporaryDirectory() as temporary:
            workspace, _ = self.fixture(Path(temporary), "decimal_shift(1)")
            (workspace / "inputs/test-run/issue.md").write_text("changed input")
            with self.assertRaises(BootstrapError):
                investigate_run(workspace, "test-run")

    def test_budget_and_symlink_input_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, _ = self.fixture(Path(temporary), "decimal_shift(1)")
            with self.assertRaises(QualificationError):
                investigate_run(workspace, "test-run", max_files=33)
            contract = workspace / "runs/test-run/repair-cycle-input.json"
            alternate = contract.with_name("original.json")
            contract.rename(alternate)
            contract.symlink_to(alternate)
            with self.assertRaisesRegex(QualificationError, "symlink"):
                investigate_run(workspace, "test-run")

    def test_cli_parser_has_no_scope_or_execution_override(self):
        args = cli.build_parser().parse_args(["replay", "investigate", "--workspace", "/tmp/workspace",
                                              "--run-id", "test-run", "--max-files", "3"])
        self.assertEqual(3, args.max_files)
        self.assertIs(args.handler, cli.command_replay_investigate)

    def test_public_cli_and_schema_reject_authority_in_report(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, _ = self.fixture(Path(temporary), "decimal_shift(1) wrong")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(0, cli.main(["replay", "investigate", "--workspace", str(workspace),
                                               "--run-id", "test-run"]))
            report = json.loads(output.getvalue())
            schema = json.loads((ROOT / "schemas/localization-investigation.schema.json").read_text())
            artifact = Path(temporary) / "investigation.json"
            artifact.write_text(json.dumps(report))
            self.assertEqual("pass", validate_path(artifact, ROOT / "schemas")["status"])
            self.assertEqual([], fallback_validate(report))
            report["allowed_files"] = ["src/Decimal.cpp"]
            artifact.write_text(json.dumps(report))
            self.assertEqual("failure", validate_path(artifact, ROOT / "schemas")["status"])
            self.assertTrue(fallback_validate(report))
            with self.assertRaises(jsonschema.ValidationError):
                jsonschema.Draft202012Validator(schema).validate(report)

    def test_symbol_budget_is_explicit_and_not_a_complete_search_claim(self):
        query = " ".join(f"function_{index}(1)" for index in range(15))
        with tempfile.TemporaryDirectory() as temporary:
            workspace, _ = self.fixture(Path(temporary), query)
            report = investigate_run(workspace, "test-run", max_terms=2)
            self.assertEqual(2, len(report["search_terms"]))
            self.assertTrue(report["budget"]["terms_truncated"])
            self.assertEqual("evidence_required", report["status"])

    def test_common_references_do_not_fill_the_budget(self):
        self.assertNotIn("PROPERTIES", identifier_terms("PROPERTIES('replication_num'='1')"))
        self.assertIn("CLuceneError", identifier_terms("CLuceneError in CLucene"))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            workspace, repo = self.fixture(root, "decimal_shift(1)")
            # Create a new binding after adding a broad reference, not a dirty-source bypass.
            for index in range(65):
                (repo / "src" / f"Broad{index}.cpp").write_text("int common_reference = 0;\n")
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "common references"], check=True)
            evidence = workspace / "inputs/second-run/issue.md"
            evidence.parent.mkdir(parents=True)
            evidence.write_text("common_reference and decimal_shift(1)")
            create_contract(workspace_value=str(workspace), run_id="second-run", repo_value=str(repo),
                            base_ref="HEAD", query=evidence.read_text(), evidence_values=[str(evidence)],
                            control_root_value=str(ROOT))
            report = investigate_run(workspace, "second-run")
            self.assertEqual("common_reference", report["broad_terms"][0]["term"])
            self.assertIn("src/Decimal.cpp", [item["path"] for item in report["files"]])
            self.assertFalse(any("Broad" in item["path"] for item in report["files"]))

    def test_definition_outranks_comment_string_and_plain_reference(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            workspace, repo = self.fixture(root, "decimal_shift(1)")
            for name, text in {
                "AAAComment.cpp": "// int decimal_shift(int n) { return n; }\n",
                "AABString.cpp": 'const char* example = "decimal_shift";\n',
                "AACReference.cpp": "auto x = decimal_shift(1);\n",
            }.items():
                (repo / "src" / name).write_text(text)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "adjacent noise"], check=True)
            evidence = workspace / "inputs/ranked-run/issue.md"
            evidence.parent.mkdir(parents=True)
            evidence.write_text("decimal_shift(1)")
            create_contract(workspace_value=str(workspace), run_id="ranked-run", repo_value=str(repo),
                            base_ref="HEAD", query=evidence.read_text(), evidence_values=[str(evidence)],
                            control_root_value=str(ROOT))
            report = investigate_run(workspace, "ranked-run", max_files=2)
            self.assertEqual("src/Decimal.cpp", report["files"][0]["path"])
            self.assertEqual("function_definition", report["files"][0]["symbol_evidence"][0]["kind"])
            self.assertIn("src/AAAComment.cpp", report["budget"]["excluded_comment_only"])
            self.assertIn("test/DecimalTest.cpp", report["test_review_candidates"])
            self.assertEqual("unreviewed", report["files"][1]["assertion_coverage"])
            self.assertEqual([], report["required_tests"])

    def test_oversize_source_remains_explicitly_uninspected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            workspace, repo = self.fixture(root, "decimal_shift(1)")
            (repo / "src/Decimal.cpp").write_text("int decimal_shift(int n) { return n; }\n" + " " * 70000)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "large source"], check=True)
            evidence = workspace / "inputs/large-run/issue.md"
            evidence.parent.mkdir(parents=True)
            evidence.write_text("decimal_shift(1)")
            create_contract(workspace_value=str(workspace), run_id="large-run", repo_value=str(repo),
                            base_ref="HEAD", query=evidence.read_text(), evidence_values=[str(evidence)],
                            control_root_value=str(ROOT))
            report = investigate_run(workspace, "large-run")
            self.assertIn("src/Decimal.cpp", report["budget"]["inspection_deferred"])
            self.assertLessEqual(report["budget"]["inspected_bytes"], 262144)
            large = next(item for item in report["files"] if item["path"] == "src/Decimal.cpp")
            self.assertEqual([], large["symbol_evidence"])
            self.assertFalse(large["editable"])

    def test_two_conversion_families_find_dynamic_symbols_not_sql_background(self):
        cases = [
            ("literal differs: SELECT CAST(CAST(1 AS DOUBLE) AS LARGEINT) FROM t",
             "src/moved/NumberLiteral.java",
             "class NumberLiteral {\npublic LargeIntLiteral uncheckedCastTo(double v) { return null; }\n}\n",
             "uncheckedCastTo"),
            ("SELECT CAST(raw_value AS DECIMAL(18,4)) FROM t",
             "src/new_layout/castValue.cpp",
             "int convert_decimal(const char* text) { return 0; }\n",
             "convert_decimal"),
        ]
        for query, path, text, symbol in cases:
            with self.subTest(query=query), tempfile.TemporaryDirectory() as temporary:
                workspace, _ = self.fixture(Path(temporary), query, {
                    path: text,
                    "src/AAACommentLiteral.cpp": "// cast double largeint decimal\n",
                    "src/MisleadingLiteral.cpp": "double broadcastLargeint(double value) { return value; }\n",
                    "src/NoiseColumn.cpp": "int raw_value = 0;\n",
                    "test/CastTest.sql": query + ";\n",
                })
                report = investigate_run(workspace, "test-run", max_files=2)
                self.assertEqual([], report["problem_features"]["direct_terms"])
                self.assertEqual(path, report["files"][0]["path"])
                self.assertIn(symbol, report["files"][0]["native_symbol_candidates"])
                self.assertIn("function_definition", [item["kind"] for item in report["files"][0]["symbol_evidence"]])
                self.assertNotIn("src/NoiseColumn.cpp", [item["path"] for item in report["files"]])
                self.assertNotIn("src/MisleadingLiteral.cpp", [item["path"] for item in report["files"]])
                self.assertNotIn("test/CastTest.sql", report["test_review_candidates"])
                self.assertIn("test/CastTest.sql", [r['path'] for r in report['budget']['deferred_test_review']])
                self.assertEqual([], report["allowed_files"])
                self.assertEqual([], report["required_tests"])
                self.assertLessEqual(report["budget"]["total_search_probes"], report["budget"]["max_terms"])

    def test_semantic_probe_budget_and_sql_function_case_are_explicit(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace, _ = self.fixture(Path(temporary), "SELECT CAST(x AS DOUBLE) FROM t")
            report = investigate_run(workspace, "test-run", max_terms=1)
            self.assertTrue(report["budget"]["semantic_probes_truncated"])
            self.assertLessEqual(report["budget"]["total_search_probes"], 1)
        with tempfile.TemporaryDirectory() as temporary:
            workspace, _ = self.fixture(Path(temporary), "SELECT EVALUATE_VALUE(x) FROM t", {
                "src/Other.cpp": "int Evaluate_Value(int n) { return n; }\n"})
            report = investigate_run(workspace, "test-run")
            self.assertIn("Evaluate_Value", report["files"][0]["native_symbol_candidates"])
            self.assertEqual("function_definition", report["files"][0]["symbol_evidence"][0]["kind"])

    def test_input_and_policy_cannot_be_rebound_during_retrieval(self):
        for target_name in ("repair-cycle-input.json", "investigation-semantics.yaml"):
            with self.subTest(target_name=target_name), tempfile.TemporaryDirectory() as temporary:
                workspace, _ = self.fixture(Path(temporary), "decimal_shift(1)")
                original_hash = investigation.sha256_file
                calls = []

                def changed_hash(path):
                    if path.name == target_name:
                        calls.append(path)
                        return "0" * 64 if len(calls) == 1 else "1" * 64
                    return original_hash(path)

                with mock.patch.object(investigation, "sha256_file", side_effect=changed_hash):
                    with self.assertRaisesRegex(QualificationError, "changed during retrieval"):
                        investigate_run(workspace, "test-run")

    def test_semantic_expansion_does_not_displace_explicit_source_symbol(self):
        with tempfile.TemporaryDirectory() as temporary:
            query = "SpecificCastRule fails for a literal: SELECT CAST(x AS DOUBLE) FROM t"
            workspace, _ = self.fixture(Path(temporary), query, {
                "src/SpecificCastRule.java": "class SpecificCastRule {}\n",
                "src/GenericLiteral.java": "class GenericLiteral {\npublic double uncheckedCastTo(int n) { return n; }\n}\n",
            })
            report = investigate_run(workspace, "test-run", max_files=1)
            self.assertEqual("src/SpecificCastRule.java", report["files"][0]["path"])
            self.assertEqual(["SpecificCastRule"], report["files"][0]["direct_term_matches"])
            self.assertEqual(5, report["files"][0]["direct_evidence_strength"])
            self.assertEqual([], report["allowed_files"])
