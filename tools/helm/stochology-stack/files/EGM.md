# Federated Query Gateway & Hub UI (`tools/helm/stochology-stack/files`)

## Overview

Read-only federated SQL gateway (`query_gateway.py`) and browser-based Hub / Data Catalog explorer (`i18n.js`, `ui.js`, `hub.html`, `catalog.html`, `tokens.css`, `ui.css`, `favicon.svg`) mounted into the `stochology-stack` Helm deployment. The gateway exposes an HTTP server over DuckDB (attaching the local Parquet/DuckDB lakehouse, read-only PostgreSQL, and optional SQLite review blackboard), probes stack services (`grafana`, `openclaw`, `query-gateway`, `prometheus`/`victoriametrics`, `loki`, `postgres`), serves OpenAPI metadata, Leontief cluster digests, and catalog search endpoints, and delivers the static Hub UI.

## Interface

- Configuration constants (`query_gateway.py`):
  - `GATEWAY_HOST`, `GATEWAY_PORT` (`8088`), `LAKEHOUSE_DIR` (`/lakehouse`), `REVIEW_BLACKBOARD_DIR` (`/review-blackboard`), `DUCKDB_EXTENSION_DIR` (`[query_gateway.py:GATEWAY_HOST]`, `[query_gateway.py:GATEWAY_PORT]`, `[query_gateway.py:LAKEHOUSE_DIR]`, `[query_gateway.py:REVIEW_BLACKBOARD_DIR]`).
  - Backend toggles and URLs: `POSTGRES_ENABLED`, `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `LOKI_ENABLED`, `LOKI_URL`, `PROMETHEUS_ENABLED`, `METRICS_BACKEND`, `PROMETHEUS_URL`, `GRAFANA_ENABLED`, `GRAFANA_URL`, `OPENCLAW_ENABLED`, `OPENCLAW_URL` (`[query_gateway.py:POSTGRES_ENABLED]`, `[query_gateway.py:LOKI_URL]`, `[query_gateway.py:PROMETHEUS_URL]`, `[query_gateway.py:GRAFANA_URL]`, `[query_gateway.py:OPENCLAW_URL]`).
  - Limits & CORS: `MAX_BODY_BYTES` (`262144`), `DEFAULT_ROW_LIMIT` (`500`), `MAX_ROW_LIMIT` (`5000`), `DUCKDB_MEMORY_LIMIT` (`512MB`), `DUCKDB_THREADS` (clamped `>= 1`), `QUERY_TIMEOUT_SECONDS` (`10.0`), `GATEWAY_MAX_CONCURRENT` (`16`, clamped `>= 1`), `PROBE_CACHE_TTL_SECONDS` (`5.0`), `CATALOGS_CACHE_TTL_SECONDS` (`15.0`), `DIGEST_CACHE_TTL_SECONDS` (`15.0`), `DEFAULT_CORS_ORIGINS` (`[query_gateway.py:MAX_BODY_BYTES]`, `[query_gateway.py:DEFAULT_ROW_LIMIT]`, `[query_gateway.py:MAX_ROW_LIMIT]`, `[query_gateway.py:QUERY_TIMEOUT_SECONDS]`, `[query_gateway.py:CATALOGS_CACHE_TTL_SECONDS]`, `[query_gateway.py:DIGEST_CACHE_TTL_SECONDS]`, `[query_gateway.py:DEFAULT_CORS_ORIGINS]`).
- Core gateway functions & classes (`query_gateway.py`):
  - `resolve_allowed_cors_origin(origin: str) -> str | None`, `is_allowed_cors_origin(origin: str) -> bool` (`[query_gateway.py:resolve_allowed_cors_origin]`, `[query_gateway.py:is_allowed_cors_origin]`).
  - `validate_readonly_sql(sql: str, con: duckdb.DuckDBPyConnection | None = None) -> str` (`[query_gateway.py:validate_readonly_sql]`).
  - `open_federated_connection(*, lock_sandbox: bool = True, memory_limit: str | None = None, threads: int | None = None) -> tuple[duckdb.DuckDBPyConnection, dict[str, dict[str, Any]]]` (`[query_gateway.py:open_federated_connection]`).
  - `execute_federated_sql(sql: str, limit: Any = DEFAULT_ROW_LIMIT) -> dict[str, Any]` (`[query_gateway.py:execute_federated_sql]`).
  - `inspect_live_catalogs() -> dict[str, Any]` (`[query_gateway.py:inspect_live_catalogs]`).
  - `get_health_status(*, use_cache: bool = True) -> dict[str, Any]` (`[query_gateway.py:get_health_status]`).
  - `get_leontief_digest(*, use_cache: bool = True) -> dict[str, Any]` (`[query_gateway.py:get_leontief_digest]`).
  - `probe_stack_services(*, use_cache: bool = True) -> dict[str, Any]` (`[query_gateway.py:probe_stack_services]`).
  - `search_catalog(catalog, q='', source='', layer='', tag='') -> dict[str, Any]` (`[query_gateway.py:search_catalog]`).
  - `build_openapi_spec() -> dict[str, Any]` (`[query_gateway.py:build_openapi_spec]`).
  - `QueryGatewayHandler(BaseHTTPRequestHandler)` (`do_OPTIONS`, `do_GET`, `do_POST`, `log_message`) and `main() -> int` (`[query_gateway.py:QueryGatewayHandler]`, `[query_gateway.py:main]`).
- HTTP endpoints (`[query_gateway.py:_STATIC_ASSETS]`, `[query_gateway.py:_GET_JSON_ROUTES]`, `[query_gateway.py:build_openapi_spec]`, `[query_gateway.py:QueryGatewayHandler]`):
  - `GET /`, `/hub` (`302` redirect to `/`), `/services`, `/health`, `/digest`, `/catalogs`, `/catalog`, `/catalog.json`, `/catalog/search`, `/catalog/{dataset_id}`, `/openapi.json`, `/assets/tokens.css`, `/assets/ui.css`, `/assets/i18n.js`, `/assets/ui.js`, `/assets/favicon.svg`.
  - `POST /query`.
- Browser UI (`i18n.js`, `ui.js`, `catalog.html`, `hub.html`):
  - `window.StochHubI18n` exposing `{ DEFAULT_LANG, LANGS, SHELL, HUB, CATALOG, isSupported, getMeta, fmt, getPack }` for 12 languages (`en` default + `pt-BR`, `es`, `zh-CN`, `hi`, `ru`, `ar` RTL, `af`, `fr`, `it`, `de`, `ja`) (`[i18n.js:window.StochHubI18n]`).
  - `window.StochUI` exporting `{ $, esc, fmt, fetchJson, renderTable, initShell, copyText, getLang, setLang, nextLanguage, openPalette, closePalette, announce }` (`[ui.js:window.StochUI]`).
  - Catalog SQL playground (`EXAMPLES`, `setQueryStatus`, `runSample`, `loadExample`, `runQuery`, `renderList`) (`[catalog.html:EXAMPLES]`, `[catalog.html:runQuery]`).
  - Hub service directory (`SECTION_ORDER`, `LINK_KEY_MAP`, `renderFilters`, `getDescription`) (`[hub.html:SECTION_ORDER]`, `[hub.html:getDescription]`).

## Invariants

- Concurrency and thread limits (`DUCKDB_THREADS`, `GATEWAY_MAX_CONCURRENT`) are clamped to `>= 1`; `_HANDLER_SEMAPHORE = threading.BoundedSemaphore(GATEWAY_MAX_CONCURRENT)` bounds concurrent request execution (`[query_gateway.py:DUCKDB_THREADS]`, `[query_gateway.py:GATEWAY_MAX_CONCURRENT]`).
- `_resolve_cors_pattern` / `_match_cors_pattern` reject `CR`/`LF` and restrict `prefix:*` origins to exact prefix or numeric port `1..65535`, and `QueryGatewayHandler._send_cors` emits CORS headers using the canonical `resolve_allowed_cors_origin` result only when non-empty and allowed (`[query_gateway.py:_resolve_cors_pattern]`, `[query_gateway.py:_match_cors_pattern]`, `[query_gateway.py:resolve_allowed_cors_origin]`, `[query_gateway.py:is_allowed_cors_origin]`, `[query_gateway.py:QueryGatewayHandler]`).
- `validate_readonly_sql` requires non-empty single-statement SQL (`SELECT` or `EXPLAIN` via DuckDB `extract_statements`) whose stripped body contains no `;`, starts with an allowed read-only token (`SELECT`, `WITH`, `SHOW`, `DESCRIBE`, `DESC`, `EXPLAIN`, `SUMMARIZE`, `VALUES`, `FROM`, `TABLE`), and matches neither `_SQL_FORBIDDEN_RE` nor `_SQL_FORBIDDEN_FUNCS_RE` (`[query_gateway.py:validate_readonly_sql]`).
- `open_federated_connection` attaches `lh`, `pg`, and optional `review` strictly `READ_ONLY`; when `lock_sandbox=True`, it restricts `allowed_directories` to `LAKEHOUSE_DIR/{bronze,silver,gold}`, disables external access and extension auto-install/loading, and sets `lock_configuration = true` (`[query_gateway.py:open_federated_connection]`).
- `_parse_limit` rejects `bool` or non-`(int, str)` values with `TypeError` and clamps to `[1, MAX_ROW_LIMIT]` (`5000`); `execute_federated_sql` enforces `QUERY_TIMEOUT_SECONDS` via `threading.Timer` calling `con.interrupt()`, fetches `safe_limit + 1` rows to compute `truncated`, and closes the connection in `finally` (`[query_gateway.py:_parse_limit]`, `[query_gateway.py:execute_federated_sql]`).
- `_sanitize_error` redacts `POSTGRES_PASSWORD` (when length `>= 3`) as `[REDACTED]` in errors and `_json_safe` values; `_json_safe` converts non-finite floats to `None`, `Decimal` to `float`, temporal values to ISO strings, `UUID` to `str`, and binary buffers to ASCII base64 (`[query_gateway.py:_sanitize_error]`, `[query_gateway.py:_json_safe]`).
- `QueryGatewayHandler._read_json_body` requires `1 <= Content-Length <= MAX_BODY_BYTES` and a JSON object payload; `do_POST` maps malformed/oversized bodies to `400`, query timeouts to `504`, `ValueError`/`TypeError`/`duckdb.Error` to `400`, and unknown paths to `404` (`[query_gateway.py:QueryGatewayHandler]`).
- `_CatalogCache.get` synchronizes reloads by `st_mtime` and falls back to an inline catalog dict carrying `'authority_rule': 'book-src/ governs all derived artifacts.'` if `data-catalog.json` is missing (`[query_gateway.py:_CatalogCache]`).
- `_http_probe` bypasses HTTP proxies via `_NO_PROXY_OPENER` and marks `ok` when `200 <= code < 400`; `_TTLCache` synchronizes entries with `PROBE_CACHE_TTL_SECONDS` (`[query_gateway.py:_http_probe]`, `[query_gateway.py:_TTLCache]`).
- `ui.js` & `i18n.js` default to `'en'`, support all 12 Stochology edition languages (`ar` switches `dir="rtl"`), constrain theme selection to `'auto' | 'light' | 'dark'`, ignore `/` and `t`/`T` shortcuts when focus is inside `INPUT`, `TEXTAREA`, or `SELECT`, and close `#langMenu`/`#themeMenu` on `Escape` before running `onEscape` (`[i18n.js:LANGS]`, `[ui.js:applyThemeMode]`, `[ui.js:initShell]`).
- `catalog.html` rejects non-SQL sample executions (`lang !== 'sql'`) and HTML-escapes rendered table cells and errors via `esc()` (`[catalog.html:runSample]`, `[catalog.html:runQuery]`).

