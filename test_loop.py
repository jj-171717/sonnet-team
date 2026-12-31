import unittest
import loop
import brief


class LoopTests(unittest.TestCase):
    def setUp(self):
        self.state = loop.begin('hard',12000,'builder')

    def step(self,score,passed=False,reviewer='qa'):
        loop.advance(self.state,score,passed,reviewer,'revision',2000)
        return self.state['status']

    def test_quality(self):
        self.assertEqual(self.step(100,False),'continue')
        self.assertEqual(self.step(100,True),'accepted')
        with self.assertRaises(ValueError):
            self.step(100,True)

    def test_stalled(self):
        for score in [70,69,69]:
            self.step(score)
        self.assertEqual(self.state['status'],'stalled')
        self.assertEqual(self.state['best_score'],70)

    def test_review(self):
        with self.assertRaises(ValueError):
            self.step(100,True,'Builder')

    def test_limits(self):
        self.state = loop.begin('easy',12000,'dev')
        self.step(30)
        self.assertEqual(self.step(50),'limit')
        self.state = loop.begin('hard',2000,'dev')
        self.assertEqual(self.step(30),'budget')

    def test_hook_once_per_record(self):
        self.step(50)
        self.assertEqual(loop.hook(self.state)['decision'],'block')
        self.assertEqual(loop.hook(self.state),{})
        self.step(100,True)
        self.assertEqual(loop.hook(self.state),{})

    def test_many_omissions(self):
        data = dict(goal='shop',checks=['pass'],risks=[],evidence=['x'*500+str(i) for i in range(150)])
        packed = brief.compact(data,400)
        self.assertLessEqual(len(brief.encode(packed)),400)
        self.assertEqual(packed['omitted_count'],150)

    def test_live_git_cycle(self):
        import contextlib, tempfile
        with tempfile.TemporaryDirectory() as repo, contextlib.chdir(repo):
            loop.git('init','-q')
            loop.git('-c','user.name=Test','-c','user.email=test@example.com',
                     'commit','--allow-empty','-qm','base')
            self.exercise_cycle()

    def exercise_cycle(self):
        from argparse import Namespace
        run = lambda action,**kw: loop.process(Namespace(action=action,**kw),'test')
        run('start',level='medium',cap=9000,author='builder')
        test = ['python3','-c','from pathlib import Path; exit(int(not Path("fix").exists()))']
        bad = run('check',score=50,spent=2000,reviewer='qa',command=test)
        self.assertEqual(bad['status'],'continue')
        self.assertEqual(run('stop')['decision'],'block')
        self.assertEqual(run('stop'),{})
        self.repair(run)
        good = run('check',score=100,spent=2000,reviewer='qa',command=test)
        self.assertEqual(good['best_verified']['revision'],loop.git('rev-parse','HEAD'))
        self.assertEqual(good['status'],'accepted')
        self.assertEqual(run('stop'),{})

    def repair(self,run):
        from pathlib import Path
        with self.assertRaises(ValueError):
            run('check',score=100,spent=2000,reviewer='qa',command=['git','status'])
        Path('fix').touch()
        loop.git('add','fix')
        loop.git('-c','user.name=Test','-c','user.email=test@example.com',
                 'commit','-qm','repair')

    def test_over_budget_success(self):
        self.state = loop.begin('medium',1999,'builder')
        self.assertEqual(self.step(100,True),'budget')
        self.assertEqual(self.state['best_verified']['score'],100)

    def test_timeout_charges_attempt(self):
        from unittest.mock import patch
        from argparse import Namespace
        args = Namespace(score=100,reviewer='qa',spent=2000,command=['dummy'])
        with patch.object(loop,'git',return_value=''), patch.object(loop.subprocess,'run',
                side_effect=loop.subprocess.TimeoutExpired('dummy',300)):
            loop.check(args,self.state)
        self.assertEqual(self.state['remaining'],10000)
        self.assertEqual(self.state['history'][0]['error'],'timeout')
        self.assertIsNone(self.state['best_verified'])

    def test_failed_checks_cannot_inflate_progress(self):
        for score in [70,80,90]:
            self.step(score,False)
        self.assertEqual(self.state['status'],'stalled')

    def test_expiry_during_check(self):
        self.state['expires']=0
        self.assertEqual(self.step(100,True),'expired')
