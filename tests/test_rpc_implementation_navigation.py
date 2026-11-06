import unittest

from cirrodata_skills.investigation_relations import comparison_links
from cirrodata_skills.relation_index import extract_anchors,resolve_anchors


PROTO='package wire; option cc_generic_services = true; message Request {} message Reply {} '
PROTO+='service Worker { rpc run_task(Request) returns (Reply); }'
ARGS='google::protobuf::RpcController* controller, const Request* request, Reply* reply, google::protobuf::Closure* done'
HEADER='namespace wire { class Handler : public Worker { void run_task('+ARGS+') override; }; }'
BODY='namespace wire { void Handler::run_task('+ARGS+') { finish(); } }'


class RpcImplementationNavigationTest(unittest.TestCase):
    def anchors(self,sources):
        return resolve_anchors([r for path,text in sources.items()
            for r in extract_anchors(path,text,'a'*40,complete=True)])

    def test_exact_service_signature_override_and_body_form_a_cross_file_chain(self):
        records=self.anchors({'idl/api.proto':PROTO,'include/handler.h':HEADER,'src/handler.cpp':BODY})
        method=next(r for r in records if r['kind']=='protocol_rpc_method')
        self.assertEqual(['include/handler.h'],[t['path'] for t in method['targets']])
        override=next(r for r in records if r['kind']=='rpc_override_declaration')
        self.assertEqual({'idl/api.proto','src/handler.cpp'},{t['path'] for t in override['targets']})
        chain=comparison_links(records)['chains']
        self.assertTrue(any(c['edges'][0]['source_path']=='idl/api.proto' and
            c['edges'][1]['target_path']=='src/handler.cpp' for c in chain))
        self.assertTrue(all(not c['root_cause_confirmed'] and not c['automatic_selection'] for c in chain))
        self.assertTrue(all(r['semantic_resolution']=='not_evaluated' for r in records))

    def test_same_method_wrong_package_response_type_and_owner_are_not_implementations(self):
        records=self.anchors({'idl/api.proto':PROTO,'include/handler.h':HEADER,
            'wrong/foreign.h':HEADER.replace('namespace wire','namespace foreign'),
            'wrong/signature.h':HEADER.replace('Reply* reply','OtherReply* reply'),
            'wrong/owner.cpp':BODY.replace('Handler::','OtherHandler::'),
            'src/handler.cpp':BODY})
        method=next(r for r in records if r['kind']=='protocol_rpc_method')
        self.assertEqual(['include/handler.h'],[t['path'] for t in method['targets']])
        override=next(r for r in records if r['kind']=='rpc_override_declaration' and r['path']=='include/handler.h')
        self.assertNotIn('wrong/owner.cpp',{t['path'] for t in override['targets']})
        self.assertNotIn('wrong/signature.h',{t['path'] for t in method['targets']})

    def test_aliases_anonymous_scopes_raw_strings_and_disabled_codegen_do_not_resolve(self):
        records=self.anchors({'idl/api.proto':PROTO.replace('= true','= false'),
            'include/handler.h':HEADER,
            'wrong/alias.h':HEADER.replace('namespace wire {','namespace wire { using Request = foreign::Request;'),
            'wrong/anonymous.cpp':'namespace { '+BODY+' }',
            'wrong/raw.cpp':'const char* text=R"tag('+BODY+')tag"; // '+HEADER})
        self.assertFalse(any(r['kind']=='protocol_rpc_method' for r in records))
        self.assertFalse(any(r['kind'] in ('rpc_method_definition','rpc_override_declaration') and
            r['path'].startswith('wrong/') for r in records))
        actual=next(r for r in records if r['kind']=='rpc_override_declaration')
        self.assertEqual([],actual['targets'])

    def test_multiple_matching_declarations_are_preserved_not_chosen_as_runtime_owner(self):
        records=self.anchors({'idl/api.proto':PROTO,'one/handler.h':HEADER,
            'two/handler.h':HEADER,'src/handler.cpp':BODY})
        method=next(r for r in records if r['kind']=='protocol_rpc_method')
        self.assertEqual({'one/handler.h','two/handler.h'},{t['path'] for t in method['targets']})
        body=next(r for r in records if r['kind']=='rpc_method_definition')
        self.assertEqual(2,len(body['targets']))

    def test_duplicate_qualified_protocol_declarations_do_not_collapse_to_a_unique_signature(self):
        ambiguous=PROTO.replace('message Request {}',
                                'message Request {} message Request { int32 other = 1; }')
        records=self.anchors({'idl/api.proto':ambiguous,'include/handler.h':HEADER,'src/handler.cpp':BODY})
        method=next(r for r in records if r['kind']=='protocol_rpc_method')
        self.assertEqual([],method['targets'])
        self.assertEqual('protocol_signature_missing_or_ambiguous',method['target_gap'])
        override=next(r for r in records if r['kind']=='rpc_override_declaration')
        self.assertNotIn('idl/api.proto',{t['path'] for t in override['targets']})


if __name__=='__main__':unittest.main()
