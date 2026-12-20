# Lab 02 — First agent

[Campaign index](README.md)

## Mission briefing
Recruit a crew member that cannot access real model credentials.

## Architecture (target for this lab)
```mermaid
sequenceDiagram
 participant E as Engineer
 participant K as kagent
 participant M as Mock model
 E->>K: Synthetic task
 K->>M: Model request
 M-->>K: Scripted response
 K-->>E: Result
```

## Hands-on
Inspect the [kagent installation guide](https://kagent.dev/) and course platform chart pins. Select a compatible release; inspect chart values and disable default provider credentials, write-capable tools and automatic agent tests. Install only after confirming the chart does not require paid calls. Use a local scripted OpenAI-compatible endpoint, not a provider key. The exact ModelConfig schema is release-dependent.
```bash
kubectl --context kind-sentinel get crd | grep -i kagent
kubectl --context kind-sentinel api-resources | grep -i kagent
kubectl --context kind-sentinel get pods -A
```
Use kubectl explain on the discovered Agent and ModelConfig resources; create a minimal Agent with no tools and the mock endpoint.

## Checkpoint
- [ ] Agent Ready and a scripted response observed, with no external model traffic. If the chosen release cannot use the mock, stop and document the gap.

## Incident / independent challenge
Explain the distinction between Agent, ModelConfig, Session and harness. Break the mock endpoint address and diagnose the failure.

## Flight log
Record versions, commands, observed results, failures and what you learned. Do not advance until the checkpoint is verified. This lab has not yet been executed on your workstation.

[Next lab — Local intelligence](lab-02.2.md)
