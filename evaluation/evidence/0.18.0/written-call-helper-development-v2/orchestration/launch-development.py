"""A second dirty-control replay; preserve the first safety failure and drift."""
from pathlib import Path

source=Path('/private/tmp/v018-duty-chain-dev.kqm65w/launch-development.py')
text=source.read_text()
for name in ('e909629','4a9956e'):
    text=text.replace("str(base / 'index-"+name+"')", "'/private/tmp/v018-duty-chain-dev.kqm65w/index-"+name+"'")
exec(compile(text,str(source),'exec'),{'__file__':__file__,'__name__':'__main__'})
