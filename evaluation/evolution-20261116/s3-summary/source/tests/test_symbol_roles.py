import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest

from cirrodata_skills.business_navigation import BusinessSymbols
from cirrodata_skills.deferred_source_navigation import deferred_type_requests
from cirrodata_skills.index_binding import IndexBindingError, validate_index
from cirrodata_skills.symbol_roles import NAVIGATION_ONLY, ranking_symbols, require_scoped_ranking
from scripts import build_repo_index, context_pack
from tests import test_localization_investigation as fixtures
from tests.test_business_navigation import POLICY
from cirrodata_skills.sql_problem_features import project_problem


class SymbolRoleTest(unittest.TestCase):
    def navigation_symbol(self, path='regression-test/framework/Harness.groovy', name='executeMysqlLoad'):
        return {'path': path, 'name': name, 'kind': 'method', 'line': 2,
                'signature': 'void ' + name + '(String value) {',
                'retrieval_role': NAVIGATION_ONLY, 'extraction_method': 'regex'}

    def test_only_unmarked_legacy_symbols_enter_generic_ranking(self):
        legacy = {'name': 'known', 'kind': 'method'}
        unknown = {**legacy, 'retrieval_role': 'unreviewed_future_role'}
        self.assertEqual([legacy], ranking_symbols([self.navigation_symbol(), unknown, legacy]))
        # Filtering before caps must not let supplementary declarations starve
        # the legacy ranking evidence that follows them.
        self.assertEqual([legacy], ranking_symbols([self.navigation_symbol()] * 200 + [legacy]))

    def test_navigation_symbols_do_not_add_tokens_semantic_or_expansion_score(self):
        path = 'regression-test/framework/Harness.groovy'
        row = self.navigation_symbol(path, 'executeLoadCloseReadFinish')
        plan = {'task': {'query': 'Vectorized modulo has invalid argument for minimal signed remainder. SELECT mod(k, d);', 'task_type': 'bugfix'},
                'patch_permission': {'status': 'investigation_only'}}
        tokens = context_pack.tokenize(plan['task']['query'])
        record = {'tokens': [], 'module': 'Framework', 'language': 'groovy'}
        empty = context_pack.score_file(path, record, [], tokens, [], {}, plan)
        marked = context_pack.score_file(path, record, [], tokens, [], {path: [row]}, plan)
        self.assertEqual(empty, marked)
        self.assertEqual((0.0, []), context_pack.semantic_symbol_bonus([row], tokens, plan))
        terms = {'execute', 'load', 'close', 'read', 'finish'}
        self.assertEqual(context_pack.production_expansion_score(path, [], terms),
                         context_pack.production_expansion_score(path, [row], terms))
        expansion = {'terms': sorted(terms), 'sql_hints': ['executeLoadCloseReadFinish']}
        self.assertEqual(context_pack.classify_production_candidate(path, [], expansion, plan),
                         context_pack.classify_production_candidate(path, [row], expansion, plan))
        legacy = {k: v for k, v in row.items() if k != 'retrieval_role'}
        self.assertGreater(context_pack.semantic_symbol_bonus([legacy], tokens, plan)[0], 0)

    def test_explicit_source_identifier_evidence_is_not_disabled(self):
        path = 'regression-test/framework/Harness.groovy'
        row = self.navigation_symbol(path, 'compareValues')
        record = {'tokens': [], 'module': 'Framework', 'language': 'groovy'}
        plan = {'task': {'query': 'Investigate compareValues(value)'}}
        empty = context_pack.score_file(path, record, [], set(), [], {path: [row]}, plan)
        exact = context_pack.score_file(path, record, [], set(), [], {path: [row]}, plan,
                                        exact_content_identifiers=['compare_values'])
        self.assertGreater(exact[0], empty[0])
        # The complete symbol map remains available for selected-source snippets
        # and explicit lookups; it is not destructively stripped for ranking.
        self.assertEqual([row], context_pack.build_symbol_map([row])[path])

    def fixture(self, directory):
        root = Path(directory)
        _, repo = fixtures.LocalizationInvestigationTest().fixture(root, 'LOAD DATA LOCAL INFILE', {
            'native/MysqlWriter.cpp': 'Status executeMysqlLoad(int a,\n int b) { return Status::OK(); }\n',
            'business/MysqlEntry.java': 'class MysqlEntry {\n public void executeMysqlLoad() {}\n}',
            'regression-test/framework/Harness.groovy': 'class Harness {\n void compareRows(String query) { }\n}\n',
        })
        index = root / 'index'
        build_repo_index.build_index(repo, index, 512, False, [], True)
        baseline = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD']).decode().strip()
        return repo, index, baseline

    def test_index_preserves_declarations_but_not_their_derived_ranking_tokens(self):
        with tempfile.TemporaryDirectory() as directory:
            repo, index, baseline = self.fixture(directory)
            records = [json.loads(line) for line in (index / 'files.jsonl').read_text().splitlines()]
            helper = next(r for r in records if r['path'] == 'regression-test/framework/Harness.groovy')
            self.assertEqual([], helper['symbols'])
            self.assertNotIn('compare', helper['tokens'])
            self.assertIn('compare_rows', helper['tokens'])  # Existing compound-call evidence is unchanged.
            tests = [json.loads(line) for line in (index / 'tests.jsonl').read_text().splitlines()]
            self.assertEqual(helper['tokens'], next(r for r in tests if r['path'] == helper['path'])['tokens'])
            symbols = [json.loads(line) for line in (index / 'symbols.jsonl').read_text().splitlines()]
            helper_row = next(r for r in symbols if r['name'] == 'compareRows')
            self.assertEqual(NAVIGATION_ONLY, helper_row['retrieval_role'])
            self.assertEqual(2, helper_row['line'])
            legacy = next(r for r in symbols if r['name'] == 'executeMysqlLoad' and r['path'].endswith('.java'))
            self.assertNotIn('retrieval_role', legacy)
            require_scoped_ranking(validate_index(repo, index, baseline))

    def test_business_candidates_exclude_supplementary_rows_but_exact_helper_navigation_survives(self):
        with tempfile.TemporaryDirectory() as directory:
            repo, index, baseline = self.fixture(directory)
            features = project_problem('LOAD DATA LOCAL INFILE', POLICY, [])
            business = BusinessSymbols(repo, index, baseline, features)
            self.assertIn('business/MysqlEntry.java', business.candidates)
            self.assertNotIn('native/MysqlWriter.cpp', business.candidates)
            self.assertTrue(any(r['path'] == 'native/MysqlWriter.cpp'
                                for r in business.declared_functions['executeMysqlLoad']))
            helper = {'path': 'tests/case.groovy', 'blob_id': 'a' * 40,
                      'candidates': [{'helper': 'compareRows', 'line': 4, 'query_sha256': 'b' * 64}]}
            rows, stats = deferred_type_requests([], lambda path: subprocess.check_output(
                ['git', '-C', str(repo), 'rev-parse', baseline + ':' + path]).decode().strip(),
                helper_entries=[helper], declarations=business.declared_functions)
            self.assertEqual(['regression-test/framework/Harness.groovy'], [r['path'] for r in rows])
            self.assertEqual(0, stats['body_bytes_read'])
            self.assertFalse(rows[0]['written_dependency']['necessary_companion'])

    def test_v227_requires_rebuild_without_rewriting_old_bound_index(self):
        with tempfile.TemporaryDirectory() as directory:
            repo, index, baseline = self.fixture(directory)
            summary_path = index / 'summary.json'
            summary = json.loads(summary_path.read_bytes())
            summary['repository_binding']['producer_version'] = '2026-11-09-v2.27-bounded-helper-declarations'
            summary_path.write_text(json.dumps(summary))
            original = summary_path.read_bytes()
            binding = validate_index(repo, index, baseline)  # Old bytes remain verifiable.
            with self.assertRaisesRegex(IndexBindingError, 'INDEX_DECLARATION_SCOPE_UNBOUND.*rebuild'):
                require_scoped_ranking(binding)
            with self.assertRaisesRegex(IndexBindingError, 'INDEX_DECLARATION_SCOPE_UNBOUND'):
                BusinessSymbols(repo, index, baseline, project_problem('LOAD DATA LOCAL INFILE', POLICY, []))
            plan = index.parent / 'plan.json'
            plan.write_text('{}')
            with self.assertRaisesRegex(IndexBindingError, 'INDEX_DECLARATION_SCOPE_UNBOUND'):
                context_pack.build_context_pack(SimpleNamespace(repo_dir=str(repo), index_dir=str(index),
                    patch_plan=str(plan), base_ref=baseline, max_total_context_bytes=4096))
            self.assertEqual(original, summary_path.read_bytes())
            require_scoped_ranking({'producer_version': '2026-11-08-v2.26-compact-bound-index-records'})
