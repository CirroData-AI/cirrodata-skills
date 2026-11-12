"""Reuse frozen predictions/completed reads for feedback-only development proof."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from cirrodata_skills.investigation_feedback import hypothesis_feedback
from cirrodata_skills.investigation_session import fragment_status
from cirrodata_skills.groovy_body_navigation import declaration_facts

ROOT = Path(__file__).resolve().parents[2]
MODULES = ('written_branch_context', 'dependency_fragment_review', 'groovy_body_navigation', 'investigation_feedback')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def replay(base, output, comparator_dirs):
    summary = json.loads((base / 'summary.json').read_bytes())
    if len(summary['cases']) != 20 or summary['labels_consumed']:
        raise ValueError('complete, label-free frozen arm required')
    workspace = base / 'workspace'
    if not re.fullmatch(r'[\w.-]{1,128}', output.name):
        raise ValueError('bounded development output name required')
    output.mkdir(exist_ok=False)
    sources = []
    for row in summary['cases']:
        original = base / 'reports' / (row['case_id'] + '.report.json')
        if sha(original) != row['report_sha256']:
            raise ValueError('frozen prediction drift')
        # New input-root reference only. Original report and ledgers are never
        # overwritten; the report SHA, not a renamed prediction, binds history.
        source = workspace / 'inputs' / row['case_id'] / (output.name + '-source.json')
        with source.open('xb') as stream:
            stream.write(original.read_bytes())
        sources.append((row, original, source))
    before = {str(p.relative_to(workspace)): sha(p) for p in workspace.rglob('*') if p.is_file()}
    product = {name: sha(ROOT / 'cirrodata_skills' / (name + '.py')) for name in MODULES}
    rows = []
    for row, original, source in sources:
        run_id = row['case_id']
        status = fragment_status(workspace, run_id)
        feedback = hypothesis_feedback(workspace, run_id, source, sha(source))
        if fragment_status(workspace, run_id) != status:
            raise ValueError('feedback changed fragment rounds or budgets')
        if feedback['allowed_files'] or feedback['required_tests'] or feedback['automatic_mutation_authorized']:
            raise ValueError('feedback created authority')
        if sha(original) != row['report_sha256']:
            raise ValueError('feedback overwrote frozen prediction')
        save(output / 'feedback' / (run_id + '.json'), feedback)
        dependencies = feedback['written_dependency_reviews']
        rows.append({'case_id': run_id, 'frozen_report_sha256': row['report_sha256'],
            'dependency_reviews': len(dependencies),
            'complete_method_bodies': sum(r['written_method_evidence'].get('status') == 'exact_read_declaration_body'
                                          for r in dependencies),
            'state_body_hash_matches': sum(r['state_target_body_matches_written_edge'] for r in dependencies),
            'evidence_driven_questions': sum(len(r['evidence_driven_questions']) for r in dependencies),
            'written_calls': sum(len(r['written_method_evidence'].get('calls', [])) for r in dependencies),
            'additional_fragment_rounds': 0, 'independent_review': False})
    after = {str(p.relative_to(workspace)): sha(p) for p in workspace.rglob('*') if p.is_file()}
    if before != after or product != {name: sha(ROOT / 'cirrodata_skills' / (name + '.py')) for name in MODULES}:
        raise ValueError('feedback wrote workspace state or product changed during proof')
    comparator_rows = []
    for directory in comparator_dirs:
        runtime = json.loads((directory / 'report.json').read_bytes())
        item = next(b for b in runtime['source_blobs'] if b['path'].endswith('/OutputUtils.groovy'))
        source = directory / 'source/OutputUtils.groovy'
        if sha(source) != item['sha256'] or runtime['status'] != 'passed':
            raise ValueError('exact comparator source/runtime proof drift')
        text = source.read_text()
        methods = []
        for symbol in ('checkCell', 'checkOutput'):
            matches = list(re.finditer(r'(?m)^\s*static[^\n{]*\b' + symbol + r'\s*\(', text))
            if not 1 <= len(matches) <= 4:
                raise ValueError('bounded actual comparator declarations required')
            for match in matches:
                # Preserve each overload's exact line. An overload is not
                # permission to choose one comparator path as the runtime one.
                offset = text.index(symbol, match.start(), match.end())
                facts = declaration_facts(text, symbol, text.count('\n', 0, offset) + 1)
                methods.append(facts)
        result = {'classification': 'analyst_assisted_exact_source_component_inspection',
            'baseline_commit': runtime['baseline_commit'], 'source_blob': item,
            'component_runtime_report_sha256': sha(directory / 'report.json'),
            'methods': methods, 'sql_to_comparator_flow_verified': False,
            'required_test_authority': False, 'independent_review': False}
        comparator_rows.append(result)
        save(output / 'comparators' / (runtime['baseline_commit'] + '.json'), result)
    for name in MODULES:
        target = output / 'implementation' / (name + '.py')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / 'cirrodata_skills' / (name + '.py'), target)
    shutil.copyfile(Path(__file__), output / 'operator.py')
    save(output / 'summary.json', {'classification': 'feedback_only_development_not_new_predictions_or_formal_quality',
        'frozen_arm_summary_sha256': sha(base / 'summary.json'), 'cases': rows,
        'product_sha256': product, 'comparator_inspections': len(comparator_rows),
        'old_reports_unchanged': True, 'feedback_workspace_unchanged': True,
        'new_fragment_rounds': 0, 'new_labels': 0, 'new_permissions': [],
        'quality_metrics_calculated': False, 'release_ready': False})
    save(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--comparator', type=Path, action='append', required=True)
    args = parser.parse_args()
    replay(args.base, args.output, args.comparator)
