import copy
import unittest

from cirrodata_skills.investigation_relations import navigation_chains, duty_checks, comparison_links


def edge(left, right, *, kind='grammar_entry'):
    out={'kind':kind}
    for side,name in (('source',left),('target',right)):
        out.update({side+'_path':name+'.java',side+'_blob_id':name[0]*40,
                    side+'_symbol':name,side+'_line':3,side+'_byte_offset':20})
    return out


class InvestigationDutyChainsTest(unittest.TestCase):
    def test_only_exact_explicit_middle_anchor_makes_a_bounded_chain(self):
        edges=[edge('aaa','bbb'),edge('bbb','ccc',kind='http_route')]
        result=navigation_chains(edges)
        self.assertEqual(1,len(result['chains']))
        chain=result['chains'][0]
        self.assertFalse(chain['root_cause_confirmed'] or chain['automatic_selection'])
        self.assertIn('check_validation_before_delegation',chain['review_tasks'])
        self.assertIn('trace_explicit_delegation_and_auth_context',chain['review_tasks'])

    def test_same_file_or_name_is_not_enough_and_cycles_are_not_causal_chains(self):
        original=[edge('aaa','bbb'),edge('bbb','ccc')]
        for field in ('path','blob_id','symbol','line','byte_offset'):
            with self.subTest(field=field):
                changed=copy.deepcopy(original)
                key='source_'+field
                changed[1][key] = changed[1][key]+1 if isinstance(changed[1][key],int) else changed[1][key]+'x'
                self.assertEqual([],navigation_chains(changed)['chains'])
        self.assertEqual([],navigation_chains([edge('aaa','bbb'),edge('bbb','aaa')])['chains'])

    def test_chain_limit_leaves_truncation_visible(self):
        result=navigation_chains([edge('aaa','bbb'),edge('bbb','ccc'),edge('bbb','ddd')],limit=1)
        self.assertEqual(1,len(result['chains']))
        self.assertTrue(result['chains_truncated'])

    def test_relation_kind_drives_different_counterevidence_checks_not_an_owner(self):
        self.assertIn('compare_folded_and_row_execution_results',duty_checks('function_fold'))
        self.assertNotIn('compare_folded_and_row_execution_results',duty_checks('http_route'))
        self.assertIn('do_not_infer_test_assertion_coverage_from_dependency',duty_checks('test_include'))

    def test_rpc_direction_metadata_is_not_lost_in_question_edges(self):
        source={'kind':'protocol_type_reference','path':'rpc/api.proto','blob_id':'a'*40,
                'symbol':'run_task','key':'run_task','line':8,'byte_offset':90,
                'signature_role':'response','referenced_type':'Reply',
                'targets':[{'path':'rpc/api.proto','blob_id':'a'*40,'symbol':'Reply','line':2,'byte_offset':10}]}
        result=comparison_links([source])
        self.assertEqual('response',result['edges'][0]['signature_role'])
        self.assertEqual('Reply',result['edges'][0]['referenced_type'])

    def test_request_and_response_using_the_same_type_remain_distinct_edges(self):
        source={'kind':'protocol_type_reference','path':'rpc/api.proto','blob_id':'a'*40,
                'symbol':'echo','key':'echo','line':8,'byte_offset':90,
                'signature_role':'request','referenced_type':'Envelope',
                'targets':[{'path':'rpc/api.proto','blob_id':'a'*40,'symbol':'Envelope','line':2,'byte_offset':10}]}
        response=copy.deepcopy(source);response['signature_role']='response'
        result=comparison_links([source,response])
        self.assertEqual(2,len(result['edges']))
        self.assertEqual({'request','response'},{row['signature_role'] for row in result['edges']})
