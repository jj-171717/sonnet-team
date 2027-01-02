"""Integration checks for a two-stage implementation loop in a disposable Git project."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

LOOP = (Path(__file__).resolve().parents[1]/'skill'/'loop.py')
PYTHON = [sys.executable,'-B']
CANDIDATE = 'def total(a,b): return a+b\n'


class SuiteTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git('init','-q')
        self.spec = dict(focus={'unittest':['test_price.Price.test_pair']},
                         regression={'unittest':['discover']},protect=['test_price.py'])
        self.spec['protect'].append('negative.py')
        self.spec['challenge']=dict(designer='scout',check='negative',expected=-1,
                                    command=[*PYTHON,'negative.py'])
        (self.root/'negative.py').write_text("import json,price\nprint(json.dumps(dict(check='negative',actual=price.total(-2,1))))")
        self.write_plan()
        self.write_tests()
        self.candidate('def total(a,b): return 0\n')

    def git(self,*args):
        return subprocess.check_output(['git',*args],cwd=self.root,text=True).strip()

    def commit(self):
        self.git('add','.')
        self.git('-c','user.name=QA','-c','user.email=test@example.com','commit','-qm','candidate')

    def candidate(self,source):
        (self.root/'price.py').write_text(source)
        self.commit()

    def write_plan(self):
        (self.root/'suite.json').write_text(json.dumps(self.spec))

    def write_tests(self):
        (self.root/'test_price.py').write_text(
            'import unittest,price\nclass Price(unittest.TestCase):\n'
            '    def test_pair(self): self.assertEqual(price.total(1,2),3)\n'
            '    def test_zero(self): self.assertEqual(price.total(1,0),1)\n')

    def cli(self,*args,code=0,stdin=None):
        proc = subprocess.run([*PYTHON,str(LOOP),*args],input=stdin,cwd=self.root,
                              text=True,capture_output=True,timeout=15)
        self.assertEqual(proc.returncode,code,proc.stderr+proc.stdout[:400])
        return json.loads(proc.stdout) if proc.stdout else proc.stderr

    def start(self,code=0):
        return self.cli('start','task','hard','12000','dev','--suite','suite.json',code=code)

    def report(self,decision='approve',reviewer='reviewer'):
        state=self.cli('status','task')
        path=self.root/'.git'/'fixture-review.json'
        row=dict(task='task',run_id=state['run_id'],author='dev',revision=self.git('rev-parse','HEAD'),
                 suite=state['suite']['digest'],decision=decision,evidence='Replayed both tests')
        record=dict(session_id=reviewer,type='result',is_error=False,
                    modelUsage={'claude-haiku-5-5':{'outputTokens':65}},result=row)
        path.write_text(json.dumps(record))
        return path

    def check(self,code=1):
        return self.cli('check','--review',self.report(),'task','100','reviewer','2000',code=code)

    def test_red_regression_then_green(self):
        self.start()
        self.assertStages(self.check(),['failed','skipped'])
        self.candidate('def total(a,b): return 3\n')
        second = self.check()
        self.assertStages(second,['passed','failed'])
        self.assertIsNone(second['best_verified'])
        self.assertEqual(second['status'],'continue')
        self.candidate(CANDIDATE)
        green = self.check(code=0)
        self.assertStages(green,['passed','passed'])
        self.assertEqual(green['status'],'accepted')
        self.assertEqual(green['remaining'],6000)
        self.assertEqual(green['best_verified']['revision'],self.git('rev-parse','HEAD'))
        self.assertEqual(self.cli('stop',stdin='{"session_id":"task"}'),{})

    def assertStages(self,state,statuses):
        tests = state['history'][-1]['tests']
        expected='skipped' if 'failed' in statuses else 'passed'
        self.assertEqual(tests[-1]['name'],'challenge')
        self.assertEqual([test['status'] for test in tests],[*statuses,expected])
        self.assertEqual([test['name'] for test in tests[:2]],['focus','regression'])
        self.assertTrue(all(test['duration_ms']>=0 for test in tests))

    def test_no_single_command_override(self):
        self.start()
        self.cli('check','task','100','qa','2000','git','status',code=2)
        self.assertEqual(self.cli('status','task')['history'],[])

    def test_plan_pinned_even_before_first_run(self):
        self.start()
        self.spec['focus'] = [*PYTHON,'-c','open("wrong","w").close()']
        self.write_plan()
        self.commit()
        self.assertIn('changed',self.check(code=2))
        self.assertFalse((self.root/'wrong').exists())

    def test_weakened_assertions_rejected(self):
        self.start()
        (self.root/'test_price.py').write_text('pass\n')
        self.commit()
        self.assertIn('changed',self.check(code=2))
        self.assertEqual(self.cli('status','task')['history'],[])

    def test_missing_suite_step_rejected(self):
        del self.spec['regression']
        self.write_plan()
        self.start(code=2)

    def test_test_side_effect_cannot_pass(self):
        self.spec['focus'] = [*PYTHON,'-c','open("changed","w").close()']
        self.write_plan()
        self.commit()
        self.start()
        entry = self.check()['history'][-1]
        self.assertFalse(entry['unchanged'])
        self.assertFalse(entry['passed'])
        self.assertEqual(entry['tests'][1]['status'],'skipped')

    def test_no_zero_test_pass(self):
        (self.root/'test_price.py').write_text('pass\n')
        self.spec['focus'] = {'unittest':['test_price']}
        self.write_plan()
        self.commit()
        self.start()
        self.assertStages(self.check(),['failed','skipped'])

    def test_extra_check_is_required(self):
        self.spec['extra'] = {'quality':[*PYTHON,'-c','raise SystemExit(4)']}
        self.write_plan()
        self.candidate(CANDIDATE)
        self.start()
        state = self.check()
        self.assertStages(state,['passed','passed','failed'])
        self.assertEqual(state['history'][-1]['exit_code'],4)
        self.assertNotIn('SystemExit',json.dumps(state))

    def test_stop_hook_never_launches_commands(self):
        self.spec['focus'] = [*PYTHON,'-c','open("unexpected","w").close()']
        self.write_plan()
        self.commit()
        self.start()
        self.assertEqual(self.cli('stop',stdin='{"session_id":"task"}')['decision'],'block')
        self.assertFalse((self.root/'unexpected').exists())

    def test_skip_only_suite_fails(self):
        (self.root/'test_price.py').write_text(
            'import unittest\nclass Skips(unittest.TestCase):\n'
            '    @unittest.skip("unavailable")\n    def test_skip(self): pass\n')
        self.spec['focus'] = {'unittest':['test_price']}
        self.write_plan()
        self.commit()
        self.start()
        self.assertStages(self.check(),['failed','skipped'])

    def test_duplicate_json_keys_are_rejected(self):
        (self.root/'suite.json').write_text('{"focus":1,"focus":2}')
        self.assertIn('Duplicate',self.start(code=2))

    def test_no_repeated_command_as_regression(self):
        self.spec['regression'] = self.spec['focus']
        self.write_plan()
        self.start(code=2)

    def test_bad_launch_spends_only_one_attempt(self):
        self.spec['focus'] = ['./missing-command']
        self.write_plan()
        self.commit()
        self.start()
        state = self.check()
        self.assertEqual(len(state['history']),1)
        self.assertEqual(state['remaining'],10000)
        self.assertEqual(state['history'][0]['error'],'launch failed')
        self.assertStages(state,['failed','skipped'])

    def test_reviewer_can_block_green_tests(self):
        self.candidate(CANDIDATE)
        self.start()
        state = self.cli('check','--review',self.report('repair','qa'),'task','80','qa','2000',code=1)
        self.assertStages(state,['passed','passed'])
        self.assertEqual(state['status'],'continue')

    def test_total_time_limit(self):
        import suite
        from unittest.mock import Mock
        runner = Mock()
        result,details = suite.execute([('focus',['a']),('regression',['b'])],
                                       runner,lambda:True,seconds=0)
        runner.assert_not_called()
        self.assertEqual(result['error'],'timeout')
        self.assertEqual(details[1]['status'],'skipped')
