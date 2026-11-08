"""Versioned dirty-control investigation probe; no labels, execution or authority."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import yaml

from cirrodata_skills.index_binding import validate_index
from cirrodata_skills.localization_investigation import investigate_run
from cirrodata_skills.qualification import validate_document
from cirrodata_skills.repair_cycle_bootstrap import create_contract


ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    with path.open('x') as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def probe(output, specifications):
    output.mkdir(parents=True, exist_ok=False)
    sources = sorted((ROOT / 'cirrodata_skills').glob('*.py')) + [
        ROOT / 'knowledge-map/investigation-semantics.yaml',
        ROOT / 'schemas/localization-investigation.schema.json',
        ROOT / 'schemas/localization-investigation-v2.schema.json', Path(__file__)]
    hashes = {str(p.relative_to(ROOT)): sha(p) for p in sources}
    for path in sources:
        target = output / 'source-snapshot' / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    rows = []
    for source, repo, index, comparison in specifications:
        value = yaml.safe_load(source.read_bytes())
        cid = value['case_id']
        old = json.loads(comparison.read_bytes())
        baseline = old['baseline_commit']
        binding = validate_index(repo, index, baseline)
        workspace = output / 'workspace'
        target = workspace / 'inputs' / cid / 'input.yaml'
        target.parent.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(source, target)
        contract = create_contract(workspace_value=str(workspace), run_id=cid, repo_value=str(repo),
            base_ref=baseline, query=value['description'], evidence_values=[str(target)],
            control_root_value=str(ROOT))
        report = investigate_run(workspace, cid, relation_index=index, control_root=ROOT)
        path = target.parent / 'report.json'
        write(path, report)
        validate_document(ROOT, path, 'localization-investigation-v2.schema.json')
        if any(report[k] for k in ('allowed_files', 'allowed_test_files', 'required_tests', 'automatic_mutation_authorized')):
            raise ValueError('investigation probe cannot authorize mutations')
        limits = ('max_files', 'max_terms', 'max_inspected_files', 'max_blob_bytes', 'max_source_bytes')
        if any(old['budget'][key] != report['budget'][key] for key in limits):
            raise ValueError('source budget limits changed')
        if binding != validate_index(repo, index, baseline):
            raise ValueError('source/index changed during probe')
        shutil.copyfile(comparison, target.parent / 'comparison.original.json')
        prior, current = {r['path'] for r in old['files']}, {r['path'] for r in report['files']}
        row = {'case_id': cid, 'baseline_commit': baseline, 'input_sha256': sha(source),
            'contract_sha256': sha(contract), 'report_sha256': sha(path),
            'comparison_sha256': sha(comparison), 'index_binding': binding,
            'same_source_budget_limits': True, 'paths_added': sorted(current - prior),
            'paths_removed': sorted(prior - current), 'selected_paths_identical': current == prior,
            'source_read_bytes_before': old['budget']['inspected_bytes'],
            'source_read_bytes_after': report['budget']['inspected_bytes'],
            'dependency_boundaries': report['budget']['dependency_boundaries'],
            'permissions_empty': True, 'root_cause_confirmed': False}
        rows.append(row)
        print(cid, len(current - prior), len(prior - current), flush=True)
    if hashes != {str(p.relative_to(ROOT)): sha(p) for p in sources}:
        raise ValueError('development product changed during probe')
    write(output / 'summary.json', {'status': 'dirty_control_development_not_acceptance',
        'base_commit': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD']).decode().strip(),
        'product_worktree_clean': False, 'product_sources_sha256': hashes, 'cases': rows,
        'labels_constructed_or_consumed': False, 'original_predictions_unchanged': True,
        'quality_metrics_calculated': False, 'runtime_executed': False,
        'held_out_claim': False, 'release_ready': False, 'automatic_mutation_authorized': False})
    write(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)}
        for p in sorted(output.rglob('*')) if p.is_file()]})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--case', action='append', required=True,
                        help='input-path,repository,index,comparison-report (comma separated)')
    args = parser.parse_args()
    probe(args.output.resolve(), [tuple(Path(p).resolve() for p in value.split(',')) for value in args.case])
