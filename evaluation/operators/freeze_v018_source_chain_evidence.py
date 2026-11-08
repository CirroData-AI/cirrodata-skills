"""Analyst-assisted exact-source counterevidence, not independent role labels."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from evaluation.operators.build_v018_consolidated_review import AUTH_HINTS


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(output, auth403, authmaster, doris41, clucene):
    def git(repo, *args):
        return subprocess.check_output(['git', '--no-replace-objects', '-C', str(repo), *args])
    sources = [(auth403, 'e9096296b8b8fc9f44d43dbe58477dcbc7af5f7c'),
               (authmaster, '4a9956e0a9355407b0388001b1f1d7c70ea22cd0'),
               (doris41, '5dbec55b399c2c4323f565bb2c6745cacb574416'),
               (clucene, '08d45e541fef1e48dc4ab00d2d5fde9569b49ee3')]
    for repo, commit in sources:
        if git(repo, 'rev-parse', 'HEAD').decode().strip() != commit or git(repo, 'status', '--porcelain'):
            raise ValueError('accurate clean source required')
    link = git(doris41, 'ls-tree', 'HEAD', 'contrib/clucene').decode().split()
    if link[:3] != ['160000', 'commit', sources[-1][1]]:
        raise ValueError('dependency not bound by exact Doris gitlink')
    output.mkdir(parents=True, exist_ok=False)
    (output / 'sources').mkdir()
    rows = []
    for cid, repo in [('historical-auth-61631-v1', auth403), ('historical-auth-67345-v1', authmaster)]:
        rows.append((cid, repo, AUTH_HINTS[cid]['paths'], AUTH_HINTS[cid]['questions']))
    rows += [('community-69062-v1', doris41,
        ['.gitmodules', 'be/src/storage/index/inverted/inverted_index_writer.cpp'],
        ['new_field_char_value 使用 setValue(ptr,len)，本层不支持 NUL 截断解释。',
         '异常被转换为 INVERTED_INDEX_CLUCENE_ERROR；是否预处理、跳过索引或改变编码仍未裁定。']),
        ('community-69062-v1-external-dependency', clucene,
         ['src/core/CLucene/document/Field.cpp', 'src/core/CLucene/index/SDocumentWriter.cpp'],
         ['Field 保存显式长度；SDocumentWriter 在词项中间的 NUL 触发拒绝保护。',
          '这是准确 gitlink 的外部源码，不是 Doris tree 内的可修改路径。',
          '拒绝保护与内存安全有关；不能为让输入通过而直接删除保护。未运行 Doris。'])]
    references = []
    for cid, repo, paths, statements in rows:
        commit = git(repo, 'rev-parse', 'HEAD').decode().strip()
        refs = []
        for path in paths:
            blob = git(repo, 'rev-parse', commit + ':' + path).decode().strip()
            content = git(repo, 'cat-file', 'blob', blob)
            target = output / 'sources' / (blob + '.blob')
            if not target.exists():
                with target.open('xb') as handle:
                    handle.write(content)
            refs.append({'path': path, 'blob_id': blob, 'source': str(target.relative_to(output)),
                         'sha256': sha(target), 'size_bytes': len(content)})
        references.append({'case_id': cid, 'baseline_commit': commit, 'sources': refs,
            'analyst_source_observations_pending_independent_review': statements,
            'discovered_after_original_prediction': True, 'runtime_executed': False,
            'human_approval': None, 'editable_authority': False})
    with (output / 'source-chains.json').open('x') as handle:
        handle.write(json.dumps({'status': 'source_counterevidence_not_labels', 'cases': references,
            'dependency_gitlink': {'doris_commit': sources[2][1], 'path': 'contrib/clucene',
                'dependency_commit': sources[-1][1], 'manually_fetched_by_operator': True,
                'product_automatic_fetch': False}, 'root_cause_confirmed': False,
            'quality_cases_added': 0, 'held_out_claim': False}, ensure_ascii=False, indent=2) + '\n')
    members = [{'path': str(p.relative_to(output)), 'size_bytes': p.stat().st_size, 'sha256': sha(p)}
               for p in sorted(output.rglob('*')) if p.is_file()]
    with (output / 'inventory.json').open('x') as handle:
        handle.write(json.dumps({'files': members}, indent=2) + '\n')
    return {'inventory_sha256': sha(output / 'inventory.json'), 'human_approvals_created': 0}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('output', 'auth403', 'authmaster', 'doris41', 'clucene'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(freeze(args.output, args.auth403, args.authmaster, args.doris41, args.clucene)))
