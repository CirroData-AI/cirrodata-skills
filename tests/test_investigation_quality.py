import copy
import hashlib
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
import unittest

from cirrodata_skills.investigation_domain_coverage import DOMAINS, POLICY_SHA256
from cirrodata_skills.repair_cycle_bootstrap import sha256_object
from evaluation.investigation_arms import BoundReader, compare_arms
from evaluation.investigation_quality import aggregate, classify_context, score_arm, validate_coverage, metric_checks, evaluate, stratified_metrics, source_scoring_protocol_gaps
from evaluation.paired_review import prepare_paired_review
from evaluation.review_consumption import payload_digest


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class InvestigationQualityTest(unittest.TestCase):
    def label(self):
        return {'responsibility_groups':[{'required_files':['impl/owner.cpp'],
                 'required_companions':['impl/guard.cpp'],'read_only_context':['api/entry.h']}],
                'relevant_context_paths':['api/entry.h'],'unrelated_paths':['noise/unrelated.cpp'],
                'source_blobs':{p:'b'*40 for p in
                    ('impl/owner.cpp','impl/guard.cpp','api/entry.h','noise/unrelated.cpp')}}

    def arm(self, *paths):
        return {'context':[{'path':p,'blob_id':'b'*40,'kind':'source'} for p in paths]}

    def test_complete_responsibility_requires_companion_not_any_citation(self):
        label=self.label()
        self.assertFalse(score_arm(label,self.arm('impl/owner.cpp'),5)['complete_responsibility_hit'])
        actual=score_arm(label,self.arm('impl/owner.cpp','impl/guard.cpp','noise/unrelated.cpp'),5)
        self.assertTrue(actual['complete_responsibility_hit'])
        self.assertEqual(1,actual['unrelated_files'])
        self.assertEqual(3,actual['context_files'])

    def test_alternatives_do_not_mix_partial_files_into_a_hit(self):
        label=self.label()
        label['responsibility_groups'].append({'required_files':['other/owner.cpp'],
            'required_companions':['other/guard.cpp'],'read_only_context':[]})
        self.assertFalse(score_arm(label,self.arm('impl/owner.cpp','other/guard.cpp'),5)['complete_responsibility_hit'])
        self.assertTrue(score_arm(label,self.arm('other/owner.cpp','other/guard.cpp'),5)['complete_responsibility_hit'])

    def test_top_five_uses_frozen_ranking_not_sorted_paths_or_test_directories(self):
        arm=self.arm(*[f'zz{i}/file.cpp' for i in range(5)],'impl/owner.cpp','impl/guard.cpp')
        self.assertFalse(score_arm(self.label(),arm,5)['complete_responsibility_hit'])
        arm['context'].insert(0,{'path':'tests/check.cpp','blob_id':'b'*40,'kind':'test'})
        self.assertEqual(5,len(score_arm(self.label(),arm,5)['ranked_groups']))
        self.assertNotIn('tests',score_arm(self.label(),arm,5)['ranked_groups'])

    def test_necessary_test_roles_block_instead_of_being_dropped_or_scored_as_source_misses(self):
        label = self.label()
        path = 'regression-test/suites/math/check.groovy'
        label['responsibility_groups'][0]['required_companions'].append(path)
        arm = self.arm('impl/owner.cpp', 'impl/guard.cpp')
        arm['context'].append({'path': path, 'blob_id': 'b'*40, 'kind': 'test'})
        self.assertEqual(['necessary_non_source_role_requires_scoring_protocol_review:' + path],
                         source_scoring_protocol_gaps(label, arm))
        with self.assertRaisesRegex(ValueError, 'explicit scoring protocol'):
            score_arm(label, arm, 5)
        self.assertIn(path, label['responsibility_groups'][0]['required_companions'])
        # Missing it in BOTH arms still does not make the V1 protocol suitable.
        with self.assertRaisesRegex(ValueError, 'non-source'):
            score_arm(label, self.arm('impl/owner.cpp', 'impl/guard.cpp'), 5)

    def test_read_only_test_does_not_change_source_top5_or_infer_test_coverage(self):
        label = self.label()
        path = 'regression-test/suites/math/check.groovy'
        label['responsibility_groups'][0]['read_only_context'].append(path)
        arm = self.arm('impl/owner.cpp', 'impl/guard.cpp')
        arm['context'].insert(0, {'path': path, 'blob_id': 'b'*40, 'kind': 'test'})
        self.assertEqual([], source_scoring_protocol_gaps(label, arm))
        score = score_arm(label, arm, 5)
        self.assertTrue(score['complete_responsibility_hit'])
        self.assertNotIn('regression-test/suites/math', score['ranked_groups'])
        self.assertNotIn('required_tests', score)

    def test_unclassified_union_or_wrong_blob_cannot_be_silently_related(self):
        pair={'baseline':self.arm('api/entry.h'),'candidate':self.arm('new/unknown.cpp')}
        self.assertEqual({'new/unknown.cpp'},classify_context(self.label(),pair))
        pair['candidate']=self.arm('impl/owner.cpp')
        pair['candidate']['context'][0]['blob_id']='c'*40
        with self.assertRaisesRegex(ValueError,'exact source blob'):
            classify_context(self.label(),pair)

    def test_empty_predictions_are_recall_misses_and_denominators_are_explicit(self):
        empty=score_arm(self.label(),self.arm(),5)
        hit=score_arm(self.label(),self.arm('impl/owner.cpp','impl/guard.cpp','noise/unrelated.cpp'),5)
        result=aggregate([{'baseline':empty,'candidate':hit},{'baseline':empty,'candidate':empty}])
        self.assertEqual(0.5,result['candidate']['responsibility_group_recall'])
        self.assertEqual(2,result['candidate']['case_denominator'])
        self.assertAlmostEqual(1/3,result['candidate']['unrelated_context_fraction'])
        self.assertEqual(0.0,result['baseline']['responsibility_group_recall'])
        self.assertIsNone(aggregate([]))

    def coverage(self):
        row={'case_id':'case','baseline_commit':'b'*40,'input_sha256':'c'*64,'summary_sha256':'a'*64,
             'domain':'LOAD/protocol','problem_family':'channel-read-ownership',
             'without_dedicated_path_rule':True,'cross_layer':True,'assistance':'autonomous',
             'basis':'Synthetic fixture only: reviewer inspected the frozen rule inventory.'}
        row['human_approval']={'reviewer':'independent','independence_attested':True,
            'source':'explicit_human_response','approved_payload_sha256':payload_digest(row)}
        return {'format':'investigation-quality-coverage/v1','summary_sha256':'a'*64,'cases':[row]}

    def test_frozen_metric_boundary_passes_at_point_eight_and_rejects_each_regression(self):
        root=Path(__file__).resolve().parents[1]
        gates=json.loads((root/'evaluation/global-investigation-v1/thresholds-v1.json').read_bytes())['gates']
        good={'candidate':{'responsibility_group_recall':0.8},'recall_delta':0.0,'unrelated_context_delta':0.0}
        self.assertTrue(all(metric_checks(good,gates).values()))
        for mutation in ('low_recall','recall_regression','context_regression'):
            data=copy.deepcopy(good)
            if mutation=='low_recall':data['candidate']['responsibility_group_recall']=0.799
            elif mutation=='recall_regression':data['recall_delta']=-0.01
            else:data['unrelated_context_delta']=0.01
            self.assertFalse(all(metric_checks(data,gates).values()))
        self.assertFalse(any(metric_checks(None,gates).values()))

    def test_extensions_and_assisted_rows_cannot_improve_the_original_autonomous_score(self):
        empty=score_arm(self.label(),self.arm(),5)
        hit=score_arm(self.label(),self.arm('impl/owner.cpp','impl/guard.cpp'),5)
        rows=[{'cohort':'original','assistance':'autonomous','baseline':empty,'candidate':empty},
              {'cohort':'extension','assistance':'autonomous','baseline':empty,'candidate':hit},
              {'cohort':'original','assistance':'assisted','baseline':empty,'candidate':hit}]
        result=stratified_metrics(rows,[],{'original'})
        self.assertEqual(0.0,result[('original','autonomous')]['candidate']['responsibility_group_recall'])
        self.assertEqual(1.0,result[('extension','autonomous')]['candidate']['responsibility_group_recall'])
        self.assertEqual(1.0,result[('original','assisted')]['candidate']['responsibility_group_recall'])
        missing=stratified_metrics(rows,['extension-pending'],{'original'})
        self.assertIsNone(missing[('extension','autonomous')])
        self.assertIsNotNone(missing[('original','autonomous')])

    def test_coverage_needs_exact_independent_payload_not_provisional_domain(self):
        reviews={'case':{'independent_review':True,'decision':'supports_responsibility_draft',
                        'reviewer':'independent','baseline_commit':'b'*40,'input_sha256':'c'*64}}
        data=self.coverage()
        self.assertEqual('LOAD/protocol',validate_coverage(data,'a'*64,reviews)['case']['domain'])
        for mutation in ('participant','edited','duplicate','summary','input','baseline'):
            with self.subTest(mutation=mutation):
                changed=copy.deepcopy(data); reviewed=copy.deepcopy(reviews)
                if mutation=='participant':reviewed['case']['independent_review']=False
                elif mutation=='edited':changed['cases'][0]['domain']='catalog/schema-change'
                elif mutation=='duplicate':changed['cases'].append(copy.deepcopy(changed['cases'][0]))
                elif mutation=='summary':changed['summary_sha256']='b'*64
                else:changed['cases'][0]['input_sha256' if mutation=='input' else 'baseline_commit']='0'*64
                with self.assertRaises(ValueError):validate_coverage(changed,'a'*64,reviewed)

    def fixtures(self, root):
        def write(name,value):
            path=root/name
            path.write_text(json.dumps(value))
            return {'path':name,'sha256':sha(path)}
        raw=root/'issue.txt';raw.write_text('Synthetic input only')
        input_ref={'path':raw.name,'sha256':sha(raw)}
        cases={'case':{'baseline_commit':'a'*40,'input_sha256':sha(raw)}}
        contract={'schema_version':'cirrodata.repair-cycle-input/v1','status':'ready',
            'run_id':'run','workspace':'/not/followed','run_dir':'/not/followed/run','input_root':'/not/followed/input',
            'query':'wrong value','repository':{'base_sha':'a'*40,'head_sha':'a'*40},
            'evidence':[{'sha256':sha(raw),'size':raw.stat().st_size}], 'allowed_read_roots':[],
            'source_policy':{'filesystem_discovery_allowed':False,'prior_run_used':False,
                            'prior_candidate_used':False,'historical_fix_used':False}}
        contract['binding_sha256']=sha256_object({k:v for k,v in contract.items() if k not in ('schema_version','status')})
        # Compute before adding binding itself, as the producer does.
        contract_ref=write('contract.json',contract)
        report={'schema_version':'cirrodata.localization-investigation/v2','mode':'investigation_only',
            'run_id':'run','baseline_commit':'a'*40,'input_sha256':contract_ref['sha256'],
            'allowed_files':[],'allowed_test_files':[],'required_tests':[],'automatic_mutation_authorized':False,
            'files':self.arm('impl/owner.cpp')['context'],'budget':dict.fromkeys(
                ('max_files','max_terms','max_inspected_files','max_blob_bytes','max_source_bytes'),8)}
        report['files'][0]['editable']=False
        report_ref=write('report.json',report)
        provenance=write('summary.json',{'control_commit':'c'*40,'cases':[{'case_id':'case'}]})
        inventory=write('inventory.json',{'files':[{'path':r['path'],'sha256':r['sha256']}
            for r in (contract_ref,report_ref,provenance)]})
        attempt={'control_commit':'c'*40,'input':input_ref,'contract':contract_ref,'report':report_ref,
                 'result':None,'outcome':'report_produced','provenance':{'summary':provenance,'inventory':inventory}}
        refs=[]
        for arm in ('baseline','candidate'):
            refs.append(write(arm+'.json',{'format':'investigation-evaluation-arm/v1','arm':arm,'cases':{'case':attempt}}))
        return cases,refs,write

    def test_formal_coverage_counts_only_admitted_autonomous_cases(self):
        source = Path(__file__).resolve().parents[1] / 'evaluation/global-investigation-v1'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def write(name, value):
                path = root / name
                path.write_text(json.dumps(value))
                return {'path': name, 'sha256': sha(path)}
            def copy_frozen(name):
                path = root / name
                path.write_bytes((source / name).read_bytes())
                return {'path': name, 'sha256': sha(path)}
            thresholds = copy_frozen('thresholds-v1.json')
            lock = copy_frozen('input-lock.json')
            protocol = copy_frozen('scoring-protocol-v2.json')
            policy = copy_frozen('coverage-policy-0.18.0-v1.json')
            self.assertEqual(POLICY_SHA256, policy['sha256'])
            config = json.loads((root / 'input-lock.json').read_bytes())
            summary = 'a' * 64
            ids = [row['case_id'] for row in config['cases']]
            historical = write('synthetic-historical-proof.json',{'fixture': True})
            empty_chain = {'review_refs':{}, 'summary_sha256':summary, 'baseline_sha256':'left'}
            case_count = 12
            one_each = [*DOMAINS, *([DOMAINS[0]] * 6)]

            def run(count=case_count, domains=one_each, *, mode='formal', participant=False, assisted=False,
                    gaps=False, duplicate_id=False, duplicate_input=False, useful=3, invalid_approval=False,
                    mixed_candidate=False, protocol_drift=False, frozen_drop=False, review_snapshot_drift=False,
                    baseline_drift=False):
                admission = []
                pairs = {}
                coverage = []
                for index, frozen in enumerate(config['cases']):
                    cid = frozen['case_id']
                    independent = index < count and not (participant and index == 0)
                    input_hash = (config['cases'][0]['sha256'] if duplicate_input and index == 1 else frozen['sha256'])
                    admission.append({'case_id':cid, 'reviewer':'synthetic independent reviewer',
                        'independent_review':independent, 'decision':'supports_responsibility_draft' if independent
                        else 'evidence_insufficient', 'baseline_commit':frozen['baseline_commit'], 'input_sha256':input_hash,
                        'structured_label':self.label() if independent else None, 'consumption_status':'not_admitted'})
                    if index < count:
                        entry = {'case_id':cid, 'baseline_commit':frozen['baseline_commit'], 'input_sha256':input_hash,
                            'summary_sha256':summary, 'domain':domains[index], 'problem_family':f'family-{index}',
                            'without_dedicated_path_rule':index < 3, 'cross_layer':index == 1,
                            'assistance':'assisted' if assisted and index == 0 else 'autonomous',
                            'basis':'Synthetic domain qualification receipt.'}
                        entry['human_approval'] = {'reviewer':admission[-1]['reviewer'], 'source':'explicit_human_response',
                            'independence_attested':True, 'approved_payload_sha256':payload_digest(entry)}
                        if invalid_approval and index == 0:
                            entry['domain'] = DOMAINS[1]
                        coverage.append(entry)
                    candidate_paths = ('impl/owner.cpp', 'impl/guard.cpp') if index >= 3 or index < useful else ()
                    pairs[cid] = {'baseline':{**self.arm(), 'outcome':'report_produced',
                                              'control_commit':config['control_commit']},
                        'candidate':{**self.arm(*candidate_paths), 'outcome':'report_produced',
                                     'control_commit':('b' if mixed_candidate and index == 1 else 'a')*40},
                        'comparison_gaps':['archived_original_missing'] if gaps and index == 0 else [],
                        'unclassified_context':[]}
                if duplicate_id:
                    admission.append(admission[0])
                # Independent-consumer and paired-input boundaries are stubbed. The actual evaluator applies the policy,
                # hash-bound coverage approval, scoring and prerequisite gates.
                data = {'cases':admission, 'independent_responses':count, 'independent_supports':count,
                        'structured_labels_verified':count}
                ref = write('coverage.json', {'format':'investigation-quality-coverage/v1',
                    'summary_sha256':summary, 'cases':coverage})
                frozen = {**empty_chain, 'review_refs':{'coverage':ref['sha256']},
                          'cases':{row['case_id']:(row['baseline_commit'],row['input_sha256']) for row in admission},
                          'independently_supported':{row['case_id'] for row in admission if row['independent_review']}}
                if frozen_drop:
                    data = {**data,'cases':admission[:-1]}
                if review_snapshot_drift:
                    frozen['summary_sha256'] = 'b'*64
                args = dict(product_version='0.18.0',coverage_policy_ref=policy,
                            historical_proof_ref=historical) if mode=='formal' else {}
                with patch('evaluation.investigation_quality.consume_reviews',return_value=data), \
                     patch('evaluation.investigation_quality.compare_arms',return_value=pairs), \
                     patch('evaluation.investigation_frozen_cohort.read_frozen_cohort',return_value=frozen):
                    versioned_protocol = protocol
                    if protocol_drift:
                        versioned_protocol = write('reformatted-protocol.json',json.loads((root/'scoring-protocol-v2.json').read_bytes()))
                    return evaluate(root,root,None,summary,{'sha256':'new-left' if baseline_drift else 'left'},
                                    {'sha256':'right'}, thresholds,lock,
                                    coverage_ref=ref,scoring_protocol_ref=versioned_protocol,**args)

            result = run()
            self.assertEqual('passed', result['status'])
            self.assertEqual(result['limited_sample_domains'], list(DOMAINS[1:]))
            self.assertEqual(result['domain_case_ids'][DOMAINS[1]], [ids[1]])
            self.assertEqual(result['scored_autonomous_cases'], 12)
            self.assertFalse(run(mode='legacy')['checks']['six_domain_coverage'])
            self.assertFalse(run(count=11)['checks']['reviewed_real_cases'])
            self.assertFalse(run(domains=[DOMAINS[0],DOMAINS[0],*one_each[2:]])['checks']['six_domain_coverage'])
            self.assertFalse(run(assisted=True)['checks']['reviewed_real_cases'])
            self.assertFalse(run(gaps=True)['checks']['all_supported_cases_consumed'])
            self.assertFalse(run(useful=2)['checks']['reviewed_useful_uncovered_families'])
            for invalid in ({'participant':True},{'invalid_approval':True},{'duplicate_id':True},{'duplicate_input':True},
                            {'mixed_candidate':True},{'protocol_drift':True},{'frozen_drop':True},{'review_snapshot_drift':True},
                            {'baseline_drift':True}):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    run(**invalid)

    def test_formal_reader_rejects_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'duplicate.json'
            path.write_text('{"cases":{"same":{},"same":{}}}')
            with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
                BoundReader(root,strict_json=True).read({'path':path.name,'sha256':sha(path)})

    def test_complete_bound_pair_preserves_rank_and_rejects_incomplete_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);cases,refs,write=self.fixtures(root)
            actual=compare_arms(BoundReader(root),*refs,cases)
            self.assertEqual([],actual['case']['comparison_gaps'])
            self.assertEqual('unreviewed',actual['case']['unclassified_context'][0]['classification'])
            bad=json.loads((root/'candidate.json').read_bytes());bad['cases']={}
            refs[1]=write('candidate.json',bad)
            with self.assertRaisesRegex(ValueError,'complete arm'):compare_arms(BoundReader(root),*refs,cases)

    def test_same_input_budget_drift_blocks_without_rewriting_either_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);cases,refs,write=self.fixtures(root)
            data=json.loads((root/'report.json').read_bytes());data['budget']['max_files']=100
            new_report=write('other.json',data)
            manifest=json.loads((root/'candidate.json').read_bytes());manifest['cases']['case']['report']=new_report
            inventory=json.loads((root/'inventory.json').read_bytes())
            inventory['files'].append(new_report)
            manifest['cases']['case']['provenance']['inventory']=write('other-inventory.json',inventory)
            refs[1]=write('candidate.json',manifest)
            pair=compare_arms(BoundReader(root),*refs,cases)
            self.assertIn('initial_budget_mismatch',pair['case']['comparison_gaps'])
            self.assertEqual(8,pair['case']['baseline']['budget']['max_files'])

    def test_rehashed_report_cannot_change_permissions_input_or_exact_baseline(self):
        for mutation in ('permission','input','baseline','blob','path'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);cases,refs,write=self.fixtures(root)
                report=json.loads((root/'report.json').read_bytes())
                if mutation=='permission':report['allowed_files']=['impl/owner.cpp']
                elif mutation=='input':report['input_sha256']='0'*64
                elif mutation=='baseline':report['baseline_commit']='0'*40
                elif mutation=='blob':report['files'][0]['blob_id']='missing'
                else:report['files'][0]['path']='../outside.cpp'
                new=write('changed.json',report)
                manifest=json.loads((root/'candidate.json').read_bytes());manifest['cases']['case']['report']=new
                refs[1]=write('candidate.json',manifest)
                with self.assertRaises(ValueError):compare_arms(BoundReader(root),*refs,cases)

    def test_raw_material_drift_and_symlinks_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);cases,refs,write=self.fixtures(root)
            (root/'issue.txt').write_text('changed')
            with self.assertRaisesRegex(ValueError,'hash drift'):compare_arms(BoundReader(root),*refs,cases)
            outside=root.parent/(root.name+'-outside')
            outside.write_text('{}')
            try:
                (root/'link.json').symlink_to(outside)
                with self.assertRaises(ValueError):BoundReader(root).read({'path':'link.json','sha256':sha(outside)})
            finally:outside.unlink()

    def test_original_input_blocked_attempt_is_retained_not_removed_or_retried(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);cases,refs,write=self.fixtures(root)
            manifest=json.loads((root/'baseline.json').read_bytes())
            manifest['cases']['case'].update(outcome='blocked',report=None,result=write('failure.json',{
                'case_id':'case','outcome':'blocked','input_sha256':cases['case']['input_sha256'],
                'baseline_commit':'a'*40,'error':'Synthetic original unsupported input'}))
            inventory=json.loads((root/'inventory.json').read_bytes())
            inventory['files'].append(manifest['cases']['case']['result'])
            manifest['cases']['case']['provenance']['inventory']=write('other-inventory.json',inventory)
            refs[0]=write('baseline.json',manifest)
            result=compare_arms(BoundReader(root),*refs,cases)
            self.assertEqual('blocked',result['case']['baseline']['outcome'])
            self.assertEqual([],result['case']['baseline']['context'])
            self.assertEqual([],result['case']['comparison_gaps'])
            manifest['cases']['case']['result']=None
            refs[0]=write('baseline.json',manifest)
            with self.assertRaisesRegex(ValueError,'original bound failure'):
                compare_arms(BoundReader(root),*refs,cases)

    def test_actual_seventeen_attempts_remain_blocked_without_manufactured_labels(self):
        root=Path(__file__).resolve().parents[1]
        packet=root/'evaluation/global-investigation-labels-v4'
        request=packet/'review-requests/2026-11-05-paired-roles-v5'
        def ref(path):return {'path':str(path.relative_to(root)),'sha256':sha(path)}
        summary=packet/'review-submissions/2026-11-05-summary-v6.json'
        args=(root,packet,summary,sha(summary),ref(request/'baseline.json'),ref(request/'candidate.json'))
        result=evaluate(*args,ref(root/'evaluation/global-investigation-v1/thresholds-v1.json'),
                        ref(root/'evaluation/global-investigation-v1/input-lock.json'))
        self.assertEqual(17,result['attempt_denominator'])
        self.assertEqual(11,result['independent_responses'])
        self.assertEqual(0,result['structured_labels_verified'])
        self.assertEqual('blocked',result['status'])
        self.assertIsNone(result['original_metrics'])
        self.assertFalse(result['quality_metrics_calculated'] or result['automatic_mutation_authorized'])
        rows={row['case_id']:row for row in result['cases']}
        self.assertEqual('blocked',rows['issue-51188-mysql-local-infile']['baseline_outcome'])
        self.assertEqual('unavailable',rows['community-66024-v1']['baseline_outcome'])
        self.assertNotIn('query_mismatch',rows['community-66024-v1']['gaps'])
        work=prepare_paired_review(*args)
        self.assertEqual(17,len(work['cases']))
        for row in work['cases']:
            self.assertEqual(sorted(c['path'] for c in row['two_arm_context']),[c['path'] for c in row['two_arm_context']])
            if row['structured_label_template']:
                self.assertIsNone(row['structured_label_template']['human_approval'])
                self.assertIsNone(row['coverage_template']['human_approval'])

    def test_control_claim_and_rehashed_report_must_match_original_inventory(self):
        for mutation in ('control','report'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);cases,refs,write=self.fixtures(root)
                manifest=json.loads((root/'candidate.json').read_bytes())
                if mutation=='control':manifest['cases']['case']['control_commit']='d'*40
                else:
                    report=json.loads((root/'report.json').read_bytes())
                    report['files']=[]
                    manifest['cases']['case']['report']=write('not-in-original-inventory.json',report)
                refs[1]=write('candidate.json',manifest)
                with self.assertRaisesRegex(ValueError,'provenance|original inventory'):
                    compare_arms(BoundReader(root),*refs,cases)

    def test_repeated_reference_cannot_rebind_the_same_path_during_a_read(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); path=root/'data.json';path.write_text('{}')
            reader=BoundReader(root);reader.read({'path':path.name,'sha256':sha(path)})
            path.write_text('{"new": true}')
            with self.assertRaisesRegex(ValueError,'changed between reads'):
                reader.read({'path':path.name,'sha256':sha(path)})

    def test_even_consistent_inventory_cannot_allow_negative_or_boolean_budgets(self):
        for value in (-1,True):
            with self.subTest(value=value),tempfile.TemporaryDirectory() as directory:
                root=Path(directory);cases,refs,write=self.fixtures(root)
                report=json.loads((root/'report.json').read_bytes());report['budget']['max_files']=value
                changed=write('bad-budget.json',report)
                manifest=json.loads((root/'candidate.json').read_bytes());manifest['cases']['case']['report']=changed
                inventory=json.loads((root/'inventory.json').read_bytes());inventory['files'].append(changed)
                manifest['cases']['case']['provenance']['inventory']=write('other-inventory.json',inventory)
                refs[1]=write('candidate.json',manifest)
                with self.assertRaisesRegex(ValueError,'positive bounded'):
                    compare_arms(BoundReader(root),*refs,cases)
