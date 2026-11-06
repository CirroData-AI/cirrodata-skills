"""Source-only route/config and explicit test-file probes, not new issue labels."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from cirrodata_skills.index_binding import validate_index
from cirrodata_skills.investigation_relations import comparison_links
from cirrodata_skills.relation_distinctions import comparison_axes
from cirrodata_skills.relation_index import query_relations
from evaluation.operators.probe_v018_dependency_navigation import probe, SOURCES

ROOT=Path(__file__).resolve().parents[2]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def run(output,mappings):
    output.mkdir(parents=True,exist_ok=False)
    before={path:sha(ROOT/path) for path in SOURCES}
    probe(output/'investigation',mappings,ROOT/'evaluation/evidence/0.18.0/clean-6e08091-v1/investigation')
    rows=[];refs=set()
    for commit,(repo,index) in mappings.items():
        binding=validate_index(repo,index,commit)
        records=[json.loads(line) for line in (index/'relations.jsonl').read_text().splitlines() if line]
        routes=sorted({r['key'] for r in records if r['kind']=='http_guard_field_reference' and r['targets']})[:3]
        route_rows=[]
        for route in routes:
            hits,stats=query_relations(repo,index,commit,[route])
            edges=[edge for edge in comparison_links(hits)['edges'] if edge['kind']=='http_guard_field_reference']
            route_rows.append({'route':route,'edges':edges,'comparison_axes':[comparison_axes(e) for e in edges],
                'binding':stats,'runtime_branch_evaluated':False})
            for edge in edges:
                refs.update((commit,edge[side+'_path'],edge[side+'_blob_id']) for side in ('source','target'))
        tests=[json.loads(line) for line in (index/'tests.jsonl').read_text().splitlines() if line]
        selected=sorted(t['path'] for t in tests if t.get('registration_anchors'))[:3]
        test_rows=[]
        for path in selected:
            hits,stats=query_relations(repo,index,commit,[path])
            memberships=[h for h in hits if h['kind']=='build_explicit_file_membership']
            for record in memberships:
                refs.add((commit,record['path'],record['blob_id']))
                refs.update((commit,t['path'],t['blob_id']) for t in record['targets'])
            test_rows.append({'explicit_file':path,'memberships':memberships,'binding':stats,
                'selection':'path_sorted_existing_registration_metadata_not_issue_prediction',
                'actual_execution_and_assertion_coverage':'not_evaluated'})
        assert validate_index(repo,index,commit)==binding
        rows.append({'baseline_commit':commit,'index_binding':binding,
            'relation_bytes':(index/'relations.jsonl').stat().st_size,
            'route_guard_total':sum(r['kind']=='http_guard_field_reference' and bool(r['targets']) for r in records),
            'route_examples':route_rows,'explicit_file_examples':test_rows,
            'scope':'diagnostic_source_queries_not_new_real_issue_or_quality_cases'})
    sources=output/'sources';sources.mkdir()
    source_rows=[];total=0
    for commit,path,blob in sorted(refs):
        repo=mappings[commit][0]
        actual=subprocess.check_output(['git','-C',str(repo),'rev-parse',commit+':'+path]).decode().strip()
        assert actual==blob
        size=int(subprocess.check_output(['git','-C',str(repo),'cat-file','-s',blob]))
        assert size<=1048576 and total+size<=8388608
        raw=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',blob]);total+=size
        target=sources/(blob+'.source')
        if target.exists():assert target.read_bytes()==raw
        else:target.write_bytes(raw)
        source_rows.append({'baseline_commit':commit,'path':path,'blob_id':blob,'source':str(target.relative_to(output)),
            'sha256':sha(target),'independent_review':False})
    assert before=={path:sha(ROOT/path) for path in SOURCES}
    write(output/'summary.json',{'status':'dirty_control_development_not_acceptance','baselines':rows,
        'product_source_sha256':before,'source_bytes':total,'sources':source_rows,
        'labels_consumed':False,'quality_metrics_calculated':False,'runtime_executed':False,
        'automatic_mutation_authorized':False,'held_out_claim':False,'release_ready':False})
    shutil.copyfile(Path(__file__),output/'probe.py')
    write(output/'inventory.json',{'files':[{'path':str(p.relative_to(output)),'size_bytes':p.stat().st_size,
        'sha256':sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--source-index',action='append',required=True)
    args=parser.parse_args();mappings={}
    for value in args.source_index:
        commit,repo,index=value.split('=',2)
        if commit in mappings:raise ValueError('duplicate baseline')
        mappings[commit]=(Path(repo),Path(index))
    run(args.output,mappings)
