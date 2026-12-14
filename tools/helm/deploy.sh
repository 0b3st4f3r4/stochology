#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
CHART_DIR="$SCRIPT_DIR/stochology-stack"
source "$REPO_ROOT/tools/lib/postgres_load_stream.sh"

export KUBECONFIG="${KUBECONFIG:-$HOME/.kube/config}"

HOST_OS="$(uname -s)"
HOST_UID="$(id -u)"
HOST_GID="$(id -g)"

RELEASE="${RELEASE:-stochology-stack}"
NAMESPACE="${NAMESPACE:-stochology}"
if [[ "$HOST_OS" == "Darwin" ]]; then
  HOST_DATA_ROOT="${HOST_DATA_ROOT:-$HOME/Library/Application Support/stochology-stack}"
else
  HOST_DATA_ROOT="${HOST_DATA_ROOT:-${XDG_DATA_HOME:-$HOME/.local/share}/stochology-stack}"
fi
LAKEHOUSE_BUILD_DIR="${LAKEHOUSE_BUILD_DIR:-$REPO_ROOT/target/lakehouse}"
DOCUMENTS_ROOT="${DOCUMENTS_ROOT:-$(dirname "$REPO_ROOT")}"
STOCHOLOGY_REVIEW_ROOT="${STOCHOLOGY_REVIEW_ROOT:-$HOME/stochology-review}"
PG_DB="${PG_DB:-stochology}"
PG_USER="${PG_USER:-stochology}"
PG_PASSWORD="${PG_PASSWORD:-stochology-dev}"
AUTO_SEED="${AUTO_SEED:-true}"
LAKEHOUSE_EMBED="${LAKEHOUSE_EMBED:-true}"
SKIP_BACKUP="${SKIP_BACKUP:-false}"
CONNECT_HOST_NODE="${CONNECT_HOST_NODE:-true}"
OPEN_BROWSER="${OPEN_BROWSER:-true}"
OPEN_BROWSER_MODE="${OPEN_BROWSER_MODE:-hub}"

usage() {
  cat <<'EOF'
Usage: tools/helm/deploy.sh <command> [args]

Manage the unified Stochology k3s Helm stack (PostgreSQL 17/pgvector, DuckDB/Parquet Medallion + graph.* views,
VictoriaMetrics, Loki, Alloy, Grafana, Query Gateway, and OpenClaw 2026.12.8):

Commands:
  bootstrap          Render portable OpenClaw templates into ~/.openclaw without touching secrets
  up                 Perform clean local cutover, deploy Helm release, seed DBs, wait for active HTTP services, and open the Hub
  seed               Rebuild & load Lakehouse (silver/gold/meta), Blackboard PG mirror, OpenClaw ops.*, and Data Catalog
  open [hub|all]     Open the Stochology Services Hub (default) or active service URLs in the system default browser
  status             Show pods, services, ingress, host ports, and openclaw-node host service status
  logs [component]   Show last 100 log lines (postgres|loki|alloy|grafana|prometheus|node-exporter|kube-state-metrics|query-gateway|openclaw; default: openclaw)
  down               Uninstall Helm release (preserves all hostPath data under HOST_DATA_ROOT and ~/.openclaw)
  lint               Run helm lint and render templates in hostPath, PVC, and macOS modes
  help               Show this help message

Environment overrides:
  KUBECONFIG         (default: $HOME/.kube/config)
  RELEASE            (default: stochology-stack)
  NAMESPACE          (default: stochology)
  HOST_DATA_ROOT     (default: $HOME/.local/share/stochology-stack)
  AUTO_SEED          (default: true)
  LAKEHOUSE_EMBED    (default: true; pass --embed to build_lakehouse.py during seed)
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
    "$HOST_DATA_ROOT/postgres/pgdata" \
    "$HOST_DATA_ROOT/grafana/data" \
    "$HOST_DATA_ROOT/loki/data" \
    "$HOST_DATA_ROOT/alloy/data" \
    "$HOST_DATA_ROOT/prometheus/data" \
    "$HOST_DATA_ROOT/prometheus/vmdata" \
    "$HOST_DATA_ROOT/query-gateway/duckdb-ext" \
    "$LAKEHOUSE_BUILD_DIR" \
    "$HOME/.openclaw/logs" \
    "$HOME/.cache/openclaw" \
    "$HOME/.config/openclaw"
}

deploy_exists() {
  kubectl -n "$NAMESPACE" get deploy "$1" >/dev/null 2>&1
}

stop_docker_standalone() {
  if ! command -v docker >/dev/null 2>&1 || ! docker info >/dev/null 2>&1; then
    return 0
  fi
  local name
  for name in stochology-grafana stochology-postgres; do
    if docker ps -a --format '{{.Names}}' | grep -Fxq "$name"; then
      echo "Stopping standalone Docker container: $name"
      docker rm -f "$name" >/dev/null
    fi
  done
}

