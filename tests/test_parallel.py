"""Small independent waves and measured, session-bound spend."""
import json
import subprocess
import sys
import unittest
from tests import test_structure


class ParallelTests(unittest.TestCase):
    def setUp(self):
        self.case=test_structure.StructureTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)

    def plan(self,*flags):
        return self.case.command('team.py','plan','web-game','--run','t',*flags)

    def test_limit_preserves_order_and_lead(self):
        self.case.plan('web-game')
        flags=['--focus','mobile','--focus','art','--focus','art']
        wide=self.plan(*flags)
        narrow=self.plan(*flags,'--max-parallel','1')
        self.assertEqual(wide['waves'][0],['mobile','art'])
        self.assertEqual(narrow['waves'],[['mobile'],['art'],['runner'],['runner'],['critical']])
        self.assertEqual(narrow['lead_after_waves'],3)
        self.assertEqual(wide['reserved'],narrow['reserved'])

    def test_history_splits_expensive_roles(self):
        for run in ('x','y','z'):
            self.case.command('guard.py','claim','m',run,'36000','--role','mobile')
            self.case.command('guard.py','observe',run,'m','7000')
        self.case.plan('web-game')
        plan=self.plan('--focus','mobile','--focus','art')
        self.assertEqual(plan['waves'][:2],[['mobile'],['art']])
        self.assertEqual(plan['lead_after_waves'],3)
        self.assertEqual(plan['reserved'],17000)

    def sync(self,sid,cost,*flags,code=0,tokens=3000):
        record=dict(type='result',session_id=sid,total_cost_usd=cost,is_error=True,
                    usage=dict(input_tokens=100,output_tokens=tokens-100,cache_read_input_tokens=90000),
                    result='private content')
        path=self.case.root/'.git'/'result'
        path.write_text(json.dumps(record))
        script=test_structure.ROOT/'guard.py'
        result=subprocess.run([sys.executable,'-B',script,'sync','t',path,*flags],
                              cwd=self.case.root,capture_output=True,text=True)
        self.assertEqual(result.returncode,code,result.stderr)
        self.assertNotIn('private content',result.stdout+result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def test_receipt_replay_and_privacy(self):
        self.case.command('guard.py','claim','r','t','36000','--role','runner')
        first=self.sync('runner-id',.04,'--worker','r')
        self.assertEqual(first,self.sync('runner-id',.04,'--worker','r'))
        self.assertEqual(first['planned_tokens_used'],3000)
        self.assertEqual(first['cache_read'],90000)
        self.assertIsNone(first['cache_write'])
        self.assertEqual(first['failed'],1)
        self.assertIsNone(self.sync('runner-id',.04,'--lead',code=2))
        self.assertIsNone(self.sync('other',.04,'--worker','r',code=2))
        self.assertIsNone(self.sync('bad',-1,'--lead',code=2))
        self.assertNotIn(b'private content',(self.case.root/'.git/sonnet-metrics.db').read_bytes())

    def test_price_overrun_persists(self):
        self.plan('--opus-usd','1','--estimate-usd','.1','--book','first')
        self.case.command('guard.py','claim','r','t','36000','--role','runner')
        self.assertIsNone(self.sync('x',.15,'--worker','r',code=2))
        self.sync('x',.15,'--worker','r','--book','first')
        report=self.sync('y',.35,'--lead','--book','first',code=2)
        self.assertEqual(report['status'],'over budget')
        self.assertEqual(report['planned_tokens_used'],6000)
        self.assertEqual(report['reported_usd'],'0.50')
        self.assertEqual(self.plan('--estimate-usd','.01')['decision'],'budget-stop')
        self.assert_blocked_claim()

    def assert_blocked_claim(self):
        script=test_structure.ROOT/'guard.py'
        result=subprocess.run([sys.executable,'-B',script,'claim','new','t','36000','--role','runner'],
                              cwd=self.case.root,capture_output=True,text=True)
        self.assertEqual(result.returncode,2)
        self.assertEqual(json.loads(result.stdout),'blocked')

    def test_token_exhaustion(self):
        self.sync('lead',.10,'--lead',tokens=35000)
        self.assert_blocked_claim()
        self.assertEqual(self.plan()['decision'],'budget-stop')

    def test_small_view(self):
        self.case.plan('web-game')
        plan=self.plan('--wave-details','2')
        self.assertEqual([j['role'] for j in plan['wave_jobs']],['runner'])
        self.assertNotIn('jobs',plan)
        self.assertEqual(plan['waves'][-1],['critical'])
