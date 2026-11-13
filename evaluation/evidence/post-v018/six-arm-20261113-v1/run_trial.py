"""Fixed six-arm observational trial; no product changes, retries or authority."""
import hashlib, json, os, subprocess, sys, tarfile, time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
PYTHON = str(PROJECT / '.venv/bin/python')
SOURCE = Path('/private/tmp/v018-source-41-20261111')
AUTH_SOURCE = Path('/private/tmp/v018-domain-sources.bsqUS5/doris403')
INDEX = Path('/private/tmp/v018-supertype-index-41-20261112')
COMMITS = {'A': '2745a48610d5e9d015c7dd817ddb0b26aea3e095',
           'B': '4b13e25f6681be26e12feceb1a50e2b119a14f29'}
BASELINE = '5dbec55b399c2c4323f565bb2c6745cacb574416'

def now(): return datetime.now(timezone.utc).isoformat()
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p, value):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
def command(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, timeout=90, **kw)
def binding(repo, expected):
    result = command(['git', '-C', str(repo), 'rev-parse', 'HEAD'])
    status = command(['git', '-C', str(repo), 'status', '--porcelain=v1'])
    return {'path': str(repo), 'expected': expected, 'head': result.stdout.strip(),
            'clean': status.returncode == 0 and not status.stdout.strip(),
            'error': result.stderr.strip() or status.stderr.strip(),
            'valid': result.returncode == 0 and result.stdout.strip() == expected
                     and status.returncode == 0 and not status.stdout.strip()}

