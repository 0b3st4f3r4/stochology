# Helm Deployment, OpenClaw Configuration & Catalog Pipeline (`tools/helm`)

## Overview

End-to-end k3s/Helm deployment lifecycle (`deploy.sh`), OpenClaw configuration/portal reconciliation (`configure_openclaw.py`), SQLite review-blackboard mirroring (`migrate_blackboard_to_pg.py`), OpenClaw operational telemetry sync (`sync_openclaw_ops.py`), federated Data Catalog generation (`build_data_catalog.py`), and shared SQLite/PostgreSQL helpers (`_common.py`).

## Interface

- Subdirectories:
  - [`./stochology-stack/EGM.md`](./stochology-stack/EGM.md) — Helm chart `stochology-stack` (0.5.0) packaging PostgreSQL/pgvector, Loki, Alloy, Grafana, OpenClaw, Prometheus/VictoriaMetrics, and the Query Gateway + Hub UI (`./stochology-stack/files/EGM.md`).
- Shared helpers (`_common.py`):
  - `quote_sql_ident(ident: str) -> str`, `open_sqlite_readonly(path: Path, *, fallback_immutable: bool = True, row_factory: Any = None, timeout: float | None = None) -> sqlite3.Connection`, `add_pg_args(parser: argparse.ArgumentParser) -> None`, `connect_pg(pg_host: str, pg_port: int, pg_db: str, pg_user: str, pg_password: str, *, connect_timeout: int | None = None) -> Any` (`[_common.py:quote_sql_ident]`, `[_common.py:open_sqlite_readonly]`, `[_common.py:add_pg_args]`, `[_common.py:connect_pg]`).
- Data catalog builder (`build_data_catalog.py`):
  - Constants & registries: `DEFAULT_LAKEHOUSE_DIR`, `DEFAULT_REVIEW_DB`, `AUTHORITY_RULE`, `LAKEHOUSE_DESCRIPTIONS`, `OPS_DESCRIPTIONS`, `LAKE_DESCRIPTIONS`, `BLACKBOARD_DESC` (`[build_data_catalog.py:AUTHORITY_RULE]`, `[build_data_catalog.py:LAKEHOUSE_DESCRIPTIONS]`).
  - Collectors & builders: `collect_lakehouse_datasets`, `collect_postgres_ops_and_views`, `collect_review_blackboard_datasets`, `collect_observability_datasets`, `render_markdown`, `build_catalog`, `main` with `--lakehouse-dir`, `--review-db`, `--loki-url`, `--prometheus-url`, and `add_pg_args` flags (`[build_data_catalog.py:build_catalog]`, `[build_data_catalog.py:main]`).
- Blackboard mirror (`migrate_blackboard_to_pg.py`):
  - `DEFAULT_SQLITE_PATH`, `map_sqlite_type_to_pg`, `read_sqlite_snapshot`, `mirror_to_postgres`, `main` with `--sqlite-path`, `--dry-run`, and `add_pg_args` flags (`[migrate_blackboard_to_pg.py:read_sqlite_snapshot]`, `[migrate_blackboard_to_pg.py:mirror_to_postgres]`, `[migrate_blackboard_to_pg.py:main]`).
- OpenClaw telemetry sync (`sync_openclaw_ops.py`):
  - `DEFAULT_OPENCLAW_DIR`, `SECRET_PATTERNS`, `DDL_SQL` (`ops.agents`, `ops.sessions`, `ops.provider_usage`, `ops.daily_usage`, `ops.provider_quotas`, `ops.cron_jobs`, `ops.audit_events`, `ops.audit_summary`, `ops.gateway_boots`, `ops.log_summary`, `ops.sync_runs`), `_classify_billing_mode`, `_decompress_zstd`, `collect_snapshot`, `write_to_postgres`, `main` with `--openclaw-dir`, `--dry-run`, `--no-live-usage`, and `add_pg_args` flags (`[sync_openclaw_ops.py:DDL_SQL]`, `[sync_openclaw_ops.py:_decompress_zstd]`, `[sync_openclaw_ops.py:collect_snapshot]`, `[sync_openclaw_ops.py:write_to_postgres]`, `[sync_openclaw_ops.py:main]`).
