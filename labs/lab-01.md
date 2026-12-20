# Lab 01 — Establish the outpost

[Campaign index](README.md)

## Mission briefing
Build a local research outpost with an enforceable network perimeter.

## Architecture (target for this lab)
```mermaid
flowchart LR
 subgraph kind[Disposable kind]
 A[Allowed client] --> B[Demo service]
 X[Untrusted client] -. blocked .-> B
 C[Cilium] --> B
 C --> H[Hubble]
 end
```

## Hands-on
Check the [Cilium kind guide](https://docs.cilium.io/en/stable/installation/kind/) for compatible versions. Record the selected kind node image and Cilium chart version before installing.
```bash
cat > /tmp/sentinel-kind.yaml <<'EOF'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
networking:
  disableDefaultCNI: true
nodes:
- role: control-plane
- role: worker
EOF
kind create cluster --name sentinel --config /tmp/sentinel-kind.yaml
kubectl config current-context
```
Stop unless context is kind-sentinel. Install Cilium using the version-pinned command from the guide; enable Hubble using the matching CLI instructions.
```bash
cilium status --wait
kubectl --context kind-sentinel get nodes
cilium connectivity test
```
The connectivity test creates temporary workloads. Run only on the lab cluster.

## Checkpoint
- [ ] Nodes Ready; Cilium healthy; connectivity test passes. Capture actual test output.

## Incident / independent challenge
Create a namespace with a default-deny ingress policy and prove an allowed and denied connection using synthetic pods. Do not infer enforcement from YAML alone.

## Flight log
Record versions, commands, observed results, failures and what you learned. Do not advance until the checkpoint is verified. This lab has not yet been executed on your workstation.

[Next lab](lab-02.md)
