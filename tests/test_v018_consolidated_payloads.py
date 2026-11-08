import unittest

from evaluation.operators.prepare_v018_consolidated_payloads import FIELDS, normalize, parse


class ConsolidatedPayloadsTest(unittest.TestCase):
    def form(self, decision='Agent草稿（非本人确认）：建议支持。'):
        values = {name: '否' for name in FIELDS}
        values[FIELDS[0]] = 'reviewer'
        values[FIELDS[4]] = decision
        values[FIELDS[5]] = '\n  - `src/a.cpp`：相关上下文。核对实现。'
        values[FIELDS[6]] = '\n  - 组1 required：`src/a.cpp`\n    companion：`src/b.h`\n    只读：`src/c.h`'
        return '## case-one\n\n' + '\n'.join('- ' + k + '：' + v for k, v in values.items())

    def test_proposal_and_agent_markers_are_retained_not_converted_to_approval(self):
        row = parse(self.form())['case-one']
        self.assertEqual('supports_proposal', row['decision_kind'])
        self.assertIn(FIELDS[4], row['draft_marked_fields'])
        self.assertEqual(['src/b.h'], row['proposed_groups'][0]['required_companions'])
        self.assertEqual('relevant_context', row['classifications'][0]['classification'])
        self.assertNotIn('human_approval', row)
        self.assertEqual('evidence_insufficient', parse(self.form('证据不足。'))['case-one']['decision_kind'])
        self.assertEqual('baseline_not_applicable', parse(self.form('基线不适用。'))['case-one']['decision_kind'])

    def test_duplicate_fields_and_cases_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            parse(self.form() + '\n- 本人姓名：another\n')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            parse(self.form() + '\n' + self.form())

    def test_explicit_roles_avoid_context_duplication_but_conflicts_are_not_hidden(self):
        groups = [{'required_files': ['src/a.cpp'], 'required_companions': ['src/b.h'],
                   'read_only_context': ['src/c.h']}]
        label, gaps, notes = normalize(None, groups,
            [{'path': 'src/a.cpp', 'classification': 'relevant_context'},
             {'path': 'src/d.cpp', 'classification': 'unrelated'}])
        self.assertEqual([], gaps)
        self.assertEqual([], label['relevant_context_paths'])
        self.assertEqual(['src/d.cpp'], label['unrelated_paths'])
        self.assertEqual(1, len(notes))
        _, gaps, _ = normalize(None, groups, [{'path': 'src/a.cpp', 'classification': 'unrelated'}])
        self.assertIn('unrelated_role_conflict:src/a.cpp', gaps)

    def test_prior_roles_are_preserved_and_no_group_is_invented(self):
        prior = {'responsibility_groups': [{'required_files': ['src/a.cpp'],
            'required_companions': [], 'read_only_context': []}],
            'relevant_context_paths': [], 'unrelated_paths': ['src/noise.cpp']}
        label, gaps, _ = normalize(prior, [], [{'path': 'src/aux.cpp', 'classification': 'read_only_context'}])
        self.assertEqual(['src/a.cpp'], label['responsibility_groups'][0]['required_files'])
        self.assertEqual(['src/aux.cpp'], label['responsibility_groups'][0]['read_only_context'])
        self.assertEqual([], gaps)
        self.assertEqual([], prior['responsibility_groups'][0]['read_only_context'])
        self.assertIsNone(normalize(None, [], [])[0])
