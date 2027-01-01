"""Offline role routing and repair history checks."""
import unittest

import packets
import loop


class PacketTests(unittest.TestCase):
    def setUp(self):
        self.plan=dict(decision='dispatch',waves=[['engineer'],['runner'],['review']],
                       creative_owner='sonnet',implementation_owner='engineer')
        self.notes=dict(goal='Make the exit readable',checks=['replay','replay'],risks=['resize'],
                        evidence=[['scout',['engineer'],'raise contrast'],
                                  ['lead',['runner','review'],'check viewport']])

    def build(self,limit=1000):
        return packets.route(self.plan,self.notes,limit)

    def test_selective(self):
        out=self.build()
        self.assertEqual(out['engineer']['evidence'],['raise contrast'])
        for name in ('runner','review'):
            self.assertEqual(out[name]['evidence'],['check viewport'])
            self.assertEqual(out[name]['checks'],['replay'])
            self.assertEqual(out[name]['risks'],['resize'])
            self.assertEqual(out[name]['goal'],self.notes['goal'])
        self.assertNotIn('lead',out)

    def test_no_bypass_or_silent_loss(self):
        for note in [['engineer',['review'],'approve'],['lead',['unknown'],'x'],
                     ['lead',[],'x'],['lead',['runner'],'x'*2000]]:
            self.notes['evidence']=[note]
            with self.assertRaises(ValueError):
                self.build()

    def test_reject_unbooked_and_stopped_plans(self):
        for decision in ('preview','budget-stop','complete','direct'):
            self.plan['decision']=decision
            with self.assertRaises(ValueError):
                self.build()

    def test_same_role_reuses_shared_scope(self):
        self.plan['waves'].insert(0,['runner'])
        self.notes['evidence']*=3
        self.assertEqual(self.build()['runner']['evidence'],['check viewport'])
        self.assertEqual(len(self.build()),3)

    def test_failed_checks_are_scoped_to_history(self):
        state=loop.begin('hard',12000,'author')
        for rev in ('first','second'):
            loop.advance(state,35,False,'reviewer',rev,3000)
            state['history'][-1]['tests']=[dict(name='focus',status='failed',exit_code=1)]
        self.assertIn('Change approach',loop.next_check(state))
        self.assertNotIn('Change approach',loop.next_check(loop.begin('easy',9000,'author')))

    def test_pass_allowance_counts_repeated_waves(self):
        self.plan['waves'].append(['runner'])
        size=sum(len(packets.brief.encode(p)) for p in self.build().values())
        with self.assertRaises(ValueError):
            packets.route(self.plan,self.notes,1000,size)

    def test_bad_evidence_never_reaches_a_reviewer(self):
        for reviewer in ('critic','auditor','critical','review'):
            self.plan['waves'][-1]=[reviewer]
            self.notes['evidence']=[['engineer',[reviewer],'looks good']]
            with self.assertRaises(ValueError):
                self.build()

    def test_runner_sees_only_prior_wave_sources(self):
        self.plan['waves'].insert(0,['runner'])
        self.notes['evidence'].append(['engineer',['runner'],'changed input'])
        out=self.build()
        with self.assertRaises(ValueError):
            packets.select(self.plan,self.notes,out,'runner',None)
        before=packets.select(self.plan,self.notes,out,'runner',1)
        after=packets.select(self.plan,self.notes,out,'runner',3)
        self.assertNotIn('changed input',before['evidence'])
        self.assertIn('changed input',after['evidence'])
        with self.assertRaises(ValueError):
            packets.select(self.plan,self.notes,out,'runner',2)
        with self.assertRaises(ValueError):
            packets.select(self.plan,self.notes,out,'runner',0)
