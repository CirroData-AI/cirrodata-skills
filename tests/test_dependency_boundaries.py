import unittest

from cirrodata_skills.dependency_boundaries import describe_gitlinks


class DependencyBoundariesTest(unittest.TestCase):
    def test_gitlinks_are_explicit_missing_implementation_not_root_cause_or_permission(self):
        tree = (b'100644 blob ' + b'a' * 40 + b'\tsrc/Owner.cpp\0'
                b'160000 commit ' + b'b' * 40 + b'\tvendor/library\0')
        result = describe_gitlinks(tree)
        self.assertEqual(1, result['total_gitlinks'])
        self.assertEqual(0, result['dependency_blob_read_bytes'])
        self.assertEqual(len(tree), result['metadata_bytes_read'])
        row = result['entries'][0]
        self.assertEqual('vendor/library', row['path'])
        self.assertEqual('b' * 40, row['commit'])
        self.assertFalse(row['dependency_source_read'])
        self.assertFalse(row['editable'])
        self.assertFalse(row['automatic_fetch'])
        self.assertEqual('not_evaluated', row['ownership'])

    def test_boundaries_are_bounded_and_no_submodule_is_not_a_source_failure(self):
        self.assertEqual([], describe_gitlinks(b'')['entries'])
        tree = b''.join(b'160000 commit ' + b'a' * 40 + b'\tvendor/' + str(i).encode() + b'\0'
                        for i in range(20))
        result = describe_gitlinks(tree)
        self.assertEqual(16, len(result['entries']))
        self.assertEqual(20, result['total_gitlinks'])
        self.assertTrue(result['truncated'])

    def test_malformed_unsafe_duplicate_and_unbounded_metadata_are_rejected(self):
        row = b'160000 commit ' + b'a' * 40 + b'\tvendor/library\0'
        for bad in (row + row, row.replace(b'vendor/library', b'../outside'),
                    row.replace(b'commit', b'blob'), b'malformed\0'):
            with self.assertRaises(ValueError):
                describe_gitlinks(bad)
        with self.assertRaises(ValueError):
            describe_gitlinks(row, max_entries=33)
