from pathlib import Path
import hashlib
import json
import subprocess

BASE = Path(__file__).resolve().parent
CONTROL = BASE / 'control'
PRIMARY = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
missing = []
mismatches = []
checked = 0
for inventory in sorted((CONTROL / 'evaluation/evidence/0.16.0').glob('*/SHA256SUMS')):
    for line in inventory.read_text().splitlines():
        digest, relative = line.split('  ', 1)
        path = inventory.parent / relative
        assert path.resolve().is_relative_to(inventory.parent.resolve())
        checked += 1
        if not path.is_file():
            member = path.relative_to(CONTROL)
            source = PRIMARY / member
            recoverable = source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest() == digest
            ignored = subprocess.run(['git', '-C', str(PRIMARY), 'check-ignore', '-v', str(member)],
                                     capture_output=True, text=True)
            missing.append({'path': member.as_posix(), 'sha256': digest,
                            'original_workspace_bytes_match': recoverable, 'ignore_rule': ignored.stdout.strip()})
        elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            mismatches.append(path.relative_to(CONTROL).as_posix())
report = {'control_commit': 'd9ff91e118989cd2162a673281ea4b7f37436981',
          'checked_inventory_members': checked, 'missing_members': missing, 'hash_mismatches': mismatches,
          'clean_commit_archive_complete': not missing and not mismatches,
          'old_worktree_checks_did_not_check_git_tracking': True}
(BASE / 'archive-membership-finding.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
