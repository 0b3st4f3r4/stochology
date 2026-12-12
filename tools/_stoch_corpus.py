#!/usr/bin/env python3
"""Shared book-src parsing and Quotient 1 topology helpers for platform scripts."""
from __future__ import annotations

import itertools
import re
from pathlib import Path

TABLE_B1_ROW_RE = re.compile(
    r"^\|\s*`(S[1-7]R[1-5])`\s*\|\s*(\d+)\s*\|\s*`(S[1-7])`\s*\|\s*`(T[1-7])`\s*\|\s*"
    r"([^|]+?)\s*\|\s*`([^`]+)`\s*\|\s*`(\d+)\s*\((\d+)/(\d+)\)`\s*\|"
)
QUOTIENT_BQ_RE = re.compile(
    r"^>\s*Quotient `(S[1-7]R[1-5])` of Part V · Stratum ([IVX]+) \(`(T[1-7])\*`\) · "
    r"Chapter (\d{2}) · Regime `([^`]+)` · Signatures `([^`]+)` · Fiber `(\d+)` triples? \(`(\d+)` endogenous, `(\d+)` exogenous\) · (.+)$",
    re.MULTILINE,
)
PARENT_LINK_RE = re.compile(r"\[(S[1-7]R[1-5])\]\([^)]+\)")
CITE_YEAR_RE = re.compile(r"\*\*([^*]+)\*\*\s*\(([^)]+)\)\.?\s*(.*)$")

EPI_SITES = {"T1", "T2", "T3"}
VITAL_SITES = {"T4", "T5"}
GOV_SITES = {"T6", "T7"}
ALL_SITES = tuple(f"T{i}" for i in range(1, 8))


