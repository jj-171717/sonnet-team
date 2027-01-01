import json
import unittest
import install
import proof
from tests import test_spending
from tests import test_suite


class HardeningTests(unittest.TestCase):
    def test_tight_route(self):
        case=test_spending.SpendTests()
        case.setUp()
        self.addCleanup(case.doCleanups)
        for size in (11999,12000,13999):
            self.assertEqual(case.plan('--remaining',str(size))['decision'],'budget-stop')
        self.assertEqual(case.plan('--remaining','14000')['route'],'full')
        case.seed()
        self.assertEqual(case.plan('--remaining','12000')['route'],'compact')

    def test_trim(self):
        self.assertLess(len(install.SKILL.split()),700)
        for name in ('efficiency','compare','gate'):
            self.assertNotIn('skills/sonnet-team/'+name+'.py',install.files())

    def prepare_case(self):
        case=test_suite.SuiteTests()
        case.setUp()
        self.addCleanup(case.doCleanups)
        case.start()
        case.candidate(test_suite.CANDIDATE)
        state=case.check(code=0)
        record=dict(session_id='reviewer',type='result',is_error=False,
                    modelUsage={'claude-haiku-5-5':{'outputTokens':65}},
                    result=dict(task='task',run_id=state['run_id'],author='dev',revision=case.git('rev-parse','HEAD'),
                                suite=state['suite']['digest'],decision='approve',evidence='Replayed both tests'))
        return case,record

    def test_release(self):
        case,record=self.prepare_case()
        path=case.root/'.git'/'review.json'
        for change in (dict(task='wrong'),dict(revision='other'),dict(suite='bad'),dict(decision='reject')):
            path.write_text(json.dumps(dict(record,result=dict(record['result'],**change))))
            case.cli('release','task',str(path),code=2)
        for change in (dict(session_id='dev'),dict(session_id='task'),dict(modelUsage={}),dict(is_error=True)):
            path.write_text(json.dumps(dict(record,**change)))
            case.cli('release','task',str(path),code=2)
        path.write_text(json.dumps(record))
        self.assertTrue(case.cli('release','task',str(path))['review_bound'])

    def test_receipt(self):
        receipt=dict(type='result',session_id='a',is_error=False,total_cost_usd=1,
                     modelUsage={'claude-sonnet-4':{'outputTokens':42,'costUSD':.7},'claude-haiku-5-5':{'outputTokens':5,'costUSD':.3}})
        proof.receipt(receipt,'hybrid')
        for change in (dict(modelUsage={'haiku':{},'sonnet':{}}),dict(total_cost_usd=0)):
            with self.assertRaises(ValueError):
                proof.receipt(dict(receipt,**change),'hybrid')

    def test_expensive_tail_cannot_force_compact(self):
        case=test_spending.SpendTests()
        case.setUp()
        self.addCleanup(case.doCleanups)
        case.seed(compact=.12,full=.50,tail=.90)
        self.assertEqual(case.plan('--remaining','12000')['decision'],'budget-stop')

    def test_receipt_must_balance(self):
        data={'modelUsage':{'claude-sonnet-4':dict(outputTokens=1,costUSD=.8)},'total_cost_usd':1}
        with self.assertRaises(ValueError):
            proof.receipt(data,'hybrid')
