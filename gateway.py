"""Single-process, bounded Responses API gateway. Lab only; not a production proxy."""
import hmac
import json
import os
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = "gpt-6.1-terra"
MAX_BODY = 24 * 1024
MAX_REPLY = 256 * 1024
MAX_REQUESTS = 8
MAX_OUTPUT = 512
TOOLS = {"get_scope", "get_findings", "get_azure_configuration"}
# Known native harness tools are removed, never forwarded to the provider.
SUPPRESSED = {"read_file", "write_file", "edit_file", "list_files", "grep_file", "bash", "ask_user"}
ALLOWED = {"model", "input", "instructions", "tools", "tool_choice",
           "parallel_tool_calls", "max_output_tokens", "stream", "store"}
INPUT_TYPES = {"message", "input_text", "output_text", "function_call",
               "function_call_output"}

class Reject(Exception):
    def __init__(self, status, code):
        self.status, self.code = status, code

def validate(body):
    if not isinstance(body, dict) or set(body) - ALLOWED:
        raise Reject(400, "unsupported_fields")
    if body.get("model") != MODEL:
        raise Reject(403, "model_denied")
    if body.get("stream", False) is not False:
        raise Reject(400, "stream_unsupported")
    if body.get("store", False) is not False:
        raise Reject(400, "storage_denied")
    if not isinstance(body.get("input"), (str, list)):
        raise Reject(400, "invalid_input")
    if "instructions" in body and not isinstance(body["instructions"], str):
        raise Reject(400, "invalid_instructions")
    def check(value, depth=0):
        if depth > 12:
            raise Reject(400, "input_depth")
        if isinstance(value, dict):
            if "type" in value and value["type"] not in INPUT_TYPES:
                raise Reject(400, "input_type_denied")
            if "name" in value and value.get("type") == "function_call" and value["name"] not in TOOLS:
                raise Reject(403, "tool_denied")
            for child in value.values():
                check(child, depth + 1)
        elif isinstance(value, list):
            for child in value:
                check(child, depth + 1)
    check(body["input"])
    tools = body.get("tools", [])
    if not isinstance(tools, list) or len(tools) > 32:
        raise Reject(400, "invalid_tools")
    names = set()
    forwarded = []
    for tool in tools:
        if not isinstance(tool, dict) or tool.get("type") != "function":
            raise Reject(403, "tool_denied")
        if tool.get("name") in SUPPRESSED:
            continue
        if tool.get("name") not in TOOLS:
            raise Reject(403, "tool_denied")
        if set(tool) - {"type","name","description","parameters","strict"}:
            raise Reject(400, "unsupported_tool_fields")
        if tool["name"] in names:
            raise Reject(400, "duplicate_tool")
        names.add(tool["name"])
        forwarded.append(tool)
    choice = body.get("tool_choice", "auto")
    if not isinstance(choice, str) or choice not in ("auto","none","required"):
        raise Reject(400, "unsupported_tool_choice")
    cap = body.get("max_output_tokens", MAX_OUTPUT)
    if type(cap) is not int or cap < 16:
        raise Reject(400, "invalid_token_limit")
    clean = dict(body, max_output_tokens=min(cap, MAX_OUTPUT),
                 stream=False, store=False, parallel_tool_calls=False)
    if "tools" in body:
        clean["tools"] = forwarded
    if choice == "required" and not forwarded:
        raise Reject(400, "no_allowed_tools")
    if len(json.dumps(clean, ensure_ascii=False).encode()) > MAX_BODY:
        raise Reject(413, "input_too_large")
    return clean

class Budget:
    def __init__(self, maximum=MAX_REQUESTS):
        self.maximum = maximum
        self.used = 0
        self.lock = threading.Lock()
    def reserve(self):
        with self.lock:
            if self.used >= self.maximum:
                raise Reject(429, "request_budget_exhausted")
            self.used += 1
            return self.used

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def provider(key):
    opener = urllib.request.build_opener(NoRedirect())
    def send(body):
        request = urllib.request.Request("https://api.openai.com/v1/responses",
            data=json.dumps(body).encode(), method="POST",
            headers={"Authorization": "Bearer " + key, "Content-Type":"application/json"})
        with opener.open(request, timeout=60) as response:
            data = response.read(MAX_REPLY + 1)
        if len(data) > MAX_REPLY:
            raise Reject(502, "upstream_response_too_large")
        return json.loads(data)
    return send

