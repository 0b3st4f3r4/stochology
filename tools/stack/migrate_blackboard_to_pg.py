#!/usr/bin/env python3
"""Read-only, verified mirror of Review Blackboard SQLite into PostgreSQL `review.*`.

Opens `book_review.sqlite` strictly read-only (`mode=ro`, fallback `immutable=1`),
verifies integrity with `PRAGMA quick_check`, and atomically mirrors every user
table into PostgreSQL schema `review` inside a single transaction so multi-agent
analytics and DuckDB federation can query it with full MVCC safety.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import os
import sys
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from stack._common import (
    add_pg_args,
    connect_pg,
    open_sqlite_readonly,
)
from stack._common import (
    quote_sql_ident as _quote_sql_ident,
)

DEFAULT_SQLITE_PATH = (
    Path(os.environ.get("STOCHOLOGY_REVIEW_ROOT") or (Path.home() / "stochology-review"))
    / "blackboard"
    / "book_review.sqlite"
)


def map_sqlite_type_to_pg(declared_type: str) -> str:
    upper = (declared_type or "").strip().upper()
    if any(tok in upper for tok in ("INT",)):
        return "BIGINT"
    if any(tok in upper for tok in ("REAL", "FLOA", "DOUB", "NUM", "DEC")):
        return "DOUBLE PRECISION"
    if "BLOB" in upper:
        return "BYTEA"
    if "BOOL" in upper:
        return "BOOLEAN"
    return "TEXT"


def read_sqlite_snapshot(path: Path) -> dict[str, Any]:
    scon = open_sqlite_readonly(path)
    try:
        check_rows = scon.execute("PRAGMA quick_check").fetchall()
        if check_rows != [("ok",)]:
            raise RuntimeError(f"SQLite integrity check failed for {path}: {check_rows}")

        tables = [
            row[0]
            for row in scon.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        ]
        extracted: list[dict[str, Any]] = []
        total_rows = 0
        for tbl in tables:
            qt = _quote_sql_ident(tbl)
            info = scon.execute(f"PRAGMA table_info({qt})").fetchall()
            cols = [
                {
                    "name": row[1],
                    "pg_type": map_sqlite_type_to_pg(row[2] or "TEXT"),
                    "notnull": bool(row[3]),
                    "pk": bool(row[5]),
                }
                for row in info
            ]
            if cols:
                col_select = ", ".join(_quote_sql_ident(c["name"]) for c in cols)
                rows = scon.execute(f"SELECT {col_select} FROM {qt}").fetchall()
            else:
                rows = []
            total_rows += len(rows)
            extracted.append({"name": tbl, "columns": cols, "rows": rows})

        return {
            "sqlite_path": str(path),
            "sqlite_bytes": path.stat().st_size,
            "tables": extracted,
            "table_count": len(extracted),
            "total_rows": total_rows,
        }
    finally:
        scon.close()


def _format_csv_cell(val: Any, pg_type: str) -> str:
    if val is None:
        return r"\N"
    if isinstance(val, (bytes, bytearray, memoryview)):
        return r"\x" + bytes(val).hex()
    if pg_type == "BOOLEAN" and isinstance(val, int):
        return "true" if val else "false"
    return str(val)


def mirror_to_postgres(
    snapshot: dict[str, Any],
    *,
    pg_host: str,
    pg_port: int,
    pg_db: str,
    pg_user: str,
    pg_password: str,
) -> dict[str, Any]:
    conn = connect_pg(
        pg_host,
        pg_port,
        pg_db,
        pg_user,
        pg_password,
        connect_timeout=10,
    )
    try:
        with conn, conn.cursor() as cur:
            cur.execute("CREATE SCHEMA IF NOT EXISTS review;")
            for tbl_info in snapshot["tables"]:
                tbl = tbl_info["name"]
                cols = tbl_info["columns"]
                if not cols:
                    continue
                qt = _quote_sql_ident(tbl)
                col_defs = [f"{_quote_sql_ident(c['name'])} {c['pg_type']}" for c in cols]
                pk_cols = [c["name"] for c in cols if c["pk"]]
                if pk_cols:
                    pk_sql = ", ".join(_quote_sql_ident(c) for c in pk_cols)
                    col_defs.append(f"PRIMARY KEY ({pk_sql})")

                cur.execute(f"DROP TABLE IF EXISTS review.{qt} CASCADE;")
                cur.execute(f"CREATE TABLE review.{qt} ({', '.join(col_defs)});")

                if tbl_info["rows"]:
                    buf = io.StringIO()
                    pg_types = [c["pg_type"] for c in cols]
                    for row in tbl_info["rows"]:
                        fields: list[str] = []
                        for idx, cell in enumerate(row):
                            formatted = _format_csv_cell(cell, pg_types[idx])
                            if cell is None:
                                fields.append(r"\N")
                            elif formatted == r"\N" or any(ch in formatted for ch in (',', '"', "\n", "\r")):
                                fields.append('"' + formatted.replace('"', '""') + '"')
                            else:
                                fields.append(formatted)
                        buf.write(",".join(fields) + "\n")
                    buf.seek(0)
                    col_list = ", ".join(_quote_sql_ident(c["name"]) for c in cols)
                    cur.copy_expert(
                        f"COPY review.{qt} ({col_list}) FROM STDIN WITH (FORMAT csv, NULL '\\N')",
                        buf,
                    )

            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS review._mirror_meta (
                    mirrored_at TIMESTAMPTZ NOT NULL,
                    sqlite_path TEXT NOT NULL,
                    sqlite_bytes BIGINT NOT NULL,
                    table_count INTEGER NOT NULL,
                    row_count BIGINT NOT NULL
                );
                """
            )
            cur.execute("TRUNCATE TABLE review._mirror_meta;")
            cur.execute(
                "INSERT INTO review._mirror_meta (mirrored_at, sqlite_path, sqlite_bytes, table_count, row_count) VALUES (%s, %s, %s, %s, %s);",
                (
                    dt.datetime.now(dt.timezone.utc),
                    snapshot["sqlite_path"],
                    int(snapshot["sqlite_bytes"]),
                    int(snapshot["table_count"]),
                    int(snapshot["total_rows"]),
                ),
            )
    finally:
        conn.close()

    return {
        "mirrored_tables": snapshot["table_count"],
        "mirrored_rows": snapshot["total_rows"],
        "sqlite_bytes": snapshot["sqlite_bytes"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sqlite-path", type=Path, default=DEFAULT_SQLITE_PATH)
    add_pg_args(parser)
    parser.add_argument("--dry-run", action="store_true", help="Verify SQLite snapshot without writing to PostgreSQL")
    args = parser.parse_args()

    snapshot = read_sqlite_snapshot(args.sqlite_path)
    if args.dry_run:
        print(
            f"migrate_blackboard_to_pg: dry-run ok ({snapshot['table_count']} tables, "
            f"{snapshot['total_rows']} rows, {snapshot['sqlite_bytes']} bytes)"
        )
        return 0

    stats = mirror_to_postgres(
        snapshot,
        pg_host=args.pg_host,
        pg_port=args.pg_port,
        pg_db=args.pg_db,
        pg_user=args.pg_user,
        pg_password=args.pg_password,
    )
    print(
        f"migrate_blackboard_to_pg: ok (tables={stats['mirrored_tables']}, "
        f"rows={stats['mirrored_rows']}, bytes={stats['sqlite_bytes']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
