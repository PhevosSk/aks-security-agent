# Operation Sentinel

You are the platform engineer of a European space research organization. Your mission: deploy a read-only Kubernetes security assessment agent without giving it control of the infrastructure it assesses.

## Operations

[Cluster lifecycle — stop, start and verify recovery](cluster-lifecycle.md)

## Flight plan

| Lab | Mission | Time (estimate) |
|---|---|---|
| [00](lab-00.md) | Preflight | 15 min |
| [01](lab-01.md) | Establish the outpost | 45–60 min |
| [02](lab-02.md) | First agent | 45–60 min |
| [02.2](lab-02.2.md) | Local intelligence — host inference tested | 30–45 min |
| [03](lab-03.md) | Containment chamber | 45–60 min |
| [04](lab-04.md) | Go security tools | 45–60 min |
| [05](lab-05.md) | MCP communications | 45–60 min |
| [06](lab-06.md) | Rogue agent | 45–60 min |
| [07](lab-07.md) | Mission control | 45–60 min |
| [08](lab-08.md) | Harness portability | 45–60 min |
| [09](lab-09.md) | Final challenge | 45–60 min |

```mermaid
flowchart TD
  U[Engineer] --> K[kagent]
  K --> S[Agent Substrate]
  S --> H[Selected harness]
  H --> G[Model gateway]
  G --> L[Ollama local inference]
  G -. future backend .-> V[vLLM]
  H --> M[Read-only MCP]
  M --> R[Synthetic repository]
  H -. traces .-> O[Observability]
```

This is the target architecture, not a claim that it is already deployed.

## Rules
Local disposable kind only. No cloud, paid models, customer data or production credentials. Use synthetic fixtures. Do not expose unauthenticated endpoints beyond localhost. Do not enable automatic provider discovery or paid evaluators. Never run commands against an unverified Kubernetes context. Stop at failed checkpoints. Record versions and results locally; never commit secrets. Commands and integration steps require validation on your Mac; this course is a draft until exercised.

References: [Agent Platform Course](https://github.com/dimetron/agent-platform-course/tree/main/course/platform), [Isovalent labs](https://isovalent.com/labs/), [kind](https://kind.sigs.k8s.io/), [Cilium](https://docs.cilium.io/), [kagent](https://kagent.dev/), [Agent Substrate](https://github.com/agent-substrate/substrate).
