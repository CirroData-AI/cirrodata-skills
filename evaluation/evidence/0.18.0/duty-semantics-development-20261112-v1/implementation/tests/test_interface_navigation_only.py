from types import SimpleNamespace
import unittest

from cirrodata_skills.business_navigation import BusinessSymbols
from cirrodata_skills.java_entry_navigation import entry_evidence
from cirrodata_skills.java_navigation import java_layout
from cirrodata_skills.relation_index import discovery_anchor


class InterfaceNavigationOnlyTest(unittest.TestCase):
    def test_interface_edges_remain_inspectable_without_donating_discovery_score(self):
        text = 'package demo; import api.Marker; class Number extends Base implements Marker {}'
        edges = [r for r in java_layout(text)['records'] if r['kind'] == 'java_inheritance']
        self.assertEqual([True, False], [discovery_anchor(r) for r in edges])
        entry = entry_evidence(text, 'Number')
        self.assertEqual({'demo.Base', 'api.Marker'}, {r['target_qualified_name'] for r in entry['parents']})
        marker = next(r for r in entry['parents'] if r['target_type'] == 'Marker')
        self.assertEqual('interface_declaration_not_business_implementation', marker['deferred_reason'])
        fake = SimpleNamespace(features={'operations': [{'id': 'type_conversion', 'symbol_tokens': ['number']}]},
                               type_keys=['Number'])
        anchors = [{**edge, 'path': 'demo/Number.java', 'line': 1, 'resolution': 'lexical_candidates',
                    'targets': [{'path': 'api/Marker.java', 'symbol': 'Marker'}]}
                   for edge in edges if edge['link_basis'] == 'explicit_implements']
        self.assertEqual({}, BusinessSymbols.inheritance_candidates(fake, anchors))
        self.assertTrue(discovery_anchor({'kind': 'java_type_definition', 'symbol': 'Marker'}))

    def test_interface_cannot_reenter_initial_scope_through_entry_companions(self):
        fake = SimpleNamespace(classes={'Marker': [{'name': 'Marker', 'path': 'api/Marker.java',
            'kind': 'interface', 'language': 'java', 'line': 1, 'signature': 'interface Marker'}]},
            declared_functions={})
        candidate = {'operation_id': 'unmapped_description_declared_type', 'indexed_type': 'WidgetCommand',
                     'statement_name_compounds': [['show', 'widget']]}
        evidence, initial, _ = BusinessSymbols.entry_companions(fake,
            'package demo; import api.Marker; class WidgetCommand implements Marker {\n'
            ' @Override public void run() {}\n}', 'demo/WidgetCommand.java', candidate)
        self.assertEqual([], initial)
        self.assertEqual(['api/Marker.java'], [r['path'] for r in evidence['deferred_type_candidates']])
        self.assertEqual('interface_declaration_not_business_implementation',
                         evidence['deferred_type_candidates'][0]['deferred_reason'])
