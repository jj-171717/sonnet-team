import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class BoardTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)/'repo'
        subprocess.run(['git','init','-q',self.root],check=True)
        subprocess.run(['git','-c','user.name=Test','-c','user.email=test@example.com',
                        'commit','--allow-empty','-qm','base'],cwd=self.root,check=True)
        self.call('add fix --owner builder --file shop.py')

    def call(self, cmd, fail=False):
        result = subprocess.run([sys.executable,str((Path(__file__).resolve().parents[1]/'skill'/'board.py')),
                                 *cmd.split()],cwd=self.root,capture_output=True,text=True)
        self.assertEqual(bool(result.returncode),fail,result.stderr)
        return result.stdout

    def test_gate(self):
        self.call('add next --owner builder --dep fix')
        self.call('start next',True)
        self.call('start fix')
        self.call('check fix -- git rev-parse --verify missing',True)
        self.call('approve fix --owner qa --note premature',True)
        self.call('start fix')
        self.call('check fix -- git status')
        self.call('approve fix --owner builder --note self',True)
        self.call('approve fix --owner qa --note verified')
        self.call('start next')
        self.assertIn('repair',self.call('history fix'))

    def test_workspace(self):
        self.call('start fix --worktree')
        self.root = self.root.parent/'repo-worker-fix'
        self.call('note fix --note resumed --tokens 123')
        self.assertIn('123',self.call('status'))
        self.call('link fix --edge resolves bug-1')
        self.assertIn('bug-1',self.call('graph'))
        self.call('check fix -- git status')
        (self.root/'unexpected').touch()
        self.call('approve fix --owner qa --note stale',True)
