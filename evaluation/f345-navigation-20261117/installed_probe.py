"""Installed-only CLI probe using one frozen synthetic fixture, never Doris scoring."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def main():
    p=argparse.ArgumentParser();p.add_argument('--target',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--candidate-commit',required=True);p.add_argument('--wheel',type=Path,required=True);args=p.parse_args()
    out=args.output.resolve();out.mkdir();target=args.target.resolve(); wheel=args.wheel.resolve()
    env=os.environ.copy()
    for k in ('CIRRODATA_SKILLS_ROOT','RUN_DIR','RUN_ID','RUN_MANIFEST','CIRRODATA_WORKSPACE'):env.pop(k,None)
    env.update(PYTHONPATH=str(target),PYTHONDONTWRITEBYTECODE='1')
    cli=[str(target/'bin/cirrodata-skills')];commands=[]
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    def run(argv,name,*,parse_json=True):
        start=time.monotonic();r=subprocess.run(argv,cwd=out,env=env,text=True,capture_output=True)
        (out/(name+'.stdout')).write_text(r.stdout);(out/(name+'.stderr')).write_text(r.stderr)
        commands.append(dict(command=argv,cwd=str(out),returncode=r.returncode,seconds=time.monotonic()-start))
        (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        if r.returncode:raise RuntimeError(name+' failed; raw output preserved')
        return json.loads(r.stdout) if parse_json and r.stdout.strip() else None
    installed=Path(run(cli+['root','--json'],'root')['root'])
    assert installed.is_relative_to(target) and not (installed/'evaluation').exists()
    repo=out/'synthetic-repo';repo.mkdir()
    sources={
        'src/value.cpp':'int review_value(int x) { return x; }',
        'regression-test/suites/x/seed.groovy':'seedCheck("select review_value(0)")\n',
        'regression-test/suites/x/large_cases.groovy':'// padding\n'*8500+'compareQuery("select review_value(1)")\n',
        'framework/Checks.groovy':'''class Checks {
 void seedCheck(String statement) { sql(statement) }
 void compareQuery(String query) {
  acme.tools.QueryRunner.execute(ctx, query)
 }
 Object executeQuery(String statement) { return sql(statement) }
}
'''+ '// padding\n'*7000,
        'framework/QueryRunner.groovy': 'class QueryRunner {\n void seed() { execute(null, null) }\n'
            + '// pad\n'*1600 + ''' static Object execute(Object ctx, PreparedStatement stmt) { return stmt }
 static Object execute(Object ctx, String statement) {
  return executeLocal(statement)
 }
 Object executeLocal(String text) { return client.execute(text) }
}
'''}
    for name,text in sources.items():
        f=repo/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text)
    for argv in (["git","init","-q",str(repo)],["git","-C",str(repo),"config","user.name","F345 Internal Probe"],
        ["git","-C",str(repo),"config","user.email","internal-probe@example.com"],
        ["git","-C",str(repo),"add","."],["git","-C",str(repo),"commit","-qm","synthetic fixture"]):
        run(argv,'setup-'+str(len(commands)))
    fixture_hashes={n:sha(repo/n) for n in sources}
    # Import only installed scripts to create the same bound index as the CLI.
    helper=out/'index.py';helper.write_text('''import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import cirrodata_skills
import scripts.build_repo_index as index_module
build_index = index_module.build_index
assert Path(cirrodata_skills.__file__).resolve().is_relative_to(Path(sys.argv[4]))
assert Path(index_module.__file__).resolve().is_relative_to(Path(sys.argv[1]))
print(json.dumps(build_index(Path(sys.argv[2]),Path(sys.argv[3]),512,False,[],True)))
''')
    run([sys.executable,'-B',str(helper),str(installed),str(repo),str(out/'index'),str(target)],'index')
    workspace=out/'workspace';cid='f345-synthetic-helper';inp=workspace/'inputs'/cid/'input.json';inp.parent.mkdir(parents=True)
    inp.write_text(json.dumps({'schema_version':'cirrodata.localization-input/v1','case_id':cid,
        'description':'Wrong function result','reproduction':{'sql':'select review_value(1);'},
        'source_policy':{'labels_available':False,'historical_patch_available':False}}))
    run(cli+['bootstrap','--workspace',str(workspace),'--run-id',cid,'--repo',str(repo),
        '--base-ref','HEAD','--query','Wrong function result','--evidence',str(inp)],'bootstrap',parse_json=False)
    common=['--workspace',str(workspace),'--run-id',cid]
    report=run(cli+['replay','investigate-v2',*common,'--index-dir',str(out/'index')],'initial')
    origin=inp.parent/'source-report.json';origin.write_text(json.dumps(report,indent=2)+'\n')
    source_args=['--source-report',str(origin),'--source-sha256',sha(origin)]
    def status(name,summary=False):
        return run(cli+['replay','investigation-status',*common,*source_args]+(['--summary-only'] if summary else []),name)
    status('initial-status',True)
    attempts=[];last=None
    def execute(q):
        nonlocal last
        selected=run(cli+['replay','investigation-proposal',*common,*source_args,'--proposal-id',q['id']],f'prepare-{len(attempts)}')
        state=status(f'before-action-{len(attempts)}')
        action_args=['--parent-sha256',state['parent_sha256']] if state['parent_sha256'] else []
        awaiting=run(cli+['replay','investigation-action',*common,'--request',selected['action_request'],*action_args],f'plan-{len(attempts)}')
        state=run(cli+['replay','fragment-status',*common],f'before-read-{len(attempts)}')
        parent_args=['--parent-sha256',state['parent_sha256']] if state['parent_sha256'] else []
        read=run(cli+['replay','inspect-fragments',*common,'--request',selected['fragment_request'],*parent_args],f'read-{len(attempts)}')
        assessment=inp.parent/f'assessment-{len(attempts)}.json'
        assessment.write_text(json.dumps({'outcome':'inconclusive','observation':'Synthetic written evidence; no runtime or independent coverage claim.',
                                         'fragment_report_sha256':read['sha256']}))
        run(cli+['replay','investigation-action',*common,'--request',str(assessment),'--parent-sha256',awaiting['sha256']],f'assess-{len(attempts)}')
        attempts.append({'question_kind':q['question_kind'],'path':q['path'],'git_bytes':read['report']['round_read_bytes'],
            'cache_bytes':read['report']['cache_read_bytes'],'excerpt_bytes':sum(len(f['text'].encode()) for f in read['report']['fragments'])})
        last=selected
    q=next(q for q in report['budget']['hypothesis_schedule']['query_proposals'] if q['question_kind']=='inspect_deferred_test_candidate')
    execute(q)
    for kind in ('inspect_fragment_test_helper','inspect_fragment_helper_callee'):
        state=status('choose-'+kind)
        q=next(q for q in state['hypothesis_feedback']['continuation_proposals'] if q['question_kind']==kind)
        execute(q)
    state=run(cli+['replay','fragment-status',*common],'before-repeat')
    read=run(cli+['replay','inspect-fragments',*common,'--request',last['fragment_request'],
        '--parent-sha256',state['parent_sha256']],'repeat')
    assert read['report']['round_read_bytes']==0 and read['report']['fragments'][0]['reused']
    attempts.append({'question_kind':'exact_repeat','git_bytes':0,'cache_bytes':read['report']['cache_read_bytes'],
        'excerpt_bytes':sum(len(f['text'].encode()) for f in read['report']['fragments'])})
    before={str(p):sha(p) for p in workspace.rglob('*') if p.is_file()}
    full=status('final-status');summary=status('final-summary',True)
    resumed=status('fresh-process-resume')
    assert full==resumed and before=={str(p):sha(p) for p in workspace.rglob('*') if p.is_file()}
    assert not summary['required_tests'] and not summary['allowed_files'] and summary['read_only']
    assert len(full['hypothesis_feedback']['written_helper_reviews'])==2
    review=next(r for r in full['hypothesis_feedback']['written_helper_reviews'] if r['path'].endswith('QueryRunner.groovy'))
    assert review['declaration_locator']['declaration_count']==2
    assert review['declaration_locator']['parameter_hint_result']=='exact_written_match'
    assert review['invocation_mapping_candidates'][0]['candidate_parameter']=='statement'
    assert review['written_declaration_evidence']['status']=='exact_read_declaration_body'
    assert any(q['written_dependency']['target_symbol']=='executeLocal' for q in full['hypothesis_feedback']['continuation_proposals'])
    assert not review['required_test_authority'] and review['receiver_binding']=='not_verified'
    assert fixture_hashes=={n:sha(repo/n) for n in sources}
    state=full['fragment_resume']
    assert state['charged_read_bytes']==sum(a['git_bytes'] for a in attempts)
    assert state['charged_cache_read_bytes']==sum(a['cache_bytes'] for a in attempts)
    result={'format':'f345-installed-investigation-probe/v1','status':'passed','candidate_commit':args.candidate_commit,
        'wheel_sha256':sha(wheel),'installed_root':str(installed),'installed_only':True,'resume_read_only':True,
        'runtime_Doris':False,'required_tests':[],'allowed_files':[],'fixture':'synthetic_not_Doris_quality',
        'fixture_sha256':fixture_hashes,'attempts':attempts,'cost':{'initial_source_bytes':report['budget']['inspected_bytes'],
            'index_metadata_loaded_bytes':report['budget']['native_companions']['shared_metadata_bytes'],
            'catalog_output_bytes':report['budget']['helper_declaration_catalog']['retained_bytes'],
            'fragment_git_bytes':state['charged_read_bytes'],'fragment_cache_bytes':state['charged_cache_read_bytes'],
            'returned_fragment_bytes':sum(a['excerpt_bytes'] for a in attempts),'failed_charged_bytes':state['unreported_read_bytes'],
            'fragment_attempts':len(attempts),'helper_reads':2},'score_merged_into_first_pass':False}
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))


if __name__=='__main__':main()
