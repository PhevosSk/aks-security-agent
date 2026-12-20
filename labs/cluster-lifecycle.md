# Operation Sentinel — Cluster lifecycle runbook

Suspend and resume the existing kind cluster without deleting it. Run on the MacBook with Docker running. Confirm the Docker context is your local runtime.

## Synchronize the lab repository
From the cloned repository, before resuming a session:
```bash
git status
git branch --show-current
git pull --ff-only origin docs/operation-sentinel
```
Proceed with the pull only when on docs/operation-sentinel with a clean working tree. If the branch differs, local changes exist, or fast-forward fails, stop and inspect; do not reset or overwrite work.

## Inspect nodes
```bash
docker context show
docker ps -a --filter "label=io.x-k8s.kind.cluster=sentinel"
```

## Stop cluster
```bash
docker stop $(docker ps -q --filter "label=io.x-k8s.kind.cluster=sentinel")
```
Run only if the inspection shows running sentinel nodes; an empty selection produces a Docker argument error.

## Start cluster
```bash
docker start $(docker ps -a -q --filter "label=io.x-k8s.kind.cluster=sentinel")
```
Run only if sentinel node containers exist. If Docker Desktop was quit, start it first and wait for its engine.

## Verify recovery
```bash
kubectl --context kind-sentinel get nodes
kubectl --context kind-sentinel wait --for=condition=Ready nodes --all --timeout=180s
cilium status --context kind-sentinel --wait
kubectl --context kind-sentinel get pods -A
```
Inspect pod readiness, restarts and pending workloads before continuing labs. Cilium status requires the CLI and an installed Cilium deployment. If a check fails, diagnose before proceeding.

## Release additional resources
```bash
ollama ps
ollama stop qwen3:4b
```
Use the actual loaded model tag shown by ollama ps. Unloading the model releases its inference allocation; it does not stop the Ollama server. Optionally quit Docker Desktop after stopping the nodes to release VM resources (affects other Docker workloads too).

Stopping node containers preserves their writable filesystems and persisted cluster state, not in-memory application state. Do not use kind delete cluster for suspension. Recovery checks are required; this runbook is not a guarantee of application recovery.

[Return to campaign index](README.md)
