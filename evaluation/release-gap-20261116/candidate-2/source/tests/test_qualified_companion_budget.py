import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from tests import test_business_navigation as fixtures
from cirrodata_skills import localization_investigation as engine


class QualifiedCompanionBudgetTest(unittest.TestCase):
    def run_case(self, root, imported):
        reads=[];original=engine.git_output
        def record(repo,*args,**kwargs):
            value=original(repo,*args,**kwargs)
            if args[:2]==('cat-file','blob'):reads.append(args[2])
            return value
        sources={'api/ShowNebulasCommand.java':f'''package api;
import {imported};
class ShowNebulasCommand {{ @Override public void run() {{ Store store = null; store.lookup(); }} }}''',
            'right/Store.java':'package right;\nclass Store {\n public void lookup() {}\n}',
            'wrong/Other.java':'package wrong;\nclass Other {\n public static class Store {\n public void lookup() {}\n}\n}'}
        with patch.object(engine,'git_output',side_effect=record):
            report=fixtures.BusinessNavigationTest().report(str(root),'Nebula visibility is wrong','SHOW NEBULAS;',sources)
        blob=lambda name:subprocess.check_output(['git','-C',str(root/'repo'),'rev-parse','HEAD:'+name],text=True).strip()
        return report,reads,blob

    def test_indexed_qualified_declaration_avoids_wrong_same_name_blob_before_charge(self):
        with tempfile.TemporaryDirectory() as d:
            report,reads,blob=self.run_case(Path(d),'right.Store')
            self.assertIn(blob('right/Store.java'),reads)
            self.assertNotIn(blob('wrong/Other.java'),reads)
            entries=report['budget']['business_navigation']['entry_method_evidence']
            rejects=[r for e in entries for r in e.get('indexed_qualified_type_rejections',[])]
            self.assertIn('wrong/Other.java',[r['path'] for r in rejects])
            self.assertFalse(report['automatic_mutation_authorized'])
            self.assertEqual([],report['required_tests'])

    def test_missing_expected_qualified_metadata_preserves_body_verification_and_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            report,reads,blob=self.run_case(Path(d),'missing.Store')
            self.assertIn(blob('wrong/Other.java'),reads)
            self.assertTrue(report['budget']['business_navigation']['entry_type_mismatches'])
            self.assertEqual([],report['allowed_files'])
