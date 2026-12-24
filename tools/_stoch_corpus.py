"""Shared book-src parsing and Quotient 1 topology helpers for platform scripts."""
from __future__ import annotations

import base64
import itertools
import json
import re
import subprocess
import sys
import tomllib
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SCRIPTS_DIR = str(_REPO_ROOT / ".agents" / "scripts")
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from check_graphs import (
    ALL_SITES,
    B1_ROW_RE,
    BQ_RE,
    PARENT_LINK_RE,
    REGIME_SPECS,
    parse_signatures,
    parse_table_b1,
    triple_signature,
)
from check_graphs import (
    APP_B as _DEFAULT_APP_B,
)

QUOTIENT_BQ_RE = re.compile(BQ_RE.pattern, re.MULTILINE)

_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

_PART_RANGES: tuple[tuple[int, int, str], ...] = (
    (0, 0, "Prologue"),
    (1, 8, "I"),
    (9, 26, "II"),
    (27, 41, "III"),
    (42, 50, "IV"),
    (51, 90, "V"),
    (91, 97, "VI"),
    (98, 104, "VII"),
)


def http_json(
    url: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    basic_auth: tuple[str, str] | None = None,
    timeout: int = 8,
) -> dict[str, Any]:
    """Perform a proxy-bypassing HTTP JSON request and return parsed JSON."""
    scheme = urllib.parse.urlsplit(url).scheme.lower()
    if scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme for http_json: {url!r}")
    headers = {"Accept": "application/json"}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    if basic_auth is not None:
        token = base64.b64encode(f"{basic_auth[0]}:{basic_auth[1]}".encode()).decode("ascii")
        headers["Authorization"] = f"Basic {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with _NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def resolve_out_dir(raw_out: str, root: Path = _REPO_ROOT) -> tuple[Path, str]:
    """Resolve an output directory against `root` and return `(abs_path, display_rel)`."""
    base = root.resolve()
    out_dir = Path(raw_out)
    out_dir = out_dir.resolve() if out_dir.is_absolute() else (base / out_dir).resolve()
    try:
        rel_out = out_dir.relative_to(base).as_posix()
    except ValueError:
        rel_out = str(out_dir)
    return out_dir, rel_out


CITE_YEAR_RE = re.compile(r"\*\*([^*]+)\*\*\s*\(([^)]+)\)\.?\s*(.*)$")


def git_head(repo_root: Path = _REPO_ROOT) -> str:
    """Return short git HEAD revision or 'unknown' when unavailable."""
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=repo_root, text=True
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def clean_md_inline(s: str) -> str:
    """Strip inline Markdown escapes, code fences, and links while keeping label text."""
    s = re.sub(r"\\_", "_", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"`([^`]+)`|[*`]", lambda m: m.group(1) if m.group(1) is not None else "", s)
    return re.sub(r"\s+", " ", s).strip()


def extract_cite_keys(author_raw: str, year: str) -> list[str]:
    """Derive primary-author and author-pair citation lookup keys (`surname:year`) across all years."""
    years = list(dict.fromkeys(re.findall(r"\b(\d{4}[a-z]?)\b", year)))
    if not years:
        return []
    first_tok = re.split(r"[,&]", author_raw)[0].strip().split()
    lead = ""
    if first_tok:
        lead = re.sub(r"[^a-z0-9-]", "", first_tok[-1].lower())
        if len(first_tok) >= 2 and first_tok[-1].endswith("."):
            lead = re.sub(r"[^a-z0-9-]", "", first_tok[0].lower())
    parts = [p.strip() for p in re.split(r"\s*&\s*|\band\b", author_raw) if p.strip()]
    pair = ""
    if len(parts) == 2:
        p1 = re.sub(r"[^a-z0-9-]", "", re.split(r"[,\s]", parts[0])[0].lower())
        p2 = re.sub(r"[^a-z0-9-]", "", re.split(r"[,\s]", parts[1].strip())[0].lower())
        if p1 and p2:
            pair = f"{p1}+{p2}"
    keys: list[str] = []
    for yr in years:
        if lead:
            keys.append(f"{lead}:{yr}")
        if pair:
            keys.append(f"{pair}:{yr}")
    return keys