- OpenClaw config & portals (`configure_openclaw.py`):
  - `DEFAULT_OPENCLAW_DIR`, `DEFAULT_REPO_ROOT`, `ALLOWED_ORIGINS`, `AGENT_SKILLS_MAP`, `RETIRED_SKILLS`, `HARNESS_TOOLS`, `DEFAULT_PORTALS`, `RETIRED_PORTAL_IDS`, pure transforms `update_openclaw_config` and `update_portals_config`, `main` with `--openclaw-dir`, `--repo-root`, `--bind`, `--dry-run`, `--check` (`[configure_openclaw.py:update_openclaw_config]`, `[configure_openclaw.py:update_portals_config]`, `[configure_openclaw.py:main]`).
- Deployment CLI (`deploy.sh`):
  - Subcommands: `bootstrap`, `up`, `seed`, `open [hub|all]`, `status`, `logs [component]`, `down`, `lint`, `help` (`[deploy.sh:up]`, `[deploy.sh:seed]`, `[deploy.sh:down]`, `[deploy.sh:lint]`).
  - Env overrides: `KUBECONFIG`, `RELEASE`, `NAMESPACE`, `HOST_DATA_ROOT`, `LAKEHOUSE_BUILD_DIR`, `DOCUMENTS_ROOT`, `STOCHOLOGY_REVIEW_ROOT`, `PG_DB`, `PG_USER`, `PG_PASSWORD`, `AUTO_SEED`, `LAKEHOUSE_EMBED`, `SKIP_BACKUP`, `CONNECT_HOST_NODE`, `OPEN_BROWSER`, `OPEN_BROWSER_MODE` (`[deploy.sh:RELEASE]`, `[deploy.sh:NAMESPACE]`, `[deploy.sh:HOST_DATA_ROOT]`).

## Invariants

- `_common.open_sqlite_readonly` raises `FileNotFoundError` if `path.is_file()` is false and opens SQLite strictly read-only (`?mode=ro` with optional `?immutable=1` fallback); `_common.quote_sql_ident` doubles embedded `"` before quoting (`[_common.py:open_sqlite_readonly]`, `[_common.py:quote_sql_ident]`).
- `migrate_blackboard_to_pg.py` requires `PRAGMA quick_check` to return `[('ok',)]`, excludes `sqlite_%` tables, skips empty-column tables, and mirrors schema + CSV `COPY` + `review._mirror_meta` inside one PostgreSQL transaction (`[migrate_blackboard_to_pg.py:read_sqlite_snapshot]`, `[migrate_blackboard_to_pg.py:mirror_to_postgres]`).
- `sync_openclaw_ops.py` opens SQLite read-only (`fallback_immutable=False`), redacts `SECRET_PATTERNS` and truncates strings (`max_len=240`), marks `is_blind_oracle = True` iff `'edit'` or `'apply_patch'` is in `tools.deny`, aggregates assistant usage directly from `transcript_events` (decompressing `event_zstd` via `zstandard`/`libzstd`/`zstd` and skipping synthetic `openclaw/delivery-mirror` turns) into `ops.sessions`, `ops.provider_usage` (with `billing_mode` + `turns_count`), and `ops.daily_usage`, syncs `ops.audit_events` incrementally via `sequence > audit_since_sequence` alongside full `ops.audit_summary` rollups, bounds boots/logs (`LIMIT 200` boots, last 7 `openclaw-*.log` files), aborts before `TRUNCATE TABLE` if `extraction_errors` is non-empty, and commits atomically inside one transaction (`[sync_openclaw_ops.py:_sanitize_text]`, `[sync_openclaw_ops.py:_decompress_zstd]`, `[sync_openclaw_ops.py:collect_snapshot]`, `[sync_openclaw_ops.py:write_to_postgres]`).
- `build_data_catalog.py` embeds `AUTHORITY_RULE` and `'read-only'` / `'pii:false'` tags across every dataset, opens `catalog.duckdb` `read_only=True`, restricts DuckDB introspection to `bronze`/`silver`/`gold`/`graph`/`meta` and PostgreSQL to `ops`/`review`/`lake` plus `gold` views, and skips missing optional backends gracefully (`[build_data_catalog.py:AUTHORITY_RULE]`, `[build_data_catalog.py:collect_lakehouse_datasets]`, `[build_data_catalog.py:collect_postgres_ops_and_views]`).
- `configure_openclaw.py` keeps `plugins.allow` unset, preserves existing secrets/agents/credentials, enforces Zod mutual exclusion between `tools.allow` and `tools.alsoAllow`, strips `RETIRED_SKILLS` and `RETIRED_PORTAL_IDS`, and writes files atomically via `tempfile.mkstemp` + `os.replace` (exiting `2` on `--check` drift) (`[configure_openclaw.py:update_openclaw_config]`, `[configure_openclaw.py:update_portals_config]`, `[configure_openclaw.py:_atomic_write_json]`, `[configure_openclaw.py:main]`).
- `deploy.sh` runs under `set -euo pipefail`, sources `tools/lib/postgres_load_stream.sh`, requires `kubectl`/`helm`/`python3`/`curl`, validates `helm lint`/`helm template` across all 3 modes in `cmd_lint`, skips Linux systemd cutover on Darwin, and preserves `HOST_DATA_ROOT` and `~/.openclaw` during `cmd_down` (`[deploy.sh:set]`, `[deploy.sh:require_tools]`, `[deploy.sh:cmd_lint]`, `[deploy.sh:cutover_local_openclaw]`, `[deploy.sh:cmd_down]`).

