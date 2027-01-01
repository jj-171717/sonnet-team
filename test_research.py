"""One existing scout researches every new task before any implementation."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import team

ROOT = Path(__file__).resolve().parent


def note(root,run,kind,source='spec.md'):
    args = [sys.executable,'-B',str(ROOT/'research.py'),run,kind,'--source',source,
            '--finding','The spec requires replay safety','--approach','Reuse the receipt ID',
            '--check','Retry the purchase and inspect the balance']
    return subprocess.run(args,cwd=root,capture_output=True,text=True)


def ready(root,run,*kinds):
    (root/'spec.md').write_text('A replay must not debit twice')
    for kind in kinds:
        result = note(root,run,kind)
        if result.returncode:
            raise RuntimeError(result.stderr)


class ResearchTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        subprocess.run(['git','init','-q'],cwd=self.root,check=True)

    def plan(self,kind='bug',*args,run='job'):
        cmd = [sys.executable,'-B',str(ROOT/'team.py'),'plan',kind,'--details',*args]
        if run:
            cmd.extend(['--run',run])
        return json.loads(subprocess.check_output(cmd,cwd=self.root,text=True))

    def test_all_new_tasks_go_to_one_scout(self):
        for kind in team.ROUTES:
            plan = self.plan(kind,'--risk','low')
            self.assertEqual(plan['division'],'research')
            self.assertEqual(plan['waves'],[['scout']])
            self.assertFalse(plan['jobs'][0][0]['write'])
            self.assertEqual(plan['reserved'],2000)

    def test_lookup_and_retries_do_not_repeat_research(self):
        ready(self.root,'job','lookup','bug')
        self.assertEqual(self.plan('lookup')['decision'],'direct')
        self.assertEqual(self.plan()['waves'],team.plan('bug','balanced',0,researched=True))
        self.assertEqual(self.plan('bug','--failures','1')['waves'],[['builder'],['runner'],['review']])
        self.assertEqual(self.plan('feature')['division'],'research')
        self.assertEqual(self.plan(run='different')['division'],'research')

    def test_recheck_changed_sources(self):
        ready(self.root,'job','bug')
        self.assertEqual(self.plan()['division'],'delivery')
        (self.root/'spec.md').write_text('A new constraint')
        self.assertEqual(self.plan()['division'],'research')
        (self.root/'spec.md').unlink()
        self.assertEqual(self.plan()['division'],'research')

    def test_no_missing_or_escaped_sources(self):
        for ref in ('missing','../outside','https://','https://user:pw@example.org',''):
            self.assertNotEqual(note(self.root,'job','bug',ref).returncode,0)
        self.assertEqual(self.plan()['division'],'research')

    def test_current_requires_an_external_reference(self):
        ready(self.root,'job','bug')
        self.assertEqual(self.plan('bug','--current')['division'],'research')
        result = note(self.root,'job','bug','https://example.org/manual')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(self.plan('bug','--current')['division'],'delivery')

    def test_no_free_pass_or_unpriced_book(self):
        self.assertFalse(self.plan(run=None)['waves'])
        self.assertEqual(self.plan('bug','--remaining','1999')['decision'],'budget-stop')
        self.assertEqual(self.plan('trivial','--verified')['waves'],[['scout']])
        priced = self.plan('bug','--opus-usd','1','--estimate-usd','.05')
        self.assertEqual(priced['decision'],'preview')
        self.assertEqual(priced['division'],'research')

    def test_expiry(self):
        import research
        from unittest.mock import patch
        ready(self.root,'job','bug')
        with patch.object(research.time,'time',return_value=10**11):
            self.assertIsNone(research.lookup(self.root/'.git','job','bug',False))

    def test_eco_counts_the_scout_once(self):
        for kind in ('complex','game','audit'):
            ready(self.root,'job',kind)
            result = self.plan(kind,'--mode','eco','--remaining','10000')
            self.assertEqual(result['decision'],'dispatch')
            self.assertEqual(result['reserved'],10000)
            self.assertNotIn('scout',sum(result['waves'],[]))
            if kind!='audit':
                self.assertEqual(result['waves'].count(['runner']),2)
                self.assertIn(result['waves'][-1],[['critical'],['review']])
            tight = self.plan(kind,'--mode','eco','--remaining','9999')
            self.assertEqual(tight['decision'],'budget-stop')

    def test_eco_cannot_drop_high_risk_diagnosis(self):
        ready(self.root,'job','complex')
        result = self.plan('complex','--risk','high','--mode','eco','--remaining','10000')
        self.assertEqual(result['decision'],'budget-stop')

    def test_browser_game_has_one_owner_before_review(self):
        self.assertIn('web-game',team.ROUTES)
        self.assertEqual(self.plan('web-game')['waves'],[['scout']])
        ready(self.root,'job','web-game')
        for mode in team.MODES:
            result = self.plan('web-game','--mode',mode)
            self.assertEqual(result['waves'],[['runner'],['engineer'],['runner'],['review']])
            self.assertEqual(result['code_owner'],'st-engineer')
            self.assertEqual(result['creative_owner'],result['team'])
            self.assertEqual(result['before_review'],['build','play','inspect','refine','retest'])
            self.assertFalse(result['jobs'][-1][0]['write'])
        self.assertIn(['unity'],team.plan('game','balanced',0))

    def test_browser_game_stops_if_review_cannot_fit(self):
        self.assertIn('web-game',team.ROUTES)
        ready(self.root,'job','web-game')
        result = self.plan('web-game','--remaining','7999')
        self.assertEqual(result['decision'],'budget-stop')
        self.assertEqual(result['waves'],[])
        self.assertNotIn('before_review',result)

    def test_browser_game_repair_does_not_assign_a_second_builder(self):
        self.assertIn('web-game',team.ROUTES)
        ready(self.root,'job','web-game')
        self.assertEqual(self.plan('web-game','--failures','1')['waves'],[['engineer'],['runner'],['review']])
        self.assertEqual(self.plan('web-game','--failures','2')['decision'],'replan')
        self.assertEqual(self.plan('web-game','--verified')['decision'],'complete')
