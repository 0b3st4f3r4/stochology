#!/usr/bin/env python3
"""Build the Stochology Medallion Lakehouse (Bronze -> Silver -> Gold).

Outputs:
  - <out-dir>/bronze/*.parquet
  - <out-dir>/silver/*.parquet
  - <out-dir>/gold/*.parquet
  - <out-dir>/catalog.duckdb
  - <out-dir>/manifest.json
  - <out-dir>/postgres/schema_postgres.sql
  - <out-dir>/postgres/csv/*.csv
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tomllib
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pyarrow as pa

TOOLS_DIR = Path(__file__).resolve().parents[1]
ROOT = TOOLS_DIR.parent
BOOK_SRC = ROOT / "book-src"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from _stoch_corpus import (
    chapter_part as _chapter_part,
)
from _stoch_corpus import (
    clean_md_inline,
    extract_claim_source_key,
    group_source_aliases,
    http_json,
    resolve_out_dir,
)
from _stoch_corpus import (
    git_head as _git_head,
)
from build_web_assets import (
    APP_G,
    TABLE_SEP_RE,
    _split_md_table_row,
    build_atlas_json,
    build_provenance_json,
)

_PART_MAP = {
    "Prologue": 0,
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "VIII": 8,
    "Epilogue": 9,
}

# Independent Quotient-1 topology constants for gold.audit_gates_mart.
EXPECTED_J73_PROJECTED = 86
EXPECTED_J73_LATERAL = 42

CASE_CHAPTER_LINK_RE = re.compile(r"\[(\d{1,3})\]\((?:\./)?(\d{1,3})-[^)]+\.md(?:#[^)]*)?\)")


def _parse_appendix_g_cases(app_g_text: str) -> list[dict]:
    """Parse Appendix G.3 Index of Historical and Empirical Cases table rows."""
    cases: list[dict] = []
    in_g3 = False
    seen_sep = False
    for line in app_g_text.splitlines():
        s = line.strip()
        if re.match(r"^##\s+G\.3\b", s):
            in_g3 = True
            seen_sep = False
            continue
        if in_g3 and re.match(r"^##\s+", s):
            break
        if not in_g3 or not s.startswith("|"):
            continue
        if TABLE_SEP_RE.match(s):
            seen_sep = True
            continue
        if not seen_sep:
            continue
        cells = _split_md_table_row(s)
        if len(cells) < 4:
            continue
        case_name = clean_md_inline(cells[0])
        if not case_name or case_name.lower() == "case / empirical study":
            continue
        chapters = sorted({int(m.group(2)) for m in CASE_CHAPTER_LINK_RE.finditer(cells[3])})
        cases.append(
            {
                "id": f"CASE{len(cases) + 1:03d}",
                "case_name": case_name,
                "region_period": clean_md_inline(cells[1]),
                "theme": clean_md_inline(cells[2]),
                "chapters": chapters,
            }
        )
    return cases


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _first_heading(raw_md: str, fallback: str) -> str:
    for line in raw_md.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def _split_chapter_sections(raw_md: str) -> list[tuple[str, str]]:
    """Split markdown chapter into (section_title, body_text) chunks on ## headings."""
    sections: list[tuple[str, list[str]]] = []
    current_title = "Overview"
    buf: list[str] = []
    in_fence = False
    for line in raw_md.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
        if not in_fence and line.startswith("## "):
            body = "\n".join(buf).strip()
            if body:
                sections.append((current_title, body))
            current_title = line[3:].strip()
            buf = []
        else:
            buf.append(line)
    tail = "\n".join(buf).strip()
    if tail:
        sections.append((current_title, tail))
    return sections


def _register_arrow(
    con: duckdb.DuckDBPyConnection,
    name: str,
    rows: list[dict],
    schema: pa.Schema,
) -> None:
    cols = {field.name: [r.get(field.name) for r in rows] for field in schema}
    table = pa.Table.from_pydict(cols, schema=schema)
    con.register(name, table)


def _write_parquet_and_manifest(
    con: duckdb.DuckDBPyConnection,
    out_dir: Path,
    layer: str,
    table_name: str,
    row_count: int,
    built_at: str,
    git_head: str,
    manifest_rows: list[dict],
) -> None:
    fq = f"{layer}.{table_name}"
    pq_dir = out_dir / layer
    pq_dir.mkdir(parents=True, exist_ok=True)
    pq_path = pq_dir / f"{layer}_{table_name}.parquet"
    pq_sql = str(pq_path).replace("'", "''")
    con.execute(f"COPY {fq} TO '{pq_sql}' (FORMAT PARQUET, COMPRESSION ZSTD)")

    manifest_rows.append(
        {
            "built_at_utc": built_at,
            "git_head": git_head,
            "layer": layer,
            "table_name": table_name,
            "parquet_path": pq_path.relative_to(out_dir).as_posix(),
            "row_count": row_count,
            "file_bytes": pq_path.stat().st_size,
            "sha256": _sha256_file(pq_path),
        }
    )


def _materialize(
    con: duckdb.DuckDBPyConnection,
    out_dir: Path,
    layer: str,
    table_name: str,
    rows: list[dict],
    schema: pa.Schema,
    built_at: str,
    git_head: str,
    manifest_rows: list[dict],
    *,
    write_parquet: bool = True,
) -> None:
    tmp_name = f"_tmp_{layer}_{table_name}"
    _register_arrow(con, tmp_name, rows, schema)
    con.execute(f"CREATE OR REPLACE TABLE {layer}.{table_name} AS SELECT * FROM {tmp_name}")
    con.unregister(tmp_name)
    if write_parquet:
        _write_parquet_and_manifest(con, out_dir, layer, table_name, len(rows), built_at, git_head, manifest_rows)


def _materialize_sql(
    con: duckdb.DuckDBPyConnection,
    out_dir: Path,
    layer: str,
    table_name: str,
    sql: str,
    built_at: str,
    git_head: str,
    manifest_rows: list[dict],
    recorded_tables: list[tuple[str, str]] | None = None,
) -> int:
    fq = f"{layer}.{table_name}"
    con.execute(f"CREATE OR REPLACE TABLE {fq} AS {sql}")
    row_count = int(con.execute(f"SELECT count(*) FROM {fq}").fetchone()[0])
    _write_parquet_and_manifest(con, out_dir, layer, table_name, row_count, built_at, git_head, manifest_rows)
    if recorded_tables is not None:
        recorded_tables.append((layer, table_name))
    return row_count


