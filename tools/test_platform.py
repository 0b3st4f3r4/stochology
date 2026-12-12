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
            with self.subTest(sql=bad_sql):
                with self.assertRaises(ValueError):
                    self.qg.validate_readonly_sql(bad_sql)

    def test_readonly_cypher_allows_match_and_rejects_mutations(self) -> None:
        self.assertEqual(
            self.qg.validate_readonly_cypher("MATCH (n:Order) RETURN n.id LIMIT 5"),
            "MATCH (n:Order) RETURN n.id LIMIT 5",
        )
        for bad_cypher in (
            "CREATE (n:Evil {id: 1})",
            "MATCH (n) DELETE n",
            "MATCH (n) DETACH DELETE n",
            "MATCH (n) SET n.x = 1",
            "MERGE (n:Order {id: 'S1R1'})",
            "CALL dbms.security.listUsers()",
            "SHOW USERS",
            "MATCH (n) RETURN n; CREATE (x:Bad)",
        ):
            with self.subTest(cypher=bad_cypher):
                with self.assertRaises(ValueError):
                    self.qg.validate_readonly_cypher(bad_cypher)

    def test_cors_allowlist(self) -> None:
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


if __name__ == "__main__":
    unittest.main()
