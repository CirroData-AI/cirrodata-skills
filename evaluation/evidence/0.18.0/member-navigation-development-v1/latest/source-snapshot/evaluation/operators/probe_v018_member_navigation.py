"""Source-only dirty-control development comparison, never quality acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import yaml

from cirrodata_skills.repair_cycle_bootstrap import create_contract, atomic_write
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.qualification import validate_document
from cirrodata_skills.index_binding import validate_index


ROOT = Path(__file__).resolve().parents[2]
SOURCES = ('cirrodata_skills/java_navigation.py','cirrodata_skills/java_member_navigation.py',
           'cirrodata_skills/relation_index.py','cirrodata_skills/investigation_relations.py',
           'scripts/build_repo_index.py','evaluation/operators/probe_v018_member_navigation.py')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(repo, *args):
    return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),*args]).decode().strip()


def probe(output, mappings):
    output.mkdir(parents=True,exist_ok=False)
    before = {p:sha(ROOT/p) for p in SOURCES}
    bindings = {commit:validate_index(repo,index,commit) for commit,(repo,index) in mappings.items()}
    for path in SOURCES:
        target=output/'source-snapshot'/path
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/path,target)
    rows=[]
    for name in ('global-investigation-v1','global-investigation-v2'):
        base=ROOT/'evaluation'/name
        for case in json.loads((base/'input-lock.json').read_bytes())['cases']:
            cid=case['case_id'];raw=base/case['input'];assert sha(raw)==case['sha256']
            target=output/'workspace/inputs'/cid/'input.yaml'
            target.parent.mkdir(parents=True,exist_ok=False);shutil.copyfile(raw,target)
            repo,index=mappings[case['baseline_commit']]
            contract=create_contract(workspace_value=str(output/'workspace'),run_id=cid,repo_value=str(repo),
                base_ref=case['baseline_commit'],query=yaml.safe_load(raw.read_bytes())['description'],
                evidence_values=[str(target)],control_root_value=str(ROOT))
            report=investigate_run(output/'workspace',cid,relation_index=index,control_root=ROOT)
            new_path=output/'reports'/(cid+'.json');atomic_write(new_path,report)
            validate_document(ROOT,new_path,'localization-investigation-v2.schema.json')
            old_path=ROOT/'evaluation/evidence/0.18.0/clean-e1687df-v1/investigation'/(cid+'.report.json')
            old=json.loads(old_path.read_bytes())
            old_contract=old_path.with_name(cid+'.contract.json')
            original=json.loads(old_contract.read_bytes())
            assert original['evidence'][0]['sha256']==case['sha256']
            assert json.loads(contract.read_bytes())['query']==original['query']
            for key in ('max_files','max_terms','max_inspected_files','max_blob_bytes','max_source_bytes'):
                assert report['budget'][key]==old['budget'][key]
            assert not report['allowed_files'] and not report['allowed_test_files'] and not report['required_tests']
            assert not report['automatic_mutation_authorized'] and all(not f['editable'] for f in report['files'])
            prior={f['path'] for f in old['files']};current={f['path'] for f in report['files']}
            relations=report['budget']['hypothesis_schedule']['relation_review']
            rows.append({'case_id':cid,'baseline_commit':case['baseline_commit'],'input_sha256':case['sha256'],
                'old_report_sha256':sha(old_path),'new_report_sha256':sha(new_path),
                'new_contract_sha256':sha(contract),'status':report['status'],
                'paths_added':sorted(current-prior),'paths_removed':sorted(prior-current),
                'member_links':[r for r in relations['edges'] if r['kind'] in
                    ('java_guard_field_reference','http_member_delegation')],
                'permissions_empty':True,'initial_budget_unchanged':True,'quality_evaluated':False})
            print(cid,report['status'],len(current-prior),len(prior-current),flush=True)
    assert len(rows)==17 and before=={p:sha(ROOT/p) for p in SOURCES}
    assert bindings=={commit:validate_index(repo,index,commit) for commit,(repo,index) in mappings.items()}
    atomic_write(output/'summary.json',{'status':'dirty_control_development_probe_not_formal_acceptance',
        'control_head':git(ROOT,'rev-parse','HEAD'),'product_source_sha256':before,'cases':rows,
        'index_bindings':bindings,'source_worktrees_unchanged':True,'labels_consumed':False,
        'quality_metrics_calculated':False,'runtime_executed':False,'held_out_claim':False,
        'automatic_mutation_authorized':False})
    files=[{'path':str(p.relative_to(output)),'size_bytes':p.stat().st_size,'sha256':sha(p)}
           for p in sorted(output.rglob('*')) if p.is_file()]
    atomic_write(output/'inventory.json',{'status':'development_probe_not_formal_acceptance','files':files})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--source-index',action='append',required=True,help='commit=checkout=index')
    args=parser.parse_args();mappings={}
    for value in args.source_index:
        commit,repo,index=value.split('=',2)
        if commit in mappings:raise ValueError('duplicate baseline mapping')
        mappings[commit]=(Path(repo),Path(index))
    probe(args.output,mappings)
