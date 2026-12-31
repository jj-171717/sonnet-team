import unittest
import sqlite3
import guard

class GuardTests(unittest.TestCase):
    def setUp(self):
        self.db = guard.setup(sqlite3.connect(':memory:'))
        self.row = dict(type='result',session_id='a',total_cost_usd=.4,is_error=False,
                        usage=dict(input_tokens=120,output_tokens=40),result='private text')

    def test_usage(self):
        guard.record(self.db,'feature',self.row)
        guard.record(self.db,'feature',self.row)
        self.assertEqual(self.db.execute('select count(*) from usage').fetchone()[0],1)
        self.assertNotIn('private text',str(list(self.db.iterdump())))
        for invalid in [-1,float('nan'),None]:
            with self.assertRaises(ValueError):
                guard.record(self.db,'feature',dict(self.row,total_cost_usd=invalid))

    def test_budget(self):
        self.assertEqual(guard.reserve(self.db,'x','a','feature',1,0),'blocked')
        self.assertEqual(guard.reserve(self.db,'x','a','feature',1,.4),'reserved')
        self.assertEqual(guard.reserve(self.db,'x','a','feature',1,.1),'duplicate')
        self.assertEqual(guard.reserve(self.db,'x','b','feature',1,.1),'blocked')
        self.assertEqual(guard.reserve(self.db,'x','b','feature',1,.09),'reserved')

    def test_cache(self):
        guard.remember(self.db,'a','proof',10)
        self.assertEqual(guard.recall(self.db,'a',11),'proof')
        self.assertIsNone(guard.recall(self.db,'b',11))
        self.assertIsNone(guard.recall(self.db,'a',90000))

    def test_decisions(self):
        from team import adaptive
        def choose(kind,risk,verified=False,budget=36000):
            return adaptive(kind,'balanced',0,budget,risk,verified)
        self.assertEqual(choose('lookup','low')[1],'direct')
        self.assertEqual(choose('feature','high',True)[1],'complete')
        self.assertEqual(choose('bug','high',False,1)[1],'budget-stop')
        self.assertIn(['engineer'],choose('bug','high')[0])
        self.assertNotIn(['engineer'],choose('bug','normal')[0])

    def test_changed_baseline(self):
        guard.reserve(self.db,'run','job','bug',1,.2)
        self.assertEqual(guard.reserve(self.db,'run','other','bug',2,.2),'baseline changed')

    def test_comparison(self):
        import compare
        paired = {1:{'opus':(100,1,1),'hybrid':(100,.4,1)},
                  2:{'opus':(100,1,1),'hybrid':(0,.1,0)}}
        self.assertFalse(compare.report(paired)['below_half'])
        paired[2]['hybrid'] = (90,.1,1)
        self.assertTrue(compare.report(paired)['below_half'])

    def test_unpriced_work(self):
        claim = lambda key: guard.claim(self.db,'run',key,4000)
        self.assertEqual(claim('debug'), 'reserved')
        self.assertEqual(claim('debug'), 'duplicate')
        self.assertEqual(claim('audit'), 'reserved')
        self.assertEqual(claim('other'), 'blocked')
        self.assertEqual(guard.claim(self.db,'run','new',90000),'limit changed')

    def test_tdd_and_budget(self):
        import team
        waves = team.plan('feature','balanced',0)
        self.assertLess(waves.index(['tests']),waves.index(['builder']))
        self.assertEqual(waves.count(['runner']),2)
        compact = team.plan('complex','balanced',0,12000)
        self.assertIn(['critical'],compact)
        self.assertNotIn(['engineer'],compact)
        self.assertEqual(team.plan('complex','balanced',0,9999),[])