def extract_claim_source_key(src_str: str) -> str | None:
    """Extract canonical lookup key from Appendix D's Source cell (`Surname ... YYYY`)."""
    m = re.search(r"^([A-Z][A-Za-zÀ-ÿ'’-]+).*?(\d{4}[a-z]?)", src_str.strip())
    if not m:
        return None
    return f"{m.group(1).lower()}:{m.group(2)}"


def group_source_aliases(sources: dict[str, dict]) -> tuple[list[tuple[str, dict]], dict[str, str]]:
    """Collapse alias lookup keys pointing to the same bibliography entry cleanly."""
    sig_entry: dict[tuple, tuple[str, dict]] = {}
    key_sigs: dict[str, tuple] = {}
    for k, entry in sources.items():
        sig = (entry["author"], entry["year"], entry.get("doi", ""), entry["entry"])
        key_sigs[k] = sig
        prev = sig_entry.get(sig)
        if prev is None or len(k) > len(prev[0]):
            sig_entry[sig] = (k, entry)
    key_to_canon = {k: sig_entry[sig][0] for k, sig in key_sigs.items()}
    unique_list = sorted(sig_entry.values(), key=lambda pair: pair[0])
    return unique_list, key_to_canon


_CANONICAL_BOOK_RANGES: tuple[tuple[int, int, str], ...] = (
    (0, 0, "Prologue"),
    (1, 6, "I"),
    (7, 14, "II"),
    (15, 22, "III"),
    (23, 30, "IV"),
    (31, 38, "V"),
    (39, 50, "VI"),
    (51, 57, "VII"),
    (58, 64, "VIII"),
    (65, 65, "Epilogue"),
)


def _active_layout() -> str:
    recon_cfg = _REPO_ROOT / ".github" / "checks" / "reconstruction.toml"
    if recon_cfg.is_file():
        with recon_cfg.open("rb") as fh:
            return tomllib.load(fh).get("corpus", {}).get("active_layout", "legacy-105")
    return "legacy-105"


def chapter_part(ch: int, *, layout: str | None = None) -> str:
    """Map chapter number to Part/Book label for `legacy-105` or `canonical-64`."""
    effective = layout or _active_layout()
    ranges = _CANONICAL_BOOK_RANGES if effective == "canonical-64" else _PART_RANGES
    for lo, hi, label in ranges:
        if lo <= ch <= hi:
            return label
    return "Other"


def chapter_file(book_src: Path, ch: int) -> Path | None:
    """Resolve `book-src/NN-*.md` for chapter integer `ch`."""
    hits = sorted(book_src.glob(f"{ch:02d}-*.md"))
    return hits[0] if hits else None


def _triples_by_regime() -> dict[str, list[frozenset[str]]]:
    by_sig: dict[tuple[int, int, int], list[frozenset[str]]] = {}
    for tr in (frozenset(c) for c in itertools.combinations(ALL_SITES, 3)):
        by_sig.setdefault(triple_signature(tr), []).append(tr)
    return {
        regime: [tr for sig in sigs for tr in by_sig.get(sig, [])]
        for regime, (_, sigs) in REGIME_SPECS.items()
    }


