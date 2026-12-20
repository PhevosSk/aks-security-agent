# Lab 07 — Mission control

[Campaign index](README.md)

## Mission briefing
Make every assessment observable without leaking sensitive data.

## Architecture (target for this lab)
```mermaid
flowchart LR
 H[Harness] --> G[Agentgateway]
 H --> M[MCP]
 H -. spans .-> O[OTel collector]
 G -. metrics .-> O
 M -. spans .-> O
 O --> P[Phoenix or local trace store]
```

## Hands-on
Use the course's pinned gateway and observability manifests as references. Configure only a mock model route; disable provider discovery and all LLM judges. Bind dashboards to localhost. Instrument Go inventory with a request ID, duration, result count and policy decision; never log raw prompts or secret values. Add OpenTelemetry spans after selecting a compatible SDK.
```bash
go test ./...
kubectl --context kind-sentinel get pods -A
```
Run a synthetic assessment and correlate its tool and model spans. Record mock token counts as synthetic, not actual spend.

## Checkpoint
- [ ] One trace connects task, tool and model request; errors are visible; no sensitive payloads are exported.

## Incident / independent challenge
Inject a tool timeout and identify the failed span. Explain why token telemetry is not a hard monetary budget.

## Flight log
Record versions, commands, observed results, failures and what you learned. Do not advance until the checkpoint is verified. This lab has not yet been executed on your workstation.

[Next lab](lab-08.md)
