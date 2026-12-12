#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
CHART_DIR="$SCRIPT_DIR/stochology-stack"

export KUBECONFIG="${KUBECONFIG:-$HOME/.kube/config}"

RELEASE="${RELEASE:-stochology-stack}"
NAMESPACE="${NAMESPACE:-stochology}"
HOST_DATA_ROOT="${HOST_DATA_ROOT:-$HOME/.local/share/stochology-stack}"
LAKEHOUSE_BUILD_DIR="${LAKEHOUSE_BUILD_DIR:-$REPO_ROOT/target/lakehouse}"
NEO4J_BUILD_DIR="${NEO4J_BUILD_DIR:-$REPO_ROOT/target/neo4j}"
PG_DB="${PG_DB:-stochology}"
PG_USER="${PG_USER:-stochology}"
PG_PASSWORD="${PG_PASSWORD:-stochology-dev}"
NEO4J_USER="${NEO4J_USER:-neo4j}"
NEO4J_PASSWORD="${NEO4J_PASSWORD:-stochology-dev}"
AUTO_SEED="${AUTO_SEED:-true}"
SKIP_BACKUP="${SKIP_BACKUP:-false}"
CONNECT_HOST_NODE="${CONNECT_HOST_NODE:-true}"
OPEN_BROWSER="${OPEN_BROWSER:-true}"
OPEN_BROWSER_MODE="${OPEN_BROWSER_MODE:-hub}"

usage() {
  cat <<'EOF'
Usage: tools/helm/deploy.sh <command> [args]

Manage the unified Stochology k3s Helm stack:
  Neo4j 5 + NeoDash + PostgreSQL 17/pgvector + Loki + Alloy + Prometheus + Node Exporter +
  kube-state-metrics + Grafana + Federated Query Gateway / Data Catalog & Hub + OpenClaw 2026.12.8

Commands:
  up [--sync-dashboards]
                     Perform clean local cutover, deploy Helm release, seed DBs, wait for all HTTP services, and open the Hub
                     (--sync-dashboards copies updated lakehouse-overview.json into chart dashboards/)
  seed               Rebuild & load Lakehouse (silver/gold/meta), Neo4j graph + NeoDash, OpenClaw ops.*, and Data Catalog
  open [hub|all]     Open the Stochology Services Hub (default) or all service URLs in the system default browser
  status             Show pods, services, ingress, host ports, and openclaw-node systemd status
  logs [component]   Show last 100 log lines (neo4j|neodash|postgres|loki|alloy|grafana|prometheus|node-exporter|kube-state-metrics|query-gateway|openclaw; default: openclaw)
  down               Uninstall Helm release (preserves all hostPath data under HOST_DATA_ROOT and ~/.openclaw)
  lint               Run helm lint and render templates in both hostPath and PVC modes
  help               Show this help message

Environment overrides:
  KUBECONFIG         (default: $HOME/.kube/config)
  RELEASE            (default: stochology-stack)
  NAMESPACE          (default: stochology)
  HOST_DATA_ROOT     (default: $HOME/.local/share/stochology-stack)
  AUTO_SEED          (default: true)
  SKIP_BACKUP        (default: false)
  CONNECT_HOST_NODE  (default: true)
  OPEN_BROWSER       (default: true; set false to skip launching browser on up)
  OPEN_BROWSER_MODE  (default: hub; set 'all' to open every primary UI tab)
EOF
}

require_tools() {
  local tool
  for tool in kubectl helm python3 curl; do
    if ! command -v "$tool" >/dev/null 2>&1; then
      echo "Error: required CLI '$tool' not found in PATH." >&2
      exit 1
    fi
  done
  if [[ ! -r "$KUBECONFIG" ]]; then
    echo "Error: KUBECONFIG '$KUBECONFIG' is not readable." >&2
    exit 1
  fi
  if ! kubectl get nodes >/dev/null 2>&1; then
    echo "Error: Kubernetes cluster is not reachable with KUBECONFIG=$KUBECONFIG." >&2
    exit 1
  fi
}