port_18789_listening() {
  if command -v ss >/dev/null 2>&1; then
    ss -tulpn 2>/dev/null | grep -qE ':18789\b'
  elif command -v lsof >/dev/null 2>&1; then
    lsof -nP -iTCP:18789 -sTCP:LISTEN >/dev/null 2>&1
  else
    return 1
  fi
}

cutover_local_openclaw() {
  # On macOS, OpenClaw Gateway + Host Node stay native on the host (values-macos.yaml disables the pod).
  if [[ "$HOST_OS" == "Darwin" ]]; then
    return 0
  fi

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
  if command -v systemctl >/dev/null 2>&1 && systemctl --user is-active --quiet openclaw-gateway.service 2>/dev/null; then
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

  if command -v systemctl >/dev/null 2>&1 && systemctl --user is-enabled --quiet openclaw-gateway.service 2>/dev/null; then
    echo "Disabling host openclaw-gateway.service..."
    systemctl --user disable openclaw-gateway.service >/dev/null 2>&1 || true
  fi

  if [[ "$k3s_openclaw_running" != "true" ]]; then
    local i
    for ((i = 1; i <= 20; i++)); do
      if ! port_18789_listening; then
        break
      fi
      sleep 1
    done
    if port_18789_listening; then
      echo "Error: port 18789 is still occupied on host before k3s deployment." >&2
      exit 1
    fi
    echo "Verified port 18789 is free for k3s OpenClaw cutover."
  fi
}

sync_openclaw_env_secret() {
  kubectl create namespace "$NAMESPACE" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
  local merged_env
  merged_env="$(mktemp /tmp/openclaw-env.XXXXXX)"
  chmod 600 "$merged_env"

  local sources_desc
  sources_desc="$(
    python3 - "$merged_env" "$HOME/.openclaw/gateway.systemd.env" "$HOME/.openclaw/xai.env" <<'PY'
import sys
from pathlib import Path

out_path = Path(sys.argv[1])
merged: dict[str, str] = {}
used_files: list[str] = []

for raw_file in sys.argv[2:]:
    fp = Path(raw_file)
    if not fp.is_file():
        continue
    file_had_entries = False
    for raw_line in fp.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if not key or not val.strip():
            continue
        merged[key] = val
        file_had_entries = True
    if file_had_entries:
        used_files.append(fp.name)

out_path.write_text("".join(f"{k}={v}\n" for k, v in merged.items()), encoding="utf-8")
print(", ".join(used_files))
PY
  )"

  if [[ -s "$merged_env" ]]; then
    kubectl create secret generic openclaw-env \
      --namespace "$NAMESPACE" \
      --from-env-file="$merged_env" \
      --dry-run=client -o yaml | kubectl apply -f - >/dev/null
    rm -f "$merged_env"
    echo "Synced [${sources_desc}] into Kubernetes Secret $NAMESPACE/openclaw-env."
  else
    rm -f "$merged_env"
    echo "Note: no non-empty OpenClaw env entries found; skipping openclaw-env Secret sync."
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

wait_for_metrics() {
  local attempts="${1:-30}"
  local i
  for ((i = 1; i <= attempts; i++)); do
    if curl -sf --noproxy '*' "http://127.0.0.1:9090/health" >/dev/null 2>&1 \
      || curl -sf --noproxy '*' "http://127.0.0.1:9090/-/ready" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  echo "Error: Metrics TSDB (http://127.0.0.1:9090) did not become ready within ${attempts}s." >&2
  return 1
}

wait_for_all_services() {
  if deploy_exists "stochology-openclaw"; then
    wait_for_http "OpenClaw gateway" "http://127.0.0.1:18789/healthz" 45
  fi
  if deploy_exists "stochology-grafana"; then
    wait_for_http "Grafana" "http://127.0.0.1:3000/api/health" 45
  fi
  if deploy_exists "stochology-loki"; then
    wait_for_http "Loki" "http://127.0.0.1:3100/ready" 30
  fi
  if deploy_exists "stochology-prometheus"; then
    wait_for_metrics 30
  fi
  if deploy_exists "stochology-query-gateway"; then
    wait_for_http "Services Hub & Data Catalog" "http://127.0.0.1:8088/health" 45
  fi
}

open_url() {
  local url="$1"
  if [[ "$HOST_OS" == "Darwin" ]]; then
    if command -v open >/dev/null 2>&1; then
      nohup open "$url" >/dev/null 2>&1 &
      return 0
    fi
    return 1
  fi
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
  return 1
}

