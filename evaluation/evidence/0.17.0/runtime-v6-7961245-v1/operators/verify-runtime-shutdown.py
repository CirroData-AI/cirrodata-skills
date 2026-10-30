from pathlib import Path
import json
import socket
import subprocess
from datetime import datetime, timezone

OUT = Path(__file__).resolve().parent / 'runtime-v6-validation'
initial = json.loads((OUT / 'shutdown-proof.json').read_bytes())
resumed = json.loads((OUT / 'after-resume-1/shutdown-proof.json').read_bytes())
groups = initial['owned_groups'] + resumed['owned_groups']
snapshot = subprocess.check_output(['ps', '-axo', 'pid=,ppid=,pgid=,stat=,command='], text=True)
remaining = []
for line in snapshot.splitlines():
    fields = line.strip().split(None, 4)
    if len(fields) == 5 and int(fields[2]) in groups:
        remaining.append(line)
assert not remaining, remaining
for port in resumed['expected_ports']:
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(('127.0.0.1', port))
proof = {'status': 'all_owned_groups_gone_and_ports_released', 'checked_at': datetime.now(timezone.utc).isoformat(),
    'owned_groups': groups, 'remaining_processes': remaining, 'ports_rebind_verified': resumed['expected_ports'],
    'signals_sent_during_this_check': False, 'original_shutdown_warnings_preserved': True,
    'reason': 'Workers reported races around exited process identity/reaping; independent post-worker read-only check confirms complete shutdown.'}
with (OUT / 'post-worker-shutdown-proof.json').open('x') as stream:
    json.dump(proof, stream, ensure_ascii=False, indent=2)
    stream.write('\n')
print(json.dumps(proof))
