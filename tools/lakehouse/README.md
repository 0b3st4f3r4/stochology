# Stochology Medallion Lakehouse & Multi-Database Dashboards

Read-only downstream **Medallion Lakehouse** (`Bronze` → `Silver` → `Gold`) and multi-database dashboard stack derived deterministically from `book-src/` via `tools/build_web_assets.py`. The manuscript remains the sole authority; nothing here modifies `book-src/` or normative code.

## Architecture

- **Bronze (`target/lakehouse/bronze/*.parquet`)** — Lossless raw snapshots of all 100 chapters (`00`–`99`), 35 Part V orders, 880 Appendix C sources, 313 Appendix D claims, 197 Appendix G.1 glossary terms, 50 Appendix G.2 symbols, and 11 Lean 4 theorems.
- **Silver (`target/lakehouse/silver/*.parquet` + PostgreSQL `silver.*`)** — Normalized relational tables, `G1`/`J(7,3)` edge tables, and `silver.chunks` (`chapter`, `claim`, `glossary`) equipped with PostgreSQL `tsvector` GIN full-text search and `pgvector` HNSW (`halfvec(384)`) index (pass `--embed` to `build_lakehouse.py` for batch offline embedding generation).
- **Gold (`target/lakehouse/gold/*.parquet` + PostgreSQL `gold.*`)** — Curated analytical marts (`leontief_orders`, `stratum_regime_mart`, `entry_door_mart`, `manuscript_parts_mart`, `bibliographic_decades_mart`, `top_sources_mart`, `audit_gates_mart`, `v_vector_readiness`, `v_topology_summary`).
- **Graph (`catalog.duckdb` `graph.*` views)** — Read-only recursive SQL graph views (`v_topology_summary`, `v_g1_cone`, `v_j73_lateral_bridges`, `v_guard_site_coverage`, `v_leontief_entry_doors`, `v_theorem_traceability`) replacing Neo4j JVM for topology and `Cone(L_i)` traversals.
- **DuckDB Catalog (`target/lakehouse/catalog.duckdb`)** — Embedded analytical database with all `bronze`, `silver`, `gold`, `graph`, and `meta.build_manifest` tables.
- **Grafana (`127.0.0.1:3000`)** — Provisioned automatically with **PostgreSQL + pgvector** (`stochology-pg`) and **Neo4j 5 HTTP Query API v2** (`stochology-neo4j-http` via Infinity datasource) plus the home dashboard `Stochology Medallion Lakehouse & Multi-DB Monitor`.

## Quickstart

1. Build Parquet + DuckDB + PostgreSQL serving files (no Docker required):

```bash
./tools/lakehouse/lakehouse.sh build
```

2. Start PostgreSQL (`pgvector:pg17`), load `silver`/`gold`/`meta`, and start Grafana (`127.0.0.1:3000`):

```bash
./tools/lakehouse/lakehouse.sh up
```

3. Or start **everything together** (Neo4j 5 + NeoDash + PostgreSQL/pgvector + Grafana):

```bash
./tools/lakehouse/lakehouse.sh up-all
```

Endpoints when running:

- **Grafana (Multi-DB Dashboards):** `http://127.0.0.1:3000`
- **PostgreSQL + pgvector:** `postgresql://stochology:stochology-dev@127.0.0.1:5432/stochology`
- **Neo4j Browser / Bolt (with `up-all`):** `http://127.0.0.1:7474` / `bolt://127.0.0.1:7687`
- **NeoDash Graph Explorer (with `up-all`):** `http://127.0.0.1:5005`

4. Query locally in Python / DuckDB / Polars without starting any database container:

```python
import duckdb
con = duckdb.connect("target/lakehouse/catalog.duckdb", read_only=True)
print(con.sql("SELECT * FROM gold.audit_gates_mart").df())
```

5. Stop containers cleanly (preserving `target/lakehouse/pgdata`):

```bash
./tools/lakehouse/lakehouse.sh down      # stops Postgres + Grafana
./tools/lakehouse/lakehouse.sh down-all  # also stops Neo4j + NeoDash
```

## Connecting External Databases in Grafana

Grafana starts with Admin access (`GF_AUTH_ANONYMOUS_ORG_ROLE=Admin` on `127.0.0.1:3000`), so you can add external SQL, ClickHouse, Prometheus, or REST/vector databases (Qdrant, Weaviate, etc.) directly under **Connections → Data sources** or commit additional provisioning YAML files under `tools/lakehouse/grafana/provisioning/datasources/`.
