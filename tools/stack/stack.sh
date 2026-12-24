#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
COMPOSE_FILE="$SCRIPT_DIR/compose.yaml"
PROJECT_NAME="${COMPOSE_PROJECT_NAME:-stochology}"
source "$REPO_ROOT/tools/lib/docker_common.sh"
source "$REPO_ROOT/tools/lib/postgres_load_stream.sh"

HOST_OS="$(uname -s)"
HOST_UID="$(id -u)"
HOST_GID="$(id -g)"

if [[ "$HOST_OS" == "Darwin" ]]; then
  HOST_DATA_ROOT="${HOST_DATA_ROOT:-$HOME/Library/Application Support/stochology-stack}"
else
  HOST_DATA_ROOT="${HOST_DATA_ROOT:-${XDG_DATA_HOME:-$HOME/.local/share}/stochology-stack}"
fi
LAKEHOUSE_BUILD_DIR="${LAKEHOUSE_BUILD_DIR:-$REPO_ROOT/target/lakehouse}"
STOCHOLOGY_REVIEW_ROOT="${STOCHOLOGY_REVIEW_ROOT:-$HOME/stochology-review}"
PG_CONTAINER="${PG_CONTAINER:-stochology-postgres}"
PG_PORT="${PG_PORT:-5432}"
PG_DB="${PG_DB:-stochology}"
PG_USER="${PG_USER:-stochology}"
PG_PASSWORD="${PG_PASSWORD:-stochology-dev}"
GATEWAY_PORT="${GATEWAY_PORT:-8088}"
GRAFANA_PORT="${GRAFANA_PORT:-3000}"
AUTO_SEED="${AUTO_SEED:-true}"
LAKEHOUSE_EMBED="${LAKEHOUSE_EMBED:-false}"
OPENCLAW_ENABLED="${OPENCLAW_ENABLED:-auto}"
GRAFANA_ENABLED="${GRAFANA_ENABLED:-false}"

usage() {
  cat <<'EOF'
Usage: tools/stack/stack.sh <command> [args]

Manage the lightweight Stochology Docker Compose stack (PostgreSQL 17 + pgvector,
DuckDB/Parquet Medallion + graph.* views, Federated Query Gateway & Services Hub,
optional Grafana dashboards, and optional native host OpenClaw integration):

Commands:
  up [--dashboards|--all] [--with-openclaw] [--no-seed] [--embed]
                       Start core services (postgres + query-gateway); add Grafana with --dashboards/--all
  down                 Stop and remove Compose containers (preserves HOST_DATA_ROOT and LAKEHOUSE_BUILD_DIR)
  seed [--embed]       Rebuild DuckDB/Parquet Lakehouse, load PostgreSQL silver/gold/meta,
                       mirror optional review.* and ops.*, and regenerate Data Catalog
  status               Show Compose services, local Lakehouse files, optional OpenClaw status, and paths
  logs [service]       Show last 100 log lines (postgres|query-gateway|grafana; default: query-gateway)
  psql [file.sql]      Run a SQL file or open interactive psql in stochology-postgres
  duckdb [sql]         Run a read-only SQL query against LAKEHOUSE_BUILD_DIR/catalog.duckdb
  open [hub|catalog|grafana|all]
                       Open stack UIs in the system default browser (default: hub)
  bootstrap [args...]  Render portable OpenClaw templates and reconcile local portals/origins
  lint                 Validate shell syntax, YAML, JSON dashboards, and Compose config (when installed)
  help                 Show this help message

Environment overrides:
  HOST_DATA_ROOT         (Linux: ${XDG_DATA_HOME:-$HOME/.local/share}/stochology-stack)
  LAKEHOUSE_BUILD_DIR    (default: <repo>/target/lakehouse)
  STOCHOLOGY_REVIEW_ROOT (default: $HOME/stochology-review)
  PG_PORT                (default: 5432)
  PG_DB                  (default: stochology)
  PG_USER                (default: stochology)
  PG_PASSWORD            (default: stochology-dev)
  GATEWAY_PORT           (default: 8088)
  GRAFANA_PORT           (default: 3000)
  AUTO_SEED              (default: true)
  LAKEHOUSE_EMBED        (default: false; pass --embed or true for silver.chunks embeddings)
  OPENCLAW_ENABLED       (default: auto; true|false|auto)
  GRAFANA_ENABLED        (default: false; set true with --dashboards/--all)
EOF
}

