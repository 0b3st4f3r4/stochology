#!/usr/bin/env python3
"""Deterministic offline unit tests targeting >=90% coverage across core Python modules."""
from __future__ import annotations

import argparse
import datetime as dt
import decimal
import http.client
import importlib.util
import io
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import types
import unittest
import urllib.error
import urllib.request
import uuid
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import duckdb

ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = ROOT / "tools"
SCRIPTS_DIR = ROOT / ".agents" / "scripts"
CHECKS_DIR = ROOT / ".github" / "checks"

for _p in (str(TOOLS_DIR), str(SCRIPTS_DIR), str(CHECKS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _load(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class TestCommonHelpersCoverage(unittest.TestCase):
    def test_strip_resolve_require_and_emit(self) -> None:
        common = _load("cov_scripts_common", SCRIPTS_DIR / "_common.py")
        sample = "prose\n```\ncode\nline\n```\n<figure>\nsvg\n</figure>\nafter"
        stripped = common.strip_non_prose(sample)
        self.assertEqual(stripped.count("\n"), sample.count("\n"))
        self.assertNotIn("code", stripped)
        self.assertNotIn("svg", stripped)

        self.assertGreater(len(common.resolve_files(None)), 50)
        self.assertEqual(len(common.resolve_files("00")), 1)
        self.assertEqual(len(common.resolve_files("book-src/00-preface.md")), 1)
        self.assertGreaterEqual(len(common.resolve_files("preface")), 1)
        with self.assertRaises(FileNotFoundError):
            common.resolve_files("definitely_missing_chapter_xyz_123")

        common.require(True, "ok")
        with self.assertRaises(AssertionError):
            common.require(False, "boom")

        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = Path(tmpdir) / "nested" / "report.txt"
            buf = io.StringIO()
            with mock.patch("sys.stdout", buf):
                common.emit_report("hello\n", out_file, also_stdout=True)
                common.emit_report("world\n", None)
            self.assertEqual(out_file.read_text(encoding="utf-8"), "hello\n")
            self.assertEqual(buf.getvalue(), "hello\nworld\n")

        parser = argparse.ArgumentParser()
        common.add_report_args(parser)
        args = parser.parse_args(["--json", "--markdown"])
        self.assertTrue(args.json)
        self.assertTrue(args.markdown)

        buf2 = io.StringIO()
        with mock.patch("sys.stdout", buf2):
            rc_ok = common.emit_cli_report(
                {"summary": {"blocking_count": 0}},
                lambda r: "md-ok\n",
                None,
                as_json=True,
            )
            rc_fail = common.emit_cli_report(
                {"summary": {"blocking_count": 2}},
                lambda r: "md-fail\n",
                None,
                as_json=False,
            )
        self.assertEqual(rc_ok, 0)
        self.assertEqual(rc_fail, 1)
        self.assertIn('"blocking_count": 0', buf2.getvalue())
        self.assertIn("md-fail", buf2.getvalue())


class TestSurfaceAndReproAotCoverage(unittest.TestCase):
    def test_surface_check_page_and_main(self) -> None:
        surface = _load("cov_surface", CHECKS_DIR / "surface.py")
        self.assertEqual(surface.chapter_from_filename("56-s1-r1-foo.html"), 56)
        self.assertEqual(surface.chapter_from_filename("51-s0-r1-foo.html"), 51)
        self.assertIsNone(surface.chapter_from_filename("01-foo.html"))

        good_html = (
            "<blockquote>Quotient S1R1 of Part V · Stratum I (T5*) · Chapter 56 · "
            "Regime R1 · Signatures (1,0,0) · Fiber 12 triples (4 endogenous, 8 exogenous)</blockquote>"
            '<svg aria-label="Stochology Quotient S1R1 (CH56 · T5* · R1 · 12 triples)">'
            "<text>PART V · STRATUM S1 · QUOTIENT S1R1</text>"
            "<text>CH56 · T5* · R1 · 12 TRIPLES</text></svg>"
        )
        meta_html = (
            "<blockquote>Meta-Quotient S0R1 of Part V · Stratum 0 (Δ) · Chapter 51 · "
            "Regime Trans-Triadic Keystone · Signatures (1, 1, 1) · Fiber 12 stratum-triples (3 end-to-end, 0 contiguous)</blockquote>"
            '<svg aria-label="Stochology Meta-Quotient S0R1 (CH51 · Δ · R1 · 12 stratum-triples)">'
            "<text>PART V · STRATUM S0 · META-QUOTIENT S0R1</text>"
            "<text>CH51 · Δ · R1 · 12 STRATUM-TRIPLES</text></svg>"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "01-intro.html").write_text("<p>plain</p>", encoding="utf-8")
            (root / "51-s0-r1-meta.html").write_text(meta_html, encoding="utf-8")
            (root / "56-s1-r1-good.html").write_text(good_html, encoding="utf-8")
            self.assertEqual(surface.check_page(str(root / "01-intro.html"), 1), [])
            self.assertEqual(surface.check_page(str(root / "51-s0-r1-meta.html"), 51), [])
            self.assertEqual(surface.check_page(str(root / "56-s1-r1-good.html"), None), [])
            self.assertEqual(surface.check_page(str(root / "56-s1-r1-good.html"), 56), [])

            # Meta-Quotient S0R1 negative branches (in separate subdir so root stays clean for legacy-105 main() pass check)
            meta_neg = root / "meta_neg"
            meta_neg.mkdir()
            meta_bq = meta_html.split("<svg")[0]
            self.assertTrue(
                any("blockquote declares Chapter 51, page is 52" in e for e in surface.check_page(str(root / "51-s0-r1-meta.html"), 52))
            )
            meta_no_svg = meta_neg / "51-s0-r1-nosvg.html"
            meta_no_svg.write_text(meta_bq, encoding="utf-8")
            self.assertTrue(
                any("without a masthead SVG" in e for e in surface.check_page(str(meta_no_svg), 51))
            )
            meta_bad_svg = meta_neg / "51-s0-r1-badsvg.html"
            meta_bad_svg.write_text(
                meta_bq + '<svg aria-label="other">Stochology Meta-Quotient</svg>',
                encoding="utf-8",
            )
            self.assertEqual(len(surface.check_page(str(meta_bad_svg), 51)), 3)

            meta_mismatch = meta_neg / "51-s0-r1-mismatch.html"
            meta_mismatch.write_text(
                meta_bq
                + '<svg aria-label="Stochology Meta-Quotient S0R2 (CH52 · Δ · R2 · 9 stratum-triples)">'
                + "<text>PART V · STRATUM S0 · META-QUOTIENT S0R2</text>"
                + "<text>CH52 · Δ · R2 · 9 STRATUM-TRIPLES</text></svg>",
                encoding="utf-8",
            )
            meta_errs = surface.check_page(str(meta_mismatch), 51)
            self.assertEqual(len(meta_errs), 4, meta_errs)

            meta_stratum_mismatch = meta_neg / "51-s0-r1-stratum.html"
            meta_stratum_mismatch.write_text(
                meta_bq
                + '<svg aria-label="Stochology Meta-Quotient S0R1 (CH51 · Δ · R1 · 12 stratum-triples)">'
                + "<text>PART V · STRATUM S1 · META-QUOTIENT S0R1</text>"
                + "<text>CH51 · Δ · R1 · 12 STRATUM-TRIPLES</text></svg>",
                encoding="utf-8",
            )
            self.assertTrue(
                any(
                    "no visible meta-quotient label" in e
                    for e in surface.check_page(str(meta_stratum_mismatch), 51)
                )
            )

            # Run legacy-105 main() on a clean subdir without meta_neg
            clean_dir = root / "clean_legacy"
            clean_dir.mkdir()
            (clean_dir / "01-intro.html").write_text("<p>plain</p>", encoding="utf-8")
            (clean_dir / "51-s0-r1-meta.html").write_text(meta_html, encoding="utf-8")
            (clean_dir / "56-s1-r1-good.html").write_text(good_html, encoding="utf-8")

            # Duplicate and mixed blockquotes report explicit errors
            dup = root / "dup.html"
            dup.write_text(good_html + good_html, encoding="utf-8")
            self.assertTrue(any("2 Quotient blockquotes" in e for e in surface.check_page(str(dup), 56)))
            dup_meta = root / "dup_meta.html"
            dup_meta.write_text(meta_html + meta_html, encoding="utf-8")
            self.assertTrue(any("2 Meta-Quotient blockquotes" in e for e in surface.check_page(str(dup_meta), 51)))
            mixed_bq = root / "mixed_bq.html"
            mixed_bq.write_text(meta_html + good_html, encoding="utf-8")
            self.assertTrue(any("mixes Meta-Quotient and Quotient" in e for e in surface.check_page(str(mixed_bq), 56)))

            # Chapter mismatch against filename
            self.assertTrue(surface.check_page(str(root / "56-s1-r1-good.html"), 57))

            # Missing masthead SVG
            no_svg = root / "no_svg.html"
            no_svg.write_text(good_html.split("<svg")[0], encoding="utf-8")
            self.assertTrue(surface.check_page(str(no_svg), 56))

            # Masthead missing inner labels
            bad_svg = root / "bad_svg.html"
            bad_svg.write_text(
                good_html.split("<svg")[0] + '<svg aria-label="other">Stochology Quotient</svg>',
                encoding="utf-8",
            )
            self.assertEqual(len(surface.check_page(str(bad_svg), 56)), 3)

            # Label mismatches in masthead
            mismatch = root / "mismatch.html"
            mismatch.write_text(
                "<blockquote>Quotient S1R1 of Part V · Stratum I (T5*) · Chapter 56 · "
                "Regime R1 · Signatures (1,0,0) · Fiber 12 triples (4 endogenous, 8 exogenous)</blockquote>"
                '<svg aria-label="Stochology Quotient S1R2 (CH57 · T1* · R2 · 9 triples)">'
                "<text>PART V · STRATUM S2 · QUOTIENT S1R2</text>"
                "<text>CH57 · T1* · R2 · 9 TRIPLES</text></svg>",
                encoding="utf-8",
            )
            self.assertEqual(len(surface.check_page(str(mismatch), 56)), 6)

            self.assertEqual(surface.main(["surface.py"]), 2)
            self.assertEqual(surface.main(["surface.py", str(root / "missing")]), 2)
            self.assertEqual(surface.main(["surface.py", "--layout", "legacy-105", str(clean_dir)]), 0)

            (clean_dir / "57-s1-r2-bad.html").write_text(no_svg.read_text(encoding="utf-8"), encoding="utf-8")
            self.assertEqual(surface.main(["surface.py", "--layout", "legacy-105", str(clean_dir)]), 1)

    def test_repro_aot_paths(self) -> None:
        repro = _load("cov_repro_aot", CHECKS_DIR / "repro_aot.py")
        self.assertEqual(repro.parse_kv("a=1 b=two ignored"), {"a": "1", "b": "two"})
        repro.check_static_regime_iiib_independence()

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            with mock.patch.object(repro, "ROOT", tmp_root):
                with self.assertRaises(RuntimeError):
                    repro.check_static_regime_iiib_independence()

                src_dir = tmp_root / "crates" / "host-workspace" / "stoch-host" / "src"
                src_dir.mkdir(parents=True)
                (src_dir / "emergency.rs").write_text("fn ok() {}", encoding="utf-8")
                (src_dir / "metrics.rs").write_text("fn ok() {}", encoding="utf-8")
                with self.assertRaises(RuntimeError):
                    repro.check_static_regime_iiib_independence()

                (src_dir / "emergency.rs").write_text(
                    f"fn ok() {{ step(); {repro.FORBIDDEN_EMERGENCY_TOKENS[0]} }}",
                    encoding="utf-8",
                )
                with self.assertRaises(RuntimeError):
                    repro.check_static_regime_iiib_independence()

            fake_bin = tmp_root / "target" / "host-workspace" / "release" / "stoch_aot_repro"
            with mock.patch.object(repro, "ROOT", tmp_root):
                with mock.patch.object(
                    repro.wasm_gates,
                    "run_cargo",
                    return_value=subprocess.CompletedProcess(["cargo"], 1, "out", "err"),
                ):
                    with self.assertRaises(RuntimeError):
                        repro.build_aot_repro_binary(tmp_root)

                with mock.patch.object(
                    repro.wasm_gates,
                    "run_cargo",
                    return_value=subprocess.CompletedProcess(["cargo"], 0, "", ""),
                ):
                    with self.assertRaises(RuntimeError):
                        repro.build_aot_repro_binary(tmp_root)
                    fake_bin.parent.mkdir(parents=True, exist_ok=True)
                    fake_bin.write_text("bin", encoding="utf-8")
                    self.assertEqual(repro.build_aot_repro_binary(tmp_root), fake_bin)

            with mock.patch.object(
                subprocess,
                "run",
                return_value=subprocess.CompletedProcess(["aot"], 1, "bad", "err"),
            ):
                with self.assertRaises(RuntimeError):
                    repro.run_aot_precompile(fake_bin, tmp_root / "w", tmp_root / "o", "x86_64", {})

            def _fake_precompile(_bin, _wasm, out_path: Path, _target: str, _env):
                out_path.write_bytes(b"cwasm-identical")
                return {"cwasm_blake3": "abc123"}

            wasm_a = tmp_root / "a.wasm"
            wasm_b = tmp_root / "b.wasm"
            wasm_a.write_bytes(b"same-wasm")
            wasm_b.write_bytes(b"same-wasm")
            with (
                mock.patch.object(repro, "check_static_regime_iiib_independence"),
                mock.patch.object(repro, "build_aot_repro_binary", return_value=fake_bin),
                mock.patch.object(repro.wasm_gates, "clone_tree", side_effect=lambda _r, dst: dst),
                mock.patch.object(repro.wasm_gates, "build", side_effect=[wasm_a, wasm_b]),
                mock.patch.object(repro, "run_aot_precompile", side_effect=_fake_precompile),
                mock.patch.object(repro.shutil, "which", return_value="/usr/bin/b3sum"),
                mock.patch.object(repro.subprocess, "check_output", return_value="abc123  file\n"),
            ):
                self.assertEqual(repro.main(), 0)

            wasm_b.write_bytes(b"diff-wasm")
            with (
                mock.patch.object(repro, "check_static_regime_iiib_independence"),
                mock.patch.object(repro, "build_aot_repro_binary", return_value=fake_bin),
                mock.patch.object(repro.wasm_gates, "clone_tree", side_effect=lambda _r, dst: dst),
                mock.patch.object(repro.wasm_gates, "build", side_effect=[wasm_a, wasm_b]),
            ):
                with self.assertRaises(RuntimeError):
                    repro.main()

            wasm_b.write_bytes(b"same-wasm")
            with (
                mock.patch.object(repro, "check_static_regime_iiib_independence"),
                mock.patch.object(repro, "build_aot_repro_binary", return_value=fake_bin),
                mock.patch.object(repro.wasm_gates, "clone_tree", side_effect=lambda _r, dst: dst),
                mock.patch.object(repro.wasm_gates, "build", side_effect=[wasm_a, wasm_b]),
                mock.patch.object(
                    repro,
                    "run_aot_precompile",
                    side_effect=[
                        {"cwasm_blake3": "aaa"},
                        {"cwasm_blake3": "bbb"},
                    ],
                ),
            ):
                with mock.patch.object(repro, "sha256_file", side_effect=["hwasm", "h1", "h2"]):
                    with self.assertRaises(RuntimeError):
                        repro.main()


class TestSecurityAuditDeepCoverage(unittest.TestCase):
    def test_security_audit_walk_sync_errors_and_main(self) -> None:
        sa = _load("cov_security_audit", CHECKS_DIR / "security_audit.py")
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            with mock.patch.object(sa, "ROOT", tmp_root):
                # Fallback os.walk when git ls-files returns non-zero
                (tmp_root / "target").mkdir()
                (tmp_root / "target" / "Cargo.lock").write_text("", encoding="utf-8")
                (tmp_root / "Cargo.lock").write_text('[[package]]\nname="app"\nversion="0.1.0"\n', encoding="utf-8")
                with mock.patch.object(
                    sa.subprocess,
                    "run",
                    return_value=subprocess.CompletedProcess(["git"], 128, "", "not git"),
                ):
                    found = sa.discover_lockfiles(tmp_root)
                    self.assertEqual(found, [(tmp_root / "Cargo.lock").resolve()])

                # No lockfiles raises RuntimeError
                empty_dir = tmp_root / "empty"
                empty_dir.mkdir()
                with mock.patch.object(
                    sa.subprocess,
                    "run",
                    return_value=subprocess.CompletedProcess(["git"], 128, "", ""),
                ):
                    with self.assertRaises(RuntimeError):
                        sa.discover_lockfiles(empty_dir)

                # Missing sibling Cargo.toml raises RuntimeError
                orphan_lock = tmp_root / "sub" / "Cargo.lock"
                orphan_lock.parent.mkdir()
                orphan_lock.write_text("", encoding="utf-8")
                with self.assertRaises(RuntimeError):
                    sa.collect_manifest_paths(orphan_lock)

                # Workspace inheritance, target deps, missing/mismatched/edge-sync errors
                ws_toml = tmp_root / "Cargo.toml"
                ws_toml.write_text(
                    '[workspace]\nmembers = ["m1"]\n[workspace.dependencies]\n'
                    'dep_str = "1.0"\ndep_tbl = { package = "dep-real", version = "^2.0" }\n',
                    encoding="utf-8",
                )
                m1_dir = tmp_root / "m1"
                m1_dir.mkdir()
                (m1_dir / "Cargo.toml").write_text(
                    '[package]\nname = "m1"\nversion = "0.1.0"\n[dependencies]\n'
                    'dep_str = { workspace = true }\ndep_tbl = { workspace = true }\n'
                    '[target."cfg(unix)".dependencies]\nextra = "1.0"\n',
                    encoding="utf-8",
                )
                lock_path = tmp_root / "Cargo.lock"
                lock_path.write_text(
                    '[[package]]\nname = "m1"\ndependencies = ["dep_str 1.2.0", "stale 0.1.0"]\n'
                    '[[package]]\nname = "dep_str"\nversion = "1.2.0"\nsource = "registry"\n'
                    '[[package]]\nname = "dep-real"\nversion = "1.5.0"\nsource = "registry"\n',
                    encoding="utf-8",
                )
                with self.assertRaises(RuntimeError) as ctx:
                    sa.check_manifest_lock_sync(lock_path)
                msg = str(ctx.exception)
                self.assertIn("dep-real", msg)
                self.assertIn("extra", msg)
                self.assertIn("stale", msg)

                # Missing package in lockfile branch
                lock_path.write_text("", encoding="utf-8")
                with self.assertRaises(RuntimeError) as ctx2:
                    sa.check_manifest_lock_sync(lock_path)
                self.assertIn("missing from", str(ctx2.exception))

        # Empty clause returns True; malformed version raises ValueError
        self.assertTrue(sa.satisfies_clause((1, 0, 0), ""))
        with self.assertRaises(ValueError):
            sa.satisfies_clause((1, 0, 0), "1.2.3.4")

        # resolve_cargo_audit_cmd branches
        with mock.patch.object(sa.shutil, "which", return_value="/bin/cargo-audit"):
            self.assertEqual(sa.resolve_cargo_audit_cmd(), ["/bin/cargo-audit", "audit"])
        with (
            mock.patch.object(sa.shutil, "which", side_effect=[None, "/bin/cargo"]),
            mock.patch.object(sa.subprocess, "run", return_value=subprocess.CompletedProcess(["cargo"], 0)),
        ):
            self.assertEqual(sa.resolve_cargo_audit_cmd(), ["/bin/cargo", "audit"])
        with mock.patch.object(sa.shutil, "which", return_value=None):
            with self.assertRaises(RuntimeError):
                sa.resolve_cargo_audit_cmd()

        with tempfile.TemporaryDirectory() as tmpdir:
            custom_cargo = Path(tmpdir) / "custom-cargo"
            with mock.patch.dict(os.environ, {"CARGO_HOME": str(custom_cargo)}):
                self.assertEqual(sa.local_advisory_db_dir(), custom_cargo / "advisory-db")

        buf_out = io.StringIO()
        buf_err = io.StringIO()
        with mock.patch("sys.stdout", buf_out), mock.patch("sys.stderr", buf_err):
            sa.emit_process_output(subprocess.CompletedProcess(["x"], 1, "hello", "err\n"))
        self.assertEqual(buf_out.getvalue(), "hello\n")
        self.assertEqual(buf_err.getvalue(), "err\n")

        with mock.patch.object(sa.subprocess, "run", return_value=subprocess.CompletedProcess(["ca"], 0)) as m_run:
            sa.run_cargo_audit(["cargo", "audit"], ROOT / "Cargo.lock", fetch=False, stale=True)
            cmd = m_run.call_args.args[0]
            self.assertIn("--no-fetch", cmd)
            self.assertIn("--stale", cmd)

        # main() success with offline-stale fallback, failure, and discovery error
        with tempfile.TemporaryDirectory() as tmpdir:
            db_dir = Path(tmpdir) / "advisory-db"
            db_dir.mkdir()
            lf = ROOT / "Cargo.lock"
            with (
                mock.patch.object(sys, "argv", ["security_audit.py"]),
                mock.patch.dict(os.environ, {"CI": ""}),
                mock.patch.object(sa, "discover_lockfiles", return_value=[lf]),
                mock.patch.object(sa, "resolve_cargo_audit_cmd", return_value=["cargo-audit", "audit"]),
                mock.patch.object(sa, "check_manifest_lock_sync", return_value=(0, 5)),
                mock.patch.object(sa, "local_advisory_db_dir", return_value=db_dir),
                mock.patch.object(
                    sa,
                    "run_cargo_audit",
                    side_effect=[
                        subprocess.CompletedProcess(["ca"], 1, "", "error fetching advisory-db"),
                        subprocess.CompletedProcess(["ca"], 0, "ok", ""),
                    ],
                ),
            ):
                self.assertEqual(sa.main(), 0)

            with (
                mock.patch.object(sys, "argv", ["security_audit.py", "--strict"]),
                mock.patch.object(sa, "discover_lockfiles", return_value=[lf]),
                mock.patch.object(sa, "resolve_cargo_audit_cmd", return_value=["cargo-audit", "audit"]),
                mock.patch.object(sa, "check_manifest_lock_sync", return_value=(0, 5)),
                mock.patch.object(
                    sa,
                    "run_cargo_audit",
                    return_value=subprocess.CompletedProcess(["ca"], 2, "", "Vulnerabilities found!"),
                ),
            ):
                self.assertEqual(sa.main(), 2)

            with (
                mock.patch.object(sys, "argv", ["security_audit.py"]),
                mock.patch.object(sa, "discover_lockfiles", side_effect=RuntimeError("none")),
            ):
                self.assertEqual(sa.main(), 1)

            with (
                mock.patch.object(sys, "argv", ["security_audit.py"]),
                mock.patch.object(sa, "discover_lockfiles", return_value=[lf]),
                mock.patch.object(sa, "resolve_cargo_audit_cmd", return_value=["cargo-audit", "audit"]),
                mock.patch.object(sa, "check_manifest_lock_sync", side_effect=RuntimeError("bad sync")),
            ):
                self.assertEqual(sa.main(), 1)


class TestStochCorpusAndRoutingCoverage(unittest.TestCase):
    def test_stoch_corpus_helpers(self) -> None:
        import _stoch_corpus as sc

        fake_resp = mock.MagicMock()
        fake_resp.__enter__.return_value = fake_resp
        fake_resp.read.return_value = b'{"ok": true}'
        with mock.patch.object(sc._NO_PROXY_OPENER, "open", return_value=fake_resp) as m_open:
            out = sc.http_json("http://127.0.0.1:8088/test", method="POST", payload={"a": 1}, basic_auth=("u", "p"))
            self.assertEqual(out, {"ok": True})
            req = m_open.call_args.args[0]
            self.assertIn("Authorization", req.headers)

        abs_out, rel = sc.resolve_out_dir("tools", ROOT)
        self.assertEqual(abs_out, (ROOT / "tools").resolve())
        self.assertEqual(rel, "tools")
        with tempfile.TemporaryDirectory() as tmpdir:
            ext_dir = Path(tmpdir) / "stochology-ext-out"
            ext_out, ext_rel = sc.resolve_out_dir(str(ext_dir), ROOT)
            self.assertEqual(ext_out, ext_dir.resolve())
            self.assertEqual(ext_rel, str(ext_dir.resolve()))

        self.assertNotEqual(sc.git_head(ROOT), "unknown")
        self.assertEqual(sc.git_head(Path("/nonexistent-dir-stoch-xyz")), "unknown")
        self.assertEqual(sc.clean_md_inline(r"`foo_bar` and [link](x) \_ *b*"), "foo_bar and link _ b")
        self.assertEqual(sc.extract_cite_keys("Smith", "nodate"), [])
        self.assertEqual(sc.extract_cite_keys("Smith J.", "2020"), ["smith:2020"])
        self.assertEqual(sc.extract_cite_keys("Alice & Bob", "2020"), ["alice:2020", "alice+bob:2020"])
        self.assertIsNone(sc.chapter_file(ROOT / "book-src", 999))

        # Exercise custom app_b parsing and missing-chapter loop branches
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            app_b_copy = tmp / "app-b.md"
            app_b_copy.write_text((ROOT / "book-src" / "appendix-b-architecture-verification.md").read_text(encoding="utf-8"), encoding="utf-8")
            orders = sc.parse_table_b1_orders(app_b_copy)
            self.assertEqual(len(orders), 35)
            sc.populate_part_v_parents(orders, tmp)

    def test_verify_step3_routing(self) -> None:
        vsr = _load("cov_verify_step3", TOOLS_DIR / "verify_step3_routing.py")
        self.assertEqual(vsr.route((vsr.UNVERIFIED, False, vsr.L_GT_C, True, False)), vsr.III_A)
        self.assertEqual(vsr.route((vsr.ATTESTED, False, vsr.L_GT_C, True, True)), vsr.III_B)
        self.assertEqual(vsr.route((vsr.ATTESTED, True, vsr.L_GT_C, True, False)), vsr.ESCALATE)
        self.assertEqual(vsr.route((vsr.ATTESTED, False, vsr.L_GT_C, True, False)), vsr.I_A)
        self.assertEqual(vsr.route((vsr.ATTESTED, False, vsr.U_LE_C, True, False)), vsr.I_B)
        self.assertEqual(vsr.route((vsr.ATTESTED, False, vsr.STRADDLE, True, False)), vsr.II)
        self.assertEqual(vsr.route((vsr.ATTESTED, False, vsr.STRADDLE, False, False)), vsr.REFUSE)
        with self.assertRaises(AssertionError):
            vsr.route((vsr.ATTESTED, False, "invalid", False, False))

        with mock.patch("sys.stdout", io.StringIO()):
            self.assertEqual(vsr.main(), 0)

        # Cover violation branches inside check() and main() fail return
        def _broken_route(st):
            att, lethal, ordering, rev, tamper = st
            if att == vsr.UNVERIFIED:
                return vsr.I_A
            if lethal:
                return vsr.I_B
            if ordering == vsr.STRADDLE and not rev:
                return None
            return vsr.II

        with mock.patch.object(vsr, "route", side_effect=_broken_route), mock.patch("sys.stdout", io.StringIO()):
            failures, _ = vsr.check()
            self.assertGreater(len(failures), 0)
            self.assertEqual(vsr.main(), 1)


class TestStackAndGatewayCoverage(unittest.TestCase):
    def test_stack_common_and_blackboard_mirror(self) -> None:
        hc = _load("cov_stack_common", TOOLS_DIR / "stack" / "_common.py")
        mb = _load("cov_migrate_bb", TOOLS_DIR / "stack" / "migrate_blackboard_to_pg.py")

        self.assertEqual(hc.quote_sql_ident('a"b'), '"a""b"')
        with tempfile.TemporaryDirectory() as tmpdir:
            missing = Path(tmpdir) / "missing.sqlite"
            with self.assertRaises(FileNotFoundError):
                hc.open_sqlite_readonly(missing)

            db = Path(tmpdir) / "ok.sqlite"
            con = sqlite3.connect(str(db))
            con.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, flag BOOLEAN, amt NUMERIC, raw BLOB, note TEXT)")
            con.execute("INSERT INTO t VALUES (1, 1, 2.5, X'CAFE', NULL)")
            con.execute("CREATE TABLE empty_t (id INTEGER)")
            con.commit()
            con.close()

            ro = hc.open_sqlite_readonly(db, row_factory=sqlite3.Row, timeout=1.0)
            ro.close()

            with mock.patch.object(hc.sqlite3, "connect", side_effect=[sqlite3.Error("ro fail"), sqlite3.connect(":memory:")]):
                fallback_con = hc.open_sqlite_readonly(db, fallback_immutable=True)
                fallback_con.close()
            with mock.patch.object(hc.sqlite3, "connect", side_effect=sqlite3.Error("ro fail")):
                with self.assertRaises(sqlite3.Error):
                    hc.open_sqlite_readonly(db, fallback_immutable=False)

            snap = mb.read_sqlite_snapshot(db)
            self.assertEqual(snap["table_count"], 2)
            self.assertEqual(mb.map_sqlite_type_to_pg("BOOL"), "BOOLEAN")
            self.assertEqual(mb.map_sqlite_type_to_pg("NUMERIC"), "DOUBLE PRECISION")
            self.assertEqual(mb._format_csv_cell(None, "TEXT"), r"\N")
            self.assertEqual(mb._format_csv_cell(1, "BOOLEAN"), "true")
            self.assertEqual(mb._format_csv_cell(0, "BOOLEAN"), "false")

            # Failed PRAGMA quick_check branch
            bad_con = mock.MagicMock()
            bad_con.execute.return_value.fetchall.return_value = [("corrupt",)]
            with mock.patch.object(mb, "open_sqlite_readonly", return_value=bad_con):
                with self.assertRaises(RuntimeError):
                    mb.read_sqlite_snapshot(db)

            # connect_pg with mocked psycopg2
            fake_psycopg2 = types.ModuleType("psycopg2")
            fake_conn = mock.MagicMock()
            fake_cur = fake_conn.cursor.return_value.__enter__.return_value
            fake_psycopg2.connect = mock.MagicMock(return_value=fake_conn)
            with mock.patch.dict(sys.modules, {"psycopg2": fake_psycopg2}):
                dummy_token = str(uuid.uuid4())
                hc.connect_pg("h", 5432, "db", "u", dummy_token, connect_timeout=5)
                fake_psycopg2.connect.assert_called_once()
                stats = mb.mirror_to_postgres(snap, pg_host="h", pg_port=5432, pg_db="db", pg_user="u", pg_password=dummy_token)
                self.assertEqual(stats["mirrored_tables"], 2)
                self.assertTrue(fake_cur.copy_expert.called)

                # Exercise empty-columns branch
                snap_empty_cols = {
                    "sqlite_path": str(db),
                    "sqlite_bytes": 10,
                    "table_count": 1,
                    "total_rows": 0,
                    "tables": [{"name": "nocols", "columns": [], "rows": []}],
                }
                mb.mirror_to_postgres(snap_empty_cols, pg_host="h", pg_port=5432, pg_db="db", pg_user="u", pg_password=dummy_token)

                # main() dry-run and full run
                with mock.patch.object(sys, "argv", ["m.py", "--sqlite-path", str(db), "--dry-run"]), mock.patch("sys.stdout", io.StringIO()):
                    self.assertEqual(mb.main(), 0)
                with mock.patch.object(sys, "argv", ["m.py", "--sqlite-path", str(db)]), mock.patch("sys.stdout", io.StringIO()):
                    self.assertEqual(mb.main(), 0)

        parser = argparse.ArgumentParser()
        hc.add_pg_args(parser)
        ns = parser.parse_args([])
        self.assertEqual(ns.pg_db, "stochology")

    def test_query_gateway_unit_and_http_handler(self) -> None:
        qg = _load(
            "cov_query_gateway",
            TOOLS_DIR / "stack" / "gateway" / "query_gateway.py",
        )

        # _env_bool, CORS, _sanitize_error, _json_safe, _parse_limit
        with mock.patch.dict(os.environ, {"TEST_FLAG": "yes", "TEST_EMPTY": ""}):
            self.assertTrue(qg._env_bool("TEST_FLAG", False))
            self.assertFalse(qg._env_bool("TEST_EMPTY", False))
            self.assertTrue(qg._env_bool("TEST_UNSET", True))

        self.assertFalse(qg._match_cors_pattern("", "http://127.0.0.1:*"))
        self.assertTrue(qg._match_cors_pattern("http://127.0.0.1", "http://127.0.0.1:*"))
        self.assertFalse(qg._match_cors_pattern("http://127.0.0.1:99999", "http://127.0.0.1:*"))

        with mock.patch.object(qg, "POSTGRES_PASSWORD", "supersecret"):
            self.assertEqual(qg._sanitize_error("pw=supersecret!"), "pw=[REDACTED]!")
            safe = qg._json_safe(
                {
                    "n": None,
                    "b": True,
                    "f": float("nan"),
                    "f2": 1.5,
                    "d": decimal.Decimal("2.5"),
                    "dt": dt.date(2026, 1, 1),
                    "u": uuid.UUID(int=1),
                    "raw": b"abc",
                    "lst": [1, "supersecret"],
                    "obj": Path("x"),
                }
            )
            self.assertIsNone(safe["f"])
            self.assertEqual(safe["d"], 2.5)
            self.assertEqual(safe["lst"][1], "[REDACTED]")

        self.assertEqual(qg._parse_limit(None), qg.DEFAULT_ROW_LIMIT)
        self.assertEqual(qg._parse_limit("999999"), qg.MAX_ROW_LIMIT)
        with self.assertRaises(TypeError):
            qg._parse_limit(True)
        with self.assertRaises(ValueError):
            qg._parse_limit("abc")

        # Lexical SQL stripping and validation error branches
        stripped = qg._strip_sql_comments_and_strings(
            "SELECT 'a''b', E'c\\'d''e', $tag$drop table$tag$, $x, \"read_text\"(1) -- cmt\n/* a /* b */ c */"
        )
        self.assertNotIn("drop table", stripped)
        self.assertIn("read_text", stripped)
        for bad in (
            "",
            "SELECT (",
            "SELECT 1; SELECT 2",
            "CREATE TABLE t (x INT)",
            "-- only comment",
            "SELECT * FROM read_text('x')",
        ):
            with self.subTest(sql=bad), self.assertRaises(ValueError):
                qg.validate_readonly_sql(bad)

        # _http_probe branches
        ok_resp = mock.MagicMock()
        ok_resp.status = 200
        ok_resp.__enter__.return_value = ok_resp
        with mock.patch.object(qg._NO_PROXY_OPENER, "open", return_value=ok_resp):
            self.assertEqual(qg._http_probe("http://127.0.0.1/ok")[:2], (True, 200))
        with mock.patch.object(
            qg._NO_PROXY_OPENER,
            "open",
            side_effect=urllib.error.HTTPError("http://x", 503, "err", {}, None),
        ):
            self.assertEqual(qg._http_probe("http://127.0.0.1/err")[:2], (False, 503))
        with mock.patch.object(qg._NO_PROXY_OPENER, "open", side_effect=urllib.error.URLError("down")):
            self.assertEqual(qg._http_probe("http://127.0.0.1/down")[:2], (False, None))

        # _TTLCache & _CatalogCache & search_catalog
        cache = qg._TTLCache(ttl_seconds=60.0)
        calls = 0

        def _compute():
            nonlocal calls
            calls += 1
            return {"n": calls}

        self.assertEqual(cache.get_or_compute(_compute, use_cache=True), {"n": 1})
        self.assertEqual(cache.get_or_compute(_compute, use_cache=True), {"n": 1})

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            cat_file = tmp / "data-catalog.json"
            cc = qg._CatalogCache(cat_file)
            self.assertEqual(cc.get()["datasets"], [])

            sample_cat = {
                "git_head": "abc1234",
                "datasets": [
                    {
                        "id": "ds-1",
                        "name": "Orders",
                        "fqn": "lh.graph.orders",
                        "source": "lakehouse",
                        "layer": "gold",
                        "tags": ["leontief"],
                        "columns": [{"name": "order_id"}],
                        "sample_queries": [{"query": "SELECT 1"}],
                        "lineage": {"upstream": ["src"], "downstream": ["dst"]},
                    }
                ],
            }
            cat_file.write_text(json.dumps(sample_cat), encoding="utf-8")
            self.assertEqual(len(cc.get()["datasets"]), 1)
            self.assertEqual(len(cc.get()["datasets"]), 1)  # mtime cache hit

            self.assertEqual(qg.search_catalog(sample_cat, q="order_id", source="lakehouse", layer="gold", tag="leontief")["total_matches"], 1)
            self.assertEqual(qg.search_catalog(sample_cat, source="postgres")["total_matches"], 0)
            self.assertEqual(qg.search_catalog(sample_cat, layer="bronze")["total_matches"], 0)
            self.assertEqual(qg.search_catalog(sample_cat, tag="missing")["total_matches"], 0)
            self.assertEqual(qg.search_catalog(sample_cat, q="nomatch")["total_matches"], 0)

            # Real temporary DuckDB lakehouse + SQLite + Parquet for open_federated_connection / execute / inspect
            lh_dir = tmp / "lakehouse"
            (lh_dir / "bronze").mkdir(parents=True)
            duck_con = duckdb.connect(str(lh_dir / "catalog.duckdb"))
            duck_con.execute("CREATE TABLE items (id INT); INSERT INTO items VALUES (1), (2), (3);")
            duck_con.close()
            duck_pq = duckdb.connect(":memory:")
            duck_pq.execute(f"COPY (SELECT 1 AS x) TO '{lh_dir / 'bronze' / 'sample.parquet'}' (FORMAT PARQUET)")
            duck_pq.close()

            bb_dir = tmp / "bb"
            bb_dir.mkdir()
            scon = sqlite3.connect(str(bb_dir / "book_review.sqlite"))
            scon.execute("CREATE TABLE notes (id INT)")
            scon.commit()
            scon.close()

            with (
                mock.patch.object(qg, "LAKEHOUSE_DIR", lh_dir),
                mock.patch.object(qg, "REVIEW_BLACKBOARD_DIR", bb_dir),
                mock.patch.object(qg, "POSTGRES_ENABLED", False),
                mock.patch.object(qg, "_CATALOG_CACHE", cc),
                mock.patch.object(qg, "_http_probe", return_value=(True, 200, 1.0)),
                mock.patch.object(qg, "GRAFANA_ENABLED", True),
                mock.patch.object(qg, "OPENCLAW_ENABLED", True),
            ):
                res = qg.execute_federated_sql("SELECT id FROM lh.main.items ORDER BY id", limit=2)
                self.assertTrue(res["truncated"])
                self.assertEqual(res["row_count"], 2)

                cat_live = qg.inspect_live_catalogs()
                self.assertIn("lh", cat_live["databases"])
                self.assertEqual(cat_live["parquet_files"], ["/lakehouse/bronze/sample.parquet"])

                health = qg.get_health_status(use_cache=False)
                self.assertEqual(health["status"], "ok")

                svcs = qg.probe_stack_services(use_cache=False)
                self.assertGreater(svcs["online_count"], 0)

                # Static asset loader
                self.assertGreater(len(qg._load_static_asset("ui.css")), 0)
                self.assertGreater(len(qg._load_static_asset("ui.css")), 0)
                with self.assertRaises(FileNotFoundError):
                    qg._load_static_asset("missing-asset.xyz")

                # Exercise QueryGatewayHandler end-to-end on ephemeral loopback port
                server = ThreadingHTTPServer(("127.0.0.1", 0), qg.QueryGatewayHandler)
                port = server.server_address[1]
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPRedirectHandler())
                try:
                    def _req(path: str, method: str = "GET", body: bytes | None = None, headers: dict[str, str] | None = None):
                        r = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=body, headers=headers or {}, method=method)
                        try:
                            with opener.open(r, timeout=5) as resp:
                                return resp.status, dict(resp.headers), resp.read()
                        except urllib.error.HTTPError as exc:
                            return exc.code, dict(exc.headers), exc.read()

                    st, hdrs, _ = _req("/health", method="OPTIONS", headers={"Origin": "http://127.0.0.1:8088"})
                    self.assertEqual(st, 204)
                    self.assertEqual(hdrs.get("Access-Control-Allow-Origin"), "http://127.0.0.1:8088")

                    self.assertEqual(_req("/")[0], 200)
                    self.assertEqual(_req("/assets/ui.css")[0], 200)
                    self.assertEqual(_req("/openapi.json")[0], 200)
                    self.assertEqual(_req("/catalog", headers={"Accept": "text/html"})[0], 200)
                    self.assertEqual(_req("/catalog?format=json")[0], 200)
                    self.assertEqual(_req("/catalog/search?q=Orders")[0], 200)
                    self.assertEqual(_req("/catalog/ds-1")[0], 200)
                    self.assertEqual(_req("/catalog/nonexistent")[0], 404)
                    self.assertEqual(_req("/nope")[0], 404)

                    # Raw socket check for 302 /hub without following redirect
                    hub_conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                    try:
                        hub_conn.request("GET", "/hub")
                        hub_resp = hub_conn.getresponse()
                        hub_resp.read()
                        self.assertEqual(hub_resp.status, 302)
                        self.assertEqual(hub_resp.getheader("Location"), "/")
                    finally:
                        hub_conn.close()

                    # POST /query valid, bad SQL, bad JSON, array JSON, unknown path
                    self.assertEqual(
                        _req("/query", method="POST", body=b'{"sql":"SELECT 42 AS v"}', headers={"Content-Type": "application/json"})[0],
                        200,
                    )
                    self.assertEqual(
                        _req("/query", method="POST", body=b'{"sql":"DROP TABLE x"}', headers={"Content-Type": "application/json"})[0],
                        400,
                    )
                    self.assertEqual(_req("/query", method="POST", body=b"[]")[0], 400)
                    self.assertEqual(_req("/query", method="POST", body=b"")[0], 400)
                    self.assertEqual(_req("/other", method="POST", body=b"{}")[0], 404)

                    with mock.patch.object(qg, "execute_federated_sql", side_effect=TimeoutError("too slow")):
                        self.assertEqual(_req("/query", method="POST", body=b'{"sql":"SELECT 1"}')[0], 504)
                    with mock.patch.object(qg, "execute_federated_sql", side_effect=RuntimeError("unexpected")):
                        self.assertEqual(_req("/query", method="POST", body=b'{"sql":"SELECT 1"}')[0], 500)
                finally:
                    server.shutdown()
                    server.server_close()
                    thread.join(timeout=2)

        # main() smoke with mocked ThreadingHTTPServer
        fake_srv = mock.MagicMock()
        fake_srv.serve_forever.side_effect = KeyboardInterrupt
        with mock.patch.object(qg, "ThreadingHTTPServer", return_value=fake_srv), mock.patch("sys.stdout", io.StringIO()):
            self.assertEqual(qg.main(), 0)
            fake_srv.server_close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
