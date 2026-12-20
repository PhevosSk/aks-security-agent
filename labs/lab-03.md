# Lab 03 — Containment chamber

[Campaign index](README.md)

## Mission briefing
Give the crew member a disposable execution environment.

## Architecture (target for this lab)
```mermaid
flowchart TD
 K[kagent] --> P[Substrate control plane]
 P --> W[Worker pool]
 W --> A[Actor / harness]
 A --> G[Allowed gateway]
 A -. denied .-> X[Other workloads]
```

## Hands-on
Study the [Substrate repository](https://github.com/agent-substrate/substrate) and [course installation order](https://github.com/dimetron/agent-platform-course/tree/main/course/platform). Pin mutually compatible releases; inspect bootstrap CA, storage, worker and harness prerequisites. Install only the required components, without real credentials. Do not use the full course bootstrap blindly.
```bash
kubectl --context kind-sentinel get crd | grep -Ei 'actor|worker|harness|substrate'
kubectl --context kind-sentinel get pods -A
kubectl --context kind-sentinel get networkpolicy -A
```
Inspect the discovered resources with kubectl explain. Create a test session using the supported harness and mock model. Observe actor allocation and session termination.

## Checkpoint
- [ ] Record worker/actor identity before, during and after a session. Verify actual cleanup and isolation separately; readiness alone is not evidence.

## Incident / independent challenge
Draw the trust boundary between controller, worker and actor. Demonstrate that a second synthetic workload cannot be accessed by the actor unless explicitly allowed.

## Flight log
Record versions, commands, observed results, failures and what you learned. Do not advance until the checkpoint is verified. This lab has not yet been executed on your workstation.

[Next lab](lab-04.md)
