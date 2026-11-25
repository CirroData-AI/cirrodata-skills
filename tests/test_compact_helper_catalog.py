import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from cirrodata_skills import helper_continuations as navigation
from cirrodata_skills.investigation_cycle import action_status
from cirrodata_skills.qualification import QualificationError
from tests import test_unbound_helper_navigation as fixtures


class CompactHelperCatalogTest(unittest.TestCase):
    def test_lossless_filename_and_declaration_lookup_preserves_same_proposal_identity(self):
        paths = ['regression-test/framework/a/Check.groovy',
                 'regression-test/framework/b/Check.groovy', 'x/Bound.groovy']
        catalog = navigation.declaration_catalog(
            {'check': [{'path': 'x/Bound.groovy', 'line': 7, 'signature': 'void check(String q) {'}]},
            [{'path': 'x/Bound.groovy', 'blob_id': 'a' * 40}], indexed_files=paths)
        legacy = copy.deepcopy(catalog)
        legacy['files'] = list(navigation.filename_records(catalog))
        legacy.pop('file_encoding')
        query = [{'written_argument_count': 1}]
        for mode in (catalog, navigation.DeclarationLookup(catalog)):
            self.assertEqual(navigation.helper_candidates(legacy, 'check', 'suite.groovy', query),
                             navigation.helper_candidates(mode, 'check', 'suite.groovy', query))
            self.assertEqual(navigation.filename_targets(legacy, 'Check'), navigation.filename_targets(mode, 'Check'))
            target = navigation.filename_targets(mode, 'Bound')[0]
            self.assertEqual('a' * 40, target['blob_id'])
            kwargs = dict(source_path='suite.groovy', source_blob='b' * 40,
                          event={'fragment_report_sha256': 'c' * 64},
                          fragment={'excerpt_sha256': 'd' * 64, 'offset': 2}, binding={})
            old = navigation.declaration_question({'id': 'q', 'path': 'suite.groovy', 'blob_id': 'b' * 40},
                {**navigation.filename_targets(legacy, 'Check')[0], 'symbol': 'compare'}, query, **kwargs)
            new = navigation.declaration_question({'id': 'q', 'path': 'suite.groovy', 'blob_id': 'b' * 40},
                {**navigation.filename_targets(mode, 'Check')[0], 'symbol': 'compare'}, query, **kwargs)
            self.assertEqual(old, new)
            self.assertEqual(2, new['written_dependency']['filename_candidate_count'])
            self.assertTrue(new['requires_tree_binding'])
        self.assertLess(catalog['retained_bytes'], catalog['admission_bytes'])

    def test_legacy_byte_truncation_and_framework_priority_are_not_expanded_by_encoding(self):
        paths = ['regression-test/framework/' + 'z' * 900 + '/' + str(i) + '.groovy' for i in range(400)]
        catalog = navigation.declaration_catalog({}, [], indexed_files=paths)
        expected, size = [], 0
        for path in sorted(paths):
            row = {'path': path, 'type_name': Path(path).stem, 'blob_id': None}
            cost = len(json.dumps(row, ensure_ascii=False).encode())
            if size + cost > 262144:
                break
            expected.append(row)
            size += cost
        self.assertTrue(catalog['truncated'])
        self.assertEqual(expected, list(navigation.filename_records(catalog)))
        self.assertEqual(size, catalog['admission_bytes'])
        self.assertLess(catalog['retained_bytes'], size)
        self.assertEqual(0, catalog['source_bytes_read'] + catalog['metadata_tree_lookups'])

    def test_lookup_is_lazy_and_decodes_only_once_per_feedback_object(self):
        catalog = navigation.declaration_catalog({}, [], indexed_files=['framework/Check.groovy'])
        original = navigation.filename_records
        with mock.patch.object(navigation, 'filename_records', wraps=original) as decode:
            lookup = navigation.DeclarationLookup(catalog)
            self.assertEqual([], navigation.helper_candidates(lookup, 'missing', 'x.groovy', []))
            self.assertEqual(0, decode.call_count)
            first = navigation.filename_targets(lookup, 'Check')
            self.assertEqual(first, navigation.filename_targets(lookup, 'Check'))
            self.assertEqual(1, decode.call_count)
            self.assertEqual(first, navigation.filename_targets(navigation.DeclarationLookup(catalog), 'Check'))
            self.assertEqual(2, decode.call_count)

    def test_unknown_or_unversioned_compact_encoding_is_rejected(self):
        for catalog in ({'files': ['x/Check.groovy']},
                        {'file_encoding': 'unknown', 'files': []}):
            with self.assertRaises(ValueError):
                navigation.filename_targets(navigation.DeclarationLookup(catalog), 'Check')

    def test_decoder_code_drift_rejects_existing_action_history(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace, *_ = fixtures.UnboundHelperNavigationTest().fixture(directory)
            read = Path.read_bytes
            def drift(path):
                data = read(path)
                return data + b'\n# decoder drift\n' if path.name == 'helper_continuations.py' else data
            with mock.patch.object(Path, 'read_bytes', drift), self.assertRaisesRegex(QualificationError, 'action history binding drift'):
                action_status(workspace, 'business')


if __name__ == '__main__':
    unittest.main()
