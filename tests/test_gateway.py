import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
import threading
import unittest
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor
from gateway import Budget, Reject, validate, make_handler, MODEL, MAX_OUTPUT, MAX_BODY

class GatewayTests(unittest.TestCase):
    def test_paid_provider_is_disabled_before_network(self):
        from gateway import provider
        with patch("urllib.request.build_opener") as opener:
            with self.assertRaises(Reject) as err:
                provider("synthetic-not-a-credential")
            self.assertEqual(err.exception.code, "paid_inference_disabled")
            opener.assert_not_called()

    def test_direct_gateway_cli_fails_closed_even_with_credentials(self):
        root = Path(__file__).resolve().parents[1]
        run = subprocess.run(
            [sys.executable, str(root / "gateway.py")],
            env=dict(os.environ, OPENAI_API_KEY="synthetic", GATEWAY_TOKEN="synthetic"),
            capture_output=True, text=True, timeout=5,
        )
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("Paid inference disabled", run.stderr)

    def base(self):
        return {"model": MODEL, "input": "synthetic assessment"}
    def test_limit_and_storage(self):
        data = validate(dict(self.base(), max_output_tokens=9999))
        self.assertEqual(data["max_output_tokens"], MAX_OUTPUT)
        self.assertFalse(data["store"])
        self.assertFalse(data["parallel_tool_calls"])
    def test_reject_bypasses(self):
        for extra in [{"model":"other"}, {"previous_response_id":"resp_1"},
                      {"stream":True}, {"store":True},
                      {"tools":[{"type":"web_search"}]},
                      {"tools":[{"type":"function","name":"kubectl"}]},
                      {"input":[{"type":"input_image","image_url":"https://example.com"}]},
                      {"max_output_tokens":True}, {"input":"x"*(MAX_BODY+1)}]:
            with self.subTest(extra=list(extra)), self.assertRaises(Reject):
                validate(dict(self.base(), **extra))
    def test_native_tool_filter(self):
        result = validate(dict(self.base(), tools=[{"type":"function","name":n} for n in ("get_findings","read_file","write_file","edit_file","bash")]))
        self.assertEqual([x["name"] for x in result["tools"]], ["get_findings"])
        with self.assertRaises(Reject):
            validate(dict(self.base(), tools=[{"type":"function","name":"read_file"}], tool_choice="required"))
    def test_provider_tool_rejected(self):
        from gateway import check_response
        with self.assertRaises(Reject):
            check_response({"output":[{"type":"function_call","name":"read_file"}]}, {"get_findings"})
    def test_upstream_tool_arguments(self):
        from gateway import check_response
        for arguments in ('{"offset":-1}', '{"offset":true}', '{"offset":1001}', '{"other":1}', '[]'):
            with self.assertRaises(Reject):
                check_response({"output":[{"type":"function_call","name":"get_findings","arguments":arguments}]}, {"get_findings"})
        good = {"output":[{"type":"function_call","name":"get_findings","arguments":'{"offset":0}'}]}
        self.assertEqual(check_response(good, {"get_findings"}), good)
    def test_concurrent_budget(self):
        budget = Budget(4)
        def reserve(_):
            try:
                budget.reserve()
                return True
            except Reject:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(reserve, range(40))), 4)
    def test_http_contract(self):
        seen = []
        def mock(body):
            seen.append(body)
            return {"id":"resp_fake","status":"completed",
                    "usage":{"input_tokens":10,"output_tokens":2}}
        server = ThreadingHTTPServer(("127.0.0.1",0),make_handler("test-token",Budget(1),mock))
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        def request(token="test-token", path="/v1/responses", body=None):
            req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}"+path,
                data=json.dumps(body or self.base()).encode(),
                headers={"Authorization":"Bearer "+token})
            try:
                with urllib.request.urlopen(req,timeout=5) as res:
                    return res.status
            except urllib.error.HTTPError as e:
                return e.code
        try:
            self.assertEqual(request(token="bad"),401)
            self.assertEqual(request(path="/v1/files"),404)
            self.assertEqual(request(body=dict(self.base(),model="other")),403)
            self.assertEqual(len(seen),0)
            self.assertEqual(request(),200)
            self.assertEqual(request(),429)
            self.assertEqual(len(seen),1)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
    def test_health_does_not_consume_quota(self):
        budget = Budget(1)
        server = ThreadingHTTPServer(("127.0.0.1",0),make_handler("test-token",budget,lambda _: self.fail("unexpected provider call")))
        thread = threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/healthz",timeout=5) as res:
                self.assertEqual(json.load(res),{"status":"ready"})
            self.assertEqual(budget.used,0)
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
    def test_failed_calls_count(self):
        budget = Budget(1)
        budget.reserve()
        with self.assertRaises(Reject):
            budget.reserve()
