"""Freeze exact-control replay and blocked quality without changing any prediction."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
EXPECTED = '5d18efb224fcf1652fc15809dafbe90a014e0886'
COMPARISON = '3e39b40ec3c37d869ace945588f36f5889685ed4'
sys.path.insert(0, str(CONTROL))
from evaluation.operators.archive_v018_business_development import verify_inventory

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path): return json.loads(path.read_bytes())
def clean():
    assert subprocess.check_output(['git', '-C', str(CONTROL), 'rev-parse', 'HEAD']).decode().strip() == EXPECTED
    assert not subprocess.check_output(['git', '-C', str(CONTROL), 'status', '--porcelain', '--untracked-files=all'])
def write(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

def archive(output):
    clean()
    for phase in ('investigation', 'recovery', 'non-regression'):
        receipt = read(BASE / (phase + '-orchestration.json'))
        assert receipt['control_commit'] == EXPECTED and receipt['control_worktree_clean']
        assert receipt['orchestrator_sha256'] == sha(CONTROL / 'evaluation/operators/replay_v018_exact_control.py')
        for row in receipt['entries']:
            assert row['returncode'] == 0
            assert sha(BASE / row['generated']) == row['generated_sha256']
            assert sha(BASE / row['log']) == row['log_sha256']
        verify_inventory(BASE / phase / 'evidence')
    verify_inventory(BASE / 'semantic-assets/evidence')
    verify_inventory(BASE / 'quality')
    tests = (BASE / 'engineering-tests.log').read_text()
    count = re.search(r'^Ran (\d+) tests in [\d.]+s$', tests, re.M)
    assert count and int(count.group(1)) == 829 and re.search(r'^OK$', tests, re.M)
    gates = (BASE / 'engineering-gates.log').read_text()
    assert all(token in gates for token in ('Skill product valid:', 'Script version inventory valid: 48 scripts',
        'Localization debt gate valid:', 'Localization evaluation: evaluated', 'Findings: blocked=0, error=0'))
    assert not (BASE / 'compile.log').read_bytes()
    comparison = read(BASE / 'investigation/evidence/comparison.json')
    assert comparison['control_commit'] == EXPECTED and comparison['comparison_control_commit'] == COMPARISON
    assert len(comparison['cases']) == 17
    for row in comparison['cases']:
        old = CONTROL / 'evaluation/evidence/0.18.0/clean-3e39b40-v1/investigation' / (row['case_id'] + '.report.json')
        assert sha(old) == row['old_report_sha256']
        assert all(row[k] for k in ('frozen_input_equal', 'query_equal', 'baseline_equal', 'initial_budget_limits_equal', 'permissions_empty'))
    quality = read(BASE / 'quality/quality.json')
    assert quality['status'] == 'blocked' and not quality['release_ready']
    assert quality['independent_responses'] == 13 and quality['structured_labels_verified'] == 6
    assert not quality['quality_metrics_calculated']
    assert quality['scored_autonomous_cases'] == quality['scored_assisted_cases'] == 0
    nonreg = read(BASE / 'non-regression/evidence/summary.json')
    assert nonreg['status'] == 'passed' and nonreg['rows'] == 6 and nonreg['comparison_control_commit'] == COMPARISON
    nine = read(BASE / 'non-regression/evidence/nine-case-replay.json')
    assert nine['status'] == 'passed' and nine['control_plane']['worktree_clean'] and len(nine['cases']) == 9
    output.mkdir(parents=True, exist_ok=False)
    for phase in ('investigation', 'recovery', 'non-regression', 'semantic-assets'):
        shutil.copytree(BASE / phase / 'evidence', output / phase)
    shutil.copytree(BASE / 'investigation/workspace', output / 'investigation/workspace')
    shutil.copytree(BASE / 'semantic-assets/workspace', output / 'semantic-assets/workspace')
    for kind in ('runs', 'predictions'):
        shutil.copytree(BASE / 'non-regression/nine-case-workspace' / kind, output / 'non-regression/workspace' / kind)
    shutil.copytree(BASE / 'quality', output / 'quality')
    review = output / 'review'
    review.mkdir()
    diagnostics = read(BASE / 'quality/necessary-path-diagnostics.json')
    ready_ids = {row['case_id'] for row in diagnostics['cases']}
    context_work = read(BASE / 'quality/context-review-work.json')
    write(review / 'context-supplement.json', {
        'status': 'pending_precise_new_context_review_not_source_role_reapproval',
        'control_commit': EXPECTED, 'source_work_sha256': sha(BASE / 'quality/context-review-work.json'),
        'cases': [row for row in context_work['cases'] if row['case_id'] in ready_ids],
        'classification_options': ['relevant_context', 'read_only_context', 'unrelated_context',
            'responsibility_revision_required', 'insufficient_evidence'],
        'new_extended_payload_requires_exact_confirmation': True,
        'original_source_approval_not_revoked_or_repurposed': True,
        'other_attempts_retained_in_quality_denominator': True,
        'other_source_independence_or_baseline_gaps_not_solved_by_context_classification': True,
        'human_approval': None, 'quality_pass_claim': False})
    form = ['# 新增上下文分类补充表（待审，不是批准）', '',
        '本表只补新上下文，不撤销或重做已有精确源码职责批准；也不表示Doris运行定位成功。',
        '原始工作单SHA256：`' + sha(BASE / 'quality/context-review-work.json') + '`。',
        '请审查者本人核对准确基线源码，在分类/依据栏填写；允许“证据不足”或提出职责修订。',
        '可选分类：相关上下文／只读上下文／无关／需修订职责组／证据不足。',
        '本次先形成待确认扩展payload，之后仍需本人对精确哈希确认，不能沿用旧批准哈希替新字段签名。',
        '没有填写的字段保持待审；不要将Agent代填草案作为本人确认。', '',
        '本人姓名：', '新增定位／规则参与及预测排名接触情况：', '日期：', '']
    for row in context_work['cases']:
        if row['case_id'] not in ready_ids: continue
        cid = row['case_id']
        current = read(BASE / 'investigation/evidence' / (cid + '.report.json'))
        form += ['## ' + cid, '', '准确源码基线：`' + current['baseline_commit'] + '`。',
            '原职责批准payload：`' + row['existing_source_label_approval']['approved_payload_sha256'] + '`（保持不变）。',
            '', '| 路径 | 当前候选Git blob（缺省须另查准确tree） | 分类 | 源码依据／限制 |',
            '| --- | --- | --- | --- |']
        for item in row['new_classification_rows']:
            form += ['| `' + item['path'] + '` | `' + (item['candidate_blob_id'] or '原侧上下文，见准确Git tree') + '` | 待审 | 待填 |']
        form += ['', '本例结论／需修订之处：', '']
    (review / 'review-form.md').write_text('\n'.join(form) + '\n')
    orchestration = output / 'orchestration'
    orchestration.mkdir()
    for path in sorted(BASE.glob('*.py')):
        shutil.copyfile(path, orchestration / path.name)
    for path in sorted(BASE.glob('*.log')):
        shutil.copyfile(path, orchestration / path.name)
    for path in sorted(BASE.glob('*-adapter.json')) + sorted(BASE.glob('*-orchestration.json')):
        shutil.copyfile(path, orchestration / path.name)
    for phase in ('investigation', 'recovery', 'non-regression'):
        for path in sorted((BASE / phase).glob('*.py')) + sorted((BASE / phase).glob('*.log')):
            shutil.copyfile(path, orchestration / (phase + '-' + path.name))
    for name in ('drift-original-input.txt', 'controlled-drift.json'):
        shutil.copyfile(BASE / 'recovery' / name, output / 'recovery' / name)
    shutil.copytree(BASE / 'recovery/drift-workspace', output / 'recovery/controlled-drift-workspace')
    shutil.copyfile(BASE / 'localization-baseline.json', orchestration / 'localization-baseline.json')
    extra = BASE / 'nine-case-vs-3e39b40.json'
    assert read(extra)['status'] == 'passed'
    shutil.copyfile(extra, output / 'non-regression/nine-case-vs-3e39b40.json')
    shutil.copyfile(BASE / 'no-repo/validation-report.md', orchestration / 'no-repo-validation.md')
    # Export exact baseline/candidate/source-review references as digest-addressed
    # bytes. Re-scoring human/source authority still requires the exact control
    # checkout and accurate Doris Git baselines, not guessed temporary paths.
    material = output / 'quality/bound-material'
    material.mkdir()
    bindings = []
    def collect(value):
        if isinstance(value, dict):
            if set(value) == {'path', 'sha256'}:
                path = BASE / value['path']
                assert path.is_file() and sha(path) == value['sha256']
                target = material / value['sha256']
                if not target.exists(): shutil.copyfile(path, target)
                bindings.append({'original_relative_path': value['path'], 'sha256': value['sha256'],
                    'archive_path': str(target.relative_to(output)), 'size_bytes': target.stat().st_size})
            else:
                for item in value.values(): collect(item)
        elif isinstance(value, list):
            for item in value: collect(item)
    for name in ('baseline.json', 'candidate.json', 'provenance.json'):
        collect(read(BASE / 'quality' / name))
    collect({'path': 'control/evaluation/global-investigation-v1/thresholds-v1.json',
        'sha256': sha(CONTROL / 'evaluation/global-investigation-v1/thresholds-v1.json')})
    collect({'path': 'control/evaluation/global-investigation-v1/input-lock.json',
        'sha256': sha(CONTROL / 'evaluation/global-investigation-v1/input-lock.json')})
    write(output / 'quality/portable-bindings.json', {'control_commit': EXPECTED, 'files': bindings,
        'requires_exact_control_for_human_review_reconsumption': True,
        'requires_accurate_doris_git_baselines': True, 'original_prediction_bytes_unchanged': True})
    write(output / 'acceptance.json', {'control_commit': EXPECTED, 'control_worktree_clean': True,
        'comparison_control_commit': COMPARISON, 'tests': int(count.group(1)), 'investigations': 17,
        'supplemental_non_defect_semantic_assets': 2, 'unreviewed_action_cycles': 4,
        'assisted_real_source_recoveries': 2, 'active_interruption_scenarios': 1,
        'controlled_input_drift_rejected': True, 'nine_case_repository_non_regression': 'passed',
        'cross_branch_fe_be_checks': 6, 'cross_branch_status': nonreg['status'],
        'independent_responses': 13, 'source_labels_verified': 6, 'coverage_approvals_preserved': 5,
        'scored_cases_on_new_candidate': 0, 'quality_status': quality['status'],
        'quality_metrics_calculated': False, 'engineering_acceptance': 'passed',
        'new_context_independently_classified': False, 'original_thresholds_unchanged': True,
        'runtime_executed': False, 'held_out_claim': False, 'release_ready': False,
        'automatic_mutation_authorized': False})
    clean()
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return verify(output)

def verify(output):
    members = verify_inventory(output)
    acceptance = read(output / 'acceptance.json')
    assert acceptance['control_commit'] == EXPECTED and acceptance['control_worktree_clean']
    assert acceptance['engineering_acceptance'] == 'passed' and not acceptance['release_ready']
    cycles = read(output / 'investigation/generated-cycles.json')
    assert cycles['control_commit'] == EXPECTED and len(cycles['cases']) == 4
    for row in cycles['cases']:
        assert row['status'] == 'assessed_unreviewed' and not row['root_cause_confirmed']
    comparison = read(output / 'investigation/comparison.json')
    for row in comparison['cases']:
        report = output / 'investigation' / (row['case_id'] + '.report.json')
        assert sha(report) == row['new_report_sha256']
        value = read(report)
        assert not any(value[k] for k in ('allowed_files', 'allowed_test_files', 'required_tests', 'automatic_mutation_authorized'))
    recovery = read(output / 'recovery/summary.json')
    assert len(recovery['cases']) == 2 and sum(row['active_interruption'] for row in recovery['cases']) == 1
    assert all(row['resumed_source_read_bytes'] < row['cold_source_read_bytes']
        and row['identical_request_new_source_read_bytes'] == 0 and row['original_report_preserved'] for row in recovery['cases'])
    assert read(output / 'recovery/controlled-drift.json')['history_and_read_ledger_unchanged']
    semantic = read(output / 'semantic-assets/summary.json')
    assert len(semantic['cases']) == 2 and semantic['control_commit'] == EXPECTED
    assert all(row['same_input_query_baseline_source_budgets'] and row['permissions_empty']
        and not row['eligible_for_original_real_case_gate'] for row in semantic['cases'])
    quality = read(output / 'quality/quality.json')
    assert quality['status'] == 'blocked' and quality['structured_labels_verified'] == 6
    assert quality['scored_autonomous_cases'] == quality['scored_assisted_cases'] == 0
    assert quality['original_metrics'] is None and not quality['quality_metrics_calculated']
    provenance = read(output / 'quality/provenance.json')
    assert provenance['control_commit'] == EXPECTED and provenance['quality']['sha256'] == sha(output / 'quality/quality.json')
    for row in read(output / 'quality/portable-bindings.json')['files']:
        assert sha(output / row['archive_path']) == row['sha256']
    for branch in ('branch-3.1', 'branch-4.0', 'branch-4.1'):
        for family in ('fe', 'be'):
            row = read(output / 'non-regression' / (branch + '-' + family + '.json'))
            assert all(row[k] for k in ('core_selection_same', 'diagnostics_same', 'companions_same', 'budget_same'))
    return {'members': members, 'inventory_sha256': sha(output / 'inventory.json'),
        'control_commit': EXPECTED, 'engineering': 'passed', 'quality': 'blocked', 'release_ready': False}

if __name__ == '__main__':
    print(json.dumps(archive(Path(sys.argv[1]))))
