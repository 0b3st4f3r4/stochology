#!/usr/bin/env python3
"""Generate web assets, WASM kernel, and architecture/provenance JSON for Stochology."""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK_SRC = ROOT / "book-src"
THEME_DIR = ROOT / "theme"
MODULES_DIR = THEME_DIR / "modules"
APP_B = BOOK_SRC / "appendix-b-architecture-verification.md"
APP_C = BOOK_SRC / "appendix-c-sources.md"
APP_D = BOOK_SRC / "appendix-d-claim-ledger.md"
APP_G = BOOK_SRC / "appendix-g-glossary.md"
WASM_TARGET = ROOT / "target" / "wasm32-unknown-unknown" / "release" / "stoch_abi.wasm"
WASM_BUDGET = 16384

B1_ROW_RE = re.compile(r"^\| `(L\d\d)` \| (\d+) \| `(S\d)` \|")
BQ_RE = re.compile(
    r"^>\s*Layer\s+(\d+)\s+of\s+Part\s+V\s+·\s+Stratum\s+([IVX]+)\s+·\s+"
    r"(?:Chapter\s+(\d+)\s+·\s+)?Unique\s+Guard\s+Combination\s+`?\{([^}]+)\}`?\s+·\s+"
    r"Signature\s+`?\(([^)]+)\)`?",
    re.MULTILINE,
)
PARENT_LINK_RE = re.compile(r"\[Layer\s+(\d+)\]\([^)]+\)")
CITE_YEAR_RE = re.compile(r"\*\*([^*]+)\*\*\s*\(([^)]+)\)\.?\s*(.*)$")
DOI_RE = re.compile(r"<(https?://doi\.org/[^>]+)>|(https?://doi\.org/\S+)")
TERM_RE = re.compile(r"^- \*\*([^*.]+?)(?:\.)?\*\*\s*(.+)$")

COLLISION_SYMBOLS = {"R", "S", "ρ", "rho", "τ", "tau", "V", "K", "k", "α", "alpha", "ε", "eps"}

PART_VI_VII_PAIRS = [
    {"site": "T1", "window": "t < t_disp", "title": "Framing (P3->P2)", "laminar": 86, "superposed": 93, "laminarFile": "86-posture-before-bowstring-draws.html", "superFile": "93-fracturing-the-frame-before-the-seal.html", "note": "Ex-ante frame vs. premise rigging & unsealed reopening"},
    {"site": "T2", "window": "t0-", "title": "Severity (P2->P1)", "laminar": 87, "superposed": 94, "laminarFile": "87-aiming-against-counterfactual-winds.html", "superFile": "94-yesterdays-crosswind-in-the-string.html", "note": "Counterfactual error severity vs. crosswind drift"},
    {"site": "T3", "window": "t0", "title": "Archive (P1->P2)", "laminar": 88, "superposed": 95, "laminarFile": "88-what-the-wind-leaves-on-stone.html", "superFile": "95-collision-at-ten-bits-per-second.html", "note": "Stone-mark witness vs. 10 bits/s audit saturation"},
    {"site": "T4", "window": "(t0, t1)", "title": "Formalization (P2->P3)", "laminar": 89, "superposed": 96, "laminarFile": "89-curvature-of-the-flight-path.html", "superFile": "96-arrows-that-bend-the-strata.html", "note": "Scalar convexity gap vs. cross-strata distortion"},
    {"site": "T5", "window": "t0+", "title": "Temporal (P1->P3)", "laminar": 90, "superposed": 97, "laminarFile": "90-crosswind-clock-and-vessel.html", "superFile": "97-the-hijacked-kairos-and-exception.html", "note": "TTS vs. TTR recovery clock vs. hijacked kairos"},
    {"site": "T6", "window": "t1", "title": "Performative (P3->P1)", "laminar": 91, "superposed": 98, "laminarFile": "91-when-the-target-reads-the-archer.html", "superFile": "98-when-the-target-draws-its-bow.html", "note": "Goodhart gaming vs. mutual strategic targeting"},
    {"site": "T7", "window": "t > t1", "title": "Closure (Integral)", "laminar": 92, "superposed": 99, "laminarFile": "92-sealed-bow-and-uncommuted-verdict.html", "superFile": "99-unsealing-the-vault-after-impact.html", "note": "Non-commuted closure vs. unsealing the escrow vault"},
]

