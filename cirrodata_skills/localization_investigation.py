"""Bounded identifier discovery in one verified Git tree; never edit authority."""
from __future__ import annotations

import re
import hashlib
import subprocess
from pathlib import Path, PurePosixPath

import yaml

from .qualification import QualificationError, document, validate_document
from .repair_cycle_bootstrap import verify_contract, sha256_file
from .replay_workflow import run_directory
from .source_clues import source_clues, clue_strength, operation_symbols
from .sql_problem_features import project_problem
from .semantic_retrieval import operation_candidates, session_switch_focus
from .scope_test_assessment import assess_scope_and_tests
from .implementation_evidence import implementation_evidence
from .sql_assertion_evidence import literal_queries, relevant_query, golden_path, bind_golden
from .file_roles import is_test_path as is_test

SOURCE_PATTERNS = ("*.java", "*.cpp", "*.cc", "*.c", "*.h", "*.hpp", "*.groovy", "*.sql")
IGNORED_CALLS = {"values", "in", "key", "hash", "range", "if", "while", "for", "cast", "properties"}


def identifier_terms(text: str) -> list[str]:
    """Use named calls, snake_case and CamelCase; generic prose is not evidence."""
    values = re.findall(r"\b([A-Za-z][A-Za-z0-9_]{2,79})\s*\(", text)
    values += re.findall(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b", text)
    values += [word for word in re.findall(r"\b[A-Z][A-Za-z0-9]+\b", text)
               if any(char.islower() for char in word) and sum(char.isupper() for char in word) >= 2]
    return sorted({value for value in values if value.lower() not in IGNORED_CALLS}, key=lambda value: (value.lower(), value))


def git_output(repo: Path, *args: str, missing_ok: bool = False, input_bytes: bytes | None = None) -> bytes:
    try:
        result = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args], input=input_bytes, capture_output=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise QualificationError("investigation Git lookup failed or timed out; no scope authorized") from exc
    if result.returncode and not (missing_ok and result.returncode == 1):
        raise QualificationError("investigation Git lookup failed; verify the bound baseline")
    return result.stdout



def git_prefix(repo: Path, blob: str, limit: int) -> bytes:
    """Read at most limit blob bytes; never buffer an oversized object in full."""
    process = subprocess.Popen(["git", "--no-replace-objects", "-C", str(repo),
                                "cat-file", "blob", blob], stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, bufsize=0)
    try:
        pieces, remaining = [], limit
        while remaining:
            piece = process.stdout.read(remaining)
            if not piece:
                break
            pieces.append(piece)
            remaining -= len(piece)
        return b"".join(pieces)
    finally:
        process.stdout.close()
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=30)


def read_inspection_blob(repo: Path, blob: str, size: int, amount: int) -> bytes:
    content = git_prefix(repo, blob, amount) if amount < size else git_output(repo, "cat-file", "blob", blob)
    if len(content) != amount:
        raise QualificationError("short investigation blob read")
    return content


def bound_problem(contract: dict, *, behavior: bool = False) -> tuple[str, str | None, dict]:
    """Use only an explicitly bound, label-free localization input, if present.

    Keep original SQL newlines: flattening the command query would turn a SQL
    line comment into a comment over all subsequent statements. No discovery,
    linked documents, prior run files or evaluator records are consumed.
    """
    inputs = []
    for item in contract['evidence']:
        path = Path(item['path'])
        if path.suffix.lower() not in {'.json', '.yaml', '.yml'}:
            continue
        if path.stat().st_size > 262144:
            raise QualificationError('structured investigation evidence exceeds 256 KiB; no scope authorized')
        if sha256_file(path) != item['sha256']:
            raise QualificationError('bound investigation evidence changed before projection')
        try:
            value = yaml.safe_load(path.read_text(encoding='utf-8'))
        except (UnicodeError, yaml.YAMLError) as exc:
            raise QualificationError('cannot project bound structured evidence') from exc
        if not isinstance(value, dict) or value.get('schema_version') != 'cirrodata.localization-input/v1':
            continue
        allowed = {'schema_version', 'case_id', 'issue_ref', 'task_type', 'description', 'reproduction', 'source_policy'}
        source_policy = value.get('source_policy', {})
        if (set(value) - allowed or not isinstance(source_policy, dict)
                or source_policy.get('labels_available') is not False
                or source_policy.get('historical_patch_available') is not False):
            raise QualificationError('structured investigation input must exclude labels and historical patches')
        reproduction = value.get('reproduction', {})
        sql = reproduction.get('sql') if isinstance(reproduction, dict) else None
        if (not isinstance(sql, str) or not sql.strip()) and not behavior:
            raise QualificationError('structured investigation input requires explicit reproduction.sql')
        description = value.get('description')
        if not isinstance(description, str):
            raise QualificationError('structured investigation input requires a description')
        if behavior:
            if not isinstance(reproduction, dict):
                raise QualificationError('behavior reproduction must be structured')
            import json
            selected = {key: reproduction[key] for key in ('operation', 'actual', 'expected', 'error', 'stacktrace', 'response') if key in reproduction}
            if isinstance(reproduction.get('stream_load'), dict):
                selected['stream_load'] = {key: reproduction['stream_load'][key] for key in
                    ('format', 'read_json_by_line', 'payload_json_lines', 'response') if key in reproduction['stream_load']}
            sql = sql if isinstance(sql, str) and sql.strip() else None
            if sql is None and not any(selected.values()):
                raise QualificationError('behavior investigation requires concrete observed evidence')
            # Safe YAML loads unquoted ISO dates/timestamps as typed values.
            # Preserve their semantic text without stringifying arbitrary objects.
            from datetime import date, datetime
            def observed_scalar(value):
                if isinstance(value, (date, datetime)):
                    return value.isoformat()
                raise TypeError('unsupported observed evidence scalar')
            try:
                detail = json.dumps(selected, ensure_ascii=False, sort_keys=True,
                                    default=observed_scalar)
            except (TypeError, ValueError) as exc:
                raise QualificationError('behavior evidence must contain JSON-compatible values or ISO dates') from exc
            if len(detail.encode()) > 32768:
                raise QualificationError('behavior projection exceeds 32 KiB')
            inputs.append((description + '\n' + (sql or '') + '\n' + detail, sql,
                           {'kind': 'bound_behavior_input', 'sha256': item['sha256']}))
        else:
            inputs.append((description + '\n' + sql, sql, {'kind': 'bound_localization_input', 'sha256': item['sha256']}))
    if len(inputs) > 1:
        raise QualificationError('multiple structured SQL inputs are ambiguous; no scope authorized')
    return inputs[0] if inputs else (contract['query'], None, {'kind': 'frozen_query'})


