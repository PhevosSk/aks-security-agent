# Lab 02.2 — Local intelligence
[Campaign index](README.md) | [Next lab](lab-03.md)

## Mission
Operate the outpost without external inference or provider credentials.

```mermaid
flowchart LR
 subgraph Mac[ARM64 MacBook]
  subgraph Kind[kind]
   K[kagent]
  end
  O[Ollama on macOS] --> M[Quantized local model]
  M --> GPU[Apple GPU]
  K -. future restricted connection .-> O
 end
```

## Resource budget
24 GiB unified memory, 10 CPU cores. Start with Qwen3 4B (about 2.5 GB weights, estimated 3–5 GiB active memory). Qwen3 8B (about 5.2 GB weights, estimated 6–8 GiB active memory) is a later comparison. Actual usage depends on context, concurrency and runtime. Keep at least several GiB headroom and monitor macOS memory pressure.

## Hands-on
```bash
brew install ollama
ollama serve
```
In another terminal:
```bash
ollama pull qwen3:4b
ollama run qwen3:4b
ollama ps
curl -s http://localhost:11434/v1/models
```
Ask the model to explain RBAC versus NetworkPolicy. Use Activity Monitor to inspect memory pressure and GPU activity. To unload the model:
```bash
ollama stop qwen3:4b
```
Keep the server bound to localhost. Do not enable cloud models. Before connecting kind, inspect the container runtime host routing and kagent ModelConfig schema; engineer restricted access without exposing the unauthenticated API to the LAN. Exact integration remains to be validated.

## Checkpoints
- [x] Local inference succeeds (operator-reported).
- [ ] Model is visible through OpenAI-compatible endpoint.
- [ ] Memory pressure remains acceptable with kind running.
- [ ] Restricted cluster-to-host connectivity verified.
- [ ] kagent uses only local inference.
- [ ] Structured output and tool calling tested independently.

## Challenge
Compare 4B and 8B on identical synthetic tasks; measure latency, memory and tool-call validity. Unload each model before loading the next. No paid inference.

## Flight log — 2026-12-20
Operator reports successful Ollama installation, model download and local inference test on ARM64 macOS (24 GiB, 10 CPU cores). Exact model tag, runtime version, measured resource usage and API endpoint output have not been supplied. Host inference is complete; cluster integration and remaining checkpoints are pending.
