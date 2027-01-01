"""Offline checks for opt-in board communication."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import install

ROOT = Path(__file__).resolve().parents[1]/'skill'


class HubTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.git('init','-q')
        self.git('commit','--allow-empty','-qm','base')
        self.board('add game --owner engineer --hub --file src/game.js')
        self.board('start game')

    def git(self,*args):
        subprocess.run(['git','-c','user.name=Test','-c','user.email=test@example.com',*args],
                       cwd=self.root,check=True)

    def invoke(self,script,cmd,fail):
        result=subprocess.run([sys.executable,'-B',str(ROOT/script),*cmd.split()],cwd=self.root,
                              text=True,capture_output=True)
        self.assertEqual(result.returncode!=0,fail,result.stderr)
        self.assertNotIn('Traceback',result.stderr)
        return result.stdout

    def board(self,cmd,fail=False):
        return self.invoke('board.py',cmd,fail)

    def hub(self,cmd,fail=False):
        out=self.invoke('hub.py',cmd,fail)
        return None if fail else json.loads(out)

    def finish(self):
        self.board('check game -- git status')
        self.board('approve game --owner qa --note replay-passed')

    def test_delivery_is_private_to_the_addressed_inbox(self):
        msg='send game art engineer corner contrast'
        self.hub(msg)
        self.hub(msg)
        self.hub(msg+'-changed',True)
        self.assertEqual(self.hub('inbox game runner')['messages'],[])
        items=self.hub('inbox game engineer')['messages']
        self.assertEqual([x['body'] for x in items],['contrast'])
        self.hub('ack game engineer corner')
        self.assertEqual(self.hub('inbox game engineer')['messages'],[])

    def test_no_broadcast_or_author_to_reviewer(self):
        for target in ('everyone','engineer','critical','review','auditor','critic'):
            self.hub(f'send game engineer {target} note good',True)
        self.hub('send game lead review requirements evidence')
        self.hub('send game runner engineer case retry')

    def test_limits_across_attempts(self):
        self.hub('send game art engineer large '+'x'*401,True)
        for i in range(8):
            self.hub(f'send game art engineer k{i} clue{i}')
        self.board('check game -- git rev-parse --verify missing',True)
        self.board('start game')
        self.hub('send game art engineer extra clue',True)
        self.assertFalse(self.hub('inbox game engineer')['messages'])

    def test_disputed_decision_blocks_review(self):
        self.hub('propose game art camera close')
        self.hub('propose game mobile camera wide')
        self.board('check game -- git status',True)
        self.assertEqual(self.hub('inbox game lead')['conflicts'],['camera'])
        self.hub('resolve game camera wide')
        self.finish()
        self.hub('send game lead art stale message',True)

    def test_dependency_inbox_and_scoped_memory(self):
        self.board('add ship --owner docs --hub --dep game')
        self.hub('remember game corner evidence',True)
        self.board('start ship',True)
        self.finish()
        self.board('start ship')
        self.assertEqual(self.hub('inbox ship lead')['dependencies'][0]['id'],'game')
        self.hub('remember game corner evidence')
        self.assertEqual(self.hub('recall game corner')['body'],'evidence')
        self.git('commit','--allow-empty','-qm','next')
        self.hub('recall game corner',True)

    def test_file_collision_and_opt_in(self):
        self.board('add other --owner builder --file src')
        self.board('start other',True)
        self.board('link other --edge touches src/game.js',True)
        self.hub('inbox other lead',True)
        self.finish()
        self.board('start other')

    def test_installed(self):
        files=install.files()
        self.assertIn('skills/sonnet-team/hub.py',files)
        self.assertIn('skills/sonnet-team/COORDINATION.md',files)

    def test_exhausted_repairs_release_the_file(self):
        for i in range(3):
            if i:
                self.board('start game')
            self.board('check game -- git rev-parse --verify missing',True)
        self.board('start game',True)
        self.board('add next --owner builder --hub --file src')
        self.board('start next')

    def test_simultaneous_starts_are_serialized(self):
        for name in ('one','two'):
            self.board(f'add {name} --owner builder --hub --file lib/main.js')
        runs=[subprocess.Popen([sys.executable,'-B',str(ROOT/'board.py'),'start',name],
                               cwd=self.root,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
              for name in ('one','two')]
        errors=[run.communicate(timeout=15)[1] for run in runs]
        self.assertEqual(sorted(run.returncode for run in runs),[0,1])
        self.assertIn(b'File owned by',b''.join(errors))

    def test_new_conflict_during_review_blocks_approval(self):
        self.board('check game -- git status')
        self.hub('propose game art colors blue')
        self.hub('propose game mobile colors red')
        self.board('approve game --owner qa --note replay',True)
        self.hub('resolve game colors green',True)
        self.hub('resolve game colors blue')
        self.hub('propose game ux colors red',True)
        self.board('approve game --owner qa --note replay')

    def test_memory_dirty_or_expired(self):
        import sqlite3
        self.finish()
        self.hub('remember game test replay')
        (self.root/'dirty').touch()
        self.hub('recall game test',True)
        (self.root/'dirty').unlink()
        with sqlite3.connect(self.root/'.git/team-board.db') as db:
            db.execute('UPDATE hub_memory SET stamp=0')
        self.hub('recall game test',True)

    def test_conflict_arriving_inside_check_is_rechecked(self):
        self.hub('propose game art camera close')
        self.board(f'check game -- {sys.executable} -B {ROOT/"hub.py"} propose game mobile camera wide',True)
        self.assertEqual(self.hub('inbox game lead')['conflicts'],['camera'])
        self.hub('resolve game camera close')
        self.finish()

    def batch(self,mode,items,attempt=1,fail=False):
        result=subprocess.run([sys.executable,'-B',ROOT/'hub.py',mode,'game',str(attempt)],
            input=json.dumps(items),text=True,cwd=self.root,capture_output=True)
        self.assertEqual(result.returncode!=0,fail,result.stderr)
        self.assertNotIn('Traceback',result.stderr)
        return None if fail else json.loads(result.stdout)

    def test_digest_requires_explicit_ack(self):
        rows=[['art','engineer','color','More contrast'],['runner','lead','test','Pass']]
        self.batch('post',rows)
        digest=self.batch('pending',[])
        self.assertEqual(len(digest),2)
        self.assertEqual(self.batch('pending',[]),digest)
        self.batch('confirm',[['engineer','color']])
        self.assertEqual(self.batch('pending',[]),[digest[1]])

    def test_atomic_batches(self):
        good=['art','engineer','color','Blue']
        for bad in [['art','review','bad','Leak'],['runner','lead','k',123],good[:-1],good*2]:
            self.batch('post',[good,bad],fail=True)
            self.assertEqual(self.batch('pending',[]),[])
        self.batch('post',[good])
        self.batch('confirm',[['engineer','color'],['lead','absent']],fail=True)
        self.assertEqual(len(self.batch('pending',[])),1)
        self.batch('post',[good]*9,fail=True)
        self.batch('pending',[],2,True)
