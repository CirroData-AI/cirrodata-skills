"""Synthetic contracts for real human-use tooling; these are not independent reviews."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from evaluation import independent_trial as trial
from evaluation import independent_review_intake as intake
from evaluation.review_batches import FLAGS
from scripts.build_repo_index import build_index

ROOT = Path(__file__).resolve().parents[1]
WHEEL = ROOT / 'evaluation/f345-navigation-20261117/package/dist/cirrodata_skills-0.17.0-py3-none-any.whl'


def human():
    return {'name': 'synthetic-independent-human', 'source': 'explicit_human_response',
        'participated_in_rule_changes': False, 'participated_in_case_localization': False,
        'materials_already_seen': ['synthetic fixture only'], 'declared_at_utc': '2026-11-18T00:00:00Z'}


class IndependentValidationTest(unittest.TestCase):
    def test_blank_participating_or_integer_attestations_are_not_independence(self):
        trial.operator_record(human())
        for field, value in [('name', None), ('participated_in_rule_changes', None),
                ('participated_in_rule_changes', 0), ('participated_in_case_localization', True),
                ('source', 'generated_script'), ('declared_at_utc', '2026-11-18T08:00:00+08:00')]:
            changed = human(); changed[field] = value
            with self.assertRaises((ValueError, TypeError)):
                trial.operator_record(changed)

    def test_packet_bytes_and_paths_are_bound(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root/'input').write_text('fixed')
            trial.save(root/'packet.json', {'files_sha256': {'input': trial.sha(root/'input')}})
            trial.packet(root)
            (root/'input').write_text('changed')
            with self.assertRaisesRegex(ValueError, 'content drift'): trial.packet(root)

    def test_missing_actual_response_remains_pending(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); trial.save(root/'request.json', {'format':'unknown'})
            result=intake.consume(root, {'path':'request.json','sha256':trial.sha(root/'request.json')}, None)
            self.assertEqual('pending_actual_independent_response', result['status'])
            self.assertFalse(result['release_ready'] or result['required_test_authority'])

    def test_trial_return_directory_escape_is_rejected_before_reading_private_data(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder);root=base/'root';root.mkdir();private=base/'private';private.mkdir()
            (private/'export.json').write_text('not readable by this evaluation')
            (root/'escaped').symlink_to(private,target_is_directory=True)
            trial.save(root/'packet.json',{})
            original=Path.read_bytes
            def guarded(path):
                if path.resolve().is_relative_to(private):raise AssertionError('private content read')
                return original(path)
            with mock.patch.object(Path,'read_bytes',guarded),self.assertRaisesRegex(ValueError,'relative directory'):
                intake.consume_trial(root,{'path':'packet.json','sha256':trial.sha(root/'packet.json')},'escaped')

    def test_failed_command_preserves_full_output_exit_and_hash_history(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            with self.assertRaisesRegex(ValueError,'failed \\(7\\)'):
                trial.command(root,[sys.executable,'-c',
                    'import sys;print("partial output");print("failure detail",file=sys.stderr);sys.exit(7)'],
                    env=os.environ.copy(),operation='read')
            result=trial.load(root/'commands/0001.json')
            self.assertEqual(7,result['returncode'])
            self.assertIn('partial output',(root/result['stdout']['path']).read_text())
            self.assertIn('failure detail',(root/result['stderr']['path']).read_text())

    def test_context_return_recalculates_all_equal_current_arms_without_mutating_archives(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);case='synthetic-case';path='src/new.cpp';blob='b'*40;cid='d'*40
            current={'run_id':case,'baseline_commit':cid,'files':[{'path':path,'blob_id':blob}]}
            for archive in ('f1-cross-file-20261117','p2-catalog-efficiency-20261117','f345-navigation-20261117','h1-unbound-helper-20261117'):
                file=root/'evaluation'/archive/'checks/indexes-replay/replay/reports'/(case+'.report.json')
                file.parent.mkdir(parents=True)
                trial.save(file,current if archive[0]!='h' else {'files':[]})
            baseline=root/'evaluation/f1-cross-file-20261117/comparison.json'
            trial.save(baseline,{'first_pass':{'scorable':9,'complete_hits':8,'known_unrelated':32,'context_count':84,'unclassified_context_count':4},
                'cases':[{'case_id':case,'candidate_unknown_context':[path]}]})
            trial.save(root/'prediction.json',current);(root/'input').write_text('fixed input');(root/'human.md').write_text('Synthetic human: new.cpp is unrelated.')
            req={'format':'investigation-context-review-request/v1','reviewer':'synthetic-reviewer','case_id':case,'baseline_commit':cid,
                'input':{'path':'input','sha256':trial.sha(root/'input')},'prediction_commit':'a'*40,
                'frozen_prediction':{'path':'prediction.json','sha256':trial.sha(root/'prediction.json')},'items':[{'path':path,'blob_id':blob}]}
            trial.save(root/'request.json',req)
            res={'format':'investigation-context-review-return/v1','reviewer':req['reviewer'],'request_sha256':trial.sha(root/'request.json'),
                'source':'explicit_human_response','independence':{k:False for k in FLAGS},'reviewed_at_utc':'2026-11-18T00:00:00Z',
                'case_id':case,'baseline_commit':cid,'input_sha256':req['input']['sha256'],'prediction_commit':req['prediction_commit'],
                'prediction_sha256':req['frozen_prediction']['sha256'],'human_response':{'path':'human.md','sha256':trial.sha(root/'human.md')},
                'items':[{'path':path,'blob_id':blob,'classification':'unrelated','reason':'Synthetic unrelated context.'}]}
            trial.save(root/'result.json',res)
            refs=({'path':'request.json','sha256':trial.sha(root/'request.json')},{'path':'result.json','sha256':trial.sha(root/'result.json')})
            before=trial.sha(baseline);out=intake.noise_update(root,[refs])
            self.assertEqual(33,out['first_pass']['known_unrelated']);self.assertEqual(3,out['first_pass']['unclassified_context_count'])
            self.assertEqual(8,out['first_pass']['complete_hits']);self.assertEqual(before,trial.sha(baseline))
            self.assertFalse(out['formal_quality_proof'] or out['release_ready'])
            with self.assertRaisesRegex(ValueError,'unique'):intake.noise_update(root,[refs,refs])

    def review_fixture(self, root):
        source={'path':'framework/Proof.groovy','blob_id':'b'*40,'excerpt_sha256':'c'*64}
        fragment={'baseline_commit':'d'*40,'fragments':[source]}
        trial.save(root/'fragment.json', fragment)
        request={'format':'f345-independent-followup-review-request/v1','candidate_commit':'a'*40,
            'case_id':'synthetic-case','baseline_commit':'d'*40,
            'fragment':{'path':'fragment.json','sha256':trial.sha(root/'fragment.json')},'source':source}
        trial.save(root/'request.json',request);(root/'human.md').write_text('Synthetic test only: evidence insufficient.')
        result={'format':'followup-evidence-review-return/v1','request_sha256':trial.sha(root/'request.json'),
            'reviewer':'synthetic-reviewer','source':'explicit_human_response','independence':{k:False for k in FLAGS},
            'reviewed_at_utc':'2026-11-18T00:00:00Z',**{k:request[k] for k in ('candidate_commit','case_id','baseline_commit','fragment')},
            'source_evidence':source,'human_response':{'path':'human.md','sha256':trial.sha(root/'human.md')},
            'judgments':{k:{'conclusion':'insufficient','reason':'Synthetic source is insufficient.'}
                         for k in ('context','written_evidence','defect_coverage')}}
        return request,result

    def test_followup_insufficient_export_is_valid_but_never_promotes_quality(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);_,result=self.review_fixture(root)
            result['reviewed_at_utc'] = '2026-11-18'
            trial.save(root/'return.json',result)
            out=intake.consume(root,{'path':'request.json','sha256':trial.sha(root/'request.json')},
                              {'path':'return.json','sha256':trial.sha(root/'return.json')})
            self.assertEqual('actual_response_validated',out['status'])
            self.assertFalse(out['release_ready'] or out['required_test_authority'] or out['first_pass_backfilled'])

    def test_wrong_bindings_boolean_surrogates_and_unsigned_text_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);_,original=self.review_fixture(root)
            variants=[]
            for key,value in [('candidate_commit','e'*40),('source','generated'),('reviewed_at_utc',None)]:
                r=copy.deepcopy(original);r[key]=value;variants.append(r)
            r=copy.deepcopy(original);r['independence'][FLAGS[0]]=0;variants.append(r)
            r=copy.deepcopy(original);r['human_response']['sha256']='0'*64;variants.append(r)
            r=copy.deepcopy(original);r['judgments']['context']['conclusion']='supports';variants.append(r)
            for i,result in enumerate(variants):
                file=root/f'bad-{i}.json';trial.save(file,result)
                with self.assertRaises((ValueError,TypeError)):
                    intake.consume(root,{'path':'request.json','sha256':trial.sha(root/'request.json')},
                                   {'path':file.name,'sha256':trial.sha(file)})

    def test_installed_only_actual_operations_record_notes_resume_and_failed_read_cap(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);repo=root/'repo';repo.mkdir()
            files={'src/value.cpp':'int mystery(int x) { return x; }\n',
                'regression-test/suites/x/seed.groovy':'seed("select mystery(0)")\n',
                'regression-test/suites/x/large.groovy':'// pad\n'*15000+'compareQuery("select mystery(1)")\n',
                'framework/Checks.groovy': 'class Checks {\n void seed(String q) { sql(q) }\n void compareQuery(String q) { sql(q) }\n}\n'+'// pad\n'*12000}
            for name,text in files.items():
                p=repo/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
            for args in (['init','-q'],['config','user.name','Synthetic'],['config','user.email','synthetic@example.invalid'],['add','.'],['commit','-qm','synthetic fixture']):
                subprocess.run(['git','-C',str(repo),*args],check=True)
            baseline=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
            index=root/'index';index.mkdir();summary=build_index(repo,index,512,False,[],True)
            packet=root/'packet';packet.mkdir();wheel=packet/WHEEL.name;wheel.write_bytes(WHEEL.read_bytes())
            inputfile=packet/'input.json';trial.save(inputfile,{'schema_version':'cirrodata.localization-input/v1',
                'case_id':'synthetic-case','description':'Wrong function result','reproduction':{'sql':'select mystery(1);'},
                'source_policy':{'labels_available':False,'historical_patch_available':False}})
            trial.save(packet/'packet.json',{'files_sha256':{'input.json':trial.sha(inputfile),wheel.name:trial.sha(wheel)},
                'candidate_commit':'d20e7c7b38d48bd4ff72fce47faa269d85c2be87','wheel':wheel.name,'wheel_sha256':trial.sha(wheel),
                'tasks':[{'case_id':'synthetic-case','input':'input.json','input_sha256':trial.sha(inputfile),
                    'query':'Wrong function result','repo':str(repo),'index':str(index),'baseline':baseline,'index_binding':summary['repository_binding']}],
                'fragment_attempts_max':1,'human_minutes_stop_per_case':45,
                'first_pass_limits':{'max_files':11,'max_terms':12,'max_inspected_files':64,'max_blob_bytes':65536,'max_source_bytes':262144}})
            trial.save(root/'operator.json',human());session=root/'session'
            started=trial.start(packet,'synthetic-case',root/'operator.json',session)
            self.assertEqual('awaiting_independent_use',started['status'])
            with self.assertRaisesRegex(ValueError,'already started'):
                trial.start(packet,'synthetic-case',root/'operator.json',root/'another-session')
            status=trial.invoke(session,'status');source=Path(trial.load(session/'session.json')['source_report'])
            report=trial.load(source)
            q=next(q for q in report['budget']['hypothesis_schedule']['query_proposals'] if q['question_kind']=='inspect_deferred_test_candidate')
            prepared=trial.invoke(session,'prepare',proposal_id=q['id'])
            planned=trial.invoke(session,'action',request=prepared['action_request'])
            read=trial.invoke(session,'read',request=prepared['fragment_request'])
            assessment=source.parent/'assessment.json'
            trial.save(assessment,{'outcome':'inconclusive','observation':'Synthetic human note; no independent real-case conclusion.',
                'fragment_report_sha256':read['sha256']})
            trial.invoke(session,'action',request=assessment,parent=planned['sha256'])
            with self.assertRaisesRegex(ValueError,'attempt cap'):trial.invoke(session,'read',request=prepared['fragment_request'])
            final=trial.invoke(session,'status');again=trial.invoke(session,'status');self.assertEqual(final,again)
            self.assertEqual(1,final['fragment_resume']['completed_rounds'])
            reflection={'operator':human()['name'],'conclusion':'insufficient','supported':'Read action4; no sufficient evidence.',
                'counterevidence':'No contradiction established; unknown.','competing_explanations':'Unresolved; no inference.',
                'stop_reason':'Fixed synthetic read cap reached.','human_minutes':1,'manual_interventions':[],
                'usefulness':'inconclusive','finished_at_utc':'2026-11-18T00:00:00Z'}
            trial.save(root/'reflection.json',reflection)
            out=trial.export(session,root/'reflection.json')
            self.assertFalse(out['formal_quality_approved'] or out['release_ready'] or out['first_pass_backfilled'])
            self.assertGreater(out['costs']['fragment_git_bytes'],0)
            self.assertGreater(out['costs']['returned_excerpt_bytes'],0)
            self.assertEqual(1,out['costs']['fragment_attempts_including_failed'])
            receipt=intake.consume_trial(root,{'path':'packet/packet.json','sha256':trial.sha(packet/'packet.json')},'session')
            self.assertEqual('actual_use_export_validated_pending_usefulness_review',receipt['status'])
            self.assertFalse(receipt['formal_quality_approved'] or receipt['release_ready'])
            raw=(session/'commands/0001.stdout').read_bytes()
            (session/'commands/0001.stdout').write_bytes(raw+b'changed')
            with self.assertRaisesRegex(ValueError,'output drift'):
                intake.consume_trial(root,{'path':'packet/packet.json','sha256':trial.sha(packet/'packet.json')},'session')
            (session/'commands/0001.stdout').write_bytes(raw)
            with self.assertRaisesRegex(ValueError,'already exported'):trial.invoke(session,'status')
            self.assertTrue((session/'export.json').is_file())
            # Post-install source drift cannot be concealed by an intact wheel.
            value=trial.load(session/'session.json');(session/'target/cirrodata_skills/__init__.py').write_text('changed')
            with self.assertRaisesRegex(ValueError,'byte drift'):trial.invoke(session,'fragment-status')


if __name__=='__main__': unittest.main()
