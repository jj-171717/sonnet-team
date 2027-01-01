import unittest, tempfile, contextlib, io
from pathlib import Path
import install, team, bench, roster

class Tests(unittest.TestCase):
    def test_roster(self):
        agents = [v for k,v in install.files().items() if k.startswith('agents/')]
        self.assertEqual(len(agents),28)
        self.assertEqual(sum("Bash" in a for a in agents),1)
        self.assertEqual(sum('model: claude-haiku-5-5' in a for a in agents),28)
        specialists = {'planner','engineer','auditor'}
        waves = team.plan('complex','balanced',0,risk='high')
        self.assertEqual(specialists.intersection(sum(waves,[])),specialists)
        self.assertFalse(specialists.intersection(sum(team.plan('complex','eco',0),[])))

    def test_routes(self):
        self.assertFalse(team.plan('trivial','eco',0))
        for mode,limit in zip(team.MODES,[2,4,8]):
            waves=team.plan('audit',mode,0)
            self.assertLessEqual(max(map(len,waves)),limit)
            self.assertTrue(all(role in roster.LIMITS for w in waves for role in w))
        self.assertEqual(team.plan('bug','eco',1),[['builder'],['runner'],['review']])
        self.assertFalse(team.plan('bug','eco',2))

    def test_budget(self):
        self.assertFalse(team.plan('feature','balanced',0,1))
        self.assertEqual(team.plan('feature','balanced',0)[-1],['review'])

    def test_gate(self):
        self.assertFalse(team.accept({'tests':'pass'}))
        evidence=dict(tests='pass',review='pass',proof='pytest 4 passed',author='builder',reviewer='review')
        self.assertTrue(team.accept(evidence))
        self.assertFalse(team.accept(dict(evidence,reviewer='builder')))

    def test_install(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            root=Path(d)
            install.install(root,True)
            self.assertFalse(list(root.iterdir()))
            install.install(root,False)
            install.install(root,False)
            target=root/'agents/st-builder.md'
            target.write_text('custom')
            with self.assertRaises(SystemExit):
                install.install(root,False)
            self.assertEqual(target.read_text(),'custom')

    def test_bench(self):
        for case in bench.CASES:
            self.assertFalse(bench.grade(case,'wrong'))
            self.assertTrue(bench.grade(case,bench.CASES[case][1]))

    def test_log(self):
        import argparse
        with tempfile.TemporaryDirectory() as d, contextlib.chdir(d):
            args=argparse.Namespace(event='{"task":"1","kind":"accepted"}')
            with self.assertRaises(SystemExit):
                team.record(args)
            args.event='{"task":"1","kind":"open"}'
            team.record(args)
            self.assertIn('open',Path('.sonnet-team/events.jsonl').read_text())

    def test_checker(self):
        import check
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'test.py'
            path.write_text('def large():\n'+'    pass\n'*16)
            self.assertFalse(list(check.issues(path,{})))
            self.assertTrue(list(check.issues(path,{},strict=True)))

    def test_shop_oracle(self):
        import runpy
        from tests import verify_shop
        broken=runpy.run_path(str(Path(__file__).parent/'fixture/shop.py'))
        with self.assertRaises(ValueError):
            verify_shop.verify(broken['purchase'])

    def test_game_first_reproduces_failure(self):
        for mode in team.MODES:
            waves = team.plan('game',mode,0)
            self.assertEqual(waves[-5:],[['tests'],['runner'],['unity'],['runner'],['review']])
            self.assertLessEqual(sum(map(len,waves))*2000,team.MODES[mode][1])
        self.assertFalse(team.plan('game','balanced',0,11999))

    def test_bug_reproduces_before_editing(self):
        for mode in team.MODES:
            waves = team.plan('bug',mode,0)
            self.assertEqual(waves,[['scout'],['tests'],['runner'],['builder'],['runner'],['review']])
            self.assertEqual(team.plan('bug',mode,0,9999),[])

    def test_installed_suite(self):
        files = install.files()
        self.assertIn('skills/sonnet-team/suite.py',files.keys())
        self.assertIn('--suite',files['skills/sonnet-team/SKILL.md'])
