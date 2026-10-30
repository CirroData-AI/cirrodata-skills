import groovy.json.JsonSlurper
import groovy.json.JsonOutput
import org.apache.doris.regression.util.OutputUtils

def fixtures = new JsonSlurper().parse(new File(args[0]))
def results = fixtures.collect { fixture ->
    def iterator = OutputUtils.iterator(new File(fixture.golden))
    def found = []
    for (String tag : fixture.tags) {
        boolean exists = iterator.hasNextTagBlock(tag)
        found.add(exists)
        if (!exists) break
        def block = iterator.next()
        while (block.hasNext()) block.next()
    }
    iterator.close()
    return [id: fixture.id, reachable: found.size() == fixture.tags.size() && found.every { it }, found: found]
}
println(JsonOutput.toJson([sqlExecuted: false, results: results]))
