# Validation stages

## Verified baseline

PR #1 passed four deterministic unit tests and the keyless MCP deployment, read-only tool catalog, invalid-offset and default-service-account checks on kind. This does not establish sandbox isolation or live AKS coverage.

## Runtime validation

The Keyless kagent and Substrate runtime workflow installs kind 0.33.0 and kagent 1.0.2 after comparing their published release SHA256 checksums, creates Kubernetes 1.37, installs kagent using a dummy credential, deploys the evidence service, validates custom resources server-side, waits for agent revisions and creates two distinct session IDs. No real model key is supplied to kagent. No model invocation is performed. The node image and container dependencies are not yet digest-pinned; GitHub Actions tags must also be pinned before paid runtime integration. Checksums obtained from the release origin are integrity checks, not independent signatures.

## Bounded provider preflight

The OpenAI bounded connectivity check runs only on main, on initial merge of its workflow or manual dispatch. The runner does not check out repository code, installs no third-party actions, and sends exactly one small synthetic Responses API request with a 128-output-token cap, no retries and no redirect following. It prints only model, status, and usage. No response contents or keys are uploaded. This is a paid request, not a hard monetary spending cap. The selected model follows the upstream quickstart. A successful preflight establishes access to this model, not agent operation.

## Next gate

Full runtime inference remains disabled until per-assessment model request limits, input and output limits, authenticated MCP and credential isolation are verified. Implement an offline model stub for deterministic tool-loop evaluation, then a constrained gateway for paid sessions. No production data may be used. Actual Azure resource collection, independent reconciliation, harness benchmarking and AKS provisioning are still pending.

References:
- https://kagent.dev/docs/kagent/latest/quickstart/
- https://kagent.dev/docs/kagent/latest/reference/api-ref/
- https://github.com/kagent-dev/kagent/blob/main/scripts/get-kagent
- https://github.com/kubernetes-sigs/kind/releases
