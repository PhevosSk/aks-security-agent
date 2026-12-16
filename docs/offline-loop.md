# Offline protocol integration

This test exercises kagent's native harness with a non-streaming Responses ModelConfig and a synthetic local gateway credential. A scripted provider first requests get_findings and then derives a report exclusively from the tool output. Two new sessions run independently. The report evaluator must pass for both, and gateway logs must establish two tool request/return sequences.

This is a protocol test, not AI quality evidence. No real API key is injected. The synthetic token is intentionally public. The mock provider cannot call OpenAI. NetworkPolicy enforcement is not established by merely applying a manifest, and kind's default CNI must not be assumed to enforce it. The real gateway's strict request schema may reject fields the actual harness sends; fail closed and use the diagnostic code to guide the next revision. Real model integration, MCP authentication, persistent budgets, direct-egress isolation and Codex streaming remain unverified.

Upstream ModelConfig reference: https://www.kagent.dev/docs/kagent/latest/setup/model-providers/about-model-providers/
