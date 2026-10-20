from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

base = Path(__file__).resolve().parent
run = base / 'be-v4/runs/v016-be-modulo-test-review-v4'
repo = base / 'be-baseline'
sys.path.insert(0, str(base / 'control'))
from cirrodata_skills.sql_assertion_evidence import TOKENS, MARKER

manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
patch_path = run / 'candidate/candidate.patch'
results = {}
for section in re.split(r'^diff --git ', patch_path.read_text(), flags=re.M)[1:]:
    lines = section.splitlines(keepends=True)
    match = re.fullmatch(r'a/(\S+) b/(\S+)\n', lines[0])
    assert match and match.group(1) == match.group(2)
    path = match.group(1)
    original = (repo / path).read_text().splitlines(keepends=True)
    updated, cursor, index = [], 0, 3
    while index < len(lines):
        hunk = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', lines[index])
        assert hunk
        start = int(hunk.group(1)) - 1
        assert start >= cursor
        updated.extend(original[cursor:start])
        cursor = start
        index += 1
        while index < len(lines) and not lines[index].startswith('@@ '):
            line = lines[index]
            assert line[0] in ' +-'
            if line[0] in ' -':
                assert original[cursor] == line[1:]
                cursor += 1
            if line[0] in ' +':
                updated.append(line[1:])
            index += 1
    updated.extend(original[cursor:])
    results[path] = ''.join(updated)
assert set(results) == set(manifest['allowed_files'] + manifest['allowed_test_files'])
source, suite = manifest['allowed_files'][0], manifest['required_tests'][0]
golden = manifest['regression_test_policy']['expected_output_files'][0]
source_tags = [token.group().removeprefix('order_').removeprefix('qt_') for token in TOKENS.finditer(results[suite]) if token.lastgroup == 'qt']
markers = list(MARKER.finditer(results[golden]))
golden_tags = [marker.group(1).strip() for marker in markers]
assert source_tags == golden_tags and len(source_tags) == len(set(source_tags))
blocks = {}
for index, marker in enumerate(markers):
    end = markers[index+1].start() if index+1 < len(markers) else len(results[golden])
    blocks[marker.group(1).strip()] = results[golden][marker.end():end].strip().splitlines()
minimum = -(2**63)
rows = [(1, minimum, -1), (2, 5, 2), (3, None, -1), (4, 5, 0),
        (5, 5, None), (6, -5, 2), (7, minimum, 1), (8, 5, -1)]
def rem(a, b):
    if a is None or b is None or b == 0:
        return r'\N'
    quotient = abs(a) // abs(b)
    if (a < 0) != (b < 0):
        quotient = -quotient
    return str(a - quotient * b)
expected = {
    'mod_int64_vector_vector': [str(i) + '\t' + rem(a, b) for i,a,b in rows],
    'mod_int64_vector_constant': [str(i) + '\t' + rem(a, -1) for i,a,b in rows],
    'mod_int64_constant_vector': [str(i) + '\t' + rem(minimum, b) for i,a,b in rows],
    'mod_int64_constant_constant': ['0'],
    'mod_promoted_int': ['-2147483648\t0', '1\t1', '5\t0']}
for tag, values in expected.items():
    assert blocks[tag] == values, (tag, blocks[tag], values)
baseline = (repo / source).read_text()
assert results[source].split('template <typename Impl>\nclass FunctionMod',1)[0] == baseline.split('template <typename Impl>\nclass FunctionMod',1)[0]
assert results[source].split('struct PModuloNumericImpl {',1)[1] == baseline.split('struct PModuloNumericImpl {',1)[1]
assert results[golden].startswith((repo / golden).read_text())
assert results[suite].count('sql "select pmod(-9223372036854775808,-1); "') == 1
assert not subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain'])
report = {'authoritative': False, 'purpose': 'manual_static_review_of_current_candidate_only',
    'patch_sha256': hashlib.sha256(patch_path.read_bytes()).hexdigest(),
    'scope': list(results), 'literal_qt_and_golden_order_equal': True, 'tags': source_tags,
    'model': 'Unbounded integer quotient truncated toward zero; NULL input or zero divisor yields NULL. Mathematical expected values only, not an executed SQL oracle.',
    'expected_blocks_checked': expected, 'original_input_golden_preserved': True,
    'shared_guard_and_pmod_implementation_unchanged': True, 'pmod_sql_control_preserved': True,
    'int_sql_claim': 'Correct SQL values after INT to BIGINT promotion, not native INT guard execution coverage.',
    'worktree_unchanged': True, 'runtime_executed': False,
    'limitations': ['No build or SQL execution. Fresh fail-before/pass-after and entire-suite pmod control execution are required.',
                    'Source text preservation is not runtime coverage of other native integer-width paths.']}
(run / 'candidate-static-review.json').write_text(json.dumps(report, indent=2) + '\n')
print('Current BE Candidate static checks passed; no source mutation or runtime claim')
