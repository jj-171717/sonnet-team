"""Offline concurrency, interrupted writes and review replay checks."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import install
from tests import test_hardening
from tests import test_suite


class RecoveryTests(unittest.TestCase):
    def slow_check(self):
        case=test_suite.SuiteTests()
        case.setUp()
        self.addCleanup(case.doCleanups)
        probe="from pathlib import Path;import time;Path('.git/started').touch();time.sleep(1)"
        case.spec['focus']=[sys.executable,'-c',probe]
        case.spec['regression']=[sys.executable,'-c',"open('.git/ran-regression','w').close()"]
        case.write_plan()
        case.candidate(test_suite.CANDIDATE)
        case.start()
        p=subprocess.Popen([*test_suite.PYTHON,test_suite.LOOP,'check','--review',case.report(),'task','100','reviewer','2000'],
                           cwd=case.root,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.addCleanup(p.communicate)
        return self.wait_for_probe(case,p)

    def wait_for_probe(self,case,p):
        for _ in range(150):
            if (case.root/'.git/started').exists():
                return case,p
            time.sleep(.02)
        self.fail('Candidate never started')

    def test_duplicate_check_is_blocked_before_work(self):
        case,p=self.slow_check()
        self.assertIn('in progress',case.check(code=2))
        self.assertEqual(p.wait(timeout=8),0)
        self.assertEqual(len(case.cli('status','task')['history']),1)

    def test_interruption_preserves_charge_and_blocks_implicit_retry(self):
        case,p=self.slow_check()
        p.kill()
        p.communicate(timeout=8)
        state=case.cli('status','task')
        self.assertIn('in progress',case.check(code=2))
        case.cli('recover','task','wrong',code=2)
        result=case.cli('recover','task',state['pending']['id'])
        self.assertEqual(result['remaining'],10000)
        self.assertEqual(result['history'][-1]['error'],'interrupted')
        self.assertNotIn('pending',result)
        case.cli('recover','task',state['pending']['id'],code=2)

    def test_old_approval_cannot_cross_restart(self):
        fixture=test_hardening.HardeningTests()
        self.addCleanup(fixture.doCleanups)
        case,record=fixture.prepare_case()
        path=case.root/'.git'/'report'
        path.write_text(json.dumps(record))
        case.cli('release','task',str(path))
        case.start()
        case.check(code=0)
        case.cli('release','task',str(path),code=2)

    def test_interrupted_install_keeps_prior_bytes(self):
        with tempfile.TemporaryDirectory() as root:
            target=Path(root)/'worker.md'
            target.write_bytes(b'old')
            with patch('os.replace',side_effect=OSError('disk error')):
                with self.assertRaises(OSError):
                    install.atomic_write(target,'new')
            self.assertEqual(target.read_bytes(),b'old')
            self.assertEqual(list(Path(root).iterdir()),[target])

    def test_cancel_stops_following_stages(self):
        case,p=self.slow_check()
        self.assertEqual(case.cli('stop',stdin='{"session_id":"task"}'),{})
        case.cli('cancel','task')
        self.assertEqual(p.wait(timeout=8),2)
        self.assertFalse((case.root/'.git/ran-regression').exists())
        state=case.cli('status','task')
        self.assertEqual(state['status'],'cancelled')
        self.assertEqual(state['remaining'],10000)
