#!/usr/bin/env bash
set -euo pipefail
mode="${1:?offline or paid}"
case "$mode" in offline|paid) ;; *) exit 2 ;; esac
umask 077
dir=$(mktemp -d)
pid=""
cleanup() {
  if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi
  mkdir -p runner-results
  if [[ -f "$dir/gateway.log" ]]; then
    # Export strictly allowlisted counters and static error codes, never raw request/response data.
    python - "$dir/gateway.log" "runner-results/$mode-usage.json" <<'PY'
import json,sys
from pathlib import Path
out=[]
for line in Path(sys.argv[1]).read_text().splitlines():
    try: row=json.loads(line)
    except ValueError: continue
    if isinstance(row,dict):
        out.append({k:v for k,v in row.items() if k in {"reserved_request","request","input_tokens","output_tokens","returned_tools","tool_result_count","rejected","startup_error","errno","gateway_ready"}})
Path(sys.argv[2]).write_text(json.dumps(out,indent=2))
PY
  fi
  kubectl -n kagent delete secret runner-model-token --ignore-not-found >/dev/null 2>&1 || true
  rm -rf "$dir"
}
trap cleanup EXIT
bridge=$(docker network inspect kind | python -c 'import json,sys,ipaddress; config=json.load(sys.stdin)[0]["IPAM"]["Config"]; print(next(str(a) for c in config if c.get("Gateway") for a in [ipaddress.ip_address(c["Gateway"])] if a.version==4 and a.is_private and not a.is_loopback))')
test -n "$bridge"
python -c 'import secrets; print(secrets.token_hex(32), end="")' >"$dir/token"
# GitHub masking is additional defense; never print the real provider key.
echo "::add-mask::$(cat "$dir/token")"
PYTHONPATH="$PWD" python scripts/runner-gateway.py --bind "$bridge" --mode "$mode" --token-file "$dir/token" --ready-file "$dir/ready" >"$dir/gateway.log" 2>&1 &
pid=$!
unset OPENAI_API_KEY
for i in {1..20}; do
  if ! kill -0 "$pid" 2>/dev/null; then
    echo "Gateway exited before readiness; inspect sanitized usage artifact"
    exit 1
  fi
  if [[ -s "$dir/ready" ]]; then break; fi
  sleep 1
done
test -s "$dir/ready" || { echo "Gateway readiness timeout"; exit 1; }
port=$(cat "$dir/ready")
[[ "$port" =~ ^[0-9]+$ ]] && (( port > 0 && port <= 65535 ))
(echo >/dev/tcp/"$bridge"/"$port") 2>/dev/null
echo "Gateway listening on allocated private bridge port"
kubectl -n kagent create secret generic runner-model-token --from-file=token="$dir/token"
sed -e "s/RUNNER_BRIDGE_IP/$bridge/g" -e "s/RUNNER_BRIDGE_PORT/$port/g" k8s/runner-model.yaml | kubectl apply -f -
sed -e "s/aks-audit/$mode-runner-audit/g" -e "s/aks-verifier/$mode-runner-verifier/g" \
    -e 's/default-model-config/runner-model/g' k8s/agents.yaml | kubectl apply -f -
kubectl -n kagent wait "agent/$mode-runner-audit" "agent/$mode-runner-verifier" --for=condition=Ready --timeout=300s
mkdir -p runner-results
for agent in "$mode-runner-audit" "$mode-runner-verifier"; do
  session=$(kagent agent session create --agent "$agent" -o json | jq -er '.session.id')
  timeout 180s kagent agent invoke --session "$session" --task 'Call get_findings. Return only a JSON object with finding_ids containing every observed finding ID. No prose or remediation for this protocol benchmark.' >"$dir/$agent.txt" 2>&1
  python scripts/extract-report.py "$dir/$agent.txt" "runner-results/$agent.json"
  python evaluate.py evidence.json "runner-results/$agent.json" | tee "runner-results/$agent-score.json"
done
python - "$dir/gateway.log" <<'PY'
import json,sys
from pathlib import Path
rows=[]
for line in Path(sys.argv[1]).read_text().splitlines():
    try: rows.append(json.loads(line))
    except ValueError: pass
assert 2 <= sum("reserved_request" in x for x in rows) <= 8
assert sum("get_findings" in x.get("returned_tools",[]) for x in rows) >= 2
assert sum(x.get("tool_result_count",0)>0 for x in rows) >= 2
print("Bounded runner gateway and evidence tool loop verified")
PY
