import tempfile
import unittest

from cirrodata_skills.native_branch_navigation import native_branch, signed_argument


SOURCE = '''// Résumé: byte and character addresses differ here.
class BoundaryProbe {
public:
    static constexpr auto name = "cut_window";
    int invoke_rows(Frame& frame, const ColumnNumbers& picks) {
        ColumnPtr selected;
        std::tie(selected, repeated) = unpack_if_const(frame.get_by_position(picks[1]).column);
        const auto* modes = assert_cast<const ColumnInt16*>(selected.get());
        for (int row = 0; row < size; ++row) {
            auto step = modes->get_element(repeated ? 0 : row);
            if (0 < step) {
                forward_window();
            } else {
                backward_window();
            }
        }
        return 0;
    }
};
'''
SQL = "SELECT cut_window('x, y', -2), cut_window(input, -2) FROM sample;"


class NativeBranchNavigationTest(unittest.TestCase):
    def find(self, source=SOURCE, sql=SQL):
        return native_branch(sql, 'cut_window', source, source.index('static constexpr'))

    def test_signed_argument_is_invariant_and_positional(self):
        self.assertEqual((1, -2, 2), signed_argument(SQL, 'cut_window'))
        for sql in (SQL.replace('input, -2', 'input, +2'),
                    "SELECT cut_window(input, 'x' -2);",
                    "SELECT cut_window(input, CAST(-2 AS INT));",
                    "SELECT `cut_window(input,-2)`;",
                    "SELECT cut_window(f(-2), mode);",
                    "SELECT cut_window(-1, -2);",
                    "SELECT '-- cut_window(x, -2)';"):
            with self.subTest(sql=sql):
                self.assertIsNone(signed_argument(sql, 'cut_window'))

    def test_shifted_anchor_uses_selected_arm_with_utf8_byte_offset(self):
        negative = self.find()
        self.assertEqual((1, -2, 'step', 'else'), tuple(negative[k] for k in
                         ('argument_index', 'literal', 'variable', 'arm')))
        self.assertTrue(SOURCE.encode()[negative['offset']:].lstrip().startswith(b'} else {'))
        positive = self.find(sql=SQL.replace('-2', '+2'))
        self.assertEqual('if', positive['arm'])
        self.assertTrue(SOURCE.encode()[positive['offset']:].lstrip().startswith(b'if (0 < step)'))

    def test_unknown_or_ambiguous_bindings_fall_back(self):
        for source in (SOURCE.replace('picks[1]', 'picks[0]'),
                       SOURCE.replace('auto step =', 'unsigned step ='),
                       SOURCE.replace('if (0 < step)', 'step = -step;\n            if (0 < step)'),
                       SOURCE.replace('auto step = modes->get_element(repeated ? 0 : row);',
                                      '{\n            auto step = modes->get_element(repeated ? 0 : row);\n            }'),
                       SOURCE.replace('if (0 < step)', 'if (0 < step && enabled)'),
                       SOURCE.replace('if (0 < step)', 'if (step < 0) {}\n            if (0 < step)'),
                       SOURCE.replace('} else {', '} else if (size > 0) {'),
                       SOURCE.replace('if (0 < step)', '#if 0\n            if (0 < step)') + '\n#endif'):
            with self.subTest(source=source):
                self.assertIsNone(self.find(source))

    def test_direct_signed_parameter_selects_the_independent_matching_guard(self):
        source = '''class Window {
    static constexpr auto name = "cut_window";
    static Text invoke(const Text& buffer, int stride) {
        if (stride > 0) { return buffer.head(); }
        if (stride < 0) { return buffer.tail(); }
        return buffer;
    }
};'''
        chosen = self.find(source)
        self.assertEqual(('stride', 'stride < 0', 5),
                         tuple(chosen[key] for key in ('variable', 'guard', 'line')))
        self.assertIsNone(self.find(source, SQL.replace('-2', '2')))
        self.assertIsNone(self.find(source.replace('int stride', 'unsigned stride')))
        self.assertIsNone(self.find(source.replace('if (stride > 0)', 'stride++;\n        if (stride > 0)')))
        self.assertIsNone(self.find(source.replace('    static Text invoke(',
                          '    static Text overload(const Text& b, unsigned n) { return b; }\n'
                          '    static Text invoke(')))

    def test_first_pass_keeps_pair_and_normal_fallback_without_more_reads(self):
        from tests.test_business_navigation import BusinessNavigationTest
        fe, be = 'front/Folder.java', 'engine/Boundary.cpp'
        sources = {fe: '''class Folder {
  @ExecFunction(name = "cut_window")
  public static int evalEdge(int x) { return x; }
}''', be: SOURCE + '\n' * 4400}
        budgets = []
        for sql, expected in [(SQL, 'else'), (SQL.replace('-2', 'stride'), None)]:
            with self.subTest(sql=sql), tempfile.TemporaryDirectory() as directory:
                report = BusinessNavigationTest().report(directory,
                    'FE constant folding and BE column execution differ on cut_window', sql, sources)
                proposals = report['budget']['hypothesis_schedule']['query_proposals']
                self.assertEqual([fe, be], [row['path'] for row in proposals[:2]])
                self.assertEqual(expected, proposals[1].get('native_branch', {}).get('arm'))
                fragments = [row['fragment_request']['fragments'][0] for row in proposals[:2]]
                self.assertLessEqual(fragments[1]['length'], 4096)
                budgets.append([report['budget'][field] for field in
                                ('total_search_probes', 'inspected_files', 'inspected_bytes')])
        self.assertEqual(*budgets)
