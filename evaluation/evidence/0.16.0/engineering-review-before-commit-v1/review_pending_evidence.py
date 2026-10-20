from pathlib import Path
import hashlib
import json
import re
import subprocess

project = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
root = project / 'evaluation/evidence/0.16.0'
pending = subprocess.check_output(['git', '-C', str(project), 'ls-files', '--others', '--exclude-standard'], text=True).splitlines()
directories = sorted({project / Path(path).parts[0] / Path(path).parts[1] / Path(path).parts[2] / Path(path).parts[3]
                      for path in pending if path.startswith('evaluation/evidence/0.16.0/')})
checks = []
credential_hits = []
large_or_binary = []
preserved_test_dependencies = []
patterns = {
    'private_key': re.compile(rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----'),
    'github_credential': re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})\b'),
    'aws_access_key': re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
}
for directory in directories:
    assert directory.parent == root and directory.is_dir()
    lines = (directory / 'SHA256SUMS').read_text().splitlines()
    expected = {}
    for line in lines:
        digest, relative = line.split('  ', 1)
        assert re.fullmatch('[0-9a-f]{64}', digest)
        path = directory / relative
        assert path.resolve().is_relative_to(directory.resolve()) and not path.is_symlink() and path.is_file()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, path
        assert relative not in expected
        expected[relative] = digest
    actual = {path.relative_to(directory).as_posix() for path in directory.rglob('*') if path.is_file() and path.name != 'SHA256SUMS'}
    assert set(expected) == actual, directory
    manifest = json.loads((directory / 'manifest.json').read_text())
    assert manifest.get('authoritative') is False
    checks.append({'directory': directory.relative_to(project).as_posix(), 'files': len(actual),
                   'all_hashes_match': True, 'authoritative': False})
    for path in directory.rglob('*'):
        if not path.is_file():
            continue
        data = path.read_bytes()
        if path.suffix == '.jar':
            expected_jar = root / 'runtime-regression-failed-a636bf3-v1/fe/runtime/frozen-test/regression-test/suites/javaudf_p0/jars/java-udf-case-jar-with-dependencies.jar'
            assert path == expected_jar and len(data) < 256 * 1024
            plan = json.loads((root / 'runtime-regression-failed-a636bf3-v1/fe/runtime/runtime-plan.json').read_text())
            digest = hashlib.sha256(data).hexdigest()
            assert plan['test_sha256']['regression-test/suites/javaudf_p0/jars/java-udf-case-jar-with-dependencies.jar'] == digest
            preserved_test_dependencies.append({'path': str(path.relative_to(project)), 'bytes': len(data), 'sha256': digest,
                'reason': 'Small frozen test-UDF fixture dependency in the immutable failed-run snapshot, not a Doris server binary. Retain the original snapshot and SHA inventory; evaluation is excluded from the installed product.'})
        elif len(data) > 5 * 1024 * 1024 or path.suffix in {'.a','.o','.class','.so','.dylib','.sqlite','.db'}:
            large_or_binary.append(str(path.relative_to(project)))
        for label, pattern in patterns.items():
            if pattern.search(data):
                credential_hits.append({'path': str(path.relative_to(project)), 'kind': label})
assert not credential_hits, credential_hits
assert not large_or_binary, large_or_binary
verified = json.loads((root / 'fe-be-v4-issue-verified-a636bf3-v4/manifest.json').read_text())
assert len(verified['cases']) == 2 and verified['all_required_suites_passed'] == 3
assert not verified['independent_held_out'] and not verified['whole_branch_qualification_claim']
assert verified['all_owned_isolated_nodes_stopped'] and not verified['doris_commits_created']
for case in verified['cases']:
    assert case['status'] == 'issue_verified' and case['same_command_and_test_hashes']
    assert len(case['verification_checks']) == 17
    assert all(item['status'] == 'pass' for item in case['verification_checks'])
    assert case['before_exit_code'] == 1 and case['after_exit_code'] == 0
report = {'archives': checks, 'archive_count': len(checks), 'all_hashes_match': True,
    'credential_pattern_hits': credential_hits, 'large_runtime_binary_hits': large_or_binary,
    'preserved_frozen_test_dependencies': preserved_test_dependencies,
    'verified_case_checks': 'two issue_verified, 17 checks each, three suites, no held-out/whole-branch claims',
    'limitations': ['Credential-pattern scanning is a bounded automated check, not a formal guarantee that every log is secret-free.',
                   'Old stage archive copies are audit-only; their absolute parent paths need not remain live after subsequent run stages. Their copied bytes and SHA inventories are preserved.']}
destination = Path(__file__).resolve().parent / 'pending-evidence-review.json'
destination.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
