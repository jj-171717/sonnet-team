"""Synthetic trials exercise the comparison tool, never model quality."""
import json
from pathlib import Path
import tempfile
import unittest

import install
import rematch


class BlindTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.out = self.root/'comparison'
        for pair in range(1,4):
            path = self.root/str(pair)
            path.mkdir()
            for arm in ('team','solo'):
                (path/(arm+'.html')).write_text(f'<title>{arm}</title><canvas>{pair}{arm}</canvas>')
        rematch.prepare(self.root,self.out)
        self.key = json.loads((self.out/'key.json').read_text())
        self.rows = [dict(pick=label,a=True,b=True,why='clearer feedback') for label in self.key['team']]
        self.ballot = dict(id=self.key['id'],votes=self.rows)

    def result(self,costs=None):
        return rematch.evaluate(self.key,self.ballot,costs)

    def test_first_position_rotates_even_with_repeated_random_choices(self):
        from unittest.mock import patch
        out = self.root/'rotated'
        with patch.object(rematch.secrets,'choice',return_value='A'):
            rematch.prepare(self.root,out)
        self.assertEqual(set(json.loads((out/'key.json').read_text())['team']),{'A','B'})

    def test_solo_failures_are_reported(self):
        self.rows[1]['b' if self.key['team'][1]=='A' else 'a']=False
        self.assertEqual(self.result()['failed_solo_pairs'],[2])

    def test_installed_blind_page(self):
        files = install.files()
        for name in ('rematch.py','playtest.html'):
            self.assertIn('skills/sonnet-team/'+name,files)
        page = (self.out/'play.html').read_text()
        self.assertIn("frame.setAttribute('sandbox','allow-scripts')",page)
        for word in ('team.html','solo.html','<canvas>',str(self.root),'@@DATA@@'):
            self.assertNotIn(word,page)
        self.assertIn(self.key['id'],page)
        with self.assertRaises(FileExistsError):
            rematch.prepare(self.root,self.out)

    def test_preference_and_price_are_separate(self):
        self.rows[0]['pick']='tie'
        result = self.result()
        self.assertEqual(result['team_wins'],2)
        self.assertEqual(result['ties'],1)
        self.assertEqual(result['status'],'cost unknown')
        costs = dict(limit='0.5',team=['0.4']*3,solo=['0.5']*3)
        self.assertEqual(self.result(costs)['status'],'pilot win')
        costs['team'][1]='0.500000000001'
        self.assertEqual(self.result(costs)['status'],'budget exceeded')
        costs['team'][1]='nan'
        with self.assertRaises(ValueError):
            self.result(costs)

    def test_broken_team_build_blocks_even_with_votes(self):
        self.rows[0][self.key['team'][0].lower()]=False
        self.assertEqual(self.result()['status'],'playability failed')

    def test_ties_and_losses_are_not_wins(self):
        for row in self.rows:
            row['pick']='B' if row['pick']=='A' else 'A'
        self.rows[0]['pick']='tie'
        self.assertEqual(self.result()['solo_wins'],2)
        self.assertEqual(self.result()['status'],'no pilot win')

    def test_incomplete_or_wrong_ballot(self):
        for field,value in (('id','elsewhere'),('votes',self.rows[:2])):
            with self.assertRaises(ValueError):
                rematch.evaluate(self.key,dict(self.ballot,**{field:value}),None)
        for field,value in (('a',1),('why','  '),('pick','?')):
            with self.assertRaises(ValueError):
                rows=[dict(self.rows[0],**{field:value}),*self.rows[1:]]
                rematch.evaluate(self.key,dict(self.ballot,votes=rows),None)

    def test_duplicate_build_and_missing_build(self):
        source = self.root/'1/solo.html'
        source.write_bytes((self.root/'1/team.html').read_bytes())
        with self.assertRaises(ValueError):
            rematch.prepare(self.root,self.root/'duplicate')
        source.unlink()
        with self.assertRaises(FileNotFoundError):
            rematch.prepare(self.root,self.root/'missing')

    def confirmation(self):
        for i in range(1,11):
            folder = self.root/'fresh'/str(i)
            folder.mkdir(parents=True)
            for name in ('solo','team'):
                (folder/(name+'.html')).write_text(f'<p>New {name} {i}</p>')
        dest = self.root/'ten'
        rematch.prepare(self.root/'fresh',dest,self.key)
        key = rematch.read(dest/'key.json')
        self.assertEqual(key['team'].count('A'),5)
        rows = [dict(pick=label,a=True,b=True,why='controls') for label in key['team']]
        costs = dict(id=key['id'],limit='1',solo=['.25']*10,team=['.49']*10)
        return key,dict(id=key['id'],votes=rows),costs

    def test_ten_fresh_pairs_and_all_costs(self):
        key,ballot,costs = self.confirmation()
        for row in ballot['votes'][:3]:
            row['pick']='tie'
        result = rematch.evaluate(key,ballot,costs)
        self.assertEqual(result['status'],'confirmation win')
        self.assertEqual(result['team_minus_solo_usd'],'2.40')
        ballot['votes'][3]['pick']='tie'
        self.assertEqual(rematch.evaluate(key,ballot,costs)['status'],'no confirmation win')
        costs['id']='other'
        with self.assertRaises(ValueError):
            rematch.evaluate(key,ballot,costs)

    def test_no_pilot_reuse(self):
        with self.assertRaises(ValueError):
            rematch.prepare(self.root,self.root/'wrong',self.key)

    def test_creative_changes_need_losing_votes(self):
        for row in self.rows:
            row['factor']='controls'
        self.assertIsNone(self.result()['repair'])
        for row in self.rows[:2]:
            row['pick']='A' if row['pick']=='B' else 'B'
            row['factor']='readability'
        repair=self.result()['repair']
        self.assertEqual(repair['pairs'],[1,2])
        self.assertEqual(repair['factor'],'readability')
        self.rows[2][self.key['team'][2].lower()]=False
        self.assertEqual(self.result()['repair']['factor'],'playability')

    def test_unknown_factor_rejected(self):
        self.rows[0]['factor']='invalid'
        with self.assertRaises(ValueError):
            self.result()