def _postgres_schema_sql(embed_dim: int = 384, use_halfvec: bool = True) -> str:
    vec_type = "halfvec" if use_halfvec else "vector"
    op_class = "halfvec_cosine_ops" if use_halfvec else "vector_cosine_ops"
    return f"""-- Stochology Medallion Lakehouse (Serving Layer: Silver + Gold + Meta)
-- Generated deterministically by tools/lakehouse/build_lakehouse.py

CREATE EXTENSION IF NOT EXISTS vector;

CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;
CREATE SCHEMA IF NOT EXISTS meta;

CREATE TABLE IF NOT EXISTS silver.chapters (
    num INTEGER PRIMARY KEY,
    file TEXT NOT NULL,
    part TEXT NOT NULL,
    title TEXT NOT NULL,
    word_count INTEGER NOT NULL,
    line_count INTEGER NOT NULL,
    order_id TEXT,
    stratum TEXT,
    sha256 TEXT NOT NULL,
    has_formal_note BOOLEAN NOT NULL DEFAULT FALSE
);

ALTER TABLE silver.chapters ADD COLUMN IF NOT EXISTS has_formal_note BOOLEAN NOT NULL DEFAULT FALSE;

CREATE TABLE IF NOT EXISTS silver.formal_notes (
    ch INTEGER PRIMARY KEY,
    file TEXT NOT NULL,
    part TEXT NOT NULL,
    title TEXT NOT NULL,
    word_count INTEGER NOT NULL,
    sha256 TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.orders (
    id TEXT PRIMARY KEY,
    ch INTEGER NOT NULL,
    file TEXT NOT NULL,
    stratum TEXT NOT NULL,
    stratum_rank INTEGER NOT NULL,
    name TEXT NOT NULL,
    primary_site TEXT NOT NULL,
    regime TEXT NOT NULL,
    sig_e INTEGER NOT NULL,
    sig_v INTEGER NOT NULL,
    sig_g INTEGER NOT NULL,
    sig_min INTEGER NOT NULL,
    binding_axes TEXT NOT NULL,
    cone_size INTEGER NOT NULL,
    downstream_count INTEGER NOT NULL,
    lateral_degree INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.guard_sites (
    id TEXT PRIMARY KEY,
    window_label TEXT NOT NULL,
    title TEXT NOT NULL,
    note TEXT NOT NULL,
    laminar_ch INTEGER NOT NULL,
    superposed_ch INTEGER NOT NULL,
    primary_order_count INTEGER NOT NULL,
    total_order_count INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.entry_doors (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    order_count INTEGER NOT NULL,
    keystone_count INTEGER NOT NULL,
    exposed_count INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.entry_door_orders (
    door_id TEXT NOT NULL,
    order_id TEXT NOT NULL,
    PRIMARY KEY (door_id, order_id)
);

CREATE TABLE IF NOT EXISTS silver.edges_g1 (
    src TEXT NOT NULL,
    dst TEXT NOT NULL,
    PRIMARY KEY (src, dst)
);

CREATE TABLE IF NOT EXISTS silver.edges_j73 (
    src TEXT NOT NULL,
    dst TEXT NOT NULL,
    is_lateral BOOLEAN NOT NULL,
    direct BOOLEAN NOT NULL,
    cross_stratum BOOLEAN NOT NULL,
    PRIMARY KEY (src, dst)
);

CREATE TABLE IF NOT EXISTS silver.sources (
    id TEXT PRIMARY KEY,
    author TEXT NOT NULL,
    year_raw TEXT NOT NULL,
    year_num INTEGER,
    decade INTEGER,
    entry TEXT NOT NULL,
    doi TEXT NOT NULL,
    claim_count INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.claims (
    id TEXT PRIMARY KEY,
    claim TEXT NOT NULL,
    source_label TEXT NOT NULL,
    source_id TEXT,
    report TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.glossary (
    id TEXT PRIMARY KEY,
    term TEXT NOT NULL,
    definition TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.cases (
    id TEXT PRIMARY KEY,
    case_name TEXT NOT NULL,
    region_period TEXT NOT NULL,
    theme TEXT NOT NULL,
    chapter_count INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.case_chapters (
    case_id TEXT NOT NULL,
    ch INTEGER NOT NULL,
    PRIMARY KEY (case_id, ch)
);

CREATE TABLE IF NOT EXISTS silver.symbols (
    id TEXT PRIMARY KEY,
    plain TEXT NOT NULL,
    latex TEXT NOT NULL,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    collision BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.theorems (
    id TEXT PRIMARY KEY,
    plane TEXT NOT NULL,
    note TEXT NOT NULL,
    sig TEXT NOT NULL,
    module TEXT NOT NULL,
    chapter_count INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS silver.theorem_chapters (
    theorem_id TEXT NOT NULL,
    ch INTEGER NOT NULL,
    PRIMARY KEY (theorem_id, ch)
);

CREATE TABLE IF NOT EXISTS silver.chunks (
    chunk_id TEXT PRIMARY KEY,
    source_type TEXT NOT NULL,
    source_ref TEXT NOT NULL,
    title TEXT NOT NULL,
    section TEXT NOT NULL,
    text TEXT NOT NULL,
    word_count INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    tsv tsvector GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(title, '') || ' ' || coalesce(section, '') || ' ' || coalesce(text, ''))
    ) STORED,
    embedding {vec_type}({embed_dim})
);

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM pg_attribute a
        JOIN pg_class c ON c.oid = a.attrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'silver'
          AND c.relname = 'chunks'
          AND a.attname = 'embedding'
          AND format_type(a.atttypid, a.atttypmod) <> '{vec_type}({embed_dim})'
    ) THEN
        DROP INDEX IF EXISTS silver.idx_silver_chunks_embedding_hnsw;
        DROP VIEW IF EXISTS gold.v_vector_readiness;
        ALTER TABLE silver.chunks
            ALTER COLUMN embedding TYPE {vec_type}({embed_dim})
            USING NULL::{vec_type}({embed_dim});
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_silver_chunks_tsv ON silver.chunks USING GIN (tsv);
CREATE INDEX IF NOT EXISTS idx_silver_chunks_source_type ON silver.chunks (source_type);
CREATE INDEX IF NOT EXISTS idx_silver_chunks_embedding_hnsw ON silver.chunks USING hnsw (embedding {op_class});

CREATE TABLE IF NOT EXISTS gold.leontief_orders (
    id TEXT PRIMARY KEY,
    ch INTEGER NOT NULL,
    stratum TEXT NOT NULL,
    name TEXT NOT NULL,
    primary_site TEXT NOT NULL,
    regime TEXT NOT NULL,
    sig_e INTEGER NOT NULL,
    sig_v INTEGER NOT NULL,
    sig_g INTEGER NOT NULL,
    sig_min INTEGER NOT NULL,
    binding_axes TEXT NOT NULL,
    cone_size INTEGER NOT NULL,
    downstream_count INTEGER NOT NULL,
    lateral_degree INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS gold.stratum_regime_mart (
    stratum TEXT NOT NULL,
    stratum_rank INTEGER NOT NULL,
    regime TEXT NOT NULL,
    order_count INTEGER NOT NULL,
    sum_e INTEGER NOT NULL,
    sum_v INTEGER NOT NULL,
    sum_g INTEGER NOT NULL,
    PRIMARY KEY (stratum, regime)
);

CREATE TABLE IF NOT EXISTS gold.entry_door_mart (
    door_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    order_count INTEGER NOT NULL,
    keystone_count INTEGER NOT NULL,
    exposed_count INTEGER NOT NULL
);

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM pg_attribute a
        JOIN pg_class c ON c.oid = a.attrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'gold'
          AND c.relname = 'manuscript_parts_mart'
          AND a.attnum > 0
          AND NOT a.attisdropped
          AND a.attname NOT IN ('part_order', 'part', 'chapter_count', 'total_words', 'total_lines')
    ) THEN
        DROP TABLE gold.manuscript_parts_mart CASCADE;
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS gold.manuscript_parts_mart (
    part_order INTEGER NOT NULL,
    part TEXT PRIMARY KEY,
    chapter_count INTEGER NOT NULL,
    total_words INTEGER NOT NULL,
    total_lines INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS gold.bibliographic_decades_mart (
    decade INTEGER PRIMARY KEY,
    source_count INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS gold.top_sources_mart (
    id TEXT PRIMARY KEY,
    author TEXT NOT NULL,
    year_raw TEXT NOT NULL,
    doi TEXT NOT NULL,
    claim_count INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS gold.cases_mart (
    id TEXT PRIMARY KEY,
    case_name TEXT NOT NULL,
    region_period TEXT NOT NULL,
    theme TEXT NOT NULL,
    chapter_count INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS gold.audit_gates_mart (
    gate TEXT PRIMARY KEY,
    observed INTEGER NOT NULL,
    expected INTEGER NOT NULL,
    verdict TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meta.build_manifest (
    built_at_utc TEXT NOT NULL,
    git_head TEXT NOT NULL,
    layer TEXT NOT NULL,
    table_name TEXT NOT NULL,
    parquet_path TEXT NOT NULL,
    row_count INTEGER NOT NULL,
    file_bytes BIGINT NOT NULL,
    sha256 TEXT NOT NULL,
    PRIMARY KEY (layer, table_name)
);

CREATE OR REPLACE VIEW gold.v_vector_readiness AS
SELECT
    source_type,
    COUNT(*)::INTEGER AS total_chunks,
    COUNT(tsv)::INTEGER AS fts_ready_chunks,
    COUNT(embedding)::INTEGER AS embedded_chunks
FROM silver.chunks
GROUP BY source_type
ORDER BY source_type;

CREATE OR REPLACE VIEW gold.v_topology_summary AS
SELECT
    (SELECT COUNT(*)::INTEGER FROM silver.orders) AS orders,
    (SELECT COUNT(*)::INTEGER FROM silver.edges_g1) AS g1_edges,
    (SELECT COUNT(*)::INTEGER FROM silver.edges_j73) AS j73_edges,
    (SELECT COUNT(*)::INTEGER FROM silver.edges_j73 WHERE is_lateral) AS lateral_bridges;

DO $$
BEGIN
    IF to_regclass('lake.sections_semantic') IS NOT NULL
       AND to_regclass('lake.definitions_propositions') IS NOT NULL
       AND to_regclass('lake.claims_sources') IS NOT NULL
       AND to_regclass('lake.findings_memory') IS NOT NULL THEN
        EXECUTE $lake_view$
            CREATE OR REPLACE VIEW gold.v_lake_vector_summary AS
            SELECT
                'lake.sections_semantic'::TEXT AS corpus_table,
                COUNT(*)::INTEGER AS total_rows,
                COUNT(embedding)::INTEGER AS embedded_rows,
                COALESCE(MAX(vector_dims(embedding)), 1024)::INTEGER AS vector_dim,
                'BAAI/bge-m3'::TEXT AS embedding_model
            FROM lake.sections_semantic
            UNION ALL
            SELECT
                'lake.definitions_propositions'::TEXT AS corpus_table,
                COUNT(*)::INTEGER AS total_rows,
                COUNT(embedding)::INTEGER AS embedded_rows,
                COALESCE(MAX(vector_dims(embedding)), 1024)::INTEGER AS vector_dim,
                'BAAI/bge-m3'::TEXT AS embedding_model
            FROM lake.definitions_propositions
            UNION ALL
            SELECT
                'lake.claims_sources'::TEXT AS corpus_table,
                COUNT(*)::INTEGER AS total_rows,
                COUNT(embedding)::INTEGER AS embedded_rows,
                COALESCE(MAX(vector_dims(embedding)), 1024)::INTEGER AS vector_dim,
                'BAAI/bge-m3'::TEXT AS embedding_model
            FROM lake.claims_sources
            UNION ALL
            SELECT
                'lake.findings_memory'::TEXT AS corpus_table,
                COUNT(*)::INTEGER AS total_rows,
                COUNT(embedding)::INTEGER AS embedded_rows,
                COALESCE(MAX(vector_dims(embedding)), 1024)::INTEGER AS vector_dim,
                'BAAI/bge-m3'::TEXT AS embedding_model
            FROM lake.findings_memory
        $lake_view$;
    ELSE
        EXECUTE $lake_view$
            CREATE OR REPLACE VIEW gold.v_lake_vector_summary AS
            SELECT
                NULL::TEXT AS corpus_table,
                0::INTEGER AS total_rows,
                0::INTEGER AS embedded_rows,
                1024::INTEGER AS vector_dim,
                'BAAI/bge-m3'::TEXT AS embedding_model
            WHERE FALSE
        $lake_view$;
    END IF;
END $$;
"""


