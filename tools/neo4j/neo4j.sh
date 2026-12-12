#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

NEO4J_CONTAINER="${NEO4J_CONTAINER:-stochology-neo4j}"
NEODASH_CONTAINER="${NEODASH_CONTAINER:-stochology-neodash}"
NEO4J_IMAGE="${NEO4J_IMAGE:-neo4j:5-community}"
NEODASH_IMAGE="${NEODASH_IMAGE:-neo4jlabs/neodash:latest}"
NEO4J_HTTP_PORT="${NEO4J_HTTP_PORT:-7474}"
NEO4J_BOLT_PORT="${NEO4J_BOLT_PORT:-7687}"
NEODASH_PORT="${NEODASH_PORT:-5005}"
NEO4J_USER="${NEO4J_USER:-neo4j}"
NEO4J_PASSWORD="${NEO4J_PASSWORD:-stochology-dev}"
DATA_ROOT="${DATA_ROOT:-$REPO_ROOT/target/neo4j}"
AUTO_SEED="${AUTO_SEED:-true}"
NEODASH_STANDALONE="${NEODASH_STANDALONE:-true}"
NEODASH_PATCH_PAGESIZE="${NEODASH_PATCH_PAGESIZE:-true}"
NEODASH_DASHBOARD_NAME="${NEODASH_DASHBOARD_NAME:-Stochology Knowledge Graph & Dual Atlas}"