def check_response(response, allowed):
    if not isinstance(response, dict):
        raise Reject(502, "invalid_upstream")
    output = response.get("output", [])
    if not isinstance(output, list):
        raise Reject(502, "invalid_upstream")
    for item in output:
        if not isinstance(item, dict):
            raise Reject(502, "invalid_upstream")
        if item.get("type") == "function_call":
            name = item.get("name")
            if name not in allowed:
                raise Reject(502, "upstream_tool_denied")
            try:
                args = json.loads(item.get("arguments", "{}"))
            except (TypeError, ValueError):
                raise Reject(502, "upstream_tool_arguments_denied")
            if not isinstance(args, dict):
                raise Reject(502, "upstream_tool_arguments_denied")
            if name == "get_findings":
                offset = args.get("offset", 0)
                if set(args) - {"offset"} or type(offset) is not int or not 0 <= offset <= 1000:
                    raise Reject(502, "upstream_tool_arguments_denied")
            elif args:
                raise Reject(502, "upstream_tool_arguments_denied")
        if item.get("type") not in {"function_call", "message", "reasoning"}:
            raise Reject(502, "upstream_output_denied")
    return response

def make_handler(token, budget, upstream, *, synthetic_diagnostics=False):
    if not token:
        raise ValueError("gateway token required")
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass
        def respond(self, status, value):
            data = json.dumps(value).encode()
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            if self.path == "/healthz":
                self.respond(200, {"status":"ready"})
            else:
                self.respond(404, {"error":{"code":"route_denied"}})
        def do_POST(self):
            self.connection.settimeout(10)
            try:
                if self.path != "/v1/responses":
                    raise Reject(404, "route_denied")
                auth = self.headers.get("Authorization", "")
                if not hmac.compare_digest(auth.encode(), ("Bearer " + token).encode()):
                    raise Reject(401, "unauthorized")
                if self.headers.get("Transfer-Encoding"):
                    raise Reject(400, "transfer_encoding_denied")
                try:
                    n = int(self.headers.get("Content-Length", "0"))
                except ValueError:
                    raise Reject(400, "invalid_length")
                if not 0 < n <= MAX_BODY:
                    raise Reject(413, "input_too_large")
                raw = json.loads(self.rfile.read(n))
                if synthetic_diagnostics and isinstance(raw, dict):
                    tools = raw.get("tools")
                    print(json.dumps({"synthetic_tool_catalog": [str(t.get("name"))[:100] for t in tools if isinstance(t, dict)] if isinstance(tools, list) else type(tools).__name__, "fields": sorted(raw)}), flush=True)
                body = validate(raw)
                call = budget.reserve()  # failed upstream attempts still consume quota
                print(json.dumps({"reserved_request": call}), flush=True)
                response = check_response(upstream(body), {t["name"] for t in body.get("tools", [])})
                usage = response.get("usage") or {}
                print(json.dumps({"request": call, "input_tokens": usage.get("input_tokens"),
                                  "output_tokens": usage.get("output_tokens"),
                                  "returned_tools": [x["name"] for x in response.get("output", []) if x.get("type") == "function_call"],
                                  "tool_result_count": sum(isinstance(x, dict) and x.get("type") == "function_call_output" for x in body["input"]) if isinstance(body["input"], list) else 0}), flush=True)
                self.respond(200, response)
            except Reject as e:
                print(json.dumps({"rejected": e.code}), flush=True)
                self.respond(e.status, {"error":{"code":e.code}})
            except (ValueError, TypeError, RecursionError):
                self.respond(400, {"error":{"code":"invalid_request"}})
            except (urllib.error.URLError, TimeoutError, OSError):
                self.respond(502, {"error":{"code":"upstream_failure"}})
    return Handler

if __name__ == "__main__":
    token = os.environ["GATEWAY_TOKEN"]
    key = os.environ["OPENAI_API_KEY"]
    if not key:
        raise SystemExit("provider credential required")
    # Bind local by default. Remote use requires transport/auth and network isolation.
    server = ThreadingHTTPServer(("127.0.0.1", 8080),
                                 make_handler(token, Budget(), provider(key)))
    server.serve_forever()