prepare_host_dirs() {
  mkdir -p \
    "$HOST_DATA_ROOT/neo4j/data" \
    "$HOST_DATA_ROOT/neo4j/logs" \
    "$HOST_DATA_ROOT/postgres/pgdata" \
    "$HOST_DATA_ROOT/grafana/data" \
    "$HOST_DATA_ROOT/loki/data" \
    "$HOST_DATA_ROOT/alloy/data" \
    "$HOST_DATA_ROOT/prometheus/data" \
    "$HOST_DATA_ROOT/query-gateway/duckdb-ext" \
    "$LAKEHOUSE_BUILD_DIR" \
    "$HOME/.openclaw/logs" \
    "$HOME/.cache/openclaw" \
    "$HOME/.config/openclaw"
}

sync_lakehouse_dashboard() {
  local src="$REPO_ROOT/tools/lakehouse/grafana/provisioning/dashboards/json/lakehouse-overview.json"
  local dst="$CHART_DIR/dashboards/lakehouse-overview.json"
  if [[ -f "$src" ]] && ! cmp -s "$src" "$dst" 2>/dev/null; then
    cp "$src" "$dst"
    echo "Synced updated lakehouse-overview.json into Helm chart."
  fi
}

stop_docker_standalone() {
  if ! command -v docker >/dev/null 2>&1 || ! docker info >/dev/null 2>&1; then
    return 0
  fi
  local name
  for name in stochology-grafana stochology-postgres stochology-neodash stochology-neo4j; do
    if docker ps -a --format '{{.Names}}' | grep -Fxq "$name"; then
      echo "Stopping standalone Docker container: $name"
      docker rm -f "$name" >/dev/null
    fi
  done
}

cutover_local_openclaw() {
  # Wait for any terminating release pods to finish exiting before inspecting live pods or port 18789.
  local term_pods
  term_pods="$(kubectl -n "$NAMESPACE" get pods -l "app.kubernetes.io/instance=$RELEASE" \
    -o jsonpath='{range .items[?(@.metadata.deletionTimestamp)]}{.metadata.name}{"\n"}{end}' 2>/dev/null || true)"
  if [[ -n "$term_pods" ]]; then
    echo "Waiting for terminating pods in namespace '$NAMESPACE' to exit..."
    kubectl -n "$NAMESPACE" wait --for=delete pod -l "app.kubernetes.io/instance=$RELEASE" --timeout=90s >/dev/null 2>&1 || true
  fi

  local k3s_openclaw_running="false"
  if kubectl -n "$NAMESPACE" get pods -l app.kubernetes.io/name=openclaw \
    -o jsonpath='{range .items[*]}{.status.phase}:{.metadata.deletionTimestamp}{"\n"}{end}' 2>/dev/null | grep -qx 'Running:'; then
    k3s_openclaw_running="true"
  fi

  local host_gw_active="false"
  if systemctl --user is-active --quiet openclaw-gateway.service 2>/dev/null; then
    host_gw_active="true"
  fi

  if [[ "$host_gw_active" == "true" ]]; then
    if [[ "$SKIP_BACKUP" != "true" ]] && command -v openclaw >/dev/null 2>&1; then
      echo "Creating OpenClaw backup before cutover..."
      mkdir -p "$HOST_DATA_ROOT/backups"
      (cd "$HOST_DATA_ROOT/backups" && openclaw backup create)
    fi

    echo "Stopping host openclaw-node.service..."
    if command -v openclaw >/dev/null 2>&1; then
      openclaw node stop >/dev/null 2>&1 || true
    fi
    systemctl --user stop openclaw-node.service >/dev/null 2>&1 || true

    echo "Stopping host OpenClaw gateway cleanly (--force)..."
    if command -v openclaw >/dev/null 2>&1; then
      openclaw gateway stop --force || true
    fi
    systemctl --user stop openclaw-gateway.service >/dev/null 2>&1 || true
  fi

  if systemctl --user is-enabled --quiet openclaw-gateway.service 2>/dev/null; then
    echo "Disabling host openclaw-gateway.service..."
    systemctl --user disable openclaw-gateway.service >/dev/null 2>&1 || true
  fi

  if [[ "$k3s_openclaw_running" != "true" ]]; then
    local i
    for ((i = 1; i <= 20; i++)); do
      if ! ss -tulpn 2>/dev/null | grep -qE ':18789\b'; then
        break
      fi
      sleep 1
    done
    if ss -tulpn 2>/dev/null | grep -qE ':18789\b'; then
      echo "Error: port 18789 is still occupied on host before k3s deployment:" >&2
      ss -tulpn 2>/dev/null | grep -E ':18789\b' >&2 || true
      exit 1
    fi
    echo "Verified port 18789 is free for k3s OpenClaw cutover."
  fi
}

