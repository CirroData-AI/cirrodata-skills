"""Verify only the exported independent result; never open private labels."""
import datetime
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
EXPECTED_SHA = 'fe6011ca53295474ff62abb8ac5e372066a0f271088002eca7ca18a2de501c4c'
consumed = {}


def raw(path):
    assert not path.is_symlink() and path.resolve().is_relative_to(ROOT)
    assert path.is_file() and path.stat().st_size <= 4194304
    value = path.read_bytes()
    consumed[path] = hashlib.sha256(value).hexdigest()
    return value


def read(path):
    return json.loads(raw(path))


result_path = HERE / 'result.v1.json'
result = read(result_path)
assert consumed[result_path] == EXPECTED_SHA
digest, name = raw(HERE / 'result.v1.sha256').decode().strip().split()
assert digest == EXPECTED_SHA and name == 'result.v1.json'
template = read(HERE / 'result.template.json')
assert set(result) == set(template)
assert result['status'] == 'completed' and result['independent_review'] is True
assert result['reviewer'] == 'gaotianpeng'
assert result['private_answers_included'] is False and result['release_authorized'] is False
reviewed = datetime.datetime.fromisoformat(result['reviewed_at_utc'].replace('Z', '+00:00'))
assert reviewed.utcoffset() == datetime.timedelta(0)
assert reviewed <= datetime.datetime.now(datetime.timezone.utc)
for key in ('format', 'case_id', 'input_sha256', 'source_commit', 'source_tree',
            'private_labels_frozen_sha256', 'scoring_protocol'):
    assert result[key] == template[key], key
protocol = ROOT / result['scoring_protocol']['path']
raw(protocol)
assert consumed[protocol] == result['scoring_protocol']['sha256']
notice = read(ROOT / 'evaluation/validation-20261114-v1/review-notice-20261115-v1/developer-notice.v1.json')
assert result['private_labels_frozen_sha256'] == notice['labels_private_sha256']
execution = ROOT / 'evaluation/validation-20261114-v1/execution-20261115'
config = read(execution / 'execution-config.json')
input_path = execution / 'issue-62746.execution.json'
raw(input_path)
assert consumed[input_path] == result['input_sha256'] == config['input_sha256']
assert config['source']['commit'] == result['source_commit']
assert config['source']['tree'] == result['source_tree']
assert len(result['results']) == len(template['results']) == 3
rows = []
for row, expected in zip(result['results'], template['results']):
    assert set(row) == set(expected)
    for key in ('arm', 'control_commit', 'prediction'):
        assert row[key] == expected[key], key
    path = ROOT / row['prediction']['path']
    report = read(path)
    assert consumed[path] == row['prediction']['sha256']
    contract_path = path.parent / 'contract.json'
    contract = read(contract_path)
    assert report['input_sha256'] == consumed[contract_path]
    assert report['baseline_commit'] == contract['repository']['base_sha'] == result['source_commit']
    assert contract['evidence'][0]['sha256'] == result['input_sha256']
    assert report['automatic_mutation_authorized'] is False
    assert all(report[key] == [] for key in ('allowed_files', 'allowed_test_files', 'required_tests'))
    assert all(report['budget'][key] == value for key, value in config['budget'].items())
    pre = read(path.parent / 'pre-prediction.json')
    assert pre['control'] == row['control_commit']
    assert pre['input_sha256'] == result['input_sha256']
    assert pre['source']['commit'] == result['source_commit'] and pre['source']['tree'] == result['source_tree']
    scores = [row[key] for key in ('source_responsibility_hit', 'necessary_test_evidence_hit', 'complete_responsibility_hit')]
    assert all(type(value) is bool for value in scores) and scores == [False, False, False]
    assert row['unknown_reasons'] == []
    assert scores[2] == (scores[0] and scores[1])
    rows.append({'arm': row['arm'], 'control_commit': row['control_commit'],
                 'source_hit': False, 'test_evidence_hit': False, 'complete_hit': False, 'unknowns': 0})
assert all(hashlib.sha256(path.read_bytes()).hexdigest() == value for path, value in consumed.items())
output = {
    'format': 'validation-62746-result-consumption/v1', 'case_id': result['case_id'],
    'result_sha256': EXPECTED_SHA, 'status': 'verified_independent_all_arms_miss',
    'reviewer': result['reviewer'], 'reviewed_at_utc': result['reviewed_at_utc'],
    'identity_basis': 'explicit user confirmation and matching exported reviewer field; not a cryptographic signature',
    'frozen_input_source_protocol_label_and_report_bindings_verified': True,
    'private_label_files_opened': False, 'scores_recomputed_from_private_answers': False,
    'rows': rows, 'validation_denominator': 1, 'unknown_cases': 0,
    'complete_hits_by_arm': {row['arm']: 0 for row in rows},
    'scoring_scope': 'single frozen validation case; separate from original nine-case development metric',
    'formal_quality_inventory_modified': False, 'release_ready': False,
    'new_prediction_executed': False, 'new_behavior_development_authorized': False,
    'post_freeze_exposure': {
        'user_message_disclosed_duty_file_names': True,
        'names_not_copied_to_inputs_or_product': True,
        'future_unseen_or_tuning_use': False,
        'effect_on_frozen_predictions': 'none; predictions predate reviewer export and user disclosure'},
    'bindings': [{'path': str(path.relative_to(ROOT)), 'sha256': value}
                 for path, value in sorted(consumed.items())],
}
target = HERE / 'consumption.v1.json'
if target.exists():
    assert read(target) == output, 'different prior receipt; preserve it and use another version'
else:
    with target.open('x') as stream:
        stream.write(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'status': output['status'], 'arms': len(rows), 'unknowns': 0,
                  'result_sha256': EXPECTED_SHA}))