cmd_open() {
  local mode="${1:-$OPEN_BROWSER_MODE}"
  local urls=()
  case "$mode" in
    hub)
      urls=("http://127.0.0.1:8088/")
      ;;
    all)
      urls=(
        "http://127.0.0.1:8088/"
        "http://127.0.0.1:3000/"
        "http://127.0.0.1:18789/"
        "http://127.0.0.1:8088/catalog"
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
  helm template "$RELEASE" "$CHART_DIR" -f "$CHART_DIR/values-macos.yaml" >/dev/null
  echo "Helm chart lint & template checks passed (hostPath + pvc + macOS)."
}

cmd_bootstrap() {
  python3 "$REPO_ROOT/tools/openclaw/bootstrap.py" "$@"
}

cmd_seed() {
  require_tools
  echo "Building Medallion Lakehouse artifacts..."
  local lh_args=(--out-dir "$LAKEHOUSE_BUILD_DIR")
  if [[ "$LAKEHOUSE_EMBED" == "true" ]]; then
    lh_args+=(--embed)
  fi
  python3 "$REPO_ROOT/tools/lakehouse/build_lakehouse.py" "${lh_args[@]}"

  if deploy_exists "stochology-postgres"; then
    echo "Loading Silver/Gold/Meta into PostgreSQL ($NAMESPACE/deploy/stochology-postgres)..."
    kubectl -n "$NAMESPACE" exec -i deploy/stochology-postgres -c postgres -- \
      sh -c 'PGPASSWORD="${POSTGRES_PASSWORD:-}" exec psql -v ON_ERROR_STOP=1 -U "$1" -d "$2"' _ "$PG_USER" "$PG_DB" \
      < "$LAKEHOUSE_BUILD_DIR/postgres/schema_postgres.sql" >/dev/null

    emit_postgres_copy_stream "$LAKEHOUSE_BUILD_DIR/postgres" \
      | kubectl -n "$NAMESPACE" exec -i deploy/stochology-postgres -c postgres -- \
      sh -c 'PGPASSWORD="${POSTGRES_PASSWORD:-}" exec psql --single-transaction -v ON_ERROR_STOP=1 -U "$1" -d "$2"' _ "$PG_USER" "$PG_DB" >/dev/null
    echo "Loaded Silver/Gold/Meta Lakehouse tables into PostgreSQL."

    local review_db="${STOCHOLOGY_REVIEW_ROOT:-$HOME/stochology-review}/blackboard/book_review.sqlite"
    if [[ -f "$review_db" && -f "$SCRIPT_DIR/migrate_blackboard_to_pg.py" ]]; then
      echo "Mirroring Review Blackboard SQLite -> PostgreSQL review.*..."
      PGPASSWORD="$PG_PASSWORD" python3 "$SCRIPT_DIR/migrate_blackboard_to_pg.py" \
        --sqlite-path "$review_db" \
        --pg-host 127.0.0.1 \
        --pg-port 5432 \
        --pg-db "$PG_DB" \
        --pg-user "$PG_USER" || echo "Warning: Review Blackboard mirror skipped due to non-fatal error." >&2
    fi

    echo "Syncing OpenClaw operational telemetry into PostgreSQL ops.*..."
    PGPASSWORD="$PG_PASSWORD" python3 "$SCRIPT_DIR/sync_openclaw_ops.py" \
      --pg-host 127.0.0.1 \
      --pg-port 5432 \
      --pg-db "$PG_DB" \
      --pg-user "$PG_USER"
  fi

  local loki_cat_url=""
  if deploy_exists "stochology-loki"; then
    loki_cat_url="http://127.0.0.1:3100"
  fi
  local prom_cat_url=""
  if deploy_exists "stochology-prometheus"; then
    prom_cat_url="http://127.0.0.1:9090"
  fi

  echo "Generating complete Stochology Data Catalog (JSON + Markdown)..."
  PGPASSWORD="$PG_PASSWORD" \
    python3 "$SCRIPT_DIR/build_data_catalog.py" \
    --lakehouse-dir "$LAKEHOUSE_BUILD_DIR" \
    --pg-host 127.0.0.1 \
    --pg-port 5432 \
    --pg-db "$PG_DB" \
    --pg-user "$PG_USER" \
    --loki-url "$loki_cat_url" \
    --prometheus-url "$prom_cat_url"
}

