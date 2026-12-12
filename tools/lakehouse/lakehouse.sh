#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

LAKEHOUSE_NET="${LAKEHOUSE_NET:-stochology-net}"
PG_CONTAINER="${PG_CONTAINER:-stochology-postgres}"
PG_IMAGE="${PG_IMAGE:-pgvector/pgvector:pg17}"
PG_PORT="${PG_PORT:-5432}"
PG_DB="${PG_DB:-stochology}"
PG_USER="${PG_USER:-stochology}"
PG_PASSWORD="${PG_PASSWORD:-stochology-dev}"
GRAFANA_CONTAINER="${GRAFANA_CONTAINER:-stochology-grafana}"
GRAFANA_IMAGE="${GRAFANA_IMAGE:-grafana/grafana-oss:latest}"
GRAFANA_PORT="${GRAFANA_PORT:-3000}"
NEO4J_CONTAINER="${NEO4J_CONTAINER:-stochology-neo4j}"
DATA_ROOT="${DATA_ROOT:-$REPO_ROOT/target/lakehouse}"
AUTO_SEED="${AUTO_SEED:-true}"

usage() {
  cat <<'EOF'
Usage: tools/lakehouse/lakehouse.sh <command> [args]

Manage the Stochology Medallion Lakehouse (Parquet + DuckDB + PostgreSQL/pgvector + Grafana).

Commands:
  build              Build Bronze/Silver/Gold Parquet, DuckDB catalog, and Postgres DDL/CSVs
  seed               Build Lakehouse and atomically load Silver/Gold/Meta into PostgreSQL
  up                 Start PostgreSQL + pgvector and Grafana (auto-connects Neo4j if running)
  up-all             Start Neo4j + NeoDash (tools/neo4j/neo4j.sh up) and Lakehouse stack
  down               Stop and remove Postgres + Grafana containers (preserves pgdata)
  down-all           Stop Lakehouse stack plus Neo4j + NeoDash
  reset              Run down and delete DATA_ROOT/pgdata and generated artifacts
  status             Show Lakehouse containers, network, and local Parquet/DuckDB status
  logs [postgres|grafana]
                     Show last 100 log lines (default: grafana)
  psql [file.sql]    Run a SQL file or open interactive psql in PostgreSQL
  duckdb [sql]       Run a SQL query against target/lakehouse/catalog.duckdb
  help               Show this help message

Environment overrides:
  LAKEHOUSE_NET      (default: stochology-net)
  PG_CONTAINER       (default: stochology-postgres)
  PG_IMAGE           (default: pgvector/pgvector:pg17)
  PG_PORT            (default: 5432)
  PG_DB              (default: stochology)
  PG_USER            (default: stochology)
  PG_PASSWORD        (default: stochology-dev)
  GRAFANA_CONTAINER  (default: stochology-grafana)
  GRAFANA_IMAGE      (default: grafana/grafana-oss:latest)
  GRAFANA_PORT       (default: 3000)
  NEO4J_CONTAINER    (default: stochology-neo4j)
  DATA_ROOT          (default: <repo>/target/lakehouse)
  AUTO_SEED          (default: true; set false to skip seed on up)
EOF
}

require_docker() {
  if ! command -v docker >/dev/null 2>&1; then
    echo "Error: docker CLI not found in PATH." >&2
    exit 1
  fi
  if ! docker info >/dev/null 2>&1; then
    echo "Error: Docker daemon is not reachable." >&2
    exit 1
  fi
}

container_exists() {
  docker ps -a --format '{{.Names}}' | grep -Fxq "$1"
}

container_running() {
  docker ps --format '{{.Names}}' | grep -Fxq "$1"
}

ensure_network() {
  if ! docker network ls --format '{{.Name}}' | grep -Fxq "$LAKEHOUSE_NET"; then
    docker network create "$LAKEHOUSE_NET" >/dev/null
  fi
  if container_running "$NEO4J_CONTAINER"; then
    docker network connect "$LAKEHOUSE_NET" "$NEO4J_CONTAINER" >/dev/null 2>&1 || true
  fi
}

wait_for_postgres() {
  local attempts=60
  local i
  for ((i = 1; i <= attempts; i++)); do
    if ! container_running "$PG_CONTAINER"; then
      echo "Error: container '$PG_CONTAINER' exited during startup." >&2
      docker logs --tail 40 "$PG_CONTAINER" >&2 || true
      exit 1
    fi
    if docker exec "$PG_CONTAINER" pg_isready -U "$PG_USER" -d "$PG_DB" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  echo "Error: PostgreSQL did not become ready within ${attempts}s." >&2
  exit 1
}

