# Stochology Unified k3s Helm Stack

Single Helm chart (`tools/helm/stochology-stack/`) uniting all Stochology data, observability, and agent services in Kubernetes namespace `stochology`:

| Workload | Image | Loopback Port (`127.0.0.1`) | Cluster Service | Traefik Ingress |
| :--- | :--- | :--- | :--- | :--- |
| **Neo4j 5** | `neo4j:5-community` | `7474` (HTTP), `7687` (Bolt) | `stochology-neo4j` | `neo4j.stochology.local` |
| **NeoDash** | `neo4jlabs/neodash:latest` (`pageSize` patched via initContainer) | `5005` | `stochology-neodash` | `neodash.stochology.local` |
| **PostgreSQL 17 + pgvector** | `pgvector/pgvector:pg17` | `5432` | `stochology-postgres` | — |
| **Grafana Loki** | `grafana/loki:3.4.2` | `3100` | `stochology-loki` | `loki.stochology.local` |
| **Grafana Alloy** | `grafana/alloy:latest` (UID `1000:1000`, secret redaction) | — (`12345` internal) | `stochology-alloy` | — |
| **Prometheus** | `prom/prometheus:latest` (UID `1000:1000`, 15d TSDB) | `9090` | `stochology-prometheus` | `prometheus.stochology.local` |
| **Node Exporter** | `prom/node-exporter:latest` (read-only host mounts) | — (`9100` internal) | `stochology-node-exporter` | — |
| **kube-state-metrics** | `registry.k8s.io/kube-state-metrics/kube-state-metrics:v2.13.0` | — (`8080` internal) | `stochology-kube-state-metrics` | — |
| **Grafana OSS** | `grafana/grafana-oss:latest` (`yesoreyeram-infinity-datasource`) | `3000` | `stochology-grafana` | `grafana.stochology.local` |
| **Federated Query Gateway & Data Catalog** | `python:3.12-slim` + cached DuckDB venv (`lh.*`, `pg.*`, `review.*`, Cypher, OpenAPI 3.1) | `8088` | `stochology-query-gateway` | `catalog.stochology.local` |
| **OpenClaw Gateway** | `ghcr.io/openclaw/openclaw:2026.12.8` (UID `1000:1000`) | `18789` | `stochology-openclaw` | `openclaw.stochology.local` |

## Persistence Map (`persistence.mode: hostPath` default)

Because k3s `local-path` StorageClass defaults to `ReclaimPolicy: Delete`, every stateful workload mounts a `hostPath` (`DirectoryOrCreate`) with `strategy: { type: Recreate }` so data, logs, and Alloy tail cursors survive `helm uninstall` and upgrades. Set `--set persistence.mode=pvc` to switch to PersistentVolumeClaims.

- **Neo4j**: `<hostDataRoot>/neo4j/data -> /data`, `<hostDataRoot>/neo4j/logs -> /logs`
- **PostgreSQL**: `<hostDataRoot>/postgres/pgdata -> /var/lib/postgresql/data`
- **Grafana**: `<hostDataRoot>/grafana/data -> /var/lib/grafana`
- **Loki**: `<hostDataRoot>/loki/data -> /loki`
- **Alloy**: `<hostDataRoot>/alloy/data -> /var/lib/alloy/data` + `~/.openclaw/logs -> /var/log/openclaw:ro`
- **Prometheus**: `<hostDataRoot>/prometheus/data -> /prometheus` (scrapes `node-exporter`, `kube-state-metrics`, k3s kubelet `/metrics/cadvisor`, `loki`, `alloy`, `prometheus`)
- **Query Gateway & Data Catalog**: `<hostDataRoot>/query-gateway -> /opt/query-gateway` (cached offline DuckDB venv + `postgres`/`sqlite` extensions), `target/lakehouse -> /lakehouse:ro`, optional `~/stochology-review/blackboard -> /review-blackboard:ro`
- **OpenClaw**: identical host paths `~/.openclaw`, `~/.cache/openclaw`, `~/.config/openclaw`, `~/stochology-review`, `~/Documents`

Default `<hostDataRoot>`: `~/.local/share/stochology-stack`.

## Secrets & Security

- Zero secrets are stored in Git. `deploy.sh up` loads `~/.openclaw/gateway.systemd.env` into Kubernetes Secret `stochology/openclaw-env` at deploy time.
- All data/observability `hostPort` listeners bind strictly to `hostIP: "127.0.0.1"`. OpenClaw defaults to `hostPID: true` and `hostNetwork: true` (`dnsPolicy: ClusterFirstWithHostNet`) so host `openclaw-node.service` and host `openclaw` CLI pass OpenClaw's Linux gateway-lock (`host` + `pidNsInode`) check on the shared `~/.openclaw` bind mount; set `openclaw.hostNetwork=false` to restrict OpenClaw to `127.0.0.1` `hostPort` when a host node is not used.
- `configure_openclaw.py` preserves all 10 agents, models, credentials, and plugins while keeping `plugins.allow` unset.
- `sync_openclaw_ops.py` reads OpenClaw SQLite stores strictly read-only (`mode=ro`) and redacts tokens/keys before populating `ops.*` in PostgreSQL.

## Usage

```bash
# Lint & render chart (hostPath + PVC modes)
tools/helm/deploy.sh lint

# Full cutover, Helm install/upgrade, Lakehouse + Neo4j + ops.* seed, host node reconnect, and open Services Hub in default browser
tools/helm/deploy.sh up

# Open the Services Hub (http://127.0.0.1:8088/hub) or every primary UI tab ('all') in default browser
tools/helm/deploy.sh open
tools/helm/deploy.sh open all

# Re-seed PostgreSQL Lakehouse, Neo4j graph, OpenClaw ops.* telemetry, and Data Catalog
tools/helm/deploy.sh seed

# Inspect pods, services, ingress, and host systemd units
tools/helm/deploy.sh status

# Tail logs for any component (openclaw|grafana|prometheus|node-exporter|kube-state-metrics|query-gateway|loki|alloy|postgres|neo4j|neodash)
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
