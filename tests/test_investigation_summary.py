import contextlib
import io
import json
from pathlib import Path
import shlex
import tempfile
import unittest

from cirrodata_skills import cli
from cirrodata_skills.investigation_cycle import append_action, action_status
from cirrodata_skills.investigation_guidance import investigation_guidance
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.investigation_summary import summarize
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from tests import test_investigation_proposals as fixtures
from tests import test_test_fragment_navigation as large_fixtures
from scripts.validate_artifact_contract import validate_path


class InvestigationSummaryTest(unittest.TestCase):
    def test_proposal_order_requires_evidence_from_the_bound_problem(self):
        def proposal(path, term):
            return {'id': path, 'hypothesis_id': 'owner', 'purpose': 'Inspect candidate.',
                    'fragment_request': {'fragments': [{'path': path, 'terms': [term], 'length': 4096}]}}

        requests = [proposal('be/array_apply.cpp', 'apply'), proposal('fe/CreateTable.java', 'createTable'),
                    proposal('fe/SubqueryToApply.java', 'LogicalApply'),
                    proposal('suites/general.groovy', 'sample_func'),
                    proposal('suites/test_sample_func.groovy', 'sample_func')]
        resume = dict.fromkeys(('completed_rounds', 'charged_read_bytes', 'charged_cache_read_bytes',
                               'unreported_read_bytes', 'remaining_read_bytes'), 0)
        resume['status'] = 'ready'
        feedback = {'source_binding': {}, 'next_requests': requests, 'problem_features': {
            'direct_terms': ['sample_func'], 'operations': [
                {'id': 'subquery', 'symbol_tokens': ['apply'], 'context_tokens': ['subquery'],
                 'description_focus_match': True},
                {'id': 'create', 'symbol_tokens': ['create'], 'context_tokens': ['table'],
                 'description_focus_match': False},
            ]}}
        summary = summarize({'fragment_resume': resume, 'pending': None}, feedback, {},
                            workspace='tmp', run_id='bound', source_path='source.json', source_sha256='hash')
        choices = summary['next_requests']
        self.assertEqual([requests[i]['id'] for i in (4, 2, 3, 0, 1)], [q['proposal_id'] for q in choices])
        self.assertEqual(['named_target_and_anchor', 'operation_and_context', 'direct_anchor',
                          'no_direct_problem_anchor', 'no_direct_problem_anchor'],
                         [q['selection_evidence']['basis'] for q in choices])
        self.assertEqual(['apply', 'subquery'], choices[1]['selection_evidence']['terms'])
        self.assertEqual({r['id']: r['fragment_request'] for r in requests},
                         {q['proposal_id']: q['fragment_request'] for q in choices})
        self.assertEqual(resume['charged_read_bytes'], summary['cost']['charged_read_bytes'])

    def test_cli_summary_separates_read_text_from_caller_support_and_exact_next_requests(self):
        with tempfile.TemporaryDirectory(prefix='summary space ') as d:
            workspace, source, report = fixtures.InvestigationProposalTest().fixture(Path(d))
            q = report['budget']['hypothesis_schedule']['query_proposals'][0]
            selected = prepare_proposal(workspace,'test-run',source,sha256_file(source),q['id'])
            planned = append_action(workspace,'test-run',Path(selected['action_request']))
            read = inspect_next(workspace,'test-run',Path(selected['fragment_request']))
            assessment=source.parent/'assessment.json'
            assessment.write_text(json.dumps({'outcome':'supports','observation':'Caller interpretation only.',
                'fragment_report_sha256':read['sha256']}))
            append_action(workspace,'test-run',assessment,parent_sha256=planned['sha256'])
            before={p:sha256_file(p) for p in workspace.rglob('*') if p.is_file()}
            with contextlib.redirect_stdout(io.StringIO()) as output:
                rc=cli.main(['replay','investigation-status','--workspace',str(workspace),'--run-id','test-run',
                    '--source-report',str(source),'--source-sha256',sha256_file(source),'--summary-only'])
            self.assertEqual(0,rc); summary=json.loads(output.getvalue())
            self.assertEqual('caller_support_requires_counterevidence',summary['state'])
            self.assertFalse(summary['root_cause_confirmed'] or summary['independent_review'])
            fact=summary['read_facts'][0]
            self.assertEqual(read['sha256'],fact['fragment_report_sha256'])
            self.assertEqual(len(read['report']['fragments'][0]['text'].encode()),fact['length'])
            event=next(r for r in summary['caller_interpretations'] if r['events'])['events'][0]
            self.assertEqual(q['id'],event['selected_proposal_id'])
            for request in summary['next_requests']:
                argv=shlex.split(request['prepare_command'])
                self.assertEqual(str(source),argv[argv.index('--source-report')+1])
                self.assertFalse(request['automatic_execution'])
            self.assertEqual(before,{p:sha256_file(p) for p in workspace.rglob('*') if p.is_file()})
            saved=Path(d)/'summary.json';saved.write_text(json.dumps(summary))
            self.assertEqual('pass',validate_path(saved,Path(__file__).resolve().parents[1]/'schemas')['status'])

    def test_explicit_baseline_inapplicable_stops_without_source_read_or_quality_claim(self):
        for disposition in ('baseline_not_applicable','insufficient_evidence'):
            with self.subTest(disposition=disposition), tempfile.TemporaryDirectory() as d:
                workspace,source,report=fixtures.InvestigationProposalTest().fixture(Path(d))
                q=report['budget']['hypothesis_schedule']['query_proposals'][0]
                selected=prepare_proposal(workspace,'test-run',source,sha256_file(source),q['id'])
                planned=append_action(workspace,'test-run',Path(selected['action_request']))
                termination=source.parent/'stop.json';termination.write_text(json.dumps({
                    'terminate_reason':'Explicit caller disposition with source/version evidence; not an independent label.',
                    'disposition':disposition}))
                append_action(workspace,'test-run',termination,parent_sha256=planned['sha256'])
                value=investigation_guidance(workspace,'test-run',source_path=source,source_sha256=sha256_file(source))
                self.assertEqual(disposition+'_by_caller',value['investigation_summary']['state'])
                self.assertEqual([],value['investigation_summary']['next_requests'])
                self.assertEqual(0,value['fragment_resume']['charged_read_bytes'])
                self.assertEqual('stopped_by_caller',value['next_step']['step'])

    def test_selected_proposal_drift_is_rejected_on_resume(self):
        with tempfile.TemporaryDirectory() as d:
            workspace,source,report=fixtures.InvestigationProposalTest().fixture(Path(d))
            q=report['budget']['hypothesis_schedule']['query_proposals'][0]
            selected=prepare_proposal(workspace,'test-run',source,sha256_file(source),q['id'])
            append_action(workspace,'test-run',Path(selected['action_request']))
            path=Path(selected['action_request']).parent/'proposal.json'
            original=path.read_bytes(); value=json.loads(original);value['purpose']='forged historical choice';path.write_text(json.dumps(value))
            with self.assertRaises(QualificationError):action_status(workspace,'test-run')
            path.write_bytes(original)
            self.assertEqual('awaiting_fragments',action_status(workspace,'test-run')['state'])

    def test_helper_review_uses_historical_selection_after_feedback_parent_changes(self):
        with tempfile.TemporaryDirectory() as d:
            f=large_fixtures.TestFragmentNavigationTest();workspace,source,report,_,_=f.fixture(d)
            q=next(q for q in report['budget']['hypothesis_schedule']['query_proposals'] if q.get('deferred_test'))
            _, assessed, _=f.resolve(workspace,source,q)
            feedback=investigation_guidance(workspace,'business',source_path=source,source_sha256=sha256_file(source))['hypothesis_feedback']
            helper=next(q for q in feedback['continuation_proposals'] if q['question_kind']=='inspect_fragment_test_helper')
            _,_,_=f.resolve(workspace,source,helper,assessed['sha256'])
            value=investigation_guidance(workspace,'business',source_path=source,source_sha256=sha256_file(source))
            review=value['hypothesis_feedback']['written_helper_reviews'][0]
            self.assertEqual(helper['id'],review['selected_proposal_id'])
            self.assertEqual(helper['id'],review['question_id'])
            self.assertNotEqual(helper['id'],review['review_question_id'])
            self.assertTrue(value['investigation_summary']['gaps'])

    def test_summary_only_requires_an_explicit_hash_bound_source(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(2,cli.main(['replay','investigation-status','--workspace',d,'--run-id','test-run','--summary-only']))
