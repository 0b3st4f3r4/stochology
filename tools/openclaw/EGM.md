# OpenClaw Bootstrap (`tools/openclaw`)

## Overview

Bootstrap utility (`bootstrap.py`) for rendering and installing OpenClaw workspace templates (`stochology-contract.md`, `workspace/policy.jsonc`, and twelve role-specific `AGENTS.md` files), merging deterministic harness/agent/plugin settings (`stochology-harness`, `stochology-membrane`) into `~/.openclaw/openclaw.json` without overwriting existing secrets, provisioning the `0o700` `run/` socket directory, launching an on-demand loopback Serena Rust LSP MCP server (`serena_mcp.sh`), and monitoring OAuth expiration and provider quota errors via `auth_watch.py`. Companion plugin package `tools/openclaw/membrane/` implements the zero-import WASM + UDS sidecar (`stoch-membrane-daemon`) Gateway membrane.

## Interface

- Constants:
  - `DEFAULT_REPO_ROOT` — repository root resolved from `parents[2]` (`[bootstrap.py:DEFAULT_REPO_ROOT]`).
  - `TEMPLATES_DIR` — path to `tools/openclaw/templates` (`[bootstrap.py:TEMPLATES_DIR]`).
  - `AGENT_WORKSPACES` — mapping of 12 agent IDs (`main`, `system-1`, `system-2`, `rust-core`, `lean-formal`, `manuscript-editor`, `edition-translator`, `formal-auditor`, `citation-auditor`, `ai-pattern-auditor`, `redteam-auditor`, `ci-custody`) to workspace directory names (`[bootstrap.py:AGENT_WORKSPACES]`).
- Functions:
  - `detect_paired_host_node() -> tuple[str, str]` — detects paired host node label and node ID (`[bootstrap.py:detect_paired_host_node]`).
  - `run_bootstrap(*, repo_root, openclaw_dir, review_root, node_label=None, node_id=None, detect_node=True, skip_config=False, dry_run=False) -> dict[str, Any]` — renders templates, merges configuration, and returns a summary dictionary (`[bootstrap.py:run_bootstrap]`).
  - `main(argv: list[str] | None = None) -> int` — CLI entrypoint (`[bootstrap.py:main]`).
- CLI flags (`[bootstrap.py:main]`):
  - `--repo-root` (`Path`, default `DEFAULT_REPO_ROOT`) (`[bootstrap.py:--repo-root]`).
  - `--openclaw-dir` (`Path`, default `OPENCLAW_DIR` env or `~/.openclaw`) (`[bootstrap.py:--openclaw-dir]`).
  - `--review-root` (`Path`, default `STOCHOLOGY_REVIEW_ROOT` env or `~/stochology-review`) (`[bootstrap.py:--review-root]`).
  - `--node-name` (default `None`) (`[bootstrap.py:--node-name]`).
  - `--node-id` (default `None`) (`[bootstrap.py:--node-id]`).
  - `--no-detect-node` (boolean flag disabling `detect_paired_host_node`) (`[bootstrap.py:--no-detect-node]`).
  - `--skip-config` (boolean flag skipping `openclaw.json` merge) (`[bootstrap.py:--skip-config]`).
  - `--dry-run` (boolean flag suppressing filesystem writes) (`[bootstrap.py:--dry-run]`).
- Serena MCP launcher (`serena_mcp.sh`):
  - Env overrides: `SERENA_MCP_HOST` (default `127.0.0.1`), `SERENA_MCP_PORT` (default `9121`), `SERENA_MCP_TRANSPORT` (default `streamable-http`), `SERENA_LOG_LEVEL` (default `WARNING`), `GIT_GUARD` (default `off`) (`[serena_mcp.sh:HOST]`, `[serena_mcp.sh:PORT]`, `[serena_mcp.sh:TRANSPORT]`).
- Auth & quota watchdog (`auth_watch.py`):
  - Constants: `REAUTH_COMMANDS`, `DEFAULT_REMIND_HOURS` (`6.0`), `DEFAULT_LOG_WINDOW_MINUTES` (`60`), `DEFAULT_INTERVAL_MINUTES` (`10`) (`[auth_watch.py:REAUTH_COMMANDS]`, `[auth_watch.py:DEFAULT_REMIND_HOURS]`).
  - Functions: `parse_models_status_json`, `fetch_models_status`, `scan_recent_log_events`, `evaluate_alerts`, `send_desktop_notification`, `reconcile_state_and_notify`, `install_systemd_user_units`, `main` (`[auth_watch.py:evaluate_alerts]`, `[auth_watch.py:reconcile_state_and_notify]`).
  - CLI flags: `--openclaw-dir`, `--remind-hours`, `--log-window-minutes`, `--interval-minutes`, `--install-systemd`, `--test-notify`, `--dry-run`, `--json` (`[auth_watch.py:main]`).

