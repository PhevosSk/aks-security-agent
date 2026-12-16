"""Disposable runner-host gateway. No provider credential enters the cluster."""
import argparse
import ipaddress
import os
from http.server import ThreadingHTTPServer
from gateway import Budget, make_handler, provider
from offline_provider import response

p = argparse.ArgumentParser()
p.add_argument("--bind", required=True)
p.add_argument("--mode", choices=["offline","paid"], required=True)
p.add_argument("--token-file", required=True)
a = p.parse_args()
address = ipaddress.ip_address(a.bind)
if address.version != 4 or not address.is_private or address.is_loopback or address.is_unspecified:
    raise SystemExit("Require the private kind bridge IPv4 address")
with open(a.token_file) as f:
    token = f.read().strip()
if len(token) < 32:
    raise SystemExit("Gateway token is too short")
if a.mode == "offline":
    upstream = response
else:
    upstream = provider(os.environ.pop("OPENAI_API_KEY"))
server = ThreadingHTTPServer((str(address),8080),make_handler(token,Budget(8),upstream))
server.serve_forever()
