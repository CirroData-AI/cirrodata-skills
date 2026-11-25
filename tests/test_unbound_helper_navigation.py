import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from cirrodata_skills.helper_continuations import declaration_catalog
from cirrodata_skills.helper_tree_binding import identity, materialize_navigation, validate_navigation
from cirrodata_skills.investigation_feedback import hypothesis_feedback
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_selection import selected_proposal
from cirrodata_skills.investigation_session import inspect_next, fragment_status
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from tests import test_business_navigation as fixtures
from tests import test_test_fragment_navigation as fragment_fixtures


class UnboundHelperNavigationTest(unittest.TestCase):
    def test_binding_implementation_drift_rejects_existing_action_history(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,_,_,_,_,_,_=self.fixture(directory)
            from cirrodata_skills.investigation_cycle import action_status
            original = Path.read_bytes
            def changed(path):
                raw = original(path)
                return raw + b'\n# controlled binding code drift\n' if path.name == 'helper_tree_binding.py' else raw
            with mock.patch.object(Path, 'read_bytes', changed), self.assertRaisesRegex(QualificationError, 'action history binding drift'):
                action_status(workspace,'business')

    def fixture(self, directory):
        helper = 'regression-test/framework/Checks.groovy'
        comparator = 'regression-test/framework/ResultVerifier.groovy'
        other = 'regression-test/framework/OtherUtils.groovy'
        large = 'regression-test/suites/x/large_cases.groovy'
        sources = {'src/value.cpp':'int mystery(int x) { return x; }',
            'regression-test/suites/x/seed.groovy':'seedCheck("select mystery(0)")\n',
            large:'// padding\n'*8500+'compareQuery("select mystery(1)")\n',
            helper:'''class Checks {
 void seedCheck(String statement) { sql(statement) }
 void compareQuery(String query) {
  def ignored = OtherUtils.log(query)
  def failure = ResultVerifier.compare(query, query)
  if (failure != null) { throw new IllegalStateException(failure) }
 }
}
'''+ '// padding\n'*7000,
            comparator:'''class ResultVerifier {
 static <A,B> String compare(A expected, B actual) {
  if (expected == actual) { return null }
  return "different"
 }
}
''',
            other:'class OtherUtils {\n static Object log(String text) { return text }\n}\n'}
        report=fixtures.BusinessNavigationTest().report(directory,'Wrong result','select mystery(1);',sources)
        workspace=Path(directory)/'workspace'; origin=workspace/'inputs/business/source.json'
        origin.write_text(json.dumps(report)); runner=fragment_fixtures.TestFragmentNavigationTest()
        q=next(q for q in report['budget']['hypothesis_schedule']['query_proposals'] if q['path']==large)
        runner.resolve(workspace,origin,q)
        feedback=hypothesis_feedback(workspace,'business',origin,sha256_file(origin))
        q=next(q for q in feedback['continuation_proposals'] if q['question_kind']=='inspect_fragment_test_helper')
        _,_,selected=runner.resolve(workspace,origin,q,feedback['action_parent_sha256'])
        feedback=hypothesis_feedback(workspace,'business',origin,sha256_file(origin))
        questions=sorted((q for q in feedback['continuation_proposals'] if q['question_kind']=='inspect_fragment_helper_callee'),
                         key=lambda q:(q['navigation_priority'],q['path']))
        return workspace,origin,report,sources,questions,feedback,selected

    def test_unbound_generic_comparator_has_explicit_binding_and_resumes_without_hidden_reads(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,origin,report,sources,questions,feedback,_=self.fixture(directory)
            q=questions[0]; path=q['path']
            self.assertTrue(path.endswith('ResultVerifier.groovy'))
            self.assertIsNone(q['blob_id']);self.assertTrue(q['requires_tree_binding'])
            self.assertEqual(0,q['navigation_priority'])
            self.assertNotIn(path,[r['path'] for r in report['files']])
            before=fragment_status(workspace,'business')['charged_read_bytes']
            selected=prepare_proposal(workspace,'business',origin,sha256_file(origin),q['id'])
            self.assertEqual(before,fragment_status(workspace,'business')['charged_read_bytes'])
            self.assertEqual(q['id'],selected['navigation_proposal_id'])
            self.assertNotEqual(q['id'],selected['proposal_id'])
            self.assertEqual(0,selected['binding_metadata']['source_body_bytes'])
            # Use the already prepared, exact request through the standard action cycle.
            from cirrodata_skills.investigation_cycle import append_action
            planned=append_action(workspace,'business',Path(selected['action_request']),parent_sha256=feedback['action_parent_sha256'])
            read=inspect_next(workspace,'business',Path(selected['fragment_request']),parent_sha256=feedback['fragment_parent_sha256'])
            self.assertEqual(len(sources[path].encode()),read['report']['round_read_bytes'])
            assessment=origin.parent/'callee-assessment.json'
            assessment.write_text(json.dumps({'outcome':'inconclusive','observation':'Generic written declaration read; coverage unreviewed.',
                'fragment_report_sha256':read['sha256']}))
            append_action(workspace,'business',assessment,parent_sha256=planned['sha256'])
            before={str(p):sha256_file(p) for p in workspace.rglob('*') if p.is_file()}
            result=hypothesis_feedback(workspace,'business',origin,sha256_file(origin))
            review=next(r for r in result['written_helper_reviews'] if r['path']==path)
            self.assertEqual(selected['proposal_id'],review['selected_proposal_id'])
            self.assertEqual('exact_read_declaration_body',review['written_declaration_evidence']['status'])
            self.assertFalse(review['required_test_authority'] or review['golden_binding'])
            self.assertTrue(review['written_declaration_evidence']['control_branches'])
            self.assertFalse(any(r['path']==path for r in result['continuation_proposals']))
            self.assertEqual(before,{str(p):sha256_file(p) for p in workspace.rglob('*') if p.is_file()})
            repeated=inspect_next(workspace,'business',Path(selected['fragment_request']),parent_sha256=read['sha256'])
            self.assertEqual(0,repeated['report']['round_read_bytes'])
            self.assertEqual(len(sources[path].encode()),repeated['report']['cache_read_bytes'])

    def test_stale_unbound_question_cannot_be_prepared_after_fragment_history_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,origin,_,_,questions,feedback,selected=self.fixture(directory)
            old=questions[0]
            inspect_next(workspace,'business',Path(selected['fragment_request']),parent_sha256=feedback['fragment_parent_sha256'])
            with self.assertRaisesRegex(QualificationError,'exactly one'):
                prepare_proposal(workspace,'business',origin,sha256_file(origin),old['id'])
            current=hypothesis_feedback(workspace,'business',origin,sha256_file(origin))
            self.assertTrue(any(q['path']==old['path'] and q['id']!=old['id'] for q in current['continuation_proposals']))

    def test_rehashed_bound_request_cannot_change_original_navigation(self):
        from cirrodata_skills.test_fragment_navigation import request
        q=dict(path='framework/Proof.groovy',blob_id=None,requires_tree_binding=True,
            fragment_request=request('framework/Proof.groovy',None,'compare'),hypothesis_id='h',purpose='inspect',
            automatic_execution=False,root_cause_confirmed=False)
        q['id']=identity(q)
        bound=materialize_navigation(q,'a'*40,'b'*40)
        bad=copy.deepcopy(bound);bad['fragment_request']['fragments'][0]['match_term']='other'
        bad['fragment_request']['fragments'][0]['terms']=['other'];bad['id']=identity({k:v for k,v in bad.items() if k!='id'})
        raw=(json.dumps(bad,indent=2)+'\n').encode()
        request_value={'selected_proposal':{'path':'q','sha256':hashlib.sha256(raw).hexdigest()},'hypothesis_id':'h',
            'purpose':'inspect','fragment_request':{'sha256':hashlib.sha256((json.dumps(bad['fragment_request'],indent=2)+'\n').encode()).hexdigest()}}
        with self.assertRaisesRegex(QualificationError,'differs from selected metadata'):
            selected_proposal(request_value,lambda p:(bad,hashlib.sha256(raw).hexdigest()))
        unsafe=copy.deepcopy(q);unsafe['path']='../outside';unsafe['fragment_request']['fragments'][0]['path']='../outside'
        unsafe['id']=identity({k:v for k,v in unsafe.items() if k!='id'})
        with self.assertRaises(QualificationError):validate_navigation(unsafe)

    def test_filename_snapshot_shares_old_output_budget_and_preserves_ambiguity(self):
        paths=[f'regression-test/suites/z{i}.groovy' for i in range(700)]
        paths+=['regression-test/framework/a/Proof.groovy','regression-test/framework/b/Proof.groovy']
        catalog=declaration_catalog({},[],indexed_files=paths)
        self.assertTrue(catalog['truncated']);self.assertLessEqual(len(catalog['files'])+len(catalog['declarations']),512)
        self.assertLessEqual(catalog['retained_bytes'],262144)
        self.assertEqual(0,catalog['source_bytes_read']+catalog['metadata_tree_lookups'])
        from cirrodata_skills.helper_continuations import filename_targets
        self.assertEqual(2,len(filename_targets(catalog,'Proof')))
        self.assertEqual([],filename_targets(catalog,'proof'))
