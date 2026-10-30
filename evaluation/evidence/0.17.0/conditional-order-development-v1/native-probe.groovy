import groovy.json.JsonSlurper
import groovy.json.JsonOutput

def fixtures = new JsonSlurper().parse(new File(args[0]))
def results = fixtures.collect { fixture ->
    def seen = []
    def bindings = new Binding([
        qt_review: { String query -> seen.add('review'); true },
        qt_other: { String query -> seen.add('other'); true }
    ])
    new GroovyShell(bindings).evaluate(fixture.source)
    return [id: fixture.id, observedCalls: seen]
}
println(JsonOutput.toJson([sqlExecuted: false, stubCallsOnly: true, results: results]))
