"""Use the same real-browser probe as the installed preflight."""
from pathlib import Path
import runpy

if __name__=='__main__':
    runpy.run_path(str(Path(__file__).resolve().parents[1]/'skill/browser_probe.py'),run_name='__main__')
