# Lab 08 — Harness portability

[Campaign index](README.md)

## Mission briefing
Replace the pilot without replacing the instrument.

## Architecture (target for this lab)
```mermaid
flowchart TD
 T[Same fixture and task] --> A[Harness A]
 T --> B[Harness B]
 A --> M[Same MCP policy]
 B --> M
 M --> E[Evidence comparison]
```

## Hands-on
Inspect the course workflow and pi-go harness examples. Choose two compatible harnesses that can run with the mock model and no new credentials. Keep the fixture, tool schema, policy and expected findings identical. Run each once and record tool requests, responses, duration and policy decisions. If a harness requires a paid provider, mark it blocked rather than switching on credentials.
```bash
kubectl --context kind-sentinel api-resources | grep -Ei 'harness|agent|session'
```
Use the discovered schema to change only the harness selection.

## Checkpoint
- [ ] Both harnesses produce comparable deterministic evidence, or an explicit compatibility blocker is recorded.

## Incident / independent challenge
Explain which differences belong to orchestration, runtime isolation and model behavior. Do not label scripted results as LLM accuracy.

## Flight log
Record versions, commands, observed results, failures and what you learned. Do not advance until the checkpoint is verified. This lab has not yet been executed on your workstation.

[Next lab](lab-09.md)
