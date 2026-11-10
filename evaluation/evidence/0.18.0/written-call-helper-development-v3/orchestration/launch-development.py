"""Third development attempt: retain both earlier attempts and their drift."""
from pathlib import Path
source=Path('/private/tmp/v018-duty-chain-dev-v2.RmUn4w/launch-development.py')
exec(compile(source.read_text(),str(source),'exec'),{'__file__':__file__,'__name__':'__main__'})
