# Offline protocol integration

This test exercises kagent's native harness with a non-streaming Responses ModelConfig and a synthetic local gateway credential. A scripted provider first requests get_findings and then derives a report exclusively from the tool output. Two new sessions run independently. The report evaluator must pass for both, and gateway logs must establish two tool request/return sequences.

This is a protocol test, not AI quality evidence. No real API key is injected. The synthetic token is intentionally public. The mock provider cannot call OpenAI. NetworkPolicy enforcement is not established by merely applying a manifest, and kind's default CNI must not be assumed to enforce it. The real gateway's strict request schema may reject fields the actual harness sends; fail closed and use the diagnostic code to guide the next revision. Real model integration, MCP authentication, persistent budgets, direct-egress isolation and Codex streaming remain unverified.

Upstream ModelConfig reference: https://www.kagent.dev/docs/kagent/latest/setup/model-providers/about-model-providers/

## First integration failure and correction
Run 49921909513 reached agent invocation and failed with gateway invalid_tools. Native kagent includes built-in tools independently of MCP bindings. Disable shell, file search and ask-user through runtime defaults; the gateway strips known native file/shell/question tool definitions rather than forwarding them, rejects unknown tools, and rejects returned function calls outside the forwarded set. Synthetic-only request metadata records tool names and top-level field names for diagnosis. This is a proposed fix, pending CI. Filtering model tool definitions is not a sandbox boundary; the native file tools may remain installed. No real credentials or paid inference are permitted by this test.
