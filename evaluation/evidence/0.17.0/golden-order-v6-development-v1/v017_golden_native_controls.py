from pathlib import Path
import json
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path('/private/tmp/cirrodata-v017-v6.Mb0Gfz/native-order-controls')
BASE.mkdir(exist_ok=False)
sys.path.insert(0, str(ROOT))
from cirrodata_skills.reviewed_assertions import check_golden_order
from cirrodata_skills.qualification import QualificationError

source = 'qt_sql "select 1"\nqt_sql "select 2"\nqt_review "select 3"\n'
cases = [
    ('matching', '-- !sql --\n1\n\n-- !sql --\n2\n\n-- !review --\n\n\n', True),
    ('prepended', '-- !review --\n\n\n-- !sql --\n1\n\n-- !sql --\n2\n\n', False),
    ('missing_repeat', '-- !sql --\n1\n\n-- !review --\n\n\n', False),
    ('unmatched_prefix', '-- !ignored --\n0\n\n-- !sql --\n1\n\n-- !sql --\n2\n\n-- !review --\n\n\n', True),
]
fixtures = []
static = {}
for identity, output, expected in cases:
    path = BASE / (identity + '.out')
    path.write_bytes(output.encode())
    try:
        check_golden_order(source, output)
        passed = True
    except QualificationError:
        passed = False
    assert passed == expected
    static[identity] = passed
    fixtures.append({'id': identity, 'golden': str(path), 'tags': ['sql', 'sql', 'review']})
path = BASE / 'fixtures.json'
path.write_text(json.dumps(fixtures, indent=2) + '\n')
jar = '/Users/kingstar158/workspace/llm-agents/cirrodata-validation/v0.13.0-formal-e0eeb78/doris-4.1-inventory/output/regression-test/lib/regression-test-1.0-SNAPSHOT.jar'
java_home = subprocess.check_output(['/usr/libexec/java_home', '-v', '17'], text=True).strip()
command = [java_home + '/bin/java', '-cp', jar, 'groovy.ui.GroovyMain',
           '/private/tmp/v017_golden_order_native.groovy', str(path)]
result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
(BASE / 'native-parser.log').write_bytes(result.stdout)
assert result.returncode == 0
native = json.loads(result.stdout)
assert native['sqlExecuted'] is False
assert {item['id']: item['reachable'] for item in native['results']} == static
(BASE / 'comparison.json').write_text(json.dumps({'status': 'four_native_static_controls_agree',
    'runtime_sql_executed': False, 'static': static, 'native': native, 'command': command}, indent=2) + '\n')
print(json.dumps({'status': 'four_native_static_controls_agree', 'cases': len(cases)}))
