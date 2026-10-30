import org.apache.doris.regression.util.OutputUtils
import groovy.json.JsonOutput

File golden = new File(args[0])
def independent = OutputUtils.iterator(golden)
assert independent.hasNextTagBlock('review_fold_rightmost')
def presentBlock = independent.next()
def presentRows = []
while (presentBlock.hasNext()) {
    presentRows.add(presentBlock.next())
}
independent.close()
assert presentRows == [['']]

def ordered = OutputUtils.iterator(golden)
for (int i = 0; i < 3; i++) {
    assert ordered.hasNextTagBlock('sql')
    def block = ordered.next()
    while (block.hasNext()) {
        block.next()
    }
}
boolean foundAfterExistingQueries = ordered.hasNextTagBlock('review_fold_rightmost')
ordered.close()
assert !foundAfterExistingQueries
println(JsonOutput.toJson([
    status: 'controlled_order_counterexample_confirmed',
    existingSqlBlocksConsumed: 3,
    reviewedTagPresentInFreshIterator: true,
    reviewedTagRowsInFreshIterator: presentRows,
    reviewedTagReachableAfterExistingSqlBlocks: foundAfterExistingQueries,
    officialFrameworkClass: 'org.apache.doris.regression.util.OutputUtils',
    goldenModified: false,
    sqlExecuted: false
]))
