"""Assisted exact-source checks, not new cohort predictions or label approval."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

root=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from cirrodata_skills.helper_assertion_navigation import local_qt_forwarder
from cirrodata_skills.test_helper_clues import literal_helper_queries
repo=Path('/private/tmp/v018-protocol-build.Q96p9J/doris31')
baseline='7f5ba43de6c7f148e1dacdb7cb838394d2ec1537'
output=base/'assisted-helper-boundaries-v2';output.mkdir(exist_ok=False)
paths=['regression-test/suites/inverted_index_p0/test_arrayInvertedIdx_profile.groovy',
       'regression-test/suites/variant_p0/with_index/test_array_inverted_index_profile.groovy']
rows=[]
for number,path in enumerate(paths):
    blob=subprocess.check_output(['git','-C',str(repo),'rev-parse',baseline+':'+path]).decode().strip()
    raw=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',blob]);text=raw.decode()
    invocation=re.search(r'\bcheckRowsInvertedIndexFilter\.call\(',text)
    assert invocation
    origin,sink=local_qt_forwarder(text,'checkRowsInvertedIndexFilter',invocation.start())
    assert sink is None and origin['status'] in ('helper_parameter_not_single_simple_name',
                                                'helper_declaration_and_call_scope_mismatch')
    with (output/(str(number)+'.groovy')).open('xb') as handle:handle.write(raw)
    rows.append({'path':path,'baseline_commit':baseline,'blob_id':blob,'sha256':hashlib.sha256(raw).hexdigest(),
        'inspection':origin,'automatic_binding':False,'coverage':'unreviewed','assistance':'post_prediction_source_search'})
fake='return compareQuery(query) {\n qt_value(query)\n}\n compareQuery("select special_value(1)")\n'
assert not literal_helper_queries(fake,lambda query:True)['static_qt_queries']
with (output/'checks.json').open('x') as handle:
    json.dump({'classification':'assisted_boundaries_not_new_case_or_quality_acceptance','cases':rows,
        'return_call_counterexample_rejected':True,'earlier_failure_preserved':True,
        'qualified_multi_argument_helper_support':'not_implemented',
        'source_or_human_approval_added':False,'required_tests':[],'runtime_executed':False},handle,indent=2)
print('REAL_HELPER_BOUNDARIES_RETAINED',len(rows),'RETURN_CALL_REJECTED')