def clean_md_inline(s: str) -> str:
    """Strip inline Markdown escapes, code fences, and links while keeping label text."""
    s = re.sub(r"\\_", "_", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"[`*]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def extract_cite_keys(author_raw: str, year: str) -> list[str]:
    """Derive primary-author and author-pair citation lookup keys (`surname:year`)."""
    yr_m = re.search(r"\b(\d{4}[a-z]?)\b", year)
    if not yr_m:
        return []
    yr = yr_m.group(1)
    first_tok = re.split(r"[,&]", author_raw)[0].strip().split()
    keys: list[str] = []
    if first_tok:
        lead = re.sub(r"[^a-z0-9-]", "", first_tok[-1].lower())
        if len(first_tok) >= 2 and first_tok[-1].endswith("."):
            lead = re.sub(r"[^a-z0-9-]", "", first_tok[0].lower())
        if lead:
            keys.append(f"{lead}:{yr}")
    parts = [p.strip() for p in re.split(r"\s*&\s*|\band\b", author_raw) if p.strip()]
    if len(parts) == 2:
        p1 = re.split(r"[,\s]", parts[0])[0].lower()
        p2 = re.split(r"[,\s]", parts[1].strip())[0].lower()
        p1 = re.sub(r"[^a-z0-9-]", "", p1)
        p2 = re.sub(r"[^a-z0-9-]", "", p2)
        if p1 and p2:
            keys.append(f"{p1}+{p2}:{yr}")
    return keys


def extract_claim_source_key(src_str: str) -> str | None:
    """Extract canonical lookup key from Appendix D's Source cell (`Surname ... YYYY`)."""
    m = re.search(r"^([A-Z][A-Za-zÀ-ÿ'’-]+).*?(\d{4}[a-z]?)", src_str.strip())
    if not m:
        return None
    return f"{m.group(1).lower()}:{m.group(2)}"


def group_source_aliases(sources: dict[str, dict]) -> tuple[list[tuple[str, dict]], dict[str, str]]:
    """Collapse alias lookup keys pointing to the same bibliography entry cleanly."""
    canonical_entries: dict[int, tuple[str, dict]] = {}
    key_to_canon: dict[str, str] = {}
    seen_payloads: dict[tuple, str] = {}

    for k, entry in sources.items():
        sig = (entry["author"], entry["year"], entry.get("doi", ""), entry["entry"])
        if id(entry) in canonical_entries:
            canon_k, _ = canonical_entries[id(entry)]
            if len(k) > len(canon_k):
                canonical_entries[id(entry)] = (k, entry)
                seen_payloads[sig] = k
        elif sig in seen_payloads:
            canon_k = seen_payloads[sig]
            if len(k) > len(canon_k):
                seen_payloads[sig] = k
                canon_k = k
            canonical_entries[id(entry)] = (canon_k, entry)
        else:
            canonical_entries[id(entry)] = (k, entry)
            seen_payloads[sig] = k

    for k, entry in sources.items():
        sig = (entry["author"], entry["year"], entry.get("doi", ""), entry["entry"])
        key_to_canon[k] = seen_payloads[sig]

    unique_list = sorted(
        {seen_payloads[(e["author"], e["year"], e.get("doi", ""), e["entry"])]: e for e in sources.values()}.items()
    )
    return unique_list, key_to_canon


def chapter_part(ch: int) -> str:
    """Map chapter number `0..99` to Part label (`Prologue`, `I`..`VII`, or `Other`)."""
    if ch == 0:
        return "Prologue"
    if 1 <= ch <= 8:
        return "I"
    if 9 <= ch <= 26:
        return "II"
    if 27 <= ch <= 41:
        return "III"
    if 42 <= ch <= 50:
        return "IV"
    if 51 <= ch <= 85:
        return "V"
    if 86 <= ch <= 92:
        return "VI"
    if 93 <= ch <= 99:
        return "VII"
    return "Other"


def chapter_file(book_src: Path, ch: int) -> Path | None:
    """Resolve `book-src/NN-*.md` for chapter integer `ch`."""
    hits = sorted(book_src.glob(f"{ch:02d}-*.md"))
    return hits[0] if hits else None


def _sig(tr: frozenset[str]) -> tuple[int, int, int]:
    return (
        sum(1 for t in tr if t in EPI_SITES),
        sum(1 for t in tr if t in VITAL_SITES),
        sum(1 for t in tr if t in GOV_SITES),
    )


def _regime_of_sig(sig: tuple[int, int, int]) -> str:
    if sig == (1, 1, 1):
        return "Trans-Triadic Keystone"
    if sig == (3, 0, 0):
        return "Pure Epistemic Concentration"
    if sig[2] == 0:
        return "Governance Axial Exposure"
    if sig[1] == 0:
        return "Vital Axial Exposure"
    return "Epistemic Axial Exposure"


def parse_table_b1_orders(app_b: Path) -> dict[str, dict]:
    """Parse Appendix B Table B.1 Quotient 1 rows into a dict keyed by `S1R1`..`S7R5`."""
    all_triples = [frozenset(c) for c in itertools.combinations(ALL_SITES, 3)]
    by_regime: dict[str, list[frozenset[str]]] = {}
    for tr in all_triples:
        by_regime.setdefault(_regime_of_sig(_sig(tr)), []).append(tr)

    orders: dict[str, dict] = {}
    for line in app_b.read_text(encoding="utf-8").splitlines():
        m = TABLE_B1_ROW_RE.match(line.strip())
        if not m:
            continue
        qid, ch, stratum, anchor, regime, sig_text, fib, endo, exo = m.groups()
        sigs = sorted({(int(e), int(v), int(g)) for e, v, g in re.findall(r"\((\d),\s*(\d),\s*(\d)\)", sig_text)})
        fiber_triples = by_regime.get(regime.strip(), [])
        fiber_sites = sorted({t for tr in fiber_triples for t in tr})
        orders[qid] = {
            "order": qid,
            "ch": int(ch),
            "stratum": stratum,
            "primary": anchor,
            "anchor": anchor,
            "triple": fiber_sites,
            "sig": list(sigs[0]) if sigs else [0, 0, 0],
            "sigs": [list(s) for s in sigs],
            "regime": regime.strip(),
            "fiber": int(fib),
            "endo": int(endo),
            "exo": int(exo),
            "file": "",
            "name": "",
            "parents": [],
        }
    return orders


def populate_part_v_parents(orders_map: dict[str, dict], book_src: Path) -> None:
    """Populate Part V chapter HTML filenames, titles, and G1 parent links from `book-src/51..85`."""
    for ch in range(51, 86):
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


def _quotient_idx(qid: str) -> int:
    return (int(qid[1]) - 1) * 5 + (int(qid[3]) - 1)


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
    all_triples = [frozenset(c) for c in itertools.combinations(ALL_SITES, 3)]
    by_regime: dict[str, list[frozenset[str]]] = {}
    for tr in all_triples:
        by_regime.setdefault(_regime_of_sig(_sig(tr)), []).append(tr)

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
                j73_edges.append({"a": a["order"], "b": b["order"], "lateral": not comparable})

    return orders, g1_edges, j73_edges
