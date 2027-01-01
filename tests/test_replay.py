"""Known defects and clean controls for the offline review gate."""
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest

import replay

PROBE = """import json,sys
from pathlib import Path
coins=int(Path('coins').read_text())
print(json.dumps(dict(check='one-debit',expected=90,actual=coins)))
sys.exit(int(coins!=90))
"""


class ReplayTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.git('init','-q')
        self.commit(90)
        self.command=[sys.executable,'-B','-c',PROBE]

    def git(self,*args):
        return subprocess.check_output(['git','-c','user.name=Test','-c','user.email=t@example.com',*args],
                                       cwd=self.root,text=True).strip()

    def commit(self,n):
        (self.root/'coins').write_text(str(n))
        self.git('add','coins')
        self.git('commit','-qm','balance')
        self.rev=self.git('rev-parse','HEAD')

    def check(self,command=None):
        return replay.evaluate(self.root,self.rev,'one-debit',command or self.command)

    def test_seed_and_clean(self):
        self.assertEqual(self.check()['status'],'not reproduced')
        self.commit(80)
        result=self.check()
        self.assertEqual(result['status'],'reproduced')
        self.assertEqual(result['actual'],80)
        self.commit(90)
        self.assertEqual(self.check()['status'],'not reproduced')

    def test_stale_or_dirty(self):
        old=self.rev
        self.commit(80)
        with self.assertRaises(ValueError):
            replay.evaluate(self.root,old,'one-debit',self.command)
        (self.root/'coins').write_text('0')
        with self.assertRaises(ValueError):
            self.check()

    def test_runner_error_is_inconclusive(self):
        for script in ['exit(1)',PROBE.replace('one-debit','other'),PROBE.replace('!=','==')]:
            self.assertEqual(self.check([sys.executable,'-c',script])['status'],'inconclusive')

    def test_inconsistent_replay(self):
        flag=self.root/'.git/flag'
        script=PROBE.replace("coins=int(Path('coins').read_text())",
            f"flag=Path({str(flag)!r});coins=80 if flag.exists() else 90;flag.touch()")
        self.assertEqual(self.check([sys.executable,'-c',script])['status'],'inconclusive')

    def test_control_cli(self):
        with tempfile.TemporaryDirectory() as repo:
            old=self.rev
            self.git('worktree','add','--detach','-q',repo,old)
            self.commit(80)
            args=[sys.executable,'-B',Path(replay.__file__),'--control',repo,old,self.rev,'one-debit']
            for script,expected in [(PROBE,1),(PROBE.replace('90','70'),2)]:
                result=subprocess.run([*args,'--',sys.executable,'-c',script],cwd=self.root,capture_output=True)
                self.assertEqual(result.returncode,expected,result.stderr)
