"""One real scout can establish that a brand-new game has no build to run."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUILD = [['runner'],['critical']]


class EmptyProjectTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        subprocess.run(['git','init','-q'],cwd=self.root,check=True)
        self.command('install.py')

    def command(self,name,*args,ok=True):
        base = ROOT if name=='install.py' else self.root/'.claude/skills/sonnet-team'
        result = subprocess.run([sys.executable,'-B',str(base/name),*args],cwd=self.root,
                                capture_output=True,text=True)
        self.assertEqual(result.returncode,0 if ok else 2,result.stderr)
        return result.stdout

    def handoff(self,path='index.html',*sources,kind='web-game',ok=True):
        self.command('research.py','trial',kind,'--new-entry',path,*sources,
                     '--finding','Fresh game with one bend','--approach','Start on the road',
                     '--check','Drive, miss and retry',ok=ok)

    def plan(self,*args):
        return json.loads(self.command('team.py','plan','web-game','--run','trial',*args))

    def test_scout_and_two_haiku_launches(self):
        self.assertEqual(self.plan()['waves'],[['scout']])
        self.command('guard.py','claim','research','trial','36000')
        self.handoff()
        result = self.plan('--remaining','6000','--details')
        self.assertEqual(result['waves'],BUILD)
        self.assertEqual(result['worker_calls'],{'claude-haiku-5-5':2})
        self.assertEqual(result['research']['new_entry'],'index.html')
        self.assertEqual(result['reserved'],6000)
        self.assertEqual(result['code_owner'],'sonnet')
        self.assertEqual(self.plan('--remaining','5999')['decision'],'budget-stop')

    def test_all_modes_and_high_risk(self):
        self.handoff()
        for mode in ('eco','balanced','performance'):
            self.assertEqual(self.plan('--mode',mode)['waves'],BUILD)
            cautious = self.plan('--mode',mode,'--risk','high')
            self.assertEqual(cautious['waves'],[['runner'],*BUILD])

    def test_cannot_use_an_existing_build_or_another_kind(self):
        self.handoff(kind='bug',ok=False)
        (self.root/'index.html').write_text('existing game')
        self.handoff(ok=False)
        self.handoff('other.html',ok=False)
        self.assertEqual(self.plan()['division'],'research')

    def test_no_escaped_paths_symlinks_or_private_folders(self):
        (self.root/'redirect').symlink_to(self.root.parent,target_is_directory=True)
        (self.root/'dangling.html').symlink_to('absent')
        for path in ('../game.html','/game.html','.git/game.html','redirect/game.html',
                     '.claude/game.html','dangling.html','game.js','C:\\game.html'):
            self.handoff(path,ok=False)

    def test_new_build_invalidates_cheap_preview_before_booking(self):
        self.handoff()
        flags = ('--opus-usd','1','--estimate-usd','.2')
        self.assertEqual(self.plan(*flags)['decision'],'preview')
        (self.root/'index.html').write_text('unrelated work')
        stopped = self.plan(*flags,'--book','build')
        self.assertEqual(stopped['decision'],'budget-stop')
        self.assertFalse(stopped['waves'])
        with sqlite3.connect(self.root/'.git/sonnet-metrics.db') as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM holds').fetchone()[0],0)

    def checked(self,row,start=True,failed=False,targets=(),flag='--web-run'):
        from tests import test_suite
        case=test_suite.SuiteTests()
        case.root=self.root
        if start:
            case.spec=dict(focus=[sys.executable,'-c','pass'],regression=[sys.executable,'-c','exit(0)'],
                           protect=['probe.py'],challenge=dict(designer='scout',check='canvas',expected=True,
                           command=[sys.executable,'-B','probe.py']))
            (self.root/'probe.py').write_text("import json,pathlib\nprint(json.dumps(dict(check='canvas',actual=any('<canvas' in p.read_text() for p in pathlib.Path('.').rglob('*.html')))))")
            case.write_plan()
            case.cli('start','a','hard','12000','a','--suite','suite.json',flag,'trial',*targets)
        case.commit()
        state=case.cli('status','a')
        record=dict(session_id=row['reviewer'],type='result',is_error=False,
                    modelUsage={'claude-haiku-5-5':{'outputTokens':65}},
                    result=dict(task='a',run_id=state['run_id'],author='a',revision=case.git('rev-parse','HEAD'),
                                suite=state['suite']['digest'],decision=row['decision'],evidence='Replay'))
        path=self.root/'.git'/'review'
        path.write_text(json.dumps(record))
        (self.root/'.git/report').write_text(json.dumps(row))
        return case.cli('check','--review',path,'--play-report','.git/report','a','100',row['reviewer'],
                        '2000',code=int(failed or row['decision']=='repair'))

    def test_retry_uses_the_same_scout_note_after_creation(self):
        self.handoff('arcade/start.html')
        (self.root/'arcade').mkdir()
        (self.root/'arcade/start.html').write_text('first attempt')
        self.assertFalse(self.plan('--failures','1')['waves'])
        import hashlib
        report=dict(run='trial',entry='arcade/start.html',sha256=hashlib.sha256(b'first attempt').hexdigest(),
                    writer='a',runner='b',reviewer='c',decision='repair',issues='Input missed')
        self.checked(report)
        def attempt(number):
            return self.plan('--failures',str(number),'--play-report','.git/report')['waves']
        self.assertEqual(attempt(1),BUILD)
        self.assertFalse(attempt(2))
        (self.root/'arcade/start.html').write_text('second attempt')
        report.update(sha256=hashlib.sha256(b'second attempt').hexdigest(),reviewer='fresh')
        self.checked(report,False)
        self.assertFalse(attempt(1))
        self.assertEqual(attempt(2),BUILD)
        with sqlite3.connect(self.root/'.git/sonnet-metrics.db') as db:
            db.execute('UPDATE game_clock SET started=started-2000')
        self.assertFalse(attempt(2))
        self.assertEqual(self.plan('--failures','2')['decision'],'replan')
        self.assertEqual(self.plan('--verified')['decision'],'budget-stop')

    def test_new_game_does_not_override_source_requirements(self):
        (self.root/'brief.md').write_text('no drift')
        self.handoff('race.html','--source','brief.md')
        self.assertEqual(self.plan()['waves'],BUILD)
        self.assertEqual(self.plan('--current')['division'],'research')
        (self.root/'brief.md').write_text('with drift')
        self.assertEqual(self.plan()['division'],'research')

    def test_booking_keeps_research_and_repair_in_the_same_budget(self):
        plan = self.plan('--opus-usd','1','--estimate-usd','.05','--book','research')
        self.assertEqual(plan['waves'],[['scout']])
        self.handoff()
        approved = self.plan('--estimate-usd','.44','--book','build')
        self.assertEqual(approved['waves'],BUILD)
        self.assertEqual(approved['spend']['remaining_usd'],'0.00')
        denied = self.plan('--failures','1','--estimate-usd','.01','--book','repair')
        self.assertEqual(denied['decision'],'budget-stop')
        self.assertEqual(denied['waves'],[])

    def test_no_evidence_without_a_real_source_or_missing_entry(self):
        for kind in ('web-game','bug','lookup'):
            self.command('research.py','trial',kind,'--finding','empty','--approach','build',
                         '--check','test',ok=False)
        self.assertEqual(self.plan()['division'],'research')

    def test_deadline_survives_replanning(self):
        plan=self.plan('--game-minutes','60')
        t=plan['game_clock_unix']
        self.assertEqual(t['first_playable']-t['now'],1080)
        self.assertEqual(self.plan('--game-minutes','61')['decision'],'budget-stop')
        self.handoff()
        with sqlite3.connect(self.root/'.git/sonnet-metrics.db') as db:
            db.execute('UPDATE game_clock SET started=started-1100')
        late=self.plan()
        self.assertEqual(late['decision'],'budget-stop')
        self.assertFalse(late['waves'])

    def test_approval_with_failed_challenge_allows_repair_only(self):
        row=self.play_fixture(b'<div></div>')
        entry=self.checked(row,failed=True)['history'][-1]
        self.assertEqual(entry['error'],'challenge mismatch')
        self.assertEqual(self.verify_row(row),'budget-stop')
        self.assertEqual(self.plan('--failures','1','--play-report','.git/report')['waves'],BUILD)

    def play_fixture(self,body,researched=False):
        import hashlib
        if not researched:
            self.handoff()
        (self.root/'index.html').write_bytes(body)
        row=dict(run='trial',entry='index.html',sha256=hashlib.sha256(body).hexdigest(),
                 writer='a',runner='b',reviewer='c',decision='approve')
        row['checks']={k:dict(passed=True,evidence=k) for k in 'primary_input hard_case restart desktop touch'.split()}
        self.assertEqual(self.verify_row(row),'budget-stop')
        row.update(visual={k:'observed '+k for k in __import__('principal').VISUAL},
                   frames=dict(desktop='wide',phone='small'),challenge='Exit is visible after the bend')
        from PIL import Image
        row['performance']={}
        for view,size,device in [('desktop',(960,540),'desktop'),('phone',(360,740),'emulated')]:
            im=Image.new('RGB',size,'blue')
            im.paste('green',(20,20,110,110))
            im.save(self.root/row['frames'][view],format='PNG')
            row['performance'][view]=dict(viewport=list(size),device=device,action='drive',frame_ms=[20]*120)
        return row

    def test_play_proof(self):
        row=self.play_fixture(b'<canvas></canvas>')
        self.assertEqual(self.verify_row(row),'budget-stop')
        self.checked(row)
        self.assertEqual(self.verify_row(row),'budget-stop')
        self.command('loop.py','release','a','.git/review')
        self.assertEqual(self.verify_row(row),'complete')
        row['frames']['phone']='wide'
        self.assertEqual(self.verify_row(row),'budget-stop')
        row['frames']['phone']='small'
        self.assertEqual(self.verify_row(dict(row,reviewer='b')),'budget-stop')
        self.assertEqual(self.verify_row(dict(row,sha256='stale')),'budget-stop')
        row['checks']['hard_case']['passed']=False
        self.assertEqual(self.verify_row(row),'budget-stop')

    def verify_row(self,row):
        (self.root/'.git/report').write_text(json.dumps(row))
        return self.plan('--verified','--play-report','.git/report')['decision']

    def test_static_visual_needs_bound_review_without_game_timings(self):
        row=self.play_fixture(b'<canvas></canvas>')
        row.pop('performance')
        (self.root/'brief.md').write_text('Check the page')
        self.command('research.py','trial','feature','--source','brief.md','--finding','page',
                     '--approach','measure','--check','inspect')
        def final():
            output=self.command('team.py','plan','feature','--run','trial','--visual',
                                '--verified','--play-report','.git/report')
            return json.loads(output)['decision']
        (self.root/'.git/report').write_text(json.dumps(row))
        self.assertEqual(final(),'budget-stop')
        self.checked(row,flag='--visual-run')
        self.assertEqual(final(),'budget-stop')
        self.command('loop.py','release','a','.git/review')
        self.assertEqual(final(),'complete')
        self.assertEqual(self.verify_row(row),'budget-stop')
