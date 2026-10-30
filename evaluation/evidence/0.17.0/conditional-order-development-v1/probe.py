from pathlib import Path
import hashlib
import json
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from cirrodata_skills.reviewed_assertions import check_golden_order
from cirrodata_skills.qualification import QualificationError

phase = sys.argv[1]
assert phase in ('before', 'after')
cases = [
    {'id': 'plain', 'source': 'qt_review("select 1")\n', 'observed': ['review']},
    {'id': 'short_and', 'source': 'false &&\nqt_review("select 1")\n', 'observed': []},
    {'id': 'short_or', 'source': 'true ||\nqt_review("select 1")\n', 'observed': []},
    {'id': 'ternary', 'source': 'true ?\nqt_review("select 1")\n:\nqt_other("select 2")\n', 'observed': ['review']},
]
fixture = BASE / 'fixtures.json'
if not fixture.exists():
    with fixture.open('x') as stream:
        json.dump(cases, stream, indent=2)
static = []
for item in cases:
    golden = '-- !review --\n1\n\n' + ('-- !other --\n2\n\n' if item['id'] == 'ternary' else '')
    try:
        check_golden_order(item['source'], golden)
        passed, error = True, None
    except QualificationError as exc:
        passed, error = False, str(exc)
    assert passed == (phase == 'before' or item['id'] == 'plain'), (phase, item['id'], error)
    static.append({'id': item['id'], 'static_passed': passed, 'error': error})
jar = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar')
java_home = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
command = [java_home + '/bin/java', '-cp', str(jar), 'groovy.ui.GroovyMain', str(BASE / 'native-probe.groovy'), str(fixture)]
result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
with (BASE / (phase + '-native.log')).open('xb') as stream:
    stream.write(result.stdout)
assert result.returncode == 0
native = json.loads(result.stdout)
assert native['sqlExecuted'] is False and native['stubCallsOnly'] is True
assert {item['id']: item['observedCalls'] for item in native['results']} == {item['id']: item['observed'] for item in cases}
with (BASE / (phase + '-report.json')).open('x') as stream:
    json.dump({'status': 'conditional_order_false_pass_confirmed' if phase == 'before' else 'conditional_order_blocked',
        'static': static, 'native': native, 'command': command,
        'guard_sha256': hashlib.sha256((ROOT / 'cirrodata_skills/reviewed_assertions.py').read_bytes()).hexdigest()}, stream, indent=2)
print(json.dumps({'phase': phase, 'cases': len(cases), 'sqlExecuted': False, 'static': static}))
