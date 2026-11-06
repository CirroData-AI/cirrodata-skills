"""Dirty-control protocol/build and fragment-follow-up development probe.

No labels are read. Existing seventeen frozen inputs and comparison reports are
not changed; this is not the original-control paired quality evaluator.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import yaml

from cirrodata_skills.index_binding import validate_index
from cirrodata_skills.investigation_cycle import append_action
from cirrodata_skills.investigation_feedback import hypothesis_feedback
from cirrodata_skills.investigation_proposals import prepare_proposal
from cirrodata_skills.investigation_relations import comparison_links
from cirrodata_skills.investigation_session import inspect_next
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.qualification import validate_document
from cirrodata_skills.relation_index import query_relations
from cirrodata_skills.repair_cycle_bootstrap import create_contract, atomic_write

ROOT=Path(__file__).resolve().parents[2]
SOURCES=tuple('cirrodata_skills/'+name+'.py' for name in (
    'literal_dependency_navigation','cmake_navigation','rpc_implementation_navigation','relation_query_navigation','relation_index','investigation_relations',
    'investigation_hypotheses','investigation_discrimination','investigation_feedback',
    'investigation_proposals','investigation_cycle','investigation_session','investigation_guidance'))+(
    'scripts/build_repo_index.py','evaluation/operators/probe_v018_dependency_navigation.py')
SOURCES+=('schemas/localization-investigation-v2.schema.json',)
SOURCES+=tuple('cirrodata_skills/'+name+'.py' for name in (
    'java_member_navigation','java_duty_navigation','build_test_navigation','investigation_explanations'))
SOURCES+=('schemas/investigation-action.schema.json',)
SOURCES+=tuple('cirrodata_skills/'+name+'.py' for name in (
    'build_source_membership','test_registration_navigation','relation_distinctions','java_navigation'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def probe(output,mappings,comparison_root=None):
    comparison_root = comparison_root or ROOT/'evaluation/evidence/0.18.0/clean-570fb18-v1/investigation'
    output.mkdir(parents=True,exist_ok=False)
    sources={path:sha(ROOT/path) for path in SOURCES}
    for path in sources:
        target=output/'source-snapshot'/path;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/path,target)
    bindings={commit:validate_index(repo,index,commit) for commit,(repo,index) in mappings.items()}
    index_checks=[]
    for commit,(repo,index) in mappings.items():
        records=[json.loads(line) for line in (index/'relations.jsonl').read_text().splitlines()]
        cross=[r for r in records if r['kind']=='protocol_type_reference'
               and any(t['path']!=r['path'] for t in r['targets'])]
        examples=[]
        for key in sorted({r['key'] for r in cross})[:4]:
            hits,_=query_relations(repo,index,commit,[key])
            examples.extend(r for r in hits if r['kind']=='protocol_type_reference' and
                            any(t['path']!=r['path'] for t in r['targets']))
        build=[]
        for path in sorted({r['path'] for r in records if r['kind'] in ('build_target_reference','build_variable_reference') and r['targets']}):
            links=comparison_links([r for r in records if r['path']==path])
            chains=[c for c in links['chains'] if c['edges'][-1]['target_path'].endswith(('.cpp','.cc','.c','.h','.hpp'))]
            if chains:
                build.append({'path':path,'chains':chains[:2]})
            if len(build)==4:break
        rpc=[]
        for key in sorted({r['key'] for r in records if r['kind']=='protocol_rpc_method' and r['targets']}):
            hits,_=query_relations(repo,index,commit,[key])
            chains=[c for c in comparison_links(hits)['chains']
                    if c['edges'][0]['kind']=='protocol_rpc_method'
                    and c['edges'][-1]['target_path'].endswith(('.cpp','.cc'))]
            if chains:rpc.append({'key':key,'chains':chains[:2]})
            if len(rpc)==4:break
        index_checks.append({'baseline_commit':commit,
            'relation_bytes':(index/'relations.jsonl').stat().st_size,
            'records_by_kind':dict(Counter(r['kind'] for r in records)),
            'cross_file_protocol_reference_count':len(cross),'protocol_examples':examples[:8],
            'build_examples':build,'rpc_implementation_examples':rpc,'counts_are_not_correctness':True})
        index_checks[-1]['duty_examples']={kind:[r for r in records if r['kind']==kind][:4]
            for kind in ('java_method_guard_reference','java_method_delegation','build_test_source_candidate')}
        assert (index/'relations.jsonl').stat().st_size<=33554432
        atomic_write(output/'index-metadata'/(commit+'.json'),json.loads((index/'summary.json').read_bytes()))
    rows=[];cycles=[]
    for name in ('global-investigation-v1','global-investigation-v2'):
        base=ROOT/'evaluation'/name
        for case in json.loads((base/'input-lock.json').read_bytes())['cases']:
            cid=case['case_id'];raw=base/case['input'];assert sha(raw)==case['sha256']
            workspace=output/'workspace';target=workspace/'inputs'/cid/'input.yaml'
            target.parent.mkdir(parents=True,exist_ok=False);shutil.copyfile(raw,target)
            repo,index=mappings[case['baseline_commit']]
            contract=create_contract(workspace_value=str(workspace),run_id=cid,repo_value=str(repo),
                base_ref=case['baseline_commit'],query=yaml.safe_load(raw.read_bytes())['description'],
                evidence_values=[str(target)],control_root_value=str(ROOT))
            report=investigate_run(workspace,cid,relation_index=index,control_root=ROOT)
            report_path=target.parent/'source.json';atomic_write(report_path,report)
            validate_document(ROOT,report_path,'localization-investigation-v2.schema.json')
            old_path=comparison_root/(cid+'.report.json')
            old=json.loads(old_path.read_bytes())
            old_contract=json.loads(old_path.with_name(cid+'.contract.json').read_bytes())
            assert json.loads(contract.read_bytes())['query']==old_contract['query']
            assert old_contract['evidence'][0]['sha256']==case['sha256']
            for key in ('max_files','max_terms','max_inspected_files','max_blob_bytes','max_source_bytes'):
                assert report['budget'][key]==old['budget'][key]
            assert not any(report[k] for k in ('allowed_files','allowed_test_files','required_tests','automatic_mutation_authorized'))
            prior={f['path'] for f in old['files']};current={f['path'] for f in report['files']}
            rows.append({'case_id':cid,'input_sha256':case['sha256'],'baseline_commit':case['baseline_commit'],
                'comparison_report_sha256':sha(old_path),'report_sha256':sha(report_path),
                'contract_sha256':sha(contract),'status':report['status'],'paths_added':sorted(current-prior),
                'paths_removed':sorted(prior-current),'permissions_empty':True,'initial_budget_unchanged':True})
            if len(cycles)<2:
                questions=report['budget']['hypothesis_schedule']['query_proposals']
                first=next((q for q in questions if q.get('relation_side')=='source' and any(
                    other.get('relation_side')=='target' and other.get('distinguishing_relation')==q.get('distinguishing_relation')
                    for other in questions)),None)
                if first:
                    selected=prepare_proposal(workspace,cid,report_path,sha(report_path),first['id'])
                    action=append_action(workspace,cid,Path(selected['action_request']))
                    fragment=inspect_next(workspace,cid,Path(selected['fragment_request']))
                    assessment=target.parent/'assessment.json'
                    atomic_write(assessment,{'outcome':'inconclusive','observation':
                        'Development operator read the bounded anchor; semantic responsibility remains unreviewed.',
                        'fragment_report_sha256':fragment['sha256']})
                    assessed=append_action(workspace,cid,assessment,parent_sha256=action['sha256'])
                    feedback=hypothesis_feedback(workspace,cid,report_path,sha(report_path))
                    atomic_write(target.parent/'feedback.json',feedback)
                    followups=feedback['continuation_proposals']
                    if followups:
                        choice=prepare_proposal(workspace,cid,report_path,sha(report_path),followups[0]['id'])
                        cycles.append({'case_id':cid,'assessment_sha256':assessed['sha256'],
                            'fragment_sha256':fragment['sha256'],'continuation_id':choice['proposal_id'],
                            'source_unchanged':sha(report_path)==rows[-1]['report_sha256'],
                            'automatic_execution':False,'independent_review':False})
            print(cid,report['status'],len(current-prior),len(prior-current),flush=True)
    assert len(rows)==17 and len(cycles)==2
    assert sources=={path:sha(ROOT/path) for path in SOURCES}
    assert bindings=={commit:validate_index(repo,index,commit) for commit,(repo,index) in mappings.items()}
    atomic_write(output/'summary.json',{'status':'dirty_control_development_not_acceptance',
        'comparison_root':str(comparison_root),
        'control_head':subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD']).decode().strip(),
        'product_source_sha256':sources,'index_bindings':bindings,'index_checks':index_checks,
        'cases':rows,'continuation_cycles':cycles,'source_worktrees_unchanged':True,
        'labels_consumed':False,'quality_metrics_calculated':False,'runtime_executed':False,
        'held_out_claim':False,'automatic_mutation_authorized':False})
    atomic_write(output/'inventory.json',{'files':[{'path':str(p.relative_to(output)),
        'size_bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--source-index',action='append',required=True)
    parser.add_argument('--comparison-root',type=Path)
    args=parser.parse_args();mappings={}
    for value in args.source_index:
        commit,repo,index=value.split('=',2)
        if commit in mappings:raise ValueError('duplicate baseline mapping')
        mappings[commit]=(Path(repo),Path(index))
    probe(args.output,mappings,args.comparison_root)
