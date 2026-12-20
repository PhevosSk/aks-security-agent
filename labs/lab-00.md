# Lab 00 — Preflight

[Campaign index](README.md)

## Mission briefing
Mission control must inventory your workstation before launch.

## Architecture (target for this lab)
```mermaid
flowchart LR
 Mac[MacBook] --> Docker[Container runtime]
 Mac --> CLI[Go / kubectl / Helm]
 Docker --> Kind[Future kind cluster]
```

## Hands-on
Run:
```bash
uname -m
sw_vers
sysctl -n hw.memsize
sysctl -n hw.ncpu
df -h /
brew --version
docker version
kind version
kubectl version --client
helm version
go version
git --version
kind get clusters
kubectl config get-contexts
```
Record missing tools, architecture and available RAM. Install missing CLI tools with Homebrew only after checking their official installation instructions. Start your existing local Docker-compatible runtime. Do not purchase a runtime subscription.

## Checkpoint
- [ ] Docker client and server respond; identify existing contexts without modifying them.

## Incident / independent challenge
Explain why ARM64 image support and available memory matter. If Docker server is unreachable, diagnose the runtime before proceeding.

## Flight log
Record versions, commands, observed results, failures and what you learned. Do not advance until the checkpoint is verified. This lab has not yet been executed on your workstation.

[Next lab](lab-01.md)
