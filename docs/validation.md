# Validation stages

The first PR runs only deterministic and synthetic MCP tests. No API key is required. After review and merge, manually run the Trusted kagent and Substrate smoke test on main. It pins kind 0.32.0, Kubernetes 1.37.0 and kagent 1.0.2 according to upstream documentation. Release binary checksum and action SHA verification are pending; review these dependencies before approving the paid workflow. The model override follows the upstream quickstart. No production data may be used.

The runtime workflow uses the GitHub secret aks_security_agent only in the install step. It invokes two separate sessions sequentially with a 180-second invocation timeout and a 30-minute job limit. Time limits are NOT a token or spending cap. The default harness is not yet security-certified: verify built-in tools, sandbox isolation and egress before granting real data or infrastructure access. No key-bearing cluster logs or session outputs are uploaded. Only synthetic data is used. A successful two-ID smoke assertion does not prove complete precision, recall or independent verification.

Pending: actual AKS collection, identity binding, network-policy enforcement, authenticated MCP, structured report evaluation, automated reconciliation, harness comparison, budget enforcement, and Azure provisioning/teardown.

Upstream references:
- https://kagent.dev/docs/kagent/latest/quickstart/
- https://kagent.dev/docs/kagent/latest/reference/api-ref/
- https://github.com/cloudflare/security-audit-skill
