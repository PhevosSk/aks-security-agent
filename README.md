# AKS Security Agent

Harness-independent, read-only AKS security assessment using kagent, Agent Substrate and a restricted MCP evidence interface. Cloudflare security-audit-skill is a methodological reference, not yet integrated.

## Milestones

1. Ephemeral kind CI smoke test (no credentials).
2. Deterministic evidence collector and synthetic fixtures.
3. Version-pinned kagent and Agent Substrate integration.
4. Independent verification, harness comparison and evaluation.
5. Azure sandbox with scoped workload identity and teardown.

## Security boundaries

No production credentials, secrets, customer data or live cluster snapshots in this public repository. Agents must not have infrastructure write access. Real model calls run only in trusted workflows. Record precision, recall, latency and cost against deterministic baselines.

## Status

Bootstrap only; no agent deployment or live Azure validation yet.
