from types import SimpleNamespace
import unittest

from cirrodata_skills.business_navigation import BusinessSymbols


class CompanionSamplingTest(unittest.TestCase):
    def entry(self, count, focus=()):
        names=[f'Rule{chr(65+i)}' for i in range(count)]
        fake=SimpleNamespace(classes={name:[{'name':name,'path':f'rules/{name}.java',
            'kind':'class','language':'java','line':1,'signature':f'class {name}'}] for name in names},
            declared_functions={})
        text='package engine;\n'+''.join(f'import rules.{n};\n' for n in names)+(
            'class WidgetCommand {\n @Override public void run() {\n')+''.join(
            f'  new {n}();\n' for n in names)+' }\n}'
        candidate={'operation_id':'unmapped_description_declared_type','indexed_type':'WidgetCommand',
            'statement_name_compounds':[['show','widget']],'declared_focus_terms':list(focus)}
        return BusinessSymbols.entry_companions(fake,text,'engine/WidgetCommand.java',candidate)

    def test_late_written_constructor_survives_without_increasing_four_target_limit(self):
        evidence,selected,truncated=self.entry(7)
        self.assertEqual(4,len(selected));self.assertTrue(truncated)
        names={r['symbol'] for r in selected}
        self.assertIn('RuleA',names);self.assertIn('RuleG',names)
        deferred={r['symbol'] for r in evidence['deferred_type_candidates']}
        self.assertFalse(names & deferred)
        self.assertEqual(7,len(names|deferred))
        self.assertTrue(all(r['necessary_companion'] is False for r in selected))

    def test_small_candidate_set_retains_original_order_and_no_fabricated_target(self):
        _,selected,truncated=self.entry(3)
        self.assertEqual(['RuleA','RuleB','RuleC'],[r['symbol'] for r in selected])
        self.assertFalse(truncated)

    def test_explicit_focus_keeps_priority_while_other_sources_retain_span(self):
        _,selected,_=self.entry(7,('b',))
        self.assertEqual('RuleB',selected[0]['symbol'])
        self.assertIn('RuleG',{r['symbol'] for r in selected})
