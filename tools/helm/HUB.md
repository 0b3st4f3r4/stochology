# Stochology Services Hub & Federated Query Gateway

The **Services Hub** (`http://127.0.0.1:8088/`, Ingress `http://catalog.stochology.local`) is the unified operational entry point for the `stochology-stack` Kubernetes deployment (`stochology-query-gateway` in namespace `stochology`). It combines three strictly read-only surfaces in a single container:

1. **Services Hub (`/`):** Exception-first Dark Cockpit monitoring service availability, worst-case probe latency, Leontief readiness digests, and quick-launch routes across all 6 stack services.
2. **Data Catalog & Federated SQL Workbench (`/catalog`):** Interactive schema/lineage explorer and read-only DuckDB SQL workbench spanning Medallion Parquet/DuckDB (`lh.*`), PostgreSQL + `pgvector` (`pg.*`), and the optional Review Blackboard SQLite mirror (`review.*`).
3. **Federated HTTP & OpenAPI 3.1 API:** Machine-readable service probes, catalog metadata, and read-only SQL execution (`POST /query`, JSON or TSV).

> **Authority Rule:** Chapters under `book-src/` govern all derived artifacts (`lh.*`, `pg.*`, `review.*`, and `data-catalog.json`). The Hub and Query Gateway are strictly read-only inspection surfaces and never mutate manuscript or database state.

---

## Architecture

```mermaid
flowchart LR
  Browser["Browser UI<br/>(12 Languages · EN Default · AR RTL)"] -->|HTTP :8088| GW["stochology-query-gateway<br/>(DuckDB 1.5.5 Read-Only)"]
  CLI["CLI / curl --noproxy '*' /<br/>OpenClaw Agents"] -->|POST /query<br/>JSON or TSV| GW

  GW -->|ATTACH READ_ONLY| LH["DuckDB + ZSTD Parquet<br/>(lh.bronze · lh.silver · lh.gold · lh.graph)"]
  GW -->|ATTACH READ_ONLY| PG["PostgreSQL 17 + pgvector<br/>(pg.silver · pg.gold · pg.ops · pg.review · pg.lake)"]
  GW -.->|Optional READ_ONLY| REV["Review Blackboard SQLite<br/>(review.*)"]

  GW -.->|Parallel Probes · 5s TTL| GF["Grafana OSS (:3000)"]
  GW -.->|Parallel Probes · 5s TTL| OC["OpenClaw Gateway (:18789)"]
  GW -.->|Parallel Probes · 5s TTL| VM["VictoriaMetrics (:9090)"]
  GW -.->|Parallel Probes · 5s TTL| LK["Grafana Loki (:3100)"]
```

---

## Dark Cockpit Design & Tier 0–3 Hierarchy (`10 bits/s`)

The Hub shares its design tokens ([`tokens.css`](./stochology-stack/files/tokens.css)) byte-for-byte with the web book (`theme/tokens.css`), anchored on **T7 (`666 nm · Red`)** OKLCH triad accents (`#a22d00` / `#006e41` / `#494cb6` Light on `#ffffff`; `#ff906f` / `#48cf8a` / `#9fabff` Dark on `#000000`) and fixed metallic silver (`--silver`) structural chrome on a `4px` (`--u`) hairline grid.

Information is staged across four progressive disclosure tiers to respect the `~10 bits/s` deliberate-attention ceiling:

- **Tier 0 — Sentinel Banner:**
  - Non-compensatory Leontief status (`M_Leontief = min(E, V, G)`).
  - Displays a quiet monochrome **Nominal Silence** baseline when all `6/6` services pass (no artificial green-washing).
  - Escalates immediately to `DEGRADED`, `REGIME III-A`, or `REGIME III-B · HALT` with the exact `binding_service` callout and inspect trigger whenever any probe fails or degrades.
  - Polls every `30s` and automatically pauses while keyboard focus is inside filters, drawers, or menus (or via the manual **Live / Pause** toggle).
