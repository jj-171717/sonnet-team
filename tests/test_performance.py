"""Synthetic matched trials check the evaluator, never actual model performance."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

GATE = (Path(__file__).resolve().parents[1]/'benchmarks'/'gate.py')


class PerformanceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.csv = self.root/'paired.csv'
        self.rows = []
        for n in range(90):
            for arm,cost in [('opus','1'),('hybrid','.4')]:
                self.rows.append(dict(task=str(n//3),trial=str(n%3),arm=arm,score=95,usd=cost,
                                      accepted=1,critical=0,seconds=n+1,retries=n%2 if arm=='opus' else 0,
                                      baseline='opus-team@fixture',
                                      tests='pass',revision=f'rev-{n//3}'))

    def run_gate(self,*options,code):
        with self.csv.open('w',newline='') as target:
            writer = csv.DictWriter(target,fieldnames=self.rows[0])
            writer.writeheader()
            writer.writerows(self.rows)
        cmd = [sys.executable,'-B',str(GATE),str(self.csv),*options]
        result = subprocess.run(cmd,text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,code,result.stderr+result.stdout[:300])
        self.assertNotIn('private text',result.stdout+result.stderr)
        return json.loads(result.stdout)

    def test_quality_miss_is_not_a_successful_test(self):
        for row in self.rows[1::2]:
            row['score'] = 91
        report = self.run_gate(code=1)
        self.assertEqual(report['failed_gates'],['quality'])

    def test_cost_and_critical_failure(self):
        for row in self.rows[1::2]:
            row['usd'] = '.50'
        self.rows[1].update(critical=1,score=0,accepted=0)
        report = self.run_gate(code=1)
        self.assertIn('cost',report['failed_gates'])
        self.assertIn('critical',report['failed_gates'])

    def test_complete_comparison(self):
        report = self.run_gate(code=3)
        self.assertEqual(report['pairs'],90)
        self.assertEqual(report['arms']['hybrid']['p95_seconds'],86)
        self.assertEqual(report['arms']['opus']['first_pass_rate'],.5)
        self.assertTrue(report['passes_numeric_gates'])

    def test_missing_partner(self):
        self.rows.pop()
        self.assertEqual(self.run_gate(code=2)['status'],'invalid')

    def test_duplicate_with_spaces(self):
        self.rows[-1]['trial'] = ' 1 '
        self.run_gate(code=2)

    def archive(self):
        for index,row in enumerate(self.rows):
            row['result_file'] = f'run-{index}.json'
            data = dict(type='result',session_id=str(index),is_error=False,result='private text',
                        duration_ms=1000*row.pop('seconds'),total_cost_usd=float(row.pop('usd')))
            models = ['claude-opus-x','claude-haiku-5-5'] if row['arm']=='opus' else ['claude-sonnet-x','claude-haiku-5-5']
            data['modelUsage'] = dict.fromkeys(models,dict(outputTokens=10,costUSD=data['total_cost_usd']/2))
            (self.root/row['result_file']).write_text(json.dumps(data))

    def test_archive_replay_and_duplicate_prevention(self):
        self.archive()
        result = self.run_gate('--results',str(self.root),code=0)
        self.assertEqual(result['cost_ratio'],.4)
        self.assertEqual(result['arms']['hybrid']['p95_seconds'],86)
        self.rows[4]['result_file']=self.rows[0]['result_file']
        self.run_gate('--results',str(self.root),code=2)

    def test_solo_sonnet_cannot_qualify_as_hybrid(self):
        self.archive()
        path = self.root/self.rows[1]['result_file']
        record = json.loads(path.read_text())
        record['modelUsage'] = {'claude-sonnet-x':{}}
        path.write_text(json.dumps(record))
        self.assertEqual(self.run_gate('--results',str(self.root),code=2)['status'],'invalid')

    def test_archive_disallows_paths(self):
        self.archive()
        self.rows[0]['result_file']='../unexpected.json'
        self.run_gate('--results',str(self.root),code=2)

    def test_errored_run_cannot_be_accepted(self):
        self.archive()
        path = self.root/self.rows[1]['result_file']
        record = json.loads(path.read_text())
        record['is_error'] = True
        path.write_text(json.dumps(record))
        self.run_gate('--results',str(self.root),code=2)

    def test_incomplete_measurement(self):
        self.rows[0]['seconds'] = 'NaN'
        self.run_gate(code=2)

    def test_invalid_archive_number(self):
        self.archive()
        path = self.root/self.rows[1]['result_file']
        record = json.loads(path.read_text())
        record['total_cost_usd'] = True
        path.write_text(json.dumps(record))
        self.run_gate('--results',str(self.root),code=2)

    def test_inconsistent_grade(self):
        self.rows[1]['critical']=1
        self.run_gate(code=2)

    def test_failed_attempt_included_in_cost(self):
        self.rows[1].update(accepted=0,score=0,usd=20)
        result = self.run_gate(code=1)
        self.assertEqual(result['arms']['hybrid']['accepted'],89)
        self.assertGreater(result['cost_ratio'],.5)

    def test_first_pass_release_boundary(self):
        self.archive()
        for passes,code in [(80,1),(81,0),(0,1)]:
            for n,row in enumerate(self.rows[1::2]):
                row['retries'] = int(n>=passes)
            result = self.run_gate('--results',str(self.root),code=code)
            self.assertEqual(result['status'],'pass' if passes>=81 else 'fail')
            self.assertEqual('first_pass' in result['failed_gates'],passes<81)

    def test_missing_retry_data_cannot_pass(self):
        self.archive()
        for row in self.rows:
            del row['retries']
        result = self.run_gate('--results',str(self.root),code=3)
        self.assertEqual(result['status'],'unverified')

    def test_reference_must_be_named_and_consistent(self):
        self.archive()
        for row in self.rows:
            row.pop('baseline')
        self.assertEqual(self.run_gate('--results',str(self.root),code=3)['status'],'unverified')
        for row in self.rows:
            row['baseline']='opus-team@frozen'
        self.rows[0]['baseline']='solo-opus@other'
        self.run_gate('--results',str(self.root),code=2)

    def test_solo_reference_cannot_be_called_opus_team(self):
        self.archive()
        path = self.root/self.rows[0]['result_file']
        record = json.loads(path.read_text())
        record['modelUsage']={'claude-opus-x':{}}
        path.write_text(json.dumps(record))
        self.run_gate('--results',str(self.root),code=2)

    def test_preflight_validates_only_complete_team_reference(self):
        self.archive()
        self.rows=[row for row in self.rows if row['arm']=='opus']
        args=['--results',str(self.root),'--reference-only']
        report=self.run_gate(*args,code=0)
        self.assertEqual(report['status'],'reference ready')
        self.assertEqual(report['sessions'],90)
        self.assertNotIn('cost_ratio',report)
        self.rows.pop()
        self.run_gate(*args,code=2)

    def test_preflight_rejects_mixed_and_duplicate_trials(self):
        self.archive()
        args=['--results',str(self.root),'--reference-only']
        self.run_gate(*args,code=2)
        self.rows=[row for row in self.rows if row['arm']=='opus']
        self.rows[0]['trial']=self.rows[1]['trial']
        self.run_gate(*args,code=2)

    def test_solo_opus_is_diagnostic_only(self):
        self.archive()
        for row in self.rows:
            row['baseline']='solo-opus@fixture'
            if row['arm']=='opus':
                path=self.root/row['result_file']
                record=json.loads(path.read_text())
                record['modelUsage']={'claude-opus-x':dict(outputTokens=20,costUSD=1)}
                path.write_text(json.dumps(record))
        report=self.run_gate('--results',str(self.root),code=3)
        self.assertTrue(report['passes_numeric_gates'])
        self.assertFalse(report['team_reference'])

    def test_repeated_receipt_field_rejected(self):
        self.archive()
        path=self.root/self.rows[1]['result_file']
        path.write_text('{"is_error":true,'+path.read_text()[1:])
        self.run_gate('--results',str(self.root),code=2)

    def test_no_accepted_reference_is_invalid(self):
        self.archive()
        self.rows=self.rows[::2]
        for row in self.rows:
            row['accepted']=0
        self.run_gate('--results',str(self.root),'--reference-only',code=2)