DOORS = [
    {"id": "d1", "title": "Computing, Data & Math", "orders": ["L06", "L07", "L08", "L09", "L10", "L25", "L33"], "spiral": ["00-preface.html", "29-aim-and-the-three-planes.html", "41-the-triad-and-the-minimum.html", "56-layer-formal-computable-type-order.html", "83-layer-distributed-consensus-sre-order.html"]},
    {"id": "d2", "title": "Physical & High-Hazard Eng.", "orders": ["L01", "L02", "L03", "L04", "L05", "L34", "L35"], "spiral": ["00-preface.html", "29-aim-and-the-three-planes.html", "41-the-triad-and-the-minimum.html", "51-layer-micro-kinetic-sensorimotor-order.html", "84-layer-infrastructure-nuclear-hydraulic-safety-order.html"]},
    {"id": "d3", "title": "Health, Clinical & Bio", "orders": ["L11", "L12", "L13", "L14", "L15", "L16", "L17", "L18", "L19"], "spiral": ["00-preface.html", "36-decision-loss-threshold.html", "45-world-to-archive-big-data-paradox.html", "66-layer-pharmacological-clinical-diagnostic-order.html", "68-layer-pharmacovigilance-regulatory-toxicology-order.html"]},
    {"id": "d4", "title": "Humanities, Archives & Law", "orders": ["L14", "L15", "L19", "L20", "L21", "L22", "L23", "L24", "L25"], "spiral": ["00-preface.html", "27-what-judging-is.html", "40-institution-incentive-metric.html", "70-layer-acoustic-aesthetic-tragic-pedagogical-order.html", "74-layer-critical-archival-transitional-justice-order.html"]},
    {"id": "d5", "title": "Economics, Governance & Law", "orders": ["L26", "L27", "L28", "L29", "L30", "L31", "L32", "L35"], "spiral": ["00-preface.html", "48-reactive-worlds-performativity-goodhart.html", "41-the-triad-and-the-minimum.html", "78-layer-macro-finance-econometrics-actuarial-order.html", "82-layer-evidentiary-tort-constitutional-legal-order.html"]},
]

LEAN_CHAPTER_MAP = [
    {"thm": "contingency_invariance", "chapters": [29, 41, 51, 86, 92], "plane": "E/G", "note": "accept(tx) is bit-invariant under changes to Tx.contingency (skopos)."},
    {"thm": "non_compensatory_leontief", "chapters": [8, 29, 41, 50], "plane": "All", "note": "Any axis below tau forces min3(e, v, g) < tau without substitution."},
    {"thm": "stage_non_commutation_119", "chapters": [41, 50, 92], "plane": "Grammar", "note": "All 120 permutations of stages 1..5 yield a separating order defect (checked vs canonical order)."},
    {"thm": "seven_guard_sites", "chapters": [29, 41, 50, 86], "plane": "All", "note": "3*(3-1)+1 = 7 constitutive mediation crossings T1..T7."},
    {"thm": "vandermonde_35_and_partition", "chapters": [9, 51, 96], "plane": "Architecture", "note": "12 + 9 + 9 + 4 + 1 = 35 and 5 * 7 = 35 across Part V."},
    {"thm": "johnson_j73_invariants", "chapters": [51, 85, 96], "plane": "Architecture", "note": "35 triples form a 12-regular Johnson graph J(7,3) with 210 couplings."},
    {"thm": "core_vectors_conformance", "chapters": [50, 56], "plane": "Grammar", "note": "All 21 normative accept conformance vectors match kernel execution."},
    {"thm": "pre_absorption_vital_ignores_absorbed", "chapters": [47, 50, 90, 97], "plane": "V", "note": "Retrospective diagnostic fold ignores absorbed steps in sVital."},
    {"thm": "missing_nonabsorbed_vital_poisons_fold", "chapters": [47, 90, 97], "plane": "V", "note": "Missing non-absorbed vital readings poison sVital cleanly to none."},
    {"thm": "absorbed_never_binds_vital", "chapters": [47, 97], "plane": "V", "note": "Diagnoses flagged absorbed never assign bindingAxis = .vital."},
    {"thm": "differential_sign_trichotomy", "chapters": [40, 49, 80, 98], "plane": "G", "note": "Replicator governance differential cleanly partitions negative / neutral / positive."},
]