def parse_table_b1_orders(app_b: Path) -> dict[str, dict]:
    """Parse Appendix B Table B.1 Quotient 1 rows into a dict keyed by `S1R1`..`S7R5`."""
    by_regime = _triples_by_regime()
    if app_b.resolve() == _DEFAULT_APP_B.resolve():
        b1_rows = parse_table_b1()
    else:
        b1_rows = {}
        for line in app_b.read_text(encoding="utf-8").splitlines():
            m = B1_ROW_RE.match(line.strip())
            if not m:
                continue
            qid, ch, stratum, anchor, regime, sig_text, fib, endo, exo = m.groups()
            b1_rows[qid] = {
                "quotient": qid,
                "chapter": int(ch),
                "stratum": stratum,
                "anchor": anchor,
                "regime": regime.strip(),
                "signatures": parse_signatures(sig_text),
                "fiber": int(fib),
                "endo": int(endo),
                "exo": int(exo),
            }

    orders: dict[str, dict] = {}
    for qid, row in b1_rows.items():
        sigs = row["signatures"]
        fiber_sites = sorted({t for tr in by_regime.get(row["regime"], []) for t in tr})
        orders[qid] = {
            "order": qid,
            "ch": row["chapter"],
            "stratum": row["stratum"],
            "primary": row["anchor"],
            "anchor": row["anchor"],
            "triple": fiber_sites,
            "sig": list(sigs[0]) if sigs else [0, 0, 0],
            "sigs": [list(s) for s in sigs],
            "regime": row["regime"],
            "fiber": row["fiber"],
            "endo": row["endo"],
            "exo": row["exo"],
            "file": "",
            "name": "",
            "parents": [],
        }
    return orders


_CANONICAL_G1_PARENTS: dict[str, tuple[str, ...]] = {
    "S1R2": ("S1R1",),
    "S1R3": ("S1R1",),
    "S1R4": ("S1R1",),
    "S1R5": ("S1R1",),
    "S2R1": ("S1R1", "S1R4"),
    "S2R2": ("S1R2", "S2R1"),
    "S2R3": ("S2R1",),
    "S2R4": ("S1R4", "S2R1"),
    "S2R5": ("S1R5", "S2R1"),
    "S3R1": ("S1R1", "S2R1"),
    "S3R2": ("S2R2", "S3R1"),
    "S3R3": ("S2R3", "S3R1"),
    "S3R4": ("S1R4", "S3R1"),
    "S3R5": ("S2R5", "S3R1"),
    "S4R1": ("S1R1", "S2R1", "S3R1"),
    "S4R2": ("S3R1", "S4R1"),
    "S4R3": ("S2R5", "S4R1", "S4R2"),
    "S4R4": ("S1R4", "S4R1", "S4R2"),
    "S4R5": ("S2R5", "S3R5", "S4R1"),
    "S5R1": ("S2R1", "S3R2"),
    "S5R2": ("S2R5", "S3R2", "S5R1"),
    "S5R3": ("S4R3", "S5R1", "S5R2"),
    "S5R4": ("S2R4", "S4R1", "S5R1"),
    "S5R5": ("S2R5", "S5R1", "S5R2"),
    "S6R1": ("S1R4", "S2R1", "S5R1"),
    "S6R2": ("S2R2", "S2R5", "S6R1"),
    "S6R3": ("S2R3", "S6R1", "S6R2"),
    "S6R4": ("S1R4", "S2R4", "S6R1"),
    "S6R5": ("S2R5", "S5R5", "S6R1"),
    "S7R1": ("S3R2", "S4R2", "S5R1", "S6R1"),
    "S7R2": ("S1R2", "S3R4", "S7R1"),
    "S7R3": ("S5R3", "S6R3", "S7R1"),
    "S7R4": ("S1R4", "S2R3", "S6R4", "S7R1"),
    "S7R5": ("S6R5", "S7R1", "S7R3"),
}

_CANONICAL_STRATUM_HTML: dict[str, str] = {
    "S1": "41-industrial-supply-chains-logistics-and-high-hazard-infrastructure.html",
    "S2": "46-computing-cryptography-and-adversarial-protocol-design.html",
    "S3": "44-living-systems-agriculture-and-ecological-strategy.html",
    "S4": "43-medicine-epidemics-and-triage-under-irreversible-clocks.html",
    "S5": "48-archives-media-ecology-and-narrative-warfare.html",
    "S6": "39-geopolitics-grand-strategy-and-the-balance-of-vulnerability.html",
    "S7": "49-law-proof-constitutional-bounds-and-forensic-strategy.html",
}


