"""Reconsume existing personal approvals after the second prediction freeze."""
from pathlib import Path
source=Path('/private/tmp/v018-duty-chain-dev.kqm65w/audit-quality-gaps.py')
exec(compile(source.read_text(),str(source),'exec'),{'__file__':__file__,'__name__':'__main__'})
