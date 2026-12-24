# Lightweight Docker Compose Stack & Catalog Pipeline (`tools/stack`)

## Overview

Unified Docker Compose deployment lifecycle (`compose.yaml`, `Dockerfile.gateway`, `stack.sh`), optional Grafana OSS provisioning (`grafana/`), read-only federated Query Gateway and Hub UI (`gateway/`), OpenClaw configuration/portal reconciliation (`configure_openclaw.py`), SQLite review-blackboard mirroring (`migrate_blackboard_to_pg.py`), OpenClaw operational telemetry sync (`sync_openclaw_ops.py`), federated Data Catalog generation (`build_data_catalog.py`), and shared SQLite/PostgreSQL helpers (`_common.py`). Replaces the retired `k3s`/Helm/Traefik/Loki/VictoriaMetrics stack.

## Interface

- Subdirectories:
  - [`./gateway/EGM.md`](./gateway/EGM.md) — Read-only DuckDB/PostgreSQL/SQLite federated SQL HTTP gateway (`query_gateway.py` on `:8088`) and static Hub/Catalog browser UI (`tokens.css`, `ui.css`, `i18n.js`, `ui.js`, `hub.html`, `catalog.html`, `favicon.svg`).
- Container topology (`compose.yaml`, `Dockerfile.gateway`):
  - `postgres` (`pgvector/pgvector:pg17`, `127.0.0.1:5432`, `512m` / `1.0` CPU, `restart: "no"`).
  - `query-gateway` (built from `Dockerfile.gateway` with `duckdb==1.5.5`, `pytz`, and preinstalled `postgres`/`sqlite` extensions in `/opt/duckdb-ext`, `127.0.0.1:8088`, `384m` / `1.0` CPU, `restart: "no"`).
  - `grafana` (profile `dashboards`, `grafana/grafana-oss:latest`, `127.0.0.1:3000`, `512m` / `1.0` CPU, `restart: "no"`, provisioned with `lakehouse-overview.json` and Loki-free `openclaw-observability.json`).
- Separate optional OpenClaw container topology (`compose.openclaw.yaml`, `openclaw_compose.sh`):
  - `openclaw-gateway` (`ghcr.io/openclaw/openclaw:2026.12.8`, project `stochology-openclaw`, container `stochology-openclaw`, `127.0.0.1:${OPENCLAW_PORT:-18789}:18789`, `2g` / `2.0` CPU, `restart: "no"`).
  - Runs `node /app/openclaw.mjs gateway --bind lan --port 18789 --auth token` with runtime state mounted from `OPENCLAW_RUNTIME_DIR` (`$HOST_DATA_ROOT/openclaw-docker`) and repo mounted at `/workspace/stochology`.
  - Subcommands: `up`, `down`, `status`, `logs [tail]`, `smoke`, `agent <agent_id> <model> <prompt_file> [session_id]`, `translate-file <lang> <rel_path>`, `lint`, `help`.
- Shared helpers (`_common.py`):
  - `quote_sql_ident`, `open_sqlite_readonly`, `add_pg_args`, `connect_pg`.
- Data catalog builder (`build_data_catalog.py`):
  - `AUTHORITY_RULE`, `collect_lakehouse_datasets`, `collect_postgres_ops_and_views`, `collect_review_blackboard_datasets`, `render_markdown`, `build_catalog`, `main` (no Loki/Prometheus observability collectors).
- Blackboard mirror (`migrate_blackboard_to_pg.py`):
  - `DEFAULT_SQLITE_PATH`, `map_sqlite_type_to_pg`, `read_sqlite_snapshot`, `mirror_to_postgres`, `main`.
- OpenClaw telemetry sync (`sync_openclaw_ops.py`):
  - `DEFAULT_OPENCLAW_DIR`, `SECRET_PATTERNS`, `DDL_SQL`, `collect_snapshot`, `write_to_postgres`, `main`.
