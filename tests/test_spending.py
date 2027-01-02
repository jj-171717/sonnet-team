"""Pricing tests use synthetic local evidence. No model is called."""
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import guard
import routing

PLANNER = (Path(__file__).resolve().parents[1]/'skill'/'team.py')


class SpendTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        subprocess.run(['git','init','-q'],cwd=self.root,check=True)
        from tests.test_research import ready
        ready(self.root,'run1','complex','feature','game')
        self.metrics = self.root/'.git'/'sonnet-metrics.db'

    def seed(self,compact=.30,full=.80,count=12,tail=None,critical=False):
        with sqlite3.connect(self.root/'.git'/'sonnet-routes.db') as db:
            for index in range(count):
                cost = tail if tail is not None and index<2 else compact
                routing.store(db,dict(task=str(index),compact_score=99,full_score=100,
                                      compact_pass=True,full_pass=True,critical=critical,
                                      full_usd=full,compact_usd=cost))

    def plan(self,*flags,kind='complex'):
        cmd = [sys.executable,'-B',str(PLANNER),'plan',kind,'--run','run1','--worker-writer',*flags]
        result = subprocess.run(cmd,cwd=self.root,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        return json.loads(result.stdout)

    def test_preview_and_atomic_booking(self):
        self.seed()
        preview = self.plan('--opus-usd','1')
        self.assertEqual(preview['spend']['status'],'preview')
        self.assertEqual(preview['spend']['projected_usd'],'0.3')
        self.assertEqual(preview['route'],'compact')
        booked = self.plan('--opus-usd','1','--book','try-1')
        self.assertEqual(booked['spend']['status'],'reserved')
        self.assertEqual(booked['spend']['remaining_usd'],'0.19')
        self.assertEqual(self.plan('--book','try-1')['spend']['status'],'duplicate')
        self.assertEqual(self.plan('--book','try-2')['decision'],'budget-stop')
        self.assertEqual(self.plan('--opus-usd','2')['spend']['status'],'baseline changed')

    def test_conflicting_tail_prefers_full(self):
        self.seed(compact=.12,full=.50,tail=.90)
        result = self.plan('--opus-usd','1.10')
        self.assertTrue(result['route_evidence']['compact'])
        self.assertEqual(result['route'],'full')
        self.assertIn(['critical'],result['waves'])
        self.assertIn(['engineer'],result['waves'])
        self.assertEqual(result['spend']['projected_usd'],'0.5')

    def test_prior_reservation_and_exact_limit(self):
        self.seed(compact=.40)
        with guard.setup(sqlite3.connect(self.metrics)) as db:
            guard.reserve(db,'run1','old','complex',1,.09)
        self.assertEqual(self.plan('--book','batch')['decision'],'dispatch')
        stopped = self.plan('--book','batch-2')
        self.assertEqual(stopped['decision'],'budget-stop')
        self.assertEqual(stopped['reserved'],0)
        self.assertEqual(stopped['waves'],[])

    def test_sparse_data_needs_explicit_estimate(self):
        self.seed(count=11)
        result = self.plan('--opus-usd','2')
        self.assertEqual(result['decision'],'budget-stop')
        self.assertEqual(result['spend']['status'],'estimate required')
        self.assertEqual(self.plan('--opus-usd','2','--estimate-usd','.95')['route'],'full')

    def test_estimate_cannot_erase_history(self):
        self.seed(compact=.50)
        self.assertEqual(self.plan('--opus-usd','1','--estimate-usd','.1')['waves'],[])
        self.assertEqual(self.plan('--opus-usd','2','--estimate-usd','1.01')['waves'],[])

    def test_no_pricing_for_incompatible_tasks(self):
        self.seed()
        flags = ('--opus-usd','10')
        for options in [('--risk','high'),('--failures','1')]:
            self.assertEqual(self.plan(*flags,*options)['spend']['status'],'estimate required')
        self.assertEqual(self.plan(*flags,kind='game')['spend']['status'],'estimate required')
        blocked=self.plan(*flags,'--verified')
        self.assertNotEqual(blocked['decision'],'complete')
        self.assertFalse(blocked['waves'])
        self.assertIn('release',blocked['next'])

    def test_suspension_wins_over_cost(self):
        self.seed(critical=True)
        plan = self.plan('--opus-usd','1')
        self.assertEqual(plan['decision'],'budget-stop')
        self.assertEqual(plan['spend']['candidate'],'full')
        self.assertFalse(plan['waves'])

    def test_simultaneous_bookings_share_one_cap(self):
        self.seed()
        def book(key):
            return self.plan('--opus-usd','1','--book',key)['decision']
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(book,['a','b']),['dispatch','budget-stop'])

    def test_claimed_tokens_apply_on_retry(self):
        with guard.setup(sqlite3.connect(self.metrics)) as db:
            for n in range(13):
                guard.claim(db,'run1',str(n),36000)
        self.assertEqual(self.plan()['decision'],'budget-stop')
        self.assertEqual(self.plan('--remaining','35000')['decision'],'budget-stop')
        self.assertEqual(self.plan('--mode','performance')['decision'],'budget-stop')
        # A first plan includes research. Delivery alone uses the remaining 10k.
        import team
        self.assertEqual(team.plan('feature','balanced',0,10000),[])
        self.assertEqual(self.plan('--researched',kind='feature')['reserved'],10000)

    def test_preview_cannot_issue_dispatch(self):
        self.seed()
        preview = self.plan('--opus-usd','1')
        self.assertEqual(preview['decision'],'preview')
        with sqlite3.connect(self.metrics) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM holds').fetchone()[0],0)

    def test_legacy_holds_and_new_bookings_share_ceiling(self):
        with guard.setup(sqlite3.connect(self.metrics)) as db:
            db.execute("INSERT INTO holds VALUES('run1','old','feature',1.0,0.12)")
        first = self.plan('--estimate-usd','.370000000001','--book','next',kind='feature')
        self.assertEqual(first['decision'],'budget-stop')
        self.assertEqual(first['spend']['prior_usd'],'0.12')
        exact = self.plan('--estimate-usd','.37','--book','next',kind='feature')
        self.assertEqual(exact['decision'],'dispatch')
        with guard.setup(sqlite3.connect(self.metrics)) as db:
            self.assertEqual(guard.reserve(db,'run1','extra','feature',1,.01),'blocked')

    def test_explicit_cap_cannot_be_bypassed_by_nonfinite_values(self):
        for flag in ('nan','0','-1','inf','0.0000000000001','broken'):
            command = [sys.executable,'-B',str(PLANNER),'plan','complex','--run','run1','--opus-usd',flag]
            result = subprocess.run(command,cwd=self.root,capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertNotIn('Traceback',result.stderr)
            self.assertNotIn('dispatch',result.stdout)

    def test_duplicate_click_keeps_original_estimate(self):
        first = self.plan('--opus-usd','1','--estimate-usd','.12','--book','fixed',kind='feature')
        self.assertEqual(first['spend']['status'],'reserved')
        retry = self.plan('--book','fixed',kind='feature')
        self.assertEqual(retry['spend']['status'],'duplicate')
        self.assertEqual(retry['spend']['remaining_usd'],'0.37')

    def test_fresh_task_has_no_invented_baseline(self):
        self.assertEqual(self.plan('--book','task')['spend']['status'],'baseline required')
        self.assertEqual(self.plan()['spend']['status'],'unpriced')

    def actual(self,key,cost,code=0):
        cmd = [sys.executable,'-B',str(PLANNER.with_name('guard.py')),'actual','run1',key,cost]
        result = subprocess.run(cmd,cwd=self.root,capture_output=True,text=True)
        self.assertEqual(result.returncode,code,result.stderr)
        return json.loads(result.stdout)

    def test_overrun_reduces_retry_room(self):
        self.plan('--opus-usd','1','--estimate-usd','.2','--book','pass one')
        self.assertEqual(self.actual('pass   one','.39')['remaining_usd'],'0.10')
        for amount in ('.39','.1'):
            self.assertEqual(self.actual('pass one',amount)['remaining_usd'],'0.10')
        retry = self.plan('--estimate-usd','.11','--book','extra','--failures','1')
        self.assertEqual(retry['decision'],'budget-stop')
        self.assertEqual(retry['spend']['prior_usd'],'0.39')
        self.assertEqual(self.plan('--estimate-usd','.10','--book','last')['decision'],'dispatch')
        self.assertEqual(self.actual('last','.13',2)['over_usd'],'0.03')
        self.assertEqual(self.plan('--estimate-usd','.01')['decision'],'budget-stop')

    def test_unmatched_cost_cannot_release_budget(self):
        self.plan('--opus-usd','1','--estimate-usd','.2','--book','pass')
        self.assertEqual(self.actual('bad','.1',2)['status'],'unknown booking')
        self.assertEqual(self.actual('pass','.1')['remaining_usd'],'0.29')
