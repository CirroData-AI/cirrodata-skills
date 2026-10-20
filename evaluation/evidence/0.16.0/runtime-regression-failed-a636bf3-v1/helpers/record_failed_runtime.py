from pathlib import Path
import os
import subprocess
import sys

temporary = Path(__file__).resolve().parent
role = sys.argv[1]
environment = dict(os.environ)
environment['JAVA_HOME'] = '/opt/homebrew/Homebrew/Cellar/openjdk@17/17.0.18/libexec/openjdk.jdk/Contents/Home'
environment['PATH'] = '/opt/homebrew/Homebrew/opt/mysql-client/bin:/opt/homebrew/Homebrew/opt/gnu-getopt/bin:' + environment['JAVA_HOME'] + '/bin:/opt/homebrew/Homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin'
def invoke(name):
    subprocess.run([sys.executable, str(temporary / 'manage_isolated_validation.py'), role, name], env=environment, check=True)
try:
    invoke('start')
    subprocess.run([sys.executable, str(temporary / 'formalize_runtime_pair.py'), role], env=environment, check=True)
finally:
    invoke('stop')
