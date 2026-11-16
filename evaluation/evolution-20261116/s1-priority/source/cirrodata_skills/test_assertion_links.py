"""Small static assertion idioms, not runtime dispatch or defect-coverage proof."""
import hashlib
import json
import re
from pathlib import PurePosixPath

from .helper_declarations import CPP_METHOD, masked_code
from .source_clues import TOKENS
from .test_registration_navigation import registrations


def named_test_candidates(index, calls, *, available_bytes):
    """Prioritize at most four already-indexed registrations/named suites."""
    path = index / 'tests.jsonl'
    size = path.stat().st_size
    stats = {'metadata_bytes': 0, 'candidate_limit': 4, 'status': 'deferred_metadata_budget'}
    if size > available_bytes:
        return [], stats
    stats.update(metadata_bytes=size, status='bound_test_metadata')
    selected = []
    names = {name.lower() for name in calls if name.isidentifier()}
    for line in path.read_text().splitlines():
        row = json.loads(line)
        p = row['path']
        stem = PurePosixPath(p).stem.lower()
        # No directory/issue map: suite stem must be exactly test_<call>.
        exact = any(stem == 'test_' + name or stem == name + '_test' for name in names)
        anchors = [a for a in row.get('registration_anchors', [])
                   if any(re.search(r'(^|_)' + re.escape(name) + r'(_|$)', a['name'].lower()) for name in names)]
        if exact or anchors:
            selected.append((not exact, p))
    selected.sort()
    stats['truncated'] = len(selected) > 4
    return [p for _, p in selected[:4]], stats


def body_at(code, opening, *, limit=16384):
    depth = 1
    for end in range(opening + 1, min(len(code), opening + limit + 1)):
        depth += (code[end] == '{') - (code[end] == '}')
        if not depth:
            return end
    return None


def native_calls(text, calls):
    """Literal local name passed to a bare helper inside an ordinary gtest."""
    code = masked_code(text, '.cpp')
    if re.search(r'(?m)^\s*#\s*(?:if|define|else|elif|endif)\b', text):
        return []
    result = []
    for registration in registrations(text):
        if registration['macro'] != 'TEST':
            continue
        start = sum(len(line) for line in text.splitlines(keepends=True)[:registration['line'] - 1])
        opening = code.find('{', start)
        end = body_at(code, opening)
        if end is None:
            continue
        body, raw = code[opening + 1:end], text[opening + 1:end]
        assignment = re.search(r'\b(?:const\s+)?std::string\s+(\w+)\s*=\s*"([A-Za-z_]\w*)"\s*;', raw)
        if assignment is None or assignment[2].lower() not in {n.lower() for n in calls}:
            continue
        if not body[assignment.start():assignment.end()].lstrip().startswith(('std::string', 'const std::string')):
            continue
        variable = assignment[1]
        # One declaration, no reassignment; only the single supported bare call.
        if len(re.findall(r'\b' + re.escape(variable) + r'\s*=', body)) != 1:
            continue
        call = re.search(r'(?<![\w.:])([A-Za-z_]\w*)\s*<[^;{}()]{1,160}>\s*\(\s*'
                         + re.escape(variable) + r'\s*,\s*\w+\s*,\s*\w+\s*\)', body)
        if call is None:
            continue
        result.append({'helper': call[1], 'term': assignment[2].lower(),
                       'line': text.count('\n', 0, opening + 1 + call.start()) + 1,
                       'registration': registration['filter_candidate']})
    return result[:4]


def native_helper_body(text, helper):
    """Recognize factory(name) -> func -> execute -> status assertion in one body."""
    code = masked_code(text, '.h')
    definitions = [m for m in CPP_METHOD.finditer(code) if m['name'] == helper]
    if len(definitions) != 1:
        return None
    match = definitions[0]
    opening = code.rfind('{', match.start(), match.end())
    end = body_at(code, opening)
    if end is None:
        return None
    header, body = code[match.start():opening], code[opening + 1:end]
    parameter = re.search(r'\(\s*const\s+std::string\s*&\s*(\w+)\s*,', header)
    if parameter is None:
        return None
    name = parameter[1]
    factory = re.search(r'\bauto\s+(\w+)\s*=\s*SimpleFunctionFactory::instance\(\)\.get_function\(\s*'
                        + re.escape(name) + r'\s*,', body)
    if factory is None:
        return None
    function = factory[1]
    execution = re.search(r'\bauto\s+(\w+)\s*=\s*' + re.escape(function) + r'->execute\([^;]+\);', body)
    if execution is None:
        return None
    status = execution[1]
    assertion = re.search(r'\bEXPECT_EQ\s*\(\s*Status::OK\(\)\s*,\s*'
                          + re.escape(status) + r'\s*\)', body[execution.end():])
    if assertion is None:
        return None
    # Reject reassignment of each link after its definition.
    if len(re.findall(r'\b' + re.escape(function) + r'\s*=(?!=)', body)) != 1:
        return None
    if len(re.findall(r'\b' + re.escape(status) + r'\s*=(?!=)', body)) != 1:
        return None
    return {'line': text.count('\n', 0, match.start()) + 1,
            'body_sha256': hashlib.sha256(text[opening:end + 1].encode()).hexdigest()}


