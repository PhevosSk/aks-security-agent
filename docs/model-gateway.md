# Model gateway: bounded lab prototype

Runtime and provider preflight are independently verified. OpenAI preflight returned completed, with 10 input and 6 output tokens. Do not equate this with agent-driven inference.

The gateway is a single-process, localhost-only Responses API prototype. It authenticates a distinct bearer token, permits only the verified model and three function tool names, rejects streaming, provider-hosted tools and server-side conversation references, caps serialized request bytes (24 KiB) and requested output tokens (512 per call), and atomically reserves at most eight upstream attempts per process. No retries or redirects. Only usage counters are logged. The true upstream API key is held by the gateway, not the agent.

These limits apply to one uninterrupted process, not a distributed budget; a restart resets the counter. Byte length is not exact input tokenization and does not establish a hard monetary ceiling. The gateway is not yet deployed to Kubernetes or connected to kagent. No paid request is issued by gateway tests; they use an injected mock provider. Streaming, stateful Responses calls and other harness features are deliberately rejected until tested. The tool-name allowlist is not a replacement for MCP authentication and tool argument validation.

kagent supports an OpenAI-compatible ModelConfig with openAI.baseUrl and the Responses API format. Next: capture keyless harness request shapes, add bounded streaming if required, validate gateway credential transport and network policy, use one disposable gateway per run, and exercise an offline tool loop before paid agent execution. Verify the egress gateway behavior and prevent direct provider bypass. Then evaluate structured finding IDs, evidence fidelity, impact and verifier behavior. The ID scorer implemented here measures precision and recall against fixtures, not reasoning quality or real-world exploitability.

References:
- https://www.kagent.dev/docs/kagent/latest/setup/model-providers/openai/
- https://www.kagent.dev/docs/kagent/latest/features/agents/agent-harness/
