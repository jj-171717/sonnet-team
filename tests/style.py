"""Apply the Python checks to source and tests without scanning user projects."""
from pathlib import Path
import subprocess
import sys

files = ['install.py']
for folder in ('skill', 'tests', 'benchmarks'):
    files.extend(sorted(str(p) for p in Path(folder).glob('*.py')))
sys.exit(subprocess.call([sys.executable, '-B', 'skill/check.py', *files]))
