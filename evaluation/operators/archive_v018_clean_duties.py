"""Freeze exact 6e08091 engineering replay; never infer independent quality."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

EXPECTED = '6e08091309c420dc9c1dcead4729bb6a8f1fc50b'
COMPARISON = '570fb18e2773670f1571e36881f4a88e58ac364b'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def archive(source, output):
    control = source / 'control'
    assert subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip() == EXPECTED
    assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all'])
    for phase in ('investigation', 'recovery', 'non-regression'):
        receipt = json.loads((source / (phase + '-orchestration.json')).read_bytes())
        assert receipt['control_commit'] == EXPECTED and all(r['returncode'] == 0 for r in receipt['entries'])
    quality = json.loads((source / 'quality/quality.json').read_bytes())
    assert quality['status'] == 'blocked' and quality['structured_labels_verified'] == 1
    assert not quality['quality_metrics_calculated'] and quality['original_metrics'] is None
    tests = (source / 'engineering-tests.log').read_text()
    assert re.search(r'^Ran 774 tests in [\d.]+s$', tests, re.M) and re.search(r'^OK$', tests, re.M)
    output.mkdir(parents=True, exist_ok=False)
    for phase in ('investigation', 'recovery', 'non-regression'):
        shutil.copytree(source / phase / 'evidence', output / phase)
    shutil.copytree(source / 'investigation/workspace', output / 'investigation/workspace')
    shutil.copytree(source / 'quality', output / 'quality')
    orchestration = output / 'orchestration'
    orchestration.mkdir()
    for path in sorted(source.glob('*-orchestration.json')):
        shutil.copyfile(path, orchestration / path.name)
    for phase in ('investigation', 'recovery', 'non-regression'):
        for path in sorted((source / phase).glob('*.log')):
            shutil.copyfile(path, orchestration / (phase + '-' + path.name))
    shutil.copyfile(source / 'replay.py', orchestration / 'replay-adapter.py')
    for name in ('drift.py', 'drift-original-input.txt', 'controlled-drift.json'):
        shutil.copyfile(source / 'recovery' / name, output / 'recovery' / name)
    for name in ('engineering-tests.log', 'engineering-gates.log'):
        shutil.copyfile(source / name, orchestration / name)
    comparison = json.loads((output / 'investigation/comparison.json').read_bytes())
    original = control / 'evaluation/evidence/0.18.0/clean-570fb18-v1/investigation'
    for case in comparison['cases']:
        assert sha(original / (case['case_id'] + '.report.json')) == case['old_report_sha256']
        assert sha(output / 'investigation' / (case['case_id'] + '.report.json')) == case['new_report_sha256']
    # An adapter typo changed only the descriptive comparison commit string.
    # Keep the generated report/logs intact and append an explicit correction
    # backed by the actual archived reports and their exact hashes.
    write(output / 'comparison-provenance-correction.json', {
        'original_report_sha256': sha(output / 'investigation/comparison.json'),
        'declared_comparison_commit': comparison['comparison_control_commit'],
        'actual_comparison_commit': COMPARISON,
        'actual_source_archive': 'evaluation/evidence/0.18.0/clean-570fb18-v1/investigation',
        'all_seventeen_original_report_hashes_verified': True,
        'report_bytes_modified': False,
        'reason': 'Adapter descriptive commit literal mistyped; actual report path and all report hashes were correct.'})
    write(output / 'acceptance.json', {'control_commit': EXPECTED, 'control_worktree_clean': True,
        'tests': 774, 'investigations': 17, 'action_cycles': 4, 'real_source_recoveries': 2,
        'independent_responses': 11, 'structured_labels_verified': 1, 'scored_cases': 0,
        'quality_metrics_calculated': False, 'quality_status': 'blocked',
        'runtime_executed': False, 'held_out_claim': False,
        'automatic_mutation_authorized': False, 'release_ready': False})
    shutil.copyfile(Path(__file__), orchestration / 'archive.py')
    (output / 'README.md').write_text('# 干净 6e08091 工程回放\n\n'
        '17例、四次未审行动循环、两次辅助真实源码恢复（一次主动中断）、输入漂移拒收、\n'
        '九案例及三分支六项选择非回退、774项测试归档。恢复包含明确留痕的自有死进程锁人工处理。\n'
        '质量消费使用已有单例精确批准：11独立回应、1结构化标签、0可评分，仍 blocked。\n'
        '比较提交描述的编排笔误保留，追加 correction 绑定实际570fb18原报告及全部哈希；不改写原报告。\n'
        '无 Doris 运行、held-out 或发布声明；后续未提交开发不能复用本包为其提交绑定证明。\n')
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return consume(output)


def consume(output):
    from evaluation.operators.archive_v018_member_navigation import inventory
    count = inventory(output)
    acceptance = json.loads((output / 'acceptance.json').read_bytes())
    assert acceptance['control_commit'] == EXPECTED and acceptance['tests'] == 774
    assert not any(acceptance[k] for k in ('runtime_executed', 'held_out_claim',
        'quality_metrics_calculated', 'automatic_mutation_authorized', 'release_ready'))
    comparison = json.loads((output / 'investigation/comparison.json').read_bytes())
    correction = json.loads((output / 'comparison-provenance-correction.json').read_bytes())
    assert sha(output / 'investigation/comparison.json') == correction['original_report_sha256']
    assert correction['actual_comparison_commit'] == COMPARISON
    assert correction['declared_comparison_commit'] == comparison['comparison_control_commit']
    assert not correction['report_bytes_modified'] and correction['all_seventeen_original_report_hashes_verified']
    assert len(comparison['cases']) == 17
    for case in comparison['cases']:
        report = output / 'investigation' / (case['case_id'] + '.report.json')
        assert sha(report) == case['new_report_sha256']
        value = json.loads(report.read_bytes())
        assert not any(value[k] for k in ('allowed_files', 'allowed_test_files', 'required_tests',
                                         'automatic_mutation_authorized'))
        assert case['initial_budget_limits_equal'] and case['permissions_empty']
    nonreg = json.loads((output / 'non-regression/summary.json').read_bytes())
    assert nonreg['status'] == 'passed' and nonreg['rows'] == 6
    quality = json.loads((output / 'quality/quality.json').read_bytes())
    assert quality['status'] == 'blocked' and quality['structured_labels_verified'] == 1
    assert not quality['quality_metrics_calculated'] and quality['original_metrics'] is None
    recovery = json.loads((output / 'recovery/summary.json').read_bytes())
    assert len(recovery['cases']) == 2
    assert sum(c['active_interruption'] for c in recovery['cases']) == 1
    assert all(c['resumed_source_read_bytes'] < c['cold_source_read_bytes'] for c in recovery['cases'])
    return {'files': count, 'control_commit': EXPECTED, 'quality_status': 'blocked', 'release_ready': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('archive', 'consume'))
    parser.add_argument('--path', type=Path, required=True)
    parser.add_argument('--source', type=Path)
    args = parser.parse_args()
    print(json.dumps(archive(args.source, args.path) if args.mode == 'archive' else consume(args.path)))
