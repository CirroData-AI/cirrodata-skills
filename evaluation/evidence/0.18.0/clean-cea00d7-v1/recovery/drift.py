"""Explicit controlled input-corruption check; never mutate a Doris checkout."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

CONTROL = Path('/private/tmp/v018-clean-cea00d7.7bJ9fz/control')
BASE = Path(__file__).resolve().parent
sys.path.insert(0,str(CONTROL))
from cirrodata_skills.repair_cycle_bootstrap import create_contract, atomic_write
from cirrodata_skills.investigation_session import inspect_next, fragment_status


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


assert subprocess.check_output(['git','-C',str(CONTROL),'rev-parse','HEAD']).decode().strip() == 'cea00d731769497beb62074000bffdd2da279ecb'
assert not subprocess.check_output(['git','-C',str(CONTROL),'status','--porcelain','--untracked-files=all'])
workspace = BASE/'drift-workspace'
run_id = 'controlled-binding-drift'
inputs = workspace/'inputs'/run_id
inputs.mkdir(parents=True)
note = inputs/'operation.txt'
original = b'Controlled negative scenario: input hash drift must block read-only recovery.\n'
note.write_bytes(original)
(BASE/'drift-original-input.txt').write_bytes(original)
repo = Path('/private/tmp/cirrodata-v018-baseline.2CbUNI/doris31')
create_contract(workspace_value=str(workspace),run_id=run_id,repo_value=str(repo),
                base_ref='7f5ba43de6c7f148e1dacdb7cb838394d2ec1537',query='controlled drift check',
                evidence_values=[str(note)],control_root_value=str(CONTROL))
request = inputs/'request.json'
atomic_write(request,{'fragments':[{'path':'fe/fe-core/src/main/java/org/apache/doris/nereids/trees/plans/commands/info/BaseViewInfo.java',
                                   'offset':0,'length':4096,'terms':['rewriteSql']}]})
first = inspect_next(workspace,run_id,request,control_root=CONTROL)
history = {str(p.relative_to(workspace)):sha(p) for p in (workspace/'runs'/run_id).rglob('*') if p.is_file()}
# Only this purpose-built negative input is corrupted. Its exact prior bytes and
# completed report remain separately archived; no real-case input is changed.
note.write_bytes(original+b'Injected controlled drift.\n')
try:
    fragment_status(workspace,run_id,control_root=CONTROL)
except Exception as exc:
    assert 'evidence hash or size drifted' in str(exc), str(exc)
    error = {'type':type(exc).__name__,'message':str(exc)}
else:
    raise AssertionError('corrupted input was accepted')
assert history == {str(p.relative_to(workspace)):sha(p) for p in (workspace/'runs'/run_id).rglob('*') if p.is_file()}
assert not subprocess.check_output(['git','-C',str(repo),'status','--porcelain','--untracked-files=all'])
atomic_write(BASE/'controlled-drift.json',{'control_commit':'cea00d731769497beb62074000bffdd2da279ecb',
    'scenario':'controlled_input_corruption_not_real_issue','expected':'reject_recovery',
    'observed':'rejected','error':error,'original_input_sha256':hashlib.sha256(original).hexdigest(),
    'corrupted_input_sha256':sha(note),'completed_report_sha256':first['sha256'],
    'history_and_read_ledger_unchanged':True,'source_worktree_unchanged':True,
    'runtime_executed':False,'automatic_mutation_authorized':False,'held_out_claim':False})
print('controlled input drift rejected; completed history unchanged')