sync_openclaw_env_secret() {
  kubectl create namespace "$NAMESPACE" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
  local env_file="$HOME/.openclaw/gateway.systemd.env"
  if [[ -f "$env_file" ]]; then
    kubectl create secret generic openclaw-env \
      --namespace "$NAMESPACE" \
      --from-env-file="$env_file" \
      --dry-run=client -o yaml | kubectl apply -f - >/dev/null
    echo "Synced $env_file into Kubernetes Secret $NAMESPACE/openclaw-env."
  else
    echo "Note: $env_file not found; skipping openclaw-env Secret sync."
  fi
}

wait_for_http() {
  local label="$1"
  local url="$2"
  local attempts="${3:-60}"
  local i
  for ((i = 1; i <= attempts; i++)); do
    if curl -sf --noproxy '*' "$url" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  echo "Error: $label ($url) did not respond with HTTP 200 within ${attempts}s." >&2
  return 1
}

wait_for_all_services() {
  wait_for_http "OpenClaw gateway" "http://127.0.0.1:18789/healthz" 45
  wait_for_http "Grafana" "http://127.0.0.1:3000/api/health" 45
  wait_for_http "NeoDash" "http://127.0.0.1:5005/" 30
  wait_for_http "Neo4j" "http://127.0.0.1:7474/" 30
  wait_for_http "Loki" "http://127.0.0.1:3100/ready" 30
  wait_for_http "Prometheus" "http://127.0.0.1:9090/-/ready" 30
  wait_for_http "Services Hub & Data Catalog" "http://127.0.0.1:8088/health" 45
}

open_url() {
  local url="$1"
  if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then
    return 1
  fi
  if command -v xdg-open >/dev/null 2>&1; then
    nohup xdg-open "$url" >/dev/null 2>&1 &
    return 0
  fi
  if command -v gio >/dev/null 2>&1; then
    nohup gio open "$url" >/dev/null 2>&1 &
    return 0
  fi
  if command -v open >/dev/null 2>&1; then
    nohup open "$url" >/dev/null 2>&1 &
    return 0
  fi
  return 1
}

cmd_open() {
  local mode="${1:-$OPEN_BROWSER_MODE}"
  local urls=()
  case "$mode" in
    hub)
      urls=("http://127.0.0.1:8088/hub")
      ;;
    all)
      urls=(
        "http://127.0.0.1:8088/hub"
        "http://127.0.0.1:3000/"
        "http://127.0.0.1:5005/"
        "http://127.0.0.1:18789/"
        "http://127.0.0.1:8088/"
        "http://127.0.0.1:7474/browser/"
        "http://127.0.0.1:9090/targets"
      )
      ;;
    *)
      echo "Error: unknown open mode '$mode' (expected: hub or all)." >&2
      return 1
      ;;
  esac
  local launched=0
  for url in "${urls[@]}"; do
    if open_url "$url"; then
      echo "Opened in default browser: $url"
      launched=1
    else
      echo "No graphical browser session/opener detected; open manually: $url"
    fi
  done
  if [[ "$launched" -eq 1 ]]; then
    sleep 0.5
  fi
}

