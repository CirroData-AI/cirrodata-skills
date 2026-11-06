"""Explicit source links for hypothesis comparison, never ownership decisions."""
from __future__ import annotations

import hashlib


def duty_checks(kind: str) -> list[str]:
    """Checks to perform, not claims that the indexed relation owns behavior."""
    if kind in ('function_registration','function_fold','function_execution'):
        return ['compare_registered_signature_and_nullable_arguments',
                'compare_folded_and_row_execution_results', 'seek_delegated_or_unsupported_path']
    if kind in ('grammar_entry','grammar_label','grammar_visitor'):
        return ['trace_parsed_clause_to_visitor', 'check_validation_before_delegation',
                'seek_alternate_statement_or_analysis_path']
    if kind in ('http_route','java_inheritance'):
        return ['check_handler_and_inherited_guards', 'trace_explicit_delegation_and_auth_context',
                'seek_override_or_unregistered_runtime_route']
    if kind in ('http_member_delegation','java_method_delegation'):
        return ['compare_handler_return_call_and_declared_method_body',
                'seek_overload_override_injection_or_different_runtime_receiver',
                'do_not_treat_declared_type_as_runtime_dispatch']
    if kind in ('java_guard_field_reference','java_method_guard_reference','http_guard_field_reference'):
        return ['compare_guard_use_and_exact_static_field_declaration',
                'check_defaults_runtime_updates_and_other_guard_branches',
                'do_not_infer_configuration_value_from_declaration_only']
    if kind in ('protocol_type_reference','protocol_import'):
        return ['check_request_or_response_field_contract', 'trace_serialization_boundary',
                'check_explicit_import_package_and_include_root',
                'seek_default_value_or_version_mismatch']
    if kind in ('protocol_rpc_method','rpc_override_declaration','rpc_method_definition'):
        return ['compare_protocol_package_service_and_both_parameter_types',
                'inspect_declared_override_and_exact_qualified_method_body',
                'seek_alternate_subclass_codegen_options_and_runtime_registration',
                'do_not_treat_signature_match_as_runtime_dispatch_or_root_cause']
    if kind in ('test_include','source_include','build_file_reference',
                'build_target_reference','build_test_reference','build_test_source_candidate','build_explicit_file_membership'):
        return ['check_literal_dependency_and_build_conditions', 'seek_runtime_implementation_owner',
                'check_actual_configured_target_and_test_command',
                'do_not_infer_test_assertion_coverage_from_dependency']
    if kind in ('build_variable_reference','build_variable_file_reference','build_source_pattern',
                'build_source_exclusion'):
        return ['trace_ordered_variable_definitions_and_mutations',
                'check_conditions_exclusions_and_actual_configuration',
                'do_not_treat_git_glob_candidate_as_compiled_source_or_test_coverage']
    return ['verify_implementation_responsibility', 'seek_competing_owner_and_counterevidence']


def navigation_chains(edges: list[dict], *, limit: int = 16) -> dict:
    """At most two existing directed edges sharing an exact middle anchor."""
    def node(edge, side):
        return tuple(edge[side+'_'+name] for name in ('path','blob_id','symbol','line')) + (edge.get(side+'_byte_offset'),)
    chains=[]
    truncated=False
    for first in edges:
        for second in edges:
            if (node(first,'target') != node(second,'source')
                    or node(first,'source') == node(second,'target') or first == second):
                continue
            if len(chains)==limit:
                truncated=True
                break
            chains.append({'edges':[first,second], 'basis':'exact_index_anchor_join_not_call_graph',
                           'review_tasks':list(dict.fromkeys(duty_checks(first['kind'])+duty_checks(second['kind']))),
                           'root_cause_confirmed':False,'automatic_selection':False})
        if truncated:break
    return {'chains':chains,'chains_truncated':truncated,'chain_limit':limit}


def group_id(path: str) -> str:
    group = path.rpartition('/')[0] or '.'
    return hashlib.sha256(group.encode()).hexdigest()[:16]


def comparison_links(relations: list[dict], *, limit: int = 32) -> dict:
    edges = {}
    unresolved = []
    for source in relations:
        if source.get('resolution') == 'unresolved':
            unresolved.append({'path':source['path'],'blob_id':source['blob_id'],
                               'kind':source['kind'],'symbol':source['symbol']})
        for target in source.get('targets', []):
            identity = (source['path'],source['blob_id'],source['symbol'],source['kind'],source.get('key',''),
                        source.get('signature_role',''),source.get('referenced_type',''),
                        source.get('reference_byte_offset', -1),
                        source['line'], source.get('byte_offset', -1),
                        target['path'],target['blob_id'],target['symbol'],target['line'],target.get('byte_offset', -1))
            edges[identity] = {
                'kind':source['kind'], 'source_anchor_key':source.get('key',''),
                **({key:source[key] for key in ('signature_role','referenced_type','referenced_member',
                    'target_qualified_name','receiver_kind','handler_symbol','target_gap',
                    'literal_path','target_key','link_basis','build_conditions','configuration_status',
                    'target_variable','operation','recursive','service_type','owner_type','request_type','response_type',
                    'navigation_parent','reference_role','reference_byte_offset','reference_line',
                    'guard_expression','body_continuation_depth','discovered_from','test_coverage_status',
                    'provenance_steps','via_targets','target_lookup_gap','guard_polarity','membership_basis',
                    'whole_glob_gap','exclusion_candidates','registration_anchors','membership_status',
                    'exclusions_truncated','matching_exclusion_candidates') if key in source}),
                'source_path':source['path'],'source_blob_id':source['blob_id'],
                'source_symbol':source['symbol'],'source_line':source['line'],
                'target_path':target['path'],'target_blob_id':target['blob_id'],
                'target_symbol':target['symbol'],'target_line':target['line'],
                **({'source_byte_offset':source['byte_offset']} if 'byte_offset' in source else {}),
                **({'target_byte_offset':target['byte_offset']} if 'byte_offset' in target else {}),
                'source_group_id':group_id(source['path']),'target_group_id':group_id(target['path']),
                'basis':'explicit_index_navigation_not_semantic_ownership',
                'root_cause_confirmed':False}
    ordered = [edges[key] for key in sorted(edges)]
    # A many-file glob must not crowd its own explicit variable-use edge out
    # of the existing 32-edge budget. Keep original query edges before their
    # single bounded continuation; legacy reports without continuations retain
    # the previous ordering. This is navigation, not source ownership ranking.
    if any('navigation_parent' in edge for edge in ordered):
        ordered=[edge for edge in ordered if 'navigation_parent' not in edge]+[
            edge for edge in ordered if 'navigation_parent' in edge]
    return {'status':'review_required' if ordered or unresolved else 'no_explicit_links',
            'edges':ordered[:limit],'edges_truncated':len(ordered)>limit,'edge_limit':limit,
            'unresolved':unresolved[:limit],'unresolved_truncated':len(unresolved)>limit,
            'automatic_selection':False, **navigation_chains(ordered[:limit])}
