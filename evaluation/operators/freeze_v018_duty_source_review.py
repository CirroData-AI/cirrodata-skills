"""Analyst-assisted source-chain dossier, never routing, labels or permissions.

The paths below are evaluator review assets, not inputs to an investigation or
production localization rules. Complete Git blobs and exact line anchors allow
reviewers to reject the analyst's interpretation without relying on excerpts.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


JAVA = 'fe/fe-core/src/main/java/org/apache/doris/'
CASES = {
    'historical-auth-61631-v1': {
        'baseline': 'e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c',
        'files': {
            'nereids/jobs/executor/Rewriter.java': ['CheckPrivileges::new'],
            'nereids/rules/rewrite/CheckPrivileges.java': ['extends ColumnPruning', 'super.rewriteRoot',
                'visitLogicalRelation', 'UserAuthentication.checkPermission'],
            'nereids/rules/rewrite/ColumnPruning.java': ['extends DefaultPlanRewriter', 'plan.accept(this, pruneContext)',
                'visitLogicalCTEProducer'],
            'nereids/rules/analysis/UserAuthentication.java': ['checkTblPriv', 'checkColumnsPriv'],
            'nereids/trees/plans/visitor/DefaultPlanRewriter.java': ['visitChildren(this, plan, context)',
                'for (Plan child : plan.children())', 'child.accept(rewriter, context)'],
            'nereids/trees/plans/visitor/PlanVisitor.java': ['visitLogicalCTE(', 'visitLogicalCTEConsumer('],
            'nereids/trees/plans/logical/LogicalCTE.java': ['extends LogicalUnary', 'aliasQueries', 'extraPlans()',
                'visitor.visitLogicalCTE(this, context)'],
            'nereids/trees/plans/logical/LogicalUnary.java': ['ImmutableList.of(child)'],
            'nereids/trees/plans/AbstractPlan.java': ['super(children)', 'extraPlans()'],
            'nereids/trees/AbstractTreeNode.java': ['children()'],
            'nereids/processor/pre/PlanPreprocessor.java': ['extends DefaultPlanRewriter'],
        },
        'observations': [
            'The rewrite pipeline explicitly constructs CheckPrivileges, whose superclass is ColumnPruning, not PlanPreprocessor.',
            'LogicalCTE stores aliasQueries separately and exposes extraPlans; the written default visitChildren iterates children(). These are distinct APIs, not proof of the failing runtime path.',
            'CheckPrivileges checks catalog relations through UserAuthentication, which contains table/column SELECT checks and several early-return guards.',
        ],
        'counterevidence_and_unknowns': [
            'Other rewrite passes and overrides can change reachability; the complete query plan and Ranger policy execution were not replayed.',
            'A PlanPreprocessor name hit does not establish permission ownership.',
            'Generic type bounds are not superclass declarations; virtual dispatch and generic substitution are not solved by static name links.',
        ],
    },
    'historical-auth-67345-v1': {
        'baseline': '4a9956e0a9355407b0388001b1f1d7c70ea22cd0',
        'files': {
            'nereids/trees/plans/commands/ExplainDictionaryCommand.java': ['getDictionary', 'doRun'],
            'nereids/trees/plans/commands/ShowDictionariesCommand.java': ['getDictionaries', 'doRun'],
            'nereids/trees/plans/commands/ShowCommand.java': ['doRun(ctx, executor)'],
            'nereids/trees/plans/commands/CreateDictionaryCommand.java': ['createDictionary', 'checkTblPriv'],
            'nereids/trees/plans/commands/DropDictionaryCommand.java': ['dropDictionary', 'checkTblPriv'],
            'dictionary/DictionaryManager.java': ['createDictionary(', 'dropDictionary(', 'getDictionary(',
                'idToDictionary.put', 'idToDictionary.remove'],
        },
        'observations': [
            'CREATE/DROP contain written manager calls and table-privilege checks. SHOW/EXPLAIN doRun directly query the manager; their ShowCommand.run parent delegates doRun. These differences are source observations, not an executed authorization result.',
            'A same-declared-field link supports a bounded follow-up read of lifecycle methods, not a sibling-name guess.',
        ],
        'counterevidence_and_unknowns': [
            'Same field does not establish the same key, runtime execution, the correct privilege model, or a necessary companion label.',
            'SHOW/EXPLAIN behavior with a table/dictionary name collision and actual user privileges was not executed.',
            'Source analyst has seen investigation results; this dossier cannot be counted as independent review or autonomous discovery.',
        ],
    },
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        stream.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def freeze(repositories, output):
    output.mkdir(exist_ok=False)
    rows = []
    for case_id, spec in CASES.items():
        repo = repositories[spec['baseline']]
        def git(*args):
            return subprocess.check_output(['git', '--no-replace-objects', '-C', str(repo), *args])
        if git('rev-parse', 'HEAD').decode().strip() != spec['baseline'] or git('status', '--porcelain').strip():
            raise ValueError('exact clean source baseline required')
        files = []
        for suffix, needles in spec['files'].items():
            relative = JAVA + suffix
            raw = git('show', spec['baseline'] + ':' + relative)
            if raw != (repo / relative).read_bytes():
                raise ValueError('source differs from exact blob')
            target = output / case_id / 'sources' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            lines = raw.decode().splitlines()
            anchors = {needle: [i + 1 for i, line in enumerate(lines) if needle in line] for needle in needles}
            if not all(anchors.values()):
                raise ValueError('expected written source anchor missing: ' + relative + ' ' + repr(anchors))
            files.append({'path': relative, 'blob_id': git('rev-parse', spec['baseline'] + ':' + relative).decode().strip(),
                'sha256': sha(raw), 'size_bytes': len(raw), 'written_line_anchors': anchors,
                'authority': 'source_fact_only_no_role_or_permission_approval'})
        row = {'case_id': case_id, 'baseline_commit': spec['baseline'], 'source_blobs': files,
               'observations': spec['observations'], 'counterevidence_and_unknowns': spec['counterevidence_and_unknowns'],
               'status': 'pending_independent_review', 'human_approval': None,
               'doris_runtime_executed': False, 'source_responsibilities_approved': False}
        save(output / case_id / 'source-review.json', row)
        rows.append(row)
        if git('status', '--porcelain').strip():
            raise ValueError('source changed while freezing')
    save(output / 'summary.json', {'classification': 'analyst_assisted_incremental_source_review_dossier',
        'cases': rows, 'old_approvals_unchanged': True, 'new_labels_approved': 0,
        'new_permissions': [], 'quality_metrics_calculated': False, 'release_ready': False,
        'operator_sha256': sha(Path(__file__).read_bytes())})
    save(output / 'inventory.json', {'files': [{'path': str(p.relative_to(output)),
        'size_bytes': p.stat().st_size, 'sha256': sha(p.read_bytes())}
        for p in sorted(output.rglob('*')) if p.is_file()]})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', action='append', required=True, help='exact commit=clean checkout')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    mappings = {}
    for item in args.repo:
        baseline, path = item.split('=', 1)
        if baseline in mappings:
            raise ValueError('duplicate baseline')
        mappings[baseline] = Path(path)
    freeze(mappings, args.output)
