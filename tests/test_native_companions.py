import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from cirrodata_skills.native_companions import NativeCompanions, target_declarations


class NativeCompanionsTest(unittest.TestCase):
    def catalog(self, root, paths, limit=65536):
        path = Path(root) / 'files.jsonl'
        path.write_text(''.join(json.dumps({'path': p, 'is_test': False}) + '\n' for p in paths))
        return NativeCompanions(Path(root), available_metadata_bytes=limit,
            files_sha256=hashlib.sha256(path.read_bytes()).hexdigest())

    def test_written_include_and_qualified_use_require_unique_indexed_header(self):
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.catalog(directory, ['src/value_traits.h'])
            source = '#include "value_traits.h"\nusing T = ValueTraits::ResultOfValue;\n'
            rows, gaps, truncated = catalog.candidates(source, 'src/operation.cpp')
            self.assertEqual([], gaps)
            self.assertFalse(truncated)
            self.assertEqual('src/value_traits.h', rows[0]['path'])
            self.assertEqual(['ResultOfValue'], rows[0]['referenced_members'])
            self.assertTrue(target_declarations('namespace ValueTraits { struct ResultOfValue {}; }', rows[0]))
            self.assertFalse(target_declarations('// namespace ValueTraits { struct ResultOfValue {}; }', rows[0]))
            self.assertFalse(target_declarations('namespace Other { struct ResultOfValue {}; }', rows[0]))
            self.assertFalse(rows[0]['necessary_companion'])
            self.assertFalse(rows[0]['compiler_resolution_verified'])
            many = '#include "value_traits.h"\n' + '\n'.join(f'using T{i} = ValueTraits::Member{i};' for i in range(9))
            rows, _, truncated = catalog.candidates(many, 'src/operation.cpp')
            self.assertTrue(truncated)
            self.assertEqual(8, len(rows[0]['referenced_members']))

    def test_includes_alone_strings_comments_and_unsafe_paths_do_not_link(self):
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.catalog(directory, ['src/value_traits.h'])
            for text in ('#include "value_traits.h"\n',
                         '#include "value_traits.h"\n// ValueTraits::ResultOfValue\n',
                         '#include "value_traits.h"\nchar* s = "ValueTraits::ResultOfValue";\n',
                         '#include "../value_traits.h"\nusing T = ValueTraits::ResultOfValue;',
                         '#include <value_traits.h>\nusing T = ValueTraits::ResultOfValue;'):
                with self.subTest(text=text):
                    self.assertEqual([], catalog.candidates(text, 'src/operation.cpp')[0])

    def test_ambiguous_suffix_is_explicit_and_metadata_budget_is_shared(self):
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.catalog(directory, ['one/value_traits.h', 'two/value_traits.h'])
            source = '#include "value_traits.h"\nusing T = ValueTraits::ResultOfValue;'
            rows, gaps, _ = catalog.candidates(source, 'src/operation.cpp')
            self.assertEqual([], rows)
            self.assertEqual('ambiguous_index_suffix', gaps[0]['status'])
            self.assertEqual(2, gaps[0]['candidate_count'])
            catalog = self.catalog(directory, ['one/value_traits.h'], limit=0)
            self.assertEqual('deferred_shared_metadata_budget', catalog.stats()['status'])
            self.assertEqual(0, catalog.stats()['metadata_bytes'])
            self.assertEqual([], catalog.candidates(source, 'src/operation.cpp')[0])

    def test_native_companion_is_inspected_read_only_without_expanding_budgets(self):
        from tests.test_business_navigation import BusinessNavigationTest
        with tempfile.TemporaryDirectory() as directory:
            report = BusinessNavigationTest().report(directory, 'Wrong boundary result',
                'SELECT custom_value(CAST(x AS INT));', {
                    'native/operation.cpp': '#include "value_traits.h"\nstruct CallableName { static constexpr auto name = "custom_value"; };\nusing R = ValueTraits::ResultOfValue;',
                    'native/value_traits.h': 'namespace ValueTraits { struct ResultOfValue {}; }',
                })
            self.assertIn('native/value_traits.h', [r['path'] for r in report['files']])
            evidence = report['budget']['native_companions']
            self.assertEqual('declarations_co_present_not_cpp_lookup_proof', evidence['records'][0]['target_status'])
            self.assertLessEqual(evidence['shared_metadata_bytes'], evidence['shared_metadata_byte_limit'])
            self.assertLessEqual(report['budget']['inspected_bytes'], 262144)
            self.assertEqual([], report['allowed_files'])
            self.assertEqual([], report['required_tests'])

