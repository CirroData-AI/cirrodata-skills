"""Source-only development probe. Exact indexes are explicit, not rediscovered."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import yaml

from cirrodata_skills.repair_cycle_bootstrap import create_contract, atomic_write
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_cycle import append_action, action_status
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.investigation_feedback import hypothesis_feedback
from cirrodata_skills.qualification import validate_document

ROOT=Path(__file__).resolve().parents[2]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def git(repo,*args):
    return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),*args]).decode().strip()


def probe(output, mappings):
    output.mkdir(parents=True,exist_ok=False)
    sources={p:sha(p) for p in (ROOT/'cirrodata_skills').glob('*.py')}
    states={repo:(git(repo,'rev-parse','HEAD'),git(repo,'status','--porcelain','--untracked-files=all'))
            for repo,index in mappings.values()}
    assert all(head==commit and not dirty for commit,(repo,index) in mappings.items()
               for head,dirty in [states[repo]])
    inputs=[]
    for name in ('global-investigation-v1','global-investigation-v2'):
        base=ROOT/'evaluation'/name
        for row in json.loads((base/'input-lock.json').read_bytes())['cases']:
            inputs.append((base,row))
    rows=[]
    workspace=output/'workspace'
    for base,case in inputs:
        cid=case['case_id'];raw=base/case['input']
        assert sha(raw)==case['sha256']
        run_id='v018-duty-'+cid
        target=workspace/'inputs'/run_id/'input.yaml'
        target.parent.mkdir(parents=True,exist_ok=False);shutil.copyfile(raw,target)
        repo,index=mappings[case['baseline_commit']]
        contract=create_contract(workspace_value=str(workspace),run_id=run_id,repo_value=str(repo),
            base_ref=case['baseline_commit'],query=yaml.safe_load(raw.read_bytes())['description'],
            evidence_values=[str(target)],control_root_value=str(ROOT))
        report=investigate_run(workspace,run_id,relation_index=index,control_root=ROOT)
        path=output/(cid+'.report.json');atomic_write(path,report)
        validate_document(ROOT,path,'localization-investigation-v2.schema.json')
        previous=ROOT/'evaluation/evidence/0.18.0/clean-cea00d7-v1/investigation'/(cid+'.report.json')
        old=json.loads(previous.read_bytes())
        assert [f['path'] for f in report['files']]==[f['path'] for f in old['files']]
        for key in ('max_files','max_terms','max_inspected_files','max_blob_bytes','max_source_bytes'):
            assert report['budget'][key]==old['budget'][key]
        assert not report['allowed_files'] and not report['required_tests'] and not report['automatic_mutation_authorized']
        row={'case_id':cid,'report_sha256':sha(path),'input_sha256':sha(raw),'status':report['status'],
             'display_paths_unchanged':True,'initial_budget_unchanged':True,'semantic_effectiveness':'not_evaluated',
             'generated_questions':len(report['budget']['hypothesis_schedule']['query_proposals'])}
        if cid in ('issue-51008-distribution-column-length','issue-51168-create-view-analysis',
                   'issue-51188-mysql-local-infile','issue-66419-mysql-load-reserved-identifier'):
            source=target.parent/'source-report.json';shutil.copyfile(path,source)
            question=report['budget']['hypothesis_schedule']['query_proposals'][0]
            prepared=prepare_proposal(workspace,run_id,source,sha(source),question['id'],control_root=ROOT)
            planned=append_action(workspace,run_id,Path(prepared['action_request']),control_root=ROOT)
            fragment=inspect_next(workspace,run_id,Path(prepared['fragment_request']),control_root=ROOT)
            assessment=target.parent/'assessment.json'
            atomic_write(assessment,{'outcome':'inconclusive','observation':
                'Development probe checks source/action bindings only; semantic responsibility remains unreviewed.',
                'fragment_report_sha256':fragment['sha256']})
            append_action(workspace,run_id,assessment,parent_sha256=planned['sha256'],control_root=ROOT)
            feedback=hypothesis_feedback(workspace,run_id,source,sha(source),control_root=ROOT)
            assert not any(q['proposal_id']==question['id'] for q in feedback['next_questions'])
            assert action_status(workspace,run_id,control_root=ROOT)['state']=='assessed_unreviewed'
            atomic_write(output/(cid+'.feedback.json'),feedback)
            row['action_cycle']='assessed_unreviewed'
        shutil.copyfile(contract,output/(cid+'.contract.json'))
        rows.append(row)
        print(cid,row['status'],flush=True)
    assert sources=={p:sha(p) for p in sources}
    assert states=={repo:(git(repo,'rev-parse','HEAD'),git(repo,'status','--porcelain','--untracked-files=all')) for repo in states}
    atomic_write(output/'summary.json',{'mode':'dirty_control_development_probe_not_formal_acceptance',
        'control_head':git(ROOT,'rev-parse','HEAD'),'product_source_sha256':{p.name:v for p,v in sources.items()},
        'cases':rows,'source_worktrees_unchanged':True,'independent_labels_consumed':False,
        'quality_metrics_calculated':False,'runtime_executed':False,'held_out_claim':False})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--source-index',action='append',required=True,help='commit=checkout=index')
    args=parser.parse_args();mappings={}
    for value in args.source_index:
        commit,repo,index=value.split('=',2)
        if commit in mappings:raise ValueError('duplicate source baseline')
        mappings[commit]=(Path(repo),Path(index))
    probe(args.output,mappings)
