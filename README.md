# AKS Security Agent / Governed Agent Execution Platform

A Kubernetes-native lab for running narrowly scoped infrastructure agents with enforceable permissions and verifiable outcomes. The read-only AKS security assessment is the first reference workload, using kagent, Agent Substrate, deterministic evidence collection and a restricted MCP interface.

## Current baseline

- Keyless kind smoke tests, deterministic collector and synthetic audit fixtures.
- Read-only MCP tools: get_scope, get_findings and get_azure_configuration.
- kagent and Agent Substrate sessions with an offline runner-host gateway. PR #6 merged on 2026-12-17; all four post-merge workflows passed.
- Offline Go sandbox planner (this phase): restricted namespace, dedicated service account without a mounted token, default-deny network policy, resource quota and limit defaults; reports expiry candidates without deleting anything.

The scripted offline provider verifies the harness/tool protocol, not LLM accuracy. Real inference, live Azure validation, workload identity, reconciliation, approval enforcement and end-to-end sandbox isolation are not yet demonstrated.

## Try the sandbox planner

Requires Go 1.22 or later; standard library only. No cluster or credentials are needed.

    go test ./cmd/sandboxctl
    go run ./cmd/sandboxctl plan --task-id audit-001 --ttl 30m
    go run ./cmd/sandboxctl expired < namespace-list.json

These commands print JSON only. Do not pipe the output into a cluster until the integration and approval gates are implemented and reviewed. See [governed execution roadmap](docs/governed-execution.md) for milestones, evidence requirements and residual risks.

## Non-negotiable boundaries

No production credentials, secrets, customer data or live cluster snapshots in this public repository. No agent infrastructure write privileges. Paid inference is disabled at the gateway; public standard CI runners and synthetic fixtures only. Do not provision cloud resources or introduce paid services without explicit approval.