## Side Effects

- `open_federated_connection` and `execute_federated_sql` open/close in-memory DuckDB connections, check local SQLite/DuckDB files, load `postgres`/`sqlite` DuckDB extensions, connect to PostgreSQL, spawn a daemon `threading.Timer`, and execute read-only SQL (`[query_gateway.py:open_federated_connection]`, `[query_gateway.py:execute_federated_sql]`).
- `inspect_live_catalogs` queries `information_schema.tables` and globs `*.parquet` under `LAKEHOUSE_DIR/{bronze,silver,gold}` (`[query_gateway.py:inspect_live_catalogs]`).
- `_probe_stack_services_uncached` and `_http_probe` issue concurrent outbound HTTP GET requests to enabled Grafana, OpenClaw, Prometheus/VictoriaMetrics, and Loki URLs and mutate `_SERVICES_PROBE_CACHE` / `_HEALTH_PROBE_CACHE` (`[query_gateway.py:_probe_stack_services_uncached]`, `[query_gateway.py:_http_probe]`, `[query_gateway.py:_TTLCache]`).
- `_CatalogCache.get` and `_load_static_asset` read `data-catalog.json` and static files from disk into in-memory mtime caches (`[query_gateway.py:_CatalogCache]`, `[query_gateway.py:_load_static_asset]`).
- `QueryGatewayHandler` logs UTC access lines to stdout and reads/writes HTTP sockets; `main` binds `(GATEWAY_HOST, GATEWAY_PORT)` and serves until exit (`[query_gateway.py:QueryGatewayHandler]`, `[query_gateway.py:main]`).
- `ui.js`, `catalog.html`, and `hub.html` mutate `document.documentElement` attributes, read/write `localStorage['stochology-hub-theme']`, register DOM/media/storage/keydown listeners, mutate DOM panels, and issue `fetch()` requests (`[ui.js:applyThemeMode]`, `[ui.js:initShell]`, `[ui.js:fetchJson]`, `[catalog.html:runQuery]`, `[hub.html:renderFilters]`).

## Verification

- Run: `ruff check tools/`
- Run: `python3 -m coverage run -m unittest discover -s tools -p "test_*.py" && python3 -m coverage report`
