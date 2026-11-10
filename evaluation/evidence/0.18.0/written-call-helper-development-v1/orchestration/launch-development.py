"""Adapt a frozen twenty-case operator explicitly as dirty-control development."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
base = Path(__file__).resolve().parent
source = root / 'evaluation/operators/replay_v018_retrieval.py'
raw = source.read_text()
old = '''        if row['cohort'] == 'historical_extension':
            prior = control / 'evaluation/evidence/0.18.0/clean-98c83ab-extensions-v1/committed-arms/reports' / (cid + '.json')
        else:
            prior = control / 'evaluation/evidence/0.18.0/clean-98c83ab-v1/investigation' / (cid + '.report.json')'''
assert old in raw
raw = raw.replace(old, "        prior = control / 'evaluation/evidence/0.18.0/clean-facd795-ranking-separation-v1/investigation/reports' / (cid + '.report.json')")
assert raw.count('clean(control, args.commit)') == 2
raw = raw.replace('clean(control, args.commit)', 'development_control(control, args.commit)')
raw = raw.replace("'control_clean_before_and_after': True", "'control_clean_before_and_after': False, 'control_dirty_expected': True, 'implementation_sha256': implementation_binding")
raw = raw.replace("'committed_read_only_development_replay'", "'dirty_control_development_not_formal_acceptance'")
insertion = '''
def implementation(root):
    return {str(path.relative_to(root)): sha(path) for directory in ('cirrodata_skills', 'scripts', 'tests')
            for path in sorted((root / directory).glob('*.py'))}
implementation_binding = implementation(Path(%r))
def development_control(path, expected):
    if git(path, 'rev-parse', 'HEAD') != expected or implementation(path) != implementation_binding:
        raise ValueError('development implementation changed during replay')
    if not git(path, 'status', '--porcelain', '--untracked-files=all'):
        raise ValueError('this operator is explicitly dirty-control development')

''' % str(root)
assert '\ndef main():' in raw
raw = raw.replace('\ndef main():', insertion + '\ndef main():')
operator = base / 'development-operator.py'
with operator.open('x') as handle:
    handle.write(raw)
prior = json.loads(Path('/private/tmp/v018-ranking-clean-facd795/launch-arguments.json').read_bytes())
args = prior[:]
args[2] = str(operator)
args[args.index('--commit') + 1] = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD']).decode().strip()
args[args.index('--output') + 1] = str(base / 'investigation')
for index, item in enumerate(args):
    if item.startswith('e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c=') and args[index - 1] == '--index':
        args[index] = item.split('=')[0] + '=' + str(base / 'index-e909629')
    if item.startswith('4a9956e0a9355407b0388001b1f1d7c70ea22cd0=') and args[index - 1] == '--index':
        args[index] = item.split('=')[0] + '=' + str(base / 'index-4a9956e')
    if item.startswith('5dbec55b399c2c4323f565bb2c6745cacb574416=') and args[index - 1] == '--index':
        args[index] = item.split('=')[0] + '=/private/tmp/v018-ranking-clean-facd795/index-branch-4.1'
with (base / 'adaptation.json').open('x') as handle:
    json.dump({'classification': 'development_only', 'source_operator_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
               'operator_sha256': hashlib.sha256(operator.read_bytes()).hexdigest(), 'args': args,
               'two_auth_indexes_freshly_rebuilt': True, 'old_predictions_overwritten': False,
               'clean_acceptance_claim': False}, handle, indent=2)
raise SystemExit(subprocess.call(args))
