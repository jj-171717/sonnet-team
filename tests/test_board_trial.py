"""Regression checks for the matched board experiment."""
import unittest
import board_trial as trial


class TrialTests(unittest.TestCase):
    def test_grouped_delivery(self):
        result=trial.grouped(8)
        self.assertEqual((result["calls"],result["delivered"]),(5,8))

    def test_equal_delivery(self):
        normal,hub = trial.pair(4)
        self.assertEqual([r['delivered'] for r in (normal,hub)],[4,4])
        self.assertEqual([r['reads'] for r in (normal,hub)],[1,4])
        self.assertGreater(hub['calls'],normal['calls'])

    def test_guards(self):
        self.assertEqual(trial.guards(False),dict(overlap=False,dispute=False))
        self.assertEqual(trial.guards(True),dict(overlap=True,dispute=True))

    def test_budget(self):
        normal,hub = trial.pair(9)
        self.assertEqual(normal['delivered'],9)
        self.assertEqual(hub['delivered'],8)
        self.assertEqual(hub['blocked'],1)

    def test_real_pairs_include_failed_spend(self):
        rows=[trial_row(arm,i) for i in range(2) for arm in ('normal','hub')]
        rows[1]['accepted']='0'
        result=trial.live(rows)
        self.assertEqual(result['hub']['usd_per_accepted'],2)
        self.assertEqual(result['normal']['usd_per_accepted'],1)
        self.assertEqual(result['pairs'],2)

    def test_all_failures_stay_visible(self):
        rows=[trial_row(arm,0) for arm in ("hub","normal")]
        rows[0]["accepted"]="0"
        result=trial.live(rows)["hub"]
        self.assertIsNone(result["usd_per_accepted"])
        self.assertEqual(result["total_usd"],1)

    def test_bad_timing_or_error_counts(self):
        for field,value in [("seconds","inf"),("handoff_errors","-1"),("retries","-1")]:
            bad=trial_row("hub",0)
            bad[field]=value
            with self.assertRaises(ValueError):
                trial.live([trial_row("normal",0),bad])

    def test_invalid_comparisons(self):
        rows=[trial_row(arm,0) for arm in ('normal','hub')]
        for bad in [rows[:1],rows+rows,[rows[0],dict(rows[1],brief='different')],
                    [rows[0],dict(rows[1],arm='opus')],[rows[0],dict(rows[1],usd='nan')]]:
            with self.assertRaises(ValueError):
                trial.live(bad)


def trial_row(arm,i):
    return dict(task='game',trial=str(i),arm=arm,brief='same',setup='same',
                score='90',usd='1',accepted='1',retries='0',handoff_errors='0',seconds='1')
