"""Persist revised navigation probes without promoting them to formal quality."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open('x') as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def verify_inventory(root):
    rows = read(root / 'inventory.json')['files']
    expected = {row['path'] for row in rows}
    actual = {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p != root / 'inventory.json'}
    if len(expected) != len(rows) or actual != expected:
        raise ValueError('archive members differ from inventory')
    for row in rows:
        path = root / row['path']
        if path.stat().st_size != row['size_bytes'] or sha(path) != row['sha256']:
            raise ValueError('archive member digest mismatch: ' + row['path'])
    return len(rows)


def diagnose(report, label):
    parents = []
    for row in report['files']:
        parent = row['path'].rpartition('/')[0]
        if row['kind'] == 'source' and parent not in parents:
            parents.append(parent)
    top = {r['path'] for r in report['files'] if r['kind'] == 'source'
        and r['path'].rpartition('/')[0] in parents[:5]}
    alternatives = [set(g['required_files'] + g['required_companions']) for g in label['responsibility_groups']]
    classified = set(label['unrelated_paths'] + label['relevant_context_paths'])
    for group in label['responsibility_groups']:
        classified.update(group['required_files'] + group['required_companions'] + group['read_only_context'])
    return {'complete_necessary_group_in_top5_parent_proxies': any(group <= top for group in alternatives),
        'necessary_paths_present': sorted(set.union(*alternatives) & top),
        'necessary_paths_missing': sorted(set.union(*alternatives) - top),
        'new_context_needing_classification': sorted({r['path'] for r in report['files']} - classified),
        'unrelated_context_rate': None, 'formal_quality_result': False}


def archive(output, versions, logs):
    for path in logs:
        if not path.is_file():
            raise ValueError('missing input log before archive creation: ' + str(path))
    output.mkdir(parents=True, exist_ok=False)
    for source in versions:
        verify_inventory(source)
        shutil.copytree(source, output / source.name)
    latest = versions[-1]
    summary = read(latest / 'summary.json')
    assert len(summary['cases']) == 19 and not summary['quality_metrics_calculated']
    assert all(row['permissions_empty'] and row['initial_source_budgets_equal'] for row in summary['cases'])
    # Labels are read only AFTER every prediction has already been sealed.
    label_path = ROOT / 'evaluation/global-investigation-labels-v4/review-submissions/2026-11-06-personal-import-v2/structured-labels.json'
    labels = read(label_path)
    coverage_path = ROOT / 'evaluation/global-investigation-labels-v4/review-submissions/2026-11-06-coverage-approved-v1/coverage.json'
    covered = {row['case_id'] for row in read(coverage_path)['cases']}
    diagnostics = []
    for label in labels['cases']:
        cid = label['case_id']
        if cid not in covered:
            continue
        assert label['human_approval']
        reports = {}
        for version in versions:
            path = output / version.name / 'reports' / (cid + '.json')
            report = read(path)
            assert not any(report[k] for k in ('allowed_files', 'allowed_test_files', 'required_tests'))
            reports[version.name] = diagnose(report, label)
        diagnostics.append({'case_id': cid, 'development_versions': reports})
    write(output / 'post-freeze-necessary-path-diagnostics.json', {
        'labels_sha256': sha(label_path), 'coverage_sha256': sha(coverage_path), 'cases': diagnostics,
        'labels_used_during_prediction': False, 'aggregate_recall_calculated': False,
        'unreviewed_new_context_is_not_assumed_relevant': True,
        'clean_commit_acceptance': False, 'held_out_claim': False})
    logdir = output / 'logs'
    logdir.mkdir()
    for path in logs:
        shutil.copyfile(path, logdir / path.name)
    shutil.copyfile(Path(__file__), output / Path(__file__).name)
    shutil.copytree(ROOT / 'evaluation/global-investigation-v3', output / 'semantic-assets')
    write(output / 'limitations.json', {
        'status': 'dirty_control_development_evidence_not_release_acceptance',
        'original_17_predictions_unchanged': True, 'new_semantic_assets': 2,
        'new_assets_are_reproduced_defects': False, 'new_assets_count_toward_original_real_case_gate': False,
        'v1_asset_current_reports_have_control_root_binding_gap': True,
        'v1_and_v2_source_unchanged_boolean_not_a_standalone_before_after_receipt': True,
        'v4_verifies_exact_clean_source_HEAD_before_and_after': True,
        'old_formal_quality_not_replaced': True, 'aggregate_quality_calculated': False,
        'runtime_dispatch_or_protocol_data_flow_proven': False, 'runtime_executed': False,
        'automatic_mutation_authorized': False, 'release_ready': False})
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--version', type=Path, action='append', required=True)
    parser.add_argument('--log', type=Path, action='append', default=[])
    args = parser.parse_args()
    print(json.dumps(archive(args.output, args.version, args.log)))
