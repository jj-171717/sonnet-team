"""Reproduce the Harbor false pass with clean local tests."""
import json
import unittest
from tests import test_suite


class VerdictTests(unittest.TestCase):
    def setUp(self):
        self.case=test_suite.SuiteTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.case.candidate(test_suite.CANDIDATE)
        self.case.start()

    def test_missing_cannot_pass(self):
        self.case.cli('check','task','100','reviewer','2000',code=2)
        self.assertEqual(self.case.cli('status','task')['history'],[])

    def test_harbor(self):
        case=self.case
        path=case.report('repair')
        state=case.cli('check','--review',path,'task','100','reviewer','2000',code=1)
        entry=state['history'][-1]
        self.assertTrue(entry['tests_passed'])
        self.assertFalse(entry['passed'])
        self.assertEqual(entry['decision'],'repair')
        self.assertEqual(state['status'],'continue')
        self.assertIsNone(state['best_verified'])
        self.assertFalse(case.cli('verify','task',code=1)['verified'])
        case.cli('release','task',path,code=2)
        case.check(code=2)
        case.candidate(test_suite.CANDIDATE+'# changed\n')
        case.cli('check','--review',path,'task','100','reviewer','2000',code=2)
        fresh=case.report('approve','fresh')
        state=case.cli('check','--review',fresh,'task','100','fresh','2000')
        self.assertEqual(state['status'],'accepted')
        self.assertTrue(case.cli('release','task',fresh)['review_bound'])

    def test_conflicting_record(self):
        case=self.case
        path=case.report()
        row=json.loads(path.read_text())
        row['result']['verdict']='REPAIR'
        path.write_text(json.dumps(row))
        case.cli('check','--review',path,'task','100','reviewer','2000',code=2)
