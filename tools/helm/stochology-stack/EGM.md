# Stochology Stack Helm Chart (`tools/helm/stochology-stack`)

## Overview

Helm v2 application chart (`stochology-stack` v0.5.0, `appVersion: "2026.12.8"` via `[Chart.yaml:name]`, `[Chart.yaml:version]`, `[Chart.yaml:appVersion]`) packaging the local Stochology observability, lakehouse, OpenClaw gateway, and federated query services. `values.yaml` and the macOS overlay `values-macos.yaml` declare loopback host bindings (`[values.yaml:hostBind]`), `hostPath` persistence (`[values.yaml:persistence]`), host bind mounts (`[values.yaml:hostPaths]`), PostgreSQL/pgvector (`[values.yaml:postgres]`), Loki (`[values.yaml:loki]`), Grafana Alloy (`[values.yaml:alloy]`), Grafana (`[values.yaml:grafana]`), OpenClaw (`[values.yaml:openclaw]`), Traefik ingress (`[values.yaml:ingress]`), Prometheus/VictoriaMetrics (`[values.yaml:prometheus]`), Node Exporter (`[values.yaml:nodeExporter]`), kube-state-metrics (`[values.yaml:kubeStateMetrics]`), and the federated Query Gateway (`[values.yaml:queryGateway]`).

Key chart invariants:

- `[values.yaml:namespace.create]` stays `false` because `deploy.sh` pre-creates the namespace for `openclaw-env` and passes `--create-namespace` to `helm upgrade --install`.
- `[values.yaml:persistence.mode]` uses `hostPath` to retain state across `helm uninstall`, with `hostDataRoot`, `hostPaths.*`, and `runAs.*` dynamically overridden by `deploy.sh`.
- `[values.yaml:openclaw.hostPID]` and `[values.yaml:openclaw.hostNetwork]` remain `true` on Linux so host OpenClaw processes share the gateway lock namespace over `~/.openclaw`.
- `[values-macos.yaml:openclaw.enabled]`, `[values-macos.yaml:nodeExporter.enabled]`, and `[values-macos.yaml:queryGateway.mountReviewBlackboard]` disable in-cluster OpenClaw/Node Exporter and review-blackboard mounting when running inside a macOS Linux VM.

## Subdirectories & Boundaries

- Query Gateway & Hub UI: [`./files/EGM.md`](./files/EGM.md) — Read-only DuckDB/PostgreSQL/SQLite federated SQL HTTP gateway (`query_gateway.py` on port `8088`), stack service prober, OpenAPI spec, catalog search API, and static Hub / Data Catalog browser UI (`ui.js`, `hub.html`, `catalog.html`).
