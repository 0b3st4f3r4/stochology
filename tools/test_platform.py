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


class SpecShrinkingPathGateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module("test_custody_mod", SCRIPTS_DIR / "check_custody_provenance.py")

    def test_new_tool_entrypoint_is_not_spec_shrinking(self) -> None:
        added = ["def main() -> int:", "    return 0", "", 'if __name__ == "__main__":', "    sys.exit(main())"]
        self.assertFalse(self.mod._has_path_spec_shrinking("tools/verify_step3_routing.py", added, added))

    def test_gate_script_entrypoint_still_counts(self) -> None:
        added = ["def main() -> int:", "    return 0"]
        self.assertTrue(self.mod._has_path_spec_shrinking(".agents/scripts/check_custody_provenance.py", added, added))

    def test_non_allowlisted_path_with_suspicious_line_is_ignored(self) -> None:
        added = ["fail-on-severity", "def main() -> int:"]
        self.assertFalse(self.mod._has_path_spec_shrinking("tools/anything.py", added, added))

    def test_pdf_asset_exemption_and_bounded_thresholds(self) -> None:
        self.assertTrue(self.mod._is_pdf_asset_file("stochology.pdf"))
        self.assertTrue(self.mod._is_pdf_asset_file("translations/pt-BR/stochology.pdf"))
        self.assertFalse(self.mod._is_pdf_asset_file("docs/random.pdf"))
        self.assertGreaterEqual(self.mod.PER_FILE_PDF_BYTES_THRESHOLD, 35_000_000)
        self.assertGreaterEqual(
            self.mod.PDF_TOTAL_BYTES_THRESHOLD,
            self.mod.PER_FILE_PDF_BYTES_THRESHOLD,
        )

    def test_role_matrix_owner_developer_viewer_custody_signoff(self) -> None:
        from unittest import mock

        base_trailers = {
            "Authorship-Vintage": "human-led-ai-assisted",
            "Custody-Tier": "tier1-invariant-core",
            "Oracle-Verified": "structure, notation, sympy, custody, blind-review:reports/reviews/attested/test.md",
            "Human-T1-Signoff": "Silvano Neto",
        }
        # Owner (founder) can self-sign Tier-1 and spec-shrinking commits even without third-party approvers.
        owner_issues = self.mod.validate_commit_trailers(
            dict(base_trailers),
            self.mod._T1,
            author_name="Silvano Neto",
            committer_name="Silvano Neto",
            spec_shrinking=True,
            verified_approvers_set=set(),
            allow_pending_blind_review=True,
        )
        self.assertEqual(owner_issues, [])

        # Developer cannot self-sign.
        dev_self_issues = self.mod.validate_commit_trailers(
            {**base_trailers, "Human-T1-Signoff": "Alice Dev"},
            self.mod._T1,
            author_name="Alice Dev",
            committer_name="Alice Dev",
            spec_shrinking=False,
            allow_pending_blind_review=True,
        )
        self.assertTrue(any("self-signoff" in msg for msg in dev_self_issues), dev_self_issues)

        # Developer can sign off on another developer's Tier-1 commit.
        dev_peer_issues = self.mod.validate_commit_trailers(
            {**base_trailers, "Human-T1-Signoff": "Alice Dev"},
            self.mod._T1,
            author_name="Bob Dev",
            committer_name="Bob Dev",
            spec_shrinking=False,
            allow_pending_blind_review=True,
        )
        self.assertEqual(dev_peer_issues, [])

        # Read-only viewer cannot sign Human-T1-Signoff.
        with mock.patch.object(self.mod, "_VIEWER_KEYS", self.mod._rik("Carol Viewer")):
            viewer_issues = self.mod.validate_commit_trailers(
                {**base_trailers, "Human-T1-Signoff": "Carol Viewer"},
                self.mod._T1,
                author_name="Bob Dev",
                committer_name="Bob Dev",
                spec_shrinking=False,
                allow_pending_blind_review=True,
            )
            self.assertTrue(any("viewer cannot sign Human-T1-Signoff" in msg for msg in viewer_issues), viewer_issues)

        # Non-human accounts remain rejected even on owner commits.
        bot_issues = self.mod.validate_commit_trailers(
            {**base_trailers, "Human-T1-Signoff": "OpenClaw Agent"},
            self.mod._T1,
            author_name="Silvano Neto",
            committer_name="Silvano Neto",
            spec_shrinking=False,
            allow_pending_blind_review=True,
        )
        self.assertTrue(any("non-human Human-T1-Signoff" in msg for msg in bot_issues), bot_issues)

    def test_prose_bloat_toggle_disables_only_prose_limits(self) -> None:
        from unittest import mock

        self.assertFalse(self.mod.PROSE_BLOAT_ENABLED)
        prose_path = "book-src/01-deciding-without-knowing.md"
        gov_path = ".agents/rules/03-ai-custody-workflow.md"
        big_prose_lines = ["Added didactic explanation."] * (self.mod.PER_FILE_BLOAT_LINE_THRESHOLD + 50)
        big_gov_lines = ["Governance addition."] * (self.mod.PER_FILE_GOVERNANCE_ADDED_LINE_THRESHOLD + 20)

        def run_synth(path: str, added: int, net_words: int, lines: list[str], *, prose_enabled: bool) -> dict:
            with (
                mock.patch.object(self.mod, "PROSE_BLOAT_ENABLED", prose_enabled),
                mock.patch.object(
                    self.mod,
                    "_working_stats",
                    return_value=(
                        [(added, 0, path)],
                        {path: lines},
                        {path: net_words},
                        {path: net_words},
                        None,
                    ),
                ),
                mock.patch.object(self.mod, "_reviews_history_mutations", return_value=[]),
                mock.patch.object(self.mod, "_diff_paths", return_value=[]),
                mock.patch.object(self.mod, "_audit_commits", return_value=[]),
            ):
                return self.mod.analyze(strict_bloat=True, working_tree=True)

        disabled_prose = run_synth(
            prose_path,
            self.mod.PER_FILE_GROSS_ADDED_LINE_THRESHOLD + 100,
            self.mod.PROSE_BLOAT_WORD_THRESHOLD + 500,
            big_prose_lines,
            prose_enabled=False,
        )
        self.assertFalse(disabled_prose["summary"]["prose_bloat_enabled"])
        self.assertFalse(disabled_prose["summary"]["bloat_alert"])
        self.assertEqual(disabled_prose["summary"]["per_file_bloat_files"], [])
        self.assertEqual(disabled_prose["summary"]["verdict"], "PASS")

        enabled_prose = run_synth(
            prose_path,
            self.mod.PER_FILE_GROSS_ADDED_LINE_THRESHOLD + 100,
            self.mod.PROSE_BLOAT_WORD_THRESHOLD + 500,
            big_prose_lines,
            prose_enabled=True,
        )
        self.assertTrue(enabled_prose["summary"]["prose_bloat_enabled"])
        self.assertTrue(enabled_prose["summary"]["bloat_alert"])
        self.assertEqual(enabled_prose["summary"]["per_file_bloat_files"], [prose_path])
        self.assertEqual(enabled_prose["summary"]["verdict"], "FAIL")

        disabled_prose_big_gov = run_synth(
            gov_path,
            self.mod.PER_FILE_GOVERNANCE_ADDED_LINE_THRESHOLD + 20,
            self.mod.PER_FILE_GOVERNANCE_WORD_DIFF_THRESHOLD + 100,
            big_gov_lines,
            prose_enabled=False,
        )
        self.assertTrue(disabled_prose_big_gov["summary"]["bloat_alert"])
        self.assertEqual(disabled_prose_big_gov["summary"]["per_file_non_prose_bloat_files"], [gov_path])
        self.assertEqual(disabled_prose_big_gov["summary"]["verdict"], "FAIL")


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
        self.assertEqual(sc.chapter_part(86), "V")
        self.assertEqual(sc.chapter_part(90), "V")
        self.assertEqual(sc.chapter_part(91), "VI")
        self.assertEqual(sc.chapter_part(98), "VII")
        self.assertEqual(sc.chapter_part(104), "VII")
        self.assertEqual(sc.chapter_part(105), "Other")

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


