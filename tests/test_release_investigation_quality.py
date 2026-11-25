from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import yaml

from cirrodata_skills.investigation_domain_coverage import DOMAINS, POLICY_SHA256
from cirrodata_skills.repair_cycle_bootstrap import sha256_object
from evaluation.investigation_arms import BoundReader
from evaluation.investigation_quality import evaluate
from evaluation.review_batches import FLAGS, make_batch
from evaluation.review_consumption import payload_digest
from cirrodata_skills.release_investigation_quality import validate_quality, CHECKS
from scripts import release_readiness

ROOT=Path(__file__).resolve().parents[1]


class ReleaseInvestigationQualityTest(unittest.TestCase):
    def fixture(self, root):
        """Synthetic binding contract only; these are not independent labels."""
        (root/'VERSION').write_text('0.18.0rc1')
        self.root=root
        def write(name, value):
            p=root/name;p.write_text(json.dumps(value,indent=2)+'\n')
            return {'path':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        self.write=write
        binding={'schema_version':'cirrodata.release-candidate-binding/v1','candidate_commit':'a'*40,'product_fingerprint':'b'*64}
        thresholds=ROOT/'evaluation/global-investigation-v1/thresholds-v1.json'
        target=root/'thresholds.json';target.write_bytes(thresholds.read_bytes())
        threshold_ref={'path':target.name,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
        from evaluation.investigation_scoring import PROTOCOL_V2
        # Freeze exact canonical protocol bytes, rather than depending on JSON whitespace.
        protocol_file=ROOT/'evaluation/global-investigation-v1/scoring-protocol-v2.json'
        (root/'protocol.json').write_bytes(protocol_file.read_bytes())
        protocol_ref={'path':'protocol.json','sha256':hashlib.sha256(protocol_file.read_bytes()).hexdigest()}
        cases={};locks=[]
        for i in range(12):
            cid=f'synthetic-{i}'
            contract=write(f'contract-{i}.json',{'repository':{'base_sha':'c'*40}})
            report=write(f'report-{i}.json',{'run_id':cid,'input_sha256':contract['sha256'],'baseline_commit':'c'*40,
                'budget':{'max_files':11,'max_inspected_files':64,'max_blob_bytes':65536,'max_source_bytes':262144,
                    'max_terms':12,'inspected_bytes':20,'total_search_probes':1},'automatic_mutation_authorized':False,
                'allowed_files':[],'allowed_test_files':[],'required_tests':[]})
            cases[cid]={'control_commit':'a'*40,'contract':contract,'report':report}
            locks.append({'case_id':cid})
        arm=write('candidate.json',{'format':'investigation-evaluation-arm/v2','arm':'candidate','cases':cases})
        base=write('baseline.json',{'fixture':'synthetic baseline'})
        summary=write('reviews.json',{'fixture':'unit-only review binding'})
        q={'format':'investigation-paired-quality/v2','status':'passed','quality_metrics_calculated':True,
            'checks':{k:True for k in CHECKS},'prediction_input':False,'automatic_mutation_authorized':False,
            'allowed_files':[],'required_tests':[],'scored_autonomous_cases':12,'attempt_denominator':12,
            'domain_counts':{k:2 for k in ('FE analysis/rewrite','BE scalar/execution','LOAD/protocol',
                'storage/recovery','catalog/schema-change','auth/transaction')},
            'original_metrics':{'candidate':{'responsibility_group_recall':8/9},'recall_delta':0.2,'unrelated_context_delta':-0.1},
            'scoring_protocol':PROTOCOL_V2,'candidate_manifest_sha256':arm['sha256'],
            'baseline_manifest_sha256':base['sha256'],'summary_sha256':summary['sha256'],
            'thresholds_sha256':threshold_ref['sha256'],'scoring_protocol_sha256':protocol_ref['sha256']}
        proof={'format':'cirrodata.release-investigation-quality/v1','candidate_binding':binding,
            'quality_report':write('quality.json',q),'candidate_manifest':arm,'baseline_manifest':base,
            'review_summary':summary,'thresholds':threshold_ref,'scoring_protocol':protocol_ref,
            'input_locks':[write('locks.json',{'cases':locks})],
            'labels':[write('labels.json',{'fixture':'synthetic only, not release evidence'})]}
        plan=root/'plan.yaml';plan.write_text(yaml.safe_dump({'candidate_binding':binding,
            'investigation_quality':write('proof.json',proof)}))
        return plan,proof,q

    def reseal(self, plan, proof, q):
        proof['quality_report']=self.write('quality.json',q)
        value=yaml.safe_load(plan.read_text());value['investigation_quality']=self.write('proof.json',proof)
        plan.write_text(yaml.safe_dump(value))

    def test_valid_exported_binding_and_post_hash_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);plan,proof,q=self.fixture(root)
            self.assertEqual('passed',validate_quality(root,plan)['status'])
            (root/'labels.json').write_text('{}')
            self.assertEqual('blocked',validate_quality(root,plan)['status'])

    def test_failed_forged_metrics_stale_candidate_and_changed_budget_are_blocked(self):
        for failure in ('failed','metric','stale_candidate','budget'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as d:
                root=Path(d);plan,proof,q=self.fixture(root)
                if failure=='failed':q['status']='failed'
                elif failure=='metric':q['original_metrics']['candidate']['responsibility_group_recall']=0.56
                else:
                    arm=json.loads((root/'candidate.json').read_text())
                    if failure=='stale_candidate':arm['cases']['synthetic-0']['control_commit']='d'*40
                    else:
                        ref=arm['cases']['synthetic-0']['report'];r=json.loads((root/ref['path']).read_text())
                        r['budget']['max_blob_bytes']=1048576;arm['cases']['synthetic-0']['report']=self.write(ref['path'],r)
                    proof['candidate_manifest']=self.write('candidate.json',arm);q['candidate_manifest_sha256']=proof['candidate_manifest']['sha256']
                self.reseal(plan,proof,q)
                self.assertEqual('blocked',validate_quality(root,plan)['status'])

    def test_engineering_and_approvals_alone_cannot_make_018_ready_stable_is_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);plan=root/'plan.yaml';plan.write_text('{}')
            manifest=root/'manifest.json'
            for version in ('0.18.0rc1','0.18.0','0.17.0'):
                (root/'VERSION').write_text(version)
                manifest.write_text(json.dumps({'product_version':version,'source_dirty':False,'source_commit':'a'*40}))
                def git(_root,*args):return subprocess.CompletedProcess(args,0,'a'*40 if args[0]=='rev-parse' else '', '')
                with patch.object(release_readiness,'validate_archive',return_value=[]),\
                     patch.object(release_readiness,'validate_team_trial',return_value=([],{})),\
                     patch('cirrodata_skills.release_binding.validate_binding',return_value=[]),\
                     patch.object(release_readiness,'git_result',side_effect=git):
                    r=release_readiness.evaluate(root=root,wheel=root/'x.whl',manifest_path=manifest,
                        archive_path=root/'x.tar',checksums=root/'checksums',team_trial_plan=plan)
                self.assertEqual('ready_for_human_release' if version=='0.17.0' else 'blocked',r['status'])
                self.assertFalse(r['automatic_release_authorized'])

    def formal_fixture(self, root):
        plan, proof, quality = self.fixture(root)
        (root/'VERSION').write_text('0.18.0')
        policy_name = 'coverage-policy-0.18.0-v1.json'
        policy = root / policy_name
        policy.write_bytes((ROOT/'evaluation/global-investigation-v1'/policy_name).read_bytes())
        proof['coverage_policy'] = {'path':policy_name, 'sha256':POLICY_SHA256}
        proof['coverage_replay'] = {'packet_root':'.', 'repositories':{'c'*40:'synthetic-checkout'},
                                    'historical_proof':self.write('hist.json',{'fixture':True})}
        proof['input_locks'] += [self.write(f'lock-{i}.json',{'cases':[],'fixture':i}) for i in (1,2)]
        quality['historical_proof_sha256'] = proof['coverage_replay']['historical_proof']['sha256']
        quality['product_version'] = '0.18.0'
        quality['coverage_policy_sha256'] = POLICY_SHA256
        quality['original_input_lock_sha256'] = proof['input_locks'][0]['sha256']
        quality['domain_counts']['storage/recovery'] = 1
        quality['domain_counts']['auth/transaction'] = 3
        quality['limited_sample_domains'] = ['storage/recovery']
        self.reseal(plan, proof, quality)
        return plan, proof, quality

    def test_formal_release_replays_frozen_evidence_and_publishes_limited_domains(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            plan, proof, quality = self.formal_fixture(root)
            locks = {'locks':{ref['sha256'] for ref in proof['input_locks']},
                     'baseline_sha256':proof['baseline_manifest']['sha256']}
            with patch('evaluation.investigation_frozen_cohort.read_frozen_cohort',return_value=locks), \
                 patch('evaluation.investigation_quality.evaluate',return_value=deepcopy(quality)) as replay:
                result = validate_quality(root,plan)
                self.assertEqual('passed',result['status'],result)
                self.assertEqual(['storage/recovery'],result['limited_sample_domains'])
                self.assertEqual('0.18.0',replay.call_args.kwargs['product_version'])
                self.assertEqual(proof['coverage_policy'],replay.call_args.kwargs['coverage_policy_ref'])
                self.assertEqual(proof['input_locks'][0],replay.call_args.args[-1])

            fabricated = deepcopy(quality)
            fabricated['domain_case_ids'] = {'storage/recovery':['invented']}
            self.reseal(plan,proof,fabricated)
            with patch('evaluation.investigation_frozen_cohort.read_frozen_cohort',return_value=locks), \
                 patch('evaluation.investigation_quality.evaluate',return_value=quality):
                result = validate_quality(root,plan)
                self.assertEqual('blocked',result['status'])
                self.assertIn('differs from replay',result['errors'][0])

    def test_formal_quality_replay_from_synthetic_raw_arms_and_independent_receipts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repository = root/'source-checkout'
            repository.mkdir()
            def git(*args):
                return subprocess.check_output(['git','-C',str(repository),*args],text=True).strip()
            git('init','-q')
            (repository/'impl.cpp').write_text('int example;\n')
            git('add','impl.cpp')
            git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fictional source')
            baseline_commit = git('rev-parse','HEAD')
            blob = git('rev-parse','HEAD:impl.cpp')
            plan, proof, _ = self.formal_fixture(root)
            binding = proof['candidate_binding']
            control = '2'*40
            ids = [f'synthetic-{i}' for i in range(20)]
            ids[15] = 'community-66024-v1'
            auth_case = ids[15]
            supported = set(ids[:12]) | {auth_case}
            authors = 'fictional-independent-reviewer'
            realities, subjects, locks = {}, [], []
            labels, coverage, records = [], [], []
            arms = {'baseline':{},'candidate':{}}
            def approved(payload):
                return {**payload,'human_approval':{'reviewer':authors,'independence_attested':True,
                    'source':'explicit_human_response','approved_payload_sha256':payload_digest(payload)}}

            for cid in ids:
                path = root/f'{cid}.txt'
                path.write_text(json.dumps({'schema_version':'cirrodata.localization-input/v1','case_id':cid,
                    'source_policy':{'historical_patch_available':False,'labels_available':False}}))
                raw = {'path':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
                identity = {'case_id':cid,'baseline_commit':baseline_commit,'input_sha256':raw['sha256']}
                subjects.append({**identity,'provisional_primary_domain':DOMAINS[0]})
                locks.append({'case_id':cid,'baseline_commit':baseline_commit,'sha256':raw['sha256']})
                realities[cid] = raw
                if cid in supported:
                    labels.append(approved({**identity,'responsibility_groups':[{'required_files':['impl.cpp'],
                        'required_companions':[],'read_only_context':[]}],'relevant_context_paths':[],
                        'unrelated_paths':[],'source_blobs':{'impl.cpp':blob}}))
            packet = self.write('review-packet.json',{'cases':subjects[:17]})
            response = self.write('original-response.json',{'fixture':'fictional review'})
            for subject in subjects[:17]:
                cid = subject['case_id']
                decision = {'case_id':cid,'decision':'supports_responsibility_draft' if cid in supported
                            else 'evidence_insufficient','reviewer':authors,
                            'packet_sha256':packet['sha256']}
                ref = self.write(f'judgment-{cid}.json',decision)
                records.append({**decision,'record':ref['path'],'sha256':ref['sha256'],'independent_review':True})
            prior = self.write('prior-summary.json',{'records':records})
            independence = self.write('independent.json',{'prior_summary':prior['path'],'prior_summary_sha256':prior['sha256'],
                'affected_case_ids':ids[:17],'reviewer':authors,'independence_attested':True,'packet_sha256':packet['sha256'],
                'participated_in_localization':False,'participated_in_rule_changes':False,
                'prediction_rankings_viewed_before_conclusion':False})
            summary = self.write('summary.json',{'record_type':'responsibility_review_submission_effective_summary',
                'approval_authorizes_editing':False,'approval_authorizes_release':False,'packet_sha256':packet['sha256'],
                'source_submission':response['path'],'source_submission_sha256':response['sha256'],
                'supersedes_summary':prior['path'],'supersedes_summary_sha256':prior['sha256'],
                'independence_attestations':[independence],'records':records})
            for i, subject in enumerate(row for row in subjects if row['case_id'] in supported):
                domain = DOMAINS[i] if i < len(DOMAINS) else DOMAINS[0]
                coverage.append(approved({k:subject[k] for k in ('case_id','baseline_commit','input_sha256')} |
                    {'summary_sha256':summary['sha256'],'domain':domain,'problem_family':f'family-{i}',
                     'without_dedicated_path_rule':i<3,'cross_layer':i==1,'assistance':'autonomous',
                     'basis':'Fictional attested domain assignment'}))
            structured = self.write('structured.json',{'format':'investigation-structured-labels/v1',
                'summary_sha256':summary['sha256'],'cases':labels})
            approved_coverage = self.write('coverage.json',{'format':'investigation-quality-coverage/v1',
                'summary_sha256':summary['sha256'],'cases':coverage})
            lock = self.write('input-lock.json',{'control_commit':control,'cases':locks[:15]})
            other_locks = [self.write(f'fixture-lock-{i}.json',{'cases':rows})
                           for i,rows in enumerate((locks[15:17],locks[17:]))]
            extension_inventory = self.write('registered-extensions.json',{'format':'investigation-extension-inventory/v1',
                'classification':'historical_development_not_held_out','cases':[
                    {'case_id':cid,'baseline_commit':baseline_commit,'input':realities[cid]} for cid in ids[17:]]})
            registrations = {'classification':'historical_development_not_held_out','reference':extension_inventory}
            sources = {baseline_commit:repository}
            batch_data = make_batch(BoundReader(root),[],[],sources)
            batch = self.write('review-batch.json',batch_data)
            batch_receipt = self.write('review-receipt.json',{'format':'review-delta-receipt/v1',
                'batch_sha256':batch_data['batch_sha256'],'reviewer':authors,'source':'explicit_human_response',
                'independence':dict.fromkeys(FLAGS,False),'decisions':{}})
            historical_rows = [{'case_id':cid,'candidate':{} if cid in supported and cid != auth_case else None} for cid in ids]
            historical = self.write('historical-quality.json',{'cases':historical_rows,'attempt_denominator':20,
                'unscored_supported_cases':['community-66024-v1'],'independent_supports':13,'extension_inventory':registrations})
            thresholds_data = json.loads((root / 'thresholds.json').read_bytes())
            thresholds_data.update(baseline_input_lock_sha256=lock['sha256'], baseline_control_commit=control)
            thresholds = self.write('thresholds.json',thresholds_data)

            for arm, rows in arms.items():
                commit = control if arm=='baseline' else binding['candidate_commit']
                arm_summary = self.write(f'{arm}-summary.json',{'control_commit':commit,
                    'cases':[{'case_id':cid} for cid in ids]})
                bound_files = [arm_summary]
                for cid in ids:
                    raw = realities[cid]
                    configuration = {'run_id':cid,'workspace':'fixture','run_dir':'fixture','input_root':'fixture',
                        'query':cid,'repository':{'head_sha':baseline_commit,'base_sha':baseline_commit},
                        'evidence':[{'sha256':raw['sha256'],'size':(root/raw['path']).stat().st_size}],
                        'allowed_read_roots':[],'source_policy':dict.fromkeys(('filesystem_discovery_allowed',
                            'prior_run_used','prior_candidate_used','historical_fix_used'),False)}
                    contract = self.write(f'{cid}-bound.json',{'schema_version':'cirrodata.repair-cycle-input/v1',
                        'status':'ready',**configuration,'binding_sha256':sha256_object(configuration)})
                    unavailable = arm == 'baseline' and cid == auth_case
                    report = self.write(f'{arm}-{cid}-report.json',{'schema_version':'cirrodata.localization-investigation/v2',
                        'mode':'investigation_only','run_id':cid,'baseline_commit':baseline_commit,'input_sha256':'f'*64 if unavailable else contract['sha256'],
                        'automatic_mutation_authorized':False,'allowed_files':[],'allowed_test_files':[],'required_tests':[],
                        'budget':{'max_files':11,'max_terms':12,'max_inspected_files':64,'max_blob_bytes':65536,
                                  'max_source_bytes':262144,'inspected_bytes':16,'total_search_probes':1},
                        'files':[] if arm=='baseline' else [{'path':'impl.cpp','blob_id':blob,'kind':'source','editable':False}]})
                    bound_files.extend([contract,report])
                    rows[cid] = {'control_commit':commit,'input':raw,'contract':None if unavailable else contract,
                                 'report':report,'result':None,'outcome':'unavailable' if unavailable else 'report_produced'}
                    if unavailable:
                        historical_report_sha = report['sha256']
                inventory = self.write(f'{arm}-inventory.json',{'files':bound_files})
                for row in rows.values():
                    row['provenance'] = {'summary':arm_summary,'inventory':inventory}
            manifests = {name:self.write(name+'.json',{'format':'investigation-evaluation-arm/v2','arm':name,'cases':cases})
                         for name,cases in arms.items()}
            historical_proof = self.write('historical-proof.json',{'format':'cirrodata.release-investigation-quality/v1',
                'quality_report':historical,'baseline_manifest':manifests['baseline'],'input_locks':[lock,*other_locks],'review_summary':summary,
                'labels':[structured,approved_coverage,batch,batch_receipt]})
            proof.update(candidate_manifest=manifests['candidate'],baseline_manifest=manifests['baseline'],review_summary=summary,
                         thresholds=thresholds,input_locks=[lock,*other_locks],labels=[structured])
            proof['coverage_replay'].update(repositories={baseline_commit:repository.name},historical_proof=historical_proof,
                structured_labels=structured,coverage=approved_coverage,review_batch=batch,review_receipt=batch_receipt,
                extension_inventory=extension_inventory)

            # Substitute the historical digests for only this synthetic bundle. The policy, separated scoring,
            # review parsing, arms, baseline gap, cohort enforcement and release replay use actual code.
            with patch('evaluation.investigation_quality.FROZEN_THRESHOLDS_V1',thresholds['sha256']), \
                 patch('cirrodata_skills.release_investigation_quality.THRESHOLDS_SHA',thresholds['sha256']), \
                 patch('evaluation.investigation_frozen_cohort.HISTORICAL_PROOF_SHA256',historical_proof['sha256']), \
                 patch('evaluation.investigation_frozen_cohort.AUTHORIZATION_REPORT_SHA256',historical_report_sha), \
                 patch('evaluation.investigation_frozen_cohort.AUTHORIZATION_CONTRACT_SHA256','f'*64):
                def replay(**changes):
                    kwargs = dict(structured_path=root/structured['path'],structured_sha=structured['sha256'],
                                  coverage_ref=approved_coverage,repositories={baseline_commit:repository},
                                  scoring_protocol_ref=proof['scoring_protocol'],product_version='0.18.0',
                                  coverage_policy_ref=proof['coverage_policy'],historical_proof_ref=historical_proof,
                                  review_batch_ref=batch,review_receipt_ref=batch_receipt,extension_inventory_ref=extension_inventory)
                    return evaluate(root,root,root/summary['path'],summary['sha256'],
                        changes.pop('baseline_ref',manifests['baseline']),manifests['candidate'],thresholds,lock,**{**kwargs,**changes})
                quality = replay()
                self.assertEqual('blocked',quality['status'])
                self.assertEqual([auth_case],quality['unscored_supported_cases'])
                self.assertTrue(quality['checks']['six_domain_coverage'])
                self.assertTrue(quality['checks']['reviewed_real_cases'])
                self.assertEqual(20,quality['attempt_denominator'])
                self.assertEqual(list(DOMAINS[1:]), quality['limited_sample_domains'])
                with self.assertRaisesRegex(ValueError,'frozen extension_inventory'):
                    replay(extension_inventory_ref=None)
                with self.assertRaisesRegex(ValueError,'frozen review_receipt'):
                    replay(review_receipt_ref=None)
                changed_base = deepcopy(arms['baseline'])
                changed_base[auth_case]['contract'] = arms['candidate'][auth_case]['contract']
                changed_base[auth_case]['report'] = arms['candidate'][auth_case]['report']
                changed_base[auth_case]['outcome'] = 'report_produced'
                counterfeit = self.write('retrospective-baseline.json',{'format':'investigation-evaluation-arm/v2',
                                                                        'arm':'baseline','cases':changed_base})
                with self.assertRaisesRegex(ValueError,'frozen historical baseline'):
                    replay(baseline_ref=counterfeit)

                # Claim a pass to drive readiness through replay even though #66024 is still incomplete.
                quality = {**quality,'status':'passed','checks':dict.fromkeys(CHECKS,True)}
                self.reseal(plan,proof,quality)
                result = validate_quality(root,plan)
                self.assertEqual('blocked',result['status'])
                self.assertIn('differs from replay',result['errors'][0])

                wrong_history = self.write('copied-history.json',{'wrong':'snapshot'})
                proof['coverage_replay']['historical_proof'] = wrong_history
                self.reseal(plan,proof,quality)
                self.assertIn('RC1 proof',validate_quality(root,plan)['errors'][0])
                proof['coverage_replay']['historical_proof'] = historical_proof
                new_receipt = json.loads((root/batch_receipt['path']).read_bytes())
                proof['coverage_replay']['review_receipt'] = self.write('substituted-review-receipt.json',
                    {**new_receipt,'reviewer':'another fictional reviewer'})
                self.reseal(plan,proof,quality)
                self.assertIn('frozen review_receipt',validate_quality(root,plan)['errors'][0])
                proof['coverage_replay']['review_receipt'] = batch_receipt
                proof['baseline_manifest'] = counterfeit
                self.reseal(plan,proof,{**quality, 'baseline_manifest_sha256':counterfeit['sha256']})
                self.assertIn('frozen historical baseline', validate_quality(root,plan)['errors'][0])
                proof['baseline_manifest'] = manifests['baseline']

                for retained in (set(ids[:17]), set(ids)-{auth_case}):
                    trimmed_quality = {**quality, 'attempt_denominator':len(retained)}
                    for name, manifest in manifests.items():
                        data = json.loads((root/manifest['path']).read_bytes())
                        data['cases'] = {cid:row for cid,row in data['cases'].items() if cid in retained}
                        trimmed = self.write(f'{name}-trimmed.json',data)
                        proof[name+'_manifest'] = trimmed
                        trimmed_quality[name+'_manifest_sha256'] = trimmed['sha256']
                    proof['input_locks'] = [self.write(f'trimmed-lock-{i}.json',{'cases':[
                        row for row in json.loads((root/ref['path']).read_bytes())['cases'] if row['case_id'] in retained]})
                        for i,ref in enumerate((lock,*other_locks))]
                    self.reseal(plan,proof,trimmed_quality)
                    self.assertIn('three frozen locks',validate_quality(root,plan)['errors'][0])

    def test_formal_release_rejects_legacy_mixing_shortfalls_and_unconsumed_cases(self):
        failures = ('missing_policy','rc1','wrong_hash','report_policy','mixed_candidate',
                    'zero_domain','eleven','duplicate_locks','rule_outside','supported_missing')
        for failure in failures:
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                plan, proof, quality = self.formal_fixture(root)
                if failure=='missing_policy':
                    proof.pop('coverage_policy')
                elif failure=='rc1':
                    (root/'VERSION').write_text('0.18.0rc1')
                elif failure=='wrong_hash':
                    proof['coverage_policy'] = self.write('counterfeit-policy.json',{'product_version':'0.18.0'})
                elif failure=='report_policy':
                    quality['coverage_policy_sha256'] = '0'*64
                elif failure=='mixed_candidate':
                    arm = json.loads((root/'candidate.json').read_bytes())
                    arm['cases']['synthetic-0']['control_commit'] = '0'*40
                    proof['candidate_manifest'] = self.write('candidate.json',arm)
                    quality['candidate_manifest_sha256'] = proof['candidate_manifest']['sha256']
                elif failure=='zero_domain':
                    quality['domain_counts'].update({'storage/recovery':0,'auth/transaction':4})
                elif failure=='eleven':
                    quality['domain_counts']['auth/transaction'] = 2
                    quality['scored_autonomous_cases'] = 11
                elif failure=='duplicate_locks':
                    proof['input_locks'].append(proof['input_locks'][0])
                elif failure=='rule_outside':
                    quality['checks']['reviewed_useful_uncovered_families'] = False
                else:
                    quality['checks']['all_supported_cases_consumed'] = False
                self.reseal(plan,proof,quality)
                with patch('evaluation.investigation_quality.evaluate') as replay:
                    self.assertEqual('blocked',validate_quality(root,plan)['status'])
                    replay.assert_not_called()

    def test_unknown_domains_and_invalid_prediction_budget_cannot_pass_even_if_rehashed(self):
        for failure in ('domains','negative_domain','terms','negative_bytes','negative_probes','boolean_limit'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as d:
                root=Path(d);plan,proof,q=self.fixture(root)
                if failure=='domains':q['domain_counts']={f'invented-{i}':2 for i in range(6)}
                elif failure=='negative_domain':q['domain_counts']['auth/transaction']=-1
                else:
                    arm=json.loads((root/'candidate.json').read_text());row=arm['cases']['synthetic-0']
                    ref=row['report'];report=json.loads((root/ref['path']).read_text())
                    key,value={'terms':('max_terms',13),'negative_bytes':('inspected_bytes',-1),
                        'negative_probes':('total_search_probes',-1),'boolean_limit':('max_files',True)}[failure]
                    report['budget'][key]=value;row['report']=self.write(ref['path'],report)
                    proof['candidate_manifest']=self.write('candidate.json',arm)
                    q['candidate_manifest_sha256']=proof['candidate_manifest']['sha256']
                self.reseal(plan,proof,q)
                self.assertEqual('blocked',validate_quality(root,plan)['status'])
