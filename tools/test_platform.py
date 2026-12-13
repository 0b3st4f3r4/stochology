#!/usr/bin/env python3
"""Unit tests for Stochology platform tooling, CI checks, and query gateway guards."""
from __future__ import annotations

import ast
import importlib.util
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = ROOT / "tools"
SCRIPTS_DIR = ROOT / ".agents" / "scripts"
CHECKS_DIR = ROOT / ".github" / "checks"

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _load_module(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, f"Unable to load {path}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _collect_ast_symbols(paths: list[Path]) -> set[str]:
    names: set[str] = set()
    for p in paths:
        tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(node.name)
            elif isinstance(node, ast.Name):
                names.add(node.id)
            elif isinstance(node, ast.alias):
                names.add(node.asname or node.name.split(".")[0])
    return names


def _expand_regex_group_symbols(pattern: str) -> list[str]:
    """Extract literal symbol identifiers referenced in SPEC_SHRINKING_PATTERNS."""
    # Remove regex escape sequences like \b, \s, \d before expanding non-capturing groups
    expanded = re.sub(r"\\[bBsSdDwW]", " ", pattern)
    while True:
        m = re.search(r"([A-Za-z_][A-Za-z0-9_]*)\(\?:([^()]+)\)", expanded)
        if not m:
            break
        prefix = m.group(1)
        alts = m.group(2).split("|")
        replacement = "|".join(f"{prefix}{alt}" for alt in alts)
        expanded = expanded[: m.start()] + replacement + expanded[m.end() :]
    expanded = expanded.replace("(?:", " ")
    return [tok for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", expanded) if tok != "def"]


class TestCustodySpecShrinkingSymbols(unittest.TestCase):
    def test_spec_shrinking_symbols_resolve_in_ast(self) -> None:
        custody_mod = _load_module("test_custody_mod", SCRIPTS_DIR / "check_custody_provenance.py")
        script_symbols = _collect_ast_symbols(sorted(SCRIPTS_DIR.glob("*.py")))
        all_oracle_symbols = script_symbols | _collect_ast_symbols(sorted(CHECKS_DIR.glob("*.py")))

        patterns = [p.pattern for p in custody_mod.SPEC_SHRINKING_PATTERNS]
        # Pattern indices for Python constants and oracle functions in SPEC_SHRINKING_PATTERNS:
        #   - EM_DASH_EXEMPT_FILES|ATTESTED_LITERAL_EMDASH_QUOTES
        #   - VALID_ORACLE_TOKENS|...|SPEC_SHRINKING_PATTERNS
        #   - CONFUSABLE_LATIN_EXT_CODEPOINTS|...|EXPECTED_SINKS
        #   - check_*|validate_commit_trailers|...|analyze|main
        constant_pats = [
            p for p in patterns
            if "EM_DASH_EXEMPT_FILES" in p or "VALID_ORACLE_TOKENS" in p or "CONFUSABLE_LATIN_EXT_CODEPOINTS" in p
        ]
        self.assertEqual(len(constant_pats), 3)
        for pat in constant_pats:
            for sym in _expand_regex_group_symbols(pat):
                self.assertIn(sym, script_symbols, f"Constant symbol {sym!r} missing in .agents/scripts/*.py AST")

        func_pats = [p for p in patterns if "validate_commit_trailers" in p]
        self.assertEqual(len(func_pats), 1)
        for sym in _expand_regex_group_symbols(func_pats[0]):
            self.assertIn(
                sym,
                all_oracle_symbols,
                f"Oracle function symbol {sym!r} missing in .agents/scripts/*.py + .github/checks/*.py AST",
            )


class TestStructureParagraphAttributes(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.structure = _load_module("test_structure_mod", CHECKS_DIR / "structure.py")

    def test_month_prefix_after_offset_is_not_treated_as_citation(self) -> None:
        # Author name begins well past index 20 so relative year.start() != abs_start.
        prose = "In early archival surveys, Kolmogorov reported measurements in January 2021."
        self.assertFalse(self.structure.paragraph_attributes(prose))

    def test_true_attribution_after_offset_without_month_prefix(self) -> None:
        prose = "In early probability theory, Kolmogorov established the axioms in 1933."
        self.assertTrue(self.structure.paragraph_attributes(prose))


class TestQueryGatewayGuardsAndCors(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.qg = _load_module(
            "test_query_gateway_mod",
            TOOLS_DIR / "helm" / "stochology-stack" / "files" / "query_gateway.py",
        )

    def test_readonly_sql_allows_select_and_rejects_mutations(self) -> None:
        self.assertEqual(self.qg.validate_readonly_sql("SELECT 1 AS ok;"), "SELECT 1 AS ok")
        for bad_sql in (
            "INSERT INTO t VALUES (1)",
            "UPDATE t SET x = 1",
            "DELETE FROM t",
            "DROP TABLE t",
            "ATTACH '/tmp/x.db' AS x",
            "PRAGMA version",
            "SELECT 1; DROP TABLE t;",
            "SELECT * FROM read_text('/etc/passwd')",
        ):
            with self.subTest(sql=bad_sql), self.assertRaises(ValueError):
                self.qg.validate_readonly_sql(bad_sql)

        self.assertTrue(self.qg.is_allowed_cors_origin("http://127.0.0.1:8088"))
        self.assertTrue(self.qg.is_allowed_cors_origin("http://localhost:3000"))
        self.assertTrue(self.qg.is_allowed_cors_origin("http://catalog.stochology.local"))
        self.assertFalse(self.qg.is_allowed_cors_origin("https://evil.example"))
        self.assertFalse(self.qg.is_allowed_cors_origin("http://127.0.0.1.evil.example"))
        self.assertFalse(self.qg.is_allowed_cors_origin("http://127.0.0.1:8088.evil.example"))


class TestStochCorpusHelpers(unittest.TestCase):
    def test_chapter_part_boundaries(self) -> None:
        import _stoch_corpus as sc

        self.assertEqual(sc.chapter_part(0), "Prologue")
        self.assertEqual(sc.chapter_part(1), "I")
        self.assertEqual(sc.chapter_part(8), "I")
        self.assertEqual(sc.chapter_part(9), "II")
        self.assertEqual(sc.chapter_part(41), "III")
        self.assertEqual(sc.chapter_part(50), "IV")
        self.assertEqual(sc.chapter_part(51), "V")
        self.assertEqual(sc.chapter_part(85), "V")
        self.assertEqual(sc.chapter_part(86), "VI")
        self.assertEqual(sc.chapter_part(93), "VII")
        self.assertEqual(sc.chapter_part(100), "Other")

    def test_citation_and_source_dedup_helpers(self) -> None:
        import _stoch_corpus as sc

        self.assertEqual(sc.extract_cite_keys("Dehejia & Wahba", "1999"), ["dehejia:1999", "dehejia+wahba:1999"])
        self.assertEqual(sc.extract_claim_source_key("Wong et al. (2021)"), "wong:2021")
        self.assertIsNone(sc.extract_claim_source_key("undated note"))

        # Distinct dict instances with identical content must still coalesce cleanly
        e1 = {"author": "Wong et al.", "year": "2021", "doi": "10.1001/x", "entry": "Wong (2021)."}
        e2 = dict(e1)
        canon, alias_map = sc.group_source_aliases({"wong:2021": e1, "wong+other:2021": e2})
        self.assertEqual(len(canon), 1)
        self.assertEqual(canon[0][0], "wong+other:2021")
        self.assertEqual(alias_map["wong:2021"], "wong+other:2021")

    def test_table_b1_and_part_v_graph(self) -> None:
        import _stoch_corpus as sc

        app_b = ROOT / "book-src" / "appendix-b-architecture-verification.md"
        orders_map = sc.parse_table_b1_orders(app_b)
        sc.populate_part_v_parents(orders_map, ROOT / "book-src")
        orders, g1_edges, j73_edges = sc.compute_g1_and_j73_edges(orders_map)
        self.assertEqual(len(orders), 35)
        self.assertEqual(len(g1_edges), 83)
        self.assertGreater(len(j73_edges), 0)


class TestDatabaseConsolidation(unittest.TestCase):
    def test_lakehouse_graph_views_and_halfvec_ddl(self) -> None:
        import tempfile

        import duckdb

        lakehouse_mod = _load_module("test_build_lakehouse_mod", TOOLS_DIR / "lakehouse" / "build_lakehouse.py")
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            stats = lakehouse_mod.build_lakehouse(out_dir)
            self.assertEqual(stats["gate_fails"], 0)

            ddl = (out_dir / "postgres" / "schema_postgres.sql").read_text(encoding="utf-8")
            self.assertIn("halfvec(384)", ddl)
            self.assertIn("halfvec_cosine_ops", ddl)
            self.assertIn("gold.v_topology_summary", ddl)
            self.assertIn("gold.v_lake_vector_summary", ddl)

            con = duckdb.connect(str(out_dir / "catalog.duckdb"), read_only=True)
            try:
                orders, g1, j73, lat = con.execute("SELECT * FROM graph.v_topology_summary").fetchone()
                self.assertEqual(orders, 35)
                self.assertEqual(g1, 83)
                self.assertGreater(j73, 0)
                self.assertGreater(lat, 0)

                cone_cnt = con.execute("SELECT count(*) FROM graph.v_g1_cone WHERE target_id = 'S7R5'").fetchone()[0]
                self.assertGreater(cone_cnt, 10)
                self.assertEqual(con.execute("SELECT count(*) FROM graph.v_guard_site_coverage").fetchone()[0], 7)
                self.assertGreater(con.execute("SELECT count(*) FROM graph.v_leontief_entry_doors").fetchone()[0], 0)
                self.assertGreater(con.execute("SELECT count(*) FROM graph.v_theorem_traceability").fetchone()[0], 0)
            finally:
                con.close()

    def test_query_gateway_consolidated_services(self) -> None:
        from unittest import mock

        qg = _load_module(
            "test_query_gateway_mod",
            TOOLS_DIR / "helm" / "stochology-stack" / "files" / "query_gateway.py",
        )
        with (
            mock.patch.object(qg, "METRICS_BACKEND", "victoriametrics"),
            mock.patch.object(qg, "_http_probe", return_value=(True, 200, 1.2)),
            mock.patch.object(qg, "open_federated_connection") as m_conn,
        ):
            m_conn.return_value = (mock.MagicMock(), {"pg": {"attached": True}})
            res = qg.probe_stack_services(use_cache=False)
            ids = {s["id"] for s in res["services"]}
            self.assertEqual(ids, {"grafana", "openclaw", "query-gateway", "prometheus", "loki", "postgres"})
            prom_svc = next(s for s in res["services"] if s["id"] == "prometheus")
            self.assertIn("VictoriaMetrics", prom_svc["name"])
            self.assertNotIn("/cypher", qg.build_openapi_spec()["paths"])

    def test_blackboard_sqlite_mirror_reader(self) -> None:
        import sqlite3
        import tempfile

        mirror_mod = _load_module("test_mirror_bb_mod", TOOLS_DIR / "helm" / "migrate_blackboard_to_pg.py")
        self.assertEqual(mirror_mod.map_sqlite_type_to_pg("INTEGER"), "BIGINT")
        self.assertEqual(mirror_mod.map_sqlite_type_to_pg("REAL"), "DOUBLE PRECISION")
        self.assertEqual(mirror_mod.map_sqlite_type_to_pg("BLOB"), "BYTEA")
        self.assertEqual(mirror_mod.map_sqlite_type_to_pg("TEXT"), "TEXT")

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "bb.sqlite"
            con = sqlite3.connect(str(db_path))
            con.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, label TEXT, raw BLOB)")
            con.execute("INSERT INTO sample VALUES (1, 'ok', X'DEADBEEF')")
            con.commit()
            con.close()

            snap = mirror_mod.read_sqlite_snapshot(db_path)
            self.assertEqual(snap["table_count"], 1)
            self.assertEqual(snap["total_rows"], 1)
            self.assertEqual(snap["tables"][0]["name"], "sample")
            self.assertEqual(mirror_mod._format_csv_cell(b"\xde\xad", "BYTEA"), r"\xdead")


if __name__ == "__main__":
    unittest.main()
