# Model gateway: bounded lab prototype

Historical runtime and provider preflight checks were independently verified. Paid inference is now disabled, including direct gateway invocation. OpenAI preflight returned completed, with 10 input and 6 output tokens. Do not equate this with agent-driven inference.

The gateway is a single-process, localhost-only Responses API prototype. It authenticates a distinct bearer token, permits only the verified model and three function tool names, rejects streaming, provider-hosted tools and server-side conversation references, caps serialized request bytes (24 KiB) and requested output tokens (512 per call), and atomically reserves at most eight upstream attempts per process. The current gateway only serves an injected offline provider; the paid provider factory always rejects before network access. Only bounded usage and policy diagnostics are logged.

These limits apply to one uninterrupted process, not a distributed budget; a restart resets the counter. Byte length is not exact input tokenization and does not establish a hard monetary ceiling. The runner-host offline gateway was connected to kagent and Agent Substrate in PR #6; it is not a production proxy. No paid request is issued by gateway tests; they use an injected mock provider. Streaming, stateful Responses calls and other harness features are deliberately rejected until tested. The tool-name allowlist is not a replacement for MCP authentication and tool argument validation.

kagent supports an OpenAI-compatible ModelConfig with openAI.baseUrl and the Responses API format. Next: authenticate MCP tools per task, verify egress isolation, and prove cumulative monetary reservation before considering any paid execution. Verify the egress gateway behavior and prevent direct provider bypass. Then evaluate structured finding IDs, evidence fidelity, impact and verifier behavior. The ID scorer implemented here measures precision and recall against fixtures, not reasoning quality or real-world exploitability.

References:
- https://www.kagent.dev/docs/kagent/latest/setup/model-providers/openai/
- https://www.kagent.dev/docs/kagent/latest/features/agents/agent-harness/