def _compute_chunk_embeddings(
    chunks: list[dict],
    *,
    embed_model: str,
    embed_dim: int,
    embed_api_url: str = "",
) -> list[list[float]]:
    """Compute normalized dense embeddings for silver.chunks via HTTP API or local SentenceTransformer."""
    texts = [f"{c['title']} — {c['section']}\n{c['text']}" for c in chunks]
    vectors: list[list[float]] = []

    if embed_api_url:
        endpoint = embed_api_url.rstrip("/")
        if not endpoint.endswith("/embeddings"):
            endpoint = f"{endpoint}/v1/embeddings"
        batch_size = 32
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            data = http_json(endpoint, method="POST", payload={"input": batch, "model": embed_model}, timeout=120)
            items = sorted(data["data"], key=lambda x: int(x["index"]))
            for item in items:
                vec = [float(x) for x in item["embedding"]]
                if len(vec) != embed_dim:
                    raise ValueError(
                        f"Embedding dimension mismatch from {endpoint}: expected {embed_dim}, got {len(vec)}"
                    )
                vectors.append(vec)
        return vectors

    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(embed_model)
    encoded = model.encode(texts, batch_size=64, normalize_embeddings=True, show_progress_bar=False)
    for row in encoded:
        vec = [float(x) for x in row.tolist()]
        if len(vec) != embed_dim:
            raise ValueError(
                f"Embedding dimension mismatch for {embed_model}: expected {embed_dim}, got {len(vec)}"
            )
        vectors.append(vec)
    return vectors


def _reachable(adj: dict[str, set[str]], start: str) -> set[str]:
    seen: set[str] = set()
    stack = list(adj[start])
    while stack:
        cur = stack.pop()
        if cur not in seen:
            seen.add(cur)
            stack.extend(adj[cur])
    return seen