class TestCompanionAssetBuilder(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bwa = _load_module("test_build_web_assets_mod", TOOLS_DIR / "build_web_assets.py")
        cls.prov = cls.bwa.build_provenance_json()
        cls.comp = cls.bwa.build_companion_json(cls.prov)

    def test_top_level_catalogs_and_seven_rooms(self) -> None:
        self.assertEqual(self.comp["version"], 1)
        self.assertIn("Reflexive Brake 4", self.comp["brakeNote"])
        self.assertEqual([f["id"] for f in self.comp["falsifiers"]], ["F1", "F2", "F3", "F4", "F5"])
        self.assertEqual([r["id"] for r in self.comp["refusals"]], ["R1", "R2", "R3", "CARE/FPIC"])
        self.assertEqual([b["id"] for b in self.comp["brakes"]], ["B1", "B2", "B3", "B4"])

        rooms = self.comp["rooms"]
        self.assertEqual(len(rooms), 7)
        self.assertEqual([r["room"] for r in rooms], ["S1", "S2", "S3", "S4", "S5", "S6", "S7"])
        self.assertEqual([r["doorId"] for r in rooms], [d["id"] for d in self.bwa.DOORS])
        self.assertEqual([r["anchor"] for r in rooms], ["T5*", "T1*", "T4*", "T2*", "T3*", "T6*", "T7*"])

    def test_verbatim_evidence_and_valid_chapter_targets(self) -> None:
        book_src = ROOT / "book-src"
        ledger_by_source = {row["source"]: row for row in self.prov["ledger"]}

        for room in self.comp["rooms"]:
            with self.subTest(room=room["room"]):
                self.assertEqual(set(room["prompts"].keys()), {"p1", "p2", "p3", "collective"})
                self.assertGreater(len(room["chapters"]), 0)
                for ch in room["chapters"]:
                    self.assertTrue(ch["file"].endswith(".html"))
                    md_path = book_src / f"{ch['file'][:-5]}.md"
                    self.assertTrue(md_path.is_file(), f"Missing chapter target: {md_path}")

                self.assertGreater(len(room["evidence"]), 0)
                for ev in room["evidence"]:
                    self.assertIn(ev["sourceKey"], self.prov["sources"])
                    src = self.prov["sources"][ev["sourceKey"]]
                    self.assertEqual(ev["entry"], src["entry"])
                    self.assertEqual(ev["doi"], src["doi"])
                    self.assertIn(ev["source"], ledger_by_source)
                    row = ledger_by_source[ev["source"]]
                    self.assertEqual(ev["claim"], row["claim"])
                    self.assertEqual(ev["report"], row["report"])

    def test_lean_signatures_are_balanced_and_untruncated(self) -> None:
        by_thm = {row["thm"]: row for row in self.prov["lean"]}
        self.assertGreaterEqual(len(by_thm), 12)
        for thm, row in by_thm.items():
            sig = row.get("sig", "")
            self.assertTrue(sig, f"Missing extracted signature for {thm}")
            self.assertEqual(sig.count("("), sig.count(")"), f"Unbalanced parens in {thm}: {sig}")
            self.assertEqual(sig.count("{"), sig.count("}"), f"Unbalanced braces in {thm}: {sig}")
        self.assertIn("contingency := c2", by_thm["contingency_invariance"]["sig"])
        for sym in self.prov["symbols"]:
            self.assertNotIn(r"\_", sym["sym"], f"Escaped underscore leaked in symbol math: {sym['sym']}")

        self.assertEqual(self.bwa._lean_expr_to_tex("x⁻¹"), "x^{-1}")
        mu_tex = self.bwa._lean_sig_to_tex("(μ₀ : Rat) : μ₀ = μ₀")
        self.assertIn(r"\mu_{0}", mu_tex)
        self.assertNotIn("₀", mu_tex)

        catalog = self.bwa.build_lean_proofs_json()
        self.assertGreaterEqual(catalog["stats"]["theorems"], 600)
        self.assertGreaterEqual(catalog["stats"]["modules"], 30)
        for row in catalog["theorems"]:
            self.assertTrue(row["sig"], f"Empty sig for {row['thm']}")
            self.assertTrue(row["tex"], f"Empty tex for {row['thm']}")
            self.assertEqual(row["tex"].count("{"), row["tex"].count("}"), f"Unbalanced TeX braces for {row['thm']}: {row['tex']}")
            self.assertIsNone(re.search(r"[₀-₉⁰-⁹⁻]", row["tex"]), f"Raw Unicode sub/superscript in TeX for {row['thm']}: {row['tex']}")
            self.assertGreaterEqual(row["line"], 1)
            self.assertTrue((ROOT / row["module"]).is_file(), f"Missing module path {row['module']}")

    def test_provenance_i18n_overlays_cover_all_editions(self) -> None:
        def _unescaped_dollar_count(text: str) -> int:
            return len(re.findall(r"(?<!\\)\$", text or ""))

        overlays = self.bwa.build_provenance_i18n_overlays(self.prov)
        expected = {"af", "ar", "de", "es", "fr", "hi", "it", "ja", "pt-BR", "ru", "zh-CN"}
        self.assertEqual(set(overlays.keys()), expected)
        for row in self.prov["ledger"]:
            for fld in ("claim", "source", "report"):
                self.assertEqual(_unescaped_dollar_count(row.get(fld, "")) % 2, 0, f"Unclosed math delimiter in EN ledger {fld}: {row.get(fld)}")
        perdomo_en = next(r for r in self.prov["ledger"] if "Perdomo" in r["source"])
        self.assertIn(r"1 + \lambda", perdomo_en["report"])
        expected_keys = [self.bwa.extract_claim_source_key(r["source"]) for r in self.prov["ledger"]]
        for lang, ov in overlays.items():
            with self.subTest(lang=lang):
                self.assertEqual([r.get("k") for r in ov["ledger"]], expected_keys)
                for row in ov["ledger"]:
                    for fld in ("claim", "source", "report"):
                        self.assertEqual(_unescaped_dollar_count(row.get(fld, "")) % 2, 0, f"Unclosed math delimiter in {lang} ledger {fld}: {row.get(fld)}")
                self.assertGreaterEqual(len(ov["glossary"]), 230)
                self.assertEqual(len(ov["symbols"]), len(self.prov["symbols"]))
                for sym in ov["symbols"]:
                    self.assertNotIn(r"\_", sym["sym"], f"Escaped underscore leaked in {lang} symbol: {sym['sym']}")
        pt_wong = [r for r in overlays["pt-BR"]["ledger"] if r.get("k") == "wong:2021"][0]
        self.assertIn("sepse", pt_wong["claim"].lower())

    def test_fail_closed_on_missing_source_key_or_ledger_match(self) -> None:
        # Missing sourceKey
        prov_missing_key = {
            "ledger": list(self.prov["ledger"]),
            "sources": {k: v for k, v in self.prov["sources"].items() if k != "drilling:2011"},
        }
        with self.assertRaises(RuntimeError):
            self.bwa.build_companion_json(prov_missing_key)

        # Missing ledgerMatch (0 rows)
        prov_missing_row = {
            "ledger": [r for r in self.prov["ledger"] if "Deepwater Horizon" not in r["source"]],
            "sources": dict(self.prov["sources"]),
        }
        with self.assertRaises(RuntimeError):
            self.bwa.build_companion_json(prov_missing_row)

        # Ambiguous ledgerMatch (>1 rows)
        dup_row = next(r for r in self.prov["ledger"] if "Deepwater Horizon" in r["source"])
        prov_dup_row = {
            "ledger": list(self.prov["ledger"]) + [dict(dup_row)],
            "sources": dict(self.prov["sources"]),
        }
        with self.assertRaises(RuntimeError):
            self.bwa.build_companion_json(prov_dup_row)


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
            fmt_schema = qg.build_openapi_spec()["paths"]["/query"]["post"]["requestBody"]["content"]["application/json"]["schema"]["properties"]["format"]
            self.assertEqual(fmt_schema["enum"], ["json", "arrays", "tsv"])

    def test_query_gateway_output_formats(self) -> None:
        from unittest import mock

        import duckdb

        qg = _load_module(
            "test_query_gateway_formats_mod",
            TOOLS_DIR / "helm" / "stochology-stack" / "files" / "query_gateway.py",
        )
        sql = "SELECT * FROM (VALUES (1, 'a\tb\nc', NULL), (2, 'ok', 3.5)) AS t(id, label, score)"

        def _fresh_mem():
            con = duckdb.connect(":memory:")
            return con, {}

        with mock.patch.object(qg, "open_federated_connection", side_effect=lambda **_: _fresh_mem()):
            res_json = qg.execute_federated_sql(sql)
            self.assertEqual(res_json["columns"], ["id", "label", "score"])
            self.assertEqual(res_json["rows"], [{"id": 1, "label": "a\tb\nc", "score": None}, {"id": 2, "label": "ok", "score": 3.5}])

            res_arr = qg.execute_federated_sql(sql, fmt="arrays")
            self.assertEqual(res_arr["format"], "arrays")
            self.assertEqual(res_arr["rows"], [[1, "a\tb\nc", None], [2, "ok", 3.5]])

            res_tsv = qg.execute_federated_sql(sql, fmt="tsv")
            self.assertEqual(res_tsv["format"], "tsv")
            lines = res_tsv["tsv"].split("\n")
            self.assertEqual(len(lines), 3)
            self.assertEqual(lines[0], "id\tlabel\tscore")
            self.assertEqual(lines[1], "1\ta\\tb\\nc\t")
            self.assertEqual(lines[2], "2\tok\t3.5")

            with self.assertRaises(ValueError):
                qg.execute_federated_sql(sql, fmt="xml")

    def test_tokenjuice_rules_valid_and_rtk_preserved(self) -> None:
        import json

        rules_dir = ROOT / ".tokenjuice" / "rules"
        rule_files = sorted(rules_dir.glob("*.json"))
        self.assertGreaterEqual(len(rule_files), 5)
        rules_by_id = {}
        for rf in rule_files:
            data = json.loads(rf.read_text(encoding="utf-8"))
            self.assertIn("id", data, f"Missing id in {rf.name}")
            self.assertIn("match", data, f"Missing match in {rf.name}")
            rules_by_id[data["id"]] = data
        rtk_rule = rules_by_id["stochology/rtk-passthrough"]
        self.assertGreaterEqual(rtk_rule["summarize"]["head"], 1000)
        self.assertGreaterEqual(rtk_rule["summarize"]["tail"], 1000)
        self.assertTrue(rtk_rule["failure"]["preserveOnFailure"])
        layer0 = rules_by_id["stochology/layer0-checks"]
        self.assertIn("commandIncludesAny", layer0["match"])
        cargo_rule = rules_by_id["stochology/cargo-build-clippy"]
        self.assertIn("argvIncludesAny", cargo_rule["match"])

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

    def test_sync_openclaw_ops_provider_usage_and_quotas(self) -> None:
        import json
        import sqlite3
        import tempfile

        ops_mod = _load_module("test_sync_ops_mod", TOOLS_DIR / "helm" / "sync_openclaw_ops.py")
        with tempfile.TemporaryDirectory() as tmpdir:
            oc_dir = Path(tmpdir)
            (oc_dir / "openclaw.json").write_text(
                json.dumps(
                    {
                        "plugins": {
                            "entries": {
                                "google": {"enabled": True},
                                "openai": {"enabled": True},
                                "xai": {"enabled": True},
                                "openrouter": {"enabled": True},
                            }
                        },
                        "agents": {
                            "defaults": {"model": {"primary": "google/gemini-4-hydrogen"}},
                            "entries": {
                                "main": {"model": {"primary": "google/gemini-4-hydrogen"}},
                                "rust-core": {"model": {"primary": "openai/gpt-6.3-astra"}},
                                "redteam-auditor": {
                                    "model": {"primary": "xai/grok-4.7"},
                                    "tools": {"deny": ["edit", "apply_patch"]},
                                },
                            },
                        },
                    }
                ),
                encoding="utf-8",
            )

            # Full schema with entry_json (secret key in unused field + token stats)
            main_db = oc_dir / "agents" / "main" / "agent" / "openclaw-agent.sqlite"
            main_db.parent.mkdir(parents=True, exist_ok=True)
            con = sqlite3.connect(str(main_db))
            con.execute("CREATE TABLE session_windows (session_key TEXT, model TEXT, model_provider TEXT, updated_at INTEGER)")
            con.execute(
                "CREATE TABLE session_nodes (session_key TEXT PRIMARY KEY, current_session_id TEXT, status TEXT, display_name TEXT, created_at INTEGER, updated_at INTEGER, last_activity_at INTEGER, entry_json TEXT)"
            )
            con.execute("CREATE TABLE transcript_events (id INTEGER PRIMARY KEY)")
            con.execute(
                "INSERT INTO session_nodes VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "agent:main:s1",
                    "sid-1",
                    "done",
                    "smoke sk-or-v1-shouldnotleak123456",
                    1797170000000,
                    1797170005000,
                    1797170005000,
                    json.dumps(
                        {
                            "modelProvider": "google",
                            "model": "gemini-4-hydrogen",
                            "inputTokens": 1200,
                            "outputTokens": 80,
                            "totalTokens": 1280,
                            "cacheRead": 500,
                            "estimatedCostUsd": 0.0,
                            "runtimeMs": 1500,
                            "abortedLastRun": False,
                        }
                    ),
                ),
            )
            con.execute(
                "INSERT INTO session_nodes VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "agent:main:s2_unattributed",
                    "sid-1b",
                    "done",
                    "historical-no-model",
                    1797170000000,
                    1797170005000,
                    1797170005000,
                    json.dumps({"totalTokens": 5000, "cacheRead": 2000}),
                ),
            )
            con.commit()
            con.close()

            # Legacy minimal schema without entry_json (backwards compatibility)
            rust_db = oc_dir / "agents" / "rust-core" / "agent" / "openclaw-agent.sqlite"
            rust_db.parent.mkdir(parents=True, exist_ok=True)
            con2 = sqlite3.connect(str(rust_db))
            con2.execute("CREATE TABLE session_windows (session_key TEXT, model TEXT, model_provider TEXT, updated_at INTEGER)")
            con2.execute(
                "CREATE TABLE session_nodes (session_key TEXT PRIMARY KEY, current_session_id TEXT, status TEXT, display_name TEXT, created_at INTEGER, updated_at INTEGER, last_activity_at INTEGER)"
            )
            con2.execute("CREATE TABLE transcript_events (id INTEGER PRIMARY KEY)")
            con2.execute(
                "INSERT INTO session_nodes VALUES (?, ?, ?, ?, ?, ?, ?)",
                ("agent:rust-core:s1", "sid-2", "done", "legacy", 1797170000000, 1797170006000, 1797170006000),
            )
            con2.commit()
            con2.close()

            snap = ops_mod.collect_snapshot(oc_dir, include_live_usage=False)
            self.assertEqual(snap["extraction_errors"], [])
            self.assertEqual(len(snap["sessions"]), 3)
            usage = {(r[0], r[1]): r for r in snap["provider_usage"]}
            self.assertIn(("google", "google/gemini-4-hydrogen"), usage)
            self.assertEqual(usage[("google", "google/gemini-4-hydrogen")][5], 1280)
            self.assertNotIn(("openai", "openai/gpt-6.3-astra"), usage)
            self.assertIn(("unknown", "unknown"), usage)
            self.assertEqual(usage[("unknown", "unknown")][5], 5000)
            self.assertEqual(usage[("unknown", "unknown")][6], 2000)
            quotas = {r[0]: r for r in snap["provider_quotas"]}
            self.assertEqual(set(quotas.keys()), {"google", "openai", "xai", "openrouter"})
            self.assertEqual(quotas["google"][6], "local_telemetry")

    def test_sync_openclaw_ops_transcript_zstd_daily_and_audit(self) -> None:
        import json
        import shutil
        import sqlite3
        import subprocess
        import tempfile

        ops_mod = _load_module("test_sync_ops_tx_mod", TOOLS_DIR / "helm" / "sync_openclaw_ops.py")
        with tempfile.TemporaryDirectory() as tmpdir:
            oc_dir = Path(tmpdir)
            (oc_dir / "openclaw.json").write_text(
                json.dumps(
                    {
                        "agents": {
                            "defaults": {"model": {"primary": "google/gemini-4-hydrogen"}},
                            "entries": {
                                "main": {"model": {"primary": "google/gemini-4-hydrogen"}},
                                "redteam-auditor": {
                                    "model": {"primary": "xai/grok-4.7"},
                                    "tools": {"deny": ["edit", "apply_patch"]},
                                },
                            },
                        }
                    }
                ),
                encoding="utf-8",
            )

            # State DB with 3 audit_events across 2 sequences/actions
            state_db = oc_dir / "state" / "openclaw.sqlite"
            state_db.parent.mkdir(parents=True, exist_ok=True)
            scon = sqlite3.connect(str(state_db))
            scon.execute(
                "CREATE TABLE audit_events (sequence INTEGER PRIMARY KEY, event_id TEXT, occurred_at INTEGER, "
                "kind TEXT, action TEXT, status TEXT, error_code TEXT, agent_id TEXT, tool_name TEXT, duration_ms INTEGER)"
            )
            scon.execute(
                "CREATE TABLE cron_jobs (job_id TEXT PRIMARY KEY, name TEXT, declaration_key TEXT, owner_agent_id TEXT, "
                "agent_id TEXT, enabled INTEGER, payload_kind TEXT, job_json TEXT, state_json TEXT, updated_at INTEGER)"
            )
            scon.execute(
                "CREATE TABLE gateway_boot_lifecycle (boot_id TEXT PRIMARY KEY, pid INTEGER, started_at_ms INTEGER, "
                "completed_at_ms INTEGER, outcome TEXT, reason TEXT)"
            )
            scon.executemany(
                "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (10, "e1", 1797379200000, "hook", "skill-workshop-review", "ok", None, "redteam-auditor", None, 1500),
                    (11, "e2", 1797379260000, "llm", "embedded_run", "error", "context_overflow", "redteam-auditor", None, 2500),
                    (12, "e3", 1797379320000, "tool", "read", "ok", None, "main", "read", 200),
                ],
            )
            scon.commit()
            scon.close()

            # Redteam DB with full transcript_events (multi-run, delivery-mirror, unavailable entry_json, optional zstd)
            rt_db = oc_dir / "agents" / "redteam-auditor" / "agent" / "openclaw-agent.sqlite"
            rt_db.parent.mkdir(parents=True, exist_ok=True)
            rcon = sqlite3.connect(str(rt_db))
            rcon.execute("CREATE TABLE session_windows (session_id TEXT, session_key TEXT, model TEXT, model_provider TEXT, updated_at INTEGER)")
            rcon.execute(
                "CREATE TABLE session_nodes (session_key TEXT PRIMARY KEY, current_session_id TEXT, status TEXT, "
                "display_name TEXT, created_at INTEGER, updated_at INTEGER, last_activity_at INTEGER, entry_json TEXT)"
            )
            rcon.execute(
                "CREATE TABLE transcript_events (session_id TEXT, seq INTEGER, created_at INTEGER, "
                "message_role TEXT, event_json TEXT, event_zstd BLOB, event_utf8_bytes INTEGER)"
            )
            rcon.execute(
                "INSERT INTO session_nodes VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "agent:redteam-auditor:main",
                    "sid-rt-2",
                    "done",
                    "main",
                    1797379200000,
                    1797379260000,
                    1797379260000,
                    # entry_json overwritten by latest run with usageReport=unavailable -> 0 cost
                    json.dumps(
                        {
                            "modelProvider": "xai",
                            "model": "grok-4.7",
                            "inputTokens": 10,
                            "outputTokens": 5,
                            "totalTokens": 15,
                            "cacheRead": 0,
                            "estimatedCostUsd": None,
                        }
                    ),
                ),
            )
            rcon.execute(
                "INSERT INTO session_windows VALUES (?, ?, ?, ?, ?)",
                ("sid-rt-1", "agent:redteam-auditor:main", "grok-4.7", "xai", 1797379200000),
            )

            turn1 = json.dumps(
                {
                    "message": {
                        "role": "assistant",
                        "provider": "xai",
                        "model": "grok-4.7",
                        "usage": {
                            "input": 1000,
                            "output": 200,
                            "cacheRead": 500,
                            "totalTokens": 1700,
                            "cost": {"total": 0.50},
                        },
                    }
                }
            )
            turn2 = json.dumps(
                {
                    "message": {
                        "role": "assistant",
                        "provider": "google",
                        "model": "gemini-4-neon",
                        "usage": {
                            "input": 2000,
                            "output": 400,
                            "cacheRead": 1000,
                            "totalTokens": 3400,
                            "cost": {"total": 0.0},
                        },
                    }
                }
            )
            mirror_turn = json.dumps(
                {
                    "message": {
                        "role": "assistant",
                        "provider": "openclaw",
                        "model": "delivery-mirror",
                        "usage": {"input": 999, "output": 999, "totalTokens": 1998, "cost": {"total": 99.0}},
                    }
                }
            )
            rcon.execute(
                "INSERT INTO transcript_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                ("sid-rt-1", 1, 1797379200000, "assistant", turn1, None, None),
            )
            rcon.execute(
                "INSERT INTO transcript_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                ("sid-rt-2", 2, 1797379260000, "assistant", mirror_turn, None, None),
            )

            zstd_bin = shutil.which("zstd")
            if zstd_bin:
                zblob = subprocess.run([zstd_bin, "-c"], input=turn2.encode("utf-8"), capture_output=True, check=True).stdout
                rcon.execute(
                    "INSERT INTO transcript_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ("sid-rt-2", 3, 1797379270000, "assistant", None, zblob, len(turn2.encode("utf-8"))),
                )
            else:
                rcon.execute(
                    "INSERT INTO transcript_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ("sid-rt-2", 3, 1797379270000, "assistant", turn2, None, None),
                )
            rcon.commit()
            rcon.close()

            snap = ops_mod.collect_snapshot(oc_dir, include_live_usage=False, audit_since_sequence=10)
            self.assertEqual(snap["extraction_errors"], [])
            # audit_since_sequence=10 filters out sequence 10, keeping 11 and 12
            self.assertEqual([r[0] for r in snap["audit_events"]], [11, 12])
            # audit_summary covers all 3 events
            self.assertEqual(sum(r[6] for r in snap["audit_summary"]), 3)

            # Session row sums both runs (1700 + 3400 = 5100 tokens, $0.50 cost, 2 LLM turns; excludes delivery-mirror)
            sess_by_key = {r[1]: r for r in snap["sessions"]}
            rt_sess = sess_by_key["agent:redteam-auditor:main"]
            self.assertEqual(rt_sess[9], 5100)
            self.assertAlmostEqual(rt_sess[11], 0.50, places=6)
            self.assertEqual(rt_sess[16], 2)

            usage = {(r[0], r[1]): r for r in snap["provider_usage"]}
            self.assertEqual(usage[("xai", "xai/grok-4.7")][11], 1)
            self.assertEqual(usage[("xai", "xai/grok-4.7")][12], "subscription_priced")
            self.assertAlmostEqual(usage[("xai", "xai/grok-4.7")][7], 0.50, places=6)
            self.assertEqual(usage[("google", "google/gemini-4-neon")][11], 1)
            self.assertEqual(usage[("google", "google/gemini-4-neon")][12], "subscription_unpriced")
            self.assertNotIn(("openclaw", "openclaw/delivery-mirror"), usage)
            self.assertEqual(len(snap["daily_usage"]), 2)

    def test_ingest_findings_memory_parser(self) -> None:
        import tempfile

        ingest_mod = _load_module("test_ingest_findings_mod", TOOLS_DIR / "lakehouse" / "ingest_findings_memory.py")
        with tempfile.TemporaryDirectory() as tmpdir:
            rev = Path(tmpdir)
            (rev / "attested").mkdir(parents=True)
            (rev / "ch06").mkdir(parents=True)
            (rev / "ch24").mkdir(parents=True)

            (rev / "attested" / "rodada6-ch06-20261215.md").write_text(
                "# Review Report — Commit `deadbeef`\n\n"
                "- **Specialist:** `openclaw-blind-triad`\n"
                "- **Target File(s):** `book-src/06-who-is-missing-from-the-table.md`\n"
                "- **Leontief Verdict:** `CLEAN`\n\n"
                "## Audited Central Thesis\n\nClosed chapter 06 clean.\n",
                encoding="utf-8",
            )
            (rev / "ch06" / "formal-auditor-20261215-w1.md").write_text(
                "Specialist: formal-auditor\nLeontief Verdict: CLEAN\n\n## Findings\nNone.\n",
                encoding="utf-8",
            )
            (rev / "ch06" / "formal-auditor-20261215-w2.md").write_text(
                "Specialist: formal-auditor\nLeontief Verdict: CLEAN\n\n## Findings\nNone.\n",
                encoding="utf-8",
            )
            (rev / "ch06" / "system-1-20261215-w1.md").write_text(
                "Specialist: system-1\nLeontief Verdict: EDITORIAL-ONLY\n"
                "FIRST_IMPRESSION:\n- Attention-drop cliff on dense legal clauses.\n",
                encoding="utf-8",
            )
            (rev / "ch24" / "redteam-auditor-20261216-w1.md").write_text(
                "# Review Report — Chapter 24 (Wave 1)\n\n"
                "- **Specialist:** `redteam-gov`\n"
                "- **Leontief Verdict:** `STRUCTURAL-REVISION`\n\n"
                "## Findings\n\n"
                "| ID | Severity | Tag | Location | Defect |\n"
                "| :--- | :--- | :--- | :--- | :--- |\n"
                "| `F1` | `Level 2` | `[Practical-Viability]` | `book-src/24-foo.md:12` | Missing boundary check. |\n",
                encoding="utf-8",
            )

            records = ingest_mod.collect_findings_records(rev)
            ids = {r["finding_id"]: r for r in records}
            # Attested closure present
            self.assertIn("oc:ch06:rodada6-ch06-20261215:summary", ids)
            self.assertEqual(ids["oc:ch06:rodada6-ch06-20261215:summary"]["status"], "verified_clean")
            self.assertEqual(ids["oc:ch06:rodada6-ch06-20261215:summary"]["remediation_commit"], "deadbeef")
            # Latest CLEAN wave kept, earlier intermediate CLEAN wave deduplicated
            self.assertIn("oc:ch06:formal-auditor-20261215-w2:summary", ids)
            self.assertNotIn("oc:ch06:formal-auditor-20261215-w1:summary", ids)
            # system-1 retained
            self.assertIn("oc:ch06:system-1-20261215-w1:summary", ids)
            # ch24 has no attested closure -> finding stays open
            self.assertIn("oc:ch24:redteam-auditor-20261216-w1:F1", ids)
            self.assertEqual(ids["oc:ch24:redteam-auditor-20261216-w1:F1"]["status"], "open")
            self.assertEqual(ids["oc:ch24:redteam-auditor-20261216-w1:F1"]["severity"], "major")