- **Tier 1 — 4-Cell Readout Strip & Triad Service Registry:**
  - **Readout Strip:** (`01`) Service Availability (`online / total`), (`02`) Worst Parallel Latency on a true `0–1000 ms` linear scale, (`03`) Leontief Digest & Vector Readiness (`sig_min = 0` orders, attached catalogs, embedded chunks, dataset count), and (`04`) Latest UTC Probe timestamp.
  - **Service Registry:** Services grouped by the Nuclear Triad axes:

| Plane | Accent | Workload | Port / Ingress | Primary Interfaces |
| :--- | :--- | :--- | :--- | :--- |
| **I. Dashboards & Observability** | `vital` | **Grafana Multi-DB** (`stochology-grafana`) | `:3000` / `grafana.stochology.local` | Home, Lakehouse, OpenClaw Ops, k3s & Host Optimization |
| **II. AI & Data Catalog** | `epi` | **OpenClaw Control UI** (`stochology-openclaw`) | `:18789` / `openclaw.stochology.local` | Control UI, `/healthz` |
| **II. AI & Data Catalog** | `epi` | **Data Catalog & Query Gateway** (`stochology-query-gateway`) | `:8088` / `catalog.stochology.local` | Services Hub (`/`), Data Catalog UI (`/catalog`), `catalog.json`, `openapi.json` |
| **III. Databases & Telemetry** | `gov` | **VictoriaMetrics** (`stochology-prometheus`) | `:9090` / `prometheus.stochology.local` | `vmui` Console, Targets |
| **III. Databases & Telemetry** | `gov` | **Grafana Loki** (`stochology-loki`) | `:3100` / `loki.stochology.local` | Ready (`/ready`), Grafana Explore |
| **III. Databases & Telemetry** | `gov` | **PostgreSQL 17 + pgvector** (`stochology-postgres`) | `:5432` / Local loopback | Read-only SQL via `/catalog`, `pgvector` HNSW & FTS GIN |

- **Tier 2 — Slide-Over Inspector Drawers:**
  - On `/`: displays live HTTP status and latency, full loopback and ingress URLs with one-click copy, secondary routes, PostgreSQL/OpenAPI DSNs, and cockpit shortcuts.
  - On `/catalog`: displays dataset column schemas (name, type, nullability), upstream/downstream lineage, tags, row counts, and runnable sample queries.
- **Tier 3 — Forensic Vault Modal (`/catalog`):**
  - Pull-only inspection modal for full query result tables (up to `5,000` max or `500` default limit), raw JSON output, one-click JSON copy, and CSV export.

---

## 12-Language Internationalization & Shell Controls

The Hub defaults to **English (`en`)** on initial load and ships complete UI translations across all **12 canonical Stochology edition languages** in [`i18n.js`](./stochology-stack/files/i18n.js) (persisted in `localStorage['stochology-hub-lang']`). Selecting Arabic (`ar`) automatically switches `document.documentElement.dir = "rtl"` and aligns dropdown menus cleanly.

| Code | Badge | Language | Direction | Default |
| :--- | :--- | :--- | :--- | :--- |
| `en` | `EN` | English | `ltr` | Yes |
| `pt-BR` | `PT` | Português (BR) | `ltr` | — |
| `es` | `ES` | Español | `ltr` | — |
| `zh-CN` | `中文` | 简体中文 | `ltr` | — |
| `hi` | `HI` | हिन्दी | `ltr` | — |
| `ru` | `RU` | Русский | `ltr` | — |
| `ar` | `AR` | العربية | `rtl` | — |
| `af` | `AF` | Afrikaans | `ltr` | — |
| `fr` | `FR` | Français | `ltr` | — |
| `it` | `IT` | Italiano | `ltr` | — |
| `de` | `DE` | Deutsch | `ltr` | — |
| `ja` | `JA` | 日本語 | `ltr` | — |

### Shared Shell Controls & Keyboard Shortcuts

- **Header Controls:** Command Palette (`Cmd/Ctrl+K`), 12-Language Picker (`EN ▾`), Theme Selector (`Auto` / `Light` / `Dark`, `[t]`), Quick Launch menu, Live/Pause toggle (`30s`), and Refresh (`[r]`).
- **Keyboard Shortcuts:**

