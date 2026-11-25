from pathlib import PurePosixPath

from cirrodata_skills import switch_native_navigation as navigation
from cirrodata_skills.switch_native_navigation import native_output_assertions


def test_native_pair_uses_written_includes_and_an_unambiguous_definition():
    reader = 'src/cache/record_cache_reader.cpp'
    writer = 'src/cache/record_cache_writer.cpp'
    codec = 'src/common/packet_codec.h'
    impl = 'src/cache/decode_message.cpp'
    paths = {reader, writer, codec, impl, 'src/cache/decode_message.h'}
    declarations = {codec: [{'name': 'PacketCodec'}, {'name': 'pack_value'}],
                    impl: [{'name': 'decode_message'}]}
    assert navigation.pair([reader], paths) == (reader, writer)
    assert not navigation.pair([reader], paths - {writer})

    seed = '''
#include "common/packet_codec.h"
#include "cache/decode_message.h"
using cache::decode_message;
auto read(PacketCodec* codec) { return decode_message(codec); }
'''
    peer = '''
#include "common/packet_codec.h"
void write() { packet_codec->pack_value(); }
'''
    calls = navigation.evidence(seed, peer, PurePosixPath(reader).parent, paths, declarations)
    assert list(calls) == [impl, codec]
    assert calls[codec]['assertion_names'] == ['pack_value']
    assert codec not in navigation.evidence(seed, peer.replace('packet_codec->', 'different_codec->'),
                                             PurePosixPath(reader).parent, paths, declarations)
    assert not navigation.evidence('#if 0\n' + seed + '#endif\n', peer,
                                   PurePosixPath(reader).parent, paths, declarations)
    assert not navigation.evidence(seed, '#ifdef FEATURE\n' + peer + '#endif\n',
                                   PurePosixPath(reader).parent, paths, declarations)


def test_include_and_same_name_test_are_discovery_only():
    assert navigation.include_names('''
/*
#include "comment.h"
*/
auto data = R"(
#include "raw.h"
)";
#include "real.h"
''') == {'real.h'}
    path = 'src/shared/packet_codec.h'
    one = 'test/shared/packet_codec_test.cpp'
    also = 'test/other/test_packet_codec.cpp'
    assert navigation.companion_test(path, {one}) == one
    assert navigation.companion_test(path, {one, also}) is None


def test_prefix_can_link_only_the_read_local_output_assertion():
    text = """
template <int width>
std::string serialize(int input) {
    std::string result;
    PacketCodec<width>::pack_value(&input, &result);
    return result;
}
constexpr int payload = 10'000;
TEST(PacketCodecTest, Bytes) {
    std::string bytes = serialize<4>(payload);
    EXPECT_EQ("result", inspect_bytes(bytes.data(), bytes.size()));
}
"""
    source_read = {'path': 'src/shared/packet_codec.h'}
    header = '''
template <int width>
class PacketCodec {
    static void pack_value(int* input, std::string* result) {
        result->append(*input, width);
    }
};
'''
    owners = navigation.source_method_owners(header, {'pack_value'})
    assert owners == {'pack_value': {('PacketCodec', True)}}
    assert not navigation.source_method_owners('#if 0\n' + header + '#endif\n', {'pack_value'})
    links = native_output_assertions(text, owners, source_read)
    assert len(links) == 1
    assert links[0]['kind'] == 'native_local_output_assertion'
    assert links[0]['support'] == [source_read]
    assert links[0]['required_test_authority'] is False
    before_assertion = text[:text.index('    EXPECT_EQ')]
    assert not native_output_assertions(before_assertion, owners, source_read)
    assert not native_output_assertions(text.replace('    EXPECT_EQ', '    bytes.clear();\n    EXPECT_EQ'),
                                        owners, source_read)
    assert not native_output_assertions(text + '\nstd::string serialize(int x) { return {}; }',
                                        owners, source_read)

    assert not native_output_assertions('/* start of an unfinished comment\n' + text,
                                        owners, source_read)
    assert not native_output_assertions('#if 0\n' + text + '#endif\n', owners, source_read)
    assert not native_output_assertions('#ifdef FEATURE\n' + text + '#endif\n', owners, source_read)
    assert not native_output_assertions('auto raw = R"(\n' + text, owners, source_read)
    assert links[0]['source_owner'] == 'PacketCodec'
    for expression in ('record.bytes', 'record . bytes', 'record -> bytes', 'Scope::bytes'):
        assert not native_output_assertions(text.replace('inspect_bytes(bytes.data(), bytes.size())', expression),
                                            owners, source_read)
    assert not native_output_assertions(text.replace('PacketCodec<', 'DifferentCodec<'), owners, source_read)


def test_short_prefix_fails_before_a_body_can_be_admitted(tmp_path, monkeypatch):
    import pytest

    from cirrodata_skills import localization_investigation as investigation
    from cirrodata_skills.qualification import QualificationError

    monkeypatch.setattr(investigation, 'git_prefix', lambda repo, blob, limit: b'incomplete')
    with pytest.raises(QualificationError, match='short investigation blob read'):
        investigation.read_inspection_blob(tmp_path, 'a' * 40, 70000, 65536)
