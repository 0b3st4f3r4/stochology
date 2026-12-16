# Medallion Lakehouse & PostgreSQL/pgvector ETL (`tools/lakehouse`)

## Overview

Medallion Lakehouse builder (`build_lakehouse.py`), offline `BAAI/bge-m3` review-findings ingester (`ingest_findings_memory.py`), Docker/PostgreSQL/Grafana orchestration script (`lakehouse.sh`), and analytical SQL library (`queries.sql`). Extracts manuscript chapters, Dual Atlas topology (`G1` and `J(7,3)`), provenance ledger, symbols, and theorems into DuckDB + ZSTD Parquet (`bronze`, `silver`, `gold`, `graph`, `meta`), optionally computes vector embeddings for `silver.chunks`, and emits PostgreSQL/pgvector DDL and CSV load artifacts.

## Interface

- `build_lakehouse.py`:
  - Path & topology constants: `TOOLS_DIR`, `ROOT`, `BOOK_SRC`, `_PART_MAP`, `EXPECTED_J73_PROJECTED` (`86`), `EXPECTED_J73_LATERAL` (`42`) (`[build_lakehouse.py:TOOLS_DIR]`, `[build_lakehouse.py:BOOK_SRC]`, `[build_lakehouse.py:_PART_MAP]`, `[build_lakehouse.py:EXPECTED_J73_PROJECTED]`, `[build_lakehouse.py:EXPECTED_J73_LATERAL]`).
  - Core functions: `build_lakehouse(out_dir: Path, *, embed: bool = False, embed_model: str = 'BAAI/bge-small-en-v1.5', embed_dim: int = 384, embed_api_url: str = '', use_halfvec: bool = True) -> dict` and `main() -> int` (`[build_lakehouse.py:build_lakehouse]`, `[build_lakehouse.py:main]`).
  - Internal helpers: `_sha256_text`, `_sha256_file`, `_first_heading`, `_split_chapter_sections`, `_register_arrow`, `_write_parquet_and_manifest`, `_materialize`, `_materialize_sql`, `_postgres_schema_sql`, `_compute_chunk_embeddings`, `_reachable`, `_make_chunk` (`[build_lakehouse.py:_postgres_schema_sql]`, `[build_lakehouse.py:_compute_chunk_embeddings]`, `[build_lakehouse.py:_split_chapter_sections]`).
  - CLI flags: `--out-dir` (default `target/lakehouse`), `--allow-gate-fails`, `--embed`, `--embed-model` (default `BAAI/bge-small-en-v1.5`), `--embed-dim` (default `384`), `--embed-api-url`, `--no-halfvec` (`[build_lakehouse.py:--out-dir]`, `[build_lakehouse.py:--allow-gate-fails]`, `[build_lakehouse.py:--embed]`, `[build_lakehouse.py:--embed-model]`, `[build_lakehouse.py:--embed-dim]`, `[build_lakehouse.py:--embed-api-url]`, `[build_lakehouse.py:--no-halfvec]`).
  - DuckDB & PostgreSQL schemas/tables/views (`[build_lakehouse.py:build_lakehouse]`, `[build_lakehouse.py:_postgres_schema_sql]`):
    - `bronze`: `chapters`, `orders`, `sources`, `claims`, `glossary`, `symbols`, `theorems`.
    - `silver`: `chapters`, `orders`, `guard_sites`, `entry_doors`, `entry_door_orders`, `edges_g1`, `edges_j73`, `sources`, `claims`, `glossary`, `symbols`, `theorems`, `theorem_chapters`, `chunks` (with `tsv` GIN index `idx_silver_chunks_tsv`, B-tree `idx_silver_chunks_source_type`, HNSW `idx_silver_chunks_embedding_hnsw`).
    - `gold`: `leontief_orders`, `stratum_regime_mart`, `entry_door_mart`, `manuscript_parts_mart`, `bibliographic_decades_mart`, `top_sources_mart`, `audit_gates_mart`, plus views `v_vector_readiness`, `v_topology_summary`, `v_lake_vector_summary`.
    - `graph` (DuckDB views): `v_topology_summary`, `v_g1_cone`, `v_j73_lateral_bridges`, `v_guard_site_coverage`, `v_leontief_entry_doors`, `v_theorem_traceability`.
    - `meta`: `build_manifest`.
- `ingest_findings_memory.py`:
  - Core functions: `parse_review_file`, `collect_findings_records`, `sync_findings_to_pg`, `main` with `--reports-dir`, `--model`, `--batch-size`, `--device`, `--dry-run`, and `add_pg_args` flags (`[ingest_findings_memory.py:parse_review_file]`, `[ingest_findings_memory.py:collect_findings_records]`, `[ingest_findings_memory.py:sync_findings_to_pg]`).
- `lakehouse.sh`:
  - CLI subcommands (`usage`): `build`, `seed`, `up`, `down`, `reset`, `status`, `logs [postgres|grafana]`, `psql [file.sql]`, `duckdb [sql]`, `help|-h|--help` (`[lakehouse.sh:usage]`).
  - Environment overrides: `LAKEHOUSE_NET`, `PG_CONTAINER`, `PG_IMAGE`, `PG_PORT`, `PG_DB`, `PG_USER`, `PG_PASSWORD`, `GRAFANA_CONTAINER`, `GRAFANA_IMAGE`, `GRAFANA_PORT`, `DATA_ROOT`, `AUTO_SEED` (`[lakehouse.sh:LAKEHOUSE_NET]`, `[lakehouse.sh:PG_CONTAINER]`, `[lakehouse.sh:DATA_ROOT]`).
  - Shell handlers: `ensure_network`, `wait_for_postgres`, `wait_for_grafana`, `cmd_build`, `cmd_seed`, `cmd_up`, `cmd_down`, `cmd_reset`, `cmd_status`, `cmd_logs`, `cmd_psql`, `cmd_duckdb` (`[lakehouse.sh:cmd_build]`, `[lakehouse.sh:cmd_seed]`, `[lakehouse.sh:cmd_up]`).
