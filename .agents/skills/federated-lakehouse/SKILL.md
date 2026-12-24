---
name: federated-lakehouse
description: Query the read-only Federated Stochology Query Gateway (http://127.0.0.1:8088) across DuckDB Medallion/graph.* views and PostgreSQL silver.*/gold.*/lake.*/review.*/ops.* tables without hitting proxy or payload traps.
---

# Federated Lakehouse Skill (`tools/stack` Compose Stack)

Use this skill whenever an audit, triage, proof parity check, or editorial query needs cross-corpus metrics, dependency cones, Part V quotients, review verdicts, or `1024-d` semantic vectors from the consolidated Stochology Query Gateway.

**Authority rule:** Chapters in `book-src/` always govern derived artifacts (`lh.*`, `pg.*`, `data-catalog.json`). When a derived count disagrees with `book-src/`, inspect `book-src/` and report the divergence downstream.

---

## 1. Exact Endpoint & Request Contract

- **Base URL (inside container & host):** `http://127.0.0.1:8088`
- **Mandatory proxy bypass in `curl`:** always pass `--noproxy '*'` for `127.0.0.1` so `HTTP_PROXY`/`HTTPS_PROXY` env vars never intercept local traffic.
- **Discovery endpoints:**
  - `GET http://127.0.0.1:8088/health` — gateway & DuckDB/Postgres attach health
  - `GET http://127.0.0.1:8088/services` — live status of enabled stack services (`postgres` and `query-gateway` by default; optional `grafana` via `--dashboards` and optional native `openclaw`)
  - `GET http://127.0.0.1:8088/catalog` — full dataset catalog (`GET /catalog/search?q=<term>` for keyword filtering)
- **Read-only SQL endpoint (`POST /query`):**
  - **Exact JSON key is `"sql"` (NEVER `"query"`):**
    ```bash
    curl -sS --noproxy '*' -X POST http://127.0.0.1:8088/query \
      -H 'Content-Type: application/json' \
      -d '{"sql": "SELECT * FROM lh.graph.v_topology_summary", "limit": 500}'
    ```
  - Read-only `SELECT` / `WITH` only (`limit` up to `500` rows per call). Never expect Neo4j (`/cypher` is retired) or Qdrant/TEI containers.

---

## 2. Schemas & Layer Separation

1. **`lh.bronze.*`, `lh.silver.*`, `lh.gold.*`, `lh.meta.*` (DuckDB / Parquet Medallion):**
   - Authoritative derived manuscript/math tables built by `tools/lakehouse/build_lakehouse.py`.
   - Note on `lh.gold.leontief_orders`: **28 of 35 quotients tie at `sig_min = 0`**. NEVER pick a single `ORDER BY sig_min ASC LIMIT 1` row and call it *the* minimum quotient; always aggregate with `WHERE sig_min = (SELECT MIN(sig_min) FROM lh.gold.leontief_orders)` or `GROUP BY sig_min`.
2. **`lh.graph.*` (DuckDB Graph Views — replaces retired Neo4j):**
   - `lh.graph.v_topology_summary` — `(orders=35, g1_edges=83, j73_edges=86, lateral_bridges=42)`
   - `lh.graph.v_g1_cone` — recursive ancestral `Cone(Q_i)` closure over `silver.edges_g1`
   - `lh.graph.v_j73_lateral_bridges` — lateral $P_7 \square J(7,3)$ cross-cone bridges
   - `lh.graph.v_guard_site_coverage` — `T1`–`T7` coverage across Part VI & Part VII
   - `lh.graph.v_leontief_entry_doors` — entry-door `min(E, V, G)` rollups
   - `lh.graph.v_theorem_traceability` — Lean 4 theorems × chapters × Part V orders
3. **Semantic Vectors (`pg.lake.*` vs `pg.gold.v_vector_readiness`):**
   - **`pg.gold.v_lake_vector_summary` & `pg.lake.*`** (**active `1024-d` `BAAI/bge-m3` pgvector corpus — replaces retired Qdrant**):
     - `pg.lake.sections_semantic` (`906` vectors)
     - `pg.lake.definitions_propositions` (`1,596` vectors)
     - `pg.lake.claims_sources` (`313` vectors)
     - `pg.lake.findings_memory` (`2,048` vectors) — total **`4,863`** active `1024-d` vectors.
   - **`pg.gold.v_vector_readiness`:** tracks `silver.chunks` (`384-d` `halfvec` HNSW + FTS `tsv` GIN). Seeing `embedded_chunks = 0` on `silver.chunks` means the optional batch `--embed` flag on `silver.chunks` was skipped; **check `pg.gold.v_lake_vector_summary` before concluding the stack has no embeddings**.
4. **`pg.review.*` (MVCC PostgreSQL mirror of Review Blackboard SQLite):**
   - Read-only mirror of all 20 review tables (`chapters`, `sections`, `arbiter_verdicts`, `review_proposals`, `graph_nodes`, `graph_edges`, `graph_hyperedges`, `book_snapshot`, `pilot_budget_log`, `outbox_events`).
5. **`pg.ops.*` (OpenClaw ops telemetry):**
   - Sanitized agent, session, cron, boot, and log summaries (`ops.agents`, `ops.sessions`, `ops.cron_jobs`, `ops.audit_events`, `ops.gateway_boots`, `ops.log_summary`, `ops.sync_runs`).

---

## 3. Canonical Verification Queries

```sql
-- 1. Graph topology summary (DuckDB)
SELECT * FROM lh.graph.v_topology_summary;

-- 2. Full ancestral cone size for a quotient (e.g., S7R5)
SELECT target_id, COUNT(*) AS ancestor_count, MAX(depth) AS max_depth
FROM lh.graph.v_g1_cone
WHERE target_id = 'S7R5'
GROUP BY target_id;

-- 3. Non-compensatory Leontief tie check (do NOT use LIMIT 1 alone)
SELECT sig_min, COUNT(*) AS quotient_count
FROM lh.gold.leontief_orders
GROUP BY sig_min
ORDER BY sig_min ASC;

-- 4. Active 1024-d pgvector corpus vs silver.chunks FTS readiness
SELECT * FROM pg.gold.v_lake_vector_summary ORDER BY corpus_table;
SELECT * FROM pg.gold.v_vector_readiness ORDER BY source_type;

-- 5. Current review blackboard chapter verdicts
SELECT COALESCE(chapter_verdict, 'PENDING') AS verdict, COUNT(*) AS chapters
FROM pg.review.chapters
GROUP BY 1
ORDER BY chapters DESC;
```
