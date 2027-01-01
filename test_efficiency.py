"""Offline role comparisons. Synthetic rows do not qualify production changes."""
import unittest
import efficiency
import loop


def sample(task,effort):
    return dict(task=task,setup='fixed',role='engineer',effort=effort,score='90',
                checks='pass',accepted='1',usd='.4' if effort=='high' else '.6',critical='0')


class EfficiencyTests(unittest.TestCase):
    def setUp(self):
        self.rows=[sample(t,e) for t in ('a','b') for e in ('high','xhigh')]

    def test_matched(self):
        result=efficiency.report(self.rows)
        self.assertEqual(result['decision'],'confirm on fresh tasks')
        self.assertEqual(result['pairs'],2)
        self.assertEqual(result['role'],'engineer')

    def test_keep_default_on_regression_or_no_savings(self):
        for change in (dict(score='89'),dict(usd='.8'),dict(accepted='0',checks='fail')):
            rows=[dict(self.rows[0],**change),*self.rows[1:]]
            self.assertEqual(efficiency.report(rows)['decision'],'keep default')

    def test_invalid(self):
        for edit in (dict(usd='nan'),dict(setup='other'),dict(role='runner'),dict(checks='fail'),
                     dict(critical='1'),dict(effort='low'),dict(task='')):
            with self.assertRaises(ValueError):
                efficiency.report([dict(self.rows[0],**edit),*self.rows[1:]])
        for rows in ([],self.rows[:-1],self.rows+self.rows):
            with self.assertRaises(ValueError):
                efficiency.report(rows)

    def test_repair_uses_failure_stage(self):
        state=loop.begin('hard',12000,'author')
        loop.advance(state,30,False,'reviewer','abc',3000)
        state['history'][-1]['tests']=[dict(name='focus',status='passed'),dict(name='style',status='failed')]
        self.assertIn('style',loop.hook(state)['reason'])
        self.assertEqual(loop.hook(state),{})