require_compose() {
  require_docker
  if ! docker compose version >/dev/null 2>&1; then
    echo "Error: 'docker compose' plugin is not available." >&2
    if [[ "$HOST_OS" == "Darwin" ]]; then
      echo "Hint: install or update OrbStack, Colima, or Docker Desktop with Compose v2." >&2
    else
      if [[ -L "$HOME/.docker/cli-plugins/docker-compose" && ! -e "$HOME/.docker/cli-plugins/docker-compose" ]]; then
        echo "Hint: remove broken symlink '$HOME/.docker/cli-plugins/docker-compose' first." >&2
      fi
      echo "Hint: install Compose v2 via: sudo apt-get install -y docker-compose-v2" >&2
    fi
    exit 1
  fi
}

prepare_dirs() {
  mkdir -p \
    "$HOST_DATA_ROOT/postgres/pgdata" \
    "$HOST_DATA_ROOT/grafana/data" \
    "$HOST_DATA_ROOT/.empty-blackboard" \
    "$LAKEHOUSE_BUILD_DIR"
}

resolve_openclaw_enabled() {
  case "${OPENCLAW_ENABLED,,}" in
    true|1|yes|on) echo "true" ;;
    false|0|no|off) echo "false" ;;
    auto)
      if [[ -f "$HOME/.openclaw/openclaw.json" ]] \
        || curl -sf --noproxy '*' "http://127.0.0.1:18789/healthz" >/dev/null 2>&1; then
        echo "true"
      else
        echo "false"
      fi
      ;;
    *)
      echo "Error: invalid OPENCLAW_ENABLED='$OPENCLAW_ENABLED' (expected: auto, true, or false)." >&2
      exit 1
      ;;
  esac
}

export_compose_env() {
  local bb_mount="$STOCHOLOGY_REVIEW_ROOT/blackboard"
  if [[ ! -d "$bb_mount" ]]; then
    bb_mount="$HOST_DATA_ROOT/.empty-blackboard"
  fi
  export HOST_DATA_ROOT
  export HOST_UID
  export HOST_GID
  export LAKEHOUSE_BUILD_DIR
  export REVIEW_BLACKBOARD_MOUNT="$bb_mount"
  export PG_PORT PG_DB PG_USER PG_PASSWORD
  export GATEWAY_PORT GRAFANA_PORT
  export GRAFANA_ENABLED
  export OPENCLAW_ENABLED="$(resolve_openclaw_enabled)"
}

compose_cmd() {
  docker compose -f "$COMPOSE_FILE" --project-name "$PROJECT_NAME" "$@"
}

wait_for_http() {
  local label="$1"
  local url="$2"
  local attempts="${3:-45}"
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
  local mode="${1:-hub}"
  local urls=()
  case "$mode" in
    hub)
      urls=("http://127.0.0.1:${GATEWAY_PORT}/")
      ;;
    catalog)
      urls=("http://127.0.0.1:${GATEWAY_PORT}/catalog")
      ;;
    grafana)
      urls=("http://127.0.0.1:${GRAFANA_PORT}/")
      ;;
    all)
      urls=(
        "http://127.0.0.1:${GATEWAY_PORT}/"
        "http://127.0.0.1:${GATEWAY_PORT}/catalog"
        "http://127.0.0.1:${GRAFANA_PORT}/"
      )
      ;;
    *)
      echo "Error: unknown open mode '$mode' (expected: hub, catalog, grafana, or all)." >&2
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

cmd_bootstrap() {
  python3 "$REPO_ROOT/tools/openclaw/bootstrap.py" "$@"
  if [[ -f "$HOME/.openclaw/openclaw.json" ]]; then
    python3 "$SCRIPT_DIR/configure_openclaw.py"
  fi
}

