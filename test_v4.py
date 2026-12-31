"""Version 4 behaviour: one research stage, strict focus tests, honest benchmarks, safe upgrade."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import gate
import install
import routing
import suite
import team

ROOT = Path(__file__).resolve().parent
CHANGES = ('bug','feature','complex','game')


def flat(waves):
    return [role for wave in waves for role in wave]


class ResearchTests(unittest.TestCase):
    def test_each_change_route_researches_once_and_first(self):
        for kind in CHANGES:
            for mode in team.MODES:
                waves = team.plan(kind,mode,0)
                self.assertEqual(waves[0],['scout'],(kind,mode))
                self.assertEqual(flat(waves).count('scout'),1,(kind,mode))

    def test_replan_does_not_research_again(self):
        for kind in CHANGES:
            self.assertNotIn('scout',flat(team.plan(kind,'balanced',0,researched=True)))
            self.assertNotIn('scout',flat(team.plan(kind,'balanced',1)))

    def test_compact_route_keeps_research(self):
        stats = dict(reason='qualified',compact=True,compact_p90_usd=1,full_p90_usd=2)
        full = team.plan('complex','balanced',0)
        self.assertEqual(flat(routing.select(full,'normal','balanced',stats))[:2],['scout','debug'])
        replan = team.plan('complex','balanced',0,researched=True)
        self.assertNotIn('scout',flat(routing.select(replan,'normal','balanced',stats)))

    def test_research_is_never_dropped_to_fit_budget(self):
        self.assertEqual(team.plan('bug','balanced',0,10000),[])

    def test_scout_can_read_public_docs_only(self):
        scout = install.files()['agents/st-scout.md']
        self.assertIn('WebSearch, WebFetch',scout)
        self.assertIn('private',scout)
        self.assertNotIn('WebFetch',install.files()['agents/st-review.md'])


class LedgerTests(unittest.TestCase):
    def plan(self,folder):
        command = [sys.executable,'-B',str(ROOT/'team.py'),'plan','feature','--run','task-1']
        result = subprocess.run(command,cwd=folder,capture_output=True,text=True,check=True)
        return flat(json.loads(result.stdout)['waves'])

    def test_claimed_research_is_not_planned_again(self):
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(['git','init','-q'],cwd=folder,check=True)
            self.assertIn('scout',self.plan(folder))
            claim = [sys.executable,'-B',str(ROOT/'guard.py'),'claim','research','task-1 ','36000']
            subprocess.run(claim,cwd=folder,check=True,capture_output=True)
            self.assertNotIn('scout',self.plan(folder))


class FocusTests(unittest.TestCase):
    def run_focus(self,body,strict=True):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder,'test_case.py').write_text('import unittest\nclass T(unittest.TestCase):\n'+body)
            flags = ['--strict'] if strict else []
            command = [sys.executable,'-B',str(ROOT/'suite.py'),*flags,'test_case']
            return subprocess.run(command,cwd=folder,capture_output=True).returncode

    def test_skipped_reproduction_cannot_pass_focus(self):
        body = ('    @unittest.skip("x")\n    def test_bug(self): self.fail()\n'
                '    def test_other(self): pass\n')
        self.assertNotEqual(self.run_focus(body),0)
        self.assertEqual(self.run_focus(body,strict=False),0)
        self.assertEqual(self.run_focus('    def test_other(self): pass\n'),0)

    def test_focus_stage_is_strict(self):
        plan = dict(focus={'unittest':['a']},regression={'unittest':['discover']},protect=['a'])
        checks = dict(suite.steps(plan))
        self.assertIn('--strict',checks['focus'])
        self.assertNotIn('--strict',checks['regression'])
        plan['regression'] = plan['focus']
        with self.assertRaises(ValueError):
            suite.steps(plan)


def row(task,trial,arm,**changes):
    base = dict(task=task,trial=trial,arm=arm,score='95',usd='1' if arm=='opus' else '0.4',
                accepted='1',critical='0',tests='pass',revision='rev-'+task)
    return dict(base,**changes)


class BenchmarkTests(unittest.TestCase):
    def evaluate(self,change=None):
        rows = [row(str(t),str(i),arm) for t in range(30) for i in range(3)
                for arm in ('opus','hybrid')]
        if change:
            change(rows)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder,'paired.csv')
            lines = [','.join(rows[0])]+[','.join(r.values()) for r in rows]
            path.write_text('\n'.join(lines)+'\n')
            return gate.evaluate(path)

    def test_honest_rows_pass(self):
        self.assertEqual(self.evaluate()['status'],'unverified')

    def test_score_never_overrides_failed_test(self):
        with self.assertRaises(ValueError):
            self.evaluate(lambda rows: rows[1].update(tests='fail'))

    def test_one_frozen_revision_per_task(self):
        with self.assertRaises(ValueError):
            self.evaluate(lambda rows: rows[1].update(revision='other'))
        with self.assertRaises(ValueError):
            self.evaluate(lambda rows: rows[1].update(revision=' '))

    def test_spaced_task_name_cannot_hide_a_second_revision(self):
        with self.assertRaises(ValueError):
            self.evaluate(lambda rows: [r.update(task='0 ',revision='other')
                                        for r in rows[:6:2]])

    def test_manual_rows_are_marked_unverified(self):
        self.assertFalse(self.evaluate()['models_verified'])

    def test_models_match_the_arm(self):
        self.check('opus',['claude-opus-x','claude-haiku-x'])
        self.check('hybrid',['claude-sonnet-x','claude-haiku-x'])
        for arm,models in (('opus',['claude-sonnet-x']),('hybrid',['claude-sonnet-x','claude-opus-x']),
                           ('hybrid',['other']),('opus',[])):
            with self.assertRaises(ValueError,msg=(arm,models)):
                self.check(arm,models)

    def check(self,arm,models):
        gate.check_models(dict(modelUsage=dict.fromkeys(models,{})),arm)


def released_scout():
    source = subprocess.check_output(['git','show','e927f50:install.py'],cwd=ROOT,text=True)
    old = dict(__file__=str(ROOT/'install.py'),__name__='old')
    exec(compile(source,'install39','exec'),old)
    return old['agent']('scout',old['ROLES']['low']['scout'],'low')


class UpgradeTests(unittest.TestCase):
    def test_unmodified_39_install_upgrades_and_edited_one_stops(self):
        previous = json.loads((ROOT/'v39.json').read_text())
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder,'agents/st-scout.md')
            target.parent.mkdir()
            target.write_text(released_scout())
            self.assertEqual(hashlib.sha256(target.read_text().encode()).hexdigest(),
                             previous['agents/st-scout.md'])
            install.install(Path(folder),False)
            self.assertTrue(target.with_suffix('.md.pre-v4-0-0').exists())
            target.write_text('edited by hand')
            with self.assertRaises(SystemExit):
                install.install(Path(folder),False)


if __name__=='__main__':
    unittest.main()