cmd_lint() {
  helm lint "$CHART_DIR"
  helm template "$RELEASE" "$CHART_DIR" >/dev/null
  helm template "$RELEASE" "$CHART_DIR" --set persistence.mode=pvc >/dev/null
  echo "Helm chart lint & template checks passed (hostPath + pvc)."
}

cmd_seed() {
  require_tools
  echo "Building Medallion Lakehouse artifacts..."
  python3 "$REPO_ROOT/tools/lakehouse/build_lakehouse.py" --out-dir "$LAKEHOUSE_BUILD_DIR"

  echo "Loading Silver/Gold/Meta into PostgreSQL ($NAMESPACE/deploy/stochology-postgres)..."
  kubectl -n "$NAMESPACE" exec -i deploy/stochology-postgres -c postgres -- \
    sh -c 'PGPASSWORD="${POSTGRES_PASSWORD:-}" exec psql -v ON_ERROR_STOP=1 -U "$1" -d "$2"' _ "$PG_USER" "$PG_DB" \
    < "$LAKEHOUSE_BUILD_DIR/postgres/schema_postgres.sql" >/dev/null

  local csv_dir="$LAKEHOUSE_BUILD_DIR/postgres/csv"
  local tables=(
    "silver.chapters" "silver.orders" "silver.guard_sites" "silver.entry_doors"
    "silver.entry_door_orders" "silver.edges_g1" "silver.edges_j73" "silver.sources"
    "silver.claims" "silver.glossary" "silver.symbols" "silver.theorems"
    "silver.theorem_chapters" "silver.chunks"
    "gold.leontief_orders" "gold.stratum_regime_mart" "gold.entry_door_mart"
    "gold.manuscript_parts_mart" "gold.bibliographic_decades_mart"
    "gold.top_sources_mart" "gold.audit_gates_mart"
    "meta.build_manifest"
  )

  {
    local trunc_list=""
    local fq schema tbl csv_file cols quoted_cols c
    for fq in "${tables[@]}"; do
      schema="${fq%%.*}"
      tbl="${fq#*.}"
      trunc_list+="${trunc_list:+, }\"${schema}\".\"${tbl}\""
    done
    printf 'TRUNCATE TABLE %s;\n' "$trunc_list"
    for fq in "${tables[@]}"; do
      schema="${fq%%.*}"
      tbl="${fq#*.}"
      csv_file="$csv_dir/${schema}__${tbl}.csv"
      cols="$(head -n 1 "$csv_file" | tr -d '\r')"
      quoted_cols=""
      IFS=',' read -ra col_arr <<< "$cols"
      for c in "${col_arr[@]}"; do
        c="${c#\"}"
        c="${c%\"}"
        quoted_cols+="${quoted_cols:+,}\"${c//\"/\"\"}\""
      done
      printf '\\copy "%s"."%s" (%s) FROM STDIN WITH (FORMAT csv, HEADER true)\n' "$schema" "$tbl" "$quoted_cols"
      cat "$csv_file"
      if [[ -s "$csv_file" && -n "$(tail -c 1 "$csv_file" | tr -d '\n')" ]]; then
        printf '\n'
      fi
      printf '\\.\n'
    done
  } | kubectl -n "$NAMESPACE" exec -i deploy/stochology-postgres -c postgres -- \
    sh -c 'PGPASSWORD="${POSTGRES_PASSWORD:-}" exec psql --single-transaction -v ON_ERROR_STOP=1 -U "$1" -d "$2"' _ "$PG_USER" "$PG_DB" >/dev/null
  echo "Loaded Silver/Gold/Meta Lakehouse tables into PostgreSQL."

  echo "Exporting & loading Neo4j Knowledge Graph + NeoDash dashboard..."
  python3 "$REPO_ROOT/tools/neo4j/export_neo4j.py" --out-dir "$NEO4J_BUILD_DIR"
  kubectl -n "$NAMESPACE" exec -i deploy/stochology-neo4j -- \
    sh -c 'NEO4J_USERNAME="${NEO4J_AUTH%%/*}" NEO4J_PASSWORD="${NEO4J_AUTH#*/}" exec cypher-shell --fail-fast' \
    < "$NEO4J_BUILD_DIR/seed.cypher"
  echo "Loaded Neo4j graph + NeoDash dashboard."

  echo "Syncing OpenClaw operational telemetry into PostgreSQL ops.*..."
  PGPASSWORD="$PG_PASSWORD" PG_PASSWORD="$PG_PASSWORD" python3 "$SCRIPT_DIR/sync_openclaw_ops.py" \
    --pg-host 127.0.0.1 \
    --pg-port 5432 \
    --pg-db "$PG_DB" \
    --pg-user "$PG_USER"

  echo "Generating complete Stochology Data Catalog (JSON + Markdown)..."
  PGPASSWORD="$PG_PASSWORD" PG_PASSWORD="$PG_PASSWORD" NEO4J_PASSWORD="$NEO4J_PASSWORD" \
    python3 "$SCRIPT_DIR/build_data_catalog.py" \
    --lakehouse-dir "$LAKEHOUSE_BUILD_DIR" \
    --pg-host 127.0.0.1 \
    --pg-port 5432 \
    --pg-db "$PG_DB" \
    --pg-user "$PG_USER" \
    --neo4j-url "http://127.0.0.1:7474/db/neo4j/query/v2" \
    --neo4j-user "$NEO4J_USER" \
    --loki-url "http://127.0.0.1:3100" \
    --prometheus-url "http://127.0.0.1:9090"
}

