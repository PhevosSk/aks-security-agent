#!/usr/bin/env bash
# Synthetic workloads only; no provider credentials and no real-model calls.
set -euo pipefail
mkdir -p offline-results/live
kubectl create namespace security-lab
kubectl apply -f k8s/collector-fixtures.yaml
docker build -f Dockerfile.collector -t evidence-collector:dev .
kind load docker-image evidence-collector:dev --name agent-lab
kubectl apply -f k8s/collector.yaml
kubectl -n security-lab wait job/evidence-collector --for=condition=Complete --timeout=150s
kubectl -n security-lab logs job/evidence-collector >offline-results/live/collected.json
python snapshot.py offline-results/live/collected.json offline-results/live/evidence.json --namespace security-lab --cluster local-lab
python - <<'PY'
import json
from pathlib import Path
data = json.loads(Path("offline-results/live/evidence.json").read_text())
assert {f["id"] for f in data["findings"]} == {"K05:fixture-missing-resources/app","K06:fixture-missing-resources/app"}, data["findings"]
assert all(v is None for v in data["azure"].values())
PY
# Stop the old snapshot server before replacing its immutable evidence.
kubectl -n kagent scale deploy/aks-evidence --replicas=0
kubectl -n kagent rollout status deploy/aks-evidence --timeout=120s
kubectl -n kagent delete configmap aks-evidence
kubectl -n kagent create configmap aks-evidence --from-file=evidence.json=offline-results/live/evidence.json --dry-run=client -o json | jq '.immutable=true' | kubectl create -f -
kubectl -n kagent scale deploy/aks-evidence --replicas=1
kubectl -n kagent rollout status deploy/aks-evidence --timeout=120s
# Preserve the static test results. Restart only the mock provider for a fresh quota.
# Require exactly one provider pod before and after the rollout.
provider_pod() {
  kubectl -n kagent get pods -l app=offline-model -o json |
    jq -er 'if (.items | length) == 1 and .items[0].metadata.deletionTimestamp == null then .items[0].metadata.name else error("expected exactly one non-terminating provider pod") end'
}
old_provider=$(provider_pod)
kubectl -n kagent logs "pod/$old_provider" >offline-results/static-provider.log
kubectl -n kagent rollout restart deploy/offline-model
kubectl -n kagent rollout status deploy/offline-model --timeout=120s
kubectl -n kagent wait --for=delete "pod/$old_provider" --timeout=120s
new_provider=$(provider_pod)
test "$new_provider" != "$old_provider"
kubectl -n kagent wait --for=condition=Ready "pod/$new_provider" --timeout=120s
for agent in offline-audit offline-verifier; do
  session=$(kagent agent session create --agent "$agent" -o json | jq -er '.session.id')
  timeout 180s kagent agent invoke --session "$session" --task 'Call get_findings and return JSON with finding_ids from the evidence.' >"offline-results/live/$agent.txt"
  python scripts/extract-report.py "offline-results/live/$agent.txt" "offline-results/live/$agent.json"
  python evaluate.py offline-results/live/evidence.json "offline-results/live/$agent.json" | tee "offline-results/live/$agent-score.json"
done
test "$(provider_pod)" = "$new_provider"
kubectl -n kagent logs "pod/$new_provider" >offline-results/live/provider.log
test "$(grep -c 'offline_fixture: requested get_findings' offline-results/live/provider.log)" -eq 2
test "$(grep -c 'offline_fixture: returned IDs from tool output' offline-results/live/provider.log)" -eq 2
echo 'Live synthetic Kubernetes snapshot reached two independent offline agent sessions.'