def native_links(text, path, calls, read_support):
    candidates = native_calls(text, calls)
    if not candidates:
        return []
    # Resolve only written same-directory quoted headers; no suffix guessing.
    includes = re.findall(r'(?m)^\s*#\s*include\s+"([^"\n]+)"', text)
    headers = [str(PurePosixPath(path).parent / name) for name in includes
               if '/' not in name and '\\' not in name and name.endswith(('.h', '.hpp'))]
    links = []
    for candidate in candidates:
        for header in headers[:2]:
            record, content = read_support(header, prefix=False)
            if content is None:
                continue
            body = native_helper_body(content, candidate['helper'])
            if body is None:
                continue
            links.append({'kind': 'native_factory_status_assertion', 'term': candidate['term'],
                          'line': candidate['line'], 'status': 'static_assertion_link',
                          'support': [{**record, **body}], 'runtime_dispatch': 'not_verified',
                          'defect_coverage': 'unreviewed', 'required_test_authority': False})
            break
    return links[:4]


def expected_error_links(text, path, error_forms, read_support):
    """Explicit Doris regression DSL adapter, guarded by read framework bodies."""
    if not error_forms or not path.startswith('regression-test/suites/'):
        return []
    code = masked_code(text, '.groovy')
    # Shadowed/dynamic helpers cannot inherit framework semantics by spelling.
    if re.search(r'\b(?:def|void|Closure)\s+(?:test|sql|exception)\b|\b(?:test|sql|exception)\s*=', code):
        return []
    base = 'regression-test/framework/src/main/groovy/org/apache/doris/regression/'
    suite, suite_text = read_support(base + 'suite/Suite.groovy', prefix=True)
    if suite_text is None:
        return []
    suite_code = masked_code(suite_text, '.groovy')
    if (not re.search(r'\bclass\s+Suite\s+implements\s+GroovyInterceptable\b', suite_code)
            or 'import org.apache.doris.regression.action.TestAction' not in suite_code):
        return []
    signatures = (
        r'void\s+test\s*\(Closure\s+actionSupplier\)\s*\{\s*runAction\(new\s+TestAction\(context\),\s*actionSupplier\)\s*\}',
        r'void\s+runAction\(SuiteAction\s+action,\s*Closure\s+actionSupplier\)\s*\{\s*'
        r'actionSupplier.setDelegate\(action\)\s*actionSupplier.setResolveStrategy\(Closure.DELEGATE_FIRST\)\s*'
        r'actionSupplier.call\(action\)\s*action.run\(\)\s*\}',
    )
    if not all(re.search(pattern, suite_code) for pattern in signatures):
        return []
    action, action_text = read_support(base + 'action/TestAction.groovy', prefix=False)
    if action_text is None:
        return []
    action_code = masked_code(action_text, '.groovy')
    if not re.search(r'\bclass\s+TestAction\s+implements\s+SuiteAction\b', action_code):
        return []
    def method(signature):
        matches = list(re.finditer(signature + r'\s*\{', action_code))
        if len(matches) != 1:
            return ''
        opening = matches[0].end() - 1
        end = body_at(action_code, opening)
        return action_code[opening + 1:end] if end is not None else ''
    setter_sql = method(r'void\s+sql\(String\s+sql,\s*boolean\s+setRandomParallel\s*=\s*true\)')
    setter_exception = method(r'void\s+exception\(String\s+exceptionMsg\)')
    run = method(r'void\s+run\(\)')
    execute = method(r'ActionResult\s+doRun\(Connection\s+conn\)')
    if (not re.fullmatch(r'\s*this.sql\s*=\s*sql\s*', setter_sql)
            or not re.fullmatch(r'\s*this.exception\s*=\s*exceptionMsg\s*', setter_exception)):
        return []
    required = (
        (execute, r'JdbcUtils.executeToList\(conn,\s*sql\)'),
        (execute, r'catch\s*\(Throwable\s+t\)\s*\{\s*ex\s*=\s*t\s*\}'),
        (execute, r'return\s+new\s+ActionResult\(result,\s*ex,\s*startTime,\s*endTime,\s*meta\)'),
        (run, r'def\s+result\s*=\s*doRun\(context.getConnection\(\)\)'),
        (run, r'if\s*\(exception\s*!=\s*null\s*\|\|\s*result.exception\s*!=\s*null\)'),
        (run, r'def\s+msg\s*=\s*result.exception\?\.toString\(\)'),
        # Require an actual assertion predicate inside run(), not comments or another method.
        (run, r'Assert.assertTrue\(\s*,\s*msg\s*!=\s*null\s*&&\s*exception\s*!=\s*null\s*&&\s*msg.contains\(exception\)\)'),
    )
    if not all(re.search(pattern, body) for body, pattern in required):
        return []
    return [{'kind': 'literal_expected_error_assertion', 'line': row['line'],
             'query_sha256': row['query_sha256'], 'expected_exception_sha256': row['expected_exception_sha256'],
             'status': 'static_assertion_link', 'support': [suite, action],
             'runtime_dispatch': 'not_verified', 'defect_coverage': 'unreviewed',
             'required_test_authority': False} for row in error_forms[:4]]