wait_for_grafana() {
  local attempts=45
  local i
  for ((i = 1; i <= attempts; i++)); do
    if ! container_running "$GRAFANA_CONTAINER"; then
      echo "Error: container '$GRAFANA_CONTAINER' exited during startup." >&2
      docker logs --tail 40 "$GRAFANA_CONTAINER" >&2 || true
      exit 1
    fi
    if curl -sf --noproxy '*' "http://127.0.0.1:${GRAFANA_PORT}/api/health" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  echo "Error: Grafana did not become ready within ${attempts}s." >&2
  exit 1
}

cmd_build() {
  python3 "$SCRIPT_DIR/build_lakehouse.py" --out-dir "$DATA_ROOT" "$@"
}

cmd_seed() {
  require_docker
  if ! container_running "$PG_CONTAINER"; then
    echo "Error: PostgreSQL container '$PG_CONTAINER' is not running. Run 'up' first." >&2
    exit 1
  fi
  cmd_build "$@"

  export PGPASSWORD="$PG_PASSWORD"
  docker exec -i -e PGPASSWORD "$PG_CONTAINER" psql -v ON_ERROR_STOP=1 -U "$PG_USER" -d "$PG_DB" \
    < "$DATA_ROOT/postgres/schema_postgres.sql" >/dev/null

  local csv_dir="$DATA_ROOT/postgres/csv"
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
  } | docker exec -i -e PGPASSWORD "$PG_CONTAINER" psql --single-transaction -v ON_ERROR_STOP=1 -U "$PG_USER" -d "$PG_DB" >/dev/null
  echo "Loaded Silver/Gold/Meta Lakehouse into $PG_CONTAINER ($PG_DB)."
}

cmd_up() {
  require_docker
  mkdir -p "$DATA_ROOT/pgdata" "$DATA_ROOT/grafana-data"
  ensure_network

  if container_running "$PG_CONTAINER"; then
    echo "PostgreSQL ($PG_CONTAINER) already running."
    docker network connect "$LAKEHOUSE_NET" "$PG_CONTAINER" >/dev/null 2>&1 || true
  elif container_exists "$PG_CONTAINER"; then
    echo "Starting existing PostgreSQL container ($PG_CONTAINER)..."
    docker start "$PG_CONTAINER" >/dev/null
    docker network connect "$LAKEHOUSE_NET" "$PG_CONTAINER" >/dev/null 2>&1 || true
  else
    echo "Creating PostgreSQL + pgvector container ($PG_CONTAINER)..."
    docker run -d \
      --name "$PG_CONTAINER" \
      --network "$LAKEHOUSE_NET" \
      -p "127.0.0.1:${PG_PORT}:5432" \
      -e "POSTGRES_DB=${PG_DB}" \
      -e "POSTGRES_USER=${PG_USER}" \
      -e "POSTGRES_PASSWORD=${PG_PASSWORD}" \
      -v "$DATA_ROOT/pgdata:/var/lib/postgresql/data" \
      "$PG_IMAGE" >/dev/null
  fi

  echo "Waiting for PostgreSQL readiness..."
  wait_for_postgres

  if [[ "$AUTO_SEED" == "true" ]]; then
    cmd_seed "$@"
  fi

  if container_exists "$GRAFANA_CONTAINER"; then
    docker rm -f "$GRAFANA_CONTAINER" >/dev/null
  fi

  echo "Creating Grafana container ($GRAFANA_CONTAINER)..."
  docker run -d \
    --name "$GRAFANA_CONTAINER" \
    --user "$(id -u):$(id -g)" \
    --network "$LAKEHOUSE_NET" \
    -p "127.0.0.1:${GRAFANA_PORT}:3000" \
    -e "GF_INSTALL_PLUGINS=yesoreyeram-infinity-datasource" \
    -e "GF_AUTH_ANONYMOUS_ENABLED=true" \
    -e "GF_AUTH_ANONYMOUS_ORG_ROLE=Admin" \
    -e "GF_AUTH_DISABLE_LOGIN_FORM=false" \
    -e "GF_DASHBOARDS_DEFAULT_HOME_DASHBOARD_PATH=/etc/grafana/provisioning/dashboards/json/lakehouse-overview.json" \
    -v "$SCRIPT_DIR/grafana/provisioning:/etc/grafana/provisioning:ro" \
    -v "$DATA_ROOT/grafana-data:/var/lib/grafana" \
    "$GRAFANA_IMAGE" >/dev/null

  echo "Waiting for Grafana readiness..."
  wait_for_grafana

  cat <<EOF
Ready:
  Grafana (Multi-DB) : http://127.0.0.1:${GRAFANA_PORT}
  PostgreSQL+pgvector: postgresql://${PG_USER}@127.0.0.1:${PG_PORT}/${PG_DB}
  DuckDB Catalog     : ${DATA_ROOT}/catalog.duckdb
  Parquet Layers     : ${DATA_ROOT}/{bronze,silver,gold}/
EOF
}