## Invariants

- `_deep_merge_preserve_secrets` deep-merges template tools (`codeMode`, `agentToAgent`, `sessions`), agents (defaults and entries), and `plugins.entries` into existing `openclaw.json` while preserving unknown local fields/secrets and explicitly removing `plugins.allow` (`[bootstrap.py:_deep_merge_preserve_secrets]`).
- `_atomic_write_text` writes UTF-8 with LF newlines to a temporary file in the target parent directory, applies explicit permissions (`0o644` for rendered markdown/policy files, `0o600` for `openclaw.json`), swaps atomically via `os.replace`, and cleans up temporary files on exit (`[bootstrap.py:_atomic_write_text]`).
- `run_bootstrap` records any remaining `{{[A-Z0-9_]+}}` tokens in `unresolved_placeholders`; `main` returns exit code `1` when `unresolved_placeholders` is non-empty (`[bootstrap.py:run_bootstrap]`, `[bootstrap.py:main]`).
- When `dry_run=True`, no files are written or backed up; when `skip_config=True`, `openclaw.json` is neither read nor modified (`[bootstrap.py:run_bootstrap]`).
- `serena_mcp.sh` runs under `set -euo pipefail`, requires `uvx` and `rust-analyzer` in `PATH`, and binds to `127.0.0.1:9121` unless overridden via `SERENA_MCP_HOST`/`SERENA_MCP_PORT` (omitting `--host`/`--port` when `SERENA_MCP_TRANSPORT=stdio`) (`[serena_mcp.sh:ARGS]`).
- `auth_watch.py` treats `oauth.status == "expiring"` with `remainingMs > 0` as normal auto-refresh headroom (never emits `REAUTH_REQUIRED`), separates `REAUTH_REQUIRED` (`critical`) from `QUOTA_EXHAUSTED` (`warning`), and deduplicates repeated alerts across `remind_hours` (`[auth_watch.py:evaluate_alerts]`, `[auth_watch.py:reconcile_state_and_notify]`).

## Side Effects

- `detect_paired_host_node` spawns subprocess `['openclaw', 'nodes', 'status', '--json']` with `timeout=6` when `openclaw` is on `PATH` (`[bootstrap.py:detect_paired_host_node]`).
- `run_bootstrap` reads template files from `TEMPLATES_DIR` and existing `openclaw.json` from `openclaw_dir` (`[bootstrap.py:run_bootstrap]`).
- `_atomic_write_text` creates parent directories and atomically writes `stochology-contract.md`, `workspace/policy.jsonc`, 12 workspace `AGENTS.md` files (`0o644`), and `openclaw.json` (`0o600`), while `run_bootstrap` ensures `openclaw_dir/run` (`0o700`) exists when `dry_run=False` (`[bootstrap.py:_atomic_write_text]`, `[bootstrap.py:run_bootstrap]`).
- `run_bootstrap` backs up existing `openclaw.json` to `openclaw.json.bak-bootstrap` via `_atomic_copy_file` (`0o600`) before overwriting when `dry_run=False` and `skip_config=False` (`[bootstrap.py:run_bootstrap]`, `[bootstrap.py:_atomic_copy_file]`).
- `main` prints a JSON summary to stdout (`[bootstrap.py:main]`).
- `serena_mcp.sh` sets `GIT_GUARD` and replaces the shell process (`exec uvx`) with `serena start-mcp-server` on the repository root (`[serena_mcp.sh:REPO_ROOT]`).
- `auth_watch.py` reads OpenClaw JSONL logs under `openclaw_dir/logs/`, executes `openclaw models status --json`, dispatches desktop notifications (`notify-send` / `osascript`), atomically updates `openclaw_dir/state/auth-watch-state.json` (`0o600`) and `auth-watch-latest.json` (`0o600`), and with `--install-systemd` atomically writes/enables `stochology-openclaw-auth-watch.{service,timer}` under `~/.config/systemd/user/` (`[auth_watch.py:install_systemd_user_units]`, `[auth_watch.py:reconcile_state_and_notify]`).

## Verification

- Run: `ruff check tools/`
- Run: `python3 -m coverage run -m unittest discover -s tools -p "test_*.py" && python3 -m coverage report`