def _clean_md_inline(s: str) -> str:
    s = re.sub(r"\\([_\[\]{}*])", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def build_atlas_json() -> dict:
    """Parse Table B.1 and Part V chapters to produce dual-graph JSON."""
    orders_map: dict[str, dict] = {}
    for line in APP_B.read_text(encoding="utf-8").splitlines():
        m = B1_ROW_RE.match(line)
        if not m:
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        sig = [int(x) for x in re.findall(r"\d+", cells[6])]
        orders_map[m.group(1)] = {
            "order": m.group(1),
            "ch": int(m.group(2)),
            "file": "",
            "stratum": m.group(3),
            "name": _clean_md_inline(cells[3]),
            "primary": cells[4].strip("`"),
            "triple": sorted(re.findall(r"T\d", cells[5])),
            "sig": sig,
            "regime": cells[7].strip(),
            "parents": [],
        }

    for path_str in sorted(glob.glob(str(BOOK_SRC / "[5-8][0-9]-*.md"))):
        p = Path(path_str)
        ch_num = int(p.name[:2])
        if not (51 <= ch_num <= 85):
            continue
        order = f"L{ch_num - 50:02d}"
        if order not in orders_map:
            continue
        orders_map[order]["file"] = p.name[:-3] + ".html"
        bq_lines: list[str] = []
        in_bq = False
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith("> Layer "):
                in_bq = True
                bq_lines.append(line)
            elif in_bq and line.startswith(">"):
                bq_lines.append(line)
            elif in_bq:
                break
        orders_map[order]["parents"] = sorted({f"L{int(x):02d}" for x in PARENT_LINK_RE.findall("\n".join(bq_lines))})

    orders = [orders_map[k] for k in sorted(orders_map)]
    g1_edges = []
    for o in orders:
        for par in o["parents"]:
            g1_edges.append([par, o["order"]])

    ancestors: dict[str, set[str]] = {}
    def get_anc(oid: str) -> set[str]:
        if oid in ancestors:
            return ancestors[oid]
        res: set[str] = set()
        for par in orders_map[oid]["parents"]:
            res.add(par)
            res.update(get_anc(par))
        ancestors[oid] = res
        return res

    g1_set = {(a, b) for a, b in g1_edges}
    j73_edges = []
    for i in range(len(orders)):
        for j in range(i + 1, len(orders)):
            a, b = orders[i], orders[j]
            if len(set(a["triple"]) & set(b["triple"])) == 2:
                comparable = (b["order"] in get_anc(a["order"])) or (a["order"] in get_anc(b["order"]))
                direct = ((a["order"], b["order"]) in g1_set) or ((b["order"], a["order"]) in g1_set)
                j73_edges.append({"a": a["order"], "b": b["order"], "lateral": not comparable, "direct": direct})

    return {
        "orders": orders,
        "g1Edges": g1_edges,
        "j73Edges": j73_edges,
        "doors": DOORS,
        "timeline": PART_VI_VII_PAIRS,
    }


def _extract_cite_keys(lead: str, year: str) -> list[str]:
    clean_lead = re.sub(r"[^A-Za-zÀ-ÖØ-öø-ÿ'\-\s,&]", " ", lead).strip()
    parts = [p.strip() for p in re.split(r"\s*&\s*|,\s*", clean_lead) if p.strip()]
    surnames = [p for p in parts if not re.match(r"^(?:[A-Z]\.?)+$", p)]
    if not surnames:
        surnames = parts[:1]
    keys = []
    ym = re.search(r"([12]\d{3}[a-z]?)", year)
    y = ym.group(1) if ym else re.sub(r"\s+", "", year)
    if surnames:
        s0 = surnames[0].split()[0].lower()
        keys.append(f"{s0}:{y}")
        if len(surnames) >= 2:
            s1 = surnames[1].split()[0].lower()
            keys.append(f"{s0}+{s1}:{y}")
    return keys


def build_provenance_json() -> dict:
    """Compile Appendix C, D, G, CITATION.cff, and Lean theorem metadata."""
    sources: dict[str, dict] = {}
    for line in APP_C.read_text(encoding="utf-8").splitlines():
        if not line.lstrip().startswith("- **"):
            continue
        m = CITE_YEAR_RE.match(line.lstrip()[2:].strip())
        if not m:
            continue
        author_raw, year_raw, rest = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        doi_m = DOI_RE.search(rest)
        doi = (doi_m.group(1) or doi_m.group(2)) if doi_m else ""
        entry = {
            "author": author_raw,
            "year": year_raw,
            "entry": _clean_md_inline(f"{author_raw} ({year_raw}). {DOI_RE.sub('', rest).strip()}"),
            "doi": doi,
            "ledger": [],
        }
        for k in _extract_cite_keys(author_raw, year_raw):
            sources.setdefault(k, entry)

    ledger_rows = []
    for line in APP_D.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s.startswith("|") or s.startswith("| Claim") or s.startswith("| :---"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 3:
            continue
        row = {"claim": _clean_md_inline(cells[0]), "source": _clean_md_inline(cells[1]), "report": _clean_md_inline(cells[2])}
        ledger_rows.append(row)
        ym = re.search(r"([12]\d{3}[a-z]?)", row["source"])
        first_word = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ\-]+", row["source"])
        if ym and first_word:
            key = f"{first_word[0].lower()}:{ym.group(1)}"
            if key in sources:
                sources[key]["ledger"].append({"claim": row["claim"], "report": row["report"]})

    glossary = []
    in_g2 = False
    symbols = []
    for line in APP_G.read_text(encoding="utf-8").splitlines():
        if line.startswith("## G.2"):
            in_g2 = True
            continue
        if not in_g2:
            tm = TERM_RE.match(line.strip())
            if tm:
                glossary.append({"term": _clean_md_inline(tm.group(1)), "def": _clean_md_inline(tm.group(2))})
        else:
            s = line.strip()
            if s.startswith("|") and not s.startswith("| Symbol") and not s.startswith("| :---"):
                cells = [c.strip() for c in s.strip("|").split("|")]
                if len(cells) >= 3:
                    sym = cells[0]
                    plain = _clean_md_inline(sym.replace("$", ""))
                    collision = any(tok in COLLISION_SYMBOLS for tok in re.findall(r"[A-Za-zα-ωΑ-Ω]+", plain))
                    symbols.append({"sym": sym, "plain": plain, "name": _clean_md_inline(cells[1]), "role": _clean_md_inline(cells[2]), "collision": collision})

    cff = {}
    cff_path = ROOT / "CITATION.cff"
    if cff_path.is_file():
        for raw in cff_path.read_text(encoding="utf-8").splitlines():
            for field in ("title", "url", "license", "repository"):
                if raw.startswith(f"{field}:"):
                    cff[field] = raw.split(":", 1)[1].strip().strip('"')

    lean_src = (ROOT / "formal" / "lean" / "StochologyInvariants.lean").read_text(encoding="utf-8")
    lean_list = []
    for item in LEAN_CHAPTER_MAP:
        sig_m = re.search(rf"theorem\s+{re.escape(item['thm'])}\s*([\s\S]*?)\s*:=", lean_src)
        sig = re.sub(r"\s+", " ", sig_m.group(1)).strip() if sig_m else ""
        lean_list.append({**item, "sig": sig, "module": "formal/lean/StochologyInvariants.lean"})

    return {
        "cff": cff,
        "sources": sources,
        "ledger": ledger_rows,
        "glossary": glossary,
        "symbols": symbols,
        "lean": lean_list,
    }


def _copy_if_dir(src: Path, dst: Path) -> None:
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out_dir", nargs="?", default="book", help="Built HTML directory (default: book)")
    parser.add_argument("--build-wasm", action="store_true", help="Compile stoch-abi to wasm32 before copying")
    args = parser.parse_args()

    out = (ROOT / args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    # 1. Stable shell assets + vendored MathJax + PWA shell at root
    if (ROOT / "mathjax.js").is_file():
        shutil.copy2(ROOT / "mathjax.js", out / "mathjax.js")
    if (THEME_DIR / "book.css").is_file():
        (out / "theme").mkdir(parents=True, exist_ok=True)
        shutil.copy2(THEME_DIR / "book.css", out / "theme" / "book.css")
    if (THEME_DIR / "favicon.svg").is_file():
        shutil.copy2(THEME_DIR / "favicon.svg", out / "favicon.svg")
    _copy_if_dir(THEME_DIR / "mathjax", out / "mathjax")
    _copy_if_dir(THEME_DIR / "pwa", out)

    # 2. Lazy-loaded interactive JS modules
    modules_out = out / "assets" / "modules"
    modules_out.mkdir(parents=True, exist_ok=True)
    if MODULES_DIR.is_dir():
        for js in sorted(MODULES_DIR.glob("*.js")):
            shutil.copy2(js, modules_out / js.name)

    # 3. Deterministic JSON indexes
    data_out = out / "assets" / "data"
    data_out.mkdir(parents=True, exist_ok=True)
    (data_out / "atlas.json").write_text(json.dumps(build_atlas_json(), separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    (data_out / "provenance.json").write_text(json.dumps(build_provenance_json(), separators=(",", ":"), ensure_ascii=False), encoding="utf-8")

    # 4. Normative WASM binary (shipped-shape stripped symbols, <= 16 KiB)
    if args.build_wasm or not WASM_TARGET.is_file() or WASM_TARGET.stat().st_size > WASM_BUDGET:
        env = os.environ.copy()
        env["CARGO_PROFILE_RELEASE_STRIP"] = "symbols"
        subprocess.run(
            ["cargo", "build", "--release", "--offline", "--locked", "-p", "stoch-abi", "--target", "wasm32-unknown-unknown"],
            cwd=ROOT,
            env=env,
            check=True,
        )
    if not WASM_TARGET.is_file():
        raise FileNotFoundError(f"Missing WASM binary: {WASM_TARGET}")
    wasm_size = WASM_TARGET.stat().st_size
    if wasm_size > WASM_BUDGET:
        raise RuntimeError(f"stoch_abi.wasm size {wasm_size} exceeds {WASM_BUDGET} bytes")
    shutil.copy2(WASM_TARGET, out / "assets" / "stoch_abi.wasm")

    # 5. Offline PWA asset manifest so "Save book offline" caches MathJax, plates, figures, fonts, modules, WASM
    assets: list[str] = []
    for sub in ("figures", "plates", "fonts", "assets/modules", "assets/data", "icons"):
        p = out / sub
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file():
                    assets.append(f.relative_to(out).as_posix())
    if (out / "assets" / "stoch_abi.wasm").is_file():
        assets.append("assets/stoch_abi.wasm")
    mj_main = out / "mathjax" / "tex-chtml.js"
    if mj_main.is_file():
        assets.append("mathjax/tex-chtml.js")
    mj_fonts = out / "mathjax" / "output" / "chtml" / "fonts" / "woff-v2"
    if mj_fonts.is_dir():
        for wf in sorted(mj_fonts.glob("*.woff*")):
            assets.append(wf.relative_to(out).as_posix())
    (out / "assets" / "offline-manifest.json").write_text(
        json.dumps({"assets": assets}, separators=(",", ":")), encoding="utf-8"
    )
    print(f"build_web_assets: ok ({out.name}, wasm={wasm_size}B, offline_assets={len(assets)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