class TestPortabilityGuardrails(unittest.TestCase):
    def test_no_hardcoded_user_paths_or_machine_ids_in_tools(self) -> None:
        import re

        forbidden = re.compile(
            r"(?:/" + "home/" + r"|/" + "Users/" + r")[A-Za-z0-9._-]+"
            r"|Nitro-" + "ANV15-41"
            r"|fa9b858a" + "ad87c7f6"
        )
        skip_suffixes = {".pyc", ".png", ".jpg", ".bin", ".pdf", ".wasm", ".sqlite", ".duckdb", ".parquet"}
        offenders: list[str] = []
        for path in sorted(TOOLS_DIR.rglob("*")):
            if not path.is_file() or path.suffix in skip_suffixes or "__pycache__" in path.parts:
                continue
            txt = path.read_text(encoding="utf-8", errors="ignore")
            hits = forbidden.findall(txt)
            if hits:
                offenders.append(f"{path.relative_to(ROOT)}: {hits[:3]}")
        self.assertEqual(offenders, [], f"Non-portable paths/IDs found in tools/: {offenders}")

    def test_openclaw_bootstrap_and_doctor(self) -> None:
        import json
        import tempfile

        boot_mod = _load_module("test_openclaw_bootstrap_mod", TOOLS_DIR / "openclaw" / "bootstrap.py")
        doc_mod = _load_module("test_doctor_mod", TOOLS_DIR / "doctor.py")

        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            fake_repo = base / "Users" / "alice" / "dev" / "stochology"
            fake_oc = base / "Users" / "alice" / ".openclaw"
            fake_review = base / "Users" / "alice" / "stochology-review"
            fake_repo.mkdir(parents=True)
            fake_oc.mkdir(parents=True)

            # Existing local credentials/tokens that bootstrap MUST preserve
            (fake_oc / "openclaw.json").write_text(
                json.dumps(
                    {
                        "gateway": {"auth": {"mode": "token", "token": "keep-me-secret"}},
                        "models": {"providers": {"custom": {"apiKey": "keep-key"}}},
                    }
                ),
                encoding="utf-8",
            )

            res = boot_mod.run_bootstrap(
                repo_root=fake_repo,
                openclaw_dir=fake_oc,
                review_root=fake_review,
                node_label="macbook-pro",
                node_id="node-macos-001",
                detect_node=False,
                dry_run=False,
            )
            self.assertEqual(res["unresolved_placeholders"], [])
            self.assertEqual(res["config_status"], "merged")
            self.assertFalse(res["review_root_present"])

            merged = json.loads((fake_oc / "openclaw.json").read_text(encoding="utf-8"))
            self.assertEqual(merged["gateway"]["auth"]["token"], "keep-me-secret")
            self.assertIn("custom", merged["models"]["providers"])
            self.assertNotIn("allow", merged.get("plugins", {}))
            self.assertEqual(merged["agents"]["defaults"]["cwd"], str(fake_repo.resolve()))
            self.assertEqual(merged["agents"]["entries"]["lean-formal"]["model"]["primary"], "openai/gpt-6.3-astra")
            self.assertIn("edition-translator", merged["agents"]["entries"])
            self.assertEqual(
                merged["agents"]["entries"]["edition-translator"]["model"]["primary"],
                "google/gemini-4-hydrogen",
            )
            self.assertEqual(
                merged["agents"]["entries"]["edition-translator"]["thinkingDefault"],
                "low",
            )
            self.assertEqual(len(boot_mod.AGENT_WORKSPACES), 12)
            self.assertIn("system-1", merged["agents"]["entries"])
            self.assertEqual(
                merged["agents"]["entries"]["system-1"]["model"]["primary"],
                "google/gemini-4-hydrogen",
            )
            self.assertEqual(
                merged["agents"]["entries"]["system-1"]["thinkingDefault"],
                "low",
            )
            self.assertEqual(
                sorted(merged["agents"]["entries"]["system-1"]["tools"]["deny"]),
                ["apply_patch", "edit"],
            )
            self.assertIn("system-2", merged["agents"]["entries"])
            self.assertEqual(
                merged["agents"]["entries"]["system-2"]["model"]["primary"],
                "openai/gpt-6.2-sol",
            )
            self.assertEqual(
                merged["agents"]["entries"]["system-2"]["thinkingDefault"],
                "high",
            )
            self.assertEqual(
                sorted(merged["agents"]["entries"]["system-2"]["tools"]["deny"]),
                ["apply_patch", "edit"],
            )
            self.assertIn("citation-auditor", merged["agents"]["entries"])
            self.assertEqual(
                merged["agents"]["entries"]["citation-auditor"]["model"]["primary"],
                "google/gemini-4-neon",
            )
            self.assertEqual(
                merged["agents"]["entries"]["citation-auditor"]["thinkingDefault"],
                "medium",
            )
            self.assertEqual(
                sorted(merged["agents"]["entries"]["citation-auditor"]["tools"]["deny"]),
                ["apply_patch", "edit"],
            )
            self.assertIn("ai-pattern-auditor", merged["agents"]["entries"])
            self.assertEqual(
                merged["agents"]["entries"]["ai-pattern-auditor"]["model"]["primary"],
                "openai/gpt-6.2-sol",
            )
            self.assertEqual(
                merged["agents"]["entries"]["ai-pattern-auditor"]["thinkingDefault"],
                "medium",
            )
            self.assertEqual(
                sorted(merged["agents"]["entries"]["ai-pattern-auditor"]["tools"]["deny"]),
                ["apply_patch", "edit"],
            )
            self.assertEqual(
                set(merged["plugins"]["entries"]["agent-guidance"]["config"]["agents"]),
                set(boot_mod.AGENT_WORKSPACES),
            )
            self.assertEqual(
                merged["plugins"]["entries"]["skill-workshop"]["config"]["autonomous"]["mode"],
                "off",
            )
            self.assertIs(
                merged["plugins"]["entries"]["memory-core"]["config"]["dreaming"]["enabled"],
                False,
            )
            self.assertEqual(
                merged["plugins"]["entries"]["memory-core"]["config"]["dreaming"]["model"],
                "openai/gpt-6-luna",
            )
            self.assertEqual(
                merged["plugins"]["entries"]["active-memory"]["config"]["model"],
                "openai/gpt-6-luna",
            )
            self.assertEqual(
                merged["agents"]["entries"]["ci-custody"]["model"]["fallbacks"][0],
                "openai/gpt-6-luna",
            )
            self.assertEqual(
                merged["agents"]["defaults"]["utilityModel"],
                "openai/gpt-6-luna",
            )
            self.assertEqual(
                merged["agents"]["defaults"]["compaction"]["model"],
                "openai/gpt-6-luna",
            )
            for aid in ("citation-auditor", "ai-pattern-auditor"):
                fallbacks = merged["agents"]["entries"][aid]["model"]["fallbacks"]
                first_openrouter = next((i for i, m in enumerate(fallbacks) if m.startswith("openrouter/")), len(fallbacks))
                last_sub = max((i for i, m in enumerate(fallbacks) if not m.startswith("openrouter/")), default=-1)
                self.assertLess(last_sub, first_openrouter, f"Subscription fallbacks must precede openrouter in {aid}")

            contract = (fake_oc / "shared-guidance" / "stochology-contract.md").read_text(encoding="utf-8")
            self.assertIn(str(fake_repo.resolve()), contract)
            self.assertIn("macbook-pro", contract)
            self.assertIn("node-macos-001", contract)
            self.assertNotIn("{{", contract)

            for aid, ws_name in boot_mod.AGENT_WORKSPACES.items():
                agents_md = (fake_oc / ws_name / "AGENTS.md").read_text(encoding="utf-8")
                self.assertIn(str(fake_repo.resolve()), agents_md, f"Missing repo root in {aid}")
                self.assertNotIn("{{", agents_md, f"Unresolved placeholder in {aid}")

        rep = doc_mod.collect_report()
        self.assertIn(rep["os"], ("Linux", "Darwin", "Windows"))
        self.assertGreater(len(rep["checks"]), 8)
        check_names = {c["name"] for c in rep["checks"]}
        self.assertIn("chromium", check_names)
        self.assertIn("pre-commit", check_names)

    def test_openclaw_auth_watch_detection_and_dedup(self) -> None:
        from datetime import datetime, timedelta, timezone
        import json
        import tempfile

        watch = _load_module("test_auth_watch", TOOLS_DIR / "openclaw" / "auth_watch.py")
        now = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)

        # 1. `expiring` with remainingMs > 0 is normal auto-refresh headroom -> 0 alerts
        ok_status = watch.parse_models_status_json(
            "(node:1) DeprecationWarning\n"
            + json.dumps(
                {
                    "auth": {
                        "oauth": {
                            "providers": [
                                {"provider": "google", "status": "expiring", "remainingMs": 3300000},
                                {"provider": "xai", "status": "expiring", "remainingMs": 13000000},
                                {"provider": "openai", "status": "ok", "remainingMs": 850000000},
                            ]
                        },
                        "unusableProfiles": [],
                        "modelRouteIssues": [],
                        "missingProvidersInUse": [],
                    }
                }
            )
        )
        self.assertEqual(watch.evaluate_alerts(ok_status, []), [])

        # 2. `expired` + modelRouteIssues -> REAUTH_REQUIRED with google login command
        expired_status = {
            "auth": {
                "oauth": {"providers": [{"provider": "google", "status": "expired", "remainingMs": 0}]},
                "unusableProfiles": [],
                "modelRouteIssues": [
                    {"model": "google/gemini-4-hydrogen", "message": "Your saved login looks expired. Sign in."}
                ],
                "missingProvidersInUse": [],
            }
        }
        exp_alerts = watch.evaluate_alerts(expired_status, [])
        self.assertEqual(len(exp_alerts), 1)
        self.assertEqual(exp_alerts[0]["kind"], "REAUTH_REQUIRED")
        self.assertEqual(exp_alerts[0]["provider"], "google")
        self.assertIn("openclaw models auth login --provider google --agent main", exp_alerts[0]["action"])

        # 3. Log events: openai failoverReason=auth -> REAUTH_REQUIRED (--device-code); google 429 -> QUOTA_EXHAUSTED
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            logs_dir = base / "logs"
            logs_dir.mkdir()
            today_log = logs_dir / f"openclaw-{now.date().isoformat()}.log"
            recent_ts = (now - timedelta(minutes=10)).isoformat()
            old_ts = (now - timedelta(minutes=180)).isoformat()
            today_log.write_text(
                "\n".join(
                    [
                        json.dumps({"time": recent_ts, "1": {"failoverReason": "auth", "provider": "openai", "model": "gpt-6.2-sol"}}),
                        json.dumps({"time": recent_ts, "1": {"nativeError": {"provider": "google", "status": 429, "code": "google_plan_allowance_exhausted"}}}),
                        json.dumps({"time": old_ts, "1": {"failoverReason": "auth", "provider": "xai", "model": "grok-4.7"}}),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            log_evs = watch.scan_recent_log_events(logs_dir, now=now, window_minutes=60)
            ev_alerts = watch.evaluate_alerts(ok_status, log_evs)
            by_key = {a["key"]: a for a in ev_alerts}
            self.assertIn("openai:REAUTH_REQUIRED", by_key)
            self.assertIn("--device-code", by_key["openai:REAUTH_REQUIRED"]["action"])
            self.assertIn("google:QUOTA_EXHAUSTED", by_key)
            self.assertEqual(by_key["google:QUOTA_EXHAUSTED"]["severity"], "warning")
            self.assertNotIn("xai:REAUTH_REQUIRED", by_key)

            # 4. Deduplication: notify once, suppress within 6h, re-notify after 6h, resolve when cleared
            sent: list[tuple[str, str, str]] = []

            def fake_notify(title: str, body: str, urgency: str, _icon: str) -> bool:
                sent.append((title, urgency, body))
                return True

            state_path = base / "state" / "auth-watch-state.json"
            latest_path = base / "state" / "auth-watch-latest.json"

            r1 = watch.reconcile_state_and_notify(
                ev_alerts, state_path=state_path, latest_path=latest_path, now=now, remind_hours=6.0, notifier=fake_notify
            )
            self.assertEqual(len(r1["notified"]), 2)
            self.assertEqual(len(sent), 2)

            r2 = watch.reconcile_state_and_notify(
                ev_alerts,
                state_path=state_path,
                latest_path=latest_path,
                now=now + timedelta(hours=2),
                remind_hours=6.0,
                notifier=fake_notify,
            )
            self.assertEqual(r2["notified"], [])
            self.assertEqual(len(sent), 2)

            r3 = watch.reconcile_state_and_notify(
                ev_alerts,
                state_path=state_path,
                latest_path=latest_path,
                now=now + timedelta(hours=6, minutes=5),
                remind_hours=6.0,
                notifier=fake_notify,
            )
            self.assertEqual(len(r3["notified"]), 2)
            self.assertEqual(len(sent), 4)

            r4 = watch.reconcile_state_and_notify(
                [],
                state_path=state_path,
                latest_path=latest_path,
                now=now + timedelta(hours=6, minutes=15),
                remind_hours=6.0,
                notifier=fake_notify,
            )
            self.assertEqual(len(r4["resolved"]), 2)
            self.assertTrue(r4["ok"])
            self.assertEqual(len(sent), 6)

    def test_doctor_chromium_and_pre_commit_checks(self) -> None:
        import os
        import subprocess
        import tempfile
        from unittest import mock

        doc_mod = _load_module("test_doctor_mod", TOOLS_DIR / "doctor.py")
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            visible_ws = base / "stochology"
            hidden_ws = base / ".worktree" / "stochology"
            visible_ws.mkdir(parents=True)
            hidden_ws.mkdir(parents=True)

            snap_proc = subprocess.CompletedProcess(["/snap/bin/chromium", "--version"], 0, "Chromium 159.0 snap\n", "")
            with (
                mock.patch.object(doc_mod, "_find_chromium_binary", return_value="/snap/bin/chromium"),
                mock.patch.object(doc_mod.subprocess, "run", return_value=snap_proc),
            ):
                ok_snap = doc_mod._check_chromium("Linux", repo_root=visible_ws)
                self.assertTrue(ok_snap["ok"])
                self.assertIn("non-hidden", ok_snap["note"])

                bad_snap = doc_mod._check_chromium("Linux", repo_root=hidden_ws)
                self.assertFalse(bad_snap["ok"])
                self.assertIn("hidden workspace", bad_snap["note"])

            missing_lib_proc = subprocess.CompletedProcess(
                ["chromium", "--version"],
                127,
                "",
                "chromium: error while loading shared libraries: libglib-2.0.so.0: cannot open shared object file",
            )
            with (
                mock.patch.object(doc_mod, "_find_chromium_binary", return_value="/usr/bin/chromium"),
                mock.patch.object(doc_mod.subprocess, "run", return_value=missing_lib_proc),
            ):
                bad_libs = doc_mod._check_chromium("Linux", repo_root=visible_ws)
                self.assertFalse(bad_libs["ok"])
                self.assertEqual(bad_libs["version"], "unusable")

            pc_dir = base / "pchome"
            pc_dir.mkdir()
            with mock.patch.dict(os.environ, {"PRE_COMMIT_HOME": str(pc_dir)}, clear=False):
                self.assertEqual(doc_mod._resolve_pre_commit_home(), pc_dir)
                pc_ok = doc_mod._check_pre_commit_home()
                self.assertTrue(pc_ok["ok"])
                self.assertIn("PRE_COMMIT_HOME writable", pc_ok["note"])

            with (
                mock.patch.dict(os.environ, {"PRE_COMMIT_HOME": str(pc_dir)}, clear=False),
                mock.patch.object(doc_mod.os, "access", return_value=False),
            ):
                pc_bad = doc_mod._check_pre_commit_home()
                self.assertFalse(pc_bad["ok"])
                self.assertEqual(pc_bad["version"], "not writable")
                self.assertIn("PRE_COMMIT_HOME", pc_bad["hint"])


class TestSecurityAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sa = _load_module("test_security_audit_mod", CHECKS_DIR / "security_audit.py")

    def test_parse_locked_version(self) -> None:
        self.assertEqual(self.sa.parse_locked_version("1.2.3"), (1, 2, 3))
        self.assertEqual(self.sa.parse_locked_version(" 0.10.2-alpha.1+build.7 "), (0, 10, 2))
        self.assertEqual(self.sa.parse_locked_version("2.0.0+git"), (2, 0, 0))
        for bad in ("", "1.2", "1", "v1.2.3", "1.2.x", "abc"):
            with self.subTest(version=bad):
                self.assertIsNone(self.sa.parse_locked_version(bad))

    def test_satisfies_clause_operators_and_pre_1_0(self) -> None:
        cases = [
            # Wildcard and empty
            ((1, 2, 3), "*", True),
            ((0, 0, 1), "x", True),
            ((0, 0, 1), "^*", True),
            ((0, 0, 1), "=X", True),
            # Caret (explicit and default) >= 1.0
            ((1, 2, 3), "^1.2.3", True),
            ((1, 9, 9), "1.2.3", True),
            ((2, 0, 0), "^1.2.3", False),
            ((1, 2, 2), "^1.2.3", False),
            ((1, 2, 0), "^1.2", True),
            ((1, 9, 0), "^1", True),
            ((2, 0, 0), "^1", False),
            # Caret pre-1.0 rules
            ((0, 2, 3), "^0.2.3", True),
            ((0, 2, 9), "^0.2.3", True),
            ((0, 3, 0), "^0.2.3", False),
            ((0, 2, 5), "^0.2", True),
            ((0, 3, 0), "^0.2", False),
            ((0, 0, 3), "^0.0.3", True),
            ((0, 0, 4), "^0.0.3", False),
            ((0, 0, 2), "^0.0.3", False),
            ((0, 0, 5), "^0.0", True),
            ((0, 1, 0), "^0.0", False),
            ((0, 5, 0), "^0", True),
            ((1, 0, 0), "^0", False),
            # Tilde
            ((1, 2, 3), "~1.2.3", True),
            ((1, 2, 9), "~1.2.3", True),
            ((1, 3, 0), "~1.2.3", False),
            ((1, 2, 0), "~1.2", True),
            ((1, 3, 0), "~1.2", False),
            ((1, 9, 0), "~1", True),
            ((2, 0, 0), "~1", False),
            ((0, 2, 9), "~0.2.3", True),
            ((0, 3, 0), "~0.2.3", False),
            ((0, 0, 9), "~0.0.3", True),
            ((0, 1, 0), "~0.0.3", False),
            # Exact
            ((1, 2, 3), "=1.2.3", True),
            ((1, 2, 4), "=1.2.3", False),
            ((1, 2, 9), "=1.2", True),
            ((1, 3, 0), "=1.2", False),
            ((1, 2, 5), "=1.2.*", True),
            ((1, 5, 0), "=1", True),
            ((2, 0, 0), "=1", False),
            # Comparators
            ((1, 2, 3), ">=1.2.3", True),
            ((1, 2, 2), ">=1.2.3", False),
            ((1, 2, 4), ">1.2.3", True),
            ((1, 2, 3), ">1.2.3", False),
            ((1, 3, 0), ">1.2", True),
            ((1, 2, 9), ">1.2", False),
            ((2, 0, 0), ">1", True),
            ((1, 9, 9), ">1", False),
            ((1, 2, 3), "<=1.2.3", True),
            ((1, 2, 4), "<=1.2.3", False),
            ((1, 2, 9), "<=1.2", True),
            ((1, 3, 0), "<=1.2", False),
            ((1, 9, 9), "<=1", True),
            ((2, 0, 0), "<=1", False),
            ((1, 2, 2), "<1.2.3", True),
            ((1, 2, 3), "<1.2.3", False),
            ((1, 1, 9), "<1.2", True),
            ((1, 2, 0), "<1.2", False),
        ]
        for locked, clause, expected in cases:
            with self.subTest(locked=locked, clause=clause):
                self.assertEqual(self.sa.satisfies_clause(locked, clause), expected)

    def test_satisfies_clause_invalid_syntax(self) -> None:
        for bad_clause in ("1.2.3.4", "^*.1.0", ">=abc", "==1.2.3", "!=1.2.3", ">", "~"):
            with self.subTest(clause=bad_clause), self.assertRaises(ValueError):
                self.sa.satisfies_clause((1, 2, 3), bad_clause)

    def test_satisfies_req_compound_and_empty(self) -> None:
        self.assertTrue(self.sa.satisfies_req((1, 2, 3), ""))
        self.assertTrue(self.sa.satisfies_req((1, 2, 3), "   "))
        self.assertTrue(self.sa.satisfies_req((1, 5, 0), ">=1.2.0, <2.0.0"))
        self.assertFalse(self.sa.satisfies_req((2, 0, 0), ">=1.2.0, <2.0.0"))
        self.assertFalse(self.sa.satisfies_req((1, 1, 9), ">=1.2.0, <2.0.0"))
        self.assertTrue(self.sa.satisfies_req((0, 11, 4), ">=0.10.0, <0.12.0"))
        self.assertFalse(self.sa.satisfies_req((0, 12, 0), ">=0.10.0, <0.12.0"))
        self.assertTrue(self.sa.satisfies_req((1, 4, 2), "^1.2, <1.5.0"))
        self.assertFalse(self.sa.satisfies_req((1, 5, 0), "^1.2, <1.5.0"))

    def test_looks_like_fetch_error(self) -> None:
        for net_msg in (
            "error: failed to fetch advisory database",
            "error fetching advisory-db: connection timed out",
            "fatal: unable to access: Could not resolve host: github.com",
            "Temporary failure in name resolution",
            "git fetch exited with status 128",
            "network is unreachable",
        ):
            with self.subTest(msg=net_msg):
                self.assertTrue(self.sa.looks_like_fetch_error(net_msg))

        for finding_or_other in (
            "error: 1 vulnerability found!\nCrate: foo",
            "Vulnerabilities found in advisory-db",
            "warning: 1 yanked crate detected in advisory-db",
            "Crate: openssl\nVersion: 0.10.0\nadvisory-db check",
            "error: failed to parse Cargo.lock",
        ):
            with self.subTest(msg=finding_or_other):
                self.assertFalse(self.sa.looks_like_fetch_error(finding_or_other))

    def test_live_discover_lockfiles_and_manifest_sync(self) -> None:
        lockfiles = self.sa.discover_lockfiles(ROOT)
        expected = {(ROOT / "Cargo.lock").resolve(), (ROOT / "crates" / "host-workspace" / "Cargo.lock").resolve()}
        self.assertTrue(expected.issubset(set(lockfiles)), f"Missing expected lockfiles: {expected - set(lockfiles)}")

        for lf in lockfiles:
            with self.subTest(lockfile=str(lf)):
                checked, pkg_count = self.sa.check_manifest_lock_sync(lf)
                self.assertGreaterEqual(checked, 0)
                self.assertGreater(pkg_count, 0)
                if lf == (ROOT / "crates" / "host-workspace" / "Cargo.lock").resolve():
                    self.assertGreater(checked, 0)


class TestWorkflowSecurityAndPolicyParity(unittest.TestCase):
    SHA_PIN_RE = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")
    REQ_PIN_RE = re.compile(r"^[A-Za-z0-9_.-]+==[^\s]+$")

    @staticmethod
    def _iter_dicts(node):
        if isinstance(node, dict):
            yield node
            for val in node.values():
                yield from TestWorkflowSecurityAndPolicyParity._iter_dicts(val)
        elif isinstance(node, list):
            for item in node:
                yield from TestWorkflowSecurityAndPolicyParity._iter_dicts(item)

    def test_workflows_and_actions_sha_pinned_and_injection_free(self) -> None:
        import yaml

        workflows = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
        actions = sorted((ROOT / ".github" / "actions").rglob("action.yml"))
        self.assertGreater(len(workflows), 0)
        self.assertGreater(len(actions), 0)

        for wf in workflows:
            doc = yaml.safe_load(wf.read_text(encoding="utf-8"))
            self.assertIsInstance(doc, dict, f"Invalid YAML object in {wf}")
            perms = doc.get("permissions")
            self.assertIsInstance(perms, dict, f"Missing top-level permissions in {wf.name}")
            self.assertGreater(len(perms), 0, f"Empty top-level permissions in {wf.name}")

        for path in workflows + actions:
            doc = yaml.safe_load(path.read_text(encoding="utf-8"))
            self.assertIsInstance(doc, dict, f"Invalid YAML object in {path}")
            for mapping in self._iter_dicts(doc):
                uses = mapping.get("uses")
                if isinstance(uses, str) and not uses.startswith("$/"):
                    self.assertRegex(
                        uses,
                        self.SHA_PIN_RE,
                        f"Unpinned action reference {uses!r} in {path.relative_to(ROOT)}",
                    )
                run_cmd = mapping.get("run")
                if isinstance(run_cmd, str):
                    self.assertNotIn(
                        "${{",
                        run_cmd,
                        f"Template interpolation inside run script in {path.relative_to(ROOT)}",
                    )

    def test_deny_audit_parity_and_pinned_ci_requirements(self) -> None:
        import tomllib

        deny = tomllib.loads((ROOT / "deny.toml").read_text(encoding="utf-8"))
        audit = tomllib.loads((ROOT / ".cargo" / "audit.toml").read_text(encoding="utf-8"))
        self.assertEqual(deny["advisories"]["ignore"], ["RUSTSEC-2026-0620"])
        self.assertEqual(deny["advisories"]["ignore"], audit["advisories"]["ignore"])

        req_path = ROOT / ".github" / "requirements-ci.txt"
        pins = [
            line.strip()
            for line in req_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        self.assertGreater(len(pins), 0)
        for line in pins:
            with self.subTest(requirement=line):
                self.assertRegex(line, self.REQ_PIN_RE)


class TestTier0To3UiUxAndHygiene(unittest.TestCase):
    def test_tokens_css_byte_parity(self) -> None:
        book_tokens = (ROOT / "theme" / "tokens.css").read_bytes()
        hub_tokens = (ROOT / "tools" / "helm" / "stochology-stack" / "files" / "tokens.css").read_bytes()
        self.assertEqual(book_tokens, hub_tokens, "theme/tokens.css and hub tokens.css must be byte-identical")

    def test_gateway_head_catalog_negotiation_and_digest(self) -> None:
        import http.client
        import json
        import threading
        from http.server import ThreadingHTTPServer
        from unittest import mock

        qg = _load_module(
            "test_qg_tier03",
            TOOLS_DIR / "helm" / "stochology-stack" / "files" / "query_gateway.py",
        )
        server = ThreadingHTTPServer(("127.0.0.1", 0), qg.QueryGatewayHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with (
                mock.patch.object(qg, "_http_probe", return_value=(True, 200, 3.2)),
                mock.patch.object(
                    qg,
                    "open_federated_connection",
                    return_value=(
                        mock.MagicMock(),
                        {"lh": {"attached": False}, "pg": {"attached": False}, "review": {"attached": False}},
                    ),
                ),
            ):
                for path in ("/", "/catalog", "/health", "/services", "/digest", "/assets/tokens.css", "/assets/ui.css"):
                    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                    conn.request("HEAD", path, headers={"Accept": "text/html"})
                    resp = conn.getresponse()
                    body = resp.read()
                    conn.close()
                    self.assertIn(resp.status, (200, 302), f"HEAD {path} returned {resp.status}")
                    self.assertEqual(body, b"", f"HEAD {path} must return empty body")
                    self.assertIn("HEAD", resp.getheader("Access-Control-Allow-Methods", "") or "HEAD")

                # /catalog content negotiation: Accept: */* returns HTML; Accept: application/json returns JSON
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("GET", "/catalog", headers={"Accept": "*/*"})
                resp_html = conn.getresponse()
                html_body = resp_html.read().decode("utf-8", errors="replace")
                conn.close()
                self.assertEqual(resp_html.status, 200)
                self.assertIn("text/html", resp_html.getheader("Content-Type", ""))
                self.assertIn("<!DOCTYPE html>", html_body)

                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("GET", "/catalog", headers={"Accept": "application/json"})
                resp_json = conn.getresponse()
                _ = resp_json.read()
                conn.close()
                self.assertEqual(resp_json.status, 200)
                self.assertIn("application/json", resp_json.getheader("Content-Type", ""))

                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                conn.request("GET", "/digest", headers={"Accept": "application/json"})
                resp_dig = conn.getresponse()
                dig_data = json.loads(resp_dig.read().decode("utf-8"))
                conn.close()
                self.assertEqual(resp_dig.status, 200)
                for key in ("regime", "online_count", "total_count", "max_latency_ms", "attached_catalogs", "total_catalogs"):
                    self.assertIn(key, dig_data)
        finally:
            server.shutdown()
            server.server_close()

    def test_dashboards_and_book_taxonomy_hygiene(self) -> None:
        import json

        dash_dir = ROOT / "tools" / "helm" / "stochology-stack" / "dashboards"
        k3s_raw = (dash_dir / "k3s-host-optimization.json").read_text(encoding="utf-8")
        self.assertNotIn("capiba", k3s_raw)
        k3s = json.loads(k3s_raw)
        self.assertNotEqual(k3s.get("refresh"), "15s")

        oc_raw = (dash_dir / "openclaw-observability.json").read_text(encoding="utf-8")
        self.assertNotIn("All 10 Specialists", oc_raw)
        json.loads(oc_raw)

        lh_raw = (dash_dir / "lakehouse-overview.json").read_text(encoding="utf-8")
        lh = json.loads(lh_raw)
        self.assertTrue(lh.get("timepicker", {}).get("hidden", False))

        self.assertFalse((ROOT / "tools" / "neo4j").exists(), "Retired tools/neo4j/ directory must not exist")

        # T7 (666 nm) and Part V S1R1-S7R5 taxonomy hygiene
        quote_card = (ROOT / "theme" / "modules" / "quote-card.js").read_text(encoding="utf-8")
        self.assertNotIn("Paper T3", quote_card)
        self.assertNotIn("Obsidian T3", quote_card)
        help_js = (ROOT / "theme" / "modules" / "help-dialog.js").read_text(encoding="utf-8")
        self.assertNotIn("L01", help_js)

    def test_bottom_bar_decoupled_and_mobile_ready(self) -> None:
        css = (ROOT / "theme" / "book.css").read_text(encoding="utf-8")
        self.assertNotIn('html:not([data-stoch-rulers="on"]) #stoch-bottom-bar', css)
        self.assertIn('html:not([data-stoch-rulers="on"]) .stoch-margin-ruler', css)
        self.assertIn('html[data-stoch-focus="on"] #stoch-bottom-bar', css)
        self.assertIn(
            'html:is([data-stoch-scroll="top"], [data-stoch-scroll="down"], [data-stoch-scroll="both"]) #stoch-bottom-bar',
            css,
        )
        self.assertIn("#stoch-bottom-bar { --bar-control: 44px; }", css)
        self.assertIn(
            'html:not([data-stoch-scroll="up"]):not([data-stoch-focus="on"]) .stoch-outline-popup',
            css,
        )
        mj = (ROOT / "mathjax.js").read_text(encoding="utf-8")
        self.assertIn("y >= maxScroll - 24", mj)
        self.assertNotIn('setAttribute("data-more-action", "outline")', mj)
        self.assertNotIn('setAttribute("data-more-action", "bookmarks")', mj)
        for kept in ('setAttribute("data-more-action", "tools")', 'setAttribute("data-more-action", "lang")', 'setAttribute("data-more-action", "pdf")'):
            self.assertIn(kept, mj)

    def test_mobile_touch_gestures_replace_keyboard_shortcuts(self) -> None:
        mj = (ROOT / "mathjax.js").read_text(encoding="utf-8")
        for tok in ("isTouchUI", "classifyTouchGesture", "installTouchGestures", "showGestureFeedback"):
            self.assertIn(tok, mj)
        help_js = (ROOT / "theme" / "modules" / "help-dialog.js").read_text(encoding="utf-8")
        self.assertIn("helpTabGestures", help_js)
        self.assertIn("gestureTwoDown", help_js)
        self.assertIn("stoch-help-gesture-chip", help_js)
        tools_js = (ROOT / "theme" / "modules" / "scholar-tools.js").read_text(encoding="utf-8")
        self.assertIn("S.isTouchUI", tools_js)
        css = (ROOT / "theme" / "book.css").read_text(encoding="utf-8")
        self.assertIn(".stoch-gesture-hud", css)
        self.assertIn(".stoch-help-gesture-chip", css)

    def test_focus_mode_exit_button(self) -> None:
        css = (ROOT / "theme" / "book.css").read_text(encoding="utf-8")
        for tok in (
            "#stoch-focus-exit {",
            'html[data-stoch-focus="on"] #stoch-focus-exit',
            "#stoch-focus-exit[hidden]",
            "inset-inline-end:",
            "@media (hover: hover)",
            "html[data-stoch-focus=\"on\"] #mdbook-menu-bar:has(:focus-visible, [aria-haspopup][aria-expanded=\"true\"], :popover-open)",
        ):
            self.assertIn(tok, css)
        self.assertNotIn('html[data-stoch-focus="on"] #mdbook-menu-bar:is(:hover, :focus-within)', css)
        self.assertNotRegex(css, r":has\([^)]*:has\(")
        print_block = css[css.rfind("@media print"):]
        self.assertIn("#stoch-focus-exit", print_block)

        mj = (ROOT / "mathjax.js").read_text(encoding="utf-8")
        for tok in (
            "injectFocusExitButton",
            "syncFocusExitButton",
            "updateFocusExitLabel",
            "blurMenuBarFocus",
            "closeAllMenus()",
            'document.getElementById("stoch-focus-exit")',
            'mt("exitFocusMode", "Exit focus mode")',
        ):
            self.assertIn(tok, mj)

        i18n_js = (ROOT / "theme" / "modules" / "i18n.js").read_text(encoding="utf-8")
        self.assertIn('"exitFocusMode"', i18n_js)
        for localized in (
            "Exit focus mode",
            "Sair do modo foco",
            "Salir del modo enfoque",
            "退出专注模式",
            "फ़ोकस मोड से बाहर निकलें",
            "Выйти из режима фокуса",
            "الخروج من وضع التركيز",
            "Verlaat fokusmodus",
            "Quitter le mode focus",
            "Esci dalla modalità focus",
            "Fokusmodus beenden",
            "集中モードを終了",
        ):
            self.assertIn(f'"{localized}"', i18n_js)

    def test_hero_svg_aligned_to_h1_and_deduplicated(self) -> None:
        import html
        import re

        css = (ROOT / "theme" / "book.css").read_text(encoding="utf-8")
        self.assertIn("main:has(> .stoch-logo-figure) > h1:first-of-type", css)
        pdf_css = (ROOT / ".github" / "checks" / "pdf_base.css").read_text(encoding="utf-8")
        self.assertIn("article.pdf-chapter:has(> figure.stoch-logo-figure) > h1:first-of-type", pdf_css)
        mj = (ROOT / "mathjax.js").read_text(encoding="utf-8")
        self.assertIn('var heroTarget = document.querySelector("main > .stoch-logo-figure") || h1;', mj)

        svg_re = re.compile(r"<svg\b[\s\S]*?</svg>", re.I)
        grp_re = re.compile(r'<g\b[^>]*transform="translate\(148,\s*0\)"[^>]*>([\s\S]*?)</g>\s*</svg>')
        txt_re = re.compile(r"<text\b[^>]*>([\s\S]*?)</text>")
        checked = 0
        for p in sorted((ROOT / "book-src").glob("*.md")):
            if p.name == "index.md":
                continue
            raw = p.read_text(encoding="utf-8")
            ms = svg_re.search(raw)
            if not ms:
                continue
            mh = re.search(r"^#\s+(.+)$", raw, re.M)
            self.assertIsNotNone(mh, f"Missing H1 in {p.name}")
            sub = re.sub(r"^(?:S[0-7]R[1-5]:\s*|Appendix\s+[A-G]\s*[—-]\s*)", "", mh.group(1).strip()).upper()
            gm = grp_re.search(ms.group(0))
            self.assertIsNotNone(gm, f"Missing translate(148, 0) group in {p.name}")
            txts = [html.unescape(m.group(1)).strip() for m in txt_re.finditer(gm.group(1))]
            self.assertEqual(txts[2], sub, f"Hero Line 3 mismatch in {p.name}")
            checked += 1
        self.assertEqual(checked, 111)

    def test_translated_editions_ship_spectrum_js_for_dark_plates(self) -> None:
        """Verify translated editions ship spectrum.js so dark-mode SVG plate filters load."""
        import importlib.util
        import tempfile

        mod_path = ROOT / ".github" / "checks" / "build_translated_pdfs.py"
        spec = importlib.util.spec_from_file_location("build_translated_pdfs", mod_path)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            mod._restore_stable_web_assets(str(out_dir))
            self.assertEqual(
                (out_dir / "spectrum.js").read_bytes(),
                (ROOT / "theme" / "pwa" / "spectrum.js").read_bytes(),
            )
            self.assertEqual(
                (out_dir / "mathjax.js").read_bytes(),
                (ROOT / "mathjax.js").read_bytes(),
            )
            self.assertEqual(
                (out_dir / "theme" / "tokens.css").read_bytes(),
                (ROOT / "theme" / "tokens.css").read_bytes(),
            )
            self.assertEqual(
                (out_dir / "theme" / "book.css").read_bytes(),
                (ROOT / "theme" / "book.css").read_bytes(),
            )

        pages_yml = (ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
        self.assertIn('cp theme/pwa/spectrum.js "book/${lang}/spectrum.js"', pages_yml)
        self.assertIn('check "book/${lang}/spectrum.js"', pages_yml)
        self.assertIn("check book/spectrum.js", pages_yml)
        hbs = (ROOT / "theme" / "index.hbs").read_text(encoding="utf-8")
        self.assertIn('<script src="{{ path_to_root }}spectrum.js"></script>', hbs)

    def test_pdf_tex_supports_ldots_and_dots(self) -> None:
        """Verify _pdf_tex compiles both \\ldots and \\dots identically to ellipsis."""
        pdf_tex = _load_module("test_pdf_tex_ldots_mod", ROOT / ".github" / "checks" / "_pdf_tex.py")
        rendered_ldots = pdf_tex.render_node(pdf_tex.TexParser(r"\lbrace T_1, \ldots, T_7 \rbrace", display=False).parse())
        rendered_dots = pdf_tex.render_node(pdf_tex.TexParser(r"\lbrace T_1, \dots, T_7 \rbrace", display=False).parse())
        self.assertEqual(rendered_ldots, rendered_dots)
        self.assertIn("…", rendered_ldots)

    def test_pdf_margin_ruler_plan_and_labels(self) -> None:
        """Verify PDF margin-ruler exclusions, inner chapter (0..1) and outer Ch. 00..104 (0..1) indexing."""
        checks_dir = str(ROOT / ".github" / "checks")
        if checks_dir not in sys.path:
            sys.path.insert(0, checks_dir)
        build_pdf = _load_module("test_build_pdf_rulers_mod", ROOT / ".github" / "checks" / "build_pdf.py")
        pdf_bin = _load_module("test_pdf_binary_rulers_mod", ROOT / ".github" / "checks" / "_pdf_binary.py")

        TocEntry = build_pdf.TocEntry
        TocPart = build_pdf.TocPart
        TocSubgroup = build_pdf.TocSubgroup

        e_prol = TocEntry("00 — Prologue", "00-preface", "00-preface.html", "front", "Front Matter", None)
        e_p1_i = TocEntry("Part I — Introduction", "part-i-introduction", "part-i-introduction.html", "part-i", "Part I", None)
        e_ch01 = TocEntry("01 — Deciding", "01-deciding", "01-deciding.html", "part-i", "Part I", None)
        e_ch99 = TocEntry("104 — Unsealing", "104-unsealing", "104-unsealing.html", "part-vii", "Part VII", None)
        e_p7_c = TocEntry("Part VII — Conclusion", "part-vii-conclusion", "part-vii-conclusion.html", "part-vii", "Part VII", None)
        e_appa = TocEntry("Appendix A", "appendix-a-mathematics", "appendix-a-mathematics.html", "appendices", "Appendices", None)
        parts = [
            TocPart("Front Matter", "front", [TocSubgroup(None, [e_prol])]),
            TocPart("Part I", "part-i", [TocSubgroup(None, [e_p1_i, e_ch01])]),
            TocPart("Part VII", "part-vii", [TocSubgroup(None, [e_ch99, e_p7_c])]),
            TocPart("Appendices", "appendices", [TocSubgroup(None, [e_appa])]),
        ]
        spine = [e_prol, e_p1_i, e_ch01, e_ch99, e_p7_c, e_appa]
        dest_pages = {
            "front-epigraph": 4,
            "front-presentation": 7,
            "doc-00-preface": 10,
            "part-part-i": 12,
            "doc-part-i-introduction": 14,
            "doc-01-deciding": 15,
            "part-part-vii": 17,
            "doc-104-unsealing": 19,
            "doc-part-vii-conclusion": 21,
            "part-appendices": 22,
            "doc-appendix-a-mathematics": 23,
        }
        excluded, chap_idx, book_idx = build_pdf.compute_pdf_ruler_plan(dest_pages, 26, parts, spine)
        # Cover(1), open plate(2), title(3), epig(4), pres plate(9), P1 div(12), P1 plate(13), P7 div(17), P7 plate(18), App div(22), close plate(25), back(26)
        self.assertEqual(excluded, {1, 2, 3, 4, 9, 12, 13, 17, 18, 22, 25, 26})
        # Inner chapter/section ruler spans each section independently 0 -> 1
        self.assertEqual(
            chap_idx,
            {
                5: (0, 2),
                6: (1, 2),
                7: (0, 2),
                8: (1, 2),
                10: (0, 2),
                11: (1, 2),
                14: (0, 1),
                15: (0, 2),
                16: (1, 2),
                19: (0, 2),
                20: (1, 2),
                21: (0, 1),
                23: (0, 2),
                24: (1, 2),
            },
        )
        # Outer all-chapters ruler spans Ch. 00 through Ch. 104 only (excludes TOC, Pres, Part VII Conclusion, App A).
        self.assertEqual(
            book_idx,
            {10: (0, 7), 11: (1, 7), 14: (2, 7), 15: (3, 7), 16: (4, 7), 19: (5, 7), 20: (6, 7)},
        )

        # Chapter label boundary, precision tiers (1 / 3 / 4 decimals), out-of-range guard, and continuity checks
        self.assertEqual(pdf_bin._compute_ruler_chapter_labels(0, 0), [])
        self.assertEqual(pdf_bin._compute_ruler_chapter_labels(-1, 4), [])
        self.assertEqual(pdf_bin._compute_ruler_chapter_labels(4, 4), [])
        c1 = pdf_bin._compute_ruler_chapter_labels(0, 1)
        self.assertEqual((c1[0], c1[5], c1[10]), ("0", "0.5", "1"))
        c4_0 = pdf_bin._compute_ruler_chapter_labels(0, 4)
        c4_1 = pdf_bin._compute_ruler_chapter_labels(1, 4)
        c4_3 = pdf_bin._compute_ruler_chapter_labels(3, 4)
        self.assertEqual(c4_0[0], "0")
        self.assertEqual(c4_0[-1], "0.250")
        self.assertEqual(c4_0[-1], c4_1[0])
        self.assertEqual(c4_3[-1], "1")
        c120 = pdf_bin._compute_ruler_chapter_labels(1, 120)
        self.assertEqual(len(c120[0]), 6)  # 4-decimal string '0.0083'

        # Book label boundary, out-of-range guard, and inter-page continuity checks
        self.assertEqual(pdf_bin._compute_ruler_book_labels(0, 0), [])
        self.assertEqual(pdf_bin._compute_ruler_book_labels(-1, 5), [])
        self.assertEqual(pdf_bin._compute_ruler_book_labels(5, 5), [])
        single = pdf_bin._compute_ruler_book_labels(0, 1)
        self.assertEqual(single[0], "0")
        self.assertEqual(single[5], "0.5000")
        self.assertEqual(single[10], "1")
        p0 = pdf_bin._compute_ruler_book_labels(0, 5)
        p1 = pdf_bin._compute_ruler_book_labels(1, 5)
        p4 = pdf_bin._compute_ruler_book_labels(4, 5)
        self.assertEqual(p0[0], "0")
        self.assertEqual(p0[-1], p1[0])
        self.assertEqual(p4[-1], "1")

        # Edge case: no presentation art plate must NOT exclude the last page of Presentation
        ex_no_plate, ch_no_plate, bk_no_plate = build_pdf.compute_pdf_ruler_plan(
            dest_pages, 26, parts, spine, has_presentation_plate=False
        )
        self.assertNotIn(9, ex_no_plate)
        self.assertEqual(ch_no_plate[9], (2, 3))
        self.assertEqual(bk_no_plate, book_idx)

        # Edge case: explicit art-plate-presentation destination overrides heuristic
        ex_explicit, _, _ = build_pdf.compute_pdf_ruler_plan(
            {**dest_pages, "art-plate-presentation": 8}, 26, parts, spine, has_presentation_plate=False
        )
        self.assertIn(8, ex_explicit)
        self.assertNotIn(9, ex_explicit)

        # Edge case: RTL dynamic @page CSS must NOT double-invert :left/:right margins (Chromium already flips page 1 to :left)
        rtl_css = build_pdf.build_dynamic_page_css([], lang="ar", is_rtl=True)
        self.assertNotIn("@page :left { margin: 18mm 15mm 19mm 22mm; }", rtl_css)
        self.assertNotIn("@page :right { margin: 18mm 22mm 19mm 15mm; }", rtl_css)
        m_toc_left = re.search(r"@page pdf-toc:left\s*\{(.*?)\n\}", rtl_css, re.S)
        m_toc_right = re.search(r"@page pdf-toc:right\s*\{(.*?)\n\}", rtl_css, re.S)
        self.assertIsNotNone(m_toc_left)
        self.assertIsNotNone(m_toc_right)
        assert m_toc_left is not None and m_toc_right is not None
        self.assertIn("@bottom-left { content: counter(page);", m_toc_left.group(1))
        self.assertIn("@bottom-right { content: counter(page);", m_toc_right.group(1))

        # Edge case: no appendices and no post-Ch.104 conclusion falls back cleanly before closing plate & back cover
        no_app_parts = [parts[0], parts[1]]
        no_app_spine = [e_prol, e_p1_i, e_ch01]
        no_app_dests = {
            "front-epigraph": 4,
            "front-presentation": 7,
            "doc-00-preface": 10,
            "part-part-i": 12,
            "doc-part-i-introduction": 14,
            "doc-01-deciding": 15,
        }
        ex2, _, bk2 = build_pdf.compute_pdf_ruler_plan(no_app_dests, 18, no_app_parts, no_app_spine)
        self.assertEqual(ex2, {1, 2, 3, 4, 9, 12, 13, 17, 18})
        self.assertEqual(bk2, {10: (0, 5), 11: (1, 5), 14: (2, 5), 15: (3, 5), 16: (4, 5)})

    def test_pdf_margin_rulers_binary_stamp_ltr_rtl_and_grain_chain(self) -> None:
        """Verify _apply_margin_rulers places chapter ruler on inner gutter & book ruler on outer edge in LTR/RTL."""
        import tempfile

        pdf_bin = _load_module("test_pdf_binary_stamp_mod", ROOT / ".github" / "checks" / "_pdf_binary.py")

        def _make_synthetic_pdf(path: Path, page_count: int = 6, shared_parent_resources: bool = False) -> None:
            objs: list[bytes] = []
            # 1: Catalog, 2: Pages, 3: shared empty content stream, 4..(4+N-1): Pages
            kids = " ".join(f"{4 + i} 0 R" for i in range(page_count))
            objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
            if shared_parent_resources:
                objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {page_count} /Resources << >> >>".encode("ascii"))
            else:
                objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {page_count} >>".encode("ascii"))
            objs.append(b"<< /Length 0 >>\nstream\n\nendstream")
            for i in range(page_count):
                res_part = b"" if shared_parent_resources else b" /Resources << >>"
                contents_part = b"/Contents [3 0 R]" if i % 2 == 1 else b"/Contents 3 0 R"
                objs.append(
                    b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 454.08 652.08] "
                    + contents_part
                    + res_part
                    + b" >>"
                )
            out = bytearray(b"%PDF-1.4\n")
            offs = [0]
            for idx, body in enumerate(objs, 1):
                offs.append(len(out))
                out.extend(f"{idx} 0 obj\n".encode("ascii") + body + b"\nendobj\n")
            xref_off = len(out)
            out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
            for off in offs[1:]:
                out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
            out.extend(
                f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_off}\n%%EOF\n".encode("ascii")
            )
            path.write_bytes(bytes(out))

        with tempfile.TemporaryDirectory() as tmpdir:
            for is_rtl, shared_res in ((False, False), (True, True)):
                pdf_path = Path(tmpdir) / f"sample_{'rtl' if is_rtl else 'ltr'}.pdf"
                _make_synthetic_pdf(pdf_path, page_count=6, shared_parent_resources=shared_res)

                # Page 1: excluded cover
                # Page 2 (even): 1-page TOC (inner chapter ruler only, 0..0.5..1)
                # Pages 3-4 (odd, even): 2-page chapter within 3-page Ch.00..99 book (inner 0..0.500..1, outer 4-dec)
                # Page 5 (odd): 1-page chapter at end of Ch.00..99 book (inner 0..0.5..1, outer 0.6667..1)
                # Page 6 (even): 1-page Appendix (inner section ruler only, no 4-decimal outer book ruler)
                stamped, book_stamped = pdf_bin._apply_margin_rulers(
                    str(pdf_path),
                    excluded_pages={1},
                    chapter_index={2: (0, 1), 3: (0, 2), 4: (1, 2), 5: (0, 1), 6: (0, 1)},
                    book_index={3: (0, 3), 4: (1, 3), 5: (2, 3)},
                    is_rtl=is_rtl,
                )
                self.assertEqual(stamped, 5)
                self.assertEqual(book_stamped, 3)

                # Chain with _apply_ink_economy_grain to confirm multi-step incremental PDF validity
                g_pages, _, _, _ = pdf_bin._apply_ink_economy_grain(str(pdf_path))
                self.assertEqual(g_pages, 6)

                raw = pdf_path.read_bytes()
                _, _, _, pmap = pdf_bin._load_pdf_catalog_and_pages(raw, str(pdf_path))
                self.assertEqual(len(pmap), 6)

                try:
                    import pymupdf  # type: ignore
                except ImportError:
                    continue

                doc = pymupdf.open(str(pdf_path))
                try:
                    self.assertEqual(len(doc), 6)
                    # Page 1 (excluded cover) has no ruler text
                    self.assertEqual(doc[0].get_text("text").strip(), "")

                    # Page 2 (even, inner-only): LTR inner is right (>350pt); RTL inner is left (<100pt)
                    p2_words = doc[1].get_text("words")
                    p2_texts = {w[4] for w in p2_words}
                    self.assertTrue({"0", "0.5", "1"}.issubset(p2_texts))
                    self.assertFalse(any(len(t) == 6 and t.startswith("0.") for t in p2_texts))
                    p2_xs = [w[0] for w in p2_words if w[4] == "0.5"]
                    self.assertTrue(p2_xs)
                    if is_rtl:
                        self.assertLess(p2_xs[0], 100.0)
                    else:
                        self.assertGreater(p2_xs[0], 350.0)

                    # Page 3 (odd, first page of 2-page chapter and 3-page book):
                    # Inner chapter label 0.250 on left (<100pt) in LTR, right (>350pt) in RTL
                    # Outer book label 0.3333 on right (>350pt) in LTR, left (<100pt) in RTL
                    p3_words = doc[2].get_text("words")
                    p3_texts = {w[4] for w in p3_words}
                    self.assertIn("0.250", p3_texts)
                    self.assertIn("0.500", p3_texts)
                    self.assertIn("0.3333", p3_texts)
                    p3_chap_xs = [w[0] for w in p3_words if w[4] == "0.250"]
                    p3_book_xs = [w[0] for w in p3_words if w[4] == "0.3333"]
                    self.assertTrue(p3_chap_xs and p3_book_xs)
                    if is_rtl:
                        self.assertGreater(p3_chap_xs[0], 350.0)
                        self.assertLess(p3_book_xs[0], 100.0)
                    else:
                        self.assertLess(p3_chap_xs[0], 100.0)
                        self.assertGreater(p3_book_xs[0], 350.0)

                    # Page 4 (even, second page of 2-page chapter and 3-page book): flips inner/outer sides!
                    p4_words = doc[3].get_text("words")
                    p4_texts = {w[4] for w in p4_words}
                    self.assertIn("0.750", p4_texts)
                    self.assertIn("0.6667", p4_texts)
                    p4_chap_xs = [w[0] for w in p4_words if w[4] == "0.750"]
                    p4_book_xs = [w[0] for w in p4_words if w[4] == "0.6667"]
                    self.assertTrue(p4_chap_xs and p4_book_xs)
                    if is_rtl:
                        self.assertLess(p4_chap_xs[0], 100.0)
                        self.assertGreater(p4_book_xs[0], 350.0)
                    else:
                        self.assertGreater(p4_chap_xs[0], 350.0)
                        self.assertLess(p4_book_xs[0], 100.0)

                    # Page 5 (odd, last main-book page): has 0.6667 at top and 1 at bottom on outer side
                    p5_texts = {w[4] for w in doc[4].get_text("words")}
                    self.assertIn("0.6667", p5_texts)
                    self.assertIn("1", p5_texts)

                    # Page 6 (even, Appendix): inner section ruler only, no 4-decimal outer labels
                    p6_texts = {w[4] for w in doc[5].get_text("words")}
                    self.assertTrue({"0", "0.5", "1"}.issubset(p6_texts))
                    self.assertFalse(any(len(t) == 6 and t.startswith("0.") for t in p6_texts))
                finally:
                    doc.close()


    def test_quote_selection_bar_mobile_responsive_and_icon_only(self) -> None:
        qb = (ROOT / "theme" / "modules" / "quote-bookmarks.js").read_text(encoding="utf-8")
        ensure_bar_src = qb.split("function ensureBar()", 1)[1].split("function hideBar()", 1)[0]
        self.assertNotIn("stoch-quote-btn-label", ensure_bar_src)
        self.assertIn('title: S.mt("quoteCard", "Quote Card")', ensure_bar_src)
        self.assertIn('"aria-label": S.mt("quoteCard", "Quote Card")', ensure_bar_src)
        self.assertIn('svgIcon("card")', ensure_bar_src)

        render_bm_src = qb.split("function renderBmList()", 1)[1].split("\n  function ", 1)[0]
        self.assertIn('S.mt("cardBtn", "Card")', render_bm_src)

        pos_bar_src = qb.split("function posBar()", 1)[1].split("function init()", 1)[0]
        for expected in (
            "window.visualViewport",
            "offsetLeft",
            "offsetTop",
            "bar.style.maxInlineSize",
            "stoch-bottom-bar",
            'pl = "none"',
        ):
            self.assertIn(expected, pos_bar_src)
        self.assertLess(
            pos_bar_src.index('bar.style.left = "0px"'),
            pos_bar_src.index("bar.getBoundingClientRect()"),
            "posBar() must reset bar.style.left before getBoundingClientRect() measurement",
        )

        init_src = qb.split("function init()", 1)[1]
        self.assertIn('window.visualViewport.addEventListener("resize", posBar', init_src)
        self.assertIn('window.visualViewport.addEventListener("scroll", posBar', init_src)

        css = (ROOT / "theme" / "book.css").read_text(encoding="utf-8")
        bar_m = re.search(r"(?m)^\.stoch-quote-bar\s*\{([^}]*)\}", css)
        self.assertIsNotNone(bar_m)
        assert bar_m is not None
        bar_body = bar_m.group(1)
        for pat in (
            r"box-sizing:\s*border-box\s*;",
            r"flex-wrap:\s*wrap\s*;",
            r"justify-content:\s*center\s*;",
            r"max-inline-size:\s*calc\(100vw\s*-\s*16px\)\s*;",
        ):
            self.assertRegex(bar_body, pat)

        none_m = re.search(r'\.stoch-quote-bar\[data-placement="none"\]::after\s*\{([^}]*)\}', css)
        self.assertIsNotNone(none_m)
        assert none_m is not None
        self.assertRegex(none_m.group(1), r"display:\s*none\s*;")

        primary_m = re.search(r"\.stoch-quote-btn\.is-primary\s*\{([^}]*)\}", css)
        self.assertIsNotNone(primary_m)
        assert primary_m is not None
        self.assertRegex(primary_m.group(1), r"padding:\s*0\s*;")

        mobile_block = css.rsplit("@media (max-width: 640px)", 1)[1].split("@media (prefers-reduced-motion:", 1)[0]
        self.assertNotRegex(mobile_block, r"\.stoch-quote-bar\s*\{")
        self.assertRegex(
            mobile_block,
            r"\.stoch-quote-btn\s*\{[^}]*min-inline-size:\s*36px\s*;[^}]*block-size:\s*36px\s*;",
        )
        self.assertRegex(mobile_block, r"\.stoch-quote-sep\s*\{[^}]*display:\s*none\s*;")


class TestH13EgmAndLakehouseRegression(unittest.TestCase):
    def test_egm_drift_check_passes(self) -> None:
        import subprocess

        res = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "check_egm_drift.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("`PASS`", res.stdout)

    def test_lakehouse_j73_constants_and_drops_avg_words(self) -> None:
        lakehouse_path = TOOLS_DIR / "lakehouse" / "build_lakehouse.py"
        queries_path = TOOLS_DIR / "lakehouse" / "queries.sql"
        lakehouse_mod = _load_module("test_build_lakehouse_h13_mod", lakehouse_path)
        self.assertEqual(lakehouse_mod.EXPECTED_J73_PROJECTED, 86)
        self.assertEqual(lakehouse_mod.EXPECTED_J73_LATERAL, 42)
        self.assertNotIn("avg_words_per_chapter", lakehouse_path.read_text(encoding="utf-8"))
        self.assertNotIn("avg_words_per_chapter", queries_path.read_text(encoding="utf-8"))


class TestH3ArchivalMetadataAndReleasePackager(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pkg = _load_module("test_package_release_mod", TOOLS_DIR / "package_release.py")

    def test_citation_cff_and_zenodo_parity(self) -> None:
        import json

        cff_text = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        cff = self.pkg.parse_citation_cff(cff_text)
        zenodo = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))

        self.assertEqual(cff["version"], "1.0.0-rc.1")
        self.assertEqual(cff["date-released"], "2026-12-13")
        self.assertIn(
            "5 dual meta-quotients plus 35 canonical stratum-regime quotient chapters (Stratum 0 plus 7 strata x 5 Vandermonde exposure regimes) indexing 35 + 7 x 35 = 280 configurations across 12 published editions",
            cff["abstract"],
        )
        self.assertNotIn("35-layer", cff["abstract"])
        self.assertEqual(zenodo["upload_type"], "book")
        self.assertEqual(zenodo["license"], "cc-by-4.0")
        self.pkg.verify_citation_zenodo_parity(cff, zenodo)

        bad_zenodo = dict(zenodo, version="9.9.9")
        with self.assertRaises(ValueError):
            self.pkg.verify_citation_zenodo_parity(cff, bad_zenodo)

    def test_custody_release_gate_blocks_when_developer_empty(self) -> None:
        import tempfile

        gate, info = self.pkg.evaluate_release_gate(SCRIPTS_DIR / "custody.toml")
        self.assertEqual(gate, "BLOCKED_PENDING_INDEPENDENT_REVIEW")
        self.assertFalse(info["independent_reviewers_present"])

        with tempfile.TemporaryDirectory() as tmpdir:
            custody_file = Path(tmpdir) / "custody.toml"
            custody_file.write_text('[roles]\nowner = ["Silvano Neto"]\ndeveloper = ["Alice Dev"]\nviewer = []\n', encoding="utf-8")
            ready_gate, ready_info = self.pkg.evaluate_release_gate(custody_file)
            self.assertEqual(ready_gate, "ELIGIBLE_FOR_INDEPENDENT_REVIEW")
            self.assertTrue(ready_info["independent_reviewers_present"])

    def test_refuses_book_src_and_packages_reproducibly(self) -> None:
        import shutil
        import tempfile

        with self.assertRaises(ValueError):
            self.pkg.resolve_bundle_out_dir("book-src", repo_root=ROOT)
        with self.assertRaises(ValueError):
            self.pkg.resolve_bundle_out_dir("book-src/sub", repo_root=ROOT)
        self.assertEqual(self.pkg.main(["--out-dir", "book-src/sub"]), 2)

        with tempfile.TemporaryDirectory() as tmpdir:
            fake_root = Path(tmpdir) / "repo"
            fake_root.mkdir()
            (fake_root / "book-src").mkdir()
            (fake_root / ".github" / "checks").mkdir(parents=True)
            (fake_root / ".agents" / "scripts").mkdir(parents=True)
            (fake_root / "target" / "wasm32-unknown-unknown" / "release").mkdir(parents=True)
            (fake_root / "translations" / "editions").mkdir(parents=True)

            shutil.copyfile(ROOT / "CITATION.cff", fake_root / "CITATION.cff")
            shutil.copyfile(ROOT / ".zenodo.json", fake_root / ".zenodo.json")
            shutil.copyfile(CHECKS_DIR / "publishing.toml", fake_root / ".github" / "checks" / "publishing.toml")
            shutil.copyfile(SCRIPTS_DIR / "custody.toml", fake_root / ".agents" / "scripts" / "custody.toml")

            wasm_path = fake_root / "target" / "wasm32-unknown-unknown" / "release" / "stoch_abi.wasm"
            wasm_path.write_bytes(b"\x00asm\x01\x00\x00\x00")
            for lang in ("af", "ar", "de", "es", "fr", "hi", "it", "ja", "pt-BR", "ru", "zh-CN"):
                (fake_root / "translations" / "editions" / f"{lang}.tar.xz").write_bytes(b"xz-stub-" + lang.encode())

            out_bundle = Path(tmpdir) / "bundle"
            m1 = self.pkg.package_release(out_dir=out_bundle, repo_root=fake_root)
            self.assertEqual(m1["RELEASE_GATE"], "BLOCKED_PENDING_INDEPENDENT_REVIEW")
            self.assertEqual(m1["editions_count"], 11)
            self.assertEqual(m1["pdfs_included"], 0)
            self.assertFalse(m1["pdfs_complete"])

            sums_first = (out_bundle / "SHA256SUMS.txt").read_text(encoding="utf-8")
            manifest_first = (out_bundle / "release_manifest.json").read_text(encoding="utf-8")

            m2 = self.pkg.package_release(out_dir=out_bundle, repo_root=fake_root)
            self.assertEqual(m1, m2)
            self.assertEqual((out_bundle / "SHA256SUMS.txt").read_text(encoding="utf-8"), sums_first)
            self.assertEqual((out_bundle / "release_manifest.json").read_text(encoding="utf-8"), manifest_first)

            for line in sums_first.strip().splitlines():
                digest, rel = line.split("  ", 1)
                self.assertEqual(self.pkg.sha256_file(out_bundle / rel), digest)

            wasm_path.write_bytes(b"x" * (self.pkg.WASM_BUDGET + 1))
            with self.assertRaises(ValueError):
                self.pkg.package_release(out_dir=out_bundle, repo_root=fake_root)


class TestE2eWeb(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ew = _load_module("test_e2e_web_mod", TOOLS_DIR / "e2e_web.py")

    def test_marionette_and_ws_frame_roundtrips(self) -> None:
        raw = self.ew.encode_marionette_frame(7, "WebDriver:ExecuteScript", {"script": "return 'olá Ω';"})
        buf = bytearray(raw[:6])
        self.assertIsNone(self.ew.decode_marionette_frame(buf))
        buf.extend(raw[6:])
        decoded = self.ew.decode_marionette_frame(buf)
        self.assertIsNotNone(decoded)
        assert decoded is not None
        payload, consumed = decoded
        self.assertEqual(consumed, len(raw))
        self.assertEqual(payload, [0, 7, "WebDriver:ExecuteScript", {"script": "return 'olá Ω';"}])

        # Short (<126) and extended 16-bit (>=126) RFC 6455 masked WebSocket text frames.
        for text in ("hello Ω", "x" * 300):
            ws_raw = self.ew.encode_ws_text_frame(text, mask_key=b"\x01\x02\x03\x04")
            ws_buf = bytearray(ws_raw[:3])
            self.assertIsNone(self.ew.decode_ws_frame(ws_buf))
            ws_buf.extend(ws_raw[3:])
            ws_dec = self.ew.decode_ws_frame(ws_buf)
            self.assertIsNotNone(ws_dec)
            assert ws_dec is not None
            fin, opcode, ws_payload, ws_consumed = ws_dec
            self.assertTrue(fin)
            self.assertEqual(opcode, 1)
            self.assertEqual(ws_payload.decode("utf-8"), text)
            self.assertEqual(ws_consumed, len(ws_raw))

    def test_find_librewolf_and_chromium_binaries(self) -> None:
        import os
        import subprocess
        from unittest import mock

        def fake_which_lw(cmd: str) -> str | None:
            if cmd in ("/usr/bin/firefox", "firefox"):
                return "/usr/bin/firefox"
            if cmd in ("/opt/librewolf", "librewolf"):
                return "/opt/librewolf"
            return None

        def fake_run_lw(args: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
            if args[0] == "/usr/bin/firefox":
                return subprocess.CompletedProcess(args, 1, "", "Command '/usr/bin/firefox' requires the firefox snap to be installed.")
            return subprocess.CompletedProcess(args, 0, "LibreWolf 153.0.4-1\n", "")

        with (
            mock.patch.dict(os.environ, {"LIBREWOLF_BIN": "/opt/librewolf"}, clear=False),
            mock.patch.object(self.ew.shutil, "which", side_effect=fake_which_lw),
            mock.patch.object(self.ew.subprocess, "run", side_effect=fake_run_lw),
        ):
            self.assertEqual(self.ew.find_librewolf_binary(), ("/opt/librewolf", "LibreWolf 153.0.4-1"))

        with (
            mock.patch.dict(os.environ, {"LIBREWOLF_BIN": ""}, clear=False),
            mock.patch.object(self.ew.shutil, "which", return_value="/usr/bin/firefox"),
            mock.patch.object(self.ew.os.path, "isfile", return_value=False),
            mock.patch.object(self.ew.subprocess, "run", side_effect=fake_run_lw),
        ):
            self.assertIsNone(self.ew.find_librewolf_binary())

        def fake_run_chr(args: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
            if args[0] == "/broken/chromium":
                return subprocess.CompletedProcess(args, 127, "", "error while loading shared libraries: libglib-2.0.so.0")
            return subprocess.CompletedProcess(args, 0, "Chromium 159.0\n", "")

        with (
            mock.patch.dict(os.environ, {"CHROME_BIN": "/broken/chromium"}, clear=False),
            mock.patch.object(self.ew.shutil, "which", side_effect=lambda c: c if c in ("/broken/chromium", "google-chrome") else None),
            mock.patch.object(self.ew.os.path, "isfile", return_value=False),
            mock.patch.object(self.ew.subprocess, "run", side_effect=fake_run_chr),
        ):
            self.assertEqual(self.ew.find_chromium_binary(), ("google-chrome", "Chromium 159.0"))

    def test_book_http_server_mime_and_404_tracking(self) -> None:
        import tempfile
        import urllib.error
        import urllib.request

        with tempfile.TemporaryDirectory() as tmpdir:
            bdir = Path(tmpdir)
            (bdir / "index.html").write_text("<!doctype html><html><body>hi</body></html>", encoding="utf-8")
            (bdir / "assets").mkdir()
            (bdir / "assets" / "stoch_abi.wasm").write_bytes(b"\x00asm\x01\x00\x00\x00")
            (bdir / "manifest.webmanifest").write_text("{}", encoding="utf-8")

            srv = self.ew._BookHttpServer(bdir).start()
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with opener.open(f"{srv.base_url}/assets/stoch_abi.wasm") as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertEqual(resp.headers.get("Content-Type"), "application/wasm")
                with opener.open(f"{srv.base_url}/manifest.webmanifest") as resp:
                    self.assertEqual(resp.headers.get("Content-Type"), "application/manifest+json")
                self.assertEqual(srv.errors(), [])
                with self.assertRaises(urllib.error.HTTPError):
                    opener.open(f"{srv.base_url}/missing.js")
                self.assertEqual(srv.errors(), [(404, "/missing.js")])
                srv.reset_log()
                self.assertEqual(srv.errors(), [])
            finally:
                srv.stop()

    def test_main_exit_codes_for_missing_browser_or_book(self) -> None:
        import tempfile
        from unittest import mock

        self.assertEqual(self.ew.main(["--engine", "all", "--browser", "/usr/bin/librewolf", "--json"]), 2)

        with mock.patch.object(self.ew, "find_librewolf_binary", return_value=None):
            self.assertEqual(self.ew.main(["--engine", "librewolf", "--json"]), 2)

        with mock.patch.object(self.ew, "find_chromium_binary", return_value=None):
            self.assertEqual(self.ew.main(["--engine", "chromium", "--json"]), 2)

        with (
            tempfile.TemporaryDirectory() as tmpdir,
            mock.patch.object(self.ew, "find_librewolf_binary", return_value=("/usr/bin/librewolf", "LibreWolf 153")),
            mock.patch.object(self.ew, "find_chromium_binary", return_value=("/usr/bin/chromium", "Chromium 159")),
        ):
            self.assertEqual(self.ew.main(["--engine", "all", "--book-dir", tmpdir, "--json"]), 2)

    def test_ci_workflow_runs_librewolf_and_chromium_e2e(self) -> None:
        import yaml

        ci = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
        jobs = ci["jobs"]
        self.assertIn("web-e2e-librewolf", jobs)
        self.assertIn("web-e2e-chromium", jobs)
        lw_steps = "\n".join(str(step.get("run", "")) for step in jobs["web-e2e-librewolf"]["steps"])
        chr_steps = "\n".join(str(step.get("run", "")) for step in jobs["web-e2e-chromium"]["steps"])
        self.assertIn("librewolf", lw_steps)
        self.assertIn("python3 tools/e2e_web.py --engine librewolf --book-dir book", lw_steps)
        self.assertIn("chromium", chr_steps)
        self.assertIn("python3 tools/e2e_web.py --engine chromium --book-dir book", chr_steps)

    def test_production_url_wait_and_remote_asset_verification(self) -> None:
        import io
        import json

        prod_url = self.ew.load_production_url()
        self.assertEqual(prod_url, "https://stochology.org")

        class FakeResp(io.BytesIO):
            def __init__(self, payload: bytes, *, status: int = 200, url: str = "", ctype: str = "application/json") -> None:
                super().__init__(payload)
                self.status = status
                self._url = url
                self.headers = {"Content-Type": ctype}

            def geturl(self) -> str:
                return self._url

            def __enter__(self) -> FakeResp:
                return self

            def __exit__(self, *_args: object) -> None:
                return None

        calls = {"n": 0}

        class FakeDeployOpener:
            def open(self, req: object, timeout: float = 15.0) -> FakeResp:
                _ = (req, timeout)
                calls["n"] += 1
                if calls["n"] == 1:
                    return FakeResp(json.dumps({"commit": "old", "run_id": "10"}).encode("utf-8"))
                return FakeResp(json.dumps({"commit": "abc123", "run_id": "42"}).encode("utf-8"))

        meta = self.ew.wait_for_live_deploy(
            "https://stochology.org",
            expect_commit="abc123",
            expect_run_id="42",
            wait_s=2.0,
            poll_s=0.05,
            opener=FakeDeployOpener(),
        )
        self.assertEqual(meta["commit"], "abc123")
        self.assertEqual(calls["n"], 2)

        with self.assertRaises(RuntimeError):
            self.ew.wait_for_live_deploy(
                "https://stochology.org",
                expect_commit="never-matches",
                wait_s=0.1,
                poll_s=0.05,
                opener=FakeDeployOpener(),
            )

        class FakeAssetOpener:
            def open(self, req: object, timeout: float = 15.0) -> FakeResp:
                _ = timeout
                url = getattr(req, "full_url", "")
                if url.endswith("/sw.js"):
                    return FakeResp(b"<html>404</html>", url=url, ctype="text/html; charset=utf-8")
                if url.endswith("/mathjax.js"):
                    return FakeResp(b"console.log(1);", url="https://evil.example/mathjax.js", ctype="application/javascript")
                ctype = "text/html; charset=utf-8" if url.endswith(("/", ".html")) else "application/octet-stream"
                return FakeResp(b"ok", url=url, ctype=ctype)

        failures = self.ew.verify_remote_origin_and_assets("https://stochology.org", opener=FakeAssetOpener())
        self.assertTrue(any("/sw.js" in f and "text/html" in f for f in failures), failures)
        self.assertTrue(any("/mathjax.js" in f and "cross-origin" in f for f in failures), failures)

        self.assertEqual(self.ew.main(["--url", "https://stochology.org", "--production", "--json"]), 2)


class TestPagesRollback(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rb = _load_module("test_pages_rollback_mod", TOOLS_DIR / "pages_rollback.py")

    @staticmethod
    def _build_pages_zip(entries: dict[str, bytes]) -> bytes:
        import io
        import tarfile
        import zipfile

        tar_buf = io.BytesIO()
        with tarfile.open(fileobj=tar_buf, mode="w") as tf:
            for name, data in entries.items():
                info = tarfile.TarInfo(name=name)
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w") as zf:
            zf.writestr("artifact.tar", tar_buf.getvalue())
        return zip_buf.getvalue()

    def test_strip_auth_redirect_handler(self) -> None:
        import urllib.request

        handler = self.rb._StripAuthRedirectHandler()
        req = urllib.request.Request(
            "https://api.github.com/repos/a/b/actions/artifacts/1/zip",
            headers={"Authorization": "Bearer secret-tok"},
        )
        req.add_unredirected_header("Authorization", "Bearer secret-tok")
        cross = handler.redirect_request(req, None, 302, "Found", {}, "https://pipelines.actions.githubusercontent.com/blob")
        self.assertIsNotNone(cross)
        assert cross is not None
        self.assertNotIn("Authorization", cross.headers)
        self.assertNotIn("Authorization", cross.unredirected_hdrs)

        same = handler.redirect_request(req, None, 302, "Found", {}, "https://api.github.com/other")
        self.assertIsNotNone(same)
        assert same is not None
        self.assertEqual(same.headers.get("Authorization"), "Bearer secret-tok")

        downgrade = handler.redirect_request(req, None, 302, "Found", {}, "http://api.github.com/other")
        self.assertIsNotNone(downgrade)
        assert downgrade is not None
        self.assertNotIn("Authorization", downgrade.headers)
        self.assertNotIn("Authorization", downgrade.unredirected_hdrs)

    def test_capture_previous_artifact_live_meta_and_fallback(self) -> None:
        import io
        import json

        class FakeResp(io.BytesIO):
            def __init__(self, payload: bytes, status: int = 200) -> None:
                super().__init__(payload)
                self.status = status

            def __enter__(self) -> FakeResp:
                return self

            def __exit__(self, *_args: object) -> None:
                return None

        class LiveMetaOpener:
            def open(self, req: object, timeout: float = 15.0) -> FakeResp:
                _ = timeout
                url = getattr(req, "full_url", "")
                if "deploy-meta.json" in url:
                    return FakeResp(json.dumps({"commit": "prevsha", "run_id": "101"}).encode("utf-8"))
                if "/actions/runs/101/artifacts" in url:
                    return FakeResp(
                        json.dumps(
                            {
                                "artifacts": [
                                    {
                                        "id": 9001,
                                        "name": "github-pages",
                                        "expired": False,
                                        "created_at": "2026-12-13T10:00:00Z",
                                        "archive_download_url": "https://api.github.com/art/9001",
                                    }
                                ]
                            }
                        ).encode("utf-8")
                    )
                raise AssertionError(f"Unexpected URL: {url}")

        res = self.rb.capture_previous_artifact("o/r", "https://stochology.org", "202", "tok", opener=LiveMetaOpener())
        self.assertEqual(res["source"], "live-meta")
        self.assertEqual(res["previous_run_id"], "101")
        self.assertEqual(res["previous_commit"], "prevsha")
        self.assertEqual(res["previous_artifact_id"], "9001")

        class HistoryFallbackOpener:
            def open(self, req: object, timeout: float = 15.0) -> FakeResp:
                _ = timeout
                url = getattr(req, "full_url", "")
                if "deploy-meta.json" in url:
                    return FakeResp(b"not-found", status=404)
                if "/actions/workflows/pages.yml/runs" in url:
                    return FakeResp(
                        json.dumps(
                            {
                                "workflow_runs": [
                                    {"id": 202, "head_sha": "cur"},
                                    {"id": 150, "head_sha": "older-sha"},
                                ]
                            }
                        ).encode("utf-8")
                    )
                if "/actions/runs/150/artifacts" in url:
                    return FakeResp(
                        json.dumps(
                            {
                                "artifacts": [
                                    {
                                        "id": 777,
                                        "name": "github-pages-rollback",
                                        "expired": False,
                                        "created_at": "2026-12-12T10:00:00Z",
                                        "archive_download_url": "https://api.github.com/art/777",
                                    }
                                ]
                            }
                        ).encode("utf-8")
                    )
                raise AssertionError(f"Unexpected URL: {url}")

        fb = self.rb.capture_previous_artifact("o/r", "https://stochology.org", "202", "tok", opener=HistoryFallbackOpener())
        self.assertEqual(fb["source"], "workflow-history")
        self.assertEqual(fb["previous_run_id"], "150")
        self.assertEqual(fb["previous_commit"], "older-sha")
        self.assertEqual(fb["previous_artifact_id"], "777")

        class BadRunIdMetaOpener(HistoryFallbackOpener):
            def open(self, req: object, timeout: float = 15.0) -> FakeResp:
                _ = timeout
                url = getattr(req, "full_url", "")
                if "deploy-meta.json" in url:
                    return FakeResp(json.dumps({"commit": "bad", "run_id": "../evil"}).encode("utf-8"))
                if "/actions/runs/../evil" in url:
                    raise AssertionError(f"Non-numeric run_id should never hit runs API: {url}")
                return super().open(req, timeout=timeout)

        bad_fb = self.rb.capture_previous_artifact("o/r", "https://stochology.org", "202", "tok", opener=BadRunIdMetaOpener())
        self.assertEqual(bad_fb["source"], "workflow-history")
        self.assertEqual(bad_fb["previous_run_id"], "150")

    def test_safe_extract_pages_zip_and_verify_restored(self) -> None:
        import io
        import json
        import tempfile

        good_zip = self._build_pages_zip(
            {
                "index.html": b"<html>ok</html>",
                "CNAME": b"stochology.org\n",
                "assets/deploy-meta.json": json.dumps({"run_id": "101", "commit": "prevsha"}).encode("utf-8"),
            }
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            out = Path(tmpdir) / "out"
            info = self.rb.safe_extract_pages_zip(good_zip, out, expected_domain="stochology.org")
            self.assertEqual(info["files"], 3)
            self.assertEqual(info["domain"], "stochology.org")
            self.assertEqual(info["deploy_meta"]["run_id"], "101")

            bad_trav = self._build_pages_zip({"../evil.txt": b"x", "index.html": b"1", "CNAME": b"stochology.org"})
            with self.assertRaises(ValueError):
                self.rb.safe_extract_pages_zip(bad_trav, out, expected_domain="stochology.org")

            bad_cname = self._build_pages_zip({"index.html": b"1", "CNAME": b"evil.example"})
            with self.assertRaises(ValueError):
                self.rb.safe_extract_pages_zip(bad_cname, out, expected_domain="stochology.org")

            import tarfile
            import zipfile

            for bad_type, linkname in (
                (tarfile.SYMTYPE, ".."),
                (tarfile.LNKTYPE, "index.html"),
                (tarfile.FIFOTYPE, ""),
            ):
                tbuf = io.BytesIO()
                with tarfile.open(fileobj=tbuf, mode="w") as tf:
                    idx = tarfile.TarInfo("index.html")
                    idx.size = 2
                    tf.addfile(idx, io.BytesIO(b"ok"))
                    cn = tarfile.TarInfo("CNAME")
                    cn.size = 14
                    tf.addfile(cn, io.BytesIO(b"stochology.org"))
                    evil = tarfile.TarInfo("evil")
                    evil.type = bad_type
                    if linkname:
                        evil.linkname = linkname
                    tf.addfile(evil)
                zbuf = io.BytesIO()
                with zipfile.ZipFile(zbuf, "w") as zf:
                    zf.writestr("artifact.tar", tbuf.getvalue())
                with self.assertRaises(ValueError):
                    self.rb.safe_extract_pages_zip(zbuf.getvalue(), out, expected_domain="stochology.org")

        class RestoredOpener:
            def open(self, req: object, timeout: float = 15.0) -> io.BytesIO:
                _ = timeout
                url = getattr(req, "full_url", "")
                if "deploy-meta.json" in url:
                    return io.BytesIO(json.dumps({"run_id": "101", "commit": "prevsha"}).encode("utf-8"))
                return io.BytesIO(b"<html>home</html>")

        ver = self.rb.verify_restored_live(
            "https://stochology.org",
            expect_run_id="101",
            expect_commit="prevsha",
            wait_s=1.0,
            poll_s=0.05,
            opener=RestoredOpener(),
        )
        self.assertTrue(ver["ok"])
        self.assertEqual(ver["deploy_meta"]["commit"], "prevsha")

    def test_pages_workflow_has_pre_deploy_live_verify_and_rollback(self) -> None:
        import yaml

        pages = yaml.safe_load((ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8"))
        self.assertFalse(pages["concurrency"]["cancel-in-progress"])
        jobs = pages["jobs"]
        for req_job in ("build", "deploy", "verify-live", "rollback"):
            self.assertIn(req_job, jobs)

        build_text = "\n".join(str(s.get("run", "")) for s in jobs["build"]["steps"])
        self.assertIn("book/assets/deploy-meta.json", build_text)
        self.assertIn("python3 tools/e2e_web.py --engine all --book-dir book", build_text)
        upload_step = next(s for s in jobs["build"]["steps"] if "upload-pages-artifact" in str(s.get("uses", "")))
        self.assertEqual(upload_step["with"]["retention-days"], 30)

        live_text = "\n".join(str(s.get("run", "")) for s in jobs["verify-live"]["steps"])
        self.assertIn("python3 tools/e2e_web.py --engine all --production", live_text)

        rb_steps = jobs["rollback"]["steps"]
        rb_text = "\n".join(str(s.get("run", "")) for s in rb_steps)
        self.assertIn("tools/pages_rollback.py restore", rb_text)
        self.assertIn("tools/pages_rollback.py verify-restored", rb_text)
        rb_deploy = next(s for s in rb_steps if "deploy-pages" in str(s.get("uses", "")))
        self.assertEqual(rb_deploy["with"]["artifact_name"], "github-pages-rollback")


class TestServeBookAndAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        import tempfile
        from unittest import mock

        cls.bwa = _load_module("test_build_web_assets_mod", TOOLS_DIR / "build_web_assets.py")
        cls.sb = _load_module("test_serve_book_mod", TOOLS_DIR / "serve_book.py")
        cls._wasm_tmp = tempfile.TemporaryDirectory(prefix="stoch-test-wasm-")
        cls.addClassCleanup(cls._wasm_tmp.cleanup)
        fake_wasm = Path(cls._wasm_tmp.name) / "stoch_abi.wasm"
        fake_wasm.write_bytes(b"\x00asm\x01\x00\x00\x00")
        wasm_patch = mock.patch.object(cls.bwa, "WASM_TARGET", fake_wasm)
        wasm_patch.start()
        cls.addClassCleanup(wasm_patch.stop)
        mod_patch = mock.patch.dict(sys.modules, {"build_web_assets": cls.bwa})
        mod_patch.start()
        cls.addClassCleanup(mod_patch.stop)

    def test_hydrate_book_copies_all_assets_and_excludes_egm(self) -> None:
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "book-out"
            stats = self.bwa.hydrate_book(out, build_wasm=False, optimize_plates=False)
            self.assertGreater(stats["wasm_size"], 0)
            self.assertGreater(stats["offline_assets"], 0)

            expected_files = [
                "mathjax.js",
                "theme/tokens.css",
                "theme/book.css",
                "favicon.svg",
                "spectrum.js",
                "sw.js",
                "manifest.webmanifest",
                "offline.html",
                "icons/icon-192.png",
                "icons/apple-touch-icon.png",
                "mathjax/tex-chtml.js",
                "assets/stoch_abi.wasm",
                "assets/modules/i18n.js",
                "assets/data/atlas.json",
                "assets/data/provenance.json",
                "assets/data/companion.json",
                "assets/data/lean-proofs.json",
                "assets/offline-manifest.json",
            ]
            for rel in expected_files:
                self.assertTrue((out / rel).is_file(), f"Missing hydrated asset: {rel}")

            self.assertFalse((out / "EGM.md").exists(), "theme/pwa/EGM.md must not leak to web root")
            manifest = json.loads((out / "assets" / "offline-manifest.json").read_text(encoding="utf-8"))
            self.assertIn("spectrum.js", manifest["assets"])
            self.assertIn("assets/stoch_abi.wasm", manifest["assets"])
            self.assertIn("mathjax/tex-chtml.js", manifest["assets"])
            self.assertIn("mathjax/input/tex/extensions/unicode.js", manifest["assets"])
            self.assertIn("mathjax/input/tex/extensions/boldsymbol.js", manifest["assets"])

    def test_serve_cmd_and_env_propagation(self) -> None:
        parser = self.sb.build_parser()
        args = parser.parse_args(
            [
                "-n",
                "0.0.0.0",
                "-p",
                "4321",
                "-d",
                "custom-book",
                "-o",
                "--watcher",
                "native",
                "--build-wasm",
                "--langs",
                "pt-BR,es",
                "--no-pdf",
                "--no-optimize-plates",
            ]
        )
        cmd = self.sb.build_serve_cmd(args)
        self.assertEqual(
            cmd,
            ["mdbook", "serve", "-n", "0.0.0.0", "-p", "4321", "-d", "custom-book", "--watcher", "native", "--open"],
        )

        env = self.sb.build_serve_env(args, base_env={"PATH": "/usr/bin"})
        self.assertEqual(env["PATH"], "/usr/bin")
        backend_cmd = env[self.sb.BACKEND_ENV_KEY]
        self.assertIn(str((TOOLS_DIR / "serve_book.py").resolve()), backend_cmd)
        self.assertIn("--backend", backend_cmd)
        self.assertEqual(env["STOCH_SERVE_BUILD_WASM"], "1")
        self.assertEqual(env["STOCH_SERVE_NO_PDF"], "1")
        self.assertEqual(env["STOCH_SERVE_NO_OPTIMIZE_PLATES"], "1")
        self.assertEqual(env["STOCH_SERVE_LANGS"], "pt-BR,es")

    def test_serve_port_resolution_and_validation(self) -> None:
        parser = self.sb.build_parser()

        # Positional port
        pos_cmd = self.sb.build_serve_cmd(parser.parse_args(["4000"]), env={})
        self.assertEqual(pos_cmd[:6], ["mdbook", "serve", "-n", "localhost", "-p", "4000"])

        # -p / --port flag overrides $PORT
        flag_cmd = self.sb.build_serve_cmd(parser.parse_args(["-p", "4321"]), env={"PORT": "5050"})
        self.assertEqual(flag_cmd[:6], ["mdbook", "serve", "-n", "localhost", "-p", "4321"])

        # Positional port also overrides $PORT
        pos_override_cmd = self.sb.build_serve_cmd(parser.parse_args(["4100"]), env={"PORT": "5050"})
        self.assertEqual(pos_override_cmd[:6], ["mdbook", "serve", "-n", "localhost", "-p", "4100"])

        # $PORT env fallback when neither flag nor positional is passed
        env_cmd = self.sb.build_serve_cmd(parser.parse_args([]), env={"PORT": "5050"})
        self.assertEqual(env_cmd[:6], ["mdbook", "serve", "-n", "localhost", "-p", "5050"])

        # Default 3000 when nothing is passed and $PORT is unset
        default_cmd = self.sb.build_serve_cmd(parser.parse_args([]), env={})
        self.assertEqual(default_cmd[:6], ["mdbook", "serve", "-n", "localhost", "-p", "3000"])

        # Conflicting positional vs --port and invalid/out-of-range ports
        with self.assertRaises(ValueError):
            self.sb.resolve_port(parser.parse_args(["4000", "-p", "4001"]), env={})
        for bad_args, bad_env in (
            (["0"], {}),
            (["70000"], {}),
            (["-p", "0"], {}),
            ([], {"PORT": "notaport"}),
            ([], {"PORT": "70000"}),
        ):
            with self.assertRaises(ValueError):
                self.sb.resolve_port(parser.parse_args(bad_args), env=bad_env)

    def test_run_backend_hydrates_html_dir_and_pdf(self) -> None:
        import io
        import json
        import os
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            fake_root = tmp_root / "repo"
            fake_root.mkdir()
            (fake_root / "stochology.pdf").write_bytes(b"%PDF-1.4\n%test\n")

            book_dir = tmp_root / "book"
            html_dir = book_dir / "html"
            backend_dest = book_dir / "web-assets"
            html_dir.mkdir(parents=True)
            backend_dest.mkdir(parents=True)

            ctx_stream = io.StringIO(
                json.dumps(
                    {
                        "root": str(fake_root),
                        "destination": str(backend_dest),
                    }
                )
            )
            env_patch = {
                "STOCH_SERVE_BUILD_WASM": "0",
                "STOCH_SERVE_NO_PDF": "0",
                "STOCH_SERVE_NO_OPTIMIZE_PLATES": "1",
                "STOCH_SERVE_LANGS": "",
            }
            with mock.patch.dict(os.environ, env_patch):
                rc = self.sb.run_backend(ctx_stream)

            self.assertEqual(rc, 0)
            self.assertTrue((html_dir / "theme" / "tokens.css").is_file())
            self.assertTrue((html_dir / "theme" / "book.css").is_file())
            self.assertTrue((html_dir / "assets" / "stoch_abi.wasm").is_file())
            self.assertTrue((html_dir / "stochology.pdf").is_file())
            self.assertFalse((html_dir / "EGM.md").exists())

    def test_stale_egm_cleanup_optimize_plates_and_cli_no_optimize(self) -> None:
        import tempfile

        try:
            from PIL import Image
        except ImportError:
            Image = None

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "book-out"
            out.mkdir(parents=True)
            (out / "EGM.md").write_text("stale", encoding="utf-8")

            stats = self.bwa.hydrate_book(out, build_wasm=False, optimize_plates=False)
            self.assertGreater(stats["wasm_size"], 0)
            self.assertFalse((out / "EGM.md").exists(), "stale EGM.md must be unlinked")

            if Image is not None:
                plates_dir = out / "plates"
                plates_dir.mkdir()
                img = Image.new("RGB", (64, 64), color=(120, 80, 40))
                img.save(plates_dir / "opening-plate.jpg", format="JPEG")

                (out / "index.html").write_text(
                    '<img src="plates/opening-plate.jpg" alt="Opening">',
                    encoding="utf-8",
                )
                pt_dir = out / "pt-BR"
                pt_dir.mkdir()
                (pt_dir / "index.html").write_text(
                    '<img src="plates/opening-plate.jpg" alt="Abertura">',
                    encoding="utf-8",
                )

                rc = self.bwa.main([str(out), "--no-optimize-plates"])
                self.assertEqual(rc, 0)
                self.assertFalse((plates_dir / "opening-plate.webp").exists())

                self.bwa.hydrate_book(out, build_wasm=False, optimize_plates=True)
                self.assertTrue((plates_dir / "opening-plate.webp").is_file())
                self.assertIn("<picture>", (out / "index.html").read_text(encoding="utf-8"))
                self.assertNotIn("<picture>", (pt_dir / "index.html").read_text(encoding="utf-8"))

    def test_port_bool_digit_validation_and_validate_langs(self) -> None:
        import argparse

        for bad_val in (True, False):
            with self.assertRaises(ValueError):
                self.sb.resolve_port(argparse.Namespace(port=bad_val, port_pos=None), env={})
            with self.assertRaises(ValueError):
                self.sb.resolve_port(argparse.Namespace(port=None, port_pos=bad_val), env={})

        for bad_env in ("3_000", "+3000", "٣٠٠٠"):
            with self.assertRaises(ValueError):
                self.sb.resolve_port(argparse.Namespace(port=None, port_pos=None), env={"PORT": bad_env})

        self.assertEqual(self.sb.validate_langs(""), "")
        self.assertEqual(self.sb.validate_langs(" ALL "), "all")
        self.assertEqual(self.sb.validate_langs("pt-BR, es, pt-BR"), "pt-BR,es")
        for bad_langs in ("xx", "pt-BR,", ",es"):
            with self.assertRaises(ValueError):
                self.sb.validate_langs(bad_langs)

    def test_build_serve_env_whitespace_roundtrip(self) -> None:
        import shlex
        import tempfile
        from unittest import mock

        parser = self.sb.build_parser()
        args = parser.parse_args([])
        with tempfile.TemporaryDirectory() as tmp:
            spaced = Path(tmp) / "dir with spaces" / "serve_book.py"
            with mock.patch.object(self.sb, "__file__", str(spaced)):
                env = self.sb.build_serve_env(args, base_env={})
            tokens = shlex.split(env[self.sb.BACKEND_ENV_KEY])
            self.assertEqual(tokens, [sys.executable, str(spaced.resolve()), "--backend"])

    def test_hydrate_translations_strips_env_and_skips_symlinks(self) -> None:
        import os
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            fake_root = tmp_root / "repo"
            (fake_root / "translations" / "editions").mkdir(parents=True)
            (fake_root / "translations" / "editions" / "pt-BR.tar.xz").write_bytes(b"")
            (fake_root / "translations" / "editions" / "es.tar.xz").write_bytes(b"")
            (fake_root / "theme" / "pwa" / "icons").mkdir(parents=True)
            (fake_root / "theme" / "pwa" / "manifest.webmanifest").write_text("{}", encoding="utf-8")
            (fake_root / "theme" / "pwa" / "spectrum.js").write_text("1;", encoding="utf-8")
            (fake_root / "theme" / "favicon.svg").write_text("<svg/>", encoding="utf-8")
            (fake_root / "theme" / "pwa" / "icons" / "icon-192.png").write_bytes(b"png")

            html_dir = tmp_root / "html"
            real_lang = html_dir / "pt-BR"
            real_lang.mkdir(parents=True)
            (real_lang / "index.html").write_text("<html></html>", encoding="utf-8")

            outside_dir = tmp_root / "outside"
            outside_dir.mkdir()
            (outside_dir / "index.html").write_text("<html></html>", encoding="utf-8")
            os.symlink(outside_dir, html_dir / "es")

            captured: dict[str, object] = {}

            def fake_run(cmd, *, cwd=None, env=None, check=False):
                captured["cmd"] = list(cmd)
                captured["cwd"] = cwd
                captured["env"] = dict(env or {})
                captured["check"] = check

            env_patch = {
                self.sb.BACKEND_ENV_KEY: "python3 tools/serve_book.py --backend",
                "STOCH_SERVE_LANGS": "pt-BR,es",
                "STOCH_SERVE_NO_PDF": "1",
                "KEEP_ME": "yes",
            }
            with (
                mock.patch.dict(os.environ, env_patch),
                mock.patch.object(self.sb.subprocess, "run", side_effect=fake_run),
            ):
                self.sb._hydrate_translations(fake_root, html_dir, "pt-BR, es")

            self.assertIn("--langs=pt-BR,es", captured["cmd"])
            child_env = captured["env"]
            assert isinstance(child_env, dict)
            self.assertNotIn(self.sb.BACKEND_ENV_KEY, child_env)
            self.assertFalse(any(k.startswith("STOCH_SERVE_") for k in child_env))
            self.assertEqual(child_env.get("KEEP_ME"), "yes")

            self.assertTrue((real_lang / "manifest.webmanifest").is_file())
            self.assertTrue((real_lang / "spectrum.js").is_file())
            self.assertTrue((real_lang / "favicon.svg").is_file())
            self.assertTrue((real_lang / "icons" / "icon-192.png").is_file())
            self.assertFalse((outside_dir / "manifest.webmanifest").exists())

    def test_pdf_link_copy_fallback_stale_cleanup_and_self_guard(self) -> None:
        import os
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            repo_dir = tmp_root / "repo"
            html_dir = tmp_root / "html"
            repo_dir.mkdir()
            html_dir.mkdir()
            src_pdf = repo_dir / "stochology.pdf"
            src_pdf.write_bytes(b"%PDF-1.4\n%v1\n")

            prev_cwd = Path.cwd()
            try:
                os.chdir(tmp_root)
                ok = self.sb._link_or_copy_pdf(Path("repo"), Path("html"))
            finally:
                os.chdir(prev_cwd)

            self.assertTrue(ok)
            dst_pdf = html_dir / "stochology.pdf"
            self.assertTrue(dst_pdf.is_symlink())
            self.assertEqual(dst_pdf.resolve(), src_pdf.resolve())

            # Copy fallback on OSError
            with mock.patch.object(self.sb.os, "symlink", side_effect=OSError("no symlink")):
                ok_copy = self.sb._link_or_copy_pdf(repo_dir, html_dir)
            self.assertTrue(ok_copy)
            self.assertFalse(dst_pdf.is_symlink())
            self.assertEqual(dst_pdf.read_bytes(), b"%PDF-1.4\n%v1\n")

            # Same source and destination guard does not unlink src
            self.assertTrue(self.sb._link_or_copy_pdf(repo_dir, repo_dir))
            self.assertTrue(src_pdf.is_file())

            # Missing source removes stale destination PDF
            src_pdf.unlink()
            self.assertFalse(self.sb._link_or_copy_pdf(repo_dir, html_dir))
            self.assertFalse(dst_pdf.exists())

            # --no-pdf removes stale destination PDF in run_backend
            (html_dir / "stochology.pdf").write_bytes(b"stale")
            backend_dest = tmp_root / "web-assets"
            backend_dest.mkdir()
            import io
            import json

            ctx_stream = io.StringIO(json.dumps({"root": str(repo_dir), "destination": str(backend_dest)}))
            with mock.patch.dict(
                os.environ,
                {
                    "STOCH_SERVE_BUILD_WASM": "0",
                    "STOCH_SERVE_NO_PDF": "1",
                    "STOCH_SERVE_NO_OPTIMIZE_PLATES": "1",
                    "STOCH_SERVE_LANGS": "",
                },
            ):
                rc = self.sb.run_backend(ctx_stream)
            self.assertEqual(rc, 0)
            self.assertFalse((html_dir / "stochology.pdf").exists())

    def test_run_backend_missing_html_dir_and_main_lifecycle(self) -> None:
        import io
        import json
        import signal
        import subprocess
        import tempfile
        import threading
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            missing_dest = Path(tmp) / "book" / "web-assets"
            missing_dest.mkdir(parents=True)
            ctx_stream = io.StringIO(json.dumps({"root": str(ROOT), "destination": str(missing_dest)}))
            with self.assertRaises(FileNotFoundError):
                self.sb.run_backend(ctx_stream)

        with mock.patch.object(self.sb.shutil, "which", return_value=None):
            self.assertEqual(self.sb.main([]), 2)

        with self.assertRaises(SystemExit) as bad_lang_exc:
            self.sb.main(["--langs", "xx"])
        self.assertEqual(bad_lang_exc.exception.code, 2)

        with self.assertRaises(SystemExit) as bad_port_exc:
            self.sb.main(["0"])
        self.assertEqual(bad_port_exc.exception.code, 2)

        # Worker-thread execution + negative signal exit-code normalization (-15 -> 143)
        fake_proc = mock.MagicMock()
        fake_proc.poll.return_value = 0
        fake_proc.wait.return_value = -signal.SIGTERM
        thread_rcs: list[int] = []

        def _run_in_thread() -> None:
            with (
                mock.patch.object(self.sb.shutil, "which", return_value="/usr/bin/mdbook"),
                mock.patch.object(self.sb.subprocess, "Popen", return_value=fake_proc),
            ):
                thread_rcs.append(self.sb.main([]))

        t = threading.Thread(target=_run_in_thread)
        t.start()
        t.join(timeout=5)
        self.assertEqual(thread_rcs, [143])

        # _terminate_process escalates SIGTERM -> SIGKILL when child ignores SIGTERM
        stub_proc = mock.MagicMock()
        stub_proc.pid = 424242
        stub_proc.poll.side_effect = [None, None]
        stub_proc.wait.side_effect = [subprocess.TimeoutExpired(cmd="mdbook", timeout=0.05), -signal.SIGKILL]
        with (
            mock.patch.object(self.sb.os, "killpg") as mock_killpg,
            mock.patch.object(self.sb.os, "name", "posix"),
        ):
            self.sb._terminate_process(stub_proc, use_pgroup=True, timeout_s=0.05)
        self.assertEqual(
            mock_killpg.call_args_list,
            [
                mock.call(424242, signal.SIGTERM),
                mock.call(424242, signal.SIGKILL),
            ],
        )

    def test_default_spectrum_666_nm_consistency(self) -> None:
        spectrum_js = (ROOT / "theme" / "pwa" / "spectrum.js").read_text(encoding="utf-8")
        self.assertIn("var DEFAULT_POS = 306;", spectrum_js)

        hbs = (ROOT / "theme" / "index.hbs").read_text(encoding="utf-8")
        self.assertIn('id="stoch-spectrum-value">666 nm · Red · T7<', hbs)
        self.assertIn('id="stoch-spectrum-slider" class="stoch-spectrum-slider" min="0" max="340" step="1" value="306"', hbs)

        tokens_css = (ROOT / "theme" / "tokens.css").read_text(encoding="utf-8")
        self.assertIn("#a22d00", tokens_css)
        self.assertIn("#ff906f", tokens_css)

        legacy_t5_hexes = ("#715900", "#006876", "#8c2e87", "#d9ad09", "#00c9e1", "#e98ce1")
        for rel in (
            (".github", "checks", "pdf_base.css"),
            (".github", "checks", "_pdf_covers.py"),
            (".github", "checks", "build_pdf.py"),
        ):
            txt = (ROOT.joinpath(*rel)).read_text(encoding="utf-8")
            for hx in ("#a22d00", "#006e41", "#494cb6"):
                self.assertIn(hx, txt, f"Expected T7 light color {hx} in {'/'.join(rel)}")
            for old_hx in legacy_t5_hexes:
                self.assertNotIn(old_hx, txt.lower(), f"Unexpected legacy T5 color {old_hx} in {'/'.join(rel)}")
        covers_py = (ROOT / ".github" / "checks" / "_pdf_covers.py").read_text(encoding="utf-8")
        for hx in ("#ff906f", "#48cf8a", "#9fabff"):
            self.assertIn(hx, covers_py)
        self.assertIn("_PLATE_DEFAULT_HUE = 36.9", covers_py)

        self.assertEqual(
            (ROOT / "theme" / "favicon.svg").read_bytes(),
            (ROOT / "tools" / "helm" / "stochology-stack" / "files" / "favicon.svg").read_bytes(),
            "theme/favicon.svg and hub favicon.svg must be byte-identical",
        )

if __name__ == "__main__":
    unittest.main()
