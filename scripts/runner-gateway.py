"""Disposable runner-host gateway. No provider credential enters the cluster."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
from http.server import ThreadingHTTPServer
from gateway import Budget, make_handler, provider
from offline_provider import response

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--bind", required=True)
    p.add_argument("--mode", choices=["offline","paid"], required=True)
    p.add_argument("--token-file", required=True)
    p.add_argument("--ready-file", required=True)
    a = p.parse_args()
    address = ipaddress.ip_address(a.bind)
    if address.version != 4 or not address.is_private or address.is_loopback or address.is_unspecified:
        raise ValueError("private bridge IPv4 required")
    token = Path(a.token_file).read_text().strip()
    if len(token) < 32:
        raise ValueError("gateway token too short")
    upstream = response if a.mode == "offline" else provider(os.environ.pop("OPENAI_API_KEY"))
    # Request a free port from the OS instead of assuming port 8080 is available.
    with ThreadingHTTPServer((str(address),0),make_handler(token,Budget(8),upstream)) as server:
        port = server.server_port
        ready = Path(a.ready_file)
        pending = ready.with_suffix(".tmp")
        pending.write_text(str(port))
        pending.replace(ready)
        print(json.dumps({"gateway_ready": True}), flush=True)
        server.serve_forever()

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Never include environment values, request contents or exception strings.
        print(json.dumps({"startup_error":type(exc).__name__,"errno":getattr(exc,"errno",None)}),flush=True)
        raise SystemExit(1)
