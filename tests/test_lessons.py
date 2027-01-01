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
        self.call('save','task','price.py','--depends','policy')
        self.call('show','price.py')
        (self.case.root/'policy').write_text('v2')
        self.case.commit()
        self.call('show','price.py',ok=False)