cmd_up_all() {
  "$REPO_ROOT/tools/neo4j/neo4j.sh" up
  cmd_up "$@"
}

cmd_down() {
  require_docker
  local removed=0
  for name in "$GRAFANA_CONTAINER" "$PG_CONTAINER"; do
    if container_exists "$name"; then
      docker rm -f "$name" >/dev/null
      echo "Removed container: $name"
      removed=1
    fi
  done
  if [[ "$removed" -eq 0 ]]; then
    echo "No Lakehouse containers to remove."
  fi
}

cmd_down_all() {
  cmd_down
  "$REPO_ROOT/tools/neo4j/neo4j.sh" down
}

cmd_reset() {
  cmd_down
  local resolved_root
  resolved_root="$(realpath -m "$DATA_ROOT" 2>/dev/null || printf '%s' "$DATA_ROOT")"
  if [[ -z "$DATA_ROOT" || "$DATA_ROOT" != /* || "$DATA_ROOT" == "." || "$DATA_ROOT" == ".." || "$DATA_ROOT" == *".."* || "$resolved_root" == "/" || "$resolved_root" == "${HOME:-/}" || "$resolved_root" == "$REPO_ROOT" ]]; then
    echo "Error: refusing to remove unsafe DATA_ROOT='$DATA_ROOT'." >&2
    exit 1
  fi
  rm -rf "$DATA_ROOT"
  echo "Cleared $DATA_ROOT."
}

cmd_status() {
  require_docker
  docker ps -a --filter "name=^(${PG_CONTAINER}|${GRAFANA_CONTAINER}|${NEO4J_CONTAINER})$" \
    --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
  echo ""
  echo "DATA_ROOT      : $DATA_ROOT"
  echo "catalog.duckdb : $([[ -f "$DATA_ROOT/catalog.duckdb" ]] && echo 'present' || echo 'absent')"
  echo "manifest.json  : $([[ -f "$DATA_ROOT/manifest.json" ]] && echo 'present' || echo 'absent')"
}

cmd_logs() {
  require_docker
  local target="${1:-grafana}"
  case "$target" in
    postgres|pg) docker logs --tail 100 "$PG_CONTAINER" ;;
    grafana) docker logs --tail 100 "$GRAFANA_CONTAINER" ;;
    *)
      echo "Error: unknown log target '$target' (expected: postgres or grafana)." >&2
      exit 1
      ;;
  esac
}

cmd_psql() {
  require_docker
  if ! container_running "$PG_CONTAINER"; then
    echo "Error: PostgreSQL container '$PG_CONTAINER' is not running. Run 'up' first." >&2
    exit 1
  fi
  export PGPASSWORD="$PG_PASSWORD"
  if [[ $# -gt 0 ]]; then
    local sql_file="$1"
    if [[ ! -f "$sql_file" ]]; then
      echo "Error: file not found: $sql_file" >&2
      exit 1
    fi
    docker exec -i -e PGPASSWORD "$PG_CONTAINER" psql -v ON_ERROR_STOP=1 -U "$PG_USER" -d "$PG_DB" < "$sql_file"
  else
    docker exec -it -e PGPASSWORD "$PG_CONTAINER" psql -U "$PG_USER" -d "$PG_DB"
  fi
}

cmd_duckdb() {
  local sql="${1:-SELECT layer, table_name, row_count, file_bytes FROM meta.build_manifest ORDER BY layer, table_name;}"
  if [[ ! -f "$DATA_ROOT/catalog.duckdb" ]]; then
    echo "Error: $DATA_ROOT/catalog.duckdb not found. Run 'build' first." >&2
    exit 1
  fi
  python3 - "$DATA_ROOT/catalog.duckdb" "$sql" <<'PY'
import sys, duckdb
con = duckdb.connect(sys.argv[1], read_only=True)
print(con.sql(sys.argv[2]))
PY
}

cmd="${1:-help}"
if [[ $# -gt 0 ]]; then
  shift
fi

case "$cmd" in
  build) cmd_build "$@" ;;
  seed) cmd_seed "$@" ;;
  up) cmd_up "$@" ;;
  up-all) cmd_up_all "$@" ;;
  down) cmd_down "$@" ;;
  down-all) cmd_down_all "$@" ;;
  reset) cmd_reset "$@" ;;
  status) cmd_status "$@" ;;
  logs) cmd_logs "$@" ;;
  psql) cmd_psql "$@" ;;
  duckdb) cmd_duckdb "$@" ;;
  help|-h|--help) usage ;;
  *)
    echo "Error: unknown command '$cmd'." >&2
    usage >&2
    exit 1
    ;;
esac
