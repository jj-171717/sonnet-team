"""Use a real isolated Git repair and the installed loop protocol."""
from pathlib import Path
import json
import subprocess
import sys
import unittest

from tests import test_suite


class LessonTests(unittest.TestCase):
    def setUp(self):
        self.case=test_suite.SuiteTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.case.start()

    def call(self,*args,ok=True):
        script=(Path(__file__).resolve().parents[1]/'skill'/'lessons.py')
        result=subprocess.run([sys.executable,'-B',script,*args],cwd=self.case.root,
                              text=True,capture_output=True)
        self.assertEqual(result.returncode,0 if ok else 2,result.stderr)
        self.assertNotIn('Traceback',result.stderr)
        return json.loads(result.stdout) if ok else None

    def learn(self):
        self.case.check()
        self.case.candidate(test_suite.CANDIDATE)
        self.case.check(code=0)
        self.release()
        self.call('save','task','price.py')

    def test_require_verified_repair(self):
        self.call('save','task','price.py',ok=False)
        self.case.candidate(test_suite.CANDIDATE)
        self.case.check(code=0)
        self.call('save','task','price.py',ok=False)

    def test_transfer_and_source_expiry(self):
        self.learn()
        (self.case.root/'unrelated').touch()
        self.call('show','price.py',ok=False)
        self.case.commit()
        self.assertEqual(self.call('show','price.py')['stage'],'focus')
        self.case.candidate('def total(a,b): return -1\n')
        self.call('show','price.py',ok=False)

    def test_forget(self):
        self.learn()
        self.call('forget','price.py')
        self.call('show','price.py',ok=False)

    def test_test_drift(self):
        self.learn()
        (self.case.root/'test_price.py').write_text('# replaced')
        self.case.commit()
        self.call('show','price.py',ok=False)

    def test_expired_or_future_dates(self):
        import sqlite3
        import time
        self.learn()
        with sqlite3.connect(self.case.root/'.git/sonnet-loop.db') as db:
            data=json.loads(db.execute('SELECT data FROM lessons').fetchone()[0])
            for stamp in (time.time()-7*86400,time.time()+3600):
                data['stamp']=stamp
                db.execute('UPDATE lessons SET data=?',(json.dumps(data),))
                db.commit()
                self.call('show','price.py',ok=False)

    def test_reject_unchanged_sources(self):
        self.learn()
        self.call('save','task','test_price.py',ok=False)
        self.call('show','../price.py',ok=False)

    def test_dependency_changes(self):
        self.case.check()
        (self.case.root/'policy').write_text('v1')
        self.case.candidate(test_suite.CANDIDATE)
        self.case.check(code=0)
        self.release()
        self.call('save','task','price.py','--depends','policy')
        self.call('show','price.py')
        (self.case.root/'policy').write_text('v2')
        self.case.commit()
        self.call('show','price.py',ok=False)

    def release(self,*args,code=0):
        return self.case.cli('release','task',self.case.root/'.git/fixture-review.json',*args,code=code)

    def plan(self,source='price.py'):
        from tests import test_research
        run='next-'+source
        note=test_research.note(self.case.root,run,'feature',source)
        self.assertEqual(note.returncode,0,note.stderr)
        cmd=[sys.executable,'-B',str(test_research.ROOT/'team.py'),'plan','feature','--run',run]
        return json.loads(subprocess.check_output(cmd,cwd=self.case.root,text=True))

    def test_no_credit_for_unchanged_files(self):
        self.case.candidate(test_suite.CANDIDATE)
        self.case.check(code=0)
        self.release()
        self.call('success','lead-core','task','test_price.py',ok=False)

    def test_no_reminder_before_binding(self):
        self.case.check()
        self.case.candidate(test_suite.CANDIDATE)
        self.case.check(code=0)
        self.call('save','task','price.py',ok=False)
        self.assertNotIn('lesson',self.plan())

    def test_first_pass_recall_is_advisory(self):
        self.case.candidate(test_suite.CANDIDATE)
        self.case.check(code=0)
        self.assertEqual(self.release('--learn','price.py')['learned'],'first-pass')
        self.assertNotIn('lesson',self.plan('test_price.py'))
        result=self.plan()
        self.assertEqual(result['lesson']['outcome'],'first-pass')
        self.assertEqual(result['division'],'delivery')
        self.assertIn(['critical'],result['waves'])
        self.assertNotIn('Replayed both tests',str(result))

    def test_challenge_repair_remembered_once(self):
        self.case.candidate('def total(a,b): return abs(a)+abs(b)\n')
        self.case.check()
        self.case.candidate(test_suite.CANDIDATE)
        self.case.check(code=0)
        self.assertEqual(self.release('--learn','price.py')['learned'],'challenge')
        self.assertEqual(self.plan()['lesson']['outcome'],'challenge')
        self.call('forget','price.py')
        self.release('--learn','price.py')
        self.call('show','price.py',ok=False)

    def test_failed_release_never_teaches(self):
        self.case.candidate(test_suite.CANDIDATE)
        self.case.check(code=0)
        self.case.report('repair')
        self.release('--learn','price.py',code=2)
        self.assertNotIn('lesson',self.plan())

    def test_dirty_checkout_has_no_hint(self):
        self.case.candidate(test_suite.CANDIDATE)
        self.case.check(code=0)
        self.release('--learn','price.py')
        (self.case.root/'unrelated').touch()
        self.assertNotIn('lesson',self.plan())

    def test_repair_after_green_tests(self):
        case=self.case
        case.candidate('def total(a,b): return b+a\n')
        case.cli('check','--review',case.report('repair'),'task','100','reviewer','2000',code=1)
        failed=case.git('rev-parse','HEAD')
        case.candidate(test_suite.CANDIDATE)
        case.cli('check','--review',case.report('approve','fresh'),'task','100','fresh','2000')
        self.assertEqual(self.release('--learn','price.py')['learned'],'review')
        hint=self.plan()['lesson']
        self.assertEqual(hint['failed'],failed)
        self.assertEqual(hint['revision'],case.git('rev-parse','HEAD'))

    def test_manual_technique_is_not_automatic_evidence(self):
        self.case.candidate(test_suite.CANDIDATE)
        self.case.check(code=0)
        self.release()
        self.call('success','visual-check','task','price.py')
        self.assertNotIn('lesson',self.plan())

    def test_stale_dependency_drops_hint(self):
        (self.case.root/'policy').write_text('v1')
        self.case.candidate(test_suite.CANDIDATE)
        self.case.check(code=0)
        self.release('--learn','price.py','--depends','policy')
        (self.case.root/'policy').write_text('v2')
        self.case.commit()
        self.assertNotIn('lesson',self.plan())

    def test_no_lesson_from_interruption(self):
        import lessons
        with self.assertRaises(ValueError):
            lessons.failure_stage(dict(error='interrupted',unchanged=False,tests=[],exit_code=None))
