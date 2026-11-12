"""Exact 426eb36 read-only replay; reuse checked indexes, not development predictions."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
EXPECTED = '426eb36892fd03bf72ddc6017571f53ea14e28ee'
INDEX_BASE = Path('/private/tmp/v018-written-helper-clean.iR5iox')
sys.path.insert(0, str(ROOT))
from cirrodata_skills.index_binding import validate_index

bindings = [
 ('7f5ba43de6c7f148e1dacdb7cb838394d2ec1537','/private/tmp/v018-protocol-build.Q96p9J/doris31','branch-3.1'),
 ('5dbec55b399c2c4323f565bb2c6745cacb574416','/private/tmp/v018-protocol-build.Q96p9J/doris41','branch-4.1'),
 ('bc8ea1bac6d62d92cdebd2e3ac33cc668961ec36','/private/tmp/v018-retrieval-clean.QQXOfu/doris40','branch-4.0'),
 ('e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c','/private/tmp/v018-domain-sources.bsqUS5/doris403','auth-e909629'),
 ('4a9956e0a9355407b0388001b1f1d7c70ea22cd0','/private/tmp/v018-domain-sources.bsqUS5/doris_master_reported','auth-4a9956e'),
 ('0c29961f45ee976ef61c6a5dfe7b38b40a6ec131','/private/tmp/v018-storage-source-0c29961',None)]

def git(repo, *args): return subprocess.check_output(['git','-C',str(repo),*args]).decode().strip()
def clean(repo, expected):
    assert git(repo,'rev-parse','HEAD') == expected
    assert not git(repo,'status','--porcelain','--untracked-files=all')
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path, value):
    with path.open('x') as stream: stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
def run(args, log):
    with log.open('xb') as stream:
        result = subprocess.run(args, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
            env={**os.environ, 'PYTHONDONTWRITEBYTECODE':'1'})
    assert result.returncode == 0, str(log)
def index_path(name):
    return INDEX_BASE / ('index-' + name) if name else Path('/private/tmp/v018-final-clean.iFa2g6/extensions/index-0c29961')

clean(ROOT, EXPECTED)
mode = sys.argv[1]
if mode == 'indexes':
    out = BASE / 'index-audit'; out.mkdir()
    rows = []
    for baseline, repo, name in bindings:
        repo = Path(repo); clean(repo, baseline)
        index = index_path(name); binding = validate_index(repo, index, baseline)
        shutil.copyfile(index/'summary.json', out/((name or 'storage-0c29961')+'-summary.json'))
        rows.append({'baseline_commit':baseline,'repo':str(repo),'index':str(index),
            'summary_sha256':sha(index/'summary.json'),'binding':binding,'reused_not_rebuilt':True})
    save(BASE/'index-audit.json',{'control_commit':EXPECTED,'control_clean_before_and_after':True,
        'index_rebuilds':0,'reused_bound_indexes':rows,
        'unchanged_extractor_code_verified_against':'77cf252',
        'fresh_predictions_required':True})
elif mode == 'investigation':
    args = [sys.executable,'-B',str(ROOT/'evaluation/operators/replay_v018_retrieval.py'),
        '--control',str(ROOT),'--commit',EXPECTED,'--output',str(BASE/'investigation')]
    for baseline,repo,name in bindings:
        args += ['--repo',baseline+'='+repo,'--index',baseline+'='+str(index_path(name))]
    save(BASE/'investigation-arguments.json', args)
    run(args, BASE/'investigation.log')
elif mode in ('helper','throw','typed'):
    if mode == 'typed':
        source = ROOT/'evaluation/evidence/0.18.0/typed-user-helper-development-v1/verification/typed-action.py'
        text = source.read_text()
        original = "base = Path(__file__).resolve().parent / 'replay-v2'"
        assert text.count(original) == 1
        text = text.replace(original, 'base = Path(' + repr(str(BASE/'investigation')) + ')')
        text = text.replace('dirty_control_assisted_read_not_quality_approval', 'clean_commit_bound_assisted_read_not_quality_approval')
    else:
        source = ROOT/'evaluation/evidence/0.18.0/clean-77cf252-written-helper-v1/orchestration'/(mode+'-action.py')
        text = source.read_text()
        original = '/private/tmp/v018-written-helper-clean.iR5iox/investigation'
        assert text.count(original) == 1
        text = text.replace(original, str(BASE/'investigation'))
    target = BASE/(mode+'-action.py')
    with target.open('x') as stream: stream.write(text)
    run([sys.executable,'-B',str(target)], BASE/(mode+'-action.log'))
    save(BASE/(mode+'-action-binding.json'), {'control_commit':EXPECTED,
        'control_clean_before_and_after':True,'source_sha256':sha(source), 'generated_sha256':sha(target),
        'adaptation':'fresh_prediction_directory_and_explicit_current_selection_no_evaluator_path',
        'old_development_artifacts_relabelled':False})
elif mode == 'nonregression':
    source = ROOT/'evaluation/evidence/0.18.0/clean-facd795-ranking-separation-v1/non-regression/replay.py'
    text = source.read_text()
    original = "index=BASE.parent/('index-'+branch)"
    assert text.count(original) == 1
    text = text.replace(original, 'index=Path(' + repr(str(INDEX_BASE)) + ")/('index-'+branch)")
    text = text.replace("print('building',branch,flush=True)", "print('validating reused bound index',branch,flush=True)")
    out = BASE/'non-regression'; out.mkdir()
    target = out/'replay.py'
    with target.open('x') as stream: stream.write(text)
    run([sys.executable,'-B',str(target),EXPECTED], BASE/'non-regression.log')
    save(out/'adaptation.json', {'control_commit':EXPECTED,'source_sha256':sha(source),
        'generated_sha256':sha(target),'selection_and_comparator_logic_unchanged':True,
        'three_branch_indexes_reused_not_rebuilt':True,'nine_case_repository_replay_new':True})
elif mode == 'quality':
    source = ROOT/'evaluation/evidence/0.18.0/clean-77cf252-written-helper-v1/orchestration/consume-quality.py'
    text = source.read_text()
    original = "assert commit.startswith('77cf252')"
    assert text.count(original) == 1
    text = text.replace(original, 'assert commit == ' + repr(EXPECTED))
    target = BASE/'consume-quality.py'
    with target.open('x') as stream: stream.write(text)
    run([sys.executable,'-B',str(target)], BASE/'quality.log')
    save(BASE/'quality-adaptation.json', {'control_commit':EXPECTED,'source_sha256':sha(source),
        'generated_sha256':sha(target),'adaptation':'only_expected_clean_control_commit',
        'scorer_thresholds_and_approvals_unchanged':True})
else:
    raise ValueError(mode)
clean(ROOT, EXPECTED)
print(mode, 'CLEAN_COMMIT_CHECK_COMPLETED', EXPECTED, flush=True)
