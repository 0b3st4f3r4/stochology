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
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pyarrow as pa

TOOLS_DIR = Path(__file__).resolve().parents[1]
ROOT = TOOLS_DIR.parent
BOOK_SRC = ROOT / "book-src"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from _stoch_corpus import (  # noqa: E402
    chapter_part as _chapter_part,
    extract_claim_source_key,
    group_source_aliases,
)
from build_web_assets import build_atlas_json, build_provenance_json  # noqa: E402

_PART_MAP = {
    "Prologue": 0,
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
}


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _git_head() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:
        return "unknown"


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
) -> None:
    tmp_name = f"_tmp_{layer}_{table_name}"
    _register_arrow(con, tmp_name, rows, schema)
    fq = f"{layer}.{table_name}"
    con.execute(f"CREATE OR REPLACE TABLE {fq} AS SELECT * FROM {tmp_name}")
    con.unregister(tmp_name)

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
            "row_count": len(rows),
            "file_bytes": pq_path.stat().st_size,
            "sha256": _sha256_file(pq_path),
        }
    )


def _materialize_sql(
    con: duckdb.DuckDBPyConnection,
    out_dir: Path,
    layer: str,
    table_name: str,
    sql: str,
    built_at: str,
    git_head: str,
    manifest_rows: list[dict],
) -> int:
    fq = f"{layer}.{table_name}"
    con.execute(f"CREATE OR REPLACE TABLE {fq} AS {sql}")
    row_count = int(con.execute(f"SELECT count(*) FROM {fq}").fetchone()[0])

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
    return row_count


def _postgres_schema_sql() -> str:
    return """-- Stochology Medallion Lakehouse (Serving Layer: Silver + Gold + Meta)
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
    embedding vector(384)
);

CREATE INDEX IF NOT EXISTS idx_silver_chunks_tsv ON silver.chunks USING GIN (tsv);
CREATE INDEX IF NOT EXISTS idx_silver_chunks_source_type ON silver.chunks (source_type);
CREATE INDEX IF NOT EXISTS idx_silver_chunks_embedding_hnsw ON silver.chunks USING hnsw (embedding vector_cosine_ops);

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

CREATE TABLE IF NOT EXISTS gold.manuscript_parts_mart (
    part_order INTEGER NOT NULL,
    part TEXT PRIMARY KEY,
    chapter_count INTEGER NOT NULL,
    total_words INTEGER NOT NULL,
    total_lines INTEGER NOT NULL,
    avg_words_per_chapter DOUBLE PRECISION NOT NULL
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
"""