cmd_up() {
  local helm_args=("$@")

  require_tools
  prepare_host_dirs
  cutover_local_openclaw

  echo "Updating ~/.openclaw/openclaw.json and ~/.openclaw/portals.json..."
  python3 "$SCRIPT_DIR/configure_openclaw.py"

  stop_docker_standalone
  sync_openclaw_env_secret
  cmd_lint

  local mount_review="false"
  if [[ -d "$STOCHOLOGY_REVIEW_ROOT" ]]; then
    mount_review="true"
  fi
  local mount_blackboard="false"
  if [[ -f "$STOCHOLOGY_REVIEW_ROOT/blackboard/book_review.sqlite" ]]; then
    mount_blackboard="true"
  fi

  local os_values_args=()
  if [[ "$HOST_OS" == "Darwin" ]]; then
    os_values_args+=(-f "$CHART_DIR/values-macos.yaml")
  fi

  echo "Deploying Helm release '$RELEASE' into namespace '$NAMESPACE' (OS=$HOST_OS, uid=$HOST_UID, gid=$HOST_GID)..."
  helm upgrade --install "$RELEASE" "$CHART_DIR" \
    --namespace "$NAMESPACE" \
    --create-namespace \
    ${os_values_args[@]+"${os_values_args[@]}"} \
    --set "persistence.hostDataRoot=$HOST_DATA_ROOT" \
    --set "runAs.uid=$HOST_UID" \
    --set "runAs.gid=$HOST_GID" \
    --set "hostPaths.homeDir=$HOME" \
    --set "hostPaths.openclawState=$HOME/.openclaw" \
    --set "hostPaths.openclawLogs=$HOME/.openclaw/logs" \
    --set "hostPaths.openclawCache=$HOME/.cache/openclaw" \
    --set "hostPaths.openclawConfig=$HOME/.config/openclaw" \
    --set "hostPaths.stochologyReview=$STOCHOLOGY_REVIEW_ROOT" \
    --set "hostPaths.reviewBlackboard=$STOCHOLOGY_REVIEW_ROOT/blackboard" \
    --set "hostPaths.documents=$DOCUMENTS_ROOT" \
    --set "hostPaths.lakehouse=$LAKEHOUSE_BUILD_DIR" \
    --set "openclaw.mountStochologyReview=$mount_review" \
    --set "queryGateway.mountReviewBlackboard=$mount_blackboard" \
    --set "postgres.database=$PG_DB" \
    --set "postgres.user=$PG_USER" \
    --set "postgres.password=$PG_PASSWORD" \
    ${helm_args[@]+"${helm_args[@]}"} \
    --wait \
    --timeout 8m

  if [[ "$AUTO_SEED" == "true" ]]; then
    cmd_seed
  fi

  echo "Waiting for all stack HTTP endpoints..."
  wait_for_all_services

  if [[ "$CONNECT_HOST_NODE" == "true" ]]; then
    if [[ "$HOST_OS" == "Darwin" ]]; then
      if command -v openclaw >/dev/null 2>&1; then
        echo "Starting native macOS OpenClaw gateway & node..."
        openclaw gateway start >/dev/null 2>&1 || true
        openclaw node start >/dev/null 2>&1 || true
      fi
    elif command -v systemctl >/dev/null 2>&1; then
      echo "Starting & enabling host openclaw-node.service..."
      systemctl --user reset-failed openclaw-node.service >/dev/null 2>&1 || true
      systemctl --user enable openclaw-node.service >/dev/null 2>&1 || true
      systemctl --user restart openclaw-node.service
    fi
  fi

  cat <<EOF

Stochology k3s stack is Ready:
  Services Hub       : http://127.0.0.1:8088         (Ingress: http://catalog.stochology.local)
  OpenClaw Gateway   : http://127.0.0.1:18789        (Ingress: http://openclaw.stochology.local)
  Data Catalog & SQL : http://127.0.0.1:8088/catalog (Ingress: http://catalog.stochology.local/catalog)
  Grafana (Multi-DB) : http://127.0.0.1:3000     (Ingress: http://grafana.stochology.local)
  Metrics (VM/Prom)  : http://127.0.0.1:9090     (Ingress: http://prometheus.stochology.local)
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
  if [[ "$HOST_OS" == "Darwin" ]]; then
    echo "macOS native OpenClaw host status:"
    openclaw gateway status 2>/dev/null || true
    openclaw node status 2>/dev/null || true
  elif command -v systemctl >/dev/null 2>&1; then
    echo "Systemd user units:"
    echo "  openclaw-gateway.service : $(systemctl --user is-active openclaw-gateway.service 2>/dev/null || true) (enabled: $(systemctl --user is-enabled openclaw-gateway.service 2>/dev/null || true))"
    echo "  openclaw-node.service    : $(systemctl --user is-active openclaw-node.service 2>/dev/null || true) (enabled: $(systemctl --user is-enabled openclaw-node.service 2>/dev/null || true))"
  fi
  echo ""
  echo "Persistent host root: $HOST_DATA_ROOT"
}

cmd_logs() {
  require_tools
  local comp="${1:-openclaw}"
  local dep
  case "$comp" in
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
  if [[ "$HOST_OS" == "Darwin" ]]; then
    openclaw node stop >/dev/null 2>&1 || true
  elif command -v systemctl >/dev/null 2>&1 && systemctl --user is-active --quiet openclaw-node.service 2>/dev/null; then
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
  bootstrap) cmd_bootstrap "$@" ;;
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
