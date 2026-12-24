"""Shared PostgreSQL and read-only SQLite helpers for `tools/stack/` scripts."""
from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path
from typing import Any


def quote_sql_ident(ident: str) -> str:
    """Double-quote a SQL identifier safely."""
    return '"' + str(ident).replace('"', '""') + '"'


def open_sqlite_readonly(
    path: Path,
    *,
    fallback_immutable: bool = True,
    row_factory: Any = None,
    timeout: float | None = None,
) -> sqlite3.Connection:
    """Open an existing SQLite database strictly read-only (`mode=ro`, optional `immutable=1`)."""
    if not path.is_file():
        raise FileNotFoundError(f"SQLite database not found: {path}")
    base_uri = path.resolve().as_uri()
    kwargs: dict[str, Any] = {"uri": True}
    if timeout is not None:
        kwargs["timeout"] = timeout
    con: sqlite3.Connection | None = None
    try:
        con = sqlite3.connect(f"{base_uri}?mode=ro", **kwargs)
        # Force WAL/-shm probing now so read-only dirs trigger the immutable fallback here.
        con.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
    except sqlite3.Error:
        if con is not None:
            con.close()
        if not fallback_immutable:
            raise
        con = sqlite3.connect(f"{base_uri}?immutable=1", **kwargs)
    if row_factory is not None:
        con.row_factory = row_factory
    return con


def add_pg_args(parser: argparse.ArgumentParser) -> None:
    """Register standard `--pg-*` connection flags honoring `PGPASSWORD` and `PG_PASSWORD`."""
    parser.add_argument("--pg-host", default=os.environ.get("PG_HOST", "127.0.0.1"))
    parser.add_argument("--pg-port", type=int, default=int(os.environ.get("PG_PORT", "5432")))
    parser.add_argument("--pg-db", default=os.environ.get("PG_DB", "stochology"))
    parser.add_argument("--pg-user", default=os.environ.get("PG_USER", "stochology"))
    parser.add_argument(
        "--pg-password",
        default=os.environ.get("PGPASSWORD") or os.environ.get("PG_PASSWORD", "stochology-dev"),
    )


def connect_pg(
    pg_host: str,
    pg_port: int,
    pg_db: str,
    pg_user: str,
    pg_password: str,
    *,
    connect_timeout: int | None = None,
) -> Any:
    """Open a psycopg2 connection with optional connect_timeout."""
    import psycopg2

    kwargs: dict[str, Any] = {
        "host": pg_host,
        "port": pg_port,
        "dbname": pg_db,
        "user": pg_user,
        "password": pg_password,
    }
    if connect_timeout is not None:
        kwargs["connect_timeout"] = connect_timeout
    return psycopg2.connect(**kwargs)
