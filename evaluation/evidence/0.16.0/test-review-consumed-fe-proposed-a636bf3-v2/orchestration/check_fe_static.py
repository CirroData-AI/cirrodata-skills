from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

base = Path(__file__).resolve().parent
run = base / 'fe/runs/v016-fe-nullable-test-review-v4'
repo = base / 'fe-baseline'
sys.path.insert(0, str(base / 'control'))
from cirrodata_skills.sql_assertion_evidence import TOKENS, MARKER, bind_golden

patch_path = run / 'candidate/candidate.patch'
patch = patch_path.read_text()
raw = (base / 'fe/pre-finalization-errors/candidate-no-git-sections.patch').read_text()
assert ''.join(line for line in patch.splitlines(keepends=True) if not line.startswith('diff --git ')) == raw
manifest = json.loads((run / 'patch-apply/patch-edit-manifest.json').read_text())
sections = re.split(r'^diff --git ', patch, flags=re.M)[1:]
results = {}
for section in sections:
    lines = section.splitlines(keepends=True)
    match = re.fullmatch(r'a/(\S+) b/(\S+)\n', lines[0])
    assert match and match.group(1) == match.group(2)
    path = match.group(1)
    original = (repo / path).read_text().splitlines(keepends=True)
    updated, cursor = [], 0
    index = 3
    while index < len(lines):
        hunk = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', lines[index])
        assert hunk, lines[index]
        start = int(hunk.group(1)) - 1
        assert start >= cursor
        updated.extend(original[cursor:start])
        cursor = start
        index += 1
        deleted = []
        while index < len(lines) and not lines[index].startswith('@@ '):
            line = lines[index]
            assert line[0] in ' +-'
            if line[0] in ' -':
                assert original[cursor] == line[1:]
                cursor += 1
            if line[0] in ' +':
                updated.append(line[1:])
            if line[0] == '-':
                deleted.append(line)
            index += 1
        if path.startswith('regression-test/'):
            assert not deleted, 'Original suite/golden lines must not be removed or rewritten'
    updated.extend(original[cursor:])
    results[path] = ''.join(updated)
assert set(results) == set(manifest['allowed_files'] + manifest['allowed_test_files'])
checks = []
for suite in manifest['required_tests']:
    golden = suite.replace('regression-test/suites/', 'regression-test/data/').replace('.groovy', '.out')
    source_tags = [token.group().removeprefix('order_').removeprefix('qt_') for token in TOKENS.finditer(results[suite]) if token.lastgroup == 'qt']
    golden_tags = [match.group(1).strip() for match in MARKER.finditer(results[golden])]
    assert source_tags == golden_tags and len(source_tags) == len(set(source_tags))
    checks.append({'suite': suite, 'golden': golden, 'all_literal_qt_and_golden_order_equal': True,
        'tag_count': len(source_tags), 'new_tags': source_tags[:2],
        'original_suite_and_golden_lines_preserved': True,
        'new_bindings': [bind_golden({'tag': tag, 'tag_unique_in_source': True}, results[golden]) for tag in source_tags[:2]],
        'metadata_checks': 'Native Groovy assertions on DESC; golden binding does not certify these assertions.'})
assert not subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain'])
report = {'authoritative': False, 'purpose': 'manual_static_review_of_current_candidate_only',
    'patch_sha256': hashlib.sha256(patch_path.read_bytes()).hexdigest(), 'checks': checks,
    'worktree_unchanged': True, 'runtime_executed': False,
    'format_entry_failure': {'file': '28-candidate-finalize.log',
        'reason': 'Unified diff lacked required diff --git sections; parser rejected before proposal/attempt decision existed.',
        'correction': 'Add file-section headers only; stripped-header bytes exactly equal preserved initial draft.',
        'candidate_semantics_changed': False},
    'limitations': ['Static literal-tag order is checked for these exact straight-line suites, not arbitrary Groovy control flow.',
                    'No build, SQL execution or pass-after proof; Executor approval is still required.']}
(run / 'candidate-static-review.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
