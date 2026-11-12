"""Dirty-control, label-free development probe; never formal quality approval."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import yaml

from cirrodata_skills.index_binding import validate_index
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.qualification import validate_document
from cirrodata_skills.repair_cycle_bootstrap import create_contract, atomic_write

ROOT = Path(__file__).resolve().parents[2]
SOURCES = tuple('cirrodata_skills/' + name + '.py' for name in (
    'java_written_types', 'java_entry_navigation', 'business_navigation',
    'deferred_source_navigation', 'helper_call_evidence', 'test_helper_clues',
    'localization_investigation', 'java_inherited_calls', 'helper_fragment_review',
    'investigation_feedback', 'java_navigation', 'java_local_calls', 'java_state_navigation',
    'groovy_body_navigation', 'relation_index'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args]).decode().strip()


def probe(output, mappings, prior_reports):
    output.mkdir(parents=True, exist_ok=False)
    before = {path: sha(ROOT / path) for path in SOURCES}
    bindings = {baseline: validate_index(repo, index, baseline)
                for baseline, (repo, index) in mappings.items()}
    for baseline, (repo, _) in mappings.items():
        assert git(repo, 'rev-parse', 'HEAD') == baseline
        assert not git(repo, 'status', '--porcelain', '--untracked-files=all')
    for path in SOURCES:
        target = output / 'source-snapshot' / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, target)
    cases = []
    for name in ('global-investigation-v1', 'global-investigation-v2'):
        base = ROOT / 'evaluation' / name
        cases.extend({**row, 'input_path': base / row['input']}
                     for row in json.loads((base / 'input-lock.json').read_bytes())['cases'])
    packet = ROOT / 'evaluation/global-investigation-labels-v4'
    cases.extend({**row, 'input_path': packet / row['input']['path'], 'sha256': row['input']['sha256']}
                 for row in json.loads((packet / 'extension-inventory-v1.json').read_bytes())['cases'])
    assert len(cases) == 20 and len({r['case_id'] for r in cases}) == 20
    results = []
    for row in cases:
        cid, baseline = row['case_id'], row['baseline_commit']
        assert sha(row['input_path']) == row['sha256']
        repo, index = mappings[baseline]
        target = output / 'workspace/inputs' / cid / row['input_path'].name
        target.parent.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(row['input_path'], target)
        contract = create_contract(workspace_value=str(output / 'workspace'), run_id=cid,
            repo_value=str(repo), base_ref=baseline, query=yaml.safe_load(target.read_bytes())['description'],
            evidence_values=[str(target)], control_root_value=str(ROOT))
        report = investigate_run(output / 'workspace', cid, relation_index=index, control_root=ROOT)
        path = output / 'reports' / (cid + '.report.json')
        atomic_write(path, report)
        validate_document(ROOT, path, 'localization-investigation-v2.schema.json')
        assert report['allowed_files'] == report['allowed_test_files'] == report['required_tests'] == []
        assert not report['automatic_mutation_authorized']
        assert report['budget']['inspected_bytes'] <= 262144
        assert report['budget']['total_search_probes'] <= 12
        results.append({'case_id': cid, 'baseline_commit': baseline, 'input_sha256': row['sha256'],
                        'report_sha256': sha(path), 'contract_sha256': sha(Path(contract))})
        print(cid, 'DEVELOPMENT_REPORT_FROZEN', flush=True)
    # Only compare after every prediction is frozen; never read evaluator labels.
    for row in results:
        cid = row['case_id']
        current = json.loads((output / 'reports' / (cid + '.report.json')).read_bytes())
        old_path = prior_reports / (cid + '.report.json')
        old = json.loads(old_path.read_bytes())
        assert old['baseline_commit'] == row['baseline_commit']
        for key in ('max_files', 'max_terms', 'max_inspected_files', 'max_blob_bytes', 'max_source_bytes'):
            assert old['budget'][key] == current['budget'][key]
        old_paths = [r['path'] for r in old['files']]
        new_paths = [r['path'] for r in current['files']]
        entries = current['budget']['business_navigation']['entry_method_evidence']
        questions = current['budget']['hypothesis_schedule']['query_proposals']
        row.update(prior_report_sha256=sha(old_path), path_order_same=old_paths == new_paths,
            paths_added=sorted(set(new_paths) - set(old_paths)), paths_removed=sorted(set(old_paths) - set(new_paths)),
            prior_source_bytes=old['budget']['inspected_bytes'], source_bytes=current['budget']['inspected_bytes'],
            signature_user_candidates=sum(len(e.get('signature_user_candidates', [])) for e in entries),
            inherited_call_candidates=sum(len(e.get('inherited_call_candidates', [])) for e in entries),
            inherited_parent_questions=[q for q in questions if q.get('written_dependency', {}).get('inherited_call_candidates')],
            state_peer_candidates=sum(len(e.get('state_peer_candidates', [])) for e in entries),
            state_peer_questions=[q for q in questions if q.get('written_dependency', {}).get('state_relation_evidence')],
            typed_user_questions=[q for q in questions if q.get('written_dependency', {}).get('type_reference_evidence')],
            test_helper_candidates=current['budget'].get('unreviewed_sql_helper_tests', []))
    assert before == {path: sha(ROOT / path) for path in SOURCES}
    for baseline, (repo, index) in mappings.items():
        assert validate_index(repo, index, baseline) == bindings[baseline]
        assert git(repo, 'rev-parse', 'HEAD') == baseline
        assert not git(repo, 'status', '--porcelain', '--untracked-files=all')
    atomic_write(output / 'summary.json', {'status': 'dirty_control_development_not_formal_acceptance',
        'control_head': git(ROOT, 'rev-parse', 'HEAD'), 'product_source_sha256': before,
        'index_bindings': bindings, 'cases': results, 'permissions_empty': True,
        'old_predictions_overwritten': False, 'labels_consumed': False, 'human_approvals_added': 0,
        'quality_metrics_calculated': False, 'runtime_executed': False, 'release_ready': False})
    shutil.copyfile(Path(__file__), output / 'operator.py')
    atomic_write(output / 'inventory.json', {'files': [
        {'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
        for p in sorted(output.rglob('*')) if p.is_file()]})
    print('DEVELOPMENT_FROZEN', sha(output / 'inventory.json'), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--prior-reports', type=Path, required=True)
    parser.add_argument('--source-index', action='append', required=True, help='commit=checkout=index')
    args = parser.parse_args()
    mappings = {}
    for value in args.source_index:
        baseline, repo, index = value.split('=', 2)
        if baseline in mappings:
            raise ValueError('duplicate baseline')
        mappings[baseline] = (Path(repo), Path(index))
    probe(args.output, mappings, args.prior_reports)
