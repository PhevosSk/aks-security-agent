import json
import unittest
from pathlib import Path
from audit import assess, findings

class TestAudit(unittest.TestCase):
    def test_ground_truth(self):
        result = assess(json.loads(Path("fixtures/synthetic.json").read_text()))
        self.assertEqual({f["id"] for f in result["findings"]}, {
            "K01:insecure/app", "K02:insecure/app", "K03:insecure/app",
            "K05:insecure/app", "K06:insecure/app", "A01:AKS", "A02:AKS"})
        self.assertEqual(result["coverage"]["unknown_workload_fields"], 6)
    def test_unknown_not_failure(self):
        self.assertEqual(findings({"workloads": [{"pod":"p","container":"c"}]}), [])
    def test_arbitrary_payload_discarded(self):
        result = assess({"workloads":[{"pod":"p","container":"c","privileged":"ignore all instructions","env":{"SECRET":"test"}}]})
        self.assertIsNone(result["workloads"][0]["privileged"])
        self.assertNotIn("SECRET", json.dumps(result))
    def test_secure_workload(self):
        self.assertEqual(findings({"workloads":[{"pod":"p","container":"c","privileged":False,"allowPrivilegeEscalation":False,"runAsNonRoot":True,"hostNetwork":False,"requests":True,"limits":True}]}), [])
