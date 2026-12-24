# Stochology Services Hub & Federated Query Gateway

The **Services Hub** (`http://127.0.0.1:8088/`) is the read-only operational entry point for the lightweight `tools/stack/` Docker Compose deployment (`stochology-query-gateway`). It combines three surfaces in one container:

1. **Services Hub (`/`):** Exception-first Dark Cockpit monitoring enabled services (`postgres` and `query-gateway` by default; `grafana` under `--dashboards`; native `openclaw` when detected/enabled).
2. **Data Catalog & Federated SQL Workbench (`/catalog`):** Interactive schema/lineage explorer and read-only DuckDB SQL workbench spanning Medallion Parquet/DuckDB (`lh.*`), PostgreSQL + `pgvector` (`pg.*`), and the optional Review Blackboard SQLite mirror (`review.*`).
3. **Federated HTTP & OpenAPI 3.1 API:** Machine-readable service probes, catalog metadata, and read-only SQL execution (`POST /query`, `json`/`arrays`/`tsv`).

> **Authority Rule:** Chapters under `book-src/` govern all derived artifacts (`lh.*`, `pg.*`, `review.*`, and `data-catalog.json`). The Hub and Query Gateway are strictly read-only inspection surfaces.

## Architecture

```mermaid
flowchart LR
  Browser["Browser UI<br/>(12 Languages · EN Default · AR RTL)"] -->|HTTP :8088| GW["stochology-query-gateway<br/>(DuckDB 1.5.5 Read-Only)"]
  CLI["CLI / curl --noproxy '*' /<br/>Agents"] -->|POST /query<br/>json / arrays / tsv| GW

  GW -->|ATTACH READ_ONLY| LH["DuckDB + ZSTD Parquet<br/>(lh.bronze · lh.silver · lh.gold · lh.graph)"]
  GW -->|ATTACH READ_ONLY| PG["PostgreSQL 17 + pgvector<br/>(pg.silver · pg.gold · pg.ops · pg.review · pg.lake)"]
  GW -.->|Optional READ_ONLY| REV["Review Blackboard SQLite<br/>(review.*)"]

  GW -.->|When enabled (--dashboards)| GF["Grafana OSS (:3000)"]
  GW -.->|When detected/enabled| OC["Native OpenClaw (:18789)"]
```

## Quick Query Examples

```bash
curl -sS --noproxy '*' -X POST http://127.0.0.1:8088/query \
  -H 'Content-Type: application/json' \
  -d '{"sql": "SELECT * FROM lh.graph.v_topology_summary", "format": "tsv"}'

curl -sS --noproxy '*' -X POST http://127.0.0.1:8088/query \
  -H 'Content-Type: application/json' \
  -d '{"sql": "SELECT * FROM pg.gold.v_lake_vector_summary ORDER BY corpus_table", "format": "tsv"}'
```

## HTTP API Endpoints

| Method & Path | Purpose | Cache / TTL |
| :--- | :--- | :--- |
| `GET /` | Services Hub UI (`hub.html`) | `mtime` |
| `GET /hub` | Redirect (`302`) to `/` | — |
| `GET /catalog` | Data Catalog UI (`catalog.html`) or JSON (`Accept: application/json` / `?format=json`) | `mtime` |
| `GET /assets/{file}` | `tokens.css`, `ui.css`, `i18n.js`, `ui.js`, `favicon.svg` | `mtime` |
| `GET /services` | Live parallel health & latency probe across enabled services | `5.0 s` |
| `GET /health` | Gateway health, DuckDB version, attached catalogs | `5.0 s` |
| `GET /digest` | Non-compensatory Leontief cluster & data digest | `15.0 s` |
| `GET /catalogs` | Live attached DuckDB/PostgreSQL/SQLite tables & Parquet files | `15.0 s` |
| `GET /catalog.json` | Machine-readable Data Catalog JSON | `mtime` |
| `GET /catalog/search` | Search by `q`, `source`, `layer`, `tag` | — |
| `GET /catalog/{dataset_id}` | Schema, lineage, tags, sample queries | — |
| `GET /openapi.json` | OpenAPI 3.1.0 specification | — |
| `POST /query` | Single-statement read-only SQL (`json`, `arrays`, or `tsv`) | Ephemeral conn |

## Read-Only Sandbox & Bounds

Enforced in [`gateway/query_gateway.py`](./gateway/query_gateway.py):

- Single-statement read-only AST guard (`SELECT`/`WITH`/`SHOW`/`DESCRIBE`/`DESC`/`EXPLAIN`/`SUMMARIZE`/`VALUES`/`FROM`/`TABLE`); rejects mutation/admin keywords and host-filesystem/introspection functions.
- DuckDB locks `allowed_directories` to `/lakehouse/{bronze,silver,gold}`, disables external access and extension auto-install/autoload, and sets `lock_configuration = true`.
- Bounds: `256 KiB` body, `500` default / `5,000` max rows, `10.0 s` query timeout, `16` concurrent requests, `512MB` memory limit, `2` threads.
- Loopback CORS only (`http://127.0.0.1:*`, `http://localhost:*`), and `POSTGRES_PASSWORD` scrubbed as `[REDACTED]`.
