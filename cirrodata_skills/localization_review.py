"""Explicit review of an existing Manifest; narrowing only, never execution authority."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath

import jsonschema

from .localization_investigation import git_output
from .qualification import QualificationError, document, validate_document
from .repair_cycle_bootstrap import atomic_write, now_iso, sha256_file, verify_contract
from .replay_workflow import run_directory
from .sql_assertion_evidence import TOKENS, bind_golden, golden_path


def digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def inside(run: Path, path: Path) -> Path:
    if not path.is_absolute():
        path = run / path
    if (not path.resolve().is_relative_to(run.resolve()) or path.is_symlink()
            or any(p.is_symlink() and p.resolve().is_relative_to(run.resolve()) for p in path.parents)):
        raise QualificationError('review artifacts must be regular files inside this run')
    return path.resolve()


def bound_contract(workspace: Path, run_id: str) -> tuple[Path, dict]:
    run = run_directory(workspace, run_id)
    contract = document(run / 'repair-cycle-input.json')
    repo = contract['repository']
    verify_contract(workspace_value=str(workspace), run_id=run_id, repo_value=repo['path'], base_ref=repo['base_ref'])
    return run, contract


def tree_text(repo: Path, baseline: str, path: str) -> tuple[str, str]:
    pure = PurePosixPath(path)
    if pure.is_absolute() or '..' in pure.parts or str(pure) != path:
        raise QualificationError('review needs a normalized repository file path')
    raw = git_output(repo, 'ls-tree', '-z', baseline, '--', path).split(b'\0')[0]
    metadata, separator, name = raw.partition(b'\t')
    fields = metadata.split()
    if not separator or len(fields) != 3 or fields[0] not in (b'100644', b'100755') or name.decode() != path:
        raise QualificationError('review source/test/golden is missing or is not a regular Git blob')
    blob = fields[2].decode()
    if int(git_output(repo, 'cat-file', '-s', blob)) > 262144:
        raise QualificationError('explicit review blob exceeds 256 KiB; provide a separately bounded review')
    return blob, git_output(repo, 'cat-file', 'blob', blob).decode('utf-8')


def citation(repo: Path, baseline: str, item: dict) -> dict:
    blob, text = tree_text(repo, baseline, item['path'])
    start, end = item['line_start'], item['line_end']
    lines = text.splitlines(keepends=True)
    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines) or end - start >= 80:
        raise QualificationError('review citation requires 1..80 existing lines')
    if not isinstance(item.get('rationale'), str):
        raise QualificationError('review rationale must be text')
    rationale = item['rationale'].strip()
    if len(rationale) < 30:
        raise QualificationError('review needs a concrete responsibility/assertion rationale (at least 30 characters)')
    return {'path': item['path'], 'blob_id': blob, 'line_start': start, 'line_end': end,
            'lines_sha256': hashlib.sha256(''.join(lines[start - 1:end]).encode()).hexdigest(), 'rationale': rationale}


def planned_assertion(repo: Path, baseline: str, item: dict) -> dict:
    """Bind an absent assertion to an existing suite/output, not existing coverage.

    This is review data only: SQL is neither executed nor certified correct here.
    The human reviews its expected rows and Executor approval remains independent.
    """
    plan = item.get('planned_assertion')
    if (item.get('coverage_decision') != 'authoring_required' or not isinstance(plan, dict)
            or set(plan) != {'tag', 'sql', 'expected_rows'}):
        raise QualificationError('planned assertion needs authoring_required and exact tag/sql/expected_rows fields')
    tag, sql, rows = plan['tag'], plan['sql'], plan['expected_rows']
    if not isinstance(tag, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}', tag):
        raise QualificationError('planned assertion needs a stable new golden tag')
    if not isinstance(sql, str) or not sql.strip() or len(sql.encode('utf-8')) > 8192:
        raise QualificationError('planned assertion SQL must be nonempty and within 8 KiB')
    if (not isinstance(rows, list) or len(rows) > 100
            or any(not isinstance(row, list) or not 1 <= len(row) <= 20
                   or any(value is not None and not isinstance(value, str) for value in row) for row in rows)
            or len({len(row) for row in rows}) > 1
            or len(json.dumps(rows, ensure_ascii=False).encode('utf-8')) > 8192):
        raise QualificationError('planned assertion expected_rows must be a bounded rectangular array of strings/null')
    output_path = golden_path(item['path'])
    if not output_path:
        raise QualificationError('planned golden authoring requires an existing Groovy suite')
    _, source = tree_text(repo, baseline, item['path'])
    calls = [token for token in TOKENS.finditer(source) if token.lastgroup == 'qt'
             and token.group().removeprefix('order_').removeprefix('qt_') == tag]
    output_blob, output = tree_text(repo, baseline, output_path)
    if calls or bind_golden({'tag': tag, 'tag_unique_in_source': True}, output)['status'] != 'tag_missing':
        raise QualificationError('planned assertion tag already exists in suite or golden; review existing coverage instead')
    return {'path': output_path, 'blob_id': output_blob, 'tag': tag, 'sql': sql,
            'sql_sha256': hashlib.sha256(sql.encode('utf-8')).hexdigest(),
            'expected_rows': rows, 'status': 'authoring_required_not_executed'}


def output_paths(reviews: list[dict]) -> set[str]:
    return {plan['path'] for item in reviews
            for plan in ([item['golden']] if 'golden' in item else item.get('planned_assertions', []))}


def bind_planned_assertions(repo: Path, baseline: str, item: dict) -> list[dict]:
    plans = item.get('planned_assertions')
    if not isinstance(plans, list) or not 1 <= len(plans) <= 8:
        raise QualificationError('review needs 1..8 planned assertions per suite')
    records = [planned_assertion(repo, baseline, {**item, 'planned_assertion': plan}) for plan in plans]
    if len({record['tag'] for record in records}) != len(records):
        raise QualificationError('planned assertion tags must be unique within a suite')
    return records


def review_scope(manifest: dict) -> tuple[list[str], str]:
    """Only the dedicated pending state can be released by a scope review.

    Other evidence, ambiguity, search or budget blockers remain non-reviewable.
    The consumer must also regenerate and compare the declared scope.
    """
    if manifest.get('mode') == 'patch_manifest':
        return manifest['allowed_files'], 'narrow_existing_manifest_only'
    pending = manifest.get('semantic_review') or {}
    if (manifest.get('mode') == 'semantic_review_required'
            and manifest.get('blocked_reasons') == ['semantic_review_required']
            and manifest.get('allowed_files') == [] and pending.get('status') == 'required'
            and pending.get('execution_authorized') is False
            and pending.get('candidate_files') and pending.get('rule_ids')):
        return pending['candidate_files'], 'approve_declared_candidates_only'
    raise QualificationError('review cannot unlock a blocked or unbound Manifest')


def prepare_review(root: Path, workspace: Path, run_id: str, investigation_path: Path, selection_path: Path) -> dict:
    run, contract = bound_contract(workspace, run_id)
    investigation_path = inside(run, investigation_path)
    selection_path = inside(run, selection_path)
    report = validate_document(root, investigation_path, 'localization-investigation.schema.json')
    if (report['run_id'] != run_id or report['baseline_commit'] != contract['repository']['base_sha']
            or report['input_sha256'] != sha256_file(run / 'repair-cycle-input.json')):
        raise QualificationError('investigation differs from this frozen run')
    manifest_path = run / 'patch-apply/patch-edit-manifest.json'
    manifest = document(inside(run, manifest_path))
    if manifest.get('artifact_metadata', {}).get('lineage_status') != 'bound' or manifest['artifact_metadata'].get('run_id') != run_id:
        raise QualificationError('review cannot unlock a blocked or unbound Manifest')
    eligible_sources, authority = review_scope(manifest)
    if manifest.get('regression_test_policy', {}).get('action') == 'not_required':
        raise QualificationError('this review cannot authorize a regression waiver')
    selection = document(selection_path)
    sources, tests = selection.get('source_reviews', []), selection.get('test_reviews', [])
    if not 1 <= len(sources) <= 3 or not 1 <= len(tests) <= 2:
        raise QualificationError('review requires 1..3 production files and 1..2 required tests')
    source_paths = [item['path'] for item in sources]
    test_paths = [item['path'] for item in tests]
    if len(set(source_paths)) != len(sources) or len(set(test_paths)) != len(tests):
        raise QualificationError('review selections must be unique')
    clues = {item['path'] for item in report['files'] if item['kind'] == 'source'}
    clues.update(owner['path'] for owner in report.get('review_assessment', {}).get('scope', {}).get('candidate_groups', []))
    if not set(source_paths) <= set(eligible_sources) or not set(test_paths) <= set(manifest['required_tests']):
        raise QualificationError('review can only narrow existing Manifest scope/tests')
    repo = Path(contract['repository']['path'])
    baseline = contract['repository']['base_sha']
    source_reviews = [citation(repo, baseline, item) for item in sources]
    for record in source_reviews:
        record['investigation_support'] = 'retrieved' if record['path'] in clues else 'not_retrieved_manual_review'
    test_reviews = []
    for item in tests:
        record = citation(repo, baseline, item)
        if not isinstance(item.get('expected_behavior'), str):
            raise QualificationError('expected assertion behavior must be text')
        expected = item['expected_behavior'].strip()
        if len(expected) < 20:
            raise QualificationError('test review must state the defect-specific expected behavior')
        record['expected_behavior'] = expected
        record['assertion_kind'] = 'human_semantic_review'
        coverage = item.get('coverage_decision')
        if coverage not in {'existing_assertion', 'authoring_required'}:
            raise QualificationError('test review must distinguish existing assertions from required authoring')
        record['coverage_decision'] = coverage
        output_path = golden_path(item['path'])
        if 'planned_assertions' in item:
            if 'golden_tag' in item or 'golden' in item:
                raise QualificationError('planned and existing golden bindings cannot be mixed')
            record['planned_assertions'] = bind_planned_assertions(repo, baseline, item)
        elif output_path:
            tag = item.get('golden_tag', '')
            _, text = tree_text(repo, baseline, item['path'])
            calls = [token for token in TOKENS.finditer(text) if token.lastgroup == 'qt'
                     and token.group().removeprefix('order_').removeprefix('qt_') == tag]
            if len(calls) != 1 or not item['line_start'] <= text.count('\n', 0, calls[0].start()) + 1 <= item['line_end']:
                raise QualificationError('review golden tag must name one qt call inside the cited test lines')
            output_blob, output = tree_text(repo, baseline, output_path)
            binding = bind_golden({'tag': tag, 'tag_unique_in_source': True}, output)
            if binding['status'] != 'bound_static':
                raise QualificationError('review golden tag is missing or ambiguous')
            record['golden'] = {'path': output_path, 'blob_id': output_blob, 'tag': tag, **binding}
        test_reviews.append(record)
    if authority == 'approve_declared_candidates_only' and any(
            item['coverage_decision'] == 'authoring_required' and not item.get('planned_assertions')
            for item in test_reviews):
        raise QualificationError('new mapped scope requires exact missing-assertion authoring plans')
    if not output_paths(test_reviews) <= set(manifest.get('allowed_test_files', [])):
        raise QualificationError('review cannot add golden edit permission')
    inputs = {}
    for key in ('patch_plan', 'context_pack', 'spec_change', 'evidence'):
        path = inside(run, Path(manifest['inputs'][key]))
        inputs[key] = {'path': str(path), 'sha256': sha256_file(path)}
    directory = inside(run, run / 'localization-review')
    directory.mkdir(exist_ok=True)
    path = inside(run, directory / 'review-proposal.json')
    snapshot = inside(run, directory / 'source-manifest.json')
    if path.exists() or snapshot.exists():
        raise QualificationError('review proposal already exists; preserve it and create a new run')
    with snapshot.open('xb') as stream:
        stream.write(manifest_path.read_bytes())
    payload = {'schema_version': 'cirrodata.localization-review/v1', 'run_id': run_id,
               'workspace': str(workspace.resolve()), 'baseline_commit': baseline,
               'input_sha256': report['input_sha256'], 'investigation': {'path': str(investigation_path), 'sha256': sha256_file(investigation_path)},
               'source_manifest': {'path': str(snapshot), 'sha256': sha256_file(snapshot)}, 'inputs': inputs,
               'source_reviews': source_reviews, 'test_reviews': test_reviews,
               'authority': authority, 'execution_authorized': False}
    result = {'payload': payload, 'approval_token': digest(payload), 'status': 'awaiting_human_review'}
    bound_contract(workspace, run_id)
    atomic_write(path, result)
    return result


def approve_review(root: Path, workspace: Path, run_id: str, token: str, reviewer: str) -> Path:
    run, _ = bound_contract(workspace, run_id)
    proposal = document(inside(run, run / 'localization-review/review-proposal.json'))
    payload = proposal['payload']
    if not reviewer.strip() or token != digest(payload) or token != proposal['approval_token']:
        raise QualificationError('exact review token and reviewer are required')
    receipt = {'schema_version': 'cirrodata.localization-review-approval/v1', 'payload': payload,
               'approval': {'token': token, 'reviewer': reviewer, 'approved_at': now_iso()}}
    path = inside(run, run / 'localization-review/approved-review.json')
    if path.exists():
        raise QualificationError('approved review already exists; preserve it')
    validate_review(root, receipt, workspace, run_id)
    atomic_write(path, receipt)
    return path


def validate_review(root: Path, receipt: dict, workspace: Path, run_id: str) -> dict:
    try:
        jsonschema.Draft202012Validator(document(root / 'schemas/localization-review.schema.json')).validate(receipt)
    except jsonschema.ValidationError as exc:
        raise QualificationError('invalid localization review receipt: ' + exc.message) from exc
    run, contract = bound_contract(workspace, run_id)
    payload, approval = receipt['payload'], receipt['approval']
    if (approval['token'] != digest(payload) or not approval['reviewer'].strip() or not approval['approved_at']
            or payload['run_id'] != run_id or payload['workspace'] != str(workspace.resolve())
            or payload['baseline_commit'] != contract['repository']['base_sha']
            or payload['input_sha256'] != sha256_file(run / 'repair-cycle-input.json')
            or payload['authority'] not in {'narrow_existing_manifest_only', 'approve_declared_candidates_only'}
            or payload['execution_authorized'] is not False):
        raise QualificationError('review binding/approval mismatch')
    for binding in [payload['investigation'], payload['source_manifest'], *payload['inputs'].values()]:
        if sha256_file(inside(run, Path(binding['path']))) != binding['sha256']:
            raise QualificationError('review parent evidence drifted')
    original = document(Path(payload['source_manifest']['path']))
    eligible_sources, authority = review_scope(original)
    sources, tests = [item['path'] for item in payload['source_reviews']], [item['path'] for item in payload['test_reviews']]
    if (payload['authority'] != authority
            or original.get('artifact_metadata', {}).get('lineage_status') != 'bound'
            or original.get('artifact_metadata', {}).get('run_id') != run_id
            or len(sources) != len(set(sources)) or len(tests) != len(set(tests))
            or not set(sources) <= set(eligible_sources) or not set(tests) <= set(original['required_tests'])
            or not set(original.get('regression_test_policy', {}).get('test_files', [])) <= set(tests)
            or original.get('regression_test_policy', {}).get('action') == 'not_required'):
        raise QualificationError('review does not narrow an eligible original Manifest')
    repo, baseline = Path(contract['repository']['path']), payload['baseline_commit']
    investigation = document(Path(payload['investigation']['path']))
    retrieved = {item['path'] for item in investigation['files'] if item['kind'] == 'source'}
    retrieved.update(item['path'] for item in investigation.get('review_assessment', {}).get('scope', {}).get('candidate_groups', []))
    for item in payload['source_reviews']:
        if item['investigation_support'] != ('retrieved' if item['path'] in retrieved else 'not_retrieved_manual_review'):
            raise QualificationError('review cannot relabel missing investigation evidence as retrieved')
    for item in [*payload['source_reviews'], *payload['test_reviews']]:
        if citation(repo, baseline, item) != {key: item[key] for key in ('path', 'blob_id', 'line_start', 'line_end', 'lines_sha256', 'rationale')}:
            raise QualificationError('review citation drifted')
        if 'golden' in item:
            golden = item['golden']
            _, source = tree_text(repo, baseline, item['path'])
            calls = [token for token in TOKENS.finditer(source) if token.lastgroup == 'qt'
                     and token.group().removeprefix('order_').removeprefix('qt_') == golden['tag']]
            if (golden['path'] != golden_path(item['path']) or len(calls) != 1
                    or not item['line_start'] <= source.count('\n', 0, calls[0].start()) + 1 <= item['line_end']):
                raise QualificationError('review golden does not match the cited assertion')
            blob, text = tree_text(repo, baseline, golden['path'])
            bound = bind_golden({'tag': golden['tag'], 'tag_unique_in_source': True}, text)
            if blob != golden['blob_id'] or any(bound.get(key) != golden.get(key) for key in bound):
                raise QualificationError('review golden drifted')
    for item in payload['test_reviews']:
        if (authority == 'approve_declared_candidates_only' and item['coverage_decision'] == 'authoring_required'
                and not item.get('planned_assertions')):
            raise QualificationError('new mapped scope requires exact missing-assertion authoring plans')
        if 'planned_assertions' in item:
            if 'golden' in item:
                raise QualificationError('planned and existing golden bindings cannot be mixed')
            plans = item['planned_assertions']
            selected = {**item, 'planned_assertions': [
                {key: plan[key] for key in ('tag', 'sql', 'expected_rows')} for plan in plans]}
            if bind_planned_assertions(repo, baseline, selected) != plans:
                raise QualificationError('planned assertion or golden baseline drifted')
        elif golden_path(item['path']) and 'golden' not in item:
            raise QualificationError('SQL test review requires an existing or planned golden binding')
    required_outputs = set(original.get('regression_test_policy', {}).get('expected_output_files', []))
    if (not required_outputs <= output_paths(payload['test_reviews'])
            or not output_paths(payload['test_reviews']) <= set(original.get('allowed_test_files', []))):
        raise QualificationError('review cannot discard required golden bindings')
    if any(item['coverage_decision'] == 'authoring_required' for item in payload['test_reviews']) and original.get('regression_test_policy', {}).get('action') not in {'modify_existing', 'create_new'}:
        raise QualificationError('missing assertions require the existing regression-authoring gate')
    return payload


def narrow_manifest(root: Path, manifest: dict, receipt_path: Path, repo_dir: Path | None) -> dict:
    receipt = document(receipt_path)
    from . import scope_proposal
    if receipt.get('format') == scope_proposal.FORMAT:
        return scope_proposal.materialize(root, manifest, receipt_path, repo_dir)
    payload = receipt['payload']
    workspace, run_id = Path(payload['workspace']), payload['run_id']
    run = run_directory(workspace, run_id)
    inside(run, receipt_path)
    payload = validate_review(root, receipt, workspace, run_id)
    contract = document(run / 'repair-cycle-input.json')
    if repo_dir is None or repo_dir.resolve() != Path(contract['repository']['path']).resolve():
        raise QualificationError('Manifest repository differs from reviewed source binding')
    for key, binding in payload['inputs'].items():
        actual = Path(manifest['inputs'][key]).resolve()
        if actual != Path(binding['path']).resolve() or sha256_file(actual) != binding['sha256']:
            raise QualificationError('Manifest inputs differ from approved review')
    sources = [item['path'] for item in payload['source_reviews']]
    tests = [item['path'] for item in payload['test_reviews']]
    eligible_sources, authority = review_scope(manifest)
    if (authority != payload['authority'] or not set(sources) <= set(eligible_sources)
            or not set(tests) <= set(manifest['required_tests'])):
        raise QualificationError('review cannot unlock or widen this Manifest')
    original = document(Path(payload['source_manifest']['path']))
    if manifest.get('semantic_review') != original.get('semantic_review'):
        raise QualificationError('declared semantic review scope changed during regeneration')
    if manifest.get('regression_test_policy') != original.get('regression_test_policy'):
        raise QualificationError('review cannot replace the original regression-authoring contract')
    result = dict(manifest)
    outputs = sorted(output_paths(payload['test_reviews']))
    result['allowed_files'] = sources
    if authority == 'approve_declared_candidates_only':
        result['mode'] = 'patch_manifest'
        result['blocked_reasons'] = []
        result['semantic_review'] = {**manifest['semantic_review'], 'status': 'approved',
                                     'review_receipt_sha256': sha256_file(receipt_path)}
    result['required_tests'] = tests
    result['allowed_test_files'] = [path for path in manifest['allowed_test_files'] if path in tests or path in outputs]
    if not set(tests + outputs) <= set(result['allowed_test_files']):
        raise QualificationError('review cannot add test/golden edit permission')
    result['review_context_files'] = [path for path in dict.fromkeys([*manifest['review_context_files'],
        *(path for path in manifest['allowed_files'] if path not in sources)])
        if path not in set(sources + tests + outputs)]
    result['inputs'] = {**manifest['inputs'], 'localization_review': str(receipt_path), 'localization_review_sha256': sha256_file(receipt_path)}
    result['reviewed_assertions'] = [
        {'test_path': item['path'], **plan}
        for item in payload['test_reviews'] for plan in item.get('planned_assertions', [])]
    if 'localization' in manifest:
        result['localization'] = {**manifest['localization'], 'decision': 'human_selected',
                                  'review_receipt_sha256': sha256_file(receipt_path)}
    if 'localization_trace' in manifest:
        trace = manifest['localization_trace']
        reviews = {item['path']: item for item in payload['test_reviews']}
        result['localization_trace'] = {**trace,
            'source_symbols': [item for item in trace['source_symbols'] if item['path'] in sources],
            'required_test_mappings': [{**item, 'source_files': sources,
                'reviewed_assertion_sha256': reviews[item['test_path']]['lines_sha256'],
                'coverage_decision': reviews[item['test_path']]['coverage_decision'],
                'reasons': [*item['reasons'], 'explicit approved source/assertion review; not automatic coverage']}
                for item in trace['required_test_mappings'] if item['test_path'] in tests],
            'unmapped_required_tests': [path for path in trace['unmapped_required_tests'] if path in tests]}
    result['human_review_required'] = True
    return result


def validate_consumed_review(root: Path, manifest: dict) -> list[dict]:
    """Recheck approval and exact assertion payload at each pre-execution consumer."""
    inputs = manifest.get('inputs') or {}
    path = Path(inputs.get('localization_review', ''))
    lineage = manifest.get('artifact_metadata', {}).get('parent_artifacts', [])
    approved_parent = any(Path(item.get('path', '')).parts[-2:] == ('scope-review', 'approved.json')
                          for item in lineage)
    plan_path = inputs.get("patch_plan")
    if plan_path and Path(plan_path).is_file():
        plan = document(Path(plan_path))
        reviewed = (plan.get("inputs") or {}).get("scope_review")
        if reviewed and (
            str(path) != reviewed
            or not approved_parent
            or not manifest.get("scope_proposal_token")
        ):
            raise QualificationError('consumed Manifest lost its per-case scope approval')
    if approved_parent or 'scope_proposal_token' in manifest or manifest.get('reviewed_exceptions') or manifest.get('reviewed_parity') or (path.is_file() and document(path).get('format') == 'cirrodata.new-scope/v1'):
        from .scope_proposal import check_consumed
        return check_consumed(root, manifest, path)
    context_path = inputs.get('context_pack')
    context = document(Path(context_path)) if context_path and Path(context_path).is_file() else {}
    required = (context.get('localization_rules') or {}).get('semantic_review_required', False)
    if not required and not manifest.get('semantic_review') and not manifest.get('reviewed_assertions'):
        return []
    path = Path(inputs.get('localization_review', ''))
    if not path.is_file() or sha256_file(path) != inputs.get('localization_review_sha256'):
        raise QualificationError('approved semantic review is missing or drifted')
    receipt = document(path)
    payload = receipt['payload']
    workspace, run_id = Path(payload['workspace']), payload['run_id']
    inside(run_directory(workspace, run_id), path)
    payload = validate_review(root, receipt, workspace, run_id)
    original = document(Path(payload['source_manifest']['path']))
    if required:
        pending = original.get('semantic_review') or {}
        expected = {**pending, 'status': 'approved', 'review_receipt_sha256': sha256_file(path)}
        if payload['authority'] != 'approve_declared_candidates_only' or manifest.get('semantic_review') != expected:
            raise QualificationError('mapped semantic scope needs its dedicated approved receipt')
    for key, binding in payload['inputs'].items():
        actual = Path(inputs.get(key, ''))
        if actual.resolve() != Path(binding['path']).resolve() or sha256_file(actual) != binding['sha256']:
            raise QualificationError('consumed Manifest differs from approved parent inputs')
    plans = [{'test_path': item['path'], **plan} for item in payload['test_reviews']
             for plan in item.get('planned_assertions', [])]
    reviewed_tests = [item['path'] for item in payload['test_reviews']]
    reviewed_outputs = output_paths(payload['test_reviews'])
    allowed_tests = [path for path in original['allowed_test_files'] if path in reviewed_tests or path in reviewed_outputs]
    if (manifest.get('reviewed_assertions', []) != plans
            or manifest['allowed_files'] != [item['path'] for item in payload['source_reviews']]
            or manifest['required_tests'] != [item['path'] for item in payload['test_reviews']]
            or manifest['allowed_test_files'] != allowed_tests
            or manifest['regression_test_policy'] != original['regression_test_policy']):
        raise QualificationError('consumed Manifest scope/assertions differ from approved review')
    return plans
