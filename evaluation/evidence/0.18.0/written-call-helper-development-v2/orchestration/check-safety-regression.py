"""Reproduce the preserved lexical failure in its exact snapshot, not a patch input."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

root=Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills');sys.path.insert(0,str(root))
old=root/'evaluation/evidence/0.18.0/written-call-helper-development-v1/implementation/cirrodata_skills/helper_assertion_navigation.py'
spec=importlib.util.spec_from_file_location('cirrodata_skills._retained_forwarder',old)
retained=importlib.util.module_from_spec(spec);spec.loader.exec_module(retained)
from cirrodata_skills.helper_assertion_navigation import local_qt_forwarder
text='return compareQuery(query) {\n qt_value(query)\n}\n compareQuery("select special_value(1)")\n'
offset=text.rindex('compareQuery')
before=retained.local_qt_forwarder(text,'compareQuery',offset)
after=local_qt_forwarder(text,'compareQuery',offset)
assert before[1] is not None and after[1] is None
with (Path(__file__).resolve().parent/'safety-regression.json').open('x') as handle:
    json.dump({'scenario':'synthetic_return_call_with_trailing_closure_not_a_definition',
        'retained_snapshot_sha256':hashlib.sha256(old.read_bytes()).hexdigest(),
        'source':text,'before':before,'after':after,'production_authority':False,
        'runtime_doris_executed':False,'new_human_approvals':0},handle,indent=2)
print('PRESERVED_FAILURE_REPRODUCED_AND_CURRENT_REFUSED')
