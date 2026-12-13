# Review Report -- Helm Chart stochology-stack 0.5.0 and Deploy Env Sync

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-13 13:18 UTC`
- **Target File(s):** `tools/helm/README.md`, `tools/helm/_common.py`, `tools/helm/deploy.sh`, `tools/helm/stochology-stack/Chart.yaml`, `tools/helm/stochology-stack/dashboards/k3s-host-optimization.json`, `tools/helm/stochology-stack/dashboards/lakehouse-overview.json`, `tools/helm/stochology-stack/dashboards/openclaw-observability.json`, `tools/helm/stochology-stack/templates/_helpers.tpl`, `tools/helm/stochology-stack/templates/alloy.yaml`, `tools/helm/stochology-stack/templates/configmap-grafana.yaml`, `tools/helm/stochology-stack/templates/configmap-loki.yaml`, `tools/helm/stochology-stack/templates/configmap-prometheus.yaml`, `tools/helm/stochology-stack/templates/configmap-query-gateway.yaml`, `tools/helm/stochology-stack/templates/grafana.yaml`, `tools/helm/stochology-stack/templates/ingress.yaml`, `tools/helm/stochology-stack/templates/kube-state-metrics.yaml`, `tools/helm/stochology-stack/templates/loki.yaml`, `tools/helm/stochology-stack/templates/neo4j.yaml`, `tools/helm/stochology-stack/templates/neodash.yaml`, `tools/helm/stochology-stack/templates/node-exporter.yaml`, `tools/helm/stochology-stack/templates/openclaw.yaml`, `tools/helm/stochology-stack/templates/postgres.yaml`, `tools/helm/stochology-stack/templates/prometheus.yaml`, `tools/helm/stochology-stack/templates/pvc.yaml`, `tools/helm/stochology-stack/templates/query-gateway.yaml`, `tools/helm/stochology-stack/templates/secret-db.yaml`, `tools/helm/stochology-stack/values.yaml`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The Helm release `0.5.0` switches metrics storage to VictoriaMetrics, extracts chart labels via `_helpers.tpl`, binds host-network OpenClaw probes to `127.0.0.1`, removes retired Neo4j and NeoDash templates cleanly, and merges non-empty env secrets into Kubernetes without printing secret values. This artifact records the coordinating agent's post-patch verification under owner authorization.

## Findings

No verified defects within the governance scope of the reviewed Helm chart and deploy scripts; none found.

## Verification & Counterexamples

- `tools/helm/README.md:1`: verified updated consolidated 0.5.0 chart documentation.
- `tools/helm/_common.py:1`: checked shared PostgreSQL connection and SQLite read-only helpers.
- `tools/helm/deploy.sh:167`: inspected `sync_openclaw_env_secret` temporary `0600` merge of `gateway.systemd.env` and `xai.env`.
- `tools/helm/stochology-stack/Chart.yaml:4`: checked version `0.5.0` release bump.
- `tools/helm/stochology-stack/values.yaml:1`: verified six consolidated service values and resource limits.
- `tools/helm/stochology-stack/templates/_helpers.tpl:1`: inspected shared labels, selectorLabels, and service templates.
- `tools/helm/stochology-stack/templates/openclaw.yaml:75`: verified `127.0.0.1` loopback HTTP probes under `hostNetwork: true`.
- `tools/helm/stochology-stack/templates/prometheus.yaml:1`: verified VictoriaMetrics deployment with Prometheus fallback support.
- `tools/helm/stochology-stack/templates/neo4j.yaml:1`: verified removal of retired Neo4j workload template.
- `tools/helm/stochology-stack/templates/neodash.yaml:1`: verified removal of retired NeoDash workload template.
- `tools/helm/stochology-stack/templates/alloy.yaml:1`, `tools/helm/stochology-stack/templates/grafana.yaml:1`, `tools/helm/stochology-stack/templates/loki.yaml:1`, `tools/helm/stochology-stack/templates/postgres.yaml:1`, `tools/helm/stochology-stack/templates/query-gateway.yaml:1`, `tools/helm/stochology-stack/templates/kube-state-metrics.yaml:1`, `tools/helm/stochology-stack/templates/node-exporter.yaml:1`, `tools/helm/stochology-stack/templates/ingress.yaml:1`, `tools/helm/stochology-stack/templates/pvc.yaml:1`, `tools/helm/stochology-stack/templates/secret-db.yaml:1`, `tools/helm/stochology-stack/templates/configmap-grafana.yaml:1`, `tools/helm/stochology-stack/templates/configmap-loki.yaml:1`, `tools/helm/stochology-stack/templates/configmap-prometheus.yaml:1`, `tools/helm/stochology-stack/templates/configmap-query-gateway.yaml:1`: checked shared helper macro migration and retired service cleanup across templates.
- `tools/helm/stochology-stack/dashboards/k3s-host-optimization.json:1`, `tools/helm/stochology-stack/dashboards/lakehouse-overview.json:1`, `tools/helm/stochology-stack/dashboards/openclaw-observability.json:1`: inspected updated dashboard queries for VictoriaMetrics and consolidated PostgreSQL topology views.
- `KUBECONFIG=$HOME/.kube/config tools/helm/deploy.sh lint` -> exit `0` (`1 chart(s) linted`, `0` issues).
- `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).

## Reviewer Independence Disclosure

This review was executed by the coordinating agent under the owner's authorization in single-developer mode. No other reviewing party is credited in this artifact.