cmd_seed() {
  local embed="$LAKEHOUSE_EMBED"
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --embed) embed="true" ;;
      --no-embed) embed="false" ;;
      *)
        echo "Error: unknown seed option '$1'." >&2
        exit 1
        ;;
    esac
    shift
  done

  echo "Building Medallion Lakehouse artifacts..."
  local lh_args=(--out-dir "$LAKEHOUSE_BUILD_DIR")
  if [[ "$embed" == "true" ]]; then
    lh_args+=(--embed)
  fi
  python3 "$REPO_ROOT/tools/lakehouse/build_lakehouse.py" "${lh_args[@]}"

  local pg_live="false"
  if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1 && container_running "$PG_CONTAINER"; then
    pg_live="true"
  fi

  if [[ "$pg_live" == "true" ]]; then
    echo "Loading Silver/Gold/Meta into PostgreSQL ($PG_CONTAINER)..."
    docker exec -i -e "PGPASSWORD=$PG_PASSWORD" "$PG_CONTAINER" \
      psql -v ON_ERROR_STOP=1 -U "$PG_USER" -d "$PG_DB" \
      < "$LAKEHOUSE_BUILD_DIR/postgres/schema_postgres.sql" >/dev/null

    emit_postgres_copy_stream "$LAKEHOUSE_BUILD_DIR/postgres" \
      | docker exec -i -e "PGPASSWORD=$PG_PASSWORD" "$PG_CONTAINER" \
      psql --single-transaction -v ON_ERROR_STOP=1 -U "$PG_USER" -d "$PG_DB" >/dev/null
    echo "Loaded Silver/Gold/Meta Lakehouse tables into PostgreSQL."

    local review_db="$STOCHOLOGY_REVIEW_ROOT/blackboard/book_review.sqlite"
    if [[ -f "$review_db" ]]; then
      echo "Mirroring Review Blackboard SQLite -> PostgreSQL review.*..."
      PGPASSWORD="$PG_PASSWORD" python3 "$SCRIPT_DIR/migrate_blackboard_to_pg.py" \
        --sqlite-path "$review_db" \
        --pg-host 127.0.0.1 \
        --pg-port "$PG_PORT" \
        --pg-db "$PG_DB" \
        --pg-user "$PG_USER" || echo "Warning: Review Blackboard mirror skipped due to non-fatal error." >&2
    fi

    if [[ -f "$HOME/.openclaw/openclaw.json" ]]; then
      echo "Syncing OpenClaw operational telemetry into PostgreSQL ops.*..."
      PGPASSWORD="$PG_PASSWORD" python3 "$SCRIPT_DIR/sync_openclaw_ops.py" \
        --pg-host 127.0.0.1 \
        --pg-port "$PG_PORT" \
        --pg-db "$PG_DB" \
        --pg-user "$PG_USER" || echo "Warning: OpenClaw ops sync skipped due to non-fatal error." >&2
    fi
  else
    echo "Note: PostgreSQL container '$PG_CONTAINER' is not running; skipped PostgreSQL load/mirror."
  fi

  echo "Generating complete Stochology Data Catalog (JSON + Markdown)..."
  PGPASSWORD="$PG_PASSWORD" python3 "$SCRIPT_DIR/build_data_catalog.py" \
    --lakehouse-dir "$LAKEHOUSE_BUILD_DIR" \
    --review-db "$STOCHOLOGY_REVIEW_ROOT/blackboard/book_review.sqlite" \
    --pg-host 127.0.0.1 \
    --pg-port "$PG_PORT" \
    --pg-db "$PG_DB" \
    --pg-user "$PG_USER"
}

