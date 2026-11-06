import tempfile
from pathlib import Path
import unittest

from tests import test_localization_investigation as fixtures
from scripts.build_repo_index import build_index
from cirrodata_skills.relation_index import query_relations
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.relation_distinctions import comparison_axes
from cirrodata_skills.investigation_relations import comparison_links


class RouteGuardNavigationTest(unittest.TestCase):
    def test_route_alone_finds_its_config_guard_and_retains_both_branch_directions(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            workspace,repo=fixtures.LocalizationInvestigationTest().fixture(root,'GET /api/ready wrong access',{
                'api/Ready.java':'package api; import env.Flags; class Ready { @GetMapping("/api/ready") '
                    'public int ready() { if (!Flags.enable_auth) { return 0; } return 1; } }',
                'env/Flags.java':'package env; public class Flags { public static boolean enable_auth=true; }'})
            index=root/'index';summary=build_index(repo,index,512,False,[],True)
            hits,_=query_relations(repo,index,summary['repository_binding']['head_sha'],['/api/ready'])
            guard=next(r for r in hits if r['kind']=='http_guard_field_reference')
            self.assertEqual(['env/Flags.java'],[t['path'] for t in guard['targets']])
            self.assertEqual('negated_reference',guard['guard_polarity'])
            self.assertEqual('not_evaluated',guard['configuration_status'])
            edge=next(e for e in comparison_links(hits)['edges'] if e['kind']=='http_guard_field_reference')
            axes=comparison_axes(edge)
            self.assertEqual('exact_relation_endpoints_not_directory',axes['group_basis'])
            self.assertEqual('guard_branch_counterfactual',axes['conditions'][0]['kind'])
            self.assertEqual(2,len({v['group_id'] for v in axes['endpoints'].values()}))
            report=investigate_run(workspace,'test-run',relation_index=index)
            self.assertEqual([],report['allowed_files']);self.assertEqual([],report['required_tests'])
            self.assertFalse(report['automatic_mutation_authorized'])

    def test_guard_does_not_leak_to_other_route_or_resolve_shadowed_receiver(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            _,repo=fixtures.LocalizationInvestigationTest().fixture(root,'/api/open',{
                'api/Ready.java':'package api; import env.Flags; class Ready { @GetMapping("/api/open") '
                    'public int open() { return 1; } @GetMapping("/api/guarded") '
                    'public int guarded(Flags Flags) { if (Flags.enable_auth) { return 0; } return 1; } }',
                'env/Flags.java':'package env; public class Flags { public static boolean enable_auth=true; }'})
            index=root/'index';summary=build_index(repo,index,512,False,[],True);commit=summary['repository_binding']['head_sha']
            hits,_=query_relations(repo,index,commit,['/api/open'])
            self.assertFalse(any(r['kind']=='http_guard_field_reference' for r in hits))
            hits,_=query_relations(repo,index,commit,['/api/guarded'])
            guard=next(r for r in hits if r['kind']=='http_guard_field_reference')
            self.assertEqual([],guard['targets']);self.assertEqual('shadowed_type_receiver',guard['target_gap'])

    def test_same_directory_endpoints_are_still_distinct_semantic_alternatives(self):
        edge={side+'_'+k:v for side,symbol in [('source','guard'),('target','value')]
              for k,v in {'path':'src/Same.java','blob_id':'a'*40,'symbol':symbol,'line':1,'byte_offset':0 if side=='source' else 20}.items()}
        comparison=comparison_axes(edge)
        self.assertNotEqual(*[v['group_id'] for v in comparison['endpoints'].values()])
        self.assertFalse(comparison['automatic_selection'])


if __name__=='__main__':unittest.main()
