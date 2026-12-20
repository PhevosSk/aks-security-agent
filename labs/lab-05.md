# Lab 05 — MCP communications

[Campaign index](README.md)

## Mission briefing
Expose the instrument without exposing a shell.

## Architecture (target for this lab)
```mermaid
sequenceDiagram
 participant H as Harness
 participant M as MCP server
 participant I as Go inventory
 H->>M: tools/list
 M-->>H: inventory schema
 H->>M: tools/call
 M->>I: Fixed fixture root
 I-->>M: JSON evidence
 M-->>H: Tool result
```

## Hands-on
Read the [MCP specification](https://modelcontextprotocol.io/) and select a pinned Go SDK release. Implement one tool named inventory_manifests with no caller-supplied filesystem path; use a fixed read-only fixture mount. First test locally over stdio with the SDK's client or inspector. Then use the SDK's supported HTTP transport for the kagent integration; authenticate the endpoint and restrict ingress to the authorized caller.
```bash
go test ./...
go vet ./...
```
Inspect the selected kagent release's RemoteMCPServer schema before creating its configuration. Do not expose shell, arbitrary URL or kubectl execution tools.

## Checkpoint
- [ ] tools/list returns one tool; tools/call returns the fixture inventory; unknown tools and invalid arguments are rejected.

## Incident / independent challenge
Attempt a path override and an unknown tool name. Verify the server rejects both independently of the model.

## Flight log
Record versions, commands, observed results, failures and what you learned. Do not advance until the checkpoint is verified. This lab has not yet been executed on your workstation.

[Next lab](lab-06.md)
