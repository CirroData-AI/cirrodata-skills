from __future__ import annotations

import unittest

from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.reviewed_assertions import check_golden_order


class GoldenOrderTest(unittest.TestCase):
    def test_repeated_existing_tags_consume_distinct_blocks_before_reviewed_call(self):
        source = 'suite("demo") {\nqt_sql "select 1"\nqt_sql "select 2"\norder_qt_review "select 3"\n}\n'
        output = '-- !sql --\n1\n\n-- !sql --\n2\n\n-- !review --\n3\n\n'
        result = check_golden_order(source, output)
        self.assertEqual('static_forward_reachable', result['status'])
        self.assertEqual([0, 1, 2], [call['block_index'] for call in result['calls']])
        self.assertFalse(result['runtime_verified'])
        prepended = '-- !review --\n3\n\n-- !sql --\n1\n\n-- !sql --\n2\n\n'
        with self.assertRaisesRegex(QualificationError, 'not reachable.*review'):
            check_golden_order(source, prepended)

    def test_missing_repeated_block_is_not_reused(self):
        source = 'qt_sql "select 1"\nqt_sql "select 2"\nqt_review "select 3"\n'
        with self.assertRaisesRegex(QualificationError, 'not reachable.*sql'):
            check_golden_order(source, '-- !sql --\n1\n\n-- !review --\n3\n\n')

    def test_empty_string_null_and_zero_rows_do_not_change_order(self):
        source = 'qt_empty "select \'\'"\nqt_null "select null"\nqt_zero "select 1 where false"\n'
        result = check_golden_order(source, '-- !empty --\n\n\n-- !null --\n\\N\n\n-- !zero --\n\n')
        self.assertEqual(['empty', 'null', 'zero'], [call['tag'] for call in result['calls']])
        # Row validation remains the separate exact-byte contract; this only
        # verifies reachability and never claims that rows were executed.
        self.assertFalse(result['runtime_verified'])

    def test_ignored_comments_strings_and_unmatched_golden_blocks(self):
        source = ('// qt_fake "select 0" if (x) {\n'
                  'sql "select \'if qt_fake { return }\'"\n'
                  '/* qt_fake "select 0" */\nqt_review "select 1"\n')
        output = '-- !unused --\n0\n\n-- !review --\n1\n\n'
        self.assertEqual([{'tag': 'review', 'suite_line': 4, 'block_index': 1}],
                         check_golden_order(source, output)['calls'])

    def test_dynamic_or_nonstandalone_calls_cannot_disappear_from_order(self):
        for call in ('qt_sql query', 'qt_sql "select ${value}"',
                     'helper.qt_sql "select 1"', 'qt_sql "select 1" + suffix'):
            with self.subTest(call=call), self.assertRaisesRegex(QualificationError, 'order unresolved'):
                check_golden_order(call + '\nqt_review "select 2"\n', '-- !review --\n2\n\n')

    def test_control_flow_is_explicitly_unresolved_not_lexically_certified(self):
        for source in ('if (flag) {\nqt_review "select 1"\n}\n',
                       'for (x in values) {\nqt_review "select 1"\n}\n',
                       'suite("demo") {\nhelper {\nqt_review "select 1"\n}\n}\n',
                       'if (flag) return\nqt_review "select 1"\n'):
            with self.subTest(source=source), self.assertRaisesRegex(QualificationError, 'non-straight-line'):
                check_golden_order(source, '-- !review --\n1\n\n')

    def test_query_and_golden_budgets_fail_closed(self):
        with self.assertRaisesRegex(QualificationError, 'query budget'):
            check_golden_order('qt_sql "select 1"\n' * 4097, '-- !sql --\n1\n\n')
        with self.assertRaisesRegex(QualificationError, 'block inspection budget'):
            check_golden_order('qt_sql "select 1"\n', '-- !sql --\n1\n\n' * 8193)

    def test_conditional_operators_cannot_skip_standalone_literal_calls(self):
        for source in ('false &&\nqt_review("select 1")\n',
                       'true ||\nqt_review("select 1")\n',
                       'true ?\nqt_review("select 1")\n:\nqt_other("select 2")\n',
                       'value?.\nqt_review("select 1")\n',
                       'values*.\nqt_review("select 1")\n',
                       'suite(flag ? "left" : "right") {\nqt_review("select 1")\n}\n'):
            with self.subTest(source=source), self.assertRaisesRegex(QualificationError, 'conditional Groovy'):
                check_golden_order(source, '-- !review --\n1\n\n-- !other --\n2\n\n')

    def test_conditional_text_in_sql_and_comments_does_not_block_straight_line_calls(self):
        source = ('suite("operators ? && || *.") {\n'
                  '// if (flag) && || ?. *.\n'
                  'sql "select \'? && || *.\'"\n'
                  'qt_review "select \'? && || *.\'"\n}\n')
        result = check_golden_order(source, '-- !review --\n? && || *.\n\n')
        self.assertEqual('static_forward_reachable', result['status'])
        self.assertEqual(['review'], [call['tag'] for call in result['calls']])
        self.assertFalse(result['runtime_verified'])


if __name__ == '__main__':
    unittest.main()
