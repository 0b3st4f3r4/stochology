# Stochology Unified k3s Helm Stack

Single Helm chart (`tools/helm/stochology-stack/`) uniting Stochology's data, observability, and agent services in Kubernetes namespace `stochology`.

The chart deploys the **consolidated profile** using DuckDB `graph.*` views, PostgreSQL 17 + `pgvector` (`silver.*`, `gold.*`, `meta.*`, `ops.*`, `review.*`, `lake.*`), and VictoriaMetrics.

| Workload | Image | Default | Loopback Port (`127.0.0.1`) | Cluster Service | Traefik Ingress |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **PostgreSQL 17 + pgvector** | `pgvector/pgvector:pg17` | Enabled | `5432` | `stochology-postgres` | — |
| **VictoriaMetrics** *(or Prometheus)* | `victoriametrics/victoria-metrics:v1.115.0` | Enabled | `9090` | `stochology-prometheus` | `prometheus.stochology.local` |
| **Grafana Loki** | `grafana/loki:3.4.2` | Enabled | `3100` | `stochology-loki` | `loki.stochology.local/ready`, `loki.stochology.local/loki` |
| **Grafana Alloy** | `grafana/alloy:latest` (UID `1000:1000`, secret redaction) | Enabled | — (`12345` internal) | `stochology-alloy` | — |
| **Node Exporter** | `prom/node-exporter:latest` (read-only host mounts) | Enabled | — (`9100` internal) | `stochology-node-exporter` | — |
| **kube-state-metrics** | `registry.k8s.io/kube-state-metrics/kube-state-metrics:v2.13.0` | Enabled | — (`8080` internal) | `stochology-kube-state-metrics` | — |
| **Grafana OSS** | `grafana/grafana-oss:latest` (`yesoreyeram-infinity-datasource`) | Enabled | `3000` | `stochology-grafana` | `grafana.stochology.local` |
| **Federated Query Gateway & Data Catalog** | `python:3.12-slim` + cached DuckDB venv (`lh.*`, `pg.*`, `review.*`, `lh.graph.*`, OpenAPI 3.1) | Enabled | `8088` | `stochology-query-gateway` | `catalog.stochology.local` |
| **OpenClaw Gateway** | `ghcr.io/openclaw/openclaw:2026.12.8` (UID `1000:1000`) | Enabled | `18789` | `stochology-openclaw` | `openclaw.stochology.local` |

- **Loki Ingress paths:** `loki.stochology.local` exposes `/ready` and `/loki` (Loki returns `404` on `/`; Grafana queries Loki internally via `stochology-loki:3100`).
- **Optional off-stack Neo4j & NeoDash (retired from consolidated k3s stack):** Neo4j/NeoDash is retired from the consolidated k3s stack (which uses DuckDB `graph.*` views and PostgreSQL `silver.*`/`gold.*`). If needed standalone, `./tools/neo4j/neo4j.sh up` runs Docker Neo4j (`127.0.0.1:7474` / `7687`) and NeoDash (`http://127.0.0.1:5005`) outside this Helm chart; see [`tools/neo4j/README.md`](../neo4j/README.md).

## Persistence Map (`persistence.mode: hostPath` default)

Because k3s `local-path` StorageClass defaults to `ReclaimPolicy: Delete`, every stateful workload mounts a `hostPath` (`DirectoryOrCreate`) with `strategy: { type: Recreate }` so data, logs, and Alloy tail cursors survive `helm uninstall` and upgrades. Set `--set persistence.mode=pvc` to switch to PersistentVolumeClaims.

- **PostgreSQL**: `<hostDataRoot>/postgres/pgdata -> /var/lib/postgresql/data`
- **Grafana**: `<hostDataRoot>/grafana/data -> /var/lib/grafana`
- **Loki**: `<hostDataRoot>/loki/data -> /loki`
- **Alloy**: `<hostDataRoot>/alloy/data -> /var/lib/alloy/data` + `~/.openclaw/logs -> /var/log/openclaw:ro`
- **VictoriaMetrics / Prometheus**: `<hostDataRoot>/prometheus/vmdata -> /vmdata` (VictoriaMetrics default) or `<hostDataRoot>/prometheus/data -> /prometheus` (Prometheus backend)
- **Query Gateway & Data Catalog**: `<hostDataRoot>/query-gateway -> /opt/query-gateway` (cached offline DuckDB venv + `postgres`/`sqlite` extensions), `target/lakehouse -> /lakehouse:ro`, optional `~/stochology-review/blackboard -> /review-blackboard:ro`
- **OpenClaw**: identical host paths `~/.openclaw`, `~/.cache/openclaw`, `~/.config/openclaw`, `~/stochology-review`, `~/Documents`