| Shortcut | Scope | Action |
| :--- | :--- | :--- |
| `/` | Global (outside inputs) | Focus the service or dataset filter input |
| `r` | `/` (Services Hub) | Trigger immediate parallel service & digest probe |
| `t` | Global (outside inputs) | Cycle theme polarity (`Auto` → `Light` → `Dark`) |
| `Cmd/Ctrl+K` | Global | Open or close the Command Palette (navigation, stack links, language & theme actions) |
| `Ctrl+Enter` | `/catalog` SQL Workbench | Execute the active read-only SQL query |
| `Esc` | Global | Close palette, menus, drawers, or Forensic Vault; or clear active filters |

---

## Data Catalog & Federated SQL Workbench (`/catalog` & `POST /query`)

The gateway opens an ephemeral in-memory DuckDB connection per query and attaches three strictly `READ_ONLY` catalogs:

- `lh.*` — DuckDB/ZSTD Parquet Medallion (`bronze.*`, `silver.*`, `gold.*`, `graph.*`, `meta.*`).
- `pg.*` — Live PostgreSQL 17 + `pgvector` (`silver.*`, `gold.*`, `meta.*`, `ops.*`, `review.*`, `lake.*`).
- `review.*` — Optional Review Blackboard SQLite mirror (`book_review.sqlite`, mounted read-only when present).

### CLI / Agent Query Examples

Always pass `--noproxy '*'` for loopback requests (`127.0.0.1`) and use the exact JSON key `"sql"`. Set `"format": "tsv"` for compact multi-row output (cuts token/payload overhead compared to JSON).

```bash
# 1. Inspect Part V Dual Atlas graph topology (DuckDB graph.*)
curl -sS --noproxy '*' -X POST http://127.0.0.1:8088/query \
  -H 'Content-Type: application/json' \
  -d '{"sql": "SELECT * FROM lh.graph.v_topology_summary", "format": "tsv"}'

# 2. Check OpenClaw FinOps usage by provider and billing mode (PostgreSQL ops.*)
curl -sS --noproxy '*' -X POST http://127.0.0.1:8088/query \
  -H 'Content-Type: application/json' \
  -d '{"sql": "SELECT provider, billing_mode, SUM(turns_count) AS turns, ROUND(SUM(estimated_cost_usd)::numeric, 2) AS usd FROM pg.ops.provider_usage GROUP BY 1, 2 ORDER BY turns DESC", "format": "tsv"}'

# 3. Inspect active 1024-d BAAI/bge-m3 pgvector corpus readiness (PostgreSQL gold.*)
curl -sS --noproxy '*' -X POST http://127.0.0.1:8088/query \
  -H 'Content-Type: application/json' \
  -d '{"sql": "SELECT * FROM pg.gold.v_lake_vector_summary ORDER BY corpus_table", "format": "tsv"}'
```

---

## HTTP API & OpenAPI 3.1 Endpoints

| Method & Path | Purpose | Cache / TTL | Response Type |
| :--- | :--- | :--- | :--- |
| `GET /` | Services Hub UI (`hub.html`) | File `mtime` cache | `text/html; charset=utf-8` |
| `GET /hub` | Redirect to `/` | — | `302 Found` |
| `GET /catalog` | Data Catalog & SQL Workbench UI (`catalog.html`) | File `mtime` cache | `text/html; charset=utf-8` |
| `GET /assets/{file}` | Static Hub assets (`tokens.css`, `ui.css`, `i18n.js`, `ui.js`, `favicon.svg`) | File `mtime` cache | CSS / JS / SVG |
| `GET /services` | Live parallel health & latency probe across all 6 stack services | `5.0 s` (`PROBE_CACHE_TTL_SECONDS`) | `application/json` |
| `GET /health` | Gateway status, DuckDB version, attached catalog states, dataset count | `5.0 s` (`PROBE_CACHE_TTL_SECONDS`) | `application/json` |
| `GET /digest` | Non-compensatory Leontief cluster digest (`regime`, `binding_service`, vector readiness, `sig_min=0` counts) | `15.0 s` (`DIGEST_CACHE_TTL_SECONDS`) | `application/json` |
| `GET /catalogs` | Attached DuckDB/PostgreSQL/SQLite tables & Parquet file counts | `15.0 s` (`CATALOGS_CACHE_TTL_SECONDS`) | `application/json` |
| `GET /catalog.json` | Complete Data Catalog metadata (`data-catalog.json` or fallback inline catalog) | File `mtime` cache | `application/json` |
| `GET /catalog/search` | Search datasets by `q`, `source`, `layer`, and `tag` query parameters | — | `application/json` |
| `GET /catalog/{dataset_id}` | Full schema, lineage, tags, and sample queries for one dataset | — | `application/json` |
| `GET /openapi.json` | Machine-readable OpenAPI 3.1.0 specification | — | `application/json` |
| `POST /query` | Execute a validated read-only SQL statement (`{"sql": "...", "limit": 500, "format": "json\|tsv\|csv"}`) | Ephemeral connection per call | `application/json` / `text/tab-separated-values` / `text/csv` |