usage() {
  cat <<'EOF'
Usage: tools/neo4j/neo4j.sh <command> [args]

Manage local Docker instances of Neo4j 5 and NeoDash for Stochology.

Commands:
  up [--atlas-only]
                     Start Neo4j, auto-seed graph + dashboard, and start NeoDash
  seed [--atlas-only] [--no-dashboard]
                     Export book-src/ data and load seed.cypher into Neo4j
  down               Stop and remove containers (preserves data in DATA_ROOT/data)
  reset              Run down and delete DATA_ROOT/data and DATA_ROOT/logs
  status             Show container status and local data/seed state
  logs [neo4j|neodash]
                     Show last 100 log lines (default: neo4j)
  shell [file.cypher]
                     Run a Cypher file or open an interactive cypher-shell
  help               Show this help message

Environment overrides:
  NEO4J_CONTAINER        (default: stochology-neo4j)
  NEODASH_CONTAINER      (default: stochology-neodash)
  NEO4J_IMAGE            (default: neo4j:5-community)
  NEODASH_IMAGE          (default: neo4jlabs/neodash:latest)
  NEO4J_HTTP_PORT        (default: 7474)
  NEO4J_BOLT_PORT        (default: 7687)
  NEODASH_PORT           (default: 5005)
  NEO4J_USER             (default: neo4j)
  NEO4J_PASSWORD         (default: stochology-dev)
  DATA_ROOT              (default: <repo>/target/neo4j)
  AUTO_SEED              (default: true; set false to skip seed on up)
  NEODASH_STANDALONE     (default: true; set false for NeoDash editor mode)
  NEODASH_PATCH_PAGESIZE (default: true; enables per-card table settings.pageSize)
  NEODASH_DASHBOARD_NAME (default: Stochology Knowledge Graph & Dual Atlas)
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

wait_for_neo4j() {
  local attempts=60
  local i
  for ((i = 1; i <= attempts; i++)); do
    if ! container_running "$NEO4J_CONTAINER"; then
      echo "Error: container '$NEO4J_CONTAINER' exited during startup." >&2
      docker logs --tail 40 "$NEO4J_CONTAINER" >&2 || true
      exit 1
    fi
    export NEO4J_USERNAME="$NEO4J_USER" NEO4J_PASSWORD="$NEO4J_PASSWORD"
    if docker exec -e NEO4J_USERNAME -e NEO4J_PASSWORD "$NEO4J_CONTAINER" cypher-shell \
      "RETURN 1;" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  echo "Error: Neo4j did not become ready within ${attempts}s." >&2
  docker logs --tail 40 "$NEO4J_CONTAINER" >&2 || true
  exit 1
}

patch_neodash_pagesize() {
  local tmp
  tmp="$(mktemp)"
  trap 'rm -f "${tmp:-}"' RETURN
  if ! docker cp "$NEODASH_CONTAINER:/usr/share/nginx/html/bundle.js" "$tmp" 2>/dev/null; then
    echo "Warning: could not copy bundle.js from $NEODASH_CONTAINER; skipping pageSize patch." >&2
    return 0
  fi
  python3 - "$tmp" <<'PY'
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
old = "pageSizeOptions:[5,10,25,50,100],initialState:{pagination:{paginationModel:{pageSize:5,pageIndex:0}}}"
new = "pageSizeOptions:[5,10,15,25,50,100],initialState:{pagination:{paginationModel:{pageSize:(e.settings&&Number(e.settings.pageSize))||5,pageIndex:0}}}"
if new in s:
    sys.exit(0)
cnt = s.count(old)
if cnt != 1:
    sys.stderr.write(f"Warning: expected 1 table pagination target in NeoDash bundle.js, found {cnt}; skipping pageSize patch.\n")
    sys.exit(0)
p.write_text(s.replace(old, new, 1), encoding="utf-8", newline="\n")
PY
  chmod 644 "$tmp"
  docker cp "$tmp" "$NEODASH_CONTAINER:/usr/share/nginx/html/bundle.js"
  rm -f "$tmp"
}

cmd_up() {
  require_docker
  mkdir -p "$DATA_ROOT/data" "$DATA_ROOT/logs"

  if container_running "$NEO4J_CONTAINER"; then
    echo "Neo4j ($NEO4J_CONTAINER) already running."
  elif container_exists "$NEO4J_CONTAINER"; then
    echo "Starting existing Neo4j container ($NEO4J_CONTAINER)..."
    docker start "$NEO4J_CONTAINER" >/dev/null
  else
    echo "Creating Neo4j container ($NEO4J_CONTAINER)..."
    docker run -d \
      --name "$NEO4J_CONTAINER" \
      -p "127.0.0.1:${NEO4J_HTTP_PORT}:7474" \
      -p "127.0.0.1:${NEO4J_BOLT_PORT}:7687" \
      -e "NEO4J_AUTH=${NEO4J_USER}/${NEO4J_PASSWORD}" \
      -v "$DATA_ROOT/data:/data" \
      -v "$DATA_ROOT/logs:/logs" \
      "$NEO4J_IMAGE" >/dev/null
  fi

  echo "Waiting for Neo4j Bolt readiness..."
  wait_for_neo4j

  if [[ "$AUTO_SEED" == "true" ]]; then
    cmd_seed "$@"
  fi

  if container_exists "$NEODASH_CONTAINER"; then
    docker rm -f "$NEODASH_CONTAINER" >/dev/null
  fi

  local neodash_env=(
    -e "NGINX_PORT=5005"
    -e "ssoEnabled=false"
  )
  local mode_note="editor mode (Load Dashboard -> From Neo4j -> ${NEODASH_DASHBOARD_NAME})"
  if [[ "$NEODASH_STANDALONE" == "true" ]]; then
    neodash_env+=(
      -e "standalone=true"
      -e "standaloneProtocol=bolt"
      -e "standaloneHost=127.0.0.1"
      -e "standalonePort=${NEO4J_BOLT_PORT}"
      -e "standaloneDatabase=neo4j"
      -e "standaloneUsername=${NEO4J_USER}"
      -e "standalonePassword=${NEO4J_PASSWORD}"
      -e "standaloneDashboardName=${NEODASH_DASHBOARD_NAME}"
      -e "standaloneDashboardDatabase=neo4j"
    )
    mode_note="standalone auto-loaded (${NEODASH_DASHBOARD_NAME})"
  fi

  echo "Creating NeoDash container ($NEODASH_CONTAINER)..."
  docker run -d \
    --name "$NEODASH_CONTAINER" \
    -p "127.0.0.1:${NEODASH_PORT}:5005" \
    "${neodash_env[@]}" \
    "$NEODASH_IMAGE" >/dev/null

  if [[ "$NEODASH_PATCH_PAGESIZE" == "true" ]]; then
    patch_neodash_pagesize
  fi

  cat <<EOF
Ready:
  NeoDash       : http://127.0.0.1:${NEODASH_PORT} (${mode_note})
  Neo4j Browser : http://127.0.0.1:${NEO4J_HTTP_PORT}
  Neo4j Bolt    : bolt://127.0.0.1:${NEO4J_BOLT_PORT}
  Neo4j User    : ${NEO4J_USER}
EOF
}

cmd_seed() {
  require_docker
  if ! container_running "$NEO4J_CONTAINER"; then
    echo "Error: Neo4j container '$NEO4J_CONTAINER' is not running. Run 'up' first." >&2
    exit 1
  fi
  python3 "$SCRIPT_DIR/export_neo4j.py" --out-dir "$DATA_ROOT" "$@"
  export NEO4J_USERNAME="$NEO4J_USER" NEO4J_PASSWORD="$NEO4J_PASSWORD"
  docker exec -i -e NEO4J_USERNAME -e NEO4J_PASSWORD "$NEO4J_CONTAINER" cypher-shell \
    --fail-fast < "$DATA_ROOT/seed.cypher"
  echo "Loaded seed into $NEO4J_CONTAINER from $DATA_ROOT/seed.cypher."
}

cmd_down() {
  require_docker
  local removed=0
  for name in "$NEODASH_CONTAINER" "$NEO4J_CONTAINER"; do
    if container_exists "$name"; then
      docker rm -f "$name" >/dev/null
      echo "Removed container: $name"
      removed=1
    fi
  done
  if [[ "$removed" -eq 0 ]]; then
    echo "No containers to remove."
  fi
}

cmd_reset() {
  cmd_down
  local resolved_root
  resolved_root="$(realpath -m "$DATA_ROOT" 2>/dev/null || printf '%s' "$DATA_ROOT")"
  if [[ -z "$DATA_ROOT" || "$DATA_ROOT" != /* || "$DATA_ROOT" == "." || "$DATA_ROOT" == ".." || "$DATA_ROOT" == *".."* || "$resolved_root" == "/" || "$resolved_root" == "${HOME:-/}" || "$resolved_root" == "$REPO_ROOT" ]]; then
    echo "Error: refusing to remove unsafe DATA_ROOT='$DATA_ROOT'." >&2
    exit 1
  fi
  rm -rf "$DATA_ROOT/data" "$DATA_ROOT/logs"
  echo "Cleared $DATA_ROOT/data and $DATA_ROOT/logs."
}

cmd_status() {
  require_docker
  docker ps -a --filter "name=^(${NEO4J_CONTAINER}|${NEODASH_CONTAINER})$" \
    --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
  echo ""
  echo "DATA_ROOT   : $DATA_ROOT"
  echo "data dir    : $([[ -d "$DATA_ROOT/data" ]] && echo 'present' || echo 'absent')"
  echo "seed.cypher : $([[ -f "$DATA_ROOT/seed.cypher" ]] && echo 'present' || echo 'absent')"
}

cmd_logs() {
  require_docker
  local target="${1:-neo4j}"
  case "$target" in
    neo4j) docker logs --tail 100 "$NEO4J_CONTAINER" ;;
    neodash) docker logs --tail 100 "$NEODASH_CONTAINER" ;;
    *)
      echo "Error: unknown log target '$target' (expected: neo4j or neodash)." >&2
      exit 1
      ;;
  esac
}

cmd_shell() {
  require_docker
  if ! container_running "$NEO4J_CONTAINER"; then
    echo "Error: Neo4j container '$NEO4J_CONTAINER' is not running. Run 'up' first." >&2
    exit 1
  fi
  export NEO4J_USERNAME="$NEO4J_USER" NEO4J_PASSWORD="$NEO4J_PASSWORD"
  if [[ $# -gt 0 ]]; then
    local cypher_file="$1"
    if [[ ! -f "$cypher_file" ]]; then
      echo "Error: file not found: $cypher_file" >&2
      exit 1
    fi
    docker exec -i -e NEO4J_USERNAME -e NEO4J_PASSWORD "$NEO4J_CONTAINER" cypher-shell \
      --fail-fast < "$cypher_file"
  else
    docker exec -it -e NEO4J_USERNAME -e NEO4J_PASSWORD "$NEO4J_CONTAINER" cypher-shell
  fi
}

cmd="${1:-help}"
if [[ $# -gt 0 ]]; then
  shift
fi

case "$cmd" in
  up) cmd_up "$@" ;;
  seed) cmd_seed "$@" ;;
  down) cmd_down "$@" ;;
  reset) cmd_reset "$@" ;;
  status) cmd_status "$@" ;;
  logs) cmd_logs "$@" ;;
  shell) cmd_shell "$@" ;;
  help|-h|--help) usage ;;
  *)
    echo "Error: unknown command '$cmd'." >&2
    usage >&2
    exit 1
    ;;
esac
