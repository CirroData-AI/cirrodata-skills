"""Historical domain evidence, not new routing, independent truth, or runtime proof."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from evaluation.operators.build_v018_consolidated_review import AUTH_HINTS, JAVA
from evaluation.operators.archive_v018_business_development import verify_inventory


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(repo, *args):
    return subprocess.check_output(['git', '--no-replace-objects', '-C', str(repo), *args])


def method(text, name):
    """Extract the narrow, brace-balanced numeric methods, not arbitrary C++."""
    matches = list(re.finditer(r'    static UnsignedCppType ' + re.escape(name) + r'\([^)]*\) \{', text))
    if len(matches) != 1:
        raise ValueError('unique exact numeric method required: ' + name)
    start = matches[0].start()
    opening = text.index('{', start)
    depth = 1
    for end in range(opening + 1, len(text)):
        depth += (text[end] == '{') - (text[end] == '}')
        if depth == 0:
            return text[start:end+1], text[:start].count('\n') + 1
    raise ValueError('unclosed numeric method')


def signed_zero_probe(text, output):
    methods = [method(text, name) for name in ('encode_float', 'float_to_int_bits', 'sortable_float_bits')]
    body = '\n'.join(m[0] for m in methods)
    probe = ('#include <cmath>\n#include <cstdint>\n#include <cstring>\n#include <type_traits>\n'
        '#include <iostream>\n#include <iomanip>\n'
        'template<class T, class U> struct Probe { using CppType=T; using UnsignedCppType=U;\n' + body + '\n};\n'
        'template<class T, class U> void run(const char* name) {\n'
        ' T n=-T(0), p=T(0); constexpr U sign=U(1) << (sizeof(U)*8-1);\n'
        ' U a=Probe<T,U>::encode_float(n)^sign, b=Probe<T,U>::encode_float(p)^sign;\n'
        ' std::cout << name << " native_equal=" << (n==p) << " negative_key=" << std::hex\n'
        ' << a << " positive_key=" << b << std::dec << " keys_differ=" << (a!=b) << "\\n";\n'
        '}\nint main(){run<float,uint32_t>("FLOAT");run<double,uint64_t>("DOUBLE");}\n')
    (output / 'signed-zero-probe.cpp').write_text(probe)
    compiler = shutil.which('clang++')
    if compiler is None:
        raise ValueError('local C++ compiler required for standalone semantic probe')
    version = subprocess.check_output([compiler, '--version']).decode()
    with tempfile.TemporaryDirectory(prefix='v018-zero-probe-') as directory:
        binary = Path(directory) / 'probe'
        process = subprocess.run([compiler, '-std=c++17', '-O0', str(output / 'signed-zero-probe.cpp'),
                                  '-o', str(binary)], capture_output=True, text=True, timeout=30)
        (output / 'signed-zero-compile.log').write_text(process.stdout + process.stderr)
        if process.returncode:
            raise ValueError('standalone probe compilation failed; retain failed package')
        result = subprocess.check_output([str(binary)], timeout=10).decode()
    if result != ('FLOAT native_equal=1 negative_key=7fffffff positive_key=80000000 keys_differ=1\n'
                  'DOUBLE native_equal=1 negative_key=7fffffffffffffff positive_key=8000000000000000 keys_differ=1\n'):
        raise ValueError('standalone signed-zero result differs from expected exact-method behavior')
    (output / 'signed-zero-result.log').write_text(result)
    return {'scope': 'host_semantic_probe_extracted_methods_not_doris_runtime',
        'compiler': version, 'compile_flags': ['-std=c++17', '-O0'],
        'methods': [{'line': line, 'sha256': hashlib.sha256(body.encode()).hexdigest()} for body, line in methods],
        'runtime_cluster_reproduction': False, 'unique_fix_side_determined': False}


def freeze(root, output, doris31, storage, auth403, authmaster):
    specs = [
        ('issue-60213-cloud-restore-state', doris31, '7f5ba43de6c7f148e1dacdb7cb838394d2ec1537',
         root / 'evaluation/global-investigation-v1/inputs/issue-60213-cloud-restore-state.yaml',
         [JAVA + 'backup/RestoreJob.java', JAVA + 'cloud/backup/CloudRestoreJob.java',
          JAVA + 'persist/gson/GsonUtils.java',
          'fe/fe-core/src/test/java/org/apache/doris/backup/RestoreJobTest.java',
          'fe/fe-core/src/test/java/org/apache/doris/cloud/backup/CloudRestoreJobTest.java'],
         ['RestoreJob serializes replica allocation and properties; a missing-persistence-only explanation is contradicted.',
          'GsonUtils invokes the dynamic GsonPostProcessable hook; CloudRestoreJob overrides it without super.gsonPostProcess, unlike the parent reserveReplica restoration.',
          'Cloud resetTabletForRestore ignores replicaAlloc but creates a CloudReplica; this may be deliberate Cloud allocation semantics, not evidence that source allocation must be copied.'],
         ['Need actual replay class and before/after reserveReplica/properties/replica allocation metadata; do not equate two competing mechanisms.',
          'Existing RestoreJobTest and CloudRestoreJobTest are unreviewed test clues, not required tests.']),
        ('historical-storage-68715-v1', storage, '0c29961f45ee976ef61c6a5dfe7b38b40a6ec131',
         root / 'evaluation/evidence/0.18.0/clean-98c83ab-extensions-v1/committed-arms/workspace/inputs/historical-storage-68715-v1/input.json',
         ['be/src/storage/key_coder.h', 'be/src/storage/key_coder.cpp',
          'be/src/storage/index/inverted/inverted_index_writer.cpp',
          'be/src/storage/index/inverted/inverted_index_reader.cpp',
          'be/src/storage/index/bkd_field_encoding.h', 'be/src/storage/index/bkd_field_encoding.cpp',
          'be/test/storage/key_coder_test.cpp', 'be/test/storage/segment/inverted_index_reader_test.cpp'],
         ['Writer add_value uses full_encode_ascending; reader equality constructs both closed bounds through encode_bkd_field_ascending.',
          'The shared BKD helper dispatches by index field type and delegates to the key coder; correct type dispatch does not normalize signed zero.',
          'Existing FloatOrdering/FloatSpecialValues explicitly expect distinct -0 and +0 encodings. Global coder normalization may violate that contract; inspect predicate range normalization and SQL equality semantics before choosing a modification side.'],
         ['Need end-to-end indexed-versus-scan results on the reported baseline; no Doris service was started.',
          'The original autonomous prediction did not discover this chain. New analyst evidence is supplemental, not a replacement prediction or independent label.']),
    ]
    for cid, repo, commit in [('historical-auth-61631-v1', auth403, 'e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c'),
                              ('historical-auth-67345-v1', authmaster, '4a9956e0a9355407b0388001b1f1d7c70ea22cd0')]:
        specs.append((cid, repo, commit,
            root / ('evaluation/evidence/0.18.0/clean-98c83ab-extensions-v1/committed-arms/workspace/inputs/' + cid + '/input.json'),
            AUTH_HINTS[cid]['paths'], AUTH_HINTS[cid]['questions'],
            ['Existing human source-role approvals remain valid; this package adds no approval or coverage classification.',
             '61631 retains its reviewer-confirmed FE analysis/rewrite domain, not relabeled to fill auth/transaction.',
             'An explicit permission call in one method is not proof of runtime authorization or the absence of upstream checks.']))
    for cid, repo, commit, *rest in specs:
        if git(repo, 'rev-parse', 'HEAD').decode().strip() != commit or git(repo, 'status', '--porcelain', '--untracked-files=all'):
            raise ValueError('exact clean historical source required: ' + cid)
    output.mkdir(parents=True, exist_ok=False)
    (output / 'sources').mkdir()
    (output / 'inputs').mkdir()
    rows = []
    for cid, repo, commit, input_path, paths, observations, gaps in specs:
        target = output / 'inputs' / input_path.name
        if target.exists():
            target = output / 'inputs' / (cid + input_path.suffix)
        shutil.copyfile(input_path, target)
        sources = []
        for path in paths:
            blob = git(repo, 'rev-parse', commit + ':' + path).decode().strip()
            raw = git(repo, 'cat-file', 'blob', blob)
            if hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != blob:
                raise ValueError('Git blob bytes do not match exact tree')
            source = output / 'sources' / (blob + '.blob')
            if not source.exists():
                source.write_bytes(raw)
            sources.append({'path': path, 'blob_id': blob, 'source': str(source.relative_to(output)),
                'sha256': sha(source), 'size_bytes': len(raw),
                'role': 'test_clue_pending_assertion_review' if '/test/' in path else 'source_duty_evidence_not_edit_permission'})
        rows.append({'case_id': cid, 'baseline_commit': commit, 'input': str(target.relative_to(output)),
            'input_sha256': sha(target), 'sources': sources, 'analyst_observations': observations,
            'remaining_evidence_gaps': gaps, 'historical_development_not_held_out': True,
            'original_predictions_preserved': True, 'new_human_approval': None, 'runtime_executed': False})
    raw = git(storage, 'show', '0c29961f45ee976ef61c6a5dfe7b38b40a6ec131:be/src/storage/key_coder.h').decode()
    probe = signed_zero_probe(raw, output)
    data = {'format': 'historical-domain-duty-evidence/v2', 'cases': rows,
        'signed_zero_probe': probe, 'quality_cases_added': 0, 'source_labels_added': 0,
        'required_tests': [], 'allowed_files': [], 'automatic_mutation_authorized': False,
        'runtime_executed': False, 'release_ready': False}
    (output / 'domain-duties.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    shutil.copyfile(Path(__file__), output / 'operator.py')
    members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
               for p in sorted(output.rglob('*')) if p.is_file()]
    (output / 'inventory.json').write_text(json.dumps({'files': members}, indent=2) + '\n')
    return {'members': verify_inventory(output), 'inventory_sha256': sha(output / 'inventory.json'),
            'historical_cases': len(rows), 'new_human_approvals': 0, 'quality_cases_added': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'output', 'doris31', 'storage', 'auth403', 'authmaster'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(freeze(args.root.resolve(), args.output.resolve(), args.doris31.resolve(),
                            args.storage.resolve(), args.auth403.resolve(), args.authmaster.resolve())))
