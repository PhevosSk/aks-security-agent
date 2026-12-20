# Lab 09 — Final challenge

[Campaign index](README.md)

## Mission briefing
The outpost has an intentionally misconfigured workload. Deliver an evidence-backed assessment.

## Architecture (target for this lab)
```mermaid
flowchart TD
 R[Synthetic manifests] --> A[Read-only agent]
 A --> M[Approved MCP tools]
 M --> E[Evidence bundle]
 E --> V[Independent verifier]
 V --> H[Human review]
 H -. proposed changes only .-> P[Remediation plan]
```

## Hands-on
Create synthetic manifests containing missing resource limits, missing probes and an explicitly privileged container configuration. Do not deploy the privileged fixture. Define expected findings before running the assessment. Integrate an established offline scanner such as Kyverno CLI or KubeLinter using a pinned version; record its rule configuration. Run the agent against the fixture, then independently compare findings against the expected set. Produce a sanitized report with evidence, false positives, false negatives, latency and blocked tool attempts.
```bash
go test ./...
kubectl --context kind-sentinel get pods -A
```
After saving sanitized results, verify the cluster name and clean up with kind delete cluster --name sentinel when finished.

## Checkpoint
- [ ] Report TP, FP, FN and precision/recall where denominators are nonzero; distinguish scanner results, scripted agent behavior and untested real-model accuracy. No infrastructure changes by the agent.

## Incident / independent challenge
Rebuild the lab from your notes and explain every trust boundary. Propose a remediation but do not apply it.

## Flight log
Record versions, commands, observed results, failures and what you learned. Do not advance until the checkpoint is verified. This lab has not yet been executed on your workstation.

[Return to campaign index](README.md)
