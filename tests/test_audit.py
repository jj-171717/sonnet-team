"""Private audit fixtures. No model or billing calls."""
import csv
import json
import unittest

import audit
from tests import test_performance


class AuditTests(unittest.TestCase):
    def setUp(self):
        case=test_performance.PerformanceTests()
        case.setUp()
        self.addCleanup(case.doCleanups)
        self.case=case
        case.archive()
        for row in case.rows:
            row.update(category=audit.CATEGORIES[int(row['task'])//6],retries=0)
        self.out=case.root/'private'

    def prepare(self):
        with self.case.csv.open('w',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=self.case.rows[0])
            writer.writeheader()
            writer.writerows(self.case.rows)
        return audit.prepare(self.case.csv,self.case.root,self.out)

    def test_blind_coverage_and_no_overwrite(self):
        self.case.rows[0].update(accepted=0,score=0,tests='fail')
        self.case.rows[3]['retries']=1
        self.prepare()
        rows=json.loads((self.out/'key.json').read_text())['items']
        self.assertEqual(len(rows),12)
        self.assertTrue({'run-0.json','run-3.json'}<={r['file'] for r in rows})
        packet=(self.out/'review.json').read_text()
        for word in ('hybrid','opus','run-','private text','score','cost'):
            self.assertNotIn(word,packet)
        with self.assertRaises(FileExistsError):
            self.prepare()

    def test_category_mismatch(self):
        self.case.rows[0]['category']=audit.CATEGORIES[1]
        with self.assertRaises(ValueError):
            self.prepare()

    def test_review_and_drift(self):
        self.prepare()
        form=json.loads((self.out/'review.json').read_text())
        self.assertEqual(self.check(form),'pending')
        form['reviewer']='independent-test'
        for item in form['items']:
            item.update(decision='agree',evidence='Replayed '+item['id'])
        self.assertEqual(self.check(form),'review recorded')
        form['items'][0]['decision']='dispute'
        self.assertEqual(self.check(form),'disputed')
        (self.case.root/'run-179.json').write_text('{}')
        with self.assertRaises(ValueError):
            self.check(form)

    def check(self,form):
        return audit.verify(self.case.csv,self.case.root,self.out,form)['status']

    def test_author_and_duplicate_responses(self):
        self.prepare()
        form=json.loads((self.out/'review.json').read_text())
        form['reviewer']='1'
        with self.assertRaises(ValueError):
            self.check(form)
        form['reviewer']='external'
        form['items'][1]=form['items'][0]
        with self.assertRaises(ValueError):
            self.check(form)
