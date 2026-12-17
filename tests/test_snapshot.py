import copy
import unittest
from audit import assess
from snapshot import validate, unique_object

class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.data=assess({"scope":{"namespace":"security-lab","cluster":"local-lab"},
            "workloads":[{"pod":"fixture","container":"app","privileged":True}]})
    def test_roundtrip(self):
        self.assertEqual(validate(self.data,"security-lab","local-lab"),self.data)
    def test_reject_forged_findings(self):
        self.data["findings"]=[]
        with self.assertRaises(ValueError):
            validate(self.data,"security-lab","local-lab")
    def test_reject_raw_fields(self):
        self.data["workloads"][0]["env"]={"secret":"sentinel"}
        with self.assertRaises(ValueError):
            validate(self.data,"security-lab","local-lab")
    def test_reject_duplicate_workload(self):
        self.data["workloads"].append(copy.deepcopy(self.data["workloads"][0]))
        with self.assertRaises(ValueError):
            validate(self.data,"security-lab","local-lab")
    def test_reject_scope_mismatch(self):
        with self.assertRaises(ValueError):
            validate(self.data,"other","local-lab")
    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            unique_object([("scope",{}),("scope",{})])
