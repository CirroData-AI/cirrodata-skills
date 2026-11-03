import contextlib,hashlib,io,json,tempfile,unittest
from pathlib import Path
from tests import test_localization_investigation as fixtures
from cirrodata_skills import cli
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_cycle import append_action,action_status
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.repair_cycle_bootstrap import sha256_file
from cirrodata_skills.qualification import QualificationError
from cirrodata_skills.relation_index import extract_anchors,resolve_anchors
from scripts.build_repo_index import build_index
ROOT=Path(__file__).resolve().parents[1]

class InvestigationProposalTest(unittest.TestCase):
    def fixture(self,root,large=False):
        query='LOAD DATA LOCAL INFILE input INTO TABLE t;' if large else 'decimal_shift(0) returns wrong value'
        extra={'grammar/Sql.g4':'/*'+('x'*70000)+'*/\nunsupportedStatement\n : LOAD requestBody # pendingLoad\n ;\n'} if large else {}
        workspace,repo=fixtures.LocalizationInvestigationTest().fixture(root,query,extra)
        index=root/'index';build_index(repo,index,512,False,[],True)
        report=investigate_run(workspace,'test-run',relation_index=index)
        source=workspace/'inputs/test-run/source.json';source.write_text(json.dumps(report))
        return workspace,source,report

    def test_cli_generated_question_reaches_existing_read_assess_cycle(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,report=self.fixture(Path(directory))
            proposal=report['budget']['hypothesis_schedule']['query_proposals'][0]
            with contextlib.redirect_stdout(io.StringIO()) as out:
                result=cli.main(['replay','investigation-proposal','--workspace',str(workspace),'--run-id','test-run',
                    '--source-report',str(source),'--source-sha256',sha256_file(source),'--proposal-id',proposal['id']])
            self.assertEqual(0,result)
            selected=json.loads(out.getvalue())
            self.assertFalse(selected['automatic_mutation_authorized'])
            planned=append_action(workspace,'test-run',Path(selected['action_request']))
            observed=inspect_next(workspace,'test-run',Path(selected['fragment_request']))
            assessment=source.parent/'assessment.json'
            assessment.write_text(json.dumps({'outcome':'inconclusive','observation':'Body was read; competing responsibility still needs review.',
                                             'fragment_report_sha256':observed['sha256']}))
            append_action(workspace,'test-run',assessment,parent_sha256=planned['sha256'])
            status=action_status(workspace,'test-run')
            self.assertEqual('assessed_unreviewed',status['state'])
            self.assertEqual([],status['allowed_files'])

    def test_deferred_grammar_has_a_real_pending_hypothesis_without_claiming_body_read(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,report=self.fixture(Path(directory),large=True)
            self.assertEqual('evidence_required',report['status'])
            schedule=report['budget']['hypothesis_schedule']
            self.assertEqual(1,len(schedule['hypotheses']))
            h=schedule['hypotheses'][0]
            self.assertEqual('indexed_anchor_not_body',h['group_basis'])
            self.assertTrue(all(e['symbols']==[] for e in h['evidence']))
            proposal=schedule['query_proposals'][0]
            selected=prepare_proposal(workspace,'test-run',source,sha256_file(source),proposal['id'])
            action=append_action(workspace,'test-run',Path(selected['action_request']))
            read=inspect_next(workspace,'test-run',Path(selected['fragment_request']))
            self.assertGreater(read['report']['round_read_bytes'],65536)
            self.assertFalse(action['report']['root_cause_confirmed'])

    def test_changed_source_invalid_proposal_and_repeated_materialization_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,report=self.fixture(Path(directory))
            original=source.read_bytes();bound=sha256_file(source)
            proposal=report['budget']['hypothesis_schedule']['query_proposals'][0]
            source.write_bytes(original+b'\n')
            with self.assertRaisesRegex(QualificationError,'hash-bound'):
                prepare_proposal(workspace,'test-run',source,bound,proposal['id'])
            source.write_bytes(original)
            with self.assertRaisesRegex(QualificationError,'exactly one'):
                prepare_proposal(workspace,'test-run',source,bound,'0'*64)
            prepare_proposal(workspace,'test-run',source,bound,proposal['id'])
            with self.assertRaisesRegex(QualificationError,'already materialized'):
                prepare_proposal(workspace,'test-run',source,bound,proposal['id'])

    def test_grammar_entry_retains_unresolved_and_competing_visitors(self):
        records=extract_anchors('Sql.g4','statement\n : LOAD request # pendingLoad\n | LOAD other # anotherLoad\n ;','a'*40,complete=True)
        records+=extract_anchors('A.java','public Object visitPendingLoad(Context c) { return null; }','b'*40,complete=True)
        records+=extract_anchors('B.java','public Object visitPendingLoad(Context c) { return null; }','c'*40,complete=True)
        entries=[r for r in resolve_anchors(records) if r['kind']=='grammar_entry']
        self.assertEqual(2,len(entries))
        matched=next(e for e in entries if e['symbol']=='pendingLoad')
        self.assertEqual(2,len(matched['targets']))
        self.assertEqual('unresolved',next(e for e in entries if e['symbol']=='anotherLoad')['resolution'])
        self.assertTrue(all(e['semantic_resolution']=='not_evaluated' for e in entries))

    def test_malformed_proposal_fails_as_contract_error_without_creating_requests(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace,source,report=self.fixture(Path(directory))
            proposal=report['budget']['hypothesis_schedule']['query_proposals'][0]
            proposal['fragment_request']=None
            payload={k:v for k,v in proposal.items() if k!='id'}
            proposal['id']=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()
            source.write_text(json.dumps(report))
            with self.assertRaisesRegex(QualificationError,'invalid generated proposal'):
                prepare_proposal(workspace,'test-run',source,sha256_file(source),proposal['id'])
            self.assertFalse((source.parent/'investigation-proposals').exists())
