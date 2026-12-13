#!/usr/bin/env bash
# Portable on-demand Serena MCP server (Rust LSP via rust-analyzer) for Stochology.
# Runs on the host (Linux or macOS) and binds strictly to 127.0.0.1 so both local
# CLI tools and hostNetwork OpenClaw pods can connect without external exposure.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

HOST="${SERENA_MCP_HOST:-127.0.0.1}"
PORT="${SERENA_MCP_PORT:-9121}"
TRANSPORT="${SERENA_MCP_TRANSPORT:-streamable-http}"
LOG_LEVEL="${SERENA_LOG_LEVEL:-WARNING}"

if ! command -v uvx >/dev/null 2>&1; then
  echo "ERROR: 'uvx' not found in PATH. Install uv (https://docs.astral.sh/uv/) first." >&2
  exit 1
fi
if ! command -v rust-analyzer >/dev/null 2>&1; then
  echo "ERROR: 'rust-analyzer' not found in PATH. Run 'rustup component add rust-analyzer'." >&2
  exit 1
fi

ARGS=(
  --from "git+https://github.com/oraios/serena"
  serena start-mcp-server
  --project "${REPO_ROOT}"
  --language-backend LSP
  --transport "${TRANSPORT}"
  --headless
  --open-web-dashboard False
  --enable-web-dashboard False
  --log-level "${LOG_LEVEL}"
)

if [[ "${TRANSPORT}" != "stdio" ]]; then
  ARGS+=(--host "${HOST}" --port "${PORT}")
fi

# uv's git+ cache checkout runs git reset --hard inside its isolated cache dir.
export GIT_GUARD="${GIT_GUARD:-off}"
exec uvx "${ARGS[@]}" "$@"
