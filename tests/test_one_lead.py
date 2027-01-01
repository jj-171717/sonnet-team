"""The Sonnet session coordinates. All child calls use Haiku, including repairs."""
import contextlib
import io
import itertools
import json
import os
from unittest.mock import patch
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import gate
import install
import roster
import team
from tests.test_research import ready

HAIKU = 'claude-haiku-5-5'


class OneLeadTests(unittest.TestCase):
    def test_all_routes_and_retries(self):
        cases = itertools.product(team.ROUTES,team.MODES,range(3),('low','normal','high'),
                                  (None,0,10000,14000,18000,36000),(False,True))
        for kind,mode,failures,risk,left,done in cases:
            waves,_ = team.adaptive(kind,mode,failures,left,risk,False,done)
            for name in itertools.chain.from_iterable(waves):
                self.assertEqual(roster.profile(name)['model'],HAIKU,(kind,mode,risk,name))

    def test_solo_sessions_cannot_qualify_as_team_results(self):
        for name in ('claude-sonnet-x','claude-haiku-x','claude-opus-x','claude-sonnet-opus'):
            with self.assertRaises(ValueError,msg=name):
                gate.check_models({'modelUsage':{name:{}}},'hybrid')
        for extra in ('claude-sonnet-opus','claude-opus-x','unknown'):
            with self.assertRaises(ValueError,msg=extra):
                gate.check_models({'modelUsage':{HAIKU:{},'claude-sonnet-x':{},extra:{}}},'hybrid')
        gate.check_models({'modelUsage':{'claude-sonnet-x':{},HAIKU:{}}},'hybrid')

    def test_no_optional_sonnet_files(self):
        files = install.files()
        profiles = [body for name,body in files.items() if name.startswith('agents/')]
        self.assertEqual(len(profiles),28)
        for profile in profiles:
            self.assertIn('model: '+HAIKU+'\n',profile)
            self.assertNotIn('model: sonnet',profile)
        for name in ('planner','engineer','auditor'):
            self.assertIn(roster.profile(name)['effort'],{'high','xhigh'})

    def test_load_details_only_when_needed(self):
        files = install.files()
        skill = files['skills/sonnet-team/SKILL.md']
        self.assertIn('RUNBOOK.md',skill)
        self.assertIn('skills/sonnet-team/RUNBOOK.md',files)
        self.assertNotIn(roster.JOBS['inventory'][1],skill)
        self.assertIn('--details',skill)
        self.assertIn('loop.py verify',skill)

    def test_session_id_is_in_the_entry_skill(self):
        files = install.files()
        self.assertIn('${CLAUDE_SESSION_ID}',files['skills/sonnet-team/SKILL.md'])
        self.assertNotIn('${CLAUDE_SESSION_ID}',files['skills/sonnet-team/RUNBOOK.md'])

    def test_one_web_game_writer(self):
        for mode in team.MODES:
            waves = team.plan('web-game',mode,0)
            roles = list(itertools.chain.from_iterable(waves))
            writers = [role for role in roles if roster.profile(role)['write']]
            self.assertEqual(writers,['engineer'])
            self.assertEqual(roles,['scout','runner','engineer','runner','review'])
            self.assertEqual(roster.profile('engineer')['model'],HAIKU)
            self.assertEqual(roster.profile('engineer')['effort'],'xhigh')
            self.assertFalse(roster.profile('review')['write'])


class InstalledTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.home = self.root/'.claude'
        subprocess.run(['git','init','-q'],cwd=self.root,check=True)
        with contextlib.redirect_stdout(io.StringIO()):
            install.install(self.home,False)
        self.skill = self.home/'skills/sonnet-team'
        ready(self.root,'case','complex','web-game')

    def request(self,kind,*options):
        command = [sys.executable,'-B',str(self.skill/'team.py'),'plan',kind,'--run','case','--worker-writer',*options]
        return json.loads(subprocess.check_output(command,cwd=self.root,text=True))

    def test_installed_route_summaries(self):
        for kind,count in [('complex',7),('web-game',4),('feature',1)]:
            plan = self.request(kind)
            self.assertEqual(plan['lead_model'],'sonnet')
            self.assertEqual(plan['worker_calls'],{HAIKU:count})
            self.assertEqual(plan['reserved'],count*2000)
            self.assertNotIn('jobs',plan)

    def test_stale_worker_blocks_before_booking(self):
        worker = self.home/'agents/st-engineer.md'
        worker.write_text(worker.read_text().replace(HAIKU,'sonnet'))
        plan = self.request('complex','--opus-usd','2','--estimate-usd','.2','--book','build')
        self.assertEqual(plan['decision'],'budget-stop')
        self.assertFalse(plan['waves'])
        self.assertIn('st-engineer',plan['spend']['status'])
        with sqlite3.connect(self.root/'.git/sonnet-metrics.db') as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM holds').fetchone()[0],0)

    def test_all_in_ceiling_includes_scout_and_retries(self):
        initial = self.request('bug','--opus-usd','1','--estimate-usd','.04','--book','research')
        self.assertEqual(initial['division'],'research')
        ready(self.root,'case','bug')
        delivery = self.request('bug','--estimate-usd','.45','--book','delivery')
        self.assertEqual(delivery['spend']['remaining_usd'],'0.00')
        self.assertEqual(delivery['worker_calls'],{HAIKU:5})
        denied = self.request('bug','--failures','1','--estimate-usd','.01','--book','repair')
        self.assertEqual(denied['decision'],'budget-stop')
        self.assertEqual(denied['worker_calls'],{})

    def test_web_game_cannot_borrow_complex_forecast(self):
        import routing
        with sqlite3.connect(self.root/'.git/sonnet-routes.db') as db:
            for n in range(12):
                routing.store(db,dict(task=str(n),full_score=100,compact_score=100,full_usd=.6,
                                      compact_usd=.2,full_pass=True,compact_pass=True,critical=False))
        plan = self.request('web-game')
        self.assertEqual(plan['route'],'other')
        self.assertEqual(plan['waves'],[['runner'],['engineer'],['runner'],['review']])
        pending = self.request('web-game','--opus-usd','2')
        self.assertEqual(pending['spend']['status'],'estimate required')


    def test_force_parent_or_expensive_model_stops_before_charging(self):
        for forced in ('','sonnet','opus'):
            env = dict(CLAUDE_CODE_SUBAGENT_MODEL_FORCE='1',CLAUDE_CODE_SUBAGENT_MODEL=forced)
            with patch.dict(os.environ,env):
                plan = self.request('complex','--opus-usd','2','--estimate-usd','.2','--book','build')
                self.assertEqual(plan['decision'],'budget-stop')
                self.assertEqual(plan['worker_calls'],{})
        with patch.dict(os.environ,CLAUDE_CODE_SUBAGENT_MODEL_FORCE='1',CLAUDE_CODE_SUBAGENT_MODEL=HAIKU):
            plan = self.request('complex','--opus-usd','2','--estimate-usd','.2','--book','build')
            self.assertEqual(plan['spend']['status'],'reserved')
