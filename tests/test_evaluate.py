import unittest
from evaluate import score

class EvaluationTests(unittest.TestCase):
    def test_perfect(self):
        self.assertEqual(score(["a","b"],["a","b"])["precision"],1)
        self.assertEqual(score(["a","b"],["a","b"])["recall"],1)
    def test_hallucination_and_omission(self):
        r=score(["a","b"],["a","c","c"])
        self.assertEqual((r["precision"],r["recall"],r["duplicate_ids"]),(.5,.5,1))
        self.assertEqual(r["unsupported_ids"],["c"])
        self.assertEqual(r["missing_ids"],["b"])
    def test_invalid_contract(self):
        with self.assertRaises(ValueError):
            score(["a"],"a")