- `queries.sql`:
  - DuckDB queries `A1`–`A4` (with `A4` selecting `part`, `chapter_count`, `total_words`, `total_lines` from `gold.manuscript_parts_mart`), PostgreSQL FTS/vector queries `B1`–`B3`, and DuckDB graph queries `C1`–`C4` (`[queries.sql:meta.build_manifest]`, `[queries.sql:gold_audit_gates_mart.parquet]`, `[queries.sql:gold.leontief_orders]`, `[queries.sql:gold.manuscript_parts_mart]`, `[queries.sql:silver.chunks]`, `[queries.sql:graph.v_g1_cone]`).

## Invariants

- `gold.audit_gates_mart` enforces 6 corpus/topology gates: 100 `silver.chapters`, 35 `silver.orders` (245 total fibers, 105 endo, 140 exo), 83 `silver.edges_g1` with acyclic `G1` DAG verified via Kahn's algorithm, `silver.edges_j73` checked against independent Quotient-1 constants `EXPECTED_J73_PROJECTED = 86` and `EXPECTED_J73_LATERAL = 42` (`COUNT(*) = 86`, `COUNT(*) = 42`), and 7 primary anchor sites; `gold.manuscript_parts_mart` retires `avg_words_per_chapter`; `main` exits `1` on any `FAIL` unless `--allow-gate-fails` is set (`[build_lakehouse.py:EXPECTED_J73_PROJECTED]`, `[build_lakehouse.py:EXPECTED_J73_LATERAL]`, `[build_lakehouse.py:build_lakehouse]`, `[build_lakehouse.py:main]`).
- `graph.v_g1_cone` caps recursive ancestor traversal at `c.hops < 35`, and `queries.sql:A3` orders `gold.leontief_orders` by `sig_min ASC, id ASC` (`[build_lakehouse.py:build_lakehouse]`, `[queries.sql:gold.leontief_orders]`).
- `_split_chapter_sections` splits only on unfenced `## ` headings (preserving `Overview` for leading text and dropping empty sections); `_write_parquet_and_manifest` writes ZSTD Parquet to `<out_dir>/<layer>/<layer>_<table_name>.parquet`; DuckDB is built in `catalog.duckdb.tmp` and promoted atomically via `os.replace` (`[build_lakehouse.py:_split_chapter_sections]`, `[build_lakehouse.py:_write_parquet_and_manifest]`, `[build_lakehouse.py:build_lakehouse]`).
- `_postgres_schema_sql` enforces `PRIMARY KEY`/`NOT NULL` constraints, generates stored English `tsvector` on `silver.chunks.tsv`, alters `silver.chunks.embedding` when vector type/dimension changes, and guards `gold.v_lake_vector_summary` with `to_regclass` checks across all four `lake.*` tables (`[build_lakehouse.py:_postgres_schema_sql]`).
- `_compute_chunk_embeddings` raises `ValueError` if any returned vector length differs from `embed_dim` (`[build_lakehouse.py:_compute_chunk_embeddings]`).
- `ingest_findings_memory.py` sets `HF_HUB_OFFLINE=1`, loads `SentenceTransformer(..., local_files_only=True)` (`1024-d` `BAAI/bge-m3`, CUDA half-precision with CPU OOM fallback), preserves legacy `2026-11-23` rows in `lake.findings_memory`, deduplicates by `(finding_id, section_id)`, and upserts only rows whose `content_sha256` is new or changed (`[ingest_findings_memory.py:collect_findings_records]`, `[ingest_findings_memory.py:sync_findings_to_pg]`).
- `lakehouse.sh` runs under `set -euo pipefail`, binds container ports exclusively to `127.0.0.1`, guards `cmd_reset` with `assert_safe_data_root "$DATA_ROOT" "$REPO_ROOT"`, seeds PostgreSQL inside `--single-transaction` with `ON_ERROR_STOP=1`, and opens `catalog.duckdb` in `read_only=True` mode in `cmd_duckdb` (`[lakehouse.sh:set]`, `[lakehouse.sh:cmd_seed]`, `[lakehouse.sh:cmd_reset]`, `[lakehouse.sh:cmd_duckdb]`).

## Side Effects

- Importing `build_lakehouse.py` prepends `TOOLS_DIR` to `sys.path` if absent (`[build_lakehouse.py:sys.path]`).
- `build_lakehouse` reads `[0-9][0-9]-*.md` from `BOOK_SRC`, writes Parquet files, `catalog.duckdb`, `manifest.json`, `postgres/schema_postgres.sql`, `postgres/tables.txt`, and `postgres/csv/{schema}__{tbl}.csv` under `out_dir`, and optionally issues batched HTTP POST requests (`embed_api_url`) or loads `SentenceTransformer` (`[build_lakehouse.py:build_lakehouse]`, `[build_lakehouse.py:_compute_chunk_embeddings]`).
- `lakehouse.sh` creates Docker network `$LAKEHOUSE_NET`, manages `$PG_CONTAINER` and `$GRAFANA_CONTAINER`, creates/deletes `$DATA_ROOT` directories, and executes SQL/DDL against PostgreSQL or DuckDB (`[lakehouse.sh:ensure_network]`, `[lakehouse.sh:cmd_up]`, `[lakehouse.sh:cmd_down]`, `[lakehouse.sh:cmd_reset]`).

## Verification

- Run: `ruff check tools/`
- Run: `python3 -m coverage run -m unittest discover -s tools -p "test_*.py" && python3 -m coverage report`
