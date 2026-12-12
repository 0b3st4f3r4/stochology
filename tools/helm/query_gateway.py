#!/usr/bin/env python3
"""CLI entrypoint for the Stochology Federated Query Gateway & Data Catalog server.

Delegates directly to the canonical chart file at
tools/helm/stochology-stack/files/query_gateway.py to avoid code duplication.
"""

from __future__ import annotations

import runpy
from pathlib import Path

TARGET = Path(__file__).resolve().parent / "stochology-stack" / "files" / "query_gateway.py"

if __name__ == "__main__":
    runpy.run_path(str(TARGET), run_name="__main__")
