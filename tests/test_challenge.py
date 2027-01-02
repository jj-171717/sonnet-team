"""Approval and green author checks cannot bypass the scout's frozen prediction."""
import unittest
from tests import test_suite


class ChallengeTests(unittest.TestCase):
    def setUp(self):
        self.case=test_suite.SuiteTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)

    def test_blind_spot_and_repair(self):
        case=self.case
        case.start()
        case.candidate('def total(a,b): return abs(a)+abs(b)\n')
        result=case.check()
        entry=result['history'][-1]
        self.assertEqual(entry['decision'],'approve')
        self.assertEqual([r['status'] for r in entry['tests']],['passed','passed','failed'])
        self.assertEqual(entry['error'],'challenge mismatch')
        self.assertFalse(case.cli('verify','task',code=1)['verified'])
        case.candidate(test_suite.CANDIDATE)
        state=case.cli('check','--review',case.report('approve','new'),'task','100','new','2000')
        self.assertEqual(state['status'],'accepted')
        self.assertTrue(case.cli('verify','task')['verified'])

    def test_invalid_design(self):
        original=self.case.spec['challenge']
        for bad in [None,dict(original,designer=' DEV '),dict(original,designer='task'),
                    dict(original,command=['python3','other.py']),dict(original,expected=None)]:
            self.case.spec['challenge']=bad
            self.case.write_plan()
            self.case.start(code=2)

    def test_designer_cannot_approve(self):
        case=self.case
        case.start()
        case.candidate(test_suite.CANDIDATE)
        case.cli('check','--review',case.report('approve','SCOUT'),'task','100','SCOUT','2000',code=2)

    def test_modified_probe_blocked(self):
        self.case.start()
        (self.case.root/'negative.py').write_text('pass')
        self.case.candidate(test_suite.CANDIDATE)
        self.assertIn('changed',self.case.check(code=2))

    def test_unstable_second_observation(self):
        self.probe("""from pathlib import Path
p=Path('.git/once')
import json
actual=0 if p.exists() else -1
p.touch()
print(json.dumps(dict(check='negative',actual=actual)))
""",'challenge mismatch')

    def test_bool_is_not_a_number(self):
        self.case.spec['challenge']['expected']=1
        self.case.write_plan()
        self.probe('print(\'{"check":"negative","actual":true}\')','challenge mismatch')

    def test_reject_unexpected_output(self):
        self.probe('print(\'{"check":"negative","actual":1,"actual":-1}\')','inconclusive challenge')

    def probe(self,body,error):
        case=self.case
        (case.root/'negative.py').write_text(body)
        case.candidate(test_suite.CANDIDATE)
        case.start()
        entry=case.check()['history'][-1]
        self.assertEqual(entry['error'],error)
        self.assertFalse(entry['passed'])
