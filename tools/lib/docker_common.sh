#!/usr/bin/env bash
# Shared Docker lifecycle and path-safety helpers for standalone tools/ wrappers.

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

assert_safe_data_root() {
  local data_root="$1"
  local repo_root="$2"
  local resolved_root
  resolved_root="$(realpath -m "$data_root" 2>/dev/null || printf '%s' "$data_root")"
  if [[ -z "$data_root" || "$data_root" != /* || "$data_root" == "." || "$data_root" == ".." || "$data_root" == *".."* || "$resolved_root" == "/" || "$resolved_root" == "${HOME:-/}" || "$resolved_root" == "$repo_root" ]]; then
    echo "Error: refusing to remove unsafe DATA_ROOT='$data_root'." >&2
    exit 1
  fi
}