cmd_up() {
  local sync_dashboards="false"
  local helm_args=()
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --sync-dashboards)
        sync_dashboards="true"
        shift
        ;;
      *)
        helm_args+=("$1")
        shift
        ;;
    esac
  done

  require_tools
  if [[ "$sync_dashboards" == "true" ]]; then
    sync_lakehouse_dashboard
  fi
  prepare_host_dirs
  cutover_local_openclaw

  echo "Updating ~/.openclaw/openclaw.json and ~/.openclaw/portals.json..."
  python3 "$SCRIPT_DIR/configure_openclaw.py"

  stop_docker_standalone
  sync_openclaw_env_secret
  cmd_lint

  echo "Deploying Helm release '$RELEASE' into namespace '$NAMESPACE'..."
  helm upgrade --install "$RELEASE" "$CHART_DIR" \
    --namespace "$NAMESPACE" \
    --create-namespace \
    --set "persistence.hostDataRoot=$HOST_DATA_ROOT" \
    --set "hostPaths.lakehouse=$LAKEHOUSE_BUILD_DIR" \
    --set "postgres.database=$PG_DB" \
    --set "postgres.user=$PG_USER" \
    --set "postgres.password=$PG_PASSWORD" \
    --set "neo4j.user=$NEO4J_USER" \
    --set "neo4j.password=$NEO4J_PASSWORD" \
    ${helm_args[@]+"${helm_args[@]}"} \
    --wait \
    --timeout 8m

  if [[ "$AUTO_SEED" == "true" ]]; then
    cmd_seed
  fi

  echo "Waiting for all stack HTTP endpoints..."
  wait_for_all_services

  if [[ "$CONNECT_HOST_NODE" == "true" ]]; then
    echo "Starting & enabling host openclaw-node.service..."
    systemctl --user reset-failed openclaw-node.service >/dev/null 2>&1 || true
    systemctl --user enable openclaw-node.service >/dev/null 2>&1 || true
    systemctl --user restart openclaw-node.service
  fi

  cat <<EOF

