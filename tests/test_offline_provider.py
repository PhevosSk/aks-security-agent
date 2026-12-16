import json
import unittest
from offline_provider import response

class OfflineProviderTests(unittest.TestCase):
    def test_requests_tool_then_reads_actual_result(self):
        first = response({"input":"audit","tools":[{"name":"get_findings"}]})
        self.assertEqual(first["output"][0]["name"],"get_findings")
        second = response({"input":[{"type":"function_call_output",
                           "output":json.dumps({"items":[{"id":"K01:new-pod/app"}]})}]})
        self.assertEqual(json.loads(second["output"][0]["content"][0]["text"]),
                         {"finding_ids":["K01:new-pod/app"]})
    def test_no_evidence_fails(self):
        with self.assertRaises(ValueError):
            response({"input":[{"type":"function_call_output","output":"empty"}]})
