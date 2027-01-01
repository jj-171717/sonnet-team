"""Integration checks for lead-owned delivery."""
import unittest
from tests import test_structure
import roster
import principal


class PrincipalTests(unittest.TestCase):
    def setUp(self):
        case=test_structure.StructureTests()
        case.setUp()
        self.addCleanup(case.doCleanups)
        self.case=case

    def plan(self,kind,*args):
        if kind not in self.case.kinds:
            test_structure.ready(self.case.root,'t',kind)
            self.case.kinds.add(kind)
        return self.case.command('team.py','plan',kind,'--run','t','--details',*args)

    def test_owner_matrix(self):
        for kind in ('game','web-game','feature','bug','complex'):
            for mode in ('balanced','performance'):
                result=self.plan(kind,'--mode',mode)
                roles=sum(result['waves'],[])
                self.assertEqual(result['implementation_owner'],'sonnet')
                self.assertFalse(set(roles)&{'engineer','builder','unity'})
                self.assertTrue(all(j['model']==roster.WORKER_MODEL for j in sum(result['jobs'],[])))
                self.assertIn('runner',roles)
                self.assertIn('critical',roles)
                self.assertGreater(result['lead_reserve'],0)
                self.assertEqual(sum(result['budget_percent'].values()),100)

    def test_comparison(self):
        old=self.plan('web-game','--worker-writer')
        new=self.plan('web-game')
        self.assertIn(['engineer'],old['waves'])
        self.assertEqual(new['waves'],[['runner'],['runner'],['critical']])
        self.assertEqual(new['lead_after_waves'],1)
        self.assertEqual(new['reserved'],old['reserved'])

    def test_direct_and_audit(self):
        for kind in ('lookup','trivial'):
            self.assertEqual(self.plan(kind)['decision'],'direct')
        self.assertNotIn('lead_after_waves',self.plan('audit'))

    def test_repair_keeps_lead(self):
        p=self.plan('complex','--failures','1')
        self.assertEqual(p['implementation_owner'],'sonnet')
        self.assertEqual(p['waves'],[['debug'],['runner'],['critical']])

    def test_challenge(self):
        with self.assertRaises(ValueError):
            principal.visual({})

    def test_reserve(self):
        for remaining,allowed in [('9999',False),('10000',True)]:
            plan=self.plan('web-game','--lead-tokens','4000','--remaining',remaining)
            self.assertEqual(plan['decision']=='dispatch',allowed,plan)

    def test_verified_learning(self):
        from tests import test_hardening, test_lessons
        import json
        fixture=test_hardening.HardeningTests()
        self.addCleanup(fixture.doCleanups)
        case,record=fixture.prepare_case()
        lesson=test_lessons.LessonTests()
        lesson.case=case
        lesson.call('success','lead-core','task','price.py',ok=False)
        path=case.root/'.git'/'report'
        path.write_text(json.dumps(record))
        case.cli('release','task',str(path))
        lesson.call('success','lead-core','task','price.py')
        self.assertEqual(lesson.call('show','--positive','price.py')['technique'],'lead-core')
        lesson.call('forget','--positive','price.py')
        lesson.call('show','--positive','price.py',ok=False)