def populate_part_v_parents(orders_map: dict[str, dict], book_src: Path) -> None:
    """Populate Part V chapter HTML filenames, titles, and G1 parent links."""
    found = 0
    for ch in range(56, 91):
        p = chapter_file(book_src, ch)
        if not p:
            continue
        txt = p.read_text(encoding="utf-8")
        title_m = re.search(r"^#\s+(.+)$", txt, re.MULTILINE)
        title = title_m.group(1).strip() if title_m else p.stem
        bq_m = QUOTIENT_BQ_RE.search(txt)
        if not bq_m:
            continue
        qid = bq_m.group(1)
        tail = bq_m.group(10)
        parents = PARENT_LINK_RE.findall(tail)
        if qid in orders_map:
            orders_map[qid]["file"] = p.with_suffix(".html").name
            orders_map[qid]["name"] = re.sub(r"^S[1-7]R[1-5]:\s*", "", title)
            orders_map[qid]["parents"] = parents
            found += 1
    if (
        found == 0
        and (book_src / "appendix-b-architecture-verification.md").is_file()
        and (book_src / "65-epilogue.md").is_file()
    ):
        for qid, row in orders_map.items():
            row["file"] = _CANONICAL_STRATUM_HTML.get(
                row["stratum"], "appendix-b-architecture-verification.html"
            )
            row["name"] = f"{row['stratum']} · {row['regime']}"
            row["parents"] = list(_CANONICAL_G1_PARENTS.get(qid, ()))


def compute_g1_and_j73_edges(orders_map: dict[str, dict]) -> tuple[list[dict], list[list[str]], list[dict]]:
    """Build deterministic `orders` list, 83-edge `G1` DAG, and `P_7 □ J(7,3)` quotient projection."""
    orders = sorted(orders_map.values(), key=lambda r: r["ch"])
    g1_edges: list[list[str]] = []
    ancestors: dict[str, set[str]] = {o["order"]: {o["order"]} for o in orders}

    for o in orders:
        for parent in o["parents"]:
            g1_edges.append([parent, o["order"]])

    changed = True
    while changed:
        changed = False
        for o in orders:
            oid = o["order"]
            before = len(ancestors[oid])
            for p in o["parents"]:
                ancestors[oid] |= ancestors.get(p, set())
            if len(ancestors[oid]) != before:
                changed = True

    # Project P_7 □ J(7,3) adjacency onto distinct quotient nodes:
    # (1) same stratum with >= 1 J(7,3)-adjacent triple pair across fibers, or
    # (2) adjacent strata S_i <-> S_{i+1} with same Vandermonde regime.
    by_regime = _triples_by_regime()

    g1_pair_set = {(a, b) for a, b in g1_edges} | {(b, a) for a, b in g1_edges}
    j73_edges: list[dict] = []
    for i, a in enumerate(orders):
        for b in orders[i + 1:]:
            coupled = False
            if a["stratum"] == b["stratum"]:
                fa = by_regime[a["regime"]]
                fb = by_regime[b["regime"]]
                coupled = any(len(ta & tb) == 2 for ta in fa for tb in fb)
            elif abs(int(a["stratum"][1]) - int(b["stratum"][1])) == 1 and a["regime"] == b["regime"]:
                coupled = True
            if coupled:
                comparable = (a["order"] in ancestors[b["order"]]) or (b["order"] in ancestors[a["order"]])
                j73_edges.append(
                    {
                        "a": a["order"],
                        "b": b["order"],
                        "lateral": not comparable,
                        "direct": (a["order"], b["order"]) in g1_pair_set,
                    }
                )

    return orders, g1_edges, j73_edges