def build_lakehouse(out_dir: Path) -> dict:
    built_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    git_head = _git_head()

    atlas = build_atlas_json()
    prov = build_provenance_json()

    # --- Bronze extraction ---
    chapter_files = sorted(glob.glob(str(BOOK_SRC / "[0-9][0-9]-*.md")))
    bronze_chapters: list[dict] = []
    for path_str in chapter_files:
        p = Path(path_str)
        num = int(p.name[:2])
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
    order_by_ch = {o["ch"]: o for o in atlas["orders"]}
    order_by_id = {o["order"]: o for o in atlas["orders"]}

    # Graph helpers for Silver orders
    parents_map = {o["order"]: set(o["parents"]) for o in atlas["orders"]}
    children_map: dict[str, set[str]] = {o["order"]: set() for o in atlas["orders"]}
    for src, dst in atlas["g1Edges"]:
        children_map[src].add(dst)

    def _ancestors(oid: str) -> set[str]:
        seen: set[str] = set()
        stack = list(parents_map[oid])
        while stack:
            cur = stack.pop()
            if cur not in seen:
                seen.add(cur)
                stack.extend(parents_map[cur])
        return seen

    def _descendants(oid: str) -> set[str]:
        seen: set[str] = set()
        stack = list(children_map[oid])
        while stack:
            cur = stack.pop()
            if cur not in seen:
                seen.add(cur)
                stack.extend(children_map[cur])
        return seen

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
    silver_chunks: list[dict] = []
    for bc in bronze_chapters:
        num = bc["num"]
        ord_info = order_by_ch.get(num)
        title = _first_heading(bc["raw_markdown"], bc["file"])
        silver_chapters.append(
            {
                "num": num,
                "file": bc["file"],
                "part": _chapter_part(num),
                "title": title,
                "word_count": bc["word_count"],
                "line_count": bc["line_count"],
                "order_id": ord_info["order"] if ord_info else None,
                "stratum": ord_info["stratum"] if ord_info else None,
                "sha256": bc["sha256"],
            }
        )
        for sidx, (sec_title, sec_body) in enumerate(_split_chapter_sections(bc["raw_markdown"]), start=1):
            silver_chunks.append(
                {
                    "chunk_id": f"CH{num:02d}-{sidx:02d}",
                    "source_type": "chapter",
                    "source_ref": bc["file"],
                    "title": title,
                    "section": sec_title,
                    "text": sec_body,
                    "word_count": len(sec_body.split()),
                    "sha256": _sha256_text(sec_body),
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
            {
                "chunk_id": row["id"],
                "source_type": "claim",
                "source_ref": src_id or row["source_label"],
                "title": row["source_label"],
                "section": "Appendix D Claim Ledger",
                "text": claim_text,
                "word_count": len(claim_text.split()),
                "sha256": _sha256_text(claim_text),
            }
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
            {
                "chunk_id": bg["id"],
                "source_type": "glossary",
                "source_ref": "appendix-g-glossary.md",
                "title": bg["term"],
                "section": "Appendix G.1 Glossary",
                "text": g_text,
                "word_count": len(g_text.split()),
                "sha256": _sha256_text(g_text),
            }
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

    # --- Materialize into DuckDB + Parquet ---
    out_dir.mkdir(parents=True, exist_ok=True)
    catalog_path = out_dir / "catalog.duckdb"
    tmp_catalog_path = out_dir / "catalog.duckdb.tmp"
    if tmp_catalog_path.exists():
        tmp_catalog_path.unlink()

    con = duckdb.connect(str(tmp_catalog_path))
    try:
        con.execute("CREATE SCHEMA bronze; CREATE SCHEMA silver; CREATE SCHEMA gold; CREATE SCHEMA meta;")

        manifest_rows: list[dict] = []

        # Bronze
        _materialize(
            con, out_dir, "bronze", "chapters", bronze_chapters,
            pa.schema([
                ("num", pa.int32()), ("file", pa.string()), ("raw_markdown", pa.string()),
                ("sha256", pa.string()), ("byte_count", pa.int64()), ("line_count", pa.int32()),
                ("word_count", pa.int32()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "bronze", "orders", bronze_orders,
            pa.schema([
                ("id", pa.string()), ("ch", pa.int32()), ("file", pa.string()),
                ("stratum", pa.string()), ("name", pa.string()), ("primary_site", pa.string()),
                ("triple_json", pa.string()), ("sig_json", pa.string()),
                ("regime", pa.string()), ("parents_json", pa.string()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "bronze", "sources", bronze_sources,
            pa.schema([
                ("id", pa.string()), ("author", pa.string()), ("year_raw", pa.string()),
                ("entry", pa.string()), ("doi", pa.string()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "bronze", "claims", bronze_claims,
            pa.schema([
                ("id", pa.string()), ("claim", pa.string()),
                ("source_label", pa.string()), ("report", pa.string()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "bronze", "glossary", bronze_glossary,
            pa.schema([("id", pa.string()), ("term", pa.string()), ("definition", pa.string())]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "bronze", "symbols", bronze_symbols,
            pa.schema([
                ("id", pa.string()), ("plain", pa.string()), ("latex", pa.string()),
                ("name", pa.string()), ("role", pa.string()), ("collision", pa.bool_()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "bronze", "theorems", bronze_theorems,
            pa.schema([
                ("id", pa.string()), ("plane", pa.string()), ("note", pa.string()),
                ("sig", pa.string()), ("module", pa.string()), ("chapters_json", pa.string()),
            ]),
            built_at, git_head, manifest_rows,
        )

        # Silver
        _materialize(
            con, out_dir, "silver", "chapters", silver_chapters,
            pa.schema([
                ("num", pa.int32()), ("file", pa.string()), ("part", pa.string()),
                ("title", pa.string()), ("word_count", pa.int32()), ("line_count", pa.int32()),
                ("order_id", pa.string()), ("stratum", pa.string()), ("sha256", pa.string()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "orders", silver_orders,
            pa.schema([
                ("id", pa.string()), ("ch", pa.int32()), ("file", pa.string()),
                ("stratum", pa.string()), ("stratum_rank", pa.int32()), ("name", pa.string()),
                ("primary_site", pa.string()), ("regime", pa.string()),
                ("sig_e", pa.int32()), ("sig_v", pa.int32()), ("sig_g", pa.int32()),
                ("sig_min", pa.int32()), ("binding_axes", pa.string()),
                ("cone_size", pa.int32()), ("downstream_count", pa.int32()), ("lateral_degree", pa.int32()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "guard_sites", silver_guard_sites,
            pa.schema([
                ("id", pa.string()), ("window_label", pa.string()), ("title", pa.string()),
                ("note", pa.string()), ("laminar_ch", pa.int32()), ("superposed_ch", pa.int32()),
                ("primary_order_count", pa.int32()), ("total_order_count", pa.int32()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "entry_doors", silver_entry_doors,
            pa.schema([
                ("id", pa.string()), ("title", pa.string()), ("order_count", pa.int32()),
                ("keystone_count", pa.int32()), ("exposed_count", pa.int32()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "entry_door_orders", silver_entry_door_orders,
            pa.schema([("door_id", pa.string()), ("order_id", pa.string())]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "edges_g1", silver_edges_g1,
            pa.schema([("src", pa.string()), ("dst", pa.string())]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "edges_j73", silver_edges_j73,
            pa.schema([
                ("src", pa.string()), ("dst", pa.string()),
                ("is_lateral", pa.bool_()), ("direct", pa.bool_()), ("cross_stratum", pa.bool_()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "sources", silver_sources,
            pa.schema([
                ("id", pa.string()), ("author", pa.string()), ("year_raw", pa.string()),
                ("year_num", pa.int32()), ("decade", pa.int32()), ("entry", pa.string()),
                ("doi", pa.string()), ("claim_count", pa.int32()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "claims", silver_claims,
            pa.schema([
                ("id", pa.string()), ("claim", pa.string()), ("source_label", pa.string()),
                ("source_id", pa.string()), ("report", pa.string()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "glossary", silver_glossary,
            pa.schema([("id", pa.string()), ("term", pa.string()), ("definition", pa.string())]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "symbols", silver_symbols,
            pa.schema([
                ("id", pa.string()), ("plain", pa.string()), ("latex", pa.string()),
                ("name", pa.string()), ("role", pa.string()), ("collision", pa.bool_()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "theorems", silver_theorems,
            pa.schema([
                ("id", pa.string()), ("plane", pa.string()), ("note", pa.string()),
                ("sig", pa.string()), ("module", pa.string()), ("chapter_count", pa.int32()),
            ]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "theorem_chapters", silver_theorem_chapters,
            pa.schema([("theorem_id", pa.string()), ("ch", pa.int32())]),
            built_at, git_head, manifest_rows,
        )
        _materialize(
            con, out_dir, "silver", "chunks", silver_chunks,
            pa.schema([
                ("chunk_id", pa.string()), ("source_type", pa.string()), ("source_ref", pa.string()),
                ("title", pa.string()), ("section", pa.string()), ("text", pa.string()),
                ("word_count", pa.int32()), ("sha256", pa.string()),
            ]),
            built_at, git_head, manifest_rows,
        )

        # Gold marts computed via DuckDB SQL from Silver
        _materialize_sql(
            con, out_dir, "gold", "leontief_orders",
            """
            SELECT id, ch, stratum, name, primary_site, regime,
                   sig_e, sig_v, sig_g, sig_min, binding_axes,
                   cone_size, downstream_count, lateral_degree
            FROM silver.orders
            ORDER BY sig_min ASC, id ASC
            """,
            built_at, git_head, manifest_rows,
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
            built_at, git_head, manifest_rows,
        )
        _materialize_sql(
            con, out_dir, "gold", "entry_door_mart",
            """
            SELECT id AS door_id, title, order_count, keystone_count, exposed_count
            FROM silver.entry_doors
            ORDER BY id ASC
            """,
            built_at, git_head, manifest_rows,
        )

        part_case = " ".join(f"WHEN '{k}' THEN {v}" for k, v in _PART_MAP.items())
        _materialize_sql(
            con, out_dir, "gold", "manuscript_parts_mart",
            f"""
            SELECT CASE part {part_case} ELSE 99 END AS part_order,
                   part,
                   COUNT(*)::INTEGER AS chapter_count,
                   SUM(word_count)::INTEGER AS total_words,
                   SUM(line_count)::INTEGER AS total_lines,
                   ROUND(AVG(word_count), 1)::DOUBLE AS avg_words_per_chapter
            FROM silver.chapters
            GROUP BY part
            ORDER BY part_order ASC
            """,
            built_at, git_head, manifest_rows,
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
            built_at, git_head, manifest_rows,
        )
        _materialize_sql(
            con, out_dir, "gold", "top_sources_mart",
            """
            SELECT id, author, year_raw, doi, claim_count
            FROM silver.sources
            WHERE claim_count > 0
            ORDER BY claim_count DESC, author ASC
            """,
            built_at, git_head, manifest_rows,
        )

        # Guard-pair invariant check (= 5 per pair across all 21 pairs)
        guard_pair_bad = 0
        for i, a in enumerate(atlas["timeline"]):
            for b in atlas["timeline"][i + 1 :]:
                sa, sb = a["site"], b["site"]
                cnt = sum(1 for o in atlas["orders"] if sa in o["triple"] and sb in o["triple"])
                if cnt != 5:
                    guard_pair_bad += 1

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

        # J(7,3) 12-regularity check
        j73_deg = {o["order"]: 0 for o in atlas["orders"]}
        for e in atlas["j73Edges"]:
            j73_deg[e["a"]] += 1
            j73_deg[e["b"]] += 1
        j73_deg_bad = sum(1 for d in j73_deg.values() if d != 12)

        _materialize_sql(
            con, out_dir, "gold", "audit_gates_mart",
            f"""
            SELECT '100 Chapters (00-99)' AS gate, COUNT(*)::INTEGER AS observed, 100 AS expected,
                   CASE WHEN COUNT(*) = 100 THEN 'PASS' ELSE 'FAIL' END AS verdict
            FROM silver.chapters
            UNION ALL
            SELECT '35 Orders = C(7,3)' AS gate, COUNT(*)::INTEGER AS observed, 35 AS expected,
                   CASE WHEN COUNT(*) = 35 THEN 'PASS' ELSE 'FAIL' END AS verdict
            FROM silver.orders
            UNION ALL
            SELECT '84 G1 DAG Edges (Acyclic)' AS gate, COUNT(*)::INTEGER AS observed, 84 AS expected,
                   CASE WHEN COUNT(*) = 84 AND {str(g1_acyclic_ok).upper()} THEN 'PASS' ELSE 'FAIL' END AS verdict
            FROM silver.edges_g1
            UNION ALL
            SELECT '210 J(7,3) Couplings (12-Regular)' AS gate, COUNT(*)::INTEGER AS observed, 210 AS expected,
                   CASE WHEN COUNT(*) = 210 AND {j73_deg_bad} = 0 THEN 'PASS' ELSE 'FAIL' END AS verdict
            FROM silver.edges_j73
            UNION ALL
            SELECT '83 Lateral Cross-Cone Bridges' AS gate, COUNT(*)::INTEGER AS observed, 83 AS expected,
                   CASE WHEN COUNT(*) = 83 THEN 'PASS' ELSE 'FAIL' END AS verdict
            FROM silver.edges_j73 WHERE is_lateral
            UNION ALL
            SELECT 'Guard-Pair Violations (Expected 0)' AS gate, {guard_pair_bad}::INTEGER AS observed, 0 AS expected,
                   CASE WHEN {guard_pair_bad} = 0 THEN 'PASS' ELSE 'FAIL' END AS verdict
            """,
            built_at, git_head, manifest_rows,
        )

        # Meta manifest table (DuckDB)
        _register_arrow(
            con, "_tmp_meta_manifest", manifest_rows,
            pa.schema([
                ("built_at_utc", pa.string()), ("git_head", pa.string()),
                ("layer", pa.string()), ("table_name", pa.string()),
                ("parquet_path", pa.string()), ("row_count", pa.int32()),
                ("file_bytes", pa.int64()), ("sha256", pa.string()),
            ]),
        )
        con.execute("CREATE OR REPLACE TABLE meta.build_manifest AS SELECT * FROM _tmp_meta_manifest")
        con.unregister("_tmp_meta_manifest")

        # Postgres DDL + CSV export
        pg_dir = out_dir / "postgres"
        pg_csv_dir = pg_dir / "csv"
        pg_csv_dir.mkdir(parents=True, exist_ok=True)
        (pg_dir / "schema_postgres.sql").write_text(_postgres_schema_sql(), encoding="utf-8", newline="\n")

        pg_tables = [
            ("silver", t) for t in (
                "chapters", "orders", "guard_sites", "entry_doors", "entry_door_orders",
                "edges_g1", "edges_j73", "sources", "claims", "glossary", "symbols",
                "theorems", "theorem_chapters", "chunks",
            )
        ] + [
            ("gold", t) for t in (
                "leontief_orders", "stratum_regime_mart", "entry_door_mart",
                "manuscript_parts_mart", "bibliographic_decades_mart",
                "top_sources_mart", "audit_gates_mart",
            )
        ] + [("meta", "build_manifest")]

        for schema_name, tbl in pg_tables:
            csv_out = pg_csv_dir / f"{schema_name}__{tbl}.csv"
            csv_sql = str(csv_out).replace("'", "''")
            con.execute(f"COPY {schema_name}.{tbl} TO '{csv_sql}' (HEADER, FORMAT CSV)")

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
    finally:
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
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = (ROOT / out_dir).resolve()

    stats = build_lakehouse(out_dir)
    try:
        rel_out = out_dir.relative_to(ROOT).as_posix()
    except ValueError:
        rel_out = str(out_dir)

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
