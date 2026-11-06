"""Persist exact-control engineering replay separately from blocked human quality."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

from evaluation.operators.archive_v018_member_navigation import inventory


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def archive(source, output, expected):
    control = source / 'control'
    assert subprocess.check_output(['git', '-C', str(control), 'rev-parse', 'HEAD']).decode().strip() == expected
    assert not subprocess.check_output(['git', '-C', str(control), 'status', '--porcelain', '--untracked-files=all'])
    for phase in ('investigation', 'recovery', 'non-regression'):
        receipt = read(source / (phase + '-orchestration.json'))
        assert receipt['control_commit'] == expected and receipt['control_worktree_clean']
        for entry in receipt['entries']:
            assert entry['returncode'] == 0
            assert sha(source / entry['generated']) == entry['generated_sha256']
            assert sha(source / entry['log']) == entry['log_sha256']
    tests = (source / 'engineering-tests.log').read_text()
    count = re.search(r'^Ran (\d+) tests in [\d.]+s$', tests, re.M)
    assert count and re.search(r'^OK$', tests, re.M)
    quality = read(source / 'quality/quality.json')
    provenance = read(source / 'quality/provenance.json')
    assert provenance['control_commit'] == expected and provenance['control_worktree_clean']
    assert sha(source / 'quality/quality.json') == provenance['quality']['sha256']
    output.mkdir(parents=True, exist_ok=False)
    for phase in ('investigation', 'recovery', 'non-regression'):
        shutil.copytree(source / phase / 'evidence', output / phase)
    shutil.copytree(source / 'investigation/workspace', output / 'investigation/workspace')
    shutil.copytree(source / 'quality', output / 'quality')
    orchestration = output / 'orchestration'
    orchestration.mkdir()
    for receipt in sorted(source.glob('*-orchestration.json')):
        shutil.copyfile(receipt, orchestration / receipt.name)
    for phase in ('investigation', 'recovery', 'non-regression'):
        for item in sorted((source / phase).glob('*.log')):
            shutil.copyfile(item, orchestration / (phase + '-' + item.name))
        for item in sorted((source / phase).glob('*.py')):
            shutil.copyfile(item, orchestration / (phase + '-' + item.name))
    for name in ('drift-original-input.txt', 'controlled-drift.json'):
        shutil.copyfile(source / 'recovery' / name, output / 'recovery' / name)
    for name in ('engineering-tests.log', 'engineering-gates.log'):
        shutil.copyfile(source / name, orchestration / name)
    for name in ('replay_v018_exact_control.py', 'consume_v018_exact_quality.py', 'archive_v018_exact_control.py'):
        shutil.copyfile(Path(__file__).with_name(name), orchestration / name)
    comparison = read(output / 'investigation/comparison.json')
    assert comparison['comparison_control_commit'] == '6e08091309c420dc9c1dcead4729bb6a8f1fc50b'
    old = control / 'evaluation/evidence/0.18.0/clean-6e08091-v1/investigation'
    for row in comparison['cases']:
        assert sha(old / (row['case_id'] + '.report.json')) == row['old_report_sha256']
    cycles = read(output / 'investigation/generated-cycles.json')
    write(output / 'acceptance.json', {'control_commit': expected, 'control_worktree_clean': True,
        'tests': int(count.group(1)), 'investigations': len(comparison['cases']),
        'comparison_control_commit': comparison['comparison_control_commit'],
        'comparison_archive_report_hashes_verified': True,
        'action_cycles': len(cycles['cases']), 'real_source_recoveries': 2,
        'independent_responses': quality['independent_responses'],
        'structured_labels_verified': quality['structured_labels_verified'],
        'scored_cases': quality['scored_autonomous_cases'] + quality['scored_assisted_cases'],
        'quality_metrics_calculated': quality['quality_metrics_calculated'], 'quality_status': quality['status'],
        'runtime_executed': False, 'held_out_claim': False, 'automatic_mutation_authorized': False,
        'release_ready': False})
    (output / 'README.md').write_text('# 干净 ' + expected[:7] + ' 提交绑定回放\n\n'
        '17例调查、四次未审行动循环、两次辅助真实源码恢复（一次主动中断）、受控输入漂移拒收、\n'
        '九案例和三分支六项选择非回退、全量测试及静态门禁。所有调用使用准确干净控制面。\n'
        '仅归档源码调查恢复，未运行Doris或修复缺陷；人工处理自有死进程锁有明确留痕。\n'
        '质量消费与工程非回退分开：原质量对照仍为0d6317b，不以6e工程对照替代。\n'
        '缺失标签、两臂上下文和覆盖保持阻断，未添加批准、未声明held-out或发布就绪。\n'
        'orchestration保存原生成脚本、编排适配及日志；临时路径只是执行来源，不是持久证明唯一入口。\n')
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return consume(output)


def consume(output):
    count = inventory(output)
    acceptance = read(output / 'acceptance.json')
    expected = acceptance['control_commit']
    assert acceptance['control_worktree_clean'] and acceptance['comparison_archive_report_hashes_verified']
    assert not any(acceptance[k] for k in ('runtime_executed', 'held_out_claim', 'automatic_mutation_authorized', 'release_ready'))
    comparison = read(output / 'investigation/comparison.json')
    assert comparison['control_commit'] == expected
    assert comparison['comparison_control_commit'] == acceptance['comparison_control_commit']
    assert len(comparison['cases']) == acceptance['investigations'] == 17
    for row in comparison['cases']:
        report = output / 'investigation' / (row['case_id'] + '.report.json')
        assert sha(report) == row['new_report_sha256']
        assert all(row[k] for k in ('frozen_input_equal', 'query_equal', 'baseline_equal', 'initial_budget_limits_equal', 'permissions_empty'))
        value = read(report)
        assert not any(value[k] for k in ('allowed_files', 'allowed_test_files', 'required_tests', 'automatic_mutation_authorized'))
    nonreg = read(output / 'non-regression/summary.json')
    assert nonreg['control_commit'] == expected and nonreg['status'] == 'passed' and nonreg['rows'] == 6
    recovery = read(output / 'recovery/summary.json')
    assert recovery['control_commit'] == expected and len(recovery['cases']) == 2
    assert sum(c['active_interruption'] for c in recovery['cases']) == 1
    assert all(c['resumed_source_read_bytes'] < c['cold_source_read_bytes'] and c['identical_request_new_source_read_bytes'] == 0
        and c['original_report_preserved'] for c in recovery['cases'])
    drift = read(output / 'recovery/controlled-drift.json')
    assert drift['observed'] == 'rejected' and drift['history_and_read_ledger_unchanged']
    quality = read(output / 'quality/quality.json')
    assert quality['status'] == acceptance['quality_status']
    assert quality['structured_labels_verified'] == acceptance['structured_labels_verified']
    assert quality['independent_responses'] == acceptance['independent_responses']
    assert quality['scored_autonomous_cases'] + quality['scored_assisted_cases'] == acceptance['scored_cases']
    assert quality['quality_metrics_calculated'] == acceptance['quality_metrics_calculated']
    if not acceptance['scored_cases']:
        assert quality['status'] == 'blocked' and quality['original_metrics'] is None
        assert not quality['quality_metrics_calculated']
    provenance = read(output / 'quality/provenance.json')
    assert provenance['control_commit'] == expected and sha(output / 'quality/quality.json') == provenance['quality']['sha256']
    assert not provenance['new_human_approvals_created']
    return {'files': count, 'control_commit': expected, 'quality_status': quality['status'], 'release_ready': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('archive', 'consume'))
    parser.add_argument('--path', type=Path, required=True)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--expected')
    args = parser.parse_args()
    print(json.dumps(archive(args.source, args.path, args.expected) if args.mode == 'archive' else consume(args.path)))
