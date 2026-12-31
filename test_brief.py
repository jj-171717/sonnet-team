import unittest
from brief import compact


class BriefTests(unittest.TestCase):
    def test_priority_and_duplicates(self):
        data = dict(goal='Fix shop',checks=['one debit'],risks=['replay'],
                    evidence=['same','same','x'*5000,'short'])
        result = compact(data,400)
        self.assertEqual(result['evidence'],['same','short'])
        self.assertEqual(result['risks'],['replay'])
        self.assertEqual(result['omitted'],[3])

    def test_never_truncate_requirements(self):
        with self.assertRaises(ValueError):
            compact(dict(goal='a'*500,checks=['pass'],risks=[],evidence=[]),400)

    def test_missing_check(self):
        with self.assertRaises(ValueError):
            compact(dict(goal='review',checks=[],risks=[],evidence=[]),400)
