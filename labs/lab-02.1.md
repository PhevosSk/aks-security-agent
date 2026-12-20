# Lab 02.1 — The Credential Vault

[Campaign index](README.md) | [Previous lab](lab-02.md) | [Next lab](lab-03.md)

## Mission briefing
Your research outpost needs model access. Keep the upstream credential out of agent workloads and Kubernetes Secret objects. First prove identity-based retrieval using a synthetic value.

## Target architecture
```mermaid
flowchart TD
  A[kagent / harness] -->|authenticated model request| G[Model gateway]
  G -->|projected SA identity| V[OpenBao]
  V -->|scoped runtime credential| G
  G -->|provider authentication| P[Model provider]
  A -. denied .-> V
  A -. denied .-> P
```
Gateway file-based integration is a future compatibility checkpoint, not a verified feature. No real provider calls in this lab.

## Phase 1 — Preflight and installation
Confirm the context is your disposable kind cluster:
```bash
kubectl config current-context
kubectl get nodes
helm list -A
helm repo add openbao https://openbao.github.io/openbao-helm
helm repo update openbao
helm search repo openbao/openbao --versions
helm show values openbao/openbao
```
Select and record a compatible chart version. Consult https://openbao.org/docs/ and https://github.com/openbao/openbao-helm for the exact release configuration. Render with helm template before installing. Use non-dev mode, persistent encrypted storage, TLS, no public ingress, no automatic unseal service with paid dependencies. A single replica is a lab compromise, not production HA. Verify storage class and certificate trust before installation. Do not use a real secret with plaintext HTTP.

## Phase 2 — Initialize and unseal
Use the release's documented bao operator init and bao operator unseal procedure. Keep recovery/unseal material and initial root token outside Git and shell history, in a trusted local password manager. Do not capture their output in logs or screenshots. Use root only for bootstrap; establish a scoped administrator and revoke the initial root token after verifying administrative recovery. Enable an audit device with restricted storage and default sensitive-field HMAC behavior.

## Phase 3 — Workload identity
```mermaid
sequenceDiagram
 participant W as Authorized workload
 participant K as Kubernetes API
 participant B as OpenBao
 W->>B: Login with projected SA JWT
 B->>K: TokenReview
 K-->>B: Verified identity
 B-->>W: Short-lived scoped Bao token
 W->>B: Read permitted KV path
 B-->>W: Synthetic credential
```
Create namespace sentinel-credentials and distinct service accounts gateway-test and denied-test. Configure Kubernetes auth using the documented in-cluster reviewer identity, trusted CA and API endpoint. Grant TokenReview only to the reviewer. Use projected short-lived tokens with audience sentinel-bao; bind the role to gateway-test in sentinel-credentials and that audience. Enable KV v2 at sentinel. Using an authenticated bao CLI over trusted TLS, create a synthetic value:
```bash
bao kv put -mount=sentinel model api_key=synthetic-not-a-real-key
```
Policy:
```hcl
path "sentinel/data/model" {
  capabilities = ["read"]
}
```
Create a role with this policy, a short token TTL, no default policy and a bounded maximum TTL. Do not grant list, write or access to other paths. Test using disposable pods with projected tokens; do not print tokens or credential values. Check HTTP status and compare synthetic values internally.

## Phase 4 — Runtime injection
Choose a supported OpenBao-compatible injector or direct API client. Use a memory-backed volume for file injection, mount only into the authorized container, restrict file permissions, and verify rotation/reload behavior. Do not enable Kubernetes Secret synchronization. Restrict network access to the vault and gateway with Cilium policies; validate actual connections. The gateway must authenticate its clients and enforce model and request policy.

## Checkpoints
- [ ] Vault initialized, unsealed, TLS verified and audit enabled.
- [ ] Authorized SA can retrieve synthetic credential.
- [ ] Wrong SA and wrong audience denied.
- [ ] Authorized SA cannot write or read unrelated paths.
- [ ] No Kubernetes Secret contains the synthetic provider credential.
- [ ] Agent cannot access vault or provider directly.
- [ ] Gateway credential integration verified against its exact release before enabling real inference.

## Independent challenge
Revoke the test role or token, repeat retrieval and explain why revocation does not erase a credential already copied into process memory. Rotate the synthetic value and observe reload behavior.

## Limits
This is an unexecuted lab draft. Exact Helm values, TLS setup and injector compatibility must be validated on the Mac before deployment. OpenBao in the same kind cluster does not protect against host or cluster-admin compromise. Static OpenAI keys remain static; short-lived Bao tokens do not change that. No real key, paid inference, cloud provisioning or automated provider tests are authorized here.
