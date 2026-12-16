#!/usr/bin/env bash
set -euo pipefail
docker build -f Dockerfile.offline -t offline-model:dev .
kind load docker-image offline-model:dev --name agent-lab
kubectl apply --dry-run=server -f k8s/offline-model.yaml
kubectl apply -f k8s/offline-model.yaml
kubectl -n kagent rollout status deploy/offline-model --timeout=120s
# Create separate agent names and templates to avoid reusing stale revisions.
sed -e 's/aks-audit/offline-audit/g' -e 's/aks-verifier/offline-verifier/g' \
    -e 's/default-model-config/offline-model/g' k8s/agents.yaml | kubectl apply -f -
kubectl -n kagent wait agent/offline-audit agent/offline-verifier --for=condition=Ready --timeout=300s
mkdir -p offline-results
for agent in offline-audit offline-verifier; do
  session=$(kagent agent session create --agent "$agent" -o json | jq -er '.session.id')
  timeout 180s kagent agent invoke --session "$session" --task 'Call get_findings and return JSON with finding_ids from the evidence.' >"offline-results/$agent.txt"
  python scripts/extract-report.py "offline-results/$agent.txt" "offline-results/$agent.json"
  python evaluate.py evidence.json "offline-results/$agent.json" | tee "offline-results/$agent-score.json"
done
kubectl -n kagent logs deploy/offline-model >offline-results/provider.log
test "$(grep -c 'offline_fixture: requested get_findings' offline-results/provider.log)" -eq 2
test "$(grep -c 'offline_fixture: returned IDs from tool output' offline-results/provider.log)" -eq 2
echo 'Offline two-session protocol loop passed (scripted model, not LLM accuracy).'
