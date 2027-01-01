"""Acceptance applies to the clean commit that actually passed."""
import subprocess
import sys
from tests import test_suite
import unittest


class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.case = test_suite.SuiteTests()
        self.addCleanup(self.case.doCleanups)
        self.case.setUp()
        self.case.candidate(test_suite.CANDIDATE)
        self.case.start()

    def verify(self,code):
        return self.case.cli('verify','task',code=code)

    def test_no_score_only_retry(self):
        self.case.cli('check','--review',self.case.report('repair','qa'),'task','84','qa','2000',code=1)
        self.assertIn('new revision',self.case.check(code=2))
        self.assertEqual(len(self.case.cli('status','task')['history']),1)
        self.case.candidate(test_suite.CANDIDATE+'# reviewed change\n')
        self.case.check(code=0)
        self.assertTrue(self.verify(0)['verified'])

    def test_stale_after_commit(self):
        green = self.case.check(code=0)
        self.assertTrue(self.verify(0)['verified'])
        self.case.candidate('def total(a,b): return 2\n')
        result = self.verify(1)
        self.assertFalse(result['verified'])
        self.assertEqual(result['tested_revision'],green['history'][-1]['revision'])
        self.assertNotEqual(result['tested_revision'],result['current_revision'])

    def test_dirty_and_unreviewed(self):
        self.assertFalse(self.verify(1)['verified'])
        self.case.check(code=0)
        (self.case.root/'price.py').write_text('# changed')
        self.assertFalse(self.verify(1)['verified'])
        self.case.git('restore','price.py')
        self.assertTrue(self.verify(0)['verified'])

    def test_cancelled_and_legacy(self):
        self.case.cli('cancel','task')
        self.assertFalse(self.verify(1)['verified'])
        self.case.cli('start','task','easy','4000','builder')
        self.case.cli('check','task','100','qa','1000',sys.executable,'-c','pass')
        self.assertFalse(self.verify(1)['verified'])

    def test_other_project_cannot_reuse_proof(self):
        self.case.check(code=0)
        with subprocess.Popen([sys.executable,'-B',str(test_suite.LOOP),'verify','task'],
                              cwd=self.case.root/'.git',stderr=subprocess.PIPE) as proc:
            proc.communicate()
            self.assertNotEqual(proc.returncode,0)