## Side Effects

- `sync_openclaw_ops.py` mutates `sys.path` on import, reads `~/.openclaw` configs/SQLite/logs, optionally runs `['openclaw', 'status', '--usage', '--json']`, truncates and reloads 9 full-refresh `ops.*` PostgreSQL tables (`ops.agents`, `ops.sessions`, `ops.provider_usage`, `ops.daily_usage`, `ops.provider_quotas`, `ops.cron_jobs`, `ops.audit_summary`, `ops.gateway_boots`, `ops.log_summary`), upserts new rows into `ops.audit_events`, and appends to `ops.sync_runs` (`[sync_openclaw_ops.py:collect_snapshot]`, `[sync_openclaw_ops.py:write_to_postgres]`).
- `migrate_blackboard_to_pg.py` creates `review` schema, drops (`CASCADE`) and recreates mirrored SQLite tables in PostgreSQL, loads rows via `COPY FROM STDIN`, and updates `review._mirror_meta` (`[migrate_blackboard_to_pg.py:mirror_to_postgres]`).
- `build_data_catalog.py` reads DuckDB, PostgreSQL, SQLite, and HTTP Loki/Prometheus endpoints and writes `<lakehouse-dir>/data-catalog.json` and `<lakehouse-dir>/DATA_CATALOG.md` (`[build_data_catalog.py:main]`).
- `configure_openclaw.py` creates `openclaw.json.pre-helm.bak` (`0600`) and atomically updates `openclaw.json` (`0600`) and `portals.json` (`0644`) (`[configure_openclaw.py:main]`).
- `deploy.sh` creates host persistence directories, stops standalone Docker/systemd OpenClaw services on Linux, syncs Secret `openclaw-env`, runs `helm upgrade --install`, orchestrates `build_lakehouse.py` / PostgreSQL loads / `migrate_blackboard_to_pg.py` / `sync_openclaw_ops.py` / `build_data_catalog.py` / `bootstrap.py`, launches system browsers, and uninstalls Helm releases (`[deploy.sh:cmd_up]`, `[deploy.sh:cmd_seed]`, `[deploy.sh:cmd_down]`).

## Verification

- Run: `ruff check tools/`
- Run: `python3 -m coverage run -m unittest discover -s tools -p "test_*.py" && python3 -m coverage report`
