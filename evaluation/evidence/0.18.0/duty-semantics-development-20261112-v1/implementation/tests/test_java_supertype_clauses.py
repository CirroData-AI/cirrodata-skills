import json
from pathlib import Path
import tempfile
import unittest

from cirrodata_skills.java_written_types import declared_bases
from cirrodata_skills.java_navigation import java_layout
from cirrodata_skills.java_entry_navigation import entry_evidence
from cirrodata_skills.index_binding import validate_index, IndexBindingError
from cirrodata_skills.relation_index import query_relations
from scripts.build_repo_index import build_index
from tests import test_localization_investigation as fixtures


class JavaSupertypeClausesTest(unittest.TestCase):
    def test_generic_bound_is_not_parent_and_interfaces_are_retained(self):
        text = 'package node; import base.Parent; import api.Left; import api.Right;\n'
        text += 'class Node<T extends Fake> extends Parent<T> implements Left, Right {}'
        rows = [r for r in java_layout(text)['records'] if r['kind'] == 'java_inheritance']
        self.assertEqual(['base.Parent', 'api.Left', 'api.Right'], [r['target_qualified_name'] for r in rows])
        self.assertNotIn('Fake', [r['target_key'] for r in rows])

    def test_interface_multiple_extends_and_nested_import_are_exact_written_candidates(self):
        rows = [r for r in java_layout('package a; import api.Outer; interface X extends Outer.Inner, api.Other {}')['records']
                if r['kind'] == 'java_inheritance']
        self.assertEqual(['api.Outer.Inner', 'api.Other'], [r['target_qualified_name'] for r in rows])
        value = entry_evidence('package a; class X extends Outer.Inner {}', 'X')
        self.assertEqual('a.Outer.Inner', value['parents'][0]['target_qualified_name'])

    def test_truncation_unbalanced_and_invalid_parent_never_choose_a_generic_bound(self):
        for text in ('class X<T extends Fake extends Parent', 'class X extends Parent & Other',
                     'class X<T<A<B<C<D>>>>> extends Parent'):
            rows, gap = declared_bases(text, 'X')
            self.assertEqual([], rows)
            self.assertIsNotNone(gap)
        rows, gap = declared_bases('class X implements A,B,C', 'X', limit=2)
        self.assertEqual(2, len(rows))
        self.assertEqual('declared_base_limit', gap)

    def test_bound_old_index_remains_auditable_but_fresh_navigation_requires_rebuild(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _, repo = fixtures.LocalizationInvestigationTest().fixture(root, 'Node behavior', {
                'node/Node.java': 'package node; class Node<T extends Fake> extends Parent<T> {}',
                'node/Parent.java': 'package node; class Parent<T> {}'})
            index = root / 'index'
            build_index(repo, index, 512, False, [], True)
            binding = validate_index(repo, index)
            query_relations(repo, index, binding['head_sha'], ['node'])
            path = index / 'summary.json'
            summary = json.loads(path.read_bytes())
            summary['repository_binding']['producer_version'] = '2026-11-09-v2.28-navigation-only-declarations'
            path.write_text(json.dumps(summary))
            self.assertEqual('bound', validate_index(repo, index)['status'])
            with self.assertRaisesRegex(IndexBindingError, 'RELATION_JAVA_SUPERTYPE_REBUILD_REQUIRED'):
                query_relations(repo, index, binding['head_sha'], ['node'])