Stochology k3s stack is Ready:
  Services Hub       : http://127.0.0.1:8088/hub (Ingress: http://catalog.stochology.local/hub)
  OpenClaw Gateway   : http://127.0.0.1:18789    (Ingress: http://openclaw.stochology.local)
  Data Catalog & SQL : http://127.0.0.1:8088     (Ingress: http://catalog.stochology.local)
  Grafana (Multi-DB) : http://127.0.0.1:3000     (Ingress: http://grafana.stochology.local)
  Prometheus (k3s)   : http://127.0.0.1:9090     (Ingress: http://prometheus.stochology.local)
  NeoDash (Atlas)    : http://127.0.0.1:5005     (Ingress: http://neodash.stochology.local)
  Neo4j 5 Browser    : http://127.0.0.1:7474     (Bolt: bolt://127.0.0.1:7687)
  PostgreSQL+pgvector: postgresql://${PG_USER}@127.0.0.1:5432/${PG_DB}
  Grafana Loki       : http://127.0.0.1:3100/ready
  Persistent Data    : ${HOST_DATA_ROOT}
EOF

  if [[ "$OPEN_BROWSER" == "true" ]]; then
    cmd_open "$OPEN_BROWSER_MODE"
  fi
}

cmd_status() {
  require_tools
  kubectl -n "$NAMESPACE" get pods,svc,ingress -o wide
  echo ""
  echo "Systemd user units:"
  echo "  openclaw-gateway.service : $(systemctl --user is-active openclaw-gateway.service 2>/dev/null || true) (enabled: $(systemctl --user is-enabled openclaw-gateway.service 2>/dev/null || true))"
  echo "  openclaw-node.service    : $(systemctl --user is-active openclaw-node.service 2>/dev/null || true) (enabled: $(systemctl --user is-enabled openclaw-node.service 2>/dev/null || true))"
  echo ""
  echo "Persistent host root: $HOST_DATA_ROOT"
}

cmd_logs() {
  require_tools
  local comp="${1:-openclaw}"
  local dep
  case "$comp" in
    neo4j) dep="stochology-neo4j" ;;
    neodash) dep="stochology-neodash" ;;
    postgres|pg) dep="stochology-postgres" ;;
    loki) dep="stochology-loki" ;;
    alloy) dep="stochology-alloy" ;;
    grafana) dep="stochology-grafana" ;;
    prometheus|prom) dep="stochology-prometheus" ;;
    node-exporter) dep="stochology-node-exporter" ;;
    kube-state-metrics|ksm) dep="stochology-kube-state-metrics" ;;
    query-gateway|catalog) dep="stochology-query-gateway" ;;
    openclaw|gw) dep="stochology-openclaw" ;;
    *)
      echo "Error: unknown component '$comp'." >&2
      usage >&2
      exit 1
      ;;
  esac
  kubectl -n "$NAMESPACE" logs --tail=100 "deploy/$dep"
}

cmd_down() {
  require_tools
  if systemctl --user is-active --quiet openclaw-node.service 2>/dev/null; then
    echo "Stopping host openclaw-node.service before uninstall..."
    systemctl --user stop openclaw-node.service >/dev/null 2>&1 || true
  fi
  if helm -n "$NAMESPACE" status "$RELEASE" >/dev/null 2>&1; then
    helm -n "$NAMESPACE" uninstall "$RELEASE" --wait
    kubectl -n "$NAMESPACE" wait --for=delete pod -l "app.kubernetes.io/instance=$RELEASE" --timeout=90s >/dev/null 2>&1 || true
    echo "Uninstalled Helm release '$RELEASE'. Persistent data preserved in $HOST_DATA_ROOT and ~/.openclaw."
  else
    echo "Helm release '$RELEASE' is not installed in namespace '$NAMESPACE'."
  fi
}

cmd="${1:-help}"
if [[ $# -gt 0 ]]; then
  shift
fi

case "$cmd" in
  up) cmd_up "$@" ;;
  seed) cmd_seed "$@" ;;
  open) cmd_open "$@" ;;
  status) cmd_status "$@" ;;
  logs) cmd_logs "$@" ;;
  down) cmd_down "$@" ;;
  lint) cmd_lint "$@" ;;
  help|-h|--help) usage ;;
  *)
    echo "Error: unknown command '$cmd'." >&2
    usage >&2
    exit 1
    ;;
esac