def package_round_robin(paths: list[str]) -> list[str]:
    """Fair inspection order, not a responsibility or edit-authorization ranking.

    Parent directories are lexical package proxies, not inferred semantic modules.
    Preserve relevance order within each package and first-seen package order.
    """
    from collections import deque

    groups = {}
    for path in paths:
        groups.setdefault(path.rpartition('/')[0] or '.', deque()).append(path)
    active = deque(groups.values())
    ordered = []
    while active:
        group = active.popleft()
        ordered.append(group.popleft())
        if group:
            active.append(group)
    return ordered


def investigate_run(workspace: Path, run_id: str, *, max_files: int = 11, max_terms: int = 12,
                    control_root: Path | None = None, relation_index: Path | None = None) -> dict:
    if not 1 <= max_files <= 32 or not 1 <= max_terms <= 12:
        raise QualificationError("investigation budgets require 1..32 files and 1..12 terms")
    run = run_directory(workspace, run_id)
    contract_path = run / "repair-cycle-input.json"
    if contract_path.is_symlink():
        raise QualificationError("investigation input cannot be a symlink")
    input_hash = sha256_file(contract_path)
    contract = document(contract_path)
    binding = contract["repository"]
    verify_contract(workspace_value=str(workspace), run_id=run_id, repo_value=binding["path"],
                    base_ref=binding["base_ref"])
    repo = Path(binding["path"])
    baseline = binding["base_sha"]
    # Only the frozen query or its explicitly hash-bound issue SQL is consumed.
    root = control_root or Path(__file__).resolve().parents[1]
    policy_path = root / "knowledge-map/investigation-semantics.yaml"
    if policy_path.is_symlink():
        raise QualificationError("investigation semantics policy cannot be a symlink")
    policy_hash = sha256_file(policy_path)
    policy = validate_document(root, policy_path, "investigation-semantics.schema.json")
    problem, sql, query_source = bound_problem(contract, behavior=relation_index is not None)
    features = project_problem(problem, policy, identifier_terms(problem), sql_text=sql,
                               focus_text=contract['query'])
    from .sql_problem_features import identifier_parts
    features['focus_terms'] = sorted(identifier_parts(contract['query']))[:64]
    features['query_source'] = query_source
    all_terms = features["direct_terms"]
    terms = all_terms[:max_terms]
    candidates: dict[str, set[str]] = {}
    truncated_terms = []
    broad_terms = []
    for term in terms:
        insensitive = ["-i"] if term.lower() in features["function_calls"] else []
        raw = git_output(repo, "grep", "--no-textconv", "-l", "-z", "-I", "-F", "-w", *insensitive, "-e", term,
                         baseline, "--", *SOURCE_PATTERNS, missing_ok=True)
        paths = sorted({item.decode("utf-8").removeprefix(baseline + ":")
                        for item in raw.split(b"\0") if item})
        if len(paths) > 64:
            truncated_terms.append(term)
            broad_terms.append({"term": term, "matched_files": len(paths),
                                "action": "not_ranked_common_reference"})
            continue
        for path in paths[:64]:
            candidates.setdefault(path, set()).add(term)

    def semantic_lookup(term: str) -> set[str]:
        raw = git_output(repo, "grep", "--no-textconv", "-l", "-z", "-I", "-i", "-F", "-e", term,
                         baseline, "--", *SOURCE_PATTERNS, missing_ok=True)
        return {item.decode("utf-8").removeprefix(baseline + ":") for item in raw.split(b"\0") if item}

    from .callable_declarations import declaration_lookup_pattern, declaration_symbols, executable_method_declarations
    callable_candidates = set()
    callable_terms = {}
    callable_probes = []
    # A top-level/description-focused conversion keeps its established priority.
    # Do not introduce the symmetric bug by boosting its nested named argument.
    primary_conversion = any(op['id'] == 'type_conversion' and op.get('retrieval_priority', 0) == 0
                             for op in features['operations'])
    callable_names = [] if primary_conversion else features['function_calls']
    focus_terms = set(features['focus_terms'])
    executable_annotations = (relation_index is not None and bool(focus_terms & {'fold', 'folds', 'folded', 'folding'})
                              and bool(focus_terms & {'constant', 'literal'}))
    probe_names = callable_names[:max_terms - len(terms)]
    if executable_annotations and probe_names:
        for operation in features['operations']:
            if operation['statement_kinds'] == ['create'] and not operation['description_focus_match']:
                operation['retrieval_priority'] = 1
                operation['statement_role_hint'] = 'possible_setup_retained_not_excluded'
    for term in probe_names:
        raw = git_output(repo, 'grep', '--no-textconv', '-l', '-z', '-I', '-i', '-E',
                         '-e', declaration_lookup_pattern(term, executable_annotations=executable_annotations),
                         baseline, '--', *SOURCE_PATTERNS, missing_ok=True)
        paths = {item.decode('utf-8').removeprefix(baseline + ':') for item in raw.split(b'\0') if item}
        callable_probes.append({'term': term, 'matched_files': len(paths), 'truncated': len(paths) > 64})
        if len(paths) <= 64:
            callable_candidates.update(paths)
            for path in paths:
                candidates.setdefault(path, set()).add(term)
                callable_terms.setdefault(path, set()).add(term)

    relation_hits, relation_binding = [], None
    execution_anchors = set()
    dependency_boundaries = None
    business = None
    native = None
    business_candidates = {}
    named_tests, test_metadata = [], None
    companion_records = []
    conversion_candidates, conversion_navigation = {}, None
    entry_records = []
    entry_type_mismatches = []
    if relation_index is not None:
        from .dependency_boundaries import describe_gitlinks
        bound_tree = git_output(repo, 'ls-tree', '-r', '-z', '--full-tree', baseline)
        dependency_boundaries = describe_gitlinks(bound_tree)
        from .business_navigation import BusinessSymbols
        business = BusinessSymbols(repo, relation_index, baseline, features)
        from .native_companions import NativeCompanions
        native = NativeCompanions(relation_index, available_metadata_bytes=64 * 1024 * 1024 - business.bytes,
            files_sha256=business.index_binding['index_files_sha256']['files.jsonl'])
        business_candidates = business.candidates
        for operation in features['operations']:
            if operation['id'] in business.unfocused_setup_demotions:
                operation['retrieval_priority'] = 1
                operation['statement_role_hint'] = 'possible_setup_behind_description_declarations'
        from .relation_index import query_relations, navigation_keys, discovery_anchor
        from .conversion_entry_navigation import primary_calls, candidates as conversion_entries
        literal_includes = {}
        relation_hits, relation_binding = query_relations(repo, relation_index, baseline,
                                                         features['function_calls'] + primary_calls(features) + terms + navigation_keys(problem) + business.type_keys,
                                                         qualified_type_paths=business.qualified_type_paths,
                                                         literal_includes=literal_includes)
        if executable_annotations and sql:
            execution_anchors = {(row['path'], row['symbol'], row.get('byte_offset')) for row in relation_hits
                                 if row['kind'] == 'function_execution' and row['key'] in callable_names
                                 and any(target['kind'] == 'function_fold' for target in row['targets'])}
        business_candidates.update(business.inheritance_candidates(relation_hits))
        conversion_candidates, conversion_navigation = conversion_entries(features, relation_hits,
            business.declarations_by_path, native.indexed_files, literal_includes)
        for anchor in relation_hits:
            if not discovery_anchor(anchor):
                continue
            candidates.setdefault(anchor['path'], set()).add(anchor['symbol'] or anchor['key'])
            for target in anchor['targets']:
                candidates.setdefault(target['path'], set()).add(target['symbol'])
    direct_matches = {path: set(matched) for path, matched in candidates.items()}
    proposals, semantic_probes = operation_candidates(features, semantic_lookup,
        budget=max_terms - len(terms) - len(callable_probes))
    switch_paths = []
    if (relation_index is not None and sql and not callable_candidates and not features['observed_route']
            and not any(op['description_focus_match'] for op in features['operations'])
            and len(terms) + len(callable_probes) + len(semantic_probes) < max_terms):
        focus = session_switch_focus(sql, contract['query'])
        if focus:
            switch, phrase = focus
            hits = semantic_lookup(switch)
            semantic_probes.append(switch)
            # The probe can find longer related names. Require the description
            # phrase in the basename before promoting an unverified reference.
            switch_paths = sorted(path for path in hits if not is_test(path)
                                  and set(phrase) <= identifier_parts(PurePosixPath(path).stem))[:2]
            for path in switch_paths:
                candidates.setdefault(path, set()).add(switch)
                proposals[path] = {'operation_id': 'observed_session_switch',
                    'operation_tokens': sorted(identifier_parts(switch)),
                    'retrieval_priority': 0, 'score': 0,
                    'confidence': 'related_switch_spelling_and_description_filename',
                    'switch_name': switch, 'description_terms': list(phrase),
                    'auxiliary_operation_evidence': proposals.get(path, {})}
    for path, evidence in business_candidates.items():
        previous = proposals.get(path)
        if previous is None or (evidence.get('retrieval_priority', 0), -evidence['score']) <= (
                previous.get('retrieval_priority', 0), -previous['score']):
            proposals[path] = evidence
    for path, evidence in conversion_candidates.items():
        # Preserve independent literal entry / definition-index provenance even
        # when a broader operation co-occurrence already proposed this file.
        proposals[path] = {**proposals.get(path, {}), **evidence,
            'auxiliary_operation_evidence': proposals.get(path, {})}
    for path in callable_candidates:
        # Independent named-call evidence must not inherit an argument CAST's
        # demotion merely because both names occur in the same source file.
        previous = proposals.get(path, {})
        if not previous or previous.get('retrieval_priority', 0) > 0:
            proposals[path] = {'operation_id': 'named_callable_declaration_candidate',
                'operation_tokens': sorted(callable_terms[path]), 'retrieval_priority': 0, 'score': 8,
                'confidence': 'literal_declaration_pattern_not_registration_proof',
                'auxiliary_operation_evidence': previous}
    for path, proposal in proposals.items():
        candidates.setdefault(path, set()).update(proposal["operation_tokens"])
        candidates[path].update(r['symbol'] for r in proposal.get('indexed_declarations', []))
        if proposal.get('indexed_type'):
            candidates[path].add(proposal['indexed_type'])
    if relation_index is not None and callable_names:
        from .test_assertion_links import named_test_candidates
        named_tests, test_metadata = named_test_candidates(relation_index, callable_names,
            available_bytes=64 * 1024 * 1024 - business.bytes - native.bytes)
        # Metadata guides inspection only, never assertion admission or source rank.
        for path in named_tests:
            candidates.setdefault(path, set()).update(callable_names)
            # Independent primary-call registrations/names must survive a
            # secondary operation found elsewhere in the same test file. Keep
            # that evidence, but propagate the primary priority through both
            # inspection scheduling and the later assertion-clue assessment.
            previous = proposals.get(path, {})
            if not previous or previous.get('retrieval_priority', 0) > 0:
                proposals[path] = {'operation_id': 'named_callable_test_candidate',
                    'operation_tokens': sorted(callable_names), 'retrieval_priority': 0, 'score': 8,
                    'confidence': 'indexed_test_name_not_assertion_proof',
                    'auxiliary_operation_evidence': previous}
    ranked = sorted(candidates, key=lambda path: (proposals.get(path, {}).get('retrieval_priority', 0),
                                                proposals.get(path, {}).get('conversion_navigation_rank', 2),
                                                path not in callable_candidates,
                                                path not in business_candidates, path not in direct_matches, -proposals.get(path, {}).get("score", 0),
                                                -len(candidates[path]), path))
    # Directory diversity must not postpone a bounded declared-business group
    # behind dozens of parser/reference packages and silently lose inheritance.
    inspection_order = []
    for priority in sorted({proposals.get(p, {}).get('retrieval_priority', 0) for p in ranked}):
        group = [p for p in ranked if proposals.get(p, {}).get('retrieval_priority', 0) == priority]
        inspection_order.extend(([p for p in group if p in callable_candidates]
            + [p for p in group if p in business_candidates and p not in callable_candidates]
            + package_round_robin([p for p in group if p not in business_candidates and p not in callable_candidates]))
            if relation_index is not None else group)
    # Inspect exact named tests after primary declarations, before broad peers.
    promoted = [path for path in named_tests if proposals.get(path, {}).get('retrieval_priority', 0) == 0]
    if promoted:
        remaining = [path for path in inspection_order if path not in promoted]
        split = 0
        while split < len(remaining) and remaining[split] in callable_candidates:
            split += 1
        inspection_order = remaining[:split] + promoted + remaining[split:]
    if conversion_candidates:
        conversion_first = sorted(conversion_candidates,
            key=lambda path: (conversion_candidates[path]['conversion_navigation_rank'], path))
        inspection_order = conversion_first + [p for p in inspection_order if p not in conversion_candidates]
    if switch_paths:
        inspection_order = switch_paths + [p for p in inspection_order if p not in switch_paths]
    switch_pair, switch_family, switch_contents = (), set(), {}
    switch_headers, switch_tests = {}, {}
    switch_test_prefix_truncated = False
    if switch_paths:
        from . import switch_native_navigation as switch_native
        tree_paths = {entry.split(b'\t', 1)[1].decode('utf-8', 'surrogateescape') for entry in bound_tree.split(b'\0')
                      if entry.startswith((b'100644 blob ', b'100755 blob '))}
        switch_pair = switch_native.pair(switch_paths, tree_paths)
        if switch_pair:
            seed, peer = switch_pair
            peer_names = switch_native.symbols(business.declarations_by_path, peer)
            if peer_names:
                terms_for_peer = switch_native.proposal(peer_names, 'same_component_read_write_peer')
                proposals[peer] = terms_for_peer
                candidates.setdefault(peer, set()).update(terms_for_peer['operation_tokens'])
                inspection_order = list(switch_pair) + [p for p in inspection_order if p not in switch_pair]
            else:
                switch_pair = ()
    files = []
    inspected_bytes = 0
    inspected_files = 0
    inspection_deferred = []
    excluded_comment_only = []
    excluded_no_operation_evidence = []
    golden_cache = {}
    golden_files = 0
    golden_bytes = 0
    golden_deferred = []
    source_requests = []
    folding_paths = {}
    expected_exception_clues = []
    helper_query_clues = []
    support_cache, support_reads = {}, []

    def read_golden(path: str) -> tuple[dict, str | None]:
        nonlocal inspected_bytes, golden_files, golden_bytes
        if path in golden_cache:
            return golden_cache[path]
        entry = git_output(repo, "ls-tree", "-z", baseline, "--", path).split(b"\0")[0]
        metadata, separator, name = entry.partition(b"\t")
        fields = metadata.split()
        result = ({"path": path, "status": "file_missing"}, None)
        if separator and len(fields) == 3:
            if name.decode("utf-8") != path or fields[0] not in (b"100644", b"100755"):
                result = ({"path": path, "status": "unsupported_tree_entry"}, None)
            else:
                blob = fields[2].decode("ascii")
                size = int(git_output(repo, "cat-file", "-s", blob))
                evidence = {"path": path, "blob_id": blob, "status": "deferred_budget"}
                if size <= 65536 and inspected_bytes + size <= 262144 and inspected_files + golden_files < 64:
                    content = git_output(repo, "cat-file", "blob", blob)
                    inspected_bytes += len(content)
                    golden_bytes += len(content)
                    golden_files += 1
                    try:
                        text = content.decode("utf-8")
                        evidence["status"] = "present"
                    except UnicodeDecodeError:
                        text = None
                        evidence["status"] = "unsupported_encoding"
                    result = (evidence, text)
                else:
                    golden_deferred.append(path)
                    result = (evidence, None)
        golden_cache[path] = result
        return result
    def read_test_support(path: str, *, prefix: bool):
        nonlocal inspected_bytes, inspected_files
        if path in support_cache:
            return support_cache[path]
        empty = ({"path": path, "status": "deferred_budget"}, None)
        if len(support_cache) >= 4:
            return empty
        parts = PurePosixPath(path).parts
        if path.startswith('/') or '..' in parts or '\\' in path:
            return empty
        raw = git_output(repo, 'ls-tree', '-z', baseline, '--', path).split(b'\0')[0]
        fields, separator, name = raw.partition(b'\t')
        metadata = fields.split()
        if (not separator or name.decode() != path or len(metadata) != 3
                or metadata[0] not in (b'100644', b'100755')):
            support_cache[path] = empty
            return empty
        blob = metadata[2].decode()
        size = int(git_output(repo, 'cat-file', '-s', blob))
        amount = min(size, 65536) if prefix else size
        if amount > 65536 or inspected_bytes + amount > 262144 or inspected_files + golden_files >= 64:
            support_cache[path] = empty
            return empty
        content = git_prefix(repo, blob, amount) if size > amount else git_output(repo, 'cat-file', 'blob', blob)
        if len(content) != amount:
            raise QualificationError('test support blob read incomplete')
        inspected_bytes += len(content)
        inspected_files += 1
        record = {'path': path, 'blob_id': blob, 'offset': 0, 'length': len(content),
                  'sha256': hashlib.sha256(content).hexdigest(), 'truncated': size > amount,
                  'status': 'prefix_read' if size > amount else 'full_blob_read'}
        support_reads.append(record)
        # Parse only complete UTF-8 lines when an oversized blob prefix is read.
        parsed = content[:content.rfind(b'\n') + 1] if size > amount else content
        try:
            result = (record, parsed.decode('utf-8'))
        except UnicodeDecodeError:
            result = (record, None)
        support_cache[path] = result
        return result

    # Git objects, not working-tree bytes or historical patches, bind each clue.
    inspected_paths = set()
    physically_read_paths = set()
    source_read_bytes = {}
    companion_paths = set()
    companion_depth = {}
    business_priority_paths = set()
    getter_companions_truncated = False
    native_gaps = []
    native_truncated = False

    def enqueue_related(source, position, depth, related):
        companion_records.extend({'source_path': source, 'depth': depth + 1, **record} for record in related)
        next_written = position + 1
        for record in related:
            target = record['path']
            candidates.setdefault(target, set()).update([record['symbol'], *record.get('referenced_members', [])])
            if target in inspected_paths:
                continue
            schedule_priority = record.get('navigation_priority', 0)
            # Type.method() without a written receiver declaration is an
            # imported-name hint, not proof of a static callee. A parent with
            # unresolved ownership adds no explicit call either. Retain
            # both after written calls; neither may demote a stronger seed.
            if schedule_priority and (target in business_candidates or target in callable_candidates
                    or (target in companion_paths and proposals[target].get('companion_schedule_priority', 0)
                        < schedule_priority)):
                continue
            companion_paths.add(target)
            companion_depth[target] = min(companion_depth.get(target, 2), depth + 1)
            proposals[target] = {**proposals.get(target, proposals[source]),
                'score': max(proposals.get(target, {}).get('score', 0), proposals[source]['score']),
                'retrieval_priority': min(proposals.get(target, proposals[source]).get('retrieval_priority', 0),
                                          proposals[source].get('retrieval_priority', 0)),
                'companion_schedule_priority': schedule_priority,
                'companion_origin': record, 'confidence': record['confidence'],
                'indexed_type': record['symbol'] if record['confidence'] in
                    ('written_receiver_type_candidate', 'declared_parent_type_candidate') else None}
            if target in inspection_order:
                inspection_order.remove(target)
            if schedule_priority:
                priority = proposals[target].get('retrieval_priority', 0)
                later = [i for i in range(position + 1, len(inspection_order))
                         if (proposals.get(inspection_order[i], {}).get('retrieval_priority', 0),
                             proposals.get(inspection_order[i], {}).get('companion_schedule_priority', 0))
                         <= (priority, schedule_priority)]
                insertion = later[-1] + 1 if later else next_written
                inspection_order.insert(insertion, target)
            else:
                inspection_order.insert(next_written, target)
                next_written += 1

    for position in range(64):
        if position >= len(inspection_order):
            break
        path = inspection_order[position]
        inspected_paths.add(path)
        entry = git_output(repo, "ls-tree", "-z", baseline, "--", path).split(b"\0")[0]
        metadata, separator, name = entry.partition(b"\t")
        fields = metadata.split()
        if not separator or len(fields) != 3 or fields[0] not in (b"100644", b"100755"):
            inspection_deferred.append(path)
            continue
        if name.decode("utf-8") != path:
            raise QualificationError("investigation tree path mismatch")
        blob = fields[2].decode("ascii")
        size = int(git_output(repo, "cat-file", "-s", blob))
        clues = []
        native_symbols = []
        responsibility = []
        sql_evidence = []
        assertion_links = []
        sql_scan = {"unresolved_calls": 0, "queries_truncated": False}
        inspection = "deferred_budget"
        # Prefix inspection is only for an explicitly scheduled, linked native
        # test. It cannot claim a complete test body beyond the parsed prefix.
        amount = min(size, 65536) if path in switch_tests else size
        partial = amount < size
        if amount <= 65536 and inspected_bytes + amount <= 262144 and inspected_files + golden_files < 64:
            content = read_inspection_blob(repo, blob, size, amount)
            physically_read_paths.add(path)
            source_read_bytes[path] = len(content)
            inspected_bytes += len(content)
            inspected_files += 1
            parsed = content[:content.rfind(b'\n') + 1] if partial else content
            text = parsed.decode("utf-8", errors="replace")
            if path in switch_pair:
                switch_contents[path] = text
                if len(switch_contents) == 2:
                    seed, peer = switch_pair
                    dependencies = switch_native.evidence(switch_contents[seed], switch_contents[peer],
                        PurePosixPath(seed).parent, tree_paths, business.declarations_by_path)
                    for target, evidence in dependencies.items():
                        proposals[target] = evidence
                        candidates.setdefault(target, set()).update(evidence['operation_tokens'])
                        if evidence.get('assertion_names'):
                            switch_headers[target] = evidence['assertion_names']
                    targets = set(dependencies)
                    # Reinsert only beyond the cursor and preserve the order
                    # already charged against the first-pass budget.
                    inspection_order[position + 1:] = list(dependencies) + [
                        p for p in inspection_order[position + 1:] if p not in targets]
            if path in switch_pair and path in switch_paths and switch_native.unambiguous_native_code(text).strip():
                switch_family.add(path)
            origin = proposals.get(path, {}).get('companion_origin', {})
            typed_origin_verified = True
            native_origin_verified = True
            if origin.get('confidence') in ('written_receiver_type_candidate', 'declared_parent_type_candidate'):
                from .java_navigation import java_layout
                actual_types = {t['qualified_name'] for t in java_layout(text)['types']}
                expected_type = origin['expected_qualified_name']
                matched_type = expected_type in actual_types
                typed_origin_verified = matched_type
                for record in companion_records:
                    if record['path'] == path and record['confidence'] in ('written_receiver_type_candidate', 'declared_parent_type_candidate'):
                        record['target_type_status'] = ('exact_qualified_type_present'
                            if record['expected_qualified_name'] in actual_types else 'qualified_type_mismatch')
                if not matched_type:
                    entry_type_mismatches.append({'path': path, 'blob_id': blob,
                        'expected_qualified_name': expected_type, 'actual_types': sorted(actual_types),
                        'status': 'rejected_as_typed_companion_not_semantic_counterevidence'})
                    companion_paths.discard(path)
                    if path not in direct_matches:
                        continue
            if origin.get('confidence') == 'written_include_qualified_use_candidate':
                from .native_companions import target_declarations
                matched_target = target_declarations(text, origin)
                native_origin_verified = matched_target
                for record in companion_records:
                    if record['path'] == path and record['confidence'] == 'written_include_qualified_use_candidate':
                        record['target_status'] = ('declarations_co_present_not_cpp_lookup_proof'
                            if target_declarations(text, record) else 'declarations_missing')
                if not matched_target:
                    companion_paths.discard(path)
                    native_gaps.append({'source_path': path, 'blob_id': blob, 'status': 'target_declarations_missing'})
                    if path not in direct_matches:
                        continue
            depth = companion_depth.get(path, 0)
            typed_continuation = origin.get('confidence') in ('written_receiver_type_candidate', 'declared_parent_type_candidate')
            if (business is not None and (path in business_candidates or path in companion_paths)
                    and typed_origin_verified and depth < 2 and (depth == 0 or typed_continuation)):
                entry, typed_related, typed_truncated = business.entry_companions(text, path, proposals.get(path))
                if entry['methods'] or entry['gaps'] or entry.get('signature_user_candidates'):
                    entry_records.append({'path': path, 'blob_id': blob, **entry})
                    candidates[path].update(r['symbol'] for r in entry['methods'])
                comparison_text = text
                if proposals.get(path, {}).get('operation_id') == 'unmapped_description_declared_type':
                    # Never search unrelated methods after selecting a written
                    # entry/member. Unknown/overloaded bodies remain unknown.
                    comparison_text = '\n'.join(text[m['body_start']:m['body_end']] for m in entry['methods'])
                getter_related, truncated = business.getter_companions(comparison_text, path)
                accessor_related, accessor_truncated = business.accessor_companions(comparison_text, path)
                # A single relation kind must not consume all four slots before
                # independent declared-return/accessor evidence can be checked.
                # This is fair lexical evidence sampling, not a semantic vote.
                queues = [list(typed_related), list(accessor_related), list(getter_related)]
                related, seen_targets = [], set()
                while len(related) < 4 and any(queues):
                    for queue in queues:
                        while queue:
                            record = queue.pop(0)
                            key = (record['path'], record['symbol'])
                            if key not in seen_targets:
                                seen_targets.add(key)
                                related.append(record)
                                break
                        if len(related) == 4:
                            break
                truncated |= typed_truncated or accessor_truncated or len(typed_related + accessor_related + getter_related) > 4
                getter_companions_truncated |= truncated
                enqueue_related(path, position, depth, related)
            native_symbols = operation_symbols(text, proposals[path]["operation_tokens"]) if path in proposals else []
            call_keys = {word.replace('_', '').lower() for word in features['function_calls']}
            actual_spellings = {word for word in re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", text)
                                if word.replace('_', '').lower() in call_keys}
            native_symbols = sorted(set(native_symbols) | actual_spellings)[:16]
            executable_methods = []
            if path in callable_candidates:
                declared_callable_symbols = declaration_symbols(text, sorted(callable_terms[path]))
                if executable_annotations and path.endswith('.java') and not is_test(path):
                    executable_methods = executable_method_declarations(text, callable_terms[path])
                    declared_callable_symbols.extend(row['symbol'] for row in executable_methods)
                exact_symbols = {row['symbol'] for row in executable_methods}
                other_symbols = sorted((set(native_symbols) | set(declared_callable_symbols)) - exact_symbols)
                native_symbols = (sorted(exact_symbols) + other_symbols)[:16]
            else:
                declared_callable_symbols = []
            clues = source_clues(text, sorted(candidates[path] | set(native_symbols)),
                                 test=is_test(path), sql=path.endswith(".sql"))
            executable_anchors = {(row['symbol'], row['line']) for row in executable_methods}
            if executable_methods:
                proposals[path]['annotated_callable_declarations'] = executable_methods
            if any(c['term'] in declared_callable_symbols and c['kind'] in ('function_definition', 'type_definition')
                   for c in clues):
                business_priority_paths.add(path)
            if (native is not None and path.endswith(('.cpp', '.cc', '.h', '.hpp')) and not is_test(path)
                    and native_origin_verified and depth < 2 and (path in business_priority_paths or
                        origin.get('confidence') == 'written_include_qualified_use_candidate')):
                related, gaps, truncated = native.candidates(text, path)
                native_gaps.extend({'source_path': path, **gap} for gap in gaps)
                native_truncated |= truncated
                enqueue_related(path, position, depth, related)
            if path in business_candidates:
                declared = {r['symbol'] for r in business_candidates[path]['indexed_declarations']}
                if (any(c['kind'] == 'function_definition' and c['term'] in declared for c in clues)
                        or any(c['kind'] == 'type_definition' and c['term'] == business_candidates[path].get('indexed_type') for c in clues)):
                    business_priority_paths.add(path)
                elif clue_strength(clues) < 3:
                    excluded_no_operation_evidence.append(path)
                    continue
            if relation_index is not None and not is_test(path):
                from .relation_index import anchor_navigation
                # Reuse the already charged bytes. Keep exact distinct index
                # anchors instead of forcing every symbol into one file request.
                requests = []
                for request in anchor_navigation(relation_hits, [path], inspected=True):
                    offset = request['anchor_byte_offset']
                    if (request['blob_id'] != blob or offset >= len(content)
                            or content[:offset].count(b'\n') + 1 != request['anchor_line']):
                        continue
                    request['request']['fragments'][0]['length'] = min(4096, len(content) - offset)
                    if (path, request['anchor_symbol'], offset) in execution_anchors and text.encode() == content:
                        from .native_branch_navigation import native_branch
                        branch = native_branch(sql, request['anchor_symbol'], text, len(content[:offset].decode(errors='ignore')))
                        if branch:
                            fragment = request['request']['fragments'][0]
                            fragment.update(offset=branch['offset'], length=min(fragment['length'],
                                            len(content) - branch['offset']),
                                            terms=list(dict.fromkeys([request['anchor_symbol'], branch['variable']])))
                            request['native_branch'] = branch
                    requests.append(request)
                actionable = [clue for clue in clues if clue['kind'] in ('function_definition','type_definition','code_reference')
                              and clue['term'].isidentifier() and len(clue['term']) <= 80]
                if actionable:
                    annotated = [clue for clue in actionable if clue['kind'] == 'function_definition'
                                 and (clue['term'], clue['line']) in executable_anchors]
                    anchor = max(annotated or actionable, key=lambda clue: clue_strength([clue]))
                    if annotated:
                        folding_paths[path] = {row['name'] for row in executable_methods
                                               if row['symbol'] == anchor['term'] and row['line'] == anchor['line']}
                    starts = [0] + [m.end() for m in re.finditer(b'\n',content)]
                    offset = starts[anchor['line']-1]
                    requests.insert(0 if annotated else len(requests),
                        {'path':path,'blob_id':blob,'anchor_line':anchor['line'],
                        'request':{'fragments':[{'path':path,'offset':offset,
                            'length':min(8192,len(content)-offset),'terms':[anchor['term']]}]}})
                source_requests.extend(requests)
            if proposals.get(path, {}).get('operation_id') == 'observed_switch_native_dependency':
                declared = {clue['term'] for clue in clues
                            if clue['kind'] in ('function_definition', 'type_definition')}
                if not is_test(path):
                    if (not declared.intersection(proposals[path]['operation_tokens'])
                            or not switch_native.unambiguous_native_code(text).strip()):
                        excluded_no_operation_evidence.append(path)
                        continue
                    switch_family.add(path)
                if path in switch_headers and (owners := switch_native.source_method_owners(
                        text, declared.intersection(switch_headers[path]))):
                    test = switch_native.companion_test(path, tree_paths)
                    if test and test not in inspected_paths:
                        switch_tests[test] = (owners, {'path': path, 'blob_id': blob,
                            'length': len(content), 'offset': 0, 'truncated': False, 'status': 'full_blob_read',
                            'sha256': hashlib.sha256(content).hexdigest()})
                        proposals[test] = switch_native.proposal(owners, 'written_source_and_named_native_test')
                        proposals[test]['assertion_source_path'] = path
                        candidates.setdefault(test, set()).update(owners)
                        inspection_order[position + 1:] = [test] + [
                            p for p in inspection_order[position + 1:] if p != test]
            if is_test(path) and path.endswith(('.cpp', '.cc')):
                from .test_assertion_links import native_links
                assertion_links = native_links(text, path, callable_names, read_test_support)
                if path in switch_tests:
                    switch_test_prefix_truncated |= partial
                    proposals[path]['first_pass_read'] = {'kind': 'prefix' if partial else 'full_blob',
                        'source_bytes_read': len(content), 'parsed_bytes': len(parsed), 'blob_size': size,
                        'prefix_sha256': hashlib.sha256(content).hexdigest()}
                    # The retrieved test must actually name its source header.
                    owners, source = switch_tests[path]
                    if proposals[source['path']]['written_include'] in switch_native.include_names(text):
                        assertion_links.extend(switch_native.native_output_assertions(text, owners, source))
                        assertion_links = assertion_links[:4]
                    if assertion_links:
                        switch_family.add(path)
            if not is_test(path):
                responsibility = implementation_evidence(text, clues, features)
            elif path.endswith(".groovy"):
                from .exception_test_clues import exception_test_clues
                from .test_helper_clues import literal_helper_queries
                helpers = literal_helper_queries(text, lambda query: relevant_query(query, features, policy))
                if helpers['candidates']:
                    helper_query_clues.append({'path': path, 'blob_id': blob, **helpers})
                error_forms = exception_test_clues(text, lambda query: relevant_query(query, features, policy))
                if error_forms['candidates']:
                    expected_exception_clues.append({'path': path, 'blob_id': blob, **error_forms})
                    from .test_assertion_links import expected_error_links
                    assertion_links = expected_error_links(text, path, error_forms['candidates'], read_test_support)
                extracted = literal_queries(text, predicate=lambda query: relevant_query(query, features, policy),
                                            prefer_unique=True)
                sql_scan = {key: extracted[key] for key in ("unresolved_calls", "queries_truncated")}
                # Only exact, simple local parameter forwarding may link a
                # literal helper query to a qt tag. The same eight-item cap,
                # golden read accounting and unreviewed-coverage gate apply.
                queries = extracted['queries'] + helpers['static_qt_queries']
                queries.sort(key=lambda query: not query['tag_unique_in_source'])
                sql_scan['queries_truncated'] |= len(queries) > 8
                for query in queries[:8]:
                    if not relevant_query(query["query"], features, policy):
                        continue
                    output_path = golden_path(path)
                    golden, output = read_golden(output_path) if output_path else ({"status": "unsupported_layout"}, None)
                    golden = dict(golden)
                    if output is not None:
                        golden.update(bind_golden(query, output))
                    sql_evidence.append({key: query[key] for key in ("tag", "line", "query_sha256", "tag_unique_in_source")} | {
                        "golden": golden, "semantic_match": "features_only",
                        "coverage": "unreviewed", "layout": "default_suite_data_layout",
                        "control_flow": "not_evaluated"})
            inspection = "inspected_lexically"
            if path in proposals and not clues and not assertion_links:
                excluded_no_operation_evidence.append(path)
                continue
            if clues and clue_strength(clues) == 0:
                excluded_comment_only.append(path)
                continue
        else:
            inspection_deferred.append(path)
            if proposals.get(path, {}).get('operation_id') == 'observed_switch_native_dependency':
                continue
            if path in business_candidates:
                business_priority_paths.add(path)  # Declaration metadata only; body remains deferred.
        direct_terms = direct_matches.get(path, set())
        direct_strength = clue_strength([item for item in clues if item["term"].lower() in {term.lower() for term in direct_terms}])
        implementation_incomplete = (len(responsibility) >= 16
                                     or any(record["status"] != "body_inspected" for record in responsibility)
                                     or any(sum(clue["kind"] == "function_definition" and clue["term"] == term
                                                for clue in clues) >= 6 for term in candidates[path] | set(native_symbols)))
        files.append({"path": path, "blob_id": blob,
                      "kind": "test" if is_test(path) else "source",
                      "matched_terms": sorted(candidates[path]), "editable": False,
                      "evidence_kind": "semantic_text_cooccurrence" if path in proposals else "exact_identifier_reference",
                      "semantic_role": "unreviewed", "operation_evidence": proposals.get(path, {}),
                      "native_symbol_candidates": native_symbols,
                      "direct_term_matches": sorted(direct_terms),
                      "direct_evidence_strength": direct_strength,
                      "inspection_status": inspection, "symbol_evidence": clues,
                      "implementation_evidence": responsibility, "sql_assertion_evidence": sql_evidence,
                      "implementation_evidence_incomplete": implementation_incomplete,
                      "sql_assertion_scan": sql_scan,
                      "assertion_coverage": "unreviewed", "static_assertion_links": assertion_links})
    files.sort(key=lambda item: (item['operation_evidence'].get('retrieval_priority', 0),
                                item['path'] not in switch_family,
                                item['path'] not in switch_paths or clue_strength(item['symbol_evidence']) < 3,
                                item['operation_evidence'].get('conversion_navigation_rank', 2),
                                item['operation_evidence'].get('companion_schedule_priority', 0),
                                item['path'] not in business_priority_paths and item['path'] not in companion_paths,
                                -item['operation_evidence'].get('score', 0) if item['path'] in business_priority_paths or item['path'] in companion_paths else 0,
                                -(item["direct_evidence_strength"] if item["direct_evidence_strength"] >= 3 else 0),
                                -item["operation_evidence"].get("score", 0), -clue_strength(item["symbol_evidence"]),
                                item["kind"] == "test", -len(item["matched_terms"]), item["path"]))
    semantic_terms = ({token for operation in features["operations"] for token in operation["symbol_tokens"]}
                      | set(features["conversion_target_types"][:4]))
    from .test_clue_selection import select_clues
    selected, deferred_test_clues = select_clues(files, max_files)
    from .source_context_selection import select_source_context
    observed_route_paths = {anchor['path'] for anchor in relation_hits
                            if features.get('observed_route') and anchor['kind'] == 'http_route'}
    selected, source_context_selection = select_source_context(selected, callable_paths=callable_candidates,
        behavior_anchor_paths=observed_route_paths | set(conversion_candidates))
    for deferred in source_context_selection['deferred']:
        deferred['already_accounted_read_bytes'] = source_read_bytes.get(deferred['path'], 0)
    source_context_selection['deferred_already_accounted_bytes'] = sum(
        row['already_accounted_read_bytes'] for row in source_context_selection['deferred'])
    assessment = assess_scope_and_tests(files, features, incomplete=bool(
        (relation_binding and (relation_binding['inspection_gaps'] or relation_binding.get('navigation_gaps'))) or
        truncated_terms or len(all_terms) > max_terms or len(ranked) > 64 or inspection_deferred
        or any(probe['truncated'] for probe in callable_probes)
        or switch_test_prefix_truncated or any(record['truncated'] for record in support_reads)
        or native_gaps or native_truncated or (native is not None and native.status != 'bound_file_names_only')
        or getter_companions_truncated or entry_type_mismatches
        or any(entry['gaps'] for entry in entry_records)
        or any(item["implementation_evidence_incomplete"] for item in files if item["kind"] == "source")
        or semantic_terms - set(semantic_probes) or len(features["conversion_target_types"]) > 4))
    hypothesis_schedule = None
    if relation_index is not None:
        from .investigation_hypotheses import schedule_hypotheses
        from .relation_index import deferred_navigation
        from .deferred_source_navigation import deferred_type_requests
        def tree_blob(path):
            raw = git_output(repo, 'ls-tree', '-z', baseline, '--', path).split(b'\0')[0]
            metadata, separator, name = raw.partition(b'\t')
            fields = metadata.split()
            if (separator and len(fields) == 3 and fields[0] in (b'100644', b'100755')
                    and name.decode() == path):
                return fields[2].decode()
            return None
        deferred_types, deferred_type_stats = deferred_type_requests(entry_records, tree_blob,
            helper_entries=helper_query_clues, declarations=business.declared_functions,
            written_companions=companion_records,
            read_paths=physically_read_paths)
        from .deferred_operation_navigation import deferred_operation_requests
        deferred_source_paths = [path for path in inspection_deferred if not is_test(path)]
        deferred_operations, deferred_operation_stats = deferred_operation_requests(
            deferred_source_paths, proposals, business.declarations_by_path, tree_blob,
            budget=8 - deferred_type_stats['metadata_tree_lookups'])
        deferred_operation_stats['test_paths_excluded'] = len(inspection_deferred) - len(deferred_source_paths)
        from .test_fragment_navigation import deferred_test_requests
        deferred_tests, deferred_test_stats = deferred_test_requests(
            [p for p in inspection_deferred if is_test(p)], candidates, callable_names, tree_blob,
            budget=8 - deferred_type_stats['metadata_tree_lookups'] - deferred_operation_stats['metadata_tree_lookups'])
        # Keep the verified declaration and the separately written execution
        # anchor available before deferred test text matches.
        preferred_paths = []
        if folding_paths:
            fold_path = next(iter(folding_paths))
            preferred_paths.append(fold_path)
            checked_requests = {(request['path'], request.get('anchor_symbol')) for request in source_requests}
            peers = [hit['path'] for hit in relation_hits if hit['kind'] == 'function_execution'
                     and hit['key'] in folding_paths[fold_path]
                     and (hit['path'], hit['symbol']) in checked_requests
                     and any(target['path'] == fold_path and target['kind'] == 'function_fold'
                             for target in hit['targets'])]
            preferred_paths.extend(peers[:1])
        hypothesis_schedule = schedule_hypotheses(files,
            navigation=deferred_navigation(relation_hits,inspection_deferred),source_requests=source_requests,
            written_dependencies=deferred_types,
            indexed_operations=deferred_operations,
            deferred_tests=deferred_tests,
            relations=relation_hits, preferred_paths=preferred_paths)
    files = selected
    # Detect input/source drift during the read; no reports or original artifacts are written.
    verify_contract(workspace_value=str(workspace), run_id=run_id, repo_value=binding["path"],
                    base_ref=binding["base_ref"])
    if sha256_file(contract_path) != input_hash or sha256_file(policy_path) != policy_hash:
        raise QualificationError("investigation input or semantics policy changed during retrieval; no report authorized")
    if relation_index is not None:
        from .index_binding import validate_index
        final_binding = validate_index(repo, relation_index, baseline)
        if final_binding['index_files_sha256']['relations.jsonl'] != relation_binding['relations_sha256']:
            raise QualificationError('relation index changed during source inspection')
        if final_binding['index_files_sha256']['symbols.jsonl'] != business.binding:
            raise QualificationError('symbol index changed during source inspection')
    report = {"schema_version": "cirrodata.localization-investigation/v1", "run_id": run_id,
            "mode": "investigation_only", "baseline_commit": baseline,
            "input_sha256": input_hash,
            "status": "clues_found" if any(item["symbol_evidence"] for item in files) else "evidence_required",
            "search_terms": terms, "files": files,
            "problem_features": features,
            "semantics_policy_sha256": policy_hash,
            "review_assessment": assessment,
            "broad_terms": broad_terms,
            "test_review_candidates": [item["path"] for item in files if item["kind"] == "test"],
            "budget": {"max_files": max_files, "max_terms": max_terms, "max_hits_per_term": 64,
                       "matched_files": len(candidates), "selected_files": len(files),
                       "matched_files_is_lower_bound": bool(truncated_terms) or any(probe['truncated'] for probe in callable_probes),
                       "semantic_probe_terms": semantic_probes,
                       "total_search_probes": len(terms) + len(semantic_probes) + len(callable_probes),
                       "callable_declaration_probes": callable_probes,
                       "semantic_probes_truncated": bool(
                           ({token for operation in features["operations"] for token in operation["symbol_tokens"]}
                            | set(features["conversion_target_types"][:4])) - set(semantic_probes)),
                       "semantic_type_budget_truncated": len(features["conversion_target_types"]) > 4,
                       "max_inspected_files": 64, "max_blob_bytes": 65536, "max_source_bytes": 262144,
                       "inspected_files": inspected_files, "inspected_bytes": inspected_bytes,
                       "golden_files": golden_files, "golden_bytes": golden_bytes,
                       "golden_deferred": golden_deferred,
                       "deferred_test_review": deferred_test_clues,
                       "source_context_selection": source_context_selection,
                       "unreviewed_expected_exception_tests": expected_exception_clues,
                       "unreviewed_sql_helper_tests": helper_query_clues,
                       "test_assertion_support_reads": support_reads,
                       "named_test_metadata": test_metadata,
                       "inspection_deferred": inspection_deferred, "excluded_comment_only": excluded_comment_only,
                       "excluded_no_operation_evidence": excluded_no_operation_evidence,
                       "files_truncated": len(ranked) > max_files,
                       "terms_truncated": len(all_terms) > max_terms, "hit_limit_terms": truncated_terms},
            "allowed_files": [], "allowed_test_files": [], "required_tests": [],
            "automatic_mutation_authorized": False, "semantic_correctness": "not_evaluated",
            "next_action": "Review source responsibility and assertion coverage; mapping and Manifest gates remain required."
                           if files else "Provide a concrete function/symbol in a new frozen task input; preserve this run.",
            "claim": "Read-only lexical definition/reference clues, not an AST, Context Pack, Manifest, confirmed root cause or test coverage."}
    if relation_index is not None:
        from .relation_index import deferred_navigation
        report['budget']['deferred_navigation'] = deferred_navigation(relation_hits, inspection_deferred)
        report['budget']['conversion_entry_navigation'] = conversion_navigation
        report['budget']['deferred_written_dependencies'] = {'candidates': deferred_types, **deferred_type_stats}
        report['budget']['deferred_indexed_operations'] = {'candidates': deferred_operations, **deferred_operation_stats,
            'shared_metadata_tree_lookup_limit': 8}
        report['budget']['deferred_test_fragments'] = {'candidates': deferred_tests, **deferred_test_stats,
            'shared_metadata_tree_lookup_limit': 8}
        from .helper_continuations import declaration_catalog
        report['budget']['helper_declaration_catalog'] = declaration_catalog(
            business.declared_functions, files + deferred_types + deferred_tests,
            indexed_files=native.helper_files)
        report['budget']['candidate_sampling'] = {
            'strategy': 'parent_directory_round_robin/v1',
            'group_semantics': 'lexical_path_parent_not_confirmed_module',
            'candidate_groups': len({path.rpartition('/')[0] or '.' for path in ranked}),
            'scheduled_paths': inspection_order[:64],
            'deferred_paths': inspection_order[64:],
            'final_selection': 'evidence_ranked_not_group_quota',
        }
        report['budget']['hypothesis_schedule'] = hypothesis_schedule
        report['budget']['dependency_boundaries'] = dependency_boundaries
        report['budget']['business_navigation'] = {**business.stats(), 'getter_companions': [r for r in companion_records if r['confidence'] == 'declared_getter_return_candidate'],
            'entry_method_evidence': entry_records,
            'entry_type_mismatches': entry_type_mismatches,
            'written_receiver_companions': [r for r in companion_records if r['confidence'] == 'written_receiver_type_candidate'],
            'declared_parent_companions': [r for r in companion_records if r['confidence'] == 'declared_parent_type_candidate'],
            'accessor_pair_companions': [r for r in companion_records if r['confidence'] == 'lexical_accessor_pair_candidate'],
            'getter_companions_truncated': getter_companions_truncated,
            'getter_companions_are_necessary_files': False, 'max_companions_per_source': 4,
            'companion_additional_depth': 2, 'companion_depths': companion_depth}
        report['budget']['native_companions'] = {**native.stats(), 'gaps': native_gaps,
            'truncated': native_truncated, 'records': [r for r in companion_records
                if r['confidence'] == 'written_include_qualified_use_candidate'],
            'shared_metadata_byte_limit': 64 * 1024 * 1024,
            'shared_metadata_bytes': business.bytes + native.bytes}
        report.update(schema_version='cirrodata.localization-investigation/v2', relation_evidence=relation_hits,
                      relation_binding=relation_binding, input_projection='behavior-v1')
    return report