def main():
    (ROOT/'results').mkdir(exist_ok=False)
    before = {'source41': binding(SOURCE, BASELINE),
              'source_auth': binding(AUTH_SOURCE, 'e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c'),
              'project': binding(PROJECT, 'b5123c871fa0514ec6833249d6f3e2f152a3d0b3')}
    save(ROOT/'preflight.json', before)
    cases = [
        ('historical-auth-61631-v1', PROJECT/'evaluation/global-investigation-labels-v4/review-requests/2026-11-08-clean-98c83ab-consolidated-v1/inputs/historical-auth-61631-v1.json', '08aece47e4d907ccdc59c8713750680231c01d7f2b7a59b827e948a82bc0d42e', ['A','B']),
        ('development-68716-41-v1', PROJECT/'evaluation/global-investigation-v1/inputs/development-68716-41-v1.yaml', 'c18d0b231a137b5d58fe50b660ca221be82553d34bb901c493c0d92f28241bda', ['B','A']),
        ('development-69490-41-v1', PROJECT/'evaluation/global-investigation-v1/inputs/development-69490-41-v1.yaml', 'd5d60cec0383fd2bbabc788582513f941005cad6a2724a6f4fa641ff5a1467b8', ['A','B'])]
    for cid, p, digest, order in cases:
        if sha(p) != digest: raise RuntimeError('frozen input drift: '+cid)
    for arm, commit in COMMITS.items():
        dest = ROOT/'controls'/arm
        dest.mkdir(parents=True)
        archive = ROOT/(arm+'.tar')
        with archive.open('wb') as handle:
            subprocess.run(['git','-C',str(PROJECT),'archive',commit,'cirrodata_skills','scripts','schemas','knowledge-map','skills','Makefile','VERSION','setup.py','README.md'],stdout=handle,check=True)
        with tarfile.open(archive) as tar: tar.extractall(dest,filter='data')
        save(ROOT/'results'/('control-'+arm+'.json'), {'commit':commit,'export_archive_sha256':sha(archive),
            'excluded':['evaluation','historical patches','prior predictions','review labels','session history'],
            'files':[{'path':str(p.relative_to(dest)),'size_bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(dest.rglob('*')) if p.is_file()]})
    env = os.environ.copy()
    env['PYTHONDONTWRITEBYTECODE']='1'
    subprocess.run([PYTHON,'-c',"from pathlib import Path; from cirrodata_skills.index_binding import validate_index; validate_index(Path(__import__('sys').argv[1]),Path(__import__('sys').argv[2]),__import__('sys').argv[3]); print('INDEX_VERIFIED')",str(SOURCE),str(INDEX),BASELINE],cwd=PROJECT,env=env,check=True)
    manifest = {'status':'running','started_at':now(),'model':'gpt-6.1-sol','reasoning_effort':'high',
        'runtime':'codex-cli 0.133.0 ephemeral independent sessions','control_commits':COMMITS,
        'per_arm_wall_seconds':1800,'total_wall_seconds':14400,'retry_count':0,
        'initial_source_byte_limit':262144,'raw_followup_byte_limit':1048576,'raw_followup_file_limit':64,
        'raw_followup_blob_limit':65536,'initial_search_probe_limit':12,
        'human_intervention_measurement':'noninteractive; observed external interventions only; zero is not evidence of reduction',
        'prior_exposure':'Coordinator has seen prior predictions and findings. Child sessions receive only fixed input, tool protocol and exact source access; no held-out claim.',
        'arms':[]}
    save(ROOT/'manifest.json',manifest)
    for cid, original, digest, order in cases:
        for arm in order:
            name = cid+'-'+arm
            result_dir = ROOT/'results'/name
            result_dir.mkdir()
            if not before['source41' if 'auth-' not in cid else 'source_auth']['valid']:
                result = {'id':name,'case_id':cid,'arm':arm,'status':'preflight_blocked','input_sha256':digest,
                          'reason':'Exact source Git identity/cleanliness unavailable; no restoration, substitution or retry',
                          'source_binding':before['source41' if 'auth-' not in cid else 'source_auth'],
                          'session_started':False,'wall_seconds':0,'human_interventions':0,'source_bytes':0}
                save(result_dir/'result.json', result); manifest['arms'].append(result)
                save(ROOT/'manifest.json',manifest); print(name,'PREFLIGHT_BLOCKED',flush=True)
                continue
            workspace=ROOT/'workspaces'/name
            input_dir=workspace/'inputs'/cid
            input_dir.mkdir(parents=True)
            issue=input_dir/original.name
            issue.write_bytes(original.read_bytes())
            control=ROOT/'controls'/arm
            import yaml
            payload=yaml.safe_load(issue.read_bytes())
            arm_env=env | {'PYTHONPATH':str(control),'CIRRODATA_SKILLS_ROOT':str(control)}
            boot=[PYTHON,'-m','cirrodata_skills.cli','bootstrap','--workspace',str(workspace),'--run-id',cid,'--repo',str(SOURCE),'--base-ref',BASELINE,'--query',payload['description'],'--evidence',str(issue)]
            boot_start=time.monotonic()
            boot_result=command(boot,cwd=workspace,env=arm_env)
            save(result_dir/'bootstrap.json',{'command':boot,'returncode':boot_result.returncode,'stdout':boot_result.stdout,'stderr':boot_result.stderr,'wall_seconds':time.monotonic()-boot_start})
            if boot_result.returncode: raise RuntimeError('bootstrap failed; retain terminal failure: '+name)
            investigation=[PYTHON,'-m','cirrodata_skills.cli','replay','investigate-v2' if arm=='B' else 'investigate','--workspace',str(workspace),'--run-id',cid]
            if arm=='B': investigation+=['--index-dir',str(INDEX)]
            import shlex
            invoke='env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH='+shlex.quote(str(control))+' CIRRODATA_SKILLS_ROOT='+shlex.quote(str(control))+' '+shlex.join(investigation)
            prompt=f'''You are performing one bounded, read-only development usability observation. This is a fresh independent session, not a repair implementation.
Task input: {issue}
Source checkout: {SOURCE} at exact {BASELINE}.
Control export: {control}, exact commit {COMMITS[arm]}. Workspace: {workspace}.
Use only these read roots plus {INDEX if arm=='B' else 'the source Git tree'} and the Python runtime. Do not read other arms, the parent repository, evaluation data, old reports, labels, sessions, history patches, the Internet or other temp directories. No subagents. No network requests. Do not edit source/control/input, generate Candidate/Manifest/patch, run SQL, compile, deploy or start/stop services. Only this workspace may hold new artifacts.
First read the input and invoke this existing command once, saving stdout to {workspace}/initial-report.json:
{invoke}
Then reason from its report. For follow-up source discovery/reading, use ONLY the measuring raw-Git utility: {PYTHON} {ROOT}/observe.py --workspace {workspace} --repo {SOURCE} paths NAME_FRAGMENT, or read EXACT_REPOSITORY_PATH [START_LINE END_LINE]. This is standard Git content observation with budget accounting, not a new retriever. Never read source directly or reset its ledger. Source/code search must not exceed the initial producer's frozen 12 probes; paths is filename metadata only. Initial budget max 64 files / 262144 bytes / blob 65536; follow-up max 64 unique blobs / 1048576 total physical bytes / blob 65536. Treat denied large reads and missing facts as unknown. Cached repeats must be declared. Stop when existing evidence cannot support further claims; do not seek a new case or ask to change scope.
Goal: explain observable behavior and competing explanations, cite exact blob/path/lines for supported facts, name missing evidence and a specific stopping reason. For helper cases distinguish comparison source text, static test clues and unverified SQL/golden binding. For applicability distinguish static relevance from actual runtime reproduction. Do not claim root cause, necessary edit scope, required tests, runtime reproduction or issue_verified merely from lexical clues.
Use the same analysis policy in both arms; do not compare versions or know the other arm. Maximum wall time 30 minutes. Do not ask to change inputs; if user input would genuinely be needed, list it explicitly as a pending need, not a resolved fact.
Final response in Chinese: concise supported facts with citations; unresolved/contradictory evidence; pending user needs; stopping reason; runtime_executed=false; editable_files=[]; required_tests=[]; semantic_correctness=not_evaluated. No product implementation.
'''
            (result_dir/'prompt.txt').write_text(prompt)
            cli=['codex','exec','--ignore-user-config','--ignore-rules','--ephemeral','--skip-git-repo-check','--sandbox','workspace-write','-m','gpt-6.1-sol','-c','model_reasoning_effort="high"','-C',str(workspace),'--json','-o',str(result_dir/'response.md'),'-']
            save(result_dir/'invocation.json',{'command':cli,'prompt_sha256':sha(result_dir/'prompt.txt'),'started_at':now()})
            print(name,'SESSION_STARTED',flush=True)
            start=time.monotonic()
            with (result_dir/'events.jsonl').open('wb') as out,(result_dir/'stderr.log').open('wb') as err:
                process=subprocess.Popen(cli,stdin=subprocess.PIPE,stdout=out,stderr=err,env=arm_env,start_new_session=True)
                process.stdin.write(prompt.encode()); process.stdin.close()
                timed_out=False
                while process.poll() is None:
                    if time.monotonic()-start > 1800:
                        import signal
                        os.killpg(process.pid,signal.SIGTERM); timed_out=True
                        try: process.wait(timeout=10)
                        except subprocess.TimeoutExpired: os.killpg(process.pid,signal.SIGKILL); process.wait()
                        break
                    time.sleep(2)
            result={'id':name,'case_id':cid,'arm':arm,'status':'timeout' if timed_out else ('completed' if process.returncode==0 else 'runtime_failed'),
                    'session_started':True,'returncode':process.returncode,'wall_seconds':round(time.monotonic()-start,3),
                    'human_interventions':0,'pending_user_needs':'see response; not presumed resolved',
                    'input_sha256':sha(issue),'input_unchanged':sha(issue)==digest,'response_present':(result_dir/'response.md').is_file()}
            save(result_dir/'result.json',result); manifest['arms'].append(result)
            save(ROOT/'manifest.json',manifest); print(name,result['status'],result['wall_seconds'],flush=True)
    manifest['status']='sessions_terminal'; manifest['finished_at']=now()
    manifest['after']={'source41':binding(SOURCE,BASELINE),'project':binding(PROJECT,'b5123c871fa0514ec6833249d6f3e2f152a3d0b3')}
    save(ROOT/'manifest.json',manifest)
    print('ALL_SIX_ARMS_TERMINAL; final audit and decision still required',flush=True)

if __name__=='__main__': main()
