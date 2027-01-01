"""Exercise the public planning commands with a fresh project ledger."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import roster
from tests.test_research import ready

ROOT = Path(__file__).resolve().parents[1]/'skill'


class StructureTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        subprocess.run(['git','init','-q'],cwd=self.root,check=True)
        self.kinds = set()

    def command(self,file,*args):
        return json.loads(subprocess.check_output([sys.executable,'-B',str(ROOT/file),*args],
                          text=True,cwd=self.root,stderr=subprocess.PIPE))

    def plan(self,kind,*args):
        if kind not in self.kinds:
            ready(self.root,'t',kind)
            self.kinds.add(kind)
        return self.command('team.py','plan',kind,'--run','t','--details','--worker-writer',*args)

    def test_risk_survives_the_old_cliff(self):
        plans = [self.plan('audit','--risk','high','--remaining',n) for n in ('34000','33999')]
        for p in plans:
            self.assertEqual(p['decision'],'dispatch')
            self.assertTrue({'economy','monetization','architecture','critical'}<=set(sum(p['waves'],[])))
            self.assertIn('omitted',p)
        self.assertLessEqual(len(sum(plans[0]['waves'],[]))-len(sum(plans[1]['waves'],[])),1)
        self.assertFalse(self.plan('audit','--risk','high','--remaining','11999')['waves'])

    def test_focus_is_required_or_stops(self):
        flags = ('--focus','art','--focus','art','--focus','performance')
        p = self.plan('audit',*flags)
        roles = sum(p['waves'],[])
        self.assertEqual(roles.count('art'),1)
        self.assertIn('performance',roles)
        self.assertFalse(self.plan('audit',*flags,'--remaining','9999')['waves'])
        self.assertFalse(set(roles)&set(p['omitted']))

    def test_creative_brief_has_one_writer(self):
        p = self.plan('web-game','--focus','art')
        self.assertEqual(sum(p['waves'],[]),['art','runner','engineer','runner','review'])
        jobs = sum(p['jobs'],[])
        self.assertEqual([j['role'] for j in jobs if j['write']],['engineer'])
        self.assertEqual(jobs[0]['division'],'creative')
        self.assertEqual(p['lead_model'],'sonnet')

    def test_docs_and_next_steps(self):
        p = self.plan('docs')
        self.assertEqual(sum(p['waves'],[]),['docs','runner','review'])
        self.assertIn('next',p)
        self.assertIn('next',self.plan('docs','--verified'))

    def test_every_profile_has_one_home(self):
        profiles = [roster.profile(key) for key in roster.JOBS]
        self.assertEqual(len(profiles),28)
        self.assertEqual({p['division'] for p in profiles},
                         {'research','creative','engineering','analysis','testing'})

    def test_repair_does_not_end_at_diagnosis(self):
        for kind,owner in [('bug','builder'),('feature','builder'),('game','unity'),('complex','engineer')]:
            p = self.plan(kind,'--failures','1')
            roles = sum(p['waves'],[])
            self.assertIn(owner,roles)
            self.assertIn('runner',roles)
            self.assertIn(roles[-1],('critical','review','auditor'))
            self.assertNotIn('scout',roles)
            self.assertEqual(self.plan(kind,'--failures','2')['decision'],'replan')

    def test_measured_claims(self):
        for i in range(3):
            run = 'history'+str(i)
            self.command('guard.py','claim','writer',run,'36000','--role','engineer')
            self.command('guard.py','observe',run,'writer','3600')
        p = self.plan('web-game')
        self.assertEqual(p['reserved'],9600)
        self.assertFalse(self.plan('web-game','--remaining','9599')['waves'])
        self.command('guard.py','claim','writer','t','36000','--role','engineer')
        self.command('guard.py','observe','t','writer','32000')
        self.assertEqual(self.plan('web-game')['decision'],'budget-stop')

    def test_existing_failure_shortcut(self):
        def git(*args):
            return subprocess.check_output(['git',*args],cwd=self.root,text=True).strip()
        git('-c','user.name=Tests','-c','user.email=tests@example.com','commit','--allow-empty','-m','base')
        evidence = dict(revision=git('rev-parse','HEAD'),outcome='test-failure',run='t',
                        expected='green',observed='red',check='test_link')
        (self.root/'red.json').write_text(json.dumps(evidence))
        self.kinds.add('bug')
        subprocess.run([sys.executable,str(ROOT/'research.py'),'t','bug','--source','red.json',
                        '--finding','link','--approach','repair','--check','test_link'],cwd=self.root,check=True)
        args = ['--red-proof','red.json']
        self.assertFalse(self.plan('bug',*args)['waves'])
        plan = self.plan('bug','--risk','low',*args)
        self.assertEqual(plan['waves'],[['builder'],['runner'],['review']])
        self.assertFalse(self.plan('bug','--risk','low','--focus','economy',*args)['waves'])

    def test_full_audit_cannot_silently_shrink(self):
        self.assertEqual(self.plan('audit','--full-audit')['omitted'],[])
        self.assertFalse(self.plan('audit','--full-audit','--remaining','33999')['waves'])
        self.assertEqual(self.plan('complex','--failures','1','--owner','builder')['implementation_owner'],
                         'builder')

    def test_balanced_complex_work_and_unity(self):
        for kind in ('complex','game'):
            roles = sum(self.plan(kind)['waves'],[])
            self.assertEqual(len(roles),7)
            self.assertEqual(roles.count('runner'),2)
        high = sum(self.plan('complex','--risk','high')['waves'],[])
        self.assertIn('edge',high)
        self.assertIn('auditor',high)
        self.assertFalse(self.plan('complex','--risk','high','--mode','eco')['waves'])

    def test_measured_history_is_not_double_counted(self):
        self.command('guard.py','claim','writer','t','36000','--role','engineer')
        for _ in range(2):
            self.assertEqual(self.command('guard.py','observe','t','writer','21000'),'recorded')
        with self.assertRaises(subprocess.CalledProcessError):
            self.command('guard.py','observe','t','writer','10')
        self.assertEqual(self.plan('web-game')['decision'],'dispatch')

    def test_lean_preserves_focus_and_required_roles(self):
        normal=self.plan('audit')
        lean=self.plan('audit','--lean-audit','--focus','art')
        roles=sum(lean['waves'],[])
        self.assertEqual(set(roles),{'scope','coverage','gameplay','mobile','critic','critical','art'})
        self.assertLess(lean['reserved'],normal['reserved'])
        self.assertFalse(self.plan('audit','--lean-audit','--remaining','11999')['waves'])
        risky=self.plan('audit','--lean-audit','--risk','high')
        self.assertTrue({'economy','monetization','architecture'}<=set(sum(risky['waves'],[])))
