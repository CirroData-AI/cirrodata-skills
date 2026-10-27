from pathlib import Path
import difflib
import json
import sys
import tempfile
sys.path.insert(0, '/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
from tests.test_v017_review_bridge import ReviewBridgeTest, ROOT
from cirrodata_skills.localization_review import prepare_review, approve_review, narrow_manifest
from cirrodata_skills.reviewed_assertions import check_reviewed_assertions

with tempfile.TemporaryDirectory(prefix='v017-crlf-fixture-') as directory:
    fixture = ReviewBridgeTest()
    workspace, repo, run, investigation, selected, manifest = fixture.fixture(directory)
    selection = json.loads(selected.read_text())
    selection['test_reviews'][0]['planned_assertions'][0]['sql'] = 'select\n decimal_shift(0)'
    selected.write_text(json.dumps(selection))
    proposal = prepare_review(ROOT, workspace, 'test-run', investigation, selected)
    receipt = approve_review(ROOT, workspace, 'test-run', proposal['approval_token'], 'Synthetic CRLF fixture')
    manifest = narrow_manifest(ROOT, manifest, receipt, repo)
    plan = manifest['reviewed_assertions'][0]
    patch = ''
    for path, addition in ((plan['test_path'], 'qt_new_boundary """select\r\n decimal_shift(0)"""\n'),
                           (plan['path'], '-- !new_boundary --\n0\n\n')):
        old = (repo / path).read_text()
        patch += f'diff --git a/{path} b/{path}\n' + ''.join(difflib.unified_diff(
            old.splitlines(keepends=True), (old + addition).splitlines(keepends=True), fromfile='a/' + path, tofile='b/' + path))
    path = run / 'synthetic.patch'
    path.write_bytes(patch.encode())
    try:
        result = check_reviewed_assertions(ROOT, manifest, path, repo)
        print(json.dumps({'counterexample': 'raw_CRLF_SQL_differs_from_approved_LF_SQL', 'unexpectedly_passed': True, 'result': result}))
    except Exception as exc:
        print(json.dumps({'counterexample': 'raw_CRLF_SQL_differs_from_approved_LF_SQL', 'unexpectedly_passed': False, 'error': str(exc)}))
