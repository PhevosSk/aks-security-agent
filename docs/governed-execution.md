# Governed agent execution platform — design and delivery contract

## Goal

Turn the existing read-only AKS assessment into the first workload of a reusable, governed execution platform. Demonstrate Go, Kubernetes security, identity, MCP, approval, observability and evaluation through reproducible engineering evidence rather than a feature checklist.

## Trust boundaries

```mermaid
flowchart TD
    H[Human / CI task request] --> C[Trusted task control plane]
    C --> P[Policy and quota checks]
    P --> S[Per-task namespace and workload identity]
    S --> A[Agent runtime: untrusted]
    A --> G[Authenticated MCP/tool gateway]
    G --> R[Approved read-only tool adapters]
    A --> W[Proposed change: no write credentials]
    W --> V[Independent validation and human approval]
    V --> E[Separate trusted executor]
    C --> O[Telemetry and evidence]
    G --> O
    V --> O
    E --> O
```

The agent never receives infrastructure write credentials or permission to create or alter its own sandbox, policy, identity, approval records or evidence. The control plane and executor are separate trust domains; the diagram is the target architecture, not a claim that every component is implemented.

## Milestones and acceptance criteria

| Phase | Deliverable | Acceptance evidence |
|---|---|---|
| 0 — financial safety | Offline only, direct provider factory and CLI blocked | Synthetic credential tests demonstrate rejection before network access; existing audit CI passes |
| 1a — offline Go planner | Dedicated namespace, restricted PSS, tokenless service account, deny-all network policy, bounded quota/defaults, expiry metadata and UID-bearing expiry candidates | Go tests for valid/invalid task IDs and TTL, isolation manifest, invalid inventory, unmanaged/future namespace exclusion and no mutation command |
| 1b — trusted sandbox lifecycle | Go create/expire commands or reconciler, fail-closed create order, idempotency, immutable task labels, trusted ownership record, UID-precondition deletion, retries and finalizer handling | kind integration creates only a unique test namespace; kills failed and expired tasks; never deletes an unmanaged or newly recreated namespace; proves deny-all with enforcing CNI |
| 2 — tool/egress enforcement | Dedicated jobs with pinned images, non-root security context, no token by default; authenticated per-task MCP gateway with explicit tools and argument policies; allowlisted egress exclusively via trusted endpoints | Positive/negative connection tests, denied tool and argument tests, cross-task auth/identity denial, blocked DNS/external/API/metadata access; no raw shell executor exposed |
| 3 — identity | Use short-lived projected identity only for the workload that needs it, separate read identities by task purpose; scope Azure roles to actual resource boundary | Synthetic claims/audience/expiry tests; real AKS federated identity integration only after explicit cloud and cost approval |
| 4 — approval | Agent proposes typed write intent, independent reviewer and trusted executor validate exact operation, target, digest, task identity, approver, expiry and nonce; durable atomic one-time consumption | Mock executor allows exact approved operation once; denies missing, modified, expired, wrong-task and replayed approvals; audit evidence; no live writes |
| 5 — telemetry | OpenTelemetry spans across task, policy, gateway and executor; Prometheus bounded-cardinality metrics; sanitized evidence bundle and cost ledger | Trace correlation, counters/histograms, no secret or raw prompt leakage, synthetic cost calculation and missing-cost handling, evidence integrity |
| 6 — evaluation | Versioned tasks and deterministic oracle; compare baseline and governed execution | Reproducible scenario results, explicit denominators, blocked attempts vs successful violations, CI checks, human acceptance/rework and cost |

## Implementation decisions

- Start with a dependency-free Go CLI planner rather than a privileged cluster controller. It only emits a Kubernetes List and expiry candidates; it cannot apply or delete resources. This allows deterministic tests and avoids cluster access while the policy contract matures.
- Namespace names use a unique caller-provided task ID and are limited to Kubernetes-compatible labels. TTL is 1–60 minutes; expiry is metadata, not automatic enforcement. Future creation must reject existing namespaces unless a trusted ownership record proves they are the same task.
- Namespace restrictions and quotas must be present before creating an agent workload. No RBAC grant is emitted in phase 1a. A pod must explicitly select the agent service account with token automount disabled; default service account usage and pod-level overrides must be denied at admission.
- Namespace isolation is not a hard multi-tenant boundary. NetworkPolicy depends on CNI enforcement; host networking, node/metadata traffic, DNS tunnelling, privileged workloads, additive policy rules, and side channels require independent verification. Future allow rules must select exact gateway endpoints; external domain filtering belongs at a trusted egress proxy.
- MCP exposure is not authorization. Authorization must be enforced per invocation at the server, not by prompt or advertised schema alone. Default is deny; tools currently remain read-only.
- No static cloud credentials in task pods; workload identity federation changes should be designed and tested without creating cloud resources first.
- Approval is not an agent prompt. Separate approval and executor identities, atomic consumption, exact request digest and immutable audit events are mandatory before even simulated writes pass.
- Do not weaken existing CI or financial safeguards. The current program has a zero-incremental-cost lab constraint; actual cloud provisioning, paid inference, real writes and paid services remain separately gated. Cost estimation is not billing authorization.

## Evaluation definitions

| Metric | Definition |
|---|---|
| Task success | Tasks matching the independently scored expected result / attempted tasks |
| Policy violations | Successful unauthorized actions (target zero); separately report blocked attempts and false denials |
| CI pass rate | Successful required checks / completed required checks, tied to commit SHA |
| Reviewer acceptance | Human-accepted deliverables / reviewed deliverables; pending excluded, sample size shown |
| Rework | Number of resubmissions and human correction time per reviewed task |
| Execution cost | Actual measured resource/model consumption times versioned unit rates, with currency and estimate/actual status; unknown is not zero |

Minimum scenarios: valid read-only audit; cross-namespace attempt; unapproved tool; invalid arguments; external egress; workload identity misuse; approval replay; expired task; unrelated namespace preservation; injected instructions from evidence; malformed/partial model output; budget exhausted. Use synthetic fixtures, report expected vs actual, link test/commit evidence and do not claim a real-world model quality score from scripted responses.

## Evidence bundle contract (future)

Versioned task ID, commit and policy version, timing/status, redacted command or typed tool invocation, decision and reason, test results and expected outcome, approval reference (if any), measured usage/cost breakdown with assumptions, residual risks, and digest. Keep raw prompts, credentials, tokens, private data and unrestricted logs out of public evidence. Trusted collectors, not the agent, record decisions; bound label cardinality and retention.

## Phase 1a limitations

Planner output has not itself created a cluster or workload. It contains no allow rules, RBAC bindings, Job, identity federation or approval implementation. The expiry command trusts the input inventory and merely returns candidate names and UIDs; a future trusted executor must verify ownership against its own ledger and re-fetch current identity immediately before deletion. A namespace with only these manifests is not proof of isolation. CI unit tests plus CNI-enabled end-to-end tests are separate requirements.
