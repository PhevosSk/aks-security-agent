# Lab 04 — Go security tools

[Campaign index](README.md)

## Mission briefing
Build the first scientific instrument: a deterministic manifest inventory.

## Architecture (target for this lab)
```mermaid
flowchart LR
 R[Fixture directory] --> W[Go WalkDir]
 W --> F[Regular YAML files]
 F --> J[JSON inventory]
 J --> T[Regression tests]
```

## Hands-on
Create a separate local exercise directory.
```bash
mkdir -p ~/sentinel-exercises/inventory/fixtures
cd ~/sentinel-exercises/inventory
go mod init example.local/sentinel/inventory
printf 'apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: demo\n' > fixtures/demo.yaml
```
Write main.go: accept a root directory, use filepath.WalkDir, skip symlinks, collect regular .yaml/.yml paths relative to root, sort them and encode JSON to stdout. Return nonzero on errors. Start with filenames, not YAML parsing.
```bash
go run . ./fixtures
go test ./...
```
Add table-driven tests for empty directory, nested files, non-YAML files and symlinks. Use a temporary directory per test.

## Checkpoint
- [ ] Expected inventory includes demo.yaml exactly once; tests pass. No files outside the fixture root are read.

## Incident / independent challenge
Add a bounded file-size check and test it. Explain why path validation alone does not eliminate filesystem races.

## Flight log
Record versions, commands, observed results, failures and what you learned. Do not advance until the checkpoint is verified. This lab has not yet been executed on your workstation.

[Next lab](lab-05.md)
