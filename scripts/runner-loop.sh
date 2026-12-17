#!/usr/bin/env bash
set -euo pipefail
mode="${1:?offline or paid}"
case "$mode" in
  offline) ;;
  paid) echo "Paid inference disabled: cumulative budget not verified" >&2; exit 2 ;;
  *) exit 2 ;;
esac
unset OPENAI_API_KEY
umask 077
dir=$(mktemp -d)
pid=""
model="$mode-runner-model"
cleanup() {
  rc=$?
  trap - EXIT
  set +e
  mkdir -p runner-results
  if [[ "$rc" != 0 ]]; then
    # Full condition messages only in the credential-free synthetic run.
    for resource in modelconfig agenttemplate agent; do
      kubectl -n kagent get "$resource" -o json | jq --arg mode "$mode" '[.items[] | select(.metadata.name | startswith($mode+"-runner-")) | {name:.metadata.name,conditions:[.status.conditions[]? | {type,status,reason} + (if $mode=="offline" then {message} else {} end)]}]' >"runner-results/$mode-$resource-conditions.json" 2>/dev/null || true
    done
    if [[ "$mode" == offline ]]; then
      kubectl -n kagent get events --sort-by=.metadata.creationTimestamp >runner-results/offline-events.txt 2>&1 || true
      kubectl -n kagent get pods -o wide >runner-results/offline-pods.txt 2>&1 || true
      for d in $(kubectl -n kagent get deploy -o name | grep -E "controller|gateway"); do
        kubectl -n kagent logs "$d" --all-containers=true --tail=100 >"runner-results/offline-$(basename "$d").log" 2>&1 || true
      done
    fi
  fi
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
  kubectl -n kagent delete secret "$model-token" --ignore-not-found >/dev/null 2>&1 || true
  kubectl -n kagent delete pod "$model-probe" --ignore-not-found --wait=false >/dev/null 2>&1 || true
  kubectl -n kagent delete service "$model" --ignore-not-found >/dev/null 2>&1 || true
  kubectl -n kagent delete endpointslice "$model" --ignore-not-found >/dev/null 2>&1 || true
  rm -rf "$dir"
  exit "$rc"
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
# Stable cluster Service DNS, with an explicit external EndpointSlice.
sed -e "s/RUNNER_MODEL_NAME/$model/g" -e "s/RUNNER_BRIDGE_IP/$bridge/g" -e "s/RUNNER_BRIDGE_PORT/$port/g" k8s/runner-service.yaml | kubectl apply -f -
# Use a dedicated short-lived probe, not the deny-egress evidence service.
# This is connectivity validation, not a proof of sandbox egress policy.
kubectl -n kagent run "$model-probe" --image=aks-evidence:dev --image-pull-policy=Never --restart=Never --overrides='{"spec":{"automountServiceAccountToken":false,"securityContext":{"runAsNonRoot":true,"runAsUser":65532,"seccompProfile":{"type":"RuntimeDefault"}},"containers":[{"name":"probe","image":"aks-evidence:dev","imagePullPolicy":"Never","command":["python","-c","import time; time.sleep(120)"],"securityContext":{"allowPrivilegeEscalation":false,"readOnlyRootFilesystem":true,"capabilities":{"drop":["ALL"]}}}]}}'
kubectl -n kagent wait "pod/$model-probe" --for=condition=Ready --timeout=60s
for attempt in {1..15}; do
  if kubectl -n kagent exec "$model-probe" -- python -c "import urllib.request,json; assert json.load(urllib.request.urlopen('http://$model.kagent.svc.cluster.local:8080/healthz',timeout=3)) == {'status':'ready'}"; then
    echo "Gateway Service reachable from Kubernetes"
    break
  fi
  if [[ "$attempt" == 15 ]]; then echo "Gateway Service not reachable from Kubernetes"; exit 1; fi
  sleep 2
done
kubectl -n kagent delete pod "$model-probe" --wait=false
kubectl -n kagent create secret generic "$model-token" --from-file=token="$dir/token"
sed "s/RUNNER_MODEL_NAME/$model/g" k8s/runner-model.yaml | kubectl apply -f -
kubectl -n kagent wait "modelconfig/$model" --for=condition=Accepted --timeout=90s
kubectl -n kagent wait "modelconfig/$model" --for=condition=ResolvedRefs --timeout=90s
sed -e "s/aks-audit/$mode-runner-audit/g" -e "s/aks-verifier/$mode-runner-verifier/g" \
    -e "s/default-model-config/$model/g" k8s/agents.yaml | kubectl apply -f -
kubectl -n kagent wait "agent/$mode-runner-audit" "agent/$mode-runner-verifier" --for=condition=Ready --timeout=300s
mkdir -p runner-results
for agent in "$mode-runner-audit" "$mode-runner-verifier"; do
  session=$(kagent agent session create --agent "$agent" -o json | jq -er '.session.id')
  if ! timeout 180s kagent agent invoke --session "$session" --task 'Call get_findings. Return only a JSON object with finding_ids containing every observed finding ID. No prose or remediation for this protocol benchmark.' >"$dir/$agent.txt" 2>&1; then
    if [[ "$mode" == offline ]]; then cp "$dir/$agent.txt" "runner-results/$agent-error.txt"; fi
    echo "Agent invocation failed: $agent"
    exit 1
  fi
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
