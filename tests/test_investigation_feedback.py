import contextlib
import copy
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tests import test_localization_investigation as fixtures
from cirrodata_skills import cli
from cirrodata_skills.investigation_cycle import append_action,action_status
from cirrodata_skills.investigation_feedback import hypothesis_feedback
from cirrodata_skills.investigation_guidance import investigation_guidance
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from scripts.build_repo_index import build_index


class InvestigationFeedbackTest(unittest.TestCase):
    def fixture(self, directory):
        root=Path(directory)
        workspace,repo=fixtures.LocalizationInvestigationTest().fixture(root,'GET /api/widgets/42 returns wrong response',{
            'api/Web.java':'import shared.Guard; @RequestMapping("/api/widgets") class Web extends Guard { '
                '@GetMapping("/{id}") public int read() { return 0; } }',
            'shared/Guard.java':'package shared; public class Guard {}',
        })
        index=root/'index';build_index(repo,index,512,False,[],True)
        report=investigate_run(workspace,'test-run',relation_index=index)
        source=workspace/'inputs/test-run/source.json';source.write_text(json.dumps(report))
        question=next(q for q in report['budget']['hypothesis_schedule']['query_proposals'] if q['path']=='api/Web.java')
        selected=prepare_proposal(workspace,'test-run',source,sha256_file(source),question['id'])
        return workspace,source,report,question,selected

    def resolve(self,workspace,source,selection,outcome,*,action_parent=None,fragment_parent=None):
        plan=append_action(workspace,'test-run',Path(selection['action_request']),parent_sha256=action_parent)
        read=inspect_next(workspace,'test-run',Path(selection['fragment_request']),parent_sha256=fragment_parent)
        assessment=source.parent/(outcome+'.json')
        assessment.write_text(json.dumps({'outcome':outcome,'observation':'Caller interpretation remains unreviewed.',
                                         'fragment_report_sha256':read['sha256']}))
        resolved=append_action(workspace,'test-run',assessment,parent_sha256=plan['sha256'])
        return resolved,read

    def test_support_feedback_recommends_uninspected_other_side_without_truth_or_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,report,question,selected=self.fixture(directory)
            self.resolve(workspace,source,selected,'supports')
            before={str(p):sha256_file(p) for p in workspace.rglob('*') if p.is_file()}
            output=io.StringIO()
            with contextlib.redirect_stdout(output):
                code=cli.main(['replay','investigation-status','--workspace',str(workspace),'--run-id','test-run',
                               '--source-report',str(source),'--source-sha256',sha256_file(source)])
            self.assertEqual(0,code)
            status=json.loads(output.getvalue());feedback=status['hypothesis_feedback']
            own=next(h for h in feedback['hypotheses'] if h['hypothesis_id']==question['hypothesis_id'])
            self.assertEqual('support_requires_counterevidence',own['feedback_state'])
            self.assertEqual(1,own['counts']['supports'])
            self.assertFalse(own['root_cause_confirmed'] or own['independent_review'])
            self.assertEqual('inspect_other_relation_side',feedback['next_questions'][0]['reason'])
            self.assertNotIn(question['id'],[q['proposal_id'] for q in feedback['next_questions']])
            self.assertEqual('review_hypothesis_feedback',status['next_step']['step'])
            self.assertEqual('',status['next_step']['command'])
            self.assertFalse(feedback['automatic_selection'] or feedback['automatic_mutation_authorized'])
            self.assertEqual([],feedback['allowed_files'])
            self.assertEqual(before,{str(p):sha256_file(p) for p in workspace.rglob('*') if p.is_file()})

    def test_fragment_grounded_followup_is_fresh_selectable_and_preserves_original_prediction(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,report,question,selected=self.fixture(directory)
            source_hash=sha256_file(source)
            resolved,read=self.resolve(workspace,source,selected,'supports')
            feedback=hypothesis_feedback(workspace,'test-run',source,source_hash)
            followups=feedback['continuation_proposals']
            self.assertEqual(1,len(followups))
            followup=followups[0]
            self.assertEqual('evidence_driven_relation_countercheck',followup['question_kind'])
            self.assertEqual('shared/Guard.java',followup['path'])
            self.assertEqual(read['sha256'],followup['discriminating_evidence']['fragment_report_sha256'])
            self.assertEqual(resolved['sha256'],followup['continuation_binding']['action_parent_sha256'])
            self.assertEqual('supports',followup['discriminating_evidence']['caller_outcome'])
            self.assertEqual('explicit_anchor_present',followup['discriminating_evidence']['observation'])
            self.assertFalse(followup['automatic_execution'] or followup['root_cause_confirmed'])
            original=next(q for q in report['budget']['hypothesis_schedule']['query_proposals']
                          if q['id']==followup['continuation_of'])
            self.assertEqual(original['fragment_request'],followup['fragment_request'])
            self.assertNotEqual(original['id'],followup['id'])
            second=prepare_proposal(workspace,'test-run',source,source_hash,followup['id'])
            stored=json.loads((Path(second['fragment_request']).parent/'proposal.json').read_bytes())
            self.assertEqual(followup,stored)
            self.resolve(workspace,source,second,'inconclusive',action_parent=resolved['sha256'],
                         fragment_parent=read['sha256'])
            after=hypothesis_feedback(workspace,'test-run',source,source_hash)
            self.assertEqual([],after['continuation_proposals'])
            self.assertEqual([],after['next_questions'])
            self.assertTrue(after['requires_new_bounded_question'])
            self.assertEqual(source_hash,sha256_file(source))
            self.assertEqual([],after['allowed_files'])
            self.assertFalse(after['automatic_mutation_authorized'])

    def test_continuation_id_cannot_be_reused_after_action_state_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,_,_,selected=self.fixture(directory)
            resolved,read=self.resolve(workspace,source,selected,'supports')
            previous=hypothesis_feedback(workspace,'test-run',source,sha256_file(source))['continuation_proposals'][0]
            self.resolve(workspace,source,selected,'refutes',action_parent=resolved['sha256'],fragment_parent=read['sha256'])
            with self.assertRaisesRegex(QualificationError,'exactly one existing generated proposal'):
                prepare_proposal(workspace,'test-run',source,sha256_file(source),previous['id'])
            current=hypothesis_feedback(workspace,'test-run',source,sha256_file(source))['continuation_proposals'][0]
            self.assertNotEqual(previous['id'],current['id'])
            self.assertEqual('refutes',current['discriminating_evidence']['caller_outcome'])

    def test_truncated_http_delegate_anchor_refines_the_unread_implementation_question_conservatively(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            workspace,repo=fixtures.LocalizationInvestigationTest().fixture(root,'GET /api/widgets/42 wrong response',{
                'api/Web.java':'package api; import backend.Service; @RequestMapping("/api/widgets") '
                    'class Web { private Service service; @GetMapping("/{id}") '
                    'public String read() { return service.render(); } }',
                'backend/Service.java':'package backend; public class Service { '
                    'public String render() { return "ok"; } }',
            })
            index=root/'index';build_index(repo,index,512,False,[],True)
            report=investigate_run(workspace,'test-run',relation_index=index)
            source=workspace/'inputs/test-run/source.json';source.write_text(json.dumps(report))
            first=next(q for q in report['budget']['hypothesis_schedule']['query_proposals']
                       if q.get('relation_side')=='source' and q['distinguishing_relation']['kind']=='http_member_delegation')
            selected=prepare_proposal(workspace,'test-run',source,sha256_file(source),first['id'])
            self.resolve(workspace,source,selected,'refutes')
            feedback=hypothesis_feedback(workspace,'test-run',source,sha256_file(source))
            refined=next(q for q in feedback['continuation_proposals'] if q['path']=='backend/Service.java')
            # The indexed range starts at render(), after the receiver/dot.
            # Do not claim that the fragment alone proved a call expression.
            self.assertEqual('explicit_anchor_present',refined['discriminating_evidence']['observation'])
            self.assertEqual('refutes',refined['discriminating_evidence']['caller_outcome'])
            self.assertIn('different_runtime_path_or_missing_contract',refined['competing_explanations'])
            self.assertFalse(refined['root_cause_confirmed'])

    def test_comments_or_wrong_fragment_offsets_cannot_ground_new_questions(self):
        from cirrodata_skills.investigation_discrimination import continuation_questions
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,report,question,selected=self.fixture(directory)
            _,read=self.resolve(workspace,source,selected,'supports')
            feedback=hypothesis_feedback(workspace,'test-run',source,sha256_file(source))
            parameters=dict(source_sha256=sha256_file(source),action_parent_sha256=feedback['action_parent_sha256'],
                            fragment_parent_sha256=feedback['fragment_parent_sha256'])
            changed=copy.deepcopy(read['report'])
            fragment=changed['fragments'][0]
            fragment['text']='// '+question['distinguishing_relation']['source_symbol']
            fragment['offset']=question['distinguishing_relation']['source_byte_offset']
            questions=continuation_questions(report['budget']['hypothesis_schedule'],feedback['hypotheses'],
                [question],feedback['next_questions'],{read['sha256']:changed},**parameters)
            self.assertEqual([],questions)
            fragment['text']=question['distinguishing_relation']['source_symbol']
            fragment['offset']+=10000
            self.assertEqual([],continuation_questions(report['budget']['hypothesis_schedule'],feedback['hypotheses'],
                [question],feedback['next_questions'],{read['sha256']:changed},**parameters))

    def test_conflicting_feedback_preserves_both_events_and_never_drops_the_hypothesis(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,_,question,selected=self.fixture(directory)
            first,read=self.resolve(workspace,source,selected,'supports')
            self.resolve(workspace,source,selected,'refutes',action_parent=first['sha256'],fragment_parent=read['sha256'])
            feedback=hypothesis_feedback(workspace,'test-run',source,sha256_file(source))
            own=next(h for h in feedback['hypotheses'] if h['hypothesis_id']==question['hypothesis_id'])
            self.assertEqual('conflicting_caller_assessments',own['feedback_state'])
            self.assertEqual(2,len(own['events']))
            self.assertEqual((1,1),(own['counts']['supports'],own['counts']['refutes']))
            self.assertFalse(own['root_cause_confirmed'])

    def test_changed_source_snapshot_cannot_inherit_old_feedback(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,_,_,selected=self.fixture(directory)
            self.resolve(workspace,source,selected,'supports')
            original=sha256_file(source)
            source.write_bytes(source.read_bytes()+b'\n')
            with self.assertRaisesRegex(QualificationError,'hash-bound'):
                hypothesis_feedback(workspace,'test-run',source,original)
            feedback=hypothesis_feedback(workspace,'test-run',source,sha256_file(source))
            self.assertEqual(1,len(feedback['excluded_resolutions']))
            self.assertTrue(all(h['counts']['supports']==0 for h in feedback['hypotheses']))

    def test_pending_action_blocks_question_selection_and_requires_resolution(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,_,question,selected=self.fixture(directory)
            append_action(workspace,'test-run',Path(selected['action_request']))
            feedback=hypothesis_feedback(workspace,'test-run',source,sha256_file(source))
            self.assertTrue(feedback['selection_blocked'])
            self.assertEqual([],feedback['next_questions'])
            self.assertEqual([],feedback['continuation_proposals'])
            own=next(h for h in feedback['hypotheses'] if h['hypothesis_id']==question['hypothesis_id'])
            self.assertEqual('awaiting_action_resolution',own['feedback_state'])

    def test_partial_source_arguments_and_tampered_evidence_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,report,_,_=self.fixture(directory)
            with self.assertRaisesRegex(QualificationError,'both source'):
                investigation_guidance(workspace,'test-run',source_path=source)
            changed=copy.deepcopy(report)
            changed['budget']['hypothesis_schedule']['hypotheses'][0]['evidence_sha256']='0'*64
            source.write_text(json.dumps(changed))
            with self.assertRaisesRegex(QualificationError,'evidence drift'):
                hypothesis_feedback(workspace,'test-run',source,sha256_file(source))

    def test_empty_pending_state_with_exhausted_budget_does_not_offer_new_reads(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,_,_,_,_=self.fixture(directory)
            snapshot=action_status(workspace,'test-run')
            snapshot['fragment_resume']['status']='budget_exhausted'
            with patch('cirrodata_skills.investigation_guidance.action_status',return_value=snapshot):
                status=investigation_guidance(workspace,'test-run')
            self.assertEqual('review_existing_evidence',status['next_step']['step'])
            self.assertEqual('',status['next_step']['command'])

    def test_blocked_termination_reason_remains_in_hypothesis_feedback(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,_,question,selected=self.fixture(directory)
            plan=append_action(workspace,'test-run',Path(selected['action_request']))
            terminate=source.parent/'terminate.json'
            terminate.write_text(json.dumps({'terminate_reason':'Required runtime observation is unavailable.'}))
            append_action(workspace,'test-run',terminate,parent_sha256=plan['sha256'])
            feedback=hypothesis_feedback(workspace,'test-run',source,sha256_file(source))
            own=next(h for h in feedback['hypotheses'] if h['hypothesis_id']==question['hypothesis_id'])
            self.assertEqual('blocked_action',own['feedback_state'])
            self.assertEqual(1,own['counts']['terminated_blocked'])
            self.assertIn('runtime observation',own['events'][0]['termination_reason'])
            self.assertNotIn(question['id'],[q['proposal_id'] for q in feedback['next_questions']])

    def test_concurrent_history_change_rejects_feedback_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,_,_,_=self.fixture(directory)
            snapshot=action_status(workspace,'test-run')
            changed=copy.deepcopy(snapshot);changed['records']=1
            with patch('cirrodata_skills.investigation_feedback.action_status',side_effect=[snapshot,changed]):
                with self.assertRaisesRegex(QualificationError,'history changed'):
                    hypothesis_feedback(workspace,'test-run',source,sha256_file(source))

    def test_same_directory_relation_retains_the_uninspected_other_file_after_feedback(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            workspace,repo=fixtures.LocalizationInvestigationTest().fixture(root,'GET /api/widgets/42 wrong response',{
                'shared/Web.java':'package shared; @RequestMapping("/api/widgets") class Web extends Guard { '
                                  '@GetMapping("/{id}") public int read() { return 0; } }',
                'shared/Guard.java':'package shared; public class Guard {}',
            })
            index=root/'index';build_index(repo,index,512,False,[],True)
            report=investigate_run(workspace,'test-run',relation_index=index)
            source=workspace/'inputs/test-run/source.json';source.write_text(json.dumps(report))
            questions=report['budget']['hypothesis_schedule']['query_proposals']
            first=next(q for q in questions if q['path']=='shared/Web.java')
            other=next(q for q in questions if q['path']=='shared/Guard.java')
            self.assertEqual(first['hypothesis_id'],other['hypothesis_id'])
            self.assertLessEqual(len(questions),8)
            selected=prepare_proposal(workspace,'test-run',source,sha256_file(source),first['id'])
            self.resolve(workspace,source,selected,'supports')
            feedback=hypothesis_feedback(workspace,'test-run',source,sha256_file(source))
            ids=[q['proposal_id'] for q in feedback['next_questions']]
            self.assertNotIn(first['id'],ids)
            self.assertIn(other['id'],ids)
            self.assertEqual('inspect_other_relation_side',next(q['reason'] for q in feedback['next_questions']
                                                               if q['proposal_id']==other['id']))
            self.assertFalse(feedback['automatic_selection'] or feedback['automatic_mutation_authorized'])
            self.assertEqual([],feedback['allowed_files'])

    def test_same_file_explicit_anchors_keep_both_questions_and_resume_without_reconfirming_ownership(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            workspace,repo=fixtures.LocalizationInvestigationTest().fixture(root,'widget_fn(1) returns wrong value',{
                'src/Registry.java': 'class Registry {\n'
                    '  void register() { scalar(Widget.class, "widget_fn"); }\n'
                    '  @ExecFunction(name = "widget_fn")\n'
                    '  static int widget_fn(int value) { return value; }\n}\n',
            })
            index=root/'index';build_index(repo,index,512,False,[],True)
            report=investigate_run(workspace,'test-run',relation_index=index)
            source=workspace/'inputs/test-run/source.json';source.write_text(json.dumps(report))
            questions=report['budget']['hypothesis_schedule']['query_proposals']
            pair=[q for q in questions if q['path']=='src/Registry.java']
            self.assertEqual(2,len(pair))
            self.assertEqual({'source','target'},{q['relation_side'] for q in pair})
            self.assertEqual(1,len({q['hypothesis_id'] for q in pair}))
            self.assertEqual(2,len({q['id'] for q in pair}))
            self.assertNotEqual(pair[0]['fragment_request'],pair[1]['fragment_request'])
            self.assertEqual(pair[0]['distinguishing_relation'],pair[1]['distinguishing_relation'])
            self.assertLessEqual(len(questions),8)
            self.assertEqual(65536,report['budget']['max_blob_bytes'])
            self.assertEqual(262144,report['budget']['max_source_bytes'])
            first=prepare_proposal(workspace,'test-run',source,sha256_file(source),pair[0]['id'])
            resolved,read=self.resolve(workspace,source,first,'supports')
            feedback=hypothesis_feedback(workspace,'test-run',source,sha256_file(source))
            remaining=next(q for q in feedback['next_questions'] if q['proposal_id']==pair[1]['id'])
            self.assertEqual('inspect_other_relation_side',remaining['reason'])
            self.assertNotIn(pair[0]['id'],[q['proposal_id'] for q in feedback['next_questions']])
            second=prepare_proposal(workspace,'test-run',source,sha256_file(source),pair[1]['id'])
            _,second_read=self.resolve(workspace,source,second,'inconclusive',
                                      action_parent=resolved['sha256'],fragment_parent=read['sha256'])
            self.assertEqual(0,second_read['report']['round_read_bytes'])
            feedback=hypothesis_feedback(workspace,'test-run',source,sha256_file(source))
            self.assertFalse({q['id'] for q in pair} & {q['proposal_id'] for q in feedback['next_questions']})
            self.assertTrue(all(not h['root_cause_confirmed'] for h in feedback['hypotheses']))
            self.assertFalse(feedback['automatic_selection'] or feedback['automatic_mutation_authorized'])
            self.assertEqual([],feedback['allowed_files'])
