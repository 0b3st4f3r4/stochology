# Federated Query Gateway & Hub UI (`tools/stack/gateway`)

## Overview

Read-only federated SQL gateway (`query_gateway.py`) and browser-based Hub / Data Catalog explorer (`i18n.js`, `ui.js`, `hub.html`, `catalog.html`, `tokens.css`, `ui.css`, `favicon.svg`) mounted read-only into the `query-gateway` Docker Compose service (`:8088`). Attaches the local Parquet/DuckDB lakehouse (`lh.*`), read-only PostgreSQL (`pg.*`), and optional SQLite review blackboard (`review.*`), probes enabled stack services (`postgres` and `query-gateway` by default; optional `grafana` and native `openclaw`), serves OpenAPI 3.1 metadata, Leontief digests, and catalog search endpoints, and delivers the 12-language static Hub UI.

## Interface

- Config constants (`query_gateway.py`):
  - `GATEWAY_HOST`, `GATEWAY_PORT` (`8088`), `LAKEHOUSE_DIR` (`/lakehouse`), `REVIEW_BLACKBOARD_DIR` (`/review-blackboard`), `DUCKDB_EXTENSION_DIR`.
  - Backend flags/URLs: `POSTGRES_ENABLED` (default `True`), `POSTGRES_HOST`/`PORT`/`DB`/`USER`/`PASSWORD`, `GRAFANA_ENABLED` (default `False`), `GRAFANA_URL`, `OPENCLAW_ENABLED` (default `False`), `OPENCLAW_URL` (default `http://host.docker.internal:18789`).
  - Limits & CORS: `MAX_BODY_BYTES` (`262144`), `DEFAULT_ROW_LIMIT` (`500`), `MAX_ROW_LIMIT` (`5000`), `DUCKDB_MEMORY_LIMIT` (`512MB`), `DUCKDB_THREADS`, `QUERY_TIMEOUT_SECONDS` (`10.0`), `GATEWAY_MAX_CONCURRENT` (`16`), `DEFAULT_CORS_ORIGINS` (`http://127.0.0.1:*,http://localhost:*`).
- Core functions: `resolve_allowed_cors_origin`, `is_allowed_cors_origin`, `validate_readonly_sql`, `open_federated_connection`, `execute_federated_sql`, `inspect_live_catalogs`, `get_health_status`, `get_leontief_digest`, `probe_stack_services`, `search_catalog`, `build_openapi_spec`, `QueryGatewayHandler`, `main`.
- HTTP endpoints: `GET /`, `/hub`, `/services`, `/health`, `/digest`, `/catalogs`, `/catalog`, `/catalog.json`, `/catalog/search`, `/catalog/{dataset_id}`, `/openapi.json`, `/assets/{tokens.css,ui.css,i18n.js,ui.js,favicon.svg}`, `POST /query`.

## Invariants

- Single-statement read-only SQL AST guard rejects mutation/admin statements and host-filesystem/introspection functions.
- `open_federated_connection` attaches `lh`, `pg`, and optional `review` `READ_ONLY` and locks DuckDB `allowed_directories`, disabling external access and extension auto-install/autoload.
- `inspect_live_catalogs` returns `"external_engines": {}` (Loki/Prometheus retired).
- `_probe_stack_services_uncached` exposes only enabled services among `grafana`, `openclaw`, `query-gateway`, and `postgres` with `ingress_url: null`.
- `tokens.css` and `favicon.svg` remain byte-identical to `theme/tokens.css` and `theme/favicon.svg`.

## Side Effects

- Opens ephemeral read-only in-memory DuckDB connections per query/introspection call.
- Issues parallel HTTP GET probes against enabled `grafana`/`openclaw` endpoints using `_NO_PROXY_OPENER`.
- Serves mtime-cached static UI assets and `data-catalog.json` over HTTP on `(GATEWAY_HOST, GATEWAY_PORT)`.

## Verification

- Run: `./tools/run_tests_safe.sh -- ruff check tools/`
- Run: `./tools/run_tests_safe.sh -- bash -c 'python3 -m coverage run -m unittest discover -s tools -p "test_*.py" && python3 -m coverage report'`
