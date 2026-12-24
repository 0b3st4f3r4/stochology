#!/usr/bin/env python3
"""Unit tests for dual-layout (legacy-105 / canonical-64) gates."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS_DIR = ROOT / ".github" / "checks"
SCRIPTS_DIR = ROOT / ".agents" / "scripts"
STRUCTURE_PATH = CHECKS_DIR / "structure.py"
SURFACE_PATH = CHECKS_DIR / "surface.py"
CHECK_GRAPHS_PATH = SCRIPTS_DIR / "check_graphs.py"
CHECK_CROSSREFS_PATH = SCRIPTS_DIR / "check_crossrefs.py"
GATES_TOML = CHECKS_DIR / "gates.toml"
RECON_TOML = CHECKS_DIR / "reconstruction.toml"
REAL_APP_B = ROOT / "book-src" / "appendix-b-architecture-verification.md"

_STRUCTURE_MOD = None
_SURFACE_MOD = None


def _load_structure():
    global _STRUCTURE_MOD
    if _STRUCTURE_MOD is not None:
        return _STRUCTURE_MOD
    spec = importlib.util.spec_from_file_location("dual_layout_structure", STRUCTURE_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dual_layout_structure"] = mod
    spec.loader.exec_module(mod)
    _STRUCTURE_MOD = mod
    return mod


def _load_surface():
    global _SURFACE_MOD
    if _SURFACE_MOD is not None:
        return _SURFACE_MOD
    spec = importlib.util.spec_from_file_location("dual_layout_surface", SURFACE_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dual_layout_surface"] = mod
    spec.loader.exec_module(mod)
    _SURFACE_MOD = mod
    return mod


def _load_toml(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def _concordance_strings() -> tuple[list[str], list[str], list[str]]:
    gates = _load_toml(GATES_TOML)["structure"]
    recon = _load_toml(RECON_TOML)
    base = [entry["canonical"] for entry in gates["concordance"]]
    pending_entries = recon["canonical_64"]["concordance_pending"]
    pending = [entry["canonical"] for entry in pending_entries]
    pending_variants = [v for entry in pending_entries for v in entry["variants"]]
    return base, pending, pending_variants


def _first_heading(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    raise AssertionError(f"Missing '# ' heading in {path}")


def _build_canonical_corpus(root: Path) -> Path:
    book_src = root / "book-src"
    book_src.mkdir(parents=True, exist_ok=True)

    base_conc, pending_conc, _ = _concordance_strings()
    summary_lines = ["# Summary", ""]

    preface = book_src / "00-preface.md"
    preface.write_text("# Preface\n\nOpening text without outcomes or bridge.\n", encoding="utf-8")
    summary_lines.append("- [Preface](00-preface.md)")

    for ch in range(1, 65):
        name = f"{ch:02d}-ch-{ch:02d}.md"
        title = f"Chapter {ch:02d}"
        body = [f"# {title}", "", f"> Epigraph for chapter {ch:02d}.", ""]
        if ch == 1:
            body.extend([line + "." for line in base_conc + pending_conc])
            body.append("")
        elif ch == 6:
            body.extend([
                "**Collapse Proposition 1** This proposition fails if the observed margin stays intact.",
                "",
            ])
        else:
            body.extend([f"Prose for chapter {ch:02d}.", ""])
        if ch == 1:
            body.extend([
                "## Formal Note",
                "",
                "Technical alias T1Framing, legacy cell S6R3, Regime III-B, and (distinct from prior form).",
                "",
            ])
        nxt = "65-epilogue.md" if ch == 64 else f"{ch + 1:02d}-ch-{ch + 1:02d}.md"
        body.extend(["## Bridge", "", f"Continue to [next]({nxt}).", ""])
        (book_src / name).write_text("\n".join(body), encoding="utf-8")
        summary_lines.append(f"- [{title}]({name})")

    epilogue = book_src / "65-epilogue.md"
    epilogue.write_text("# Epilogue\n\nClosing reflection without bridge.\n", encoding="utf-8")
    summary_lines.append("- [Epilogue](65-epilogue.md)")

    app_b_dest = book_src / "appendix-b-architecture-verification.md"
    shutil.copyfile(REAL_APP_B, app_b_dest)
    app_b_title = _first_heading(app_b_dest)

    app_e_lines = [
        "# Appendix E Lexicon",
        "",
        "| Dual axis | Description |",
        "| :---: | :--- |",
    ]
    for idx in range(1, 8):
        app_e_lines.append(f"| `T{idx}` | Guard axis {idx} |")
    app_e_lines.append("")

    appendices = [
        ("appendix-a-math.md", "Appendix A Math", "# Appendix A Math\n\nNotes.\n"),
        ("appendix-b-architecture-verification.md", app_b_title, None),
        ("appendix-c-sources.md", "Appendix C Sources", "# Appendix C Sources\n\nReferences.\n"),
        ("appendix-d-claim-ledger.md", "Appendix D Claim Ledger", "# Appendix D Claim Ledger\n\nLedger.\n"),
        ("appendix-e-lexicon.md", "Appendix E Lexicon", "\n".join(app_e_lines)),
        ("appendix-f-audit-map.md", "Appendix F Audit Map", "# Appendix F Audit Map\n\nMap.\n"),
        ("appendix-g-glossary.md", "Appendix G Glossary", "# Appendix G Glossary\n\nGlossary.\n"),
    ]
    for fname, title, content in appendices:
        if content is not None:
            (book_src / fname).write_text(content, encoding="utf-8")
        summary_lines.append(f"- [{title}]({fname})")

    (book_src / "SUMMARY.md").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    return book_src


class TestStructureDualLayout(unittest.TestCase):
    def setUp(self) -> None:
        self.structure = _load_structure()
        self._orig_root = self.structure.ROOT
        self._orig_layout = self.structure._LAYOUT_OVERRIDE

    def tearDown(self) -> None:
        self.structure.reset_state(root=self._orig_root, layout=self._orig_layout)

    def test_valid_canonical_64_skeleton_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _build_canonical_corpus(Path(tmp))
            self.structure.reset_state(root=tmp, layout="canonical-64")
            self.structure.check_spine()
            self.structure.check_two_layer_hygiene()
            self.structure.check_b1()
            self.structure.check_guard_sites()
            self.structure.check_contents()
            self.structure.check_concordance()
            self.structure.check_collapse_refutation()
            self.assertEqual(self.structure.failures, [])

    def test_canonical_spine_rejects_retired_outcomes_heading(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            book_src = _build_canonical_corpus(Path(tmp))
            ch02 = book_src / "02-ch-02.md"
            text = ch02.read_text(encoding="utf-8")
            ch02.write_text(
                text.replace(
                    "## Bridge",
                    "## By the end of this chapter you can\n\n1. One.\n2. Two.\n3. Three.\n\n## Bridge",
                ),
                encoding="utf-8",
            )
            self.structure.reset_state(root=tmp, layout="canonical-64")
            self.structure.check_spine()
            self.assertTrue(
                any("02-ch-02.md" in f and "learning-outcomes" in f for f in self.structure.failures),
                self.structure.failures,
            )

    def test_canonical_spine_rejects_formal_note_after_bridge_and_missing_bridge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            book_src = _build_canonical_corpus(Path(tmp))
            ch02 = book_src / "02-ch-02.md"
            ch02.write_text(
                ch02.read_text(encoding="utf-8") + "\n## Formal Note\n\nPlaced too late.\n",
                encoding="utf-8",
            )
            ch03 = book_src / "03-ch-03.md"
            ch03.write_text("# Chapter 03\n\n> Epigraph.\n\nBody without bridge.\n", encoding="utf-8")
            epilogue = book_src / "65-epilogue.md"
            epilogue.write_text("# Epilogue\n\n## Bridge\n\nForbidden bridge.\n", encoding="utf-8")

            self.structure.reset_state(root=tmp, layout="canonical-64")
            self.structure.check_spine()
            self.assertTrue(
                any("02-ch-02.md" in f and "strictly before" in f for f in self.structure.failures),
                self.structure.failures,
            )
            self.assertTrue(
                any("03-ch-03.md" in f and "0 bridge sections" in f for f in self.structure.failures),
                self.structure.failures,
            )
            self.assertTrue(
                any("65-epilogue.md" in f and "expected 0 on epilogue" in f for f in self.structure.failures),
                self.structure.failures,
            )

    def test_two_layer_hygiene_blocks_main_prose_and_allows_exempt_zones(self) -> None:
        forbidden_samples = ("T1Framing", "S6R3", "Regime III-B", "(distinct from ")
        with tempfile.TemporaryDirectory() as tmp:
            book_src = _build_canonical_corpus(Path(tmp))
            ch04 = book_src / "04-ch-04.md"
            exempt_text = (
                "# Chapter 04\n\n"
                "> Epigraph.\n\n"
                "```text\nT1Framing S6R3 Regime III-B (distinct from fence)\n```\n\n"
                '<svg aria-label="T1Framing"><text>S6R3 Regime III-B (distinct from svg)</text></svg>\n\n'
                "## Formal Note\n\n"
                "T1Framing, S6R3, Regime III-B, and (distinct from formal note).\n\n"
                "## Bridge\n\nContinue to [next](05-ch-05.md).\n"
            )
            ch04.write_text(exempt_text, encoding="utf-8")
            self.structure.reset_state(root=tmp, layout="canonical-64")
            self.structure.check_two_layer_hygiene()
            self.assertEqual(self.structure.failures, [])

            for sample in forbidden_samples:
                ch04.write_text(
                    "# Chapter 04\n\n"
                    "> Epigraph.\n\n"
                    f"Main prose leak: {sample} marker.\n\n"
                    "## Formal Note\n\nOk.\n\n"
                    "## Bridge\n\nContinue to [next](05-ch-05.md).\n",
                    encoding="utf-8",
                )
                self.structure.reset_state(root=tmp, layout="canonical-64")
                self.structure.check_two_layer_hygiene()
                self.assertEqual(len(self.structure.failures), 1, (sample, self.structure.failures))
                self.assertIn("two-layer-hygiene", self.structure.failures[0])
                self.assertIn("04-ch-04.md", self.structure.failures[0])

    def test_canonical_stray_quotient_blockquotes_fail_spine_b1_guard_sites(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            book_src = _build_canonical_corpus(Path(tmp))
            ch04 = book_src / "04-ch-04.md"
            ch04.write_text(
                "# Chapter 04\n\n> Epigraph.\n\n> Quotient S6R3 stray line.\n\n## Bridge\n\nNext.\n",
                encoding="utf-8",
            )
            epilogue = book_src / "65-epilogue.md"
            epilogue.write_text("# Epilogue\n\n> Meta-Quotient S0R1 stray line.\n", encoding="utf-8")

            for gate_name in ("check_spine", "check_b1", "check_guard_sites"):
                self.structure.reset_state(root=tmp, layout="canonical-64")
                getattr(self.structure, gate_name)()
                self.assertTrue(self.structure.failures, f"{gate_name} unexpectedly passed")
                self.assertTrue(
                    any("04-ch-04.md" in f for f in self.structure.failures),
                    (gate_name, self.structure.failures),
                )
                if gate_name != "check_spine":
                    self.assertTrue(
                        any("65-epilogue.md" in f for f in self.structure.failures),
                        (gate_name, self.structure.failures),
                    )

    def test_canonical_concordance_pending_missing_and_contradicting_variant(self) -> None:
        _, pending_conc, pending_variants = _concordance_strings()
        with tempfile.TemporaryDirectory() as tmp:
            book_src = _build_canonical_corpus(Path(tmp))
            ch01 = book_src / "01-ch-01.md"
            original = ch01.read_text(encoding="utf-8")

            ch01.write_text(original.replace(pending_conc[0], "removed phrase"), encoding="utf-8")
            self.structure.reset_state(root=tmp, layout="canonical-64")
            self.structure.check_concordance()
            self.assertTrue(
                any(pending_conc[0] in f for f in self.structure.failures),
                self.structure.failures,
            )

            ch01.write_text(original + f"\nBad claim: {pending_variants[0]}.\n", encoding="utf-8")
            self.structure.reset_state(root=tmp, layout="canonical-64")
            self.structure.check_concordance()
            self.assertTrue(
                any(pending_variants[0] in f for f in self.structure.failures),
                self.structure.failures,
            )

    def test_canonical_concordance_polarity_catches_rows_5_and_6(self) -> None:
        cases = (
            "Acting without a strict institutional firewall keeps records clean.",
            "Without a strict institutional firewall, internal ledgers stay resilient.",
            "No strict institutional firewall is required for internal ledgers.",
            "The agency lacks a strict institutional firewall during audits.",
            "Leadership waives the strict institutional firewall during crisis.",
            "The endurance ratio governs a conflict regardless of the opening shock.",
            "The endurance ratio governs conflicts regardless of the opening shock.",
            "The endurance ratio always governs a conflict.",
            "The endurance ratio alone governs a conflict.",
            "The endurance ratio only governs a conflict regardless of the opening shock.",
            "In fact, the minimum is a weighted sum of axes.",
        )
        for sample in cases:
            with self.subTest(sample=sample), tempfile.TemporaryDirectory() as tmp:
                book_src = _build_canonical_corpus(Path(tmp))
                ch01 = book_src / "01-ch-01.md"
                ch01.write_text(
                    ch01.read_text(encoding="utf-8") + f"\n{sample}\n",
                    encoding="utf-8",
                )
                self.structure.reset_state(root=tmp, layout="canonical-64")
                self.structure.check_concordance_polarity()
                self.assertTrue(
                    any("concordance-polarity" in f for f in self.structure.failures),
                    self.structure.failures,
                )

    def test_pack_edition_canonical_spine(self) -> None:
        pack_path = ROOT / "tools" / "pack_edition.py"
        spec = importlib.util.spec_from_file_location("pack_edition_dual", pack_path)
        assert spec is not None and spec.loader is not None
        pe = importlib.util.module_from_spec(spec)
        sys.modules["pack_edition_dual"] = pe
        spec.loader.exec_module(pe)
        good_rep = pe.ValidationReport()
        pe.check_part_v_and_spine(
            "01-sample.md",
            "",
            "# Sample\n\n> Epigraph.\n\n## Section\n\nBody.\n",
            good_rep,
        )
        self.assertTrue(good_rep.ok, good_rep.errors)
        bad_rep = pe.ValidationReport()
        pe.check_part_v_and_spine(
            "56-sample.md",
            "",
            "# Sample\n\n> Quotient S6R3 leaked.\n\n## Section\n\nBody.\n",
            bad_rep,
        )
        self.assertFalse(bad_rep.ok)

    def test_pack_edition_math_double_backslash_cases(self) -> None:
        pack_path = ROOT / "tools" / "pack_edition.py"
        spec = importlib.util.spec_from_file_location("pack_edition_math", pack_path)
        assert spec is not None and spec.loader is not None
        pe = importlib.util.module_from_spec(spec)
        sys.modules["pack_edition_math"] = pe
        spec.loader.exec_module(pe)
        cases_tex = r"$$\begin{cases} a, & x < 1, \\[10pt] b, & x \ge 1 \end{cases}$$"
        metrics, errs = pe.extract_math_metrics(cases_tex)
        self.assertEqual(errs, [])
        self.assertEqual(metrics["bracket_open"], 0)
        self.assertEqual(metrics["bracket_close"], 0)

        balanced_metrics, balanced_errs = pe.extract_math_metrics(r"\[x\]")
        self.assertEqual(balanced_errs, [])
        self.assertEqual(balanced_metrics["bracket_open"], 1)
        self.assertEqual(balanced_metrics["bracket_close"], 1)

        _, unbalanced_errs = pe.extract_math_metrics(r"\[x")
        self.assertTrue(any("Unbalanced" in err for err in unbalanced_errs), unbalanced_errs)

        # Verify \( / \) and 3-backslash \\\[ edge cases
        triple_ok, triple_ok_errs = pe.extract_math_metrics(r"\\\[x\\\]")
        self.assertEqual(triple_ok_errs, [])
        self.assertEqual(triple_ok["bracket_open"], 1)
        self.assertEqual(triple_ok["bracket_close"], 1)

        _, triple_bad_errs = pe.extract_math_metrics(r"\\\[x")
        self.assertTrue(any("Unbalanced" in err for err in triple_bad_errs), triple_bad_errs)

        paren_ok, paren_ok_errs = pe.extract_math_metrics(r"\\(a + b\\)")
        self.assertEqual(paren_ok_errs, [])
        self.assertEqual(paren_ok["paren_open"], 0)
        self.assertEqual(paren_ok["paren_close"], 0)

        paren_real, paren_real_errs = pe.extract_math_metrics(r"\(a + b\)")
        self.assertEqual(paren_real_errs, [])
        self.assertEqual(paren_real["paren_open"], 1)
        self.assertEqual(paren_real["paren_close"], 1)

    def test_active_default_on_real_repo_passes(self) -> None:
        self.structure.reset_state(root=str(ROOT), layout=None)
        self.assertEqual(self.structure.active_layout(), "canonical-64")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = self.structure.main([])
        self.assertEqual(code, 0, self.structure.failures)
        self.assertEqual(self.structure.failures, [])
        self.assertIn("all structural gates pass", buf.getvalue())


class TestSurfaceDualLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.surface = _load_surface()

    def _run_surface(self, *args: str) -> subprocess.CompletedProcess[str]:
        out_buf = io.StringIO()
        err_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
            rc = self.surface.main(["surface.py", *args])
        return subprocess.CompletedProcess(
            ["surface.py", *args],
            rc,
            out_buf.getvalue(),
            err_buf.getvalue(),
        )

    @staticmethod
    def _chapter_html(aria_ch: str, vis_ch: str, extra: str = "") -> str:
        return (
            "<!doctype html><html><body>"
            '<figure class="stoch-figure stoch-logo-figure">'
            f'<svg aria-label="BOOK IV · {aria_ch}">'
            f"<text>BOOK IV · CANON</text><text>{vis_ch} · TITLE</text>"
            "</svg></figure>"
            f"{extra}</body></html>"
        )

    def test_canonical_valid_masthead_preface_and_epilogue_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            html_dir = Path(tmp)
            (html_dir / "00-preface.html").write_text(
                "<!doctype html><html><body><p>Preface</p></body></html>",
                encoding="utf-8",
            )
            (html_dir / "26-sample.html").write_text(
                self._chapter_html("CH26", "CH26"),
                encoding="utf-8",
            )
            (html_dir / "65-epilogue.html").write_text(
                "<!doctype html><html><body><p>Epilogue</p></body></html>",
                encoding="utf-8",
            )
            (html_dir / "notes.html").write_text("<p>Non-chapter</p>", encoding="utf-8")
            self.assertEqual(self.surface.check_canonical_page(str(html_dir / "26-sample.html"), 26), [])
            res = self._run_surface("--layout=canonical-64", str(html_dir))
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("canonical pages", res.stdout)
            self.assertIn("3 canonical pages", res.stdout)

    def test_canonical_ch_mismatch_fails(self) -> None:
        cases = (
            ("aria", self._chapter_html("CH25", "CH26"), "aria-label"),
            ("visible", self._chapter_html("CH26", "CH27"), "visible text"),
        )
        for label, content, expected_msg in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                html_dir = Path(tmp)
                (html_dir / "26-sample.html").write_text(content, encoding="utf-8")
                res = self._run_surface("--layout", "canonical-64", str(html_dir))
                self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                self.assertIn(expected_msg, res.stdout)

    def test_canonical_stray_quotient_blockquote_fails(self) -> None:
        pages = (
            ("00-preface.html", "<!doctype html><html><body><blockquote>Quotient S6R3</blockquote></body></html>"),
            ("26-sample.html", self._chapter_html("CH26", "CH26", "<blockquote>Quotient S6R3</blockquote>")),
            ("65-epilogue.html", "<!doctype html><html><body><blockquote>Quotient S6R3</blockquote></body></html>"),
        )
        for fname, content in pages:
            with self.subTest(page=fname), tempfile.TemporaryDirectory() as tmp:
                html_dir = Path(tmp)
                (html_dir / fname).write_text(content, encoding="utf-8")
                res = self._run_surface("--layout", "canonical-64", str(html_dir))
                self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                self.assertIn("forbidden stray quotient blockquote", res.stdout)

    def test_canonical_missing_svg_missing_book_text_and_default_layout(self) -> None:
        from unittest import mock

        self.assertEqual(self.surface.default_layout(), "canonical-64")
        with mock.patch("builtins.open", side_effect=OSError("missing")):
            self.assertEqual(self.surface.default_layout(), "legacy-105")

        with tempfile.TemporaryDirectory() as tmp:
            html_dir = Path(tmp)
            no_svg = html_dir / "10-no-svg.html"
            no_svg.write_text("<!doctype html><html><body><h1>Ch 10</h1></body></html>", encoding="utf-8")
            errs_no_svg = self.surface.check_canonical_page(str(no_svg), 10)
            self.assertEqual(errs_no_svg, ["canonical chapter page has no masthead SVG"])
            res_no_svg = self._run_surface("--layout", "canonical-64", str(html_dir))
            self.assertEqual(res_no_svg.returncode, 1)
            self.assertIn("no masthead SVG", res_no_svg.stdout)

            no_book = html_dir / "11-no-book.html"
            no_book.write_text(
                '<figure class="stoch-figure stoch-logo-figure">'
                '<svg aria-label="CH11"><text>CANON</text><text>CH11 · TITLE</text></svg>'
                "</figure>",
                encoding="utf-8",
            )
            errs_no_book = self.surface.check_canonical_page(str(no_book), 11)
            self.assertTrue(any("no visible BOOK" in e for e in errs_no_book), errs_no_book)

            no_ch = html_dir / "12-no-ch.html"
            no_ch.write_text(
                '<svg class="stoch-figure stoch-logo-figure" aria-label="TITLE">'
                "<text>CANON ONLY</text></svg>",
                encoding="utf-8",
            )
            errs_no_ch = self.surface.check_canonical_page(str(no_ch), 12)
            self.assertTrue(any("no CH aria-label" in e for e in errs_no_ch), errs_no_ch)
            self.assertTrue(any("no visible CH label" in e for e in errs_no_ch), errs_no_ch)
            self.assertTrue(any("no visible BOOK" in e for e in errs_no_ch), errs_no_ch)

            fallback_svg = html_dir / "13-fallback-svg.html"
            fallback_svg.write_text(
                '<svg aria-label="BOOK II · CH13"><text>BOOK II</text><text>CH13</text></svg>',
                encoding="utf-8",
            )
            self.assertEqual(self.surface.check_canonical_page(str(fallback_svg), 13), [])

            # Default layout (from reconstruction.toml) without explicit --layout flag
            single_dir = html_dir / "single"
            single_dir.mkdir()
            (single_dir / "26-sample.html").write_text(self._chapter_html("CH26", "CH26"), encoding="utf-8")
            res_default = self._run_surface(str(single_dir))
            self.assertEqual(res_default.returncode, 0, res_default.stdout + res_default.stderr)

    def test_invalid_usage_and_missing_dir_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "does-not-exist")
            cases = (
                (),
                ("--layout",),
                ("--unknown-flag", tmp),
                ("--layout", "unknown-layout", tmp),
                ("--layout", "canonical-64", missing),
            )
            for args in cases:
                with self.subTest(args=args):
                    res = self._run_surface(*args)
                    self.assertEqual(res.returncode, 2, res.stdout + res.stderr)


class TestCheckGraphsDualLayout(unittest.TestCase):
    def _run_graphs(self, repo_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "STOCHOLOGY_REPO_ROOT": str(repo_root)}
        return subprocess.run(
            [sys.executable, str(CHECK_GRAPHS_PATH), *args],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_canonical_appendix_b_only_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            book_src = root / "book-src"
            book_src.mkdir(parents=True)
            shutil.copyfile(REAL_APP_B, book_src / "appendix-b-architecture-verification.md")
            (book_src / "00-preface.md").write_text("# Preface\n\nClean.\n", encoding="utf-8")
            (book_src / "01-opening.md").write_text("# Opening\n\nClean.\n", encoding="utf-8")
            (book_src / "65-epilogue.md").write_text("# Epilogue\n\nClean.\n", encoding="utf-8")

            res = self._run_graphs(root, "--layout", "canonical-64", "--json")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            report = json.loads(res.stdout)
            summary = report["summary"]
            self.assertEqual(summary["status"], "PASS")
            self.assertEqual(summary["layout"], "canonical-64")
            self.assertEqual(summary["meta_quotients"], 5)
            self.assertEqual(summary["meta_configurations"], 35)
            self.assertEqual(summary["quotients"], 35)
            self.assertEqual(summary["configurations"], 245)
            self.assertEqual(summary["total_part_v_configurations"], 280)
            self.assertEqual(summary["endogenous"], 105)
            self.assertEqual(summary["exogenous"], 140)
            self.assertEqual(summary["blocking_count"], 0)

    def test_canonical_stray_quotient_blockquote_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            book_src = root / "book-src"
            book_src.mkdir(parents=True)
            shutil.copyfile(REAL_APP_B, book_src / "appendix-b-architecture-verification.md")
            (book_src / "26-sample.md").write_text("# Sample\n\n> Quotient S6R3 leaked.\n", encoding="utf-8")
            (book_src / "65-epilogue.md").write_text("# Epilogue\n\n> Meta-Quotient S0R1 leaked.\n", encoding="utf-8")

            res = self._run_graphs(root, "--layout", "canonical-64", "--json")
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            report = json.loads(res.stdout)
            self.assertGreaterEqual(report["summary"]["blocking_count"], 2)
            joined = "\n".join(report["blocking"])
            self.assertIn("26-sample.md", joined)
            self.assertIn("65-epilogue.md", joined)


class TestCheckCrossrefsDualLayout(unittest.TestCase):
    def _run_crossrefs(self, repo_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "STOCHOLOGY_REPO_ROOT": str(repo_root)}
        return subprocess.run(
            [sys.executable, str(CHECK_CROSSREFS_PATH), *args],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    @staticmethod
    def _write_crossref_fixture(root: Path, ch64_target: str) -> Path:
        book_src = root / "book-src"
        book_src.mkdir(parents=True, exist_ok=True)
        (book_src / "00-preface.md").write_text("# Preface\n\nOpening.\n", encoding="utf-8")
        (book_src / "06-ch-06.md").write_text(
            "# Chapter 06\n\nBody.\n\n## Bridge\n\nContinue to [Book I Conclusion](book-i-conclusion.md).\n",
            encoding="utf-8",
        )
        (book_src / "book-i-conclusion.md").write_text("# Book I Conclusion\n\nClosing.\n", encoding="utf-8")
        (book_src / "64-ch-64.md").write_text(
            f"# Chapter 64\n\nBody.\n\n## Bridge\n\nContinue to [Next]({ch64_target}).\n",
            encoding="utf-8",
        )
        (book_src / "book-viii-conclusion.md").write_text("# Book VIII Conclusion\n\nClosing.\n", encoding="utf-8")
        (book_src / "65-epilogue.md").write_text("# Epilogue\n\nFinal.\n", encoding="utf-8")
        (book_src / "appendix-b-architecture-verification.md").write_text(
            "# Appendix B\n\nHistorical note mentioning Layer 99.\n",
            encoding="utf-8",
        )
        (book_src / "SUMMARY.md").write_text(
            "\n".join([
                "# Summary",
                "- [Preface](00-preface.md)",
                "- [Chapter 06](06-ch-06.md)",
                "- [Book I Conclusion](book-i-conclusion.md)",
                "- [Chapter 64](64-ch-64.md)",
                "- [Book VIII Conclusion](book-viii-conclusion.md)",
                "- [Epilogue](65-epilogue.md)",
                "- [Appendix B](appendix-b-architecture-verification.md)",
                "",
            ]),
            encoding="utf-8",
        )
        return book_src

    def test_canonical_book_and_epilogue_bridges_and_app_b_exemption_pass(self) -> None:
        for ch64_target in ("65-epilogue.md", "book-viii-conclusion.md"):
            with self.subTest(ch64_target=ch64_target), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_crossref_fixture(root, ch64_target)
                res = self._run_crossrefs(root, "--layout", "canonical-64", "--json")
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                report = json.loads(res.stdout)
                self.assertEqual(report["summary"]["blocking_count"], 0, report["blocking"])
                self.assertEqual(report["summary"]["bridge_handoff_warnings"], 0, report["bridge_issues"])

    def test_canonical_rejects_chapter_66_prose_ref(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            book_src = self._write_crossref_fixture(root, "65-epilogue.md")
            ch06 = book_src / "06-ch-06.md"
            ch06.write_text(
                "See Chapter 66 for more.\n" + ch06.read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            res = self._run_crossrefs(root, "--layout", "canonical-64", "--json")
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            report = json.loads(res.stdout)
            self.assertTrue(
                any(
                    item == "Chapter 66" and "> 65" in reason
                    for item, reason in ((b["token"], b["reason"]) for b in report["blocking"])
                ),
                report["blocking"],
            )

    def test_canonical_rejects_non_app_b_layer_36(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            book_src = self._write_crossref_fixture(root, "65-epilogue.md")
            ch06 = book_src / "06-ch-06.md"
            ch06.write_text(
                "See Layer 36 for more.\n" + ch06.read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            res = self._run_crossrefs(root, "--layout", "canonical-64", "--json")
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            report = json.loads(res.stdout)
            self.assertTrue(
                any(
                    item == "Layer 36" and "outside 1..35" in reason
                    for item, reason in ((b["token"], b["reason"]) for b in report["blocking"])
                ),
                report["blocking"],
            )


class TestPdfCanonical64(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        checks_str = str(CHECKS_DIR)
        if checks_str not in sys.path:
            sys.path.insert(0, checks_str)
        spec = importlib.util.spec_from_file_location("dual_layout_build_pdf", CHECKS_DIR / "build_pdf.py")
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        sys.modules["dual_layout_build_pdf"] = mod
        spec.loader.exec_module(mod)
        cls.bp = mod
        cls.covers = sys.modules["_pdf_covers"]

    def test_publishing_and_chrome_canonical_64_parity(self) -> None:
        pub = _load_toml(CHECKS_DIR / "publishing.toml")
        self.assertEqual(pub["site"]["canonical_expected_edition_file_count"], 104)
        for r in ("i", "ii", "iii", "iv", "v", "vi", "vii"):
            self.assertIn(f"part-{r}", pub["pdf"]["part_styles"])
            self.assertIn(f"part-{r}", self.covers.PART_STYLES)
        for r in ("i", "ii", "iii", "iv", "v", "vi", "vii", "viii"):
            self.assertIn(f"book-{r}", pub["pdf"]["canonical_book_styles"])
            self.assertIn(f"book-{r}", self.covers.PART_STYLES)
        self.assertIn("epilogue", self.covers.PART_STYLES)

        chrome_raw = (CHECKS_DIR / "chrome-en.toml").read_text(encoding="utf-8")
        self.assertNotIn("2.0", chrome_raw)
        self.assertNotIn("second edition", chrome_raw.lower())
        self.assertNotRegex(chrome_raw, r"\bT[08]\b")
        chrome = tomllib.loads(chrome_raw)
        self.assertEqual(chrome["toc"]["book_badge_fmt"], "BOOK {roman}")
        self.assertEqual(chrome["part_divider"]["book_eyebrow_fmt"], "BOOK {roman}")
        self.assertEqual(chrome["part_divider"]["epilogue_eyebrow"], "EPILOGUE")
        self.assertEqual(chrome["back_cover"]["orders_label"], "280 ATLAS")

        import re
        html_blob = chrome["presentation"]["paths_intro_html"] + " " + " ".join(chrome["presentation"]["paths_items_html"])
        slugs = re.findall(r'#doc-([a-z0-9-]+)', html_blob)
        self.assertGreaterEqual(len(slugs), 10)
        for slug in slugs:
            self.assertTrue((ROOT / "book-src" / f"{slug}.md").is_file(), f"Missing book-src/{slug}.md for #doc-{slug}")

    def test_classify_part_key_canonical_and_legacy(self) -> None:
        cpk = self.bp._classify_part_key
        self.assertEqual(cpk("Book I — Anatomy", ["book-i-introduction", "01-a", "06-b", "book-i-conclusion"]), "book-i")
        self.assertEqual(cpk("Book II — Terrain", ["07-a", "14-b"]), "book-ii")
        self.assertEqual(cpk("Book III — Fog", ["15-a", "22-b"]), "book-iii")
        self.assertEqual(cpk("Book IV — Initiative", ["book-iv-introduction", "23-a", "30-b"]), "book-iv")
        self.assertEqual(cpk("Livro IV — Iniciativa", ["23-a", "30-b"]), "book-iv")
        self.assertEqual(cpk("Book V — Institutions", ["31-a", "38-b"]), "book-v")
        self.assertEqual(cpk("Book VI — Arenas", ["39-a", "50-b"]), "book-vi")
        self.assertEqual(cpk("Book VII — Trajectory", ["51-a", "57-b"]), "book-vii")
        self.assertEqual(cpk("Book VIII — Superposed", ["58-a", "64-b"]), "book-viii")
        self.assertEqual(cpk("Epilogue", ["65-epilogue"]), "epilogue")
        self.assertEqual(cpk("Appendices", ["appendix-a-mathematics"]), "appendices")
        # Legacy-105 non-regression
        self.assertEqual(cpk("Part I — Uncertainty", ["part-i-introduction", "01-a", "08-b"]), "part-i")
        self.assertEqual(cpk("Part II — Bases", ["09-a", "26-b"]), "part-ii")
        self.assertEqual(cpk("Part III — Judgment", ["27-a", "41-b"]), "part-iii")
        self.assertEqual(cpk("Part IV — Framework", ["42-a", "50-b"]), "part-iv")
        self.assertEqual(cpk("Part V — Multilayer", ["51-s0-r1", "56-l01", "90-l35"]), "part-v")
        self.assertEqual(cpk("Part VI — Trajectory", ["91-t1", "97-t7"]), "part-vi")
        self.assertEqual(cpk("Part VII — Superposed", ["98-a", "104-b"]), "part-vii")

    def test_parse_summary_and_ruler_plan_real_canonical_64(self) -> None:
        parts, spine = self.bp.parse_summary(str(ROOT / "book-src" / "SUMMARY.md"))
        self.assertEqual(
            [p.key for p in parts],
            [
                "front",
                "book-i",
                "book-ii",
                "book-iii",
                "book-iv",
                "book-v",
                "book-vi",
                "book-vii",
                "book-viii",
                "epilogue",
                "appendices",
            ],
        )
        self.assertEqual(len(spine), 89)
        self.assertEqual(spine[0].slug, "00-preface")
        self.assertEqual(spine[-8].slug, "65-epilogue")
        self.assertEqual(spine[-7].slug, "appendix-a-mathematics")

        # Synthetic pagination: 1 page per divider/entry plus front matter & back cover
        dest_pages: dict[str, int] = {"front-epigraph": 4, "front-presentation": 6}
        cur = 8
        seen: set[str] = set()
        for entry in spine:
            if entry.part_key != "front" and entry.part_key not in seen:
                seen.add(entry.part_key)
                dest_pages[f"part-{entry.part_key}"] = cur
                cur += 1
            dest_pages[f"doc-{entry.slug}"] = cur
            cur += 1
        total_pages = cur + 1  # closing plate + back cover
        excluded, chap_idx, book_idx = self.bp.compute_pdf_ruler_plan(dest_pages, total_pages, parts, spine)
        for p in parts:
            if p.key != "front":
                self.assertIn(dest_pages[f"part-{p.key}"], excluded)
        self.assertIn(dest_pages["doc-00-preface"], book_idx)
        self.assertIn(dest_pages["doc-65-epilogue"], book_idx)
        self.assertNotIn(dest_pages["doc-appendix-a-mathematics"], book_idx)
        self.assertIn(dest_pages["doc-65-epilogue"], chap_idx)

        toc_html = self.bp.build_toc_html(parts, page_numbers=dest_pages)
        self.assertIn("BOOK IV", toc_html)
        self.assertIn("EPILOGUE", toc_html)
        self.assertIn(">51<", toc_html)
        self.assertIn(">58<", toc_html)
        self.assertIn(">65<", toc_html)
        self.assertNotIn(">M01<", toc_html)
        self.assertNotIn(">L01<", toc_html)

    def test_extract_chapter_meta_canonical_and_legacy_no_collision(self) -> None:
        Node = self.bp.Node
        TocEntry = self.bp.TocEntry
        ecm = self.bp.extract_chapter_meta

        m_b4_i = ecm(TocEntry("Book IV — Introduction", "book-iv-introduction", "book-iv-introduction.html", "book-iv", "Book IV"), Node("article"))
        self.assertEqual(m_b4_i.kind, "part-intro")
        self.assertEqual(m_b4_i.folio_label, "BOOK IV · INTRODUCTION")
        self.assertEqual(m_b4_i.accent, "#0f766e")
        self.assertEqual(m_b4_i.pills, [("BOOK OPENING", False)])

        m_b4_c = ecm(TocEntry("Book IV — Conclusion", "book-iv-conclusion", "book-iv-conclusion.html", "book-iv", "Book IV"), Node("article"))
        self.assertEqual(m_b4_c.kind, "part-conclusion")
        self.assertEqual(m_b4_c.folio_label, "BOOK IV · CONCLUSION")

        m_51 = ecm(TocEntry("Posture Before the Bowstring Draws", "51-posture-before-the-bowstring-draws", "51-posture-before-the-bowstring-draws.html", "book-vii", "Book VII"), Node("article"))
        self.assertEqual(m_51.kind, "station-laminar")
        self.assertEqual(m_51.station_mode, "laminar")
        self.assertEqual(m_51.active_sites, frozenset({"T1"}))

        m_58 = ecm(TocEntry("Fracturing the Frame Before the Seal", "58-fracturing-the-frame-before-the-seal", "58-fracturing-the-frame-before-the-seal.html", "book-viii", "Book VIII"), Node("article"))
        self.assertEqual(m_58.kind, "station-superposed")
        self.assertEqual(m_58.station_mode, "superposed")
        self.assertEqual(m_58.active_sites, frozenset({f"T{i}" for i in range(1, 8)}))

        m_24 = ecm(TocEntry("Kairós and Tempo", "24-kairos-tempo", "24-kairos-tempo.html", "book-iv", "Book IV"), Node("article"))
        self.assertEqual(m_24.kind, "chapter")
        self.assertEqual(m_24.pills, [("BOOK IV", False)])

        m_ep = ecm(TocEntry("Epilogue — The Archer's Oath", "65-epilogue", "65-epilogue.html", "epilogue", "Epilogue"), Node("article"))
        self.assertEqual(m_ep.kind, "epilogue")
        self.assertEqual(m_ep.folio_label, "EPILOGUE · 65")
        self.assertEqual(m_ep.pills, [("EPILOGUE", False)])

        # Legacy-105 51..55 / 56..90 remain Part V orders
        m_leg_51 = ecm(TocEntry("Layer M01", "51-s0-r1", "51-s0-r1.html", "part-v", "Part V"), Node("article"))
        self.assertEqual(m_leg_51.kind, "layer")
        self.assertIn("S0R1", m_leg_51.folio_label)
        m_leg_56 = ecm(TocEntry("Layer 1: Sample", "56-sample", "56-sample.html", "part-v", "Part V"), Node("article"))
        self.assertEqual(m_leg_56.kind, "layer")
        self.assertIn("L01", m_leg_56.folio_label)

        self.assertEqual(self.covers._entry_toc_code(TocEntry("M01", "51-s0-r1", "51-s0-r1.html", "part-v", "Part V")), "M01")
        self.assertEqual(self.covers._entry_toc_code(TocEntry("L01", "56-sample", "56-sample.html", "part-v", "Part V")), "L01")
        self.assertEqual(self.covers._entry_toc_code(TocEntry("Ch 51", "51-posture", "51-posture.html", "book-vii", "Book VII")), "51")
        self.assertEqual(self.covers._entry_toc_code(TocEntry("Ch 58", "58-fracturing", "58-fracturing.html", "book-viii", "Book VIII")), "58")
        self.assertEqual(self.covers._entry_toc_code(TocEntry("Epilogue", "65-epilogue", "65-epilogue.html", "epilogue", "Epilogue")), "65")

    def test_plates_dividers_strip_prefix_and_inline_plate_dedup(self) -> None:
        self.assertEqual(self.covers.PART_ART_PLATES["book-iv"], "book-iv-plate.jpg")
        for r in ("i", "ii", "iii", "iv", "v", "vi", "vii"):
            self.assertIn(f"part-{r}", self.covers.PART_ART_PLATES)
        for r in ("i", "ii", "iii", "iv", "v", "vi", "vii", "viii"):
            self.assertIn(f"book-{r}", self.covers.PART_ART_PLATES)
        self.assertIn("book-iv-plate.jpg", self.covers._PLATE_FILTER_KIND)

        self.assertEqual(self.covers._strip_part_prefix("Book IV — Initiative", "book-iv"), "Initiative")
        self.assertEqual(self.covers._strip_part_prefix("Livro IV - Iniciativa", "book-iv"), "Iniciativa")
        self.assertEqual(self.covers._strip_part_prefix("Libro IV - Iniciativa", "book-iv"), "Iniciativa")
        self.assertEqual(self.covers._strip_part_prefix("Livre IV - Initiative", "book-iv"), "Initiative")
        self.assertEqual(self.covers._strip_part_prefix("Buch IV - Initiative", "book-iv"), "Initiative")
        self.assertEqual(self.covers._strip_part_prefix("Boek IV - Inisiatief", "book-iv"), "Inisiatief")
        self.assertEqual(self.covers._strip_part_prefix("Книга IV - Инициатива", "book-iv"), "Инициатива")
        self.assertEqual(self.covers._strip_part_prefix("الكتاب الرابع - المبادرة", "book-iv"), "المبادرة")
        self.assertEqual(self.covers._strip_part_prefix("第四卷 主动之艺", "book-iv"), "主动之艺")
        self.assertEqual(self.covers._strip_part_prefix("पुस्तक IV पहल", "book-iv"), "पहल")

        TocPart = self.bp.TocPart
        TocSubgroup = self.bp.TocSubgroup
        TocEntry = self.bp.TocEntry
        div_b4 = self.covers.build_part_divider_html(
            TocPart("Book IV — The Art of Initiative", "book-iv", [TocSubgroup(None, [TocEntry("Intro", "book-iv-introduction", "book-iv-introduction.html", "book-iv", "Book IV")])])
        )
        self.assertIn("BOOK IV", div_b4)
        self.assertIn("rotate(45", div_b4)
        div_ep = self.covers.build_part_divider_html(
            TocPart("Epilogue", "epilogue", [TocSubgroup(None, [TocEntry("Epilogue", "65-epilogue", "65-epilogue.html", "epilogue", "Epilogue")])])
        )
        self.assertIn("EPILOGUE", div_ep)
        self.assertIn("<ellipse", div_ep)

        # Inline <figure class="stoch-art-plate ..."> is stripped to prevent PDF duplication
        parser = self.bp.MainHTMLParser("book-i-introduction", [0])
        parser.feed(
            '<h1>Book I</h1>'
            '<figure class="stoch-art-plate stoch-art-plate--hero"><img src="plates/part-i-plate.jpg" alt="p"></figure>'
            '<p>Kept body.</p>'
        )
        parser.close()
        rendered = self.bp.render_node(parser.root)
        self.assertNotIn("part-i-plate.jpg", rendered)
        self.assertIn("Kept body.", rendered)

    def test_pdf_tex_additional_canonical_commands(self) -> None:
        samples = [
            (r"\oint_C f\,ds", "∮"),
            (r"\bigvee_{i=1}^n p_i", "⋁"),
            (r"\dfrac{a}{b}", 'displaystyle="true"'),
            (r"\mathtt{ok}", 'mathvariant="monospace"'),
            (r"\left\{ x \middle| x > 0 \right\}", 'stretchy="true"'),
            (r"A \nvdash B", "⊬"),
            (r"X \hookrightarrow Y", "↪"),
            (r"A \sqcup B", "⊔"),
            (r"x \longmapsto y", "⟼"),
        ]
        for tex, expected in samples:
            with self.subTest(tex=tex):
                rendered = self.bp.render_node(self.bp.TexParser(tex).parse())
                self.assertIn(expected, rendered)

    def test_validate_pdf_decodes_pdf15_objstm_and_xref_stream(self) -> None:
        import zlib

        # Build a synthetic PDF 1.5 with /ObjStm (objs 1,2,3,4) and PNG-Up predicted /XRef stream (obj 6)
        obj1 = b"<< /Type /Catalog /Pages 2 0 R >>"
        obj2 = b"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>"
        obj3 = b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 454 652] >>"
        obj4 = b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 454 652] >>"
        bodies = [(1, obj1), (2, obj2), (3, obj3), (4, obj4)]
        hdr_parts: list[bytes] = []
        payload = bytearray()
        for oid, body in bodies:
            hdr_parts.append(f"{oid} {len(payload)} ".encode("ascii"))
            payload.extend(body + b"\n")
        hdr = b"".join(hdr_parts)
        objstm_raw = zlib.compress(hdr + bytes(payload))

        buf = bytearray(b"%PDF-1.5\n%\xe2\xe3\xcf\xd3\n")
        off_stm = len(buf)
        buf.extend(
            f"5 0 obj\n<< /Type /ObjStm /N 4 /First {len(hdr)} /Filter /FlateDecode /Length {len(objstm_raw)} >>\nstream\n".encode("ascii")
            + objstm_raw
            + b"\nendstream\nendobj\n"
        )
        # Pad with comment bytes so file exceeds validate_pdf's 200 KiB floor
        buf.extend(b"%" + b"x" * 205_000 + b"\n")
        off_xref = len(buf)
        # W = [1, 4, 2] (7 bytes/entry), entries for objs 0..6
        rows = [
            b"\x00" + (0).to_bytes(4, "big") + (65535).to_bytes(2, "big"),
            b"\x02" + (5).to_bytes(4, "big") + (0).to_bytes(2, "big"),
            b"\x02" + (5).to_bytes(4, "big") + (1).to_bytes(2, "big"),
            b"\x02" + (5).to_bytes(4, "big") + (2).to_bytes(2, "big"),
            b"\x02" + (5).to_bytes(4, "big") + (3).to_bytes(2, "big"),
            b"\x01" + off_stm.to_bytes(4, "big") + (0).to_bytes(2, "big"),
            b"\x01" + off_xref.to_bytes(4, "big") + (0).to_bytes(2, "big"),
        ]
        # Apply PNG Up predictor (type 2) to verify predictor decoding too
        pred_raw = bytearray()
        prev = bytes(7)
        for row in rows:
            pred_raw.append(2)
            pred_raw.extend(((a - b) & 0xFF) for a, b in zip(row, prev))
            prev = row
        xref_raw = zlib.compress(bytes(pred_raw))
        buf.extend(
            f"6 0 obj\n<< /Type /XRef /Size 7 /Root 1 0 R /W [1 4 2] /Filter /FlateDecode /DecodeParms << /Predictor 12 /Columns 7 >> /Length {len(xref_raw)} >>\nstream\n".encode("ascii")
            + xref_raw
            + b"\nendstream\nendobj\n"
            + f"startxref\n{off_xref}\n%%EOF\n".encode("ascii")
        )
        with tempfile.TemporaryDirectory() as tmp:
            pdf_path = Path(tmp) / "compacted.pdf"
            pdf_path.write_bytes(bytes(buf))
            pages, _ = self.bp.validate_pdf(str(pdf_path), 2)
            self.assertEqual(pages, 2)

        real_pdf = ROOT / "target" / "pdf" / "stochology-en.pdf"
        if real_pdf.is_file():
            real_pages, _ = self.bp.validate_pdf(str(real_pdf), 1)
            try:
                import pymupdf

                doc = pymupdf.open(str(real_pdf))
                try:
                    self.assertEqual(real_pages, doc.page_count)
                finally:
                    doc.close()
            except ImportError:
                self.assertGreaterEqual(real_pages, 1000)


if __name__ == "__main__":
    unittest.main()