- OpenClaw config & portals (`configure_openclaw.py`):
  - `ALLOWED_ORIGINS` (loopback only), `DEFAULT_PORTALS` (`stochology-grafana`, `stochology-hub`, `stochology-catalog`), `RETIRED_PORTAL_IDS` (includes `stochology-loki` and `stochology-prometheus`), `update_openclaw_config`, `update_portals_config`, `main`.
- Stack CLI (`stack.sh`):
  - Subcommands: `up [--dashboards|--all] [--with-openclaw] [--no-seed] [--embed]`, `down`, `seed [--embed]`, `status`, `logs [postgres|query-gateway|grafana]`, `psql [file.sql]`, `duckdb [sql]`, `open [hub|catalog|grafana|all]`, `bootstrap`, `lint`, `help`.

## Invariants

- Every Compose service binds strictly to `127.0.0.1`, sets `restart: "no"`, and enforces explicit `mem_limit` and `cpus`.
- `grafana` is gated behind `profiles: ["dashboards"]`, and `datasources.yml` deletes retired Neo4j/Loki/Prometheus datasources on load.
- `openclaw-observability.json` contains zero `stochology-loki` panels or Loki references.
- `stack.sh` runs under `set -euo pipefail`, defaults `LAKEHOUSE_EMBED` to `false` and `OPENCLAW_ENABLED` to `auto`, never opens the browser automatically on `up`, and preserves `HOST_DATA_ROOT` and `LAKEHOUSE_BUILD_DIR` on `down`.
- `openclaw_compose.sh` runs under `set -euo pipefail` and `umask 077`, keeps `compose.yaml` untouched, binds `compose.openclaw.yaml` strictly to `127.0.0.1` with `restart: "no"`, `mem_limit: 2g`, and `cpus: 2.0`, reads `refs.DEEPSEEK_API_KEY` from `$DSH_HOME/.credentials.yaml` directly into process env without printing or writing it into the repo, keeps `.gateway-token` and `openclaw.json` mode `0600`, rewrites bootstrap host paths to `/openclaw-home/.openclaw`, disables host-only/unavailable plugins with `plugins.allow` unset, and configures DeepSeek hybrid routing (`deepseek/deepseek-flash`, `deepseek/deepseek-v4-pro`; no retired `deepseek-chat`/`deepseek-reasoner` IDs).
- `_common.open_sqlite_readonly` enforces `mode=ro`; `migrate_blackboard_to_pg.py` enforces `PRAGMA quick_check`; `sync_openclaw_ops.py` redacts `SECRET_PATTERNS` and commits atomically; `configure_openclaw.py` keeps `plugins.allow` unset and writes `openclaw.json.pre-stack.bak`.

## Side Effects

- `stack.sh up` creates `HOST_DATA_ROOT/{postgres/pgdata,grafana/data,.empty-blackboard}` and `LAKEHOUSE_BUILD_DIR`, builds `stochology-query-gateway:local`, starts Compose containers, and optionally runs `cmd_seed`.
- `openclaw_compose.sh up` creates `OPENCLAW_RUNTIME_DIR` (`0700`), writes `.gateway-token` (`0600`), runs `tools/openclaw/bootstrap.py` targeting `/workspace/stochology`, atomically overlays `openclaw.json` (`0600`), and starts `stochology-openclaw`.
- `build_data_catalog.py` writes `<lakehouse-dir>/data-catalog.json` and `<lakehouse-dir>/DATA_CATALOG.md`.
- `migrate_blackboard_to_pg.py` replaces PostgreSQL `review.*` tables atomically inside one transaction.
- `sync_openclaw_ops.py` refreshes PostgreSQL `ops.*` telemetry tables from local `~/.openclaw` SQLite/logs.
- `configure_openclaw.py` atomically updates `~/.openclaw/openclaw.json` (`0600`) and `portals.json` (`0644`).

## Verification

- Run: `tools/stack/stack.sh lint`
- Run: `tools/stack/openclaw_compose.sh lint`
- Run: `./tools/run_tests_safe.sh -- ruff check tools/`
- Run: `./tools/run_tests_safe.sh -- bash -c 'python3 -m coverage run -m unittest discover -s tools -p "test_*.py" && python3 -m coverage report'`
