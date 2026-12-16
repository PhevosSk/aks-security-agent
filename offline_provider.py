"""Deterministic Responses protocol fixture. Never contacts an external provider."""
import json
import re
import time
import uuid
from http.server import ThreadingHTTPServer
from gateway import Budget, MODEL, make_handler

def response(body):
    items = body.get("input", [])
    outputs = [x for x in items if isinstance(x, dict) and
               x.get("type") == "function_call_output"] if isinstance(items,list) else []
    uid = uuid.uuid4().hex
    if not outputs:
        names = {t["name"] for t in body.get("tools", [])}
        if "get_findings" not in names:
            raise ValueError("get_findings tool not supplied")
        result = [{"type":"function_call","id":"fc_"+uid,"call_id":"call_"+uid,
                   "name":"get_findings","arguments":'{"offset":0}',"status":"completed"}]
        print("offline_fixture: requested get_findings",flush=True)
    else:
        # Only derive IDs from returned function output, not the prompt or fixture file.
        evidence = json.dumps([o.get("output") for o in outputs])
        ids = sorted(set(re.findall(r"(?:K0[1-6]:[a-z0-9-]+/[a-z0-9-]+|A0[12]:AKS)",evidence)))
        if not ids:
            raise ValueError("no findings in actual tool output")
        text = json.dumps({"finding_ids":ids})
        result = [{"type":"message","id":"msg_"+uid,"role":"assistant","status":"completed",
                   "content":[{"type":"output_text","text":text,"annotations":[]}]}]
        print("offline_fixture: returned IDs from tool output",flush=True)
    return {"id":"resp_"+uid,"object":"response","created_at":int(time.time()),
            "status":"completed","model":MODEL,"output":result,
            "error":None,"incomplete_details":None,"instructions":None,
            "parallel_tool_calls":False,"temperature":1.0,"top_p":1.0,
            "tool_choice":"auto","tools":body.get("tools",[]),
            "usage":{"input_tokens":0,"output_tokens":0,"total_tokens":0,
                     "input_tokens_details":{"cached_tokens":0},
                     "output_tokens_details":{"reasoning_tokens":0}}}

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0",8080),
        make_handler("offline-only-token",Budget(),response,synthetic_diagnostics=True)).serve_forever()
