// Executes exact frozen framework classes only; no Suite/JDBC/FE/BE is started.
import java.util.function.Function
import java.sql.ResultSetMetaData
import org.apache.commons.io.LineIterator

def loader = new GroovyClassLoader(this.class.classLoader)
['CloseableIterator', 'ReusableIterator', 'DataUtils', 'OutputUtils'].each { name ->
    loader.parseClass(new File(args[0], name + '.groovy'))
}
def output = loader.loadClass('org.apache.doris.regression.util.OutputUtils')
def data = loader.loadClass('org.apache.doris.regression.util.DataUtils')
Function transform = { value -> value.toString() } as Function
def check = { String name, boolean value ->
    assert value : name
    println('COMPARATOR_PROBE\t' + name + '\tPASS')
}
def compare = { expected, actual ->
    output.checkOutput(expected.iterator(), actual.iterator(), transform, transform, 'probe', null)
}
check('equal_strings', compare(['a'], ['a']) == null)
check('different_strings_rejected', compare(['a'], ['b']) != null)
check('missing_row_rejected', compare(['a'], []) != null)
check('extra_row_rejected', compare([], ['a']) != null)
check('unordered_rows_rejected_without_sort', compare(['a', 'b'], ['b', 'a']) != null)
def sorted = data.sortByToString([['b'], [null], ['a']])
check('sort_is_null_first_string_order', sorted == [[null], ['a'], ['b']])
check('numeric_sort_is_lexical_not_numeric', data.sortByToString([[2], [10]]) == [[10], [2]])
check('double_tolerance_accepted', output.checkCell('probe', 1, '1.0', '1.000000001', 'DOUBLE') == null)
check('double_large_error_rejected', output.checkCell('probe', 1, '1.0', '2.0', 'DOUBLE') != null)
check('decimal_scale_rounding_accepted', output.checkCell('probe', 1, '0.0395', '0.039535109', 'DECIMAL') == null)
check('signed_zero_accepted', output.checkCell('probe', 1, '0.0', '-0.0', 'DOUBLE') == null)
check('date_separator_normalized', output.checkCell('probe', 1, '2026-01-01T12:00:00', '2026-01-01 12:00:00', 'DATETIME') == null)
check('string_date_not_normalized', output.checkCell('probe', 1, '2026-01-01T12:00:00', '2026-01-01 12:00:00', 'STRING') != null)
ResultSetMetaData meta = [getColumnCount: { -> 1 }, getColumnTypeName: { int i -> 'DOUBLE' }] as ResultSetMetaData
check('metadata_branch_uses_numeric_comparator',
    output.checkOutput([['1.0']].iterator(), [['1.000000001']].iterator(), transform, transform, 'probe', meta) == null)
def blocks = output.iterator(new LineIterator(new StringReader('-- !first --\na\n\n-- !second --\nb\n')))
check('tag_lookup_can_drain_earlier_block', blocks.hasNextTagBlock('second'))
check('tag_lookup_is_forward_only', !blocks.hasNextTagBlock('first'))
blocks.close()
