# Stochology Medallion Lakehouse & Multi-Database Dashboards

Read-only downstream **Medallion Lakehouse** (`Bronze` → `Silver` → `Gold`) and multi-database dashboard stack derived deterministically from `book-src/` via `tools/build_web_assets.py`. The manuscript remains the sole authority; nothing here modifies `book-src/` or normative code.

## Architecture

- **Bronze (`target/lakehouse/bronze/*.parquet`)** — Lossless raw snapshots of all 105 chapters (`00`–`104`), 35 Part V quotients (245 configurations; Stratum 0 `51`–`55` ingested in `chapters`), and the full Appendix C bibliography, Appendix D claim ledger, Appendix G.1 glossary, Appendix G.2 symbols, and tracked Lean 4 theorems.
- **Silver (`target/lakehouse/silver/*.parquet` + PostgreSQL `silver.*`)** — Normalized relational tables, `G1`/`J(7,3)` edge tables, and `silver.chunks` (`chapter`, `claim`, `glossary`) equipped with PostgreSQL `tsvector` GIN full-text search and `pgvector` HNSW (`halfvec(384)`) index (pass `--embed` to `build_lakehouse.py` for batch offline embedding generation).
- **Gold (`target/lakehouse/gold/*.parquet` + PostgreSQL `gold.*`)** — Curated analytical marts (`leontief_orders`, `stratum_regime_mart`, `entry_door_mart`, `manuscript_parts_mart`, `bibliographic_decades_mart`, `top_sources_mart`, `audit_gates_mart`, `v_vector_readiness`, `v_topology_summary`).
- **Graph (`catalog.duckdb` `graph.*` views)** — Read-only recursive SQL graph views (`v_topology_summary`, `v_g1_cone`, `v_j73_lateral_bridges`, `v_guard_site_coverage`, `v_leontief_entry_doors`, `v_theorem_traceability`) replacing Neo4j JVM for topology and `Cone(Q_i)` traversals.
- **DuckDB Catalog (`target/lakehouse/catalog.duckdb`)** — Embedded analytical database with all `bronze`, `silver`, `gold`, `graph`, and `meta.build_manifest` tables.
- **Grafana (`127.0.0.1:3000`)** — Provisioned automatically with **PostgreSQL + pgvector** (`stochology-pg`) plus the home dashboard `Stochology Medallion Lakehouse & Multi-DB Monitor`.

## Quickstart

1. Build Parquet + DuckDB + PostgreSQL serving files (no Docker required):

```bash
python3 tools/lakehouse/build_lakehouse.py --out-dir target/lakehouse
```

2. Start PostgreSQL (`pgvector:pg17`) and the Query Gateway (`127.0.0.1:8088`), or include optional Grafana (`127.0.0.1:3000`):

```bash
tools/stack/stack.sh up
tools/stack/stack.sh up --dashboards
```

Endpoints when running:

- **Services Hub & Query Gateway:** `http://127.0.0.1:8088/`
- **Grafana (Optional Dashboards):** `http://127.0.0.1:3000/`
- **PostgreSQL + pgvector:** `postgresql://stochology:stochology-dev@127.0.0.1:5432/stochology`

3. Query locally in Python / DuckDB / Polars without starting any database container:

```python
import duckdb
con = duckdb.connect("target/lakehouse/catalog.duckdb", read_only=True)
print(con.sql("SELECT * FROM gold.audit_gates_mart").df())
```

4. Stop containers cleanly (preserving persistent data in `HOST_DATA_ROOT` and `target/lakehouse/`):

```bash
tools/stack/stack.sh down
```

## Connecting External Databases in Grafana

Grafana runs optionally under `--dashboards` with Admin access (`GF_AUTH_ANONYMOUS_ORG_ROLE=Admin` on `127.0.0.1:3000`), so you can add external SQL, ClickHouse, or REST/vector databases directly under **Connections → Data sources** or add provisioning YAML files under `tools/stack/grafana/provisioning/datasources/`.