---

## Security, Read-Only Sandbox & Enforced Limits

Enforced directly in [`query_gateway.py`](./stochology-stack/files/query_gateway.py):

- **Single-Statement Read-Only AST Guard:** Queries must parse as a single `SELECT` or `EXPLAIN` statement (`duckdb.extract_statements`), contain no `;`, start with an allowed read-only keyword (`SELECT`, `WITH`, `SHOW`, `DESCRIBE`, `DESC`, `EXPLAIN`, `SUMMARIZE`, `VALUES`, `FROM`, `TABLE`), and contain zero mutation/admin keywords (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `CREATE`, `ALTER`, `ATTACH`, `COPY`, `PRAGMA`, `SET`, etc.) or host-filesystem/introspection functions (`read_text`, `glob`, `getenv`, `duckdb_secrets`, etc.).
- **DuckDB Configuration Lock:** Every query connection attaches `lh`, `pg`, and optional `review` `READ_ONLY`, restricts `allowed_directories` to `/lakehouse/{bronze,silver,gold}`, disables external access and extension auto-install/autoload, and sets `lock_configuration = true`.
- **Resource & Concurrency Bounds:**
  - Maximum HTTP request body: `262,144` bytes (`256 KiB`)
  - Default / maximum row limit: `500` / `5,000` rows (`_parse_limit`)
  - Query timeout: `10.0 s` (`QUERY_TIMEOUT_SECONDS`, enforced via `con.interrupt()`)
  - Concurrency cap: `16` concurrent requests (`GATEWAY_MAX_CONCURRENT`, bounded semaphore)
  - DuckDB memory & threads: `512MB` (`DUCKDB_MEMORY_LIMIT`), `2` threads (`DUCKDB_THREADS`)
- **Network & Output Hygiene:** Cluster `hostPort` binds strictly to `127.0.0.1:8088`, CORS is restricted to `http://127.0.0.1:*`, `http://localhost:*`, and `http://catalog.stochology.local`, and `POSTGRES_PASSWORD` is scrubbed as `[REDACTED]` from all serialized responses and error messages.

---

## Operations, Redeployment & Verification

```bash
# Open the Services Hub in your default browser
tools/helm/deploy.sh open

# Rebuild Lakehouse artifacts, refresh OpenClaw ops.* telemetry, and regenerate data-catalog.json
tools/helm/deploy.sh seed

# Lint and roll UI/asset/dashboard updates into the running k3s cluster without resetting values
KUBECONFIG="$HOME/.kube/config" helm lint tools/helm/stochology-stack
KUBECONFIG="$HOME/.kube/config" helm upgrade stochology-stack tools/helm/stochology-stack \
  --namespace stochology \
  --reuse-values \
  --wait \
  --timeout 5m

# Verify live Hub parity and service health
curl -sS --noproxy '*' http://127.0.0.1:8088/services
curl -sS --noproxy '*' http://127.0.0.1:8088/assets/i18n.js | diff -u - tools/helm/stochology-stack/files/i18n.js
```