def _make_chunk(
    chunk_id: str,
    source_type: str,
    source_ref: str,
    title: str,
    section: str,
    text: str,
) -> dict:
    return {
        "chunk_id": chunk_id,
        "source_type": source_type,
        "source_ref": source_ref,
        "title": title,
        "section": section,
        "text": text,
        "word_count": len(text.split()),
        "sha256": _sha256_text(text),
    }


def build_lakehouse(
    out_dir: Path,
    *,
    embed: bool = False,
    embed_model: str = "BAAI/bge-small-en-v1.5",
    embed_dim: int = 384,
    embed_api_url: str = "",
    use_halfvec: bool = True,
) -> dict:
    built_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    git_head = _git_head()

    recon_cfg = ROOT / ".github" / "checks" / "reconstruction.toml"
    active_layout = "legacy-105"
    if recon_cfg.is_file():
        with recon_cfg.open("rb") as fh:
            active_layout = (
                tomllib.load(fh).get("corpus", {}).get("active_layout", "legacy-105")
            )

    atlas = build_atlas_json()
    prov = build_provenance_json()

    # --- Bronze extraction ---
    chapter_files = sorted(
        [*BOOK_SRC.glob("[0-9][0-9]-*.md"), *BOOK_SRC.glob("[0-9][0-9][0-9]-*.md")],
        key=lambda path: int(path.name.split("-", 1)[0]),
    )
    bronze_chapters: list[dict] = []
    for p in chapter_files:
        num = int(p.name.split("-", 1)[0])
        raw = p.read_text(encoding="utf-8")
        bronze_chapters.append(
            {
                "num": num,
                "file": p.name,
                "raw_markdown": raw,
                "sha256": _sha256_text(raw),
                "byte_count": len(raw.encode("utf-8")),
                "line_count": len(raw.splitlines()),
                "word_count": len(raw.split()),
            }
        )

    bronze_orders = [
        {
            "id": o["order"],
            "ch": int(o["ch"]),
            "file": o["file"],
            "stratum": o["stratum"],
            "name": o["name"],
            "primary_site": o["primary"],
            "triple_json": json.dumps(o["triple"]),
            "sig_json": json.dumps(o["sig"]),
            "regime": o["regime"],
            "parents_json": json.dumps(o["parents"]),
        }
        for o in atlas["orders"]
    ]

    canonical_sources, alias_to_id = group_source_aliases(prov["sources"])
    bronze_sources: list[dict] = [
        {
            "id": cid,
            "author": entry["author"],
            "year_raw": entry["year"],
            "entry": entry["entry"],
            "doi": entry["doi"],
        }
        for cid, entry in canonical_sources
    ]

    bronze_claims = [
        {
            "id": f"CL{idx:03d}",
            "claim": row["claim"],
            "source_label": row["source"],
            "report": row["report"],
        }
        for idx, row in enumerate(prov["ledger"], start=1)
    ]

    bronze_glossary = [
        {"id": f"GL{idx:03d}", "term": g["term"], "definition": g["def"]}
        for idx, g in enumerate(prov["glossary"], start=1)
    ]

    parsed_cases = _parse_appendix_g_cases(APP_G.read_text(encoding="utf-8"))
    bronze_cases = [
        {
            "id": c["id"],
            "case_name": c["case_name"],
            "region_period": c["region_period"],
            "theme": c["theme"],
            "chapters_json": json.dumps(c["chapters"]),
        }
        for c in parsed_cases
    ]

    bronze_symbols = [
        {
            "id": f"SYM{idx:02d}",
            "plain": sym["plain"],
            "latex": sym["sym"],
            "name": sym["name"],
            "role": sym["role"],
            "collision": bool(sym["collision"]),
        }
        for idx, sym in enumerate(prov["symbols"], start=1)
    ]

    bronze_theorems = [
        {
            "id": item["thm"],
            "plane": item["plane"],
            "note": item["note"],
            "sig": item["sig"],
            "module": item["module"],
            "chapters_json": json.dumps(item["chapters"]),
        }
        for item in prov["lean"]
    ]

    # --- Silver normalization ---
    order_by_ch = {} if active_layout == "canonical-64" else {o["ch"]: o for o in atlas["orders"]}
    order_by_id = {o["order"]: o for o in atlas["orders"]}

    # Graph helpers for Silver orders
    parents_map = {o["order"]: set(o["parents"]) for o in atlas["orders"]}
    children_map: dict[str, set[str]] = {o["order"]: set() for o in atlas["orders"]}
    for src, dst in atlas["g1Edges"]:
        children_map[src].add(dst)

    def _ancestors(oid: str) -> set[str]:
        return _reachable(parents_map, oid)

    def _descendants(oid: str) -> set[str]:
        return _reachable(children_map, oid)

    lateral_deg = {o["order"]: 0 for o in atlas["orders"]}
    silver_edges_j73: list[dict] = []
    for e in atlas["j73Edges"]:
        a, b = e["a"], e["b"]
        if e["lateral"]:
            lateral_deg[a] += 1
            lateral_deg[b] += 1
        silver_edges_j73.append(
            {
                "src": a,
                "dst": b,
                "is_lateral": bool(e["lateral"]),
                "direct": bool(e["direct"]),
                "cross_stratum": order_by_id[a]["stratum"] != order_by_id[b]["stratum"],
            }
        )

    silver_edges_g1 = [{"src": a, "dst": b} for a, b in atlas["g1Edges"]]

    silver_orders: list[dict] = []
    for o in atlas["orders"]:
        sig_e, sig_v, sig_g = (int(x) for x in o["sig"])
        sig_min = min(sig_e, sig_v, sig_g)
        axes = []
        if sig_e == sig_min:
            axes.append("E")
        if sig_v == sig_min:
            axes.append("V")
        if sig_g == sig_min:
            axes.append("G")
        oid = o["order"]
        silver_orders.append(
            {
                "id": oid,
                "ch": int(o["ch"]),
                "file": o["file"],
                "stratum": o["stratum"],
                "stratum_rank": int(o["stratum"][1:]),
                "name": o["name"],
                "primary_site": o["primary"],
                "regime": o["regime"],
                "sig_e": sig_e,
                "sig_v": sig_v,
                "sig_g": sig_g,
                "sig_min": sig_min,
                "binding_axes": ",".join(axes),
                "cone_size": len(_ancestors(oid)) + 1,
                "downstream_count": len(_descendants(oid)),
                "lateral_degree": lateral_deg[oid],
            }
        )

    silver_chapters: list[dict] = []
    silver_formal_notes: list[dict] = []
    silver_chunks: list[dict] = []
    for bc in bronze_chapters:
        num = bc["num"]
        ord_info = order_by_ch.get(num)
        part = _chapter_part(num, layout=active_layout)
        title = _first_heading(bc["raw_markdown"], bc["file"])
        formal_bodies: list[str] = []
        for sidx, (sec_title, sec_body) in enumerate(_split_chapter_sections(bc["raw_markdown"]), start=1):
            is_formal = sec_title.strip().lower() == "formal note"
            if is_formal:
                formal_bodies.append(sec_body)
            silver_chunks.append(
                _make_chunk(
                    f"CH{num:02d}-{sidx:02d}",
                    "formal_note" if is_formal else "chapter",
                    bc["file"],
                    title,
                    sec_title,
                    sec_body,
                )
            )
        has_formal_note = bool(formal_bodies)
        if has_formal_note:
            fn_text = "\n\n".join(formal_bodies)
            silver_formal_notes.append(
                {
                    "ch": num,
                    "file": bc["file"],
                    "part": part,
                    "title": title,
                    "word_count": len(fn_text.split()),
                    "sha256": _sha256_text(fn_text),
                }
            )
        silver_chapters.append(
            {
                "num": num,
                "file": bc["file"],
                "part": part,
                "title": title,
                "word_count": bc["word_count"],
                "line_count": bc["line_count"],
                "order_id": ord_info["order"] if ord_info else None,
                "stratum": ord_info["stratum"] if ord_info else None,
                "sha256": bc["sha256"],
                "has_formal_note": has_formal_note,
            }
        )

    silver_guard_sites: list[dict] = []
    for t in atlas["timeline"]:
        sid = t["site"]
        prim_cnt = sum(1 for o in atlas["orders"] if o["primary"] == sid)
        tot_cnt = sum(1 for o in atlas["orders"] if sid in o["triple"])
        silver_guard_sites.append(
            {
                "id": sid,
                "window_label": t["window"],
                "title": t["title"],
                "note": t["note"],
                "laminar_ch": int(t["laminar"]),
                "superposed_ch": int(t["superposed"]),
                "primary_order_count": prim_cnt,
                "total_order_count": tot_cnt,
            }
        )

    silver_order_min = {r["id"]: r["sig_min"] for r in silver_orders}
    silver_entry_doors: list[dict] = []
    silver_entry_door_orders: list[dict] = []
    for d in atlas["doors"]:
        keystones = sum(1 for oid in d["orders"] if silver_order_min[oid] == 1)
        exposed = len(d["orders"]) - keystones
        silver_entry_doors.append(
            {
                "id": d["id"],
                "title": d["title"],
                "order_count": len(d["orders"]),
                "keystone_count": keystones,
                "exposed_count": exposed,
            }
        )
        for oid in d["orders"]:
            silver_entry_door_orders.append({"door_id": d["id"], "order_id": oid})

    claim_count_by_src: dict[str, int] = {}
    silver_claims: list[dict] = []
    for row in bronze_claims:
        key = extract_claim_source_key(row["source_label"])
        src_id = alias_to_id.get(key) if key else None
        if src_id:
            claim_count_by_src[src_id] = claim_count_by_src.get(src_id, 0) + 1
        silver_claims.append(
            {
                "id": row["id"],
                "claim": row["claim"],
                "source_label": row["source_label"],
                "source_id": src_id,
                "report": row["report"],
            }
        )
        claim_text = f"{row['claim']} ({row['source_label']})\n{row['report']}"
        silver_chunks.append(
            _make_chunk(
                row["id"],
                "claim",
                src_id or row["source_label"],
                row["source_label"],
                "Appendix D Claim Ledger",
                claim_text,
            )
        )

    silver_sources: list[dict] = []
    for bs in bronze_sources:
        ym = re.search(r"([12]\d{3})", bs["year_raw"])
        yr_num = int(ym.group(1)) if ym else None
        decade = (yr_num // 10) * 10 if yr_num is not None else None
        silver_sources.append(
            {
                "id": bs["id"],
                "author": bs["author"],
                "year_raw": bs["year_raw"],
                "year_num": yr_num,
                "decade": decade,
                "entry": bs["entry"],
                "doi": bs["doi"],
                "claim_count": claim_count_by_src.get(bs["id"], 0),
            }
        )

    silver_glossary = list(bronze_glossary)
    for bg in silver_glossary:
        g_text = f"{bg['term']}: {bg['definition']}"
        silver_chunks.append(
            _make_chunk(bg["id"], "glossary", "appendix-g-glossary.md", bg["term"], "Appendix G.1 Glossary", g_text)
        )

    silver_cases: list[dict] = []
    silver_case_chapters: list[dict] = []
    for c in parsed_cases:
        silver_cases.append(
            {
                "id": c["id"],
                "case_name": c["case_name"],
                "region_period": c["region_period"],
                "theme": c["theme"],
                "chapter_count": len(c["chapters"]),
            }
        )
        for ch_num in c["chapters"]:
            silver_case_chapters.append({"case_id": c["id"], "ch": ch_num})
        case_text = f"{c['case_name']} ({c['region_period']})\n{c['theme']}"
        silver_chunks.append(
            _make_chunk(c["id"], "case", "appendix-g-glossary.md", c["case_name"], "Appendix G.3 Cases", case_text)
        )

    silver_symbols = list(bronze_symbols)

    silver_theorems: list[dict] = []
    silver_theorem_chapters: list[dict] = []
    for item in prov["lean"]:
        silver_theorems.append(
            {
                "id": item["thm"],
                "plane": item["plane"],
                "note": item["note"],
                "sig": item["sig"],
                "module": item["module"],
                "chapter_count": len(item["chapters"]),
            }
        )
        for ch_num in item["chapters"]:
            silver_theorem_chapters.append({"theorem_id": item["thm"], "ch": int(ch_num)})

    if embed:
        vectors = _compute_chunk_embeddings(
            silver_chunks,
            embed_model=embed_model,
            embed_dim=embed_dim,
            embed_api_url=embed_api_url,
        )
        for chunk, vec in zip(silver_chunks, vectors):
            chunk["embedding"] = vec

    # --- Materialize into DuckDB + Parquet ---
    out_dir.mkdir(parents=True, exist_ok=True)
    catalog_path = out_dir / "catalog.duckdb"
    tmp_catalog_path = out_dir / "catalog.duckdb.tmp"
    if tmp_catalog_path.exists():
        tmp_catalog_path.unlink()

    con = duckdb.connect(str(tmp_catalog_path))
    try:
        con.execute("CREATE SCHEMA bronze; CREATE SCHEMA silver; CREATE SCHEMA gold; CREATE SCHEMA graph; CREATE SCHEMA meta;")

        manifest_rows: list[dict] = []

        table_specs: list[tuple[str, str, list[dict], list[tuple[str, pa.DataType]]]] = [
            ("bronze", "chapters", bronze_chapters, [("num", pa.int32()), ("file", pa.string()), ("raw_markdown", pa.string()), ("sha256", pa.string()), ("byte_count", pa.int64()), ("line_count", pa.int32()), ("word_count", pa.int32())]),
            ("bronze", "orders", bronze_orders, [("id", pa.string()), ("ch", pa.int32()), ("file", pa.string()), ("stratum", pa.string()), ("name", pa.string()), ("primary_site", pa.string()), ("triple_json", pa.string()), ("sig_json", pa.string()), ("regime", pa.string()), ("parents_json", pa.string())]),
            ("bronze", "sources", bronze_sources, [("id", pa.string()), ("author", pa.string()), ("year_raw", pa.string()), ("entry", pa.string()), ("doi", pa.string())]),
            ("bronze", "claims", bronze_claims, [("id", pa.string()), ("claim", pa.string()), ("source_label", pa.string()), ("report", pa.string())]),
            ("bronze", "glossary", bronze_glossary, [("id", pa.string()), ("term", pa.string()), ("definition", pa.string())]),
            ("bronze", "cases", bronze_cases, [("id", pa.string()), ("case_name", pa.string()), ("region_period", pa.string()), ("theme", pa.string()), ("chapters_json", pa.string())]),
            ("bronze", "symbols", bronze_symbols, [("id", pa.string()), ("plain", pa.string()), ("latex", pa.string()), ("name", pa.string()), ("role", pa.string()), ("collision", pa.bool_())]),
            ("bronze", "theorems", bronze_theorems, [("id", pa.string()), ("plane", pa.string()), ("note", pa.string()), ("sig", pa.string()), ("module", pa.string()), ("chapters_json", pa.string())]),
            ("silver", "chapters", silver_chapters, [("num", pa.int32()), ("file", pa.string()), ("part", pa.string()), ("title", pa.string()), ("word_count", pa.int32()), ("line_count", pa.int32()), ("order_id", pa.string()), ("stratum", pa.string()), ("sha256", pa.string()), ("has_formal_note", pa.bool_())]),
            ("silver", "formal_notes", silver_formal_notes, [("ch", pa.int32()), ("file", pa.string()), ("part", pa.string()), ("title", pa.string()), ("word_count", pa.int32()), ("sha256", pa.string())]),
            ("silver", "orders", silver_orders, [("id", pa.string()), ("ch", pa.int32()), ("file", pa.string()), ("stratum", pa.string()), ("stratum_rank", pa.int32()), ("name", pa.string()), ("primary_site", pa.string()), ("regime", pa.string()), ("sig_e", pa.int32()), ("sig_v", pa.int32()), ("sig_g", pa.int32()), ("sig_min", pa.int32()), ("binding_axes", pa.string()), ("cone_size", pa.int32()), ("downstream_count", pa.int32()), ("lateral_degree", pa.int32())]),
            ("silver", "guard_sites", silver_guard_sites, [("id", pa.string()), ("window_label", pa.string()), ("title", pa.string()), ("note", pa.string()), ("laminar_ch", pa.int32()), ("superposed_ch", pa.int32()), ("primary_order_count", pa.int32()), ("total_order_count", pa.int32())]),
            ("silver", "entry_doors", silver_entry_doors, [("id", pa.string()), ("title", pa.string()), ("order_count", pa.int32()), ("keystone_count", pa.int32()), ("exposed_count", pa.int32())]),
            ("silver", "entry_door_orders", silver_entry_door_orders, [("door_id", pa.string()), ("order_id", pa.string())]),
            ("silver", "edges_g1", silver_edges_g1, [("src", pa.string()), ("dst", pa.string())]),
            ("silver", "edges_j73", silver_edges_j73, [("src", pa.string()), ("dst", pa.string()), ("is_lateral", pa.bool_()), ("direct", pa.bool_()), ("cross_stratum", pa.bool_())]),
            ("silver", "sources", silver_sources, [("id", pa.string()), ("author", pa.string()), ("year_raw", pa.string()), ("year_num", pa.int32()), ("decade", pa.int32()), ("entry", pa.string()), ("doi", pa.string()), ("claim_count", pa.int32())]),
            ("silver", "claims", silver_claims, [("id", pa.string()), ("claim", pa.string()), ("source_label", pa.string()), ("source_id", pa.string()), ("report", pa.string())]),
            ("silver", "glossary", silver_glossary, [("id", pa.string()), ("term", pa.string()), ("definition", pa.string())]),
            ("silver", "cases", silver_cases, [("id", pa.string()), ("case_name", pa.string()), ("region_period", pa.string()), ("theme", pa.string()), ("chapter_count", pa.int32())]),
            ("silver", "case_chapters", silver_case_chapters, [("case_id", pa.string()), ("ch", pa.int32())]),
            ("silver", "symbols", silver_symbols, [("id", pa.string()), ("plain", pa.string()), ("latex", pa.string()), ("name", pa.string()), ("role", pa.string()), ("collision", pa.bool_())]),
            ("silver", "theorems", silver_theorems, [("id", pa.string()), ("plane", pa.string()), ("note", pa.string()), ("sig", pa.string()), ("module", pa.string()), ("chapter_count", pa.int32())]),
            ("silver", "theorem_chapters", silver_theorem_chapters, [("theorem_id", pa.string()), ("ch", pa.int32())]),
            (
                "silver",
                "chunks",
                silver_chunks,
                [
                    ("chunk_id", pa.string()),
                    ("source_type", pa.string()),
                    ("source_ref", pa.string()),
                    ("title", pa.string()),
                    ("section", pa.string()),
                    ("text", pa.string()),
                    ("word_count", pa.int32()),
                    ("sha256", pa.string()),
                ] + ([("embedding", pa.list_(pa.float32(), embed_dim))] if embed else []),
            ),
        ]
        for layer, table_name, rows, fields in table_specs:
            _materialize(con, out_dir, layer, table_name, rows, pa.schema(fields), built_at, git_head, manifest_rows)

        # Gold marts computed via DuckDB SQL from Silver
        gold_tables: list[tuple[str, str]] = []
        _materialize_sql(
            con, out_dir, "gold", "leontief_orders",
            """
            SELECT id, ch, stratum, name, primary_site, regime,
                   sig_e, sig_v, sig_g, sig_min, binding_axes,
                   cone_size, downstream_count, lateral_degree
            FROM silver.orders
            ORDER BY sig_min ASC, id ASC
            """,
            built_at, git_head, manifest_rows, gold_tables,
        )
        _materialize_sql(
            con, out_dir, "gold", "stratum_regime_mart",
            """
            SELECT stratum, stratum_rank, regime,
                   COUNT(*)::INTEGER AS order_count,
                   SUM(sig_e)::INTEGER AS sum_e,
                   SUM(sig_v)::INTEGER AS sum_v,
                   SUM(sig_g)::INTEGER AS sum_g
            FROM silver.orders
            GROUP BY stratum, stratum_rank, regime
            ORDER BY stratum_rank ASC, order_count DESC, regime ASC
            """,
            built_at, git_head, manifest_rows, gold_tables,
        )
        _materialize_sql(
            con, out_dir, "gold", "entry_door_mart",
            """
            SELECT id AS door_id, title, order_count, keystone_count, exposed_count
            FROM silver.entry_doors
            ORDER BY id ASC
            """,
            built_at, git_head, manifest_rows, gold_tables,
        )

        part_case = " ".join(f"WHEN '{k}' THEN {v}" for k, v in _PART_MAP.items())
        _materialize_sql(
            con, out_dir, "gold", "manuscript_parts_mart",
            f"""
            SELECT CASE part {part_case} ELSE 99 END AS part_order,
                   part,
                   COUNT(*)::INTEGER AS chapter_count,
                   SUM(word_count)::INTEGER AS total_words,
                   SUM(line_count)::INTEGER AS total_lines
            FROM silver.chapters
            GROUP BY part
            ORDER BY part_order ASC
            """,
            built_at, git_head, manifest_rows, gold_tables,
        )
        _materialize_sql(
            con, out_dir, "gold", "bibliographic_decades_mart",
            """
            SELECT decade, COUNT(*)::INTEGER AS source_count
            FROM silver.sources
            WHERE decade IS NOT NULL
            GROUP BY decade
            ORDER BY decade ASC
            """,
            built_at, git_head, manifest_rows, gold_tables,
        )
        _materialize_sql(
            con, out_dir, "gold", "top_sources_mart",
            """
            SELECT id, author, year_raw, doi, claim_count
            FROM silver.sources
            WHERE claim_count > 0
            ORDER BY claim_count DESC, author ASC
            """,
            built_at, git_head, manifest_rows, gold_tables,
        )
        _materialize_sql(
            con, out_dir, "gold", "cases_mart",
            """
            SELECT id, case_name, region_period, theme, chapter_count
            FROM silver.cases
            ORDER BY chapter_count DESC, case_name ASC
            """,
            built_at, git_head, manifest_rows, gold_tables,
        )

        # Quotient 1 invariant check: 245 product (105 endo / 140 exo) & 7 distinct anchors
        anchor_bad = 0 if len({o["primary"] for o in atlas["orders"]}) == 7 else 1
        prod_ok = (
            sum(o.get("fiber", 0) for o in atlas["orders"]) == 245
            and sum(o.get("endo", 0) for o in atlas["orders"]) == 105
            and sum(o.get("exo", 0) for o in atlas["orders"]) == 140
        )

        # G1 acyclicity check (Kahn's algorithm)
        in_deg = {o["order"]: len(o["parents"]) for o in atlas["orders"]}
        q = [oid for oid, deg in in_deg.items() if deg == 0]
        visited_cnt = 0
        while q:
            cur = q.pop()
            visited_cnt += 1
            for nxt in children_map[cur]:
                in_deg[nxt] -= 1
                if in_deg[nxt] == 0:
                    q.append(nxt)
        g1_acyclic_ok = visited_cnt == len(atlas["orders"])

        expected_chapters = 66 if active_layout == "canonical-64" else 105
        chapter_gate_label = (
            "66 Chapters (00-65)"
            if active_layout == "canonical-64"
            else "105 Chapters (00-104)"
        )

        _materialize_sql(
            con, out_dir, "gold", "audit_gates_mart",
            f"""
            SELECT '{chapter_gate_label}' AS gate, COUNT(*)::INTEGER AS observed, {expected_chapters} AS expected,
                   CASE WHEN COUNT(*) = {expected_chapters} THEN 'PASS' ELSE 'FAIL' END AS verdict
            FROM silver.chapters
            UNION ALL
            SELECT '35 Quotients (7 x 5 = 245 Configs)' AS gate, COUNT(*)::INTEGER AS observed, 35 AS expected,
                   CASE WHEN COUNT(*) = 35 AND {str(prod_ok).upper()} THEN 'PASS' ELSE 'FAIL' END AS verdict
            FROM silver.orders
            UNION ALL
            SELECT '83 G1 DAG Edges (Acyclic)' AS gate, COUNT(*)::INTEGER AS observed, 83 AS expected,
                   CASE WHEN COUNT(*) = 83 AND {str(g1_acyclic_ok).upper()} THEN 'PASS' ELSE 'FAIL' END AS verdict
            FROM silver.edges_g1
            UNION ALL
            SELECT 'P7□J(7,3) Projected Couplings' AS gate, COUNT(*)::INTEGER AS observed, {EXPECTED_J73_PROJECTED} AS expected,
                   CASE WHEN COUNT(*) = {EXPECTED_J73_PROJECTED} THEN 'PASS' ELSE 'FAIL' END AS verdict
            FROM silver.edges_j73
            UNION ALL
            SELECT 'Lateral Cross-Cone Bridges' AS gate, COUNT(*)::INTEGER AS observed, {EXPECTED_J73_LATERAL} AS expected,
                   CASE WHEN COUNT(*) = {EXPECTED_J73_LATERAL} THEN 'PASS' ELSE 'FAIL' END AS verdict
            FROM silver.edges_j73 WHERE is_lateral
            UNION ALL
            SELECT 'Anchor-Coverage Violations (Expected 0)' AS gate, {anchor_bad}::INTEGER AS observed, 0 AS expected,
                   CASE WHEN {anchor_bad} = 0 THEN 'PASS' ELSE 'FAIL' END AS verdict
            """,
            built_at, git_head, manifest_rows, gold_tables,
        )

        # Graph views computed natively in DuckDB (replaces Neo4j JVM for read-only topology/cone queries)
        con.execute(
            """
            CREATE OR REPLACE VIEW graph.v_topology_summary AS
            SELECT
                (SELECT COUNT(*)::INTEGER FROM silver.orders) AS orders,
                (SELECT COUNT(*)::INTEGER FROM silver.edges_g1) AS g1_edges,
                (SELECT COUNT(*)::INTEGER FROM silver.edges_j73) AS j73_edges,
                (SELECT COUNT(*)::INTEGER FROM silver.edges_j73 WHERE is_lateral) AS lateral_bridges;

            CREATE OR REPLACE VIEW graph.v_g1_cone AS
            WITH RECURSIVE cone(ancestor_id, target_id, hops) AS (
                SELECT id, id, 0
                FROM silver.orders
                UNION ALL
                SELECT e.src, c.target_id, c.hops + 1
                FROM silver.edges_g1 e
                JOIN cone c ON e.dst = c.ancestor_id
                WHERE c.hops < 35
            )
            SELECT ancestor_id, target_id, MIN(hops)::INTEGER AS min_hops
            FROM cone
            GROUP BY ancestor_id, target_id;

            CREATE OR REPLACE VIEW graph.v_j73_lateral_bridges AS
            SELECT e.src AS order_a, a.name AS name_a, a.stratum AS stratum_a, a.regime AS regime_a,
                   e.dst AS order_b, b.name AS name_b, b.stratum AS stratum_b, b.regime AS regime_b,
                   e.direct, e.cross_stratum
            FROM silver.edges_j73 e
            JOIN silver.orders a ON e.src = a.id
            JOIN silver.orders b ON e.dst = b.id
            WHERE e.is_lateral;

            CREATE OR REPLACE VIEW graph.v_guard_site_coverage AS
            SELECT gs.id, gs.window_label, gs.title, gs.note,
                   gs.laminar_ch, cl.title AS laminar_title,
                   gs.superposed_ch, cs.title AS superposed_title,
                   gs.primary_order_count, gs.total_order_count
            FROM silver.guard_sites gs
            LEFT JOIN silver.chapters cl ON cl.num = gs.laminar_ch
            LEFT JOIN silver.chapters cs ON cs.num = gs.superposed_ch
            ORDER BY gs.id;

            CREATE OR REPLACE VIEW graph.v_leontief_entry_doors AS
            SELECT d.id AS door_id, d.title,
                   COUNT(o.id)::INTEGER AS order_count,
                   MIN(o.sig_e)::INTEGER AS min_e,
                   MIN(o.sig_v)::INTEGER AS min_v,
                   MIN(o.sig_g)::INTEGER AS min_g,
                   MIN(o.sig_min)::INTEGER AS door_leontief_min
            FROM silver.entry_doors d
            JOIN silver.entry_door_orders edo ON edo.door_id = d.id
            JOIN silver.orders o ON o.id = edo.order_id
            GROUP BY d.id, d.title
            ORDER BY d.id;

            CREATE OR REPLACE VIEW graph.v_theorem_traceability AS
            SELECT t.id AS theorem_id, t.plane, t.module, t.sig, t.note,
                   tc.ch, c.title AS chapter_title, c.order_id, o.stratum
            FROM silver.theorems t
            JOIN silver.theorem_chapters tc ON tc.theorem_id = t.id
            LEFT JOIN silver.chapters c ON c.num = tc.ch
            LEFT JOIN silver.orders o ON o.id = c.order_id
            ORDER BY t.plane, t.id, tc.ch;

            CREATE OR REPLACE VIEW graph.v_case_traceability AS
            SELECT cs.id AS case_id, cs.case_name, cs.region_period, cs.theme,
                   cc.ch, c.part, c.title AS chapter_title, c.has_formal_note
            FROM silver.cases cs
            JOIN silver.case_chapters cc ON cc.case_id = cs.id
            LEFT JOIN silver.chapters c ON c.num = cc.ch
            ORDER BY cs.id, cc.ch;
            """
        )

        # Meta manifest table (DuckDB)
        _materialize(
            con,
            out_dir,
            "meta",
            "build_manifest",
            manifest_rows,
            pa.schema([
                ("built_at_utc", pa.string()), ("git_head", pa.string()),
                ("layer", pa.string()), ("table_name", pa.string()),
                ("parquet_path", pa.string()), ("row_count", pa.int32()),
                ("file_bytes", pa.int64()), ("sha256", pa.string()),
            ]),
            built_at,
            git_head,
            manifest_rows,
            write_parquet=False,
        )

        # Postgres DDL + CSV export
        pg_dir = out_dir / "postgres"
        pg_csv_dir = pg_dir / "csv"
        pg_csv_dir.mkdir(parents=True, exist_ok=True)
        (pg_dir / "schema_postgres.sql").write_text(
            _postgres_schema_sql(embed_dim=embed_dim, use_halfvec=use_halfvec),
            encoding="utf-8",
            newline="\n",
        )

        pg_tables = (
            [(layer, tbl) for layer, tbl, *_ in table_specs if layer == "silver"]
            + gold_tables
            + [("meta", "build_manifest")]
        )

        for schema_name, tbl in pg_tables:
            csv_out = pg_csv_dir / f"{schema_name}__{tbl}.csv"
            csv_sql = str(csv_out).replace("'", "''")
            if embed and schema_name == "silver" and tbl == "chunks":
                con.execute(
                    f"COPY ("
                    f"SELECT chunk_id, source_type, source_ref, title, section, text, word_count, sha256, "
                    f"'[' || list_aggr(list_transform(embedding::FLOAT[], x -> printf('%.7g', x)), 'string_agg', ',') || ']' AS embedding "
                    f"FROM silver.chunks"
                    f") TO '{csv_sql}' (HEADER, FORMAT CSV)"
                )
            else:
                con.execute(f"COPY {schema_name}.{tbl} TO '{csv_sql}' (HEADER, FORMAT CSV)")
        (pg_dir / "tables.txt").write_text(
            "\n".join(f"{schema_name}.{tbl}" for schema_name, tbl in pg_tables) + "\n",
            encoding="utf-8",
            newline="\n",
        )

        manifest_doc = {
            "built_at_utc": built_at,
            "git_head": git_head,
            "catalog": "catalog.duckdb",
            "layers": manifest_rows,
        }
        (out_dir / "manifest.json").write_text(
            json.dumps(manifest_doc, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )

        gate_fails = con.execute(
            "SELECT count(*) FROM gold.audit_gates_mart WHERE verdict <> 'PASS'"
        ).fetchone()[0]
    except Exception:
        con.close()
        tmp_catalog_path.unlink(missing_ok=True)
        raise
    con.close()

    os.replace(tmp_catalog_path, catalog_path)

    return {
        "out_dir": out_dir,
        "bronze_tables": sum(1 for r in manifest_rows if r["layer"] == "bronze"),
        "silver_tables": sum(1 for r in manifest_rows if r["layer"] == "silver"),
        "gold_tables": sum(1 for r in manifest_rows if r["layer"] == "gold"),
        "chunks": len(silver_chunks),
        "gate_fails": int(gate_fails),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        default="target/lakehouse",
        help="Target Lakehouse directory (default: target/lakehouse)",
    )
    parser.add_argument(
        "--allow-gate-fails",
        action="store_true",
        help="Exit 0 even when gold.audit_gates_mart reports FAIL verdicts",
    )
    parser.add_argument(
        "--embed",
        action="store_true",
        help="Compute normalized batch embeddings for silver.chunks (offline via SentenceTransformer or --embed-api-url)",
    )
    parser.add_argument(
        "--embed-model",
        default="BAAI/bge-small-en-v1.5",
        help="Embedding model ID when --embed is set (default: BAAI/bge-small-en-v1.5, 384-d)",
    )
    parser.add_argument(
        "--embed-dim",
        type=int,
        default=384,
        help="Vector dimension for silver.chunks.embedding (default: 384)",
    )
    parser.add_argument(
        "--embed-api-url",
        default="",
        help="Optional OpenAI-compatible /v1/embeddings base URL (e.g., http://127.0.0.1:8090) when --embed is set",
    )
    parser.add_argument(
        "--no-halfvec",
        action="store_true",
        help="Use float32 vector(N) instead of float16 halfvec(N) in PostgreSQL DDL",
    )
    args = parser.parse_args()

    out_dir, rel_out = resolve_out_dir(args.out_dir, ROOT)

    stats = build_lakehouse(
        out_dir,
        embed=args.embed,
        embed_model=args.embed_model,
        embed_dim=args.embed_dim,
        embed_api_url=args.embed_api_url,
        use_halfvec=not args.no_halfvec,
    )

    print(
        f"build_lakehouse: ok ({rel_out}, bronze={stats['bronze_tables']}, "
        f"silver={stats['silver_tables']}, gold={stats['gold_tables']}, "
        f"chunks={stats['chunks']}, gate_fails={stats['gate_fails']})"
    )
    if stats["gate_fails"] > 0 and not args.allow_gate_fails:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
