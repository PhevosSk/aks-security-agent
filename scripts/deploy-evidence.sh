#!/usr/bin/env bash
set -euo pipefail
cluster="${1:-agent-lab}"
python audit.py fixtures/synthetic.json evidence.json
docker build -t aks-evidence:dev .
kind load docker-image aks-evidence:dev --name "$cluster"
kubectl create namespace kagent --dry-run=client -o yaml | kubectl apply -f -
kubectl -n kagent create configmap aks-evidence --from-file=evidence.json
kubectl apply -f k8s/server.yaml
kubectl -n kagent rollout status deployment/aks-evidence --timeout=120s
