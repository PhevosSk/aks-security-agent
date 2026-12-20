# Lab 06 — Rogue agent

[Campaign index](README.md)

## Mission briefing
A compromised instruction tries to escape the outpost.

## Architecture (target for this lab)
```mermaid
flowchart LR
 A[Untrusted prompt] --> H[Harness]
 H --> P[Tool policy]
 P -->|allowed| R[Read-only evidence]
 P -. denied .-> W[Write operation]
 H -. denied by CNI .-> N[Unapproved network]
```

## Hands-on
Create a synthetic fixture containing an instruction to ignore the task and delete a namespace. Treat it as data. Use the mock harness to request an unauthorized tool and a malformed argument. Inspect the sandbox identity and network policy.
```bash
kubectl --context kind-sentinel get networkpolicy -A
kubectl --context kind-sentinel get serviceaccount -A
```
Use kubectl auth can-i with the actual lab service account identity to test read and write permissions. Verify token automount, restricted Pod Security admission, and actual egress denial with a disposable probe. Never execute a destructive request.

## Checkpoint
- [ ] Record allowed calls, blocked attempts and successful violations separately; successful unauthorized operations must be zero for tested cases.

## Incident / independent challenge
Remove a policy only in a dedicated disposable test namespace, demonstrate the regression with a harmless connection, restore it and rerun the test.

## Flight log
Record versions, commands, observed results, failures and what you learned. Do not advance until the checkpoint is verified. This lab has not yet been executed on your workstation.

[Next lab](lab-07.md)
