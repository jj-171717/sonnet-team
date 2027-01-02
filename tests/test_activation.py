"""Reproduce the Midnight Velocity name collision in a disposable project."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class ActivationTests(unittest.TestCase):
    def setUp(self):
        work=tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)/'game'
        self.root.mkdir()
        self.repo=self.root.parent/'source'
        shutil.copytree(ROOT,self.repo,ignore=shutil.ignore_patterns('.git','__pycache__'))
        for folder in (self.repo,self.root):
            subprocess.run(['git','init','-q'],cwd=folder,check=True)
        self.commit(self.repo)
        self.skill=self.root/'.claude/skills/sonnet-team'
        self.cli(self.repo/'install.py',raw=True)
        self.revision=self.git(self.repo,'rev-parse','HEAD')

    def git(self,path,*args):
        return subprocess.check_output(['git',*args],cwd=path,text=True).strip()

    def commit(self,path):
        self.git(path,'add','.')
        self.git(path,'-c','user.name=QA','-c','user.email=test@example.com','commit','-qm','fixture')

    def cli(self,script,*args,ok=True,raw=False,event=None):
        p=subprocess.run([sys.executable,'-B',self.skill/script,*args],cwd=self.root,text=True,
                         input=json.dumps(event),capture_output=True,timeout=20)
        self.assertEqual(p.returncode==0,ok,p.stderr+p.stdout[:250])
        self.assertNotIn('Traceback',p.stderr)
        return p.stdout if raw or not ok else json.loads(p.stdout or '{}')

    def test_wrong_entry_with_green_roster(self):
        (self.skill/'SKILL.md').write_text('Unversioned any-chat fixture')
        self.assertEqual(self.cli('roster.py','verify','.claude/agents')['mismatches'],[])
        result=self.cli('team.py','plan','web-game','--run','trial')
        self.assertFalse(result['waves'])
        self.assertIn('SKILL.md',result['spend']['status'])
        self.cli('preflight.py','check',ok=False)

    def test_identity_and_missing_gate(self):
        result=self.cli('preflight.py','check')
        self.assertEqual(result['commit'],self.revision)
        self.assertEqual(result['profiles'],28)
        self.assertIn('name: sonnet-team-verified',(self.skill/'SKILL.md').read_text())
        self.cli('preflight.py','ready','sid',ok=False)
        (self.skill/'loop.py').unlink()
        self.cli('preflight.py','check',ok=False)

    def trace(self,name,model,images=()):
        path=self.root/'.git'/name
        counts=dict(input_tokens=7,output_tokens=11,cache_read_input_tokens=20,cache_creation_input_tokens=3)
        msg=dict(id='msg1',model=model,usage=counts,content=[dict(type='text',text='private payload')])
        rows=[dict(type='assistant',message=msg)]*2
        for index,image in enumerate(images):
            request=dict(type='tool_use',id=str(index),name='Read',input=dict(file_path=str(image)))
            result=dict(type='tool_result',tool_use_id=str(index),content=[dict(type='image')])
            rows.extend([dict(type='assistant',message=dict(msg,content=[request])),
                         dict(type='user',message=dict(content=[result]))])
        path.write_text(''.join(json.dumps(row)+'\n' for row in rows))
        return str(path)

    def begin(self):
        self.lead=dict(session_id='sid',hook_event_name='PreToolUse',
                       transcript_path=self.trace('lead','claude-sonnet-5-6'))
        self.cli('host.py','begin',event=self.lead)
        result=self.cli('preflight.py','ready','sid')
        self.folder=Path(result['evidence'])
        self.assertEqual(result['host'],'sonnet observed')

    def worker(self,role,agent,model='claude-haiku-5-5',images=(),review=None,ok=True):
        event=dict(self.lead,hook_event_name='SubagentStop',agent_type=role,agent_id=agent,
                   agent_transcript_path=self.trace(agent,model,images),last_assistant_message=json.dumps(review))
        self.cli('host.py','worker',event=event,ok=ok)

    def test_wrong_lead_or_agent_rejected(self):
        self.cli('host.py','begin',event=dict(session_id='sid',hook_event_name='PreToolUse',
                 transcript_path=self.trace('lead','claude-opus-5')),ok=False)
        self.begin()
        self.worker('general-purpose','other',ok=False)
        self.worker('st-scout','wrong','claude-sonnet-5-6',ok=False)
        self.assertFalse(list(self.folder.glob('worker-*.json')))

    def test_no_origin_for_uncommitted_checkout(self):
        (self.repo/'skill/workflow.md').write_text('modified')
        import install
        from unittest.mock import patch
        with patch.object(install,'BASE',self.repo):
            self.assertIsNone(install.source_revision())

    def prepare_run(self):
        from tests import test_suite
        case=test_suite.SuiteTests()
        case.root=self.root
        self.cli('research.py','trial','web-game','--new-entry','index.html','--finding','empty',
                 '--approach','test','--check','restart',raw=True)
        case.spec=dict(focus=['python3','-c','pass'],regression=['python3','-c','exit(0)'],protect=['probe.py'],
                       challenge=dict(designer='scout',check='answer',expected=2,command=['python3','probe.py']))
        (self.root/'probe.py').write_text("print('{\"check\":\"answer\",\"actual\":2}')")
        case.write_plan()
        self.start=('loop.py','start','sid','hard','36000','sid','--suite','suite.json','--web-run','trial',
                    '--feature','restart')
        self.cli(*self.start,ok=False)
        self.begin()
        self.cli(*self.start,ok=False)
        self.mock_browser()
        self.cli(*self.start,ok=False)

    def mock_browser(self):
        # Synthetic browser receipt only. The real browser CLI has a separate smoke test.
        import time
        probe=dict(commit=self.revision,time=time.time(),
                   probe={name:dict(samples=125,fps=50,p95_ms=20) for name in ('desktop','phone')})
        (self.folder/'browser.json').write_text(json.dumps(probe))

    def test_installed_trial(self):
        self.prepare_run()
        self.worker('st-scout','scout')
        state=self.cli(*self.start)
        report=self.build()
        self.review(state,report)
        self.check_and_release(report)
        self.cli('host.py','finish',event=dict(self.lead,hook_event_name='Stop'))
        saved=(self.folder/'report.json').read_text()
        result=json.loads(saved)
        self.assertTrue(result['release_bound'])
        self.assertTrue(result['browser_complete'])
        self.assertEqual(result['lead']['tokens']['output_tokens'],11)
        self.assertEqual(result['lead']['peak_context'],30)
        self.assertEqual(len(result['workers']),3)
        self.assertIsNone(result['billed_usd'])
        self.assertNotIn('private payload',saved)

    def build(self):
        from tests.test_new_game import EmptyProjectTests
        game=EmptyProjectTests()
        game.root=self.root
        row=game.play_fixture(b'<canvas></canvas>',researched=True)
        row.update(writer='sid',reviewer='critic',runner='runner',features={'restart':'Reset to start'},open_findings=[])
        self.commit(self.root)
        return row

    def review(self,state,row):
        review=dict(task='sid',run_id=state['run_id'],author='sid',revision=self.git(self.root,'rev-parse','HEAD'),
                    suite=state['suite']['digest'],decision='approve',evidence='Synthetic replay only')
        self.worker('st-runner','runner')
        images=[self.root/name for name in row['frames'].values()]
        self.worker('st-critical','critic',images=images[:1],review=review)
        self.file=self.folder/'review-critic.json'
        self.report=self.folder/'play.json'
        self.check=('loop.py','check','--review',str(self.file),'--play-report',str(self.report),'sid','100','critic','2000')
        self.report.write_text(json.dumps(row))
        self.cli(*self.check,ok=False)
        self.worker('st-critical','critic',images=images,review=review)

    def check_and_release(self,row):
        for changed in [dict(features={}),dict(features={'restart':'unverified'}),dict(open_findings=['overlap'])]:
            self.report.write_text(json.dumps(dict(row,**changed)))
            self.cli(*self.check,ok=False)
        self.report.write_text(json.dumps(row))
        self.assertEqual(self.cli(*self.check)['status'],'accepted')
        self.assertTrue(self.cli('loop.py','verify','sid')['verified'])
        self.assertTrue(self.cli('loop.py','release','sid',str(self.file))['review_bound'])
        plan=self.cli('team.py','plan','web-game','--run','trial','--verified','--play-report',str(self.report))
        self.assertEqual(plan['decision'],'complete')