cmd_up() {
  local with_dashboards="false"
  local do_seed="$AUTO_SEED"
  local seed_args=()

  while [[ $# -gt 0 ]]; do
    case "$1" in
      --dashboards|--all) with_dashboards="true" ;;
      --with-openclaw) OPENCLAW_ENABLED="true" ;;
      --no-seed) do_seed="false" ;;
      --embed) seed_args+=(--embed) ;;
      *)
        echo "Error: unknown up option '$1'." >&2
        usage >&2
        exit 1
        ;;
    esac
    shift
  done

  require_compose
  prepare_dirs
  if [[ "$with_dashboards" == "true" ]]; then
    GRAFANA_ENABLED="true"
  fi
  export_compose_env

  local profile_args=()
  if [[ "$with_dashboards" == "true" ]]; then
    profile_args+=(--profile dashboards)
  fi

  echo "Starting Stochology Compose stack (dashboards=$with_dashboards, openclaw=$OPENCLAW_ENABLED)..."
  compose_cmd ${profile_args[@]+"${profile_args[@]}"} up -d --build

  if [[ "$do_seed" == "true" ]]; then
    cmd_seed ${seed_args[@]+"${seed_args[@]}"}
  fi

  echo "Waiting for HTTP endpoints..."
  wait_for_http "Services Hub & Data Catalog" "http://127.0.0.1:${GATEWAY_PORT}/health" 45
  if [[ "$with_dashboards" == "true" ]]; then
    wait_for_http "Grafana" "http://127.0.0.1:${GRAFANA_PORT}/api/health" 60
  fi

  cat <<EOF

Stochology stack is Ready:
  Services Hub       : http://127.0.0.1:${GATEWAY_PORT}/
  Data Catalog & SQL : http://127.0.0.1:${GATEWAY_PORT}/catalog
  PostgreSQL+pgvector: postgresql://${PG_USER}@127.0.0.1:${PG_PORT}/${PG_DB}
EOF
  if [[ "$with_dashboards" == "true" ]]; then
    echo "  Grafana (Multi-DB) : http://127.0.0.1:${GRAFANA_PORT}/"
  fi
  if [[ "$OPENCLAW_ENABLED" == "true" ]]; then
    echo "  OpenClaw (native)  : http://127.0.0.1:18789/"
  fi
  cat <<EOF
  Persistent Data    : ${HOST_DATA_ROOT}
  Lakehouse Build    : ${LAKEHOUSE_BUILD_DIR}
  Open UI manually   : tools/stack/stack.sh open
EOF
}

cmd_down() {
  require_compose
  export_compose_env
  compose_cmd --profile dashboards down
  echo "Stopped Compose stack. Persistent data preserved in $HOST_DATA_ROOT and $LAKEHOUSE_BUILD_DIR."
}

cmd_status() {
  if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
    export_compose_env
    compose_cmd --profile dashboards ps
  elif command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
    echo "Note: 'docker compose' plugin is unavailable; showing running containers directly:"
    docker ps -a --filter "name=^stochology-" --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
  else
    echo "Docker daemon is not reachable."
  fi
  echo ""
  echo "HOST_DATA_ROOT     : $HOST_DATA_ROOT"
  echo "LAKEHOUSE_BUILD_DIR: $LAKEHOUSE_BUILD_DIR"
  echo "catalog.duckdb     : $([[ -f "$LAKEHOUSE_BUILD_DIR/catalog.duckdb" ]] && echo 'present' || echo 'absent')"
  echo "data-catalog.json  : $([[ -f "$LAKEHOUSE_BUILD_DIR/data-catalog.json" ]] && echo 'present' || echo 'absent')"
  if command -v openclaw >/dev/null 2>&1; then
    echo ""
    echo "OpenClaw (native):"
    openclaw gateway status 2>/dev/null || true
  fi
}

cmd_logs() {
  require_compose
  export_compose_env
  local svc="${1:-query-gateway}"
  case "$svc" in
    postgres|pg) svc="postgres" ;;
    query-gateway|gateway|catalog) svc="query-gateway" ;;
    grafana) svc="grafana" ;;
    *)
      echo "Error: unknown service '$svc' (expected: postgres, query-gateway, or grafana)." >&2
      usage >&2
      exit 1
      ;;
  esac
  compose_cmd --profile dashboards logs --tail=100 "$svc"
}

