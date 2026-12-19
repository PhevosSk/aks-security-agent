# Runner-host model gateway

**Current operating mode: offline only.** PR #6 passed the runner-host gateway integration on run 49928439060. The cluster uses a temporary token, selectorless Service and EndpointSlice. Both agent sessions retrieved all seven synthetic findings, with no false positives or negatives. This is a scripted provider protocol test, not LLM accuracy.

## Financial guardrail

No workflow push, PR, dispatch or rerun is authorized to invoke a paid model until cumulative billing and a conservative worst-case reservation are verified. No paid inference step or secret reference exists in this runner workflow. The runner shell and runner gateway reject paid mode. The original OpenAI preflight has been disabled too. Do not re-enable them through an unrelated change.

Record prior spend and reserve the maximum charge before any future paid execution. Include input, output and reasoning tokens, taxes and exchange rate. Unknown cost or billing status must deny paid execution. Keep the existing maximum of eight upstream attempts and 512 output tokens per attempt, no paid retries. A per-process token/request cap is not a monetary cap.

Use standard public-repository runners. Workflow results are recorded in CI logs; new artifact uploads are disabled while the storage allowance is unverified. Do not provision cloud resources or use paid runners, caches, or services.

## Lab boundaries

Private bridge HTTP is not TLS. Network isolation and MCP authentication remain outstanding. Only synthetic evidence is approved. No Azure access, customer data or new paid services. The direct gateway entry point and provider factory also fail closed. Reintroducing paid inference requires a separately reviewed monetary reservation mechanism.

## Test evidence

- Run 49925523810: runner started; agent readiness timed out.
- Run 49928439060: connectivity, ModelConfig acceptance/references, agent readiness and both offline sessions passed.
- PR #6 merged on 2026-12-17; all four post-merge push workflows succeeded at commit 62e9b281561db6a6ba05e82fbb0361f2bda12027.
