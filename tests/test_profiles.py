"""Check actual dispatch names and native agent files without starting any models."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import team

ROOT = Path(__file__).resolve().parents[1]/'skill'


class ProfileTests(unittest.TestCase):
    def plan(self,kind,*flags):
        with tempfile.TemporaryDirectory() as work:
            from tests.test_research import ready
            subprocess.run(['git','init','-q'],cwd=work,check=True)
            ready(Path(work),'route',kind)
            command = [sys.executable,'-B',str(ROOT/'team.py'),'plan',kind,'--run','route','--details',*flags]
            return json.loads(subprocess.check_output(command,cwd=work,text=True))

    def test_native_dispatch(self):
        plan = self.plan('complex','--risk','high','--worker-writer')
        self.assertEqual(plan['version'],'4.10.7')
        self.assertEqual(plan['decision'],'dispatch')
        self.assertEqual(plan['waves'],[[job['role'] for job in wave] for wave in plan['jobs']])
        jobs = {job['role']:job for wave in plan['jobs'] for job in wave}
        self.assertNotEqual(jobs['auditor']['agent'],jobs['engineer']['agent'])
        self.assertTrue(jobs['engineer']['write'])
        self.assertFalse(jobs['auditor']['write'])
        self.assertEqual(jobs['critical']['effort'],'xhigh')
        self.assertEqual(len(jobs),8)

    def test_no_phantom_dispatch(self):
        self.assertEqual(self.plan('trivial')['jobs'],[])
        self.assertEqual(self.plan('complex','--risk','high','--remaining','1000')['jobs'],[])
        self.assertEqual(self.plan('feature','--verified')['jobs'],[])

    def test_unity_writer_and_limits(self):
        import roster
        writers = {name for name in roster.LIMITS if roster.profile(name)['write']}
        self.assertEqual(writers,{'engineer','builder','tests','unity','docs'})
        for kind in team.ROUTES:
            for mode in team.MODES:
                for wave in team.plan(kind,mode,0):
                    for role in wave:
                        self.assertIn(role,roster.LIMITS)
        self.assertEqual(len(roster.LIMITS),28)

    def test_actual_workers(self):
        import roster
        expected = roster.definitions()
        self.assertEqual(len(expected),28)
        for role in roster.LIMITS:
            job = roster.profile(role)
            name = roster.filename(role)
            self.assertIn('model: '+job['model']+'\n',expected[name])
            self.assertEqual('Edit, Write' in expected[name],job['write'])
            self.assertIn(job['agent'],expected[name])

    def test_mismatch_and_missing(self):
        import roster
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertEqual(len(roster.audit(root)),28)
            for name,body in roster.definitions().items():
                (root/name).write_text(body,encoding='utf8')
            self.assertEqual(roster.audit(root),[])
            key = roster.filename('review')
            (root/key).write_text('custom')
            self.assertEqual(roster.audit(root),[key])

    def test_host_models(self):
        import roster
        roles = [roster.profile(key) for key in roster.LIMITS]
        self.assertEqual(len({job['agent'] for job in roles}),28)
        self.assertEqual({job['effort'] for job in roles},{'low','medium','high','xhigh'})
        self.assertEqual(sum(r['model']=='claude-haiku-5-5' for r in roles),28)
        self.assertEqual(sum(r['model']=='sonnet' for r in roles),0)