Default `<hostDataRoot>`: `${XDG_DATA_HOME:-~/.local/share}/stochology-stack` on Linux, and `~/Library/Application Support/stochology-stack` on macOS.

## Cross-Platform Portability (Linux & macOS)

- **Portable OpenClaw Setup:** Versioned, secret-free agent and policy templates live in `tools/openclaw/templates/`. On any fresh Linux or macOS machine, run `python3 tools/doctor.py` to check toolchains and `tools/helm/deploy.sh bootstrap` (or `python3 tools/openclaw/bootstrap.py`) to render `~/.openclaw/` for the current user's `$HOME`, repo path, and paired host node ID without touching local tokens or OAuth credentials.
- **Dynamic Host Paths & UID/GID:** `deploy.sh up` resolves `HOME`, `$(id -u)`, `$(id -g)`, `LAKEHOUSE_BUILD_DIR`, and optional `STOCHOLOGY_REVIEW_ROOT` at deploy time; `stochology-review` mounts are automatically disabled when absent.
- **macOS (`Darwin`) Mode:** When running on macOS (`values-macos.yaml`), `deploy.sh up` keeps OpenClaw Gateway + Host Node native on macOS (`launchd`) and deploys Postgres/pgvector, Query Gateway, Grafana, VictoriaMetrics, Loki, and Alloy inside the local Kubernetes cluster (OrbStack, Colima, Rancher Desktop, or Docker Desktop).

## Secrets & Security

- Zero secrets are stored in Git. `deploy.sh up` loads `~/.openclaw/gateway.systemd.env` into Kubernetes Secret `stochology/openclaw-env` at deploy time.
- All data/observability `hostPort` listeners bind strictly to `hostIP: "127.0.0.1"`. OpenClaw defaults to `hostPID: true` and `hostNetwork: true` (`dnsPolicy: ClusterFirstWithHostNet`) so host `openclaw-node.service` and host `openclaw` CLI pass OpenClaw's Linux gateway-lock (`host` + `pidNsInode`) check on the shared `~/.openclaw` bind mount; set `openclaw.hostNetwork=false` to restrict OpenClaw to `127.0.0.1` `hostPort` when a host node is not used.
- `configure_openclaw.py` preserves all 7 Stochology agents, models, credentials, and plugins while keeping `plugins.allow` unset.
- `sync_openclaw_ops.py` reads OpenClaw SQLite stores strictly read-only (`mode=ro`) and redacts tokens/keys before populating `ops.*` in PostgreSQL.
- `migrate_blackboard_to_pg.py` reads `~/stochology-review/blackboard/book_review.sqlite` strictly read-only (`mode=ro` + `PRAGMA quick_check`) and atomically mirrors `review.*` tables into PostgreSQL for MVCC-safe analytical queries.

## Usage

```bash
# Lint & render chart (hostPath + PVC modes)
tools/helm/deploy.sh lint

# Full cutover, Helm install/upgrade, Lakehouse + ops.* seed, host node reconnect, and open Services Hub in default browser
tools/helm/deploy.sh up

# Open the Services Hub (http://127.0.0.1:8088/) or every primary UI tab ('all') in default browser
tools/helm/deploy.sh open
tools/helm/deploy.sh open all

# Re-seed PostgreSQL Lakehouse, Blackboard PG mirror, OpenClaw ops.* telemetry, and Data Catalog
tools/helm/deploy.sh seed

# Inspect pods, services, ingress, and host systemd units
tools/helm/deploy.sh status

# Tail logs for any component (openclaw|grafana|prometheus|node-exporter|kube-state-metrics|query-gateway|loki|alloy|postgres)
tools/helm/deploy.sh logs openclaw

# Tear down k3s release (all hostPath data remains intact on disk)
tools/helm/deploy.sh down
```

## Rollback to Host OpenClaw Gateway

```bash
tools/helm/deploy.sh down
# Optional: restore pre-Helm config backup if desired
# cp ~/.openclaw/openclaw.json.pre-helm.bak ~/.openclaw/openclaw.json
systemctl --user enable --now openclaw-gateway.service
systemctl --user restart openclaw-node.service
```
