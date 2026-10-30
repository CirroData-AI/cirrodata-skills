"""Supply resource module for the audited fd-limit helper; preserve v1/v2."""
from pathlib import Path
import resource

source = Path(__file__).with_name('formal-verify-v2.py').read_text()
assert source.count("BASE / 'formal-verification-v2'") == 1
source = source.replace("BASE / 'formal-verification-v2'", "BASE / 'formal-verification-v3'")
exec(compile(source, str(Path(__file__).with_name('formal-verify-v2.py')) + ':v3-adapted', 'exec'))
