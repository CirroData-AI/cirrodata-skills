"""Path-free, branch-neutral text co-occurrence for read-only investigation."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from .sql_problem_features import identifier_parts


def operation_candidates(features: dict, lookup: Callable[[str], set[str]], *, budget: int) -> tuple[dict, list[str]]:
    cache: dict[str, set[str]] = {}
    proposals: dict[str, dict] = {}

    def search(term: str) -> set[str]:
        if term not in cache and len(cache) < budget:
            cache[term] = lookup(term)
        return cache.get(term, set())

    for operation in features["operations"]:
        token_paths = [search(token) for token in operation['symbol_tokens']]
        operation_paths = (set.intersection(*token_paths) if operation.get('require_all_symbols') and token_paths
                           else set.union(set(), *token_paths))
        type_paths = {token: search(token) for token in features["conversion_target_types"][:4]}
        for path in sorted(operation_paths):
            types = sorted(token for token, paths in type_paths.items() if path in paths)
            stem_tokens = identifier_parts(Path(path).stem)
            path_operation = sorted(stem_tokens & set(operation["symbol_tokens"]))
            context = sorted(stem_tokens & set(operation.get('retrieval_context_tokens', operation["context_tokens"])))
            if not types and not path_operation and not (context and operation.get('require_all_symbols')):
                continue
            if (not types and not operation.get('require_all_symbols') and path_operation
                    and set(path_operation) <= set(context) and not set(context) - set(path_operation)):
                continue
            score = 2 * len(types) + 4 * len(context) + 2 * (len(path_operation) if operation.get('require_all_symbols') else bool(path_operation))
            proposal = {"operation_id": operation["id"], "operation_tokens": operation["symbol_tokens"],
                        "retrieval_priority": operation.get('retrieval_priority', 0),
                        "type_references": types, "filename_context": context,
                        "filename_operation": path_operation, "score": score,
                        "confidence": "text_cooccurrence_only"}
            if path not in proposals or (proposal['retrieval_priority'], -proposal['score']) < (proposals[path]['retrieval_priority'], -proposals[path]['score']):
                proposals[path] = proposal
    return proposals, list(cache)
