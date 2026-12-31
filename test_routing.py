import unittest
import routing
import team


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(task=str(i),compact_score=98,full_score=99,compact_usd=.4,
                          full_usd=1,compact_pass=True,full_pass=True,critical=False)
                     for i in range(12)]

    def test_sparse(self):
        self.assertFalse(routing.policy(self.rows[:5])['compact'])

    def test_cost(self):
        self.assertTrue(routing.policy(self.rows)['compact'])
        for row in self.rows:
            row['compact_usd']=.95
        self.assertFalse(routing.policy(self.rows)['compact'])

    def test_rollback(self):
        self.assertTrue(routing.policy(self.rows)['compact'])
        for key,value in [('critical',True),('compact_pass',False),('compact_score',70)]:
            changed = self.rows[:-1]+[dict(self.rows[-1],**{key:value})]
            self.assertFalse(routing.policy(changed)['compact'])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            routing.policy(self.rows+[self.rows[0]])

    def test_preserve_review(self):
        waves = team.plan('complex','balanced',0)
        chosen = routing.select(waves,'normal','balanced',routing.policy(self.rows))
        self.assertIn(['builder'],chosen)
        self.assertEqual(chosen[-1],['critical'])
        self.assertEqual(chosen.count(['runner']),2)
        for risk,mode in [('high','balanced'),('normal','performance')]:
            self.assertEqual(routing.select(waves,risk,mode,routing.policy(self.rows)),waves)

    def test_tight_high_risk(self):
        for kind in ('complex','bug','feature'):
            waves,status = team.adaptive(kind,'balanced',0,12000,'high',False)
            self.assertEqual((waves,status),([], 'budget-stop'))

    def test_planner_with_local_history(self):
        import contextlib, tempfile, subprocess, sys, json, sqlite3
        from pathlib import Path
        script = Path(__file__).with_name('team.py').resolve()
        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
            subprocess.run(['git','init','-q'],check=True)
            cmd = [sys.executable,str(script),'plan','complex']
            plan = lambda: json.loads(subprocess.check_output(cmd))
            self.assertIn(['engineer'],plan()['waves'])
            self.populate()
            self.assertIn(['builder'],plan()['waves'])
            with sqlite3.connect(routing.location()) as db:
                routing.store(db,dict(self.rows[0],task='fail',critical=True))
            self.assertIn(['engineer'],plan()['waves'])

    def populate(self):
        import sqlite3
        with sqlite3.connect(routing.location()) as db:
            for row in self.rows:
                routing.store(db,row)
        with self.assertRaises(sqlite3.IntegrityError),sqlite3.connect(routing.location()) as db:
            routing.store(db,self.rows[0])

    def test_expiry(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(routing,'location',return_value=Path(tmp)/'history.db'):
                self.populate()
                with patch.object(routing.time,'time',return_value=10**11):
                    self.assertFalse(routing.history()['compact'])