cmd_psql() {
  require_docker
  if ! container_running "$PG_CONTAINER"; then
    echo "Error: PostgreSQL container '$PG_CONTAINER' is not running. Run 'tools/stack/stack.sh up' first." >&2
    exit 1
  fi
  if [[ $# -gt 0 ]]; then
    local sql_file="$1"
    if [[ ! -f "$sql_file" ]]; then
      echo "Error: file not found: $sql_file" >&2
      exit 1
    fi
    docker exec -i -e "PGPASSWORD=$PG_PASSWORD" "$PG_CONTAINER" \
      psql -v ON_ERROR_STOP=1 -U "$PG_USER" -d "$PG_DB" < "$sql_file"
  else
    docker exec -it -e "PGPASSWORD=$PG_PASSWORD" "$PG_CONTAINER" \
      psql -U "$PG_USER" -d "$PG_DB"
  fi
}

cmd_duckdb() {
  local sql="${1:-SELECT layer, table_name, row_count, file_bytes FROM meta.build_manifest ORDER BY layer, table_name;}"
  if [[ ! -f "$LAKEHOUSE_BUILD_DIR/catalog.duckdb" ]]; then
    echo "Error: $LAKEHOUSE_BUILD_DIR/catalog.duckdb not found. Run 'tools/stack/stack.sh seed' first." >&2
    exit 1
  fi
  python3 - "$LAKEHOUSE_BUILD_DIR/catalog.duckdb" "$sql" <<'PY'
import sys, duckdb
con = duckdb.connect(sys.argv[1], read_only=True)
print(con.sql(sys.argv[2]))
PY
}

cmd_lint() {
  bash -n "$0"
  python3 - "$SCRIPT_DIR" <<'PY'
import json
import sys
from pathlib import Path
import yaml

root = Path(sys.argv[1])
yaml_files = [root / "compose.yaml", *sorted((root / "grafana" / "provisioning").rglob("*.yml"))]
for yf in yaml_files:
    data = yaml.safe_load(yf.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit(f"Invalid YAML root in {yf}")

json_files = sorted((root / "grafana" / "dashboards").glob("*.json"))
if not json_files:
    raise SystemExit("No Grafana dashboard JSON files found.")
for jf in json_files:
    data = json.loads(jf.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit(f"Invalid JSON root in {jf}")
    raw = jf.read_text(encoding="utf-8")
    if "stochology-loki" in raw:
        raise SystemExit(f"Retired Loki datasource found in {jf}")

print(f"Validated {len(yaml_files)} YAML files and {len(json_files)} JSON dashboards.")
PY
  if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
    HOST_DATA_ROOT="$HOST_DATA_ROOT" \
    HOST_UID="$HOST_UID" \
    HOST_GID="$HOST_GID" \
    LAKEHOUSE_BUILD_DIR="$LAKEHOUSE_BUILD_DIR" \
    REVIEW_BLACKBOARD_MOUNT="$HOST_DATA_ROOT" \
    GRAFANA_ENABLED="true" \
    OPENCLAW_ENABLED="false" \
      docker compose -f "$COMPOSE_FILE" --project-name "$PROJECT_NAME" --profile dashboards config -q
    echo "Docker Compose config validation passed."
  else
    echo "Note: 'docker compose' plugin not installed; skipped 'docker compose config -q'."
  fi
  echo "Stack lint passed."
}

cmd="${1:-help}"
if [[ $# -gt 0 ]]; then
  shift
fi

case "$cmd" in
  up) cmd_up "$@" ;;
  down) cmd_down "$@" ;;
  seed) cmd_seed "$@" ;;
  status) cmd_status "$@" ;;
  logs) cmd_logs "$@" ;;
  psql) cmd_psql "$@" ;;
  duckdb) cmd_duckdb "$@" ;;
  open) cmd_open "$@" ;;
  bootstrap) cmd_bootstrap "$@" ;;
  lint) cmd_lint "$@" ;;
  help|-h|--help) usage ;;
  *)
    echo "Error: unknown command '$cmd'." >&2
    usage >&2
    exit 1
    ;;
esac
