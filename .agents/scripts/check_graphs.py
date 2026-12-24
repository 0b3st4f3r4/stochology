#!/usr/bin/env python3
"""Deterministic Part V graph verifier for Quotient 1 (`S1R1`-`S7R5`, 245 configurations).

Validates:
  1. Appendix B Table B.0a (S0 meta-quotients S0R1..S0R5, Ch. 51..55) and Table B.1 (35 quotient cells S1R1..S7R5 mapped monotonically to Ch. 56..90),
     Vandermonde fiber decomposition (12+9+9+4+1 = 35 per stratum, 7 x 35 = 245 total),
     and endogenous/exogenous bipartition (15+20 = 35 per stratum, 105+140 = 245 total).
  2. Full parity between Table B.1 rows and each Part V chapter's `> Quotient` blockquote.
  3. 35-node G1 dependency DAG: 83 directed edges, acyclicity, unique root S1R1,
     exact 8 sinks (S1R3, S3R3, S4R4, S4R5, S5R4, S7R2, S7R4, S7R5),
     |Cone(S7R1)| = 12, |Cone(S7R5)| = 24, 11 external nodes with direct parents in Cone(S7R5),
     and zero-axis upstream inheritance across Cone(Q_i) for all R2/R3/R4/R5 nodes.
  4. Johnson graph J(7,3) (35 triples, 12-regular, 210 undirected edges) and product graphs
     P_7 □ J(7,3) (1,680 edges) and K_7 □ J(7,3) (18-regular, 2,205 edges).
"""

from __future__ import annotations

import argparse
import itertools
import re
import sys
from collections import deque
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from _common import (
    BOOK_SRC,
    VALID_LAYOUTS,
    add_report_args,
    emit_cli_report,
    load_active_layout,
    strip_non_prose,
)

APP_B = BOOK_SRC / "appendix-b-architecture-verification.md"

EPI_SITES = {"T1", "T2", "T3"}
VITAL_SITES = {"T4", "T5"}
GOV_SITES = {"T6", "T7"}
ALL_SITES = tuple(f"T{i}" for i in range(1, 8))

STRATUM_ANCHORS = {
    "S1": "T5",
    "S2": "T1",
    "S3": "T4",
    "S4": "T2",
    "S5": "T3",
    "S6": "T6",
    "S7": "T7",
}
ROMAN_TO_STRATUM = {"I": "S1", "II": "S2", "III": "S3", "IV": "S4", "V": "S5", "VI": "S6", "VII": "S7"}
EXPECTED_SINKS = {"S1R3", "S3R3", "S4R4", "S4R5", "S5R4", "S7R2", "S7R4", "S7R5"}
EXPECTED_CONE_SIZES: dict[str, int] = {
    "S1R1": 1, "S1R2": 2, "S1R3": 2, "S1R4": 2, "S1R5": 2,
    "S2R1": 3, "S2R2": 5, "S2R3": 4, "S2R4": 4, "S2R5": 5,
    "S3R1": 4, "S3R2": 7, "S3R3": 6, "S3R4": 5, "S3R5": 7,
    "S4R1": 5, "S4R2": 6, "S4R3": 9, "S4R4": 7, "S4R5": 9,
    "S5R1": 8, "S5R2": 11, "S5R3": 15, "S5R4": 11, "S5R5": 12,
    "S6R1": 9, "S6R2": 12, "S6R3": 14, "S6R4": 11, "S6R5": 14,
    "S7R1": 12, "S7R2": 14, "S7R3": 21, "S7R4": 16, "S7R5": 24,
}

REGIME_SPECS = {
    "Trans-Triadic Keystone": (12, {(1, 1, 1)}),
    "Governance Axial Exposure": (9, {(2, 1, 0), (1, 2, 0)}),
    "Vital Axial Exposure": (9, {(2, 0, 1), (1, 0, 2)}),
    "Epistemic Axial Exposure": (4, {(0, 2, 1), (0, 1, 2)}),
    "Pure Epistemic Concentration": (1, {(3, 0, 0)}),
}
REGIME_ZERO_AXES = {
    "Trans-Triadic Keystone": (),
    "Governance Axial Exposure": ("G",),
    "Vital Axial Exposure": ("V",),
    "Epistemic Axial Exposure": ("E",),
    "Pure Epistemic Concentration": ("V", "G"),
}

B0A_ROW_RE = re.compile(
    r"^\|\s*`(S0R[1-5])`\s*\|\s*(\d+)\s*\|\s*`S0`\s*\|\s*`Δ`\s*\|\s*([^|]+?)\s*\|\s*`([^`]+)`\s*\|\s*`(\d+)`\s*\|\s*`\((\d,\d,\d,\d,\d)\)`\s*\|\s*`(\d+)\s*/\s*(\d+)`\s*\|"
)
B0B_ROW_RE = re.compile(
    r"^\|\s*`(M\d{2})`\s*\|\s*\[`(S0R[1-5])`[^]]*\]\([^)]+\)\s*\|\s*`R[1-5] \([^)]+\)`\s*\|\s*`\{(S[1-7]), (S[1-7]), (S[1-7])\}`\s*\|\s*`\{(T[1-7]), (T[1-7]), (T[1-7])\}`\s*\|\s*`(\d)`\s*\|"
)
META_BQ_RE = re.compile(
    r"^>\s*Meta-Quotient `(S0R[1-5])` of Part V · Stratum 0 \(`Δ`\) · Chapter (\d{2}) · "
    r"Regime `([^`]+)` · Signatures `([^`]+)` · Fiber `(\d+)` stratum-triples? \(`(\d+)` end-to-end, `(\d+)` contiguous\)\.\s*(.+)$"
)
META_PARENT_RE = re.compile(r"\[(S0R[1-5])\]\([^)]+\)")
B1_ROW_RE = re.compile(
    r"^\|\s*`(S[1-7]R[1-5])`\s*\|\s*(\d+)\s*\|\s*`(S[1-7])`\s*\|\s*`(T[1-7])`\s*\|\s*([^|]+?)\s*\|\s*`([^`]+)`\s*\|\s*`(\d+)\s*\((\d+)/(\d+)\)`\s*\|"
)
BQ_RE = re.compile(
    r"^>\s*Quotient `(S[1-7]R[1-5])` of Part V · Stratum ([IVX]+) \(`(T[1-7])\*`\) · Chapter (\d{2}) · "
    r"Regime `([^`]+)` · Signatures `([^`]+)` · Fiber `(\d+)` triples? \(`(\d+)` endogenous, `(\d+)` exogenous\) · (.+)$"
)
SIG_RE = re.compile(r"\((\d),\s*(\d),\s*(\d)\)")
PARENT_LINK_RE = re.compile(r"\[(S[1-7]R[1-5])\]\([^)]+\)")
STRAY_BQ_RE = re.compile(r"^>\s*(?:Meta-)?Quotient\s+")


def quotient_idx(qid: str) -> int:
    return (int(qid[1]) - 1) * 5 + (int(qid[3]) - 1)


def triple_signature(triple: frozenset[str]) -> tuple[int, int, int]:
    return (
        sum(1 for t in triple if t in EPI_SITES),
        sum(1 for t in triple if t in VITAL_SITES),
        sum(1 for t in triple if t in GOV_SITES),
    )


def parse_signatures(text: str) -> list[tuple[int, int, int]]:
    return sorted({(int(e), int(v), int(g)) for e, v, g in SIG_RE.findall(text)})


def parse_table_b1() -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for line_no, line in enumerate(APP_B.read_text(encoding="utf-8").splitlines(), 1):
        m = B1_ROW_RE.match(line.strip())
        if not m:
            continue
        qid, ch, stratum, anchor, regime, sig_text, fib, endo, exo = m.groups()
        rows[qid] = {
            "quotient": qid,
            "idx": quotient_idx(qid),
            "chapter": int(ch),
            "stratum": stratum,
            "anchor": anchor,
            "regime": regime.strip(),
            "signatures": parse_signatures(sig_text),
            "fiber": int(fib),
            "endo": int(endo),
            "exo": int(exo),
            "line": line_no,
        }
    return rows


def parse_part_v_chapters() -> dict[str, dict]:
    chapters: dict[str, dict] = {}
    for path in sorted(BOOK_SRC.glob("[5-9][0-9]-*.md")):
        ch_num = int(path.name[:2])
        if not (56 <= ch_num <= 90):
            continue
        text = path.read_text(encoding="utf-8")
        title = next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), "")
        for line_no, line in enumerate(text.splitlines(), 1):
            m = BQ_RE.match(line.strip())
            if m:
                qid, roman, anchor, ch_bq, regime, sig_text, fib, endo, exo, tail = m.groups()
                parents = PARENT_LINK_RE.findall(tail)
                chapters[qid] = {
                    "quotient": qid,
                    "chapter": int(ch_bq),
                    "file_chapter": ch_num,
                    "file": path.name,
                    "title": title,
                    "stratum": ROMAN_TO_STRATUM[roman],
                    "anchor": anchor,
                    "regime": regime.strip(),
                    "signatures": parse_signatures(sig_text),
                    "fiber": int(fib),
                    "endo": int(endo),
                    "exo": int(exo),
                    "parents": parents,
                    "line": line_no,
                }
                break
    return chapters


def _anchor_axis(site: str) -> int:
    if site in EPI_SITES:
        return 0
    if site in VITAL_SITES:
        return 1
    return 2


def audit_meta_s0(blocking: list[str], *, layout: str = "legacy-105") -> dict:
    """Validate dual Stratum 0 (S0R1-S0R5, Ch. 51-55, Table B.0a/B.0b, J_S(7,3), G_meta)."""
    is_canonical = layout == "canonical-64"
    text = APP_B.read_text(encoding="utf-8")
    b0a: dict[str, dict] = {}
    b0b: list[dict] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        ma = B0A_ROW_RE.match(s)
        if ma:
            qid, ch, reg, sig_txt, fib, span_txt, e2e, ctg = ma.groups()
            b0a[qid] = {
                "chapter": int(ch),
                "regime": reg.strip(),
                "signatures": parse_signatures(sig_txt),
                "fiber": int(fib),
                "span": tuple(int(x) for x in span_txt.split(",")),
                "e2e": int(e2e),
                "contig": int(ctg),
                "line": line_no,
            }
            continue
        mb = B0B_ROW_RE.match(s)
        if mb:
            mid, qid, s1, s2, s3, t1, t2, t3, sp = mb.groups()
            b0b.append({
                "id": mid,
                "quotient": qid,
                "strata": (s1, s2, s3),
                "anchors": (t1, t2, t3),
                "span": int(sp),
                "line": line_no,
            })

    s0_chs: dict[str, dict] = {}
    if not is_canonical:
        for path in sorted(BOOK_SRC.glob("5[1-5]-s0-r[1-5]-*.md")):
            ch_num = int(path.name[:2])
            for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                mq = META_BQ_RE.match(line.strip())
                if mq:
                    qid, ch_bq, reg, sig_txt, fib, e2e, ctg, tail = mq.groups()
                    s0_chs[qid] = {
                        "chapter": int(ch_bq),
                        "file_chapter": ch_num,
                        "file": path.name,
                        "regime": reg.strip(),
                        "signatures": parse_signatures(sig_txt),
                        "fiber": int(fib),
                        "e2e": int(e2e),
                        "contig": int(ctg),
                        "parents": META_PARENT_RE.findall(tail),
                        "line": line_no,
                    }
                    break

    if len(b0a) != 5:
        blocking.append(f"Appendix B Table B.0a has {len(b0a)} meta-quotient rows, expected 5.")
    if len(b0b) != 35:
        blocking.append(f"Appendix B Table B.0b has {len(b0b)} meta-config rows, expected 35.")
    if not is_canonical and len(s0_chs) != 5:
        blocking.append(f"Stratum 0 has {len(s0_chs)} chapters carrying Meta-Quotient blockquotes, expected 5.")

    all_strata = tuple(f"S{i}" for i in range(1, 8))
    all_stratum_triples = list(itertools.combinations(all_strata, 3))
    expected_by_reg: dict[str, list[tuple[str, str, str]]] = {}
    part_counts = {s: 0 for s in all_strata}
    global_span = [0, 0, 0, 0, 0]
    for st in all_stratum_triples:
        sg = [0, 0, 0]
        for s_tok in st:
            sg[_anchor_axis(STRATUM_ANCHORS[s_tok])] += 1
            part_counts[s_tok] += 1
        sg_t = tuple(sg)
        w = int(st[2][1]) - int(st[0][1])
        global_span[w - 2] += 1
        reg_name = next((rn for rn, (_, sgs) in REGIME_SPECS.items() if sg_t in sgs), "")
        expected_by_reg.setdefault(reg_name, []).append(st)

    if tuple(global_span) != (5, 8, 9, 8, 5):
        blocking.append(f"Stratum 0 span palindrome {tuple(global_span)} != (5, 8, 9, 8, 5)")
    if any(c != 15 for c in part_counts.values()):
        blocking.append(f"Stratum 0 participation counts {part_counts} != 15 each")
    js_edges = sum(1 for a, b in itertools.combinations(all_stratum_triples, 2) if len(set(a) & set(b)) == 2)
    if js_edges != 210:
        blocking.append(f"J_S(7,3) edge count {js_edges} != 210")

    reg_order = [
        ("S0R1", 51, "Trans-Triadic Keystone"),
        ("S0R2", 52, "Governance Axial Exposure"),
        ("S0R3", 53, "Vital Axial Exposure"),
        ("S0R4", 54, "Epistemic Axial Exposure"),
        ("S0R5", 55, "Pure Epistemic Concentration"),
    ]
    g_meta_edges = 0
    for qid, exp_ch, exp_reg in reg_order:
        if qid not in b0a:
            blocking.append(f"Table B.0a missing {qid}")
            continue
        row = b0a[qid]
        exp_fib, exp_sigs = REGIME_SPECS[exp_reg]
        exp_trs = expected_by_reg.get(exp_reg, [])
        exp_span = tuple(sum(1 for t in exp_trs if int(t[2][1]) - int(t[0][1]) == w) for w in range(2, 7))
        if row["chapter"] != exp_ch:
            blocking.append(f"{qid}: Table B.0a chapter {row['chapter']} != {exp_ch}")
        if row["regime"] != exp_reg or set(row["signatures"]) != exp_sigs:
            blocking.append(f"{qid}: Table B.0a regime/signatures mismatch")
        if row["fiber"] != exp_fib or row["span"] != exp_span or row["e2e"] != exp_span[4] or row["contig"] != exp_span[0]:
            blocking.append(f"{qid}: Table B.0a fiber/span {row['fiber']}/{row['span']} != {exp_fib}/{exp_span}")
        if is_canonical:
            continue
        if qid not in s0_chs:
            blocking.append(f"{qid}: missing Meta-Quotient blockquote in Ch. {exp_ch}")
            continue
        ch = s0_chs[qid]
        if ch["chapter"] != ch["file_chapter"]:
            blocking.append(f"{qid}: blockquote chapter {ch['chapter']} != filename {ch['file']}")
        for key in ("chapter", "regime", "signatures", "fiber", "e2e", "contig"):
            if ch[key] != row[key]:
                blocking.append(f"{qid}: Table B.0a {key}={row[key]!r} != blockquote {ch[key]!r}")
        exp_parents = [] if qid == "S0R1" else ["S0R1"]
        if ch["parents"] != exp_parents:
            blocking.append(f"{qid}: G_meta parents {ch['parents']} != {exp_parents}")
        g_meta_edges += len(ch["parents"])

    seen_b0b = set()
    for r in b0b:
        if r["strata"] in seen_b0b:
            blocking.append(f"Table B.0b duplicate triple {r['strata']}")
        seen_b0b.add(r["strata"])
        exp_anc = tuple(sorted(STRATUM_ANCHORS[s] for s in r["strata"]))
        if r["anchors"] != exp_anc:
            blocking.append(f"{r['id']}: Table B.0b anchors {r['anchors']} != {exp_anc}")
        exp_w = int(r["strata"][2][1]) - int(r["strata"][0][1])
        if r["span"] != exp_w:
            blocking.append(f"{r['id']}: Table B.0b span {r['span']} != {exp_w}")
    if seen_b0b != set(all_stratum_triples):
        blocking.append(f"Table B.0b does not exhaust C(S,3) ({len(seen_b0b)}/35)")

    return {
        "meta_quotients": len(b0a),
        "meta_configurations": len(b0b),
        "g_meta_edges": g_meta_edges,
        "j_s73_edges": js_edges,
        "span_palindrome": list(global_span),
    }


def _audit_johnson_products(all_triples: list[frozenset[str]], blocking: list[str]) -> tuple[int, int, int]:
    """Validate J(7,3) (12-reg, 210 edges), P_7 □ J(7,3) (1680 edges), and K_7 □ J(7,3) (2205 edges)."""
    j73_edges = sum(1 for a, b in itertools.combinations(all_triples, 2) if len(a & b) == 2)
    j73_degs = {sum(1 for b in all_triples if len(a & b) == 2) for a in all_triples}
    if j73_edges != 210 or j73_degs != {12}:
        blocking.append(f"J(7,3) invariants broken: edges={j73_edges}, degrees={j73_degs}")
    j73_deg = next(iter(j73_degs)) if len(j73_degs) == 1 else -1
    p7_j73_edges = 7 * j73_edges + 6 * len(all_triples)
    k7_j73_edges = (7 * len(all_triples) * (j73_deg + 6)) // 2 if j73_deg >= 0 else -1
    if p7_j73_edges != 1680:
        blocking.append(f"P_7 □ J(7,3) edge count = {p7_j73_edges}, expected 1680")
    if k7_j73_edges != 2205:
        blocking.append(f"K_7 □ J(7,3) edge count = {k7_j73_edges}, expected 2205")
    return j73_edges, p7_j73_edges, k7_j73_edges


def _check_stray_canonical_blockquotes(blocking: list[str]) -> None:
    """Reject stray `> Quotient ` or `> Meta-Quotient ` blockquotes on chapters 00..65."""
    for path in sorted(BOOK_SRC.glob("[0-9][0-9]-*.md")):
        m = re.match(r"^(\d{2})-.*\.md$", path.name)
        if not m or int(m.group(1)) > 65:
            continue
        cleaned = strip_non_prose(path.read_text(encoding="utf-8"))
        for line_no, line in enumerate(cleaned.splitlines(), 1):
            if STRAY_BQ_RE.match(line.lstrip()):
                blocking.append(f"{path.name}:{line_no}: stray Quotient/Meta-Quotient blockquote in canonical-64 chapter.")


def validate_graphs(layout: str | None = None) -> dict:
    active_layout = load_active_layout(layout)
    is_canonical = active_layout == "canonical-64"
    b1 = parse_table_b1()
    chs = {} if is_canonical else parse_part_v_chapters()
    blocking: list[str] = []
    meta = audit_meta_s0(blocking, layout=active_layout)

    if len(b1) != 35:
        blocking.append(f"Appendix B Table B.1 has {len(b1)} quotient rows, expected 35.")
    if not is_canonical and len(chs) != 35:
        blocking.append(f"Part V has {len(chs)} chapters carrying Quotient blockquotes, expected 35.")

    all_triples = [frozenset(c) for c in itertools.combinations(ALL_SITES, 3)]
    triples_by_sig: dict[tuple[int, int, int], list[frozenset[str]]] = {}
    for tr in all_triples:
        triples_by_sig.setdefault(triple_signature(tr), []).append(tr)

    total_fib = total_endo = total_exo = 0
    for qid in sorted(b1, key=quotient_idx):
        row = b1[qid]
        if row["stratum"] in STRATUM_ANCHORS and row["anchor"] != STRATUM_ANCHORS[row["stratum"]]:
            blocking.append(f"{qid}: Table B.1 anchor {row['anchor']} != designation {STRATUM_ANCHORS[row['stratum']]}")
        if row["chapter"] != 56 + row["idx"]:
            blocking.append(f"{qid}: chapter {row['chapter']} != {56 + row['idx']}")
        if row["regime"] not in REGIME_SPECS:
            blocking.append(f"{qid}: unknown regime {row['regime']!r}")
            continue
        exp_fib, exp_sigs = REGIME_SPECS[row["regime"]]
        if set(row["signatures"]) != exp_sigs:
            blocking.append(f"{qid}: signatures {row['signatures']} != {sorted(exp_sigs)}")
        fiber_triples = [tr for s in exp_sigs for tr in triples_by_sig.get(s, [])]
        exp_endo = sum(1 for tr in fiber_triples if row["anchor"] in tr)
        exp_exo = len(fiber_triples) - exp_endo
        if (row["fiber"], row["endo"], row["exo"]) != (exp_fib, exp_endo, exp_exo):
            blocking.append(f"{qid}: fiber ({row['fiber']}, {row['endo']}/{row['exo']}) != ({exp_fib}, {exp_endo}/{exp_exo})")
        total_fib += row["fiber"]
        total_endo += row["endo"]
        total_exo += row["exo"]

        if is_canonical:
            continue
        if qid not in chs:
            blocking.append(f"{qid}: missing chapter Quotient blockquote")
            continue
        ch = chs[qid]
        if ch["chapter"] != ch["file_chapter"]:
            blocking.append(f"{qid}: blockquote chapter {ch['chapter']} != filename {ch['file']}")
        for key in ("chapter", "stratum", "anchor", "regime", "signatures", "fiber", "endo", "exo"):
            if ch[key] != row[key]:
                blocking.append(f"{qid}: Table B.1 {key}={row[key]!r} != chapter blockquote {ch[key]!r}")

    if (total_fib, total_endo, total_exo) != (245, 105, 140):
        blocking.append(f"Global product counts {(total_fib, total_endo, total_exo)} != (245, 105, 140)")

    if is_canonical:
        _check_stray_canonical_blockquotes(blocking)
        j73_edges, p7_j73_edges, k7_j73_edges = _audit_johnson_products(all_triples, blocking)
        records = {
            qid: {**b1[qid], "parents": [], "children": [], "cone": [], "cone_size": 0}
            for qid in sorted(b1, key=quotient_idx)
        }
        g1 = {
            "nodes": sorted(b1, key=quotient_idx),
            "edge_count": 0,
            "roots": [],
            "sinks": [],
            "cones": {},
            "cone_s7r5": set(),
            "external_nodes": [],
            "zero_axis_audit": [],
            "j73_edges": j73_edges,
            "p7_j73_edges": p7_j73_edges,
            "k7_j73_edges": k7_j73_edges,
            "records": records,
        }
    else:
        g1 = audit_g1_topology(chs, all_triples, blocking)

    summary = {
        "status": "PASS" if not blocking else "FAIL",
        "meta_quotients": meta["meta_quotients"],
        "meta_configurations": meta["meta_configurations"],
        "g_meta_edges": meta["g_meta_edges"],
        "j_s73_edges": meta["j_s73_edges"],
        "span_palindrome": meta["span_palindrome"],
        "quotients": len(g1["nodes"]),
        "configurations": total_fib,
        "total_part_v_configurations": meta["meta_configurations"] + total_fib,
        "endogenous": total_endo,
        "exogenous": total_exo,
        "g1_edges": g1["edge_count"],
        "roots": g1["roots"],
        "sinks": g1["sinks"],
        "cone_s7r1": len(g1["cones"].get("S7R1", set())),
        "cone_s7r5": len(g1["cone_s7r5"]),
        "external_nodes": g1["external_nodes"],
        "j73_edges": g1["j73_edges"],
        "p7_j73_edges": g1["p7_j73_edges"],
        "k7_j73_edges": g1["k7_j73_edges"],
        "blocking_count": len(blocking),
    }
    if is_canonical:
        summary["layout"] = active_layout
    return {
        "summary": summary,
        "blocking": blocking,
        "zero_axis_inheritance": g1["zero_axis_audit"],
        "quotients": g1["records"],
    }


def _nonzero_upstream_path(
    node: str,
    axis: str,
    valid_parents: dict[str, list[str]],
    chs: dict[str, dict],
) -> tuple[list[str], bool]:
    """Return non-zero ancestors reachable from `node` strictly along non-zero edges and whether `S1R1` is reached."""
    nz_parents = [p for p in valid_parents[node] if axis not in REGIME_ZERO_AXES.get(chs[p]["regime"], ())]
    vis: set[str] = set(nz_parents)
    dq = deque(nz_parents)
    while dq:
        cur = dq.popleft()
        for p in valid_parents[cur]:
            if p not in vis and axis not in REGIME_ZERO_AXES.get(chs[p]["regime"], ()):
                vis.add(p)
                dq.append(p)
    return sorted(vis, key=quotient_idx), "S1R1" in vis


def audit_g1_topology(chs: dict[str, dict], all_triples: list[frozenset[str]], blocking: list[str]) -> dict:
    """Audit G1 DAG topology, stratum monotonicity, full 35-cone coverage, continuous non-zero paths, and product counts."""
    nodes = sorted(chs.keys(), key=quotient_idx)
    children: dict[str, list[str]] = {n: [] for n in nodes}
    valid_parents: dict[str, list[str]] = {n: [] for n in nodes}
    edge_count = 0
    for qid in nodes:
        seen_p: set[str] = set()
        for p in chs[qid]["parents"]:
            if p not in chs:
                blocking.append(f"{qid}: unknown parent {p}")
                continue
            if p == qid:
                blocking.append(f"{qid}: self-loop in G1")
                continue
            if p in seen_p:
                blocking.append(f"{qid}: duplicate parent {p} in blockquote")
                continue
            if int(p[1]) > int(qid[1]):
                blocking.append(f"{qid}: non-monotone stratum parent {p} (stratum {p[1]} > {qid[1]})")
            seen_p.add(p)
            valid_parents[qid].append(p)
            children[p].append(qid)
            edge_count += 1

    if edge_count != 83:
        blocking.append(f"G1 edge count is {edge_count}, expected 83.")

    # Topological sort for acyclicity using strictly validated parents
    in_deg = {n: len(valid_parents[n]) for n in nodes}
    q = deque([n for n in nodes if in_deg[n] == 0])
    topo_order: list[str] = []
    while q:
        u = q.popleft()
        topo_order.append(u)
        for v in children[u]:
            in_deg[v] -= 1
            if in_deg[v] == 0:
                q.append(v)
    if len(topo_order) != len(nodes):
        blocking.append(f"G1 contains a cycle (toposorted {len(topo_order)}/{len(nodes)} nodes).")

    roots = sorted(n for n in nodes if not valid_parents[n])
    if roots != ["S1R1"]:
        blocking.append(f"G1 roots {roots} != ['S1R1']")
    sinks = sorted(n for n in nodes if not children[n])
    if set(sinks) != EXPECTED_SINKS:
        blocking.append(f"G1 sinks {sinks} != {sorted(EXPECTED_SINKS)}")

    # Compute Cone(Q_i) and verify all 35 cones + S1R1 reachability
    cones: dict[str, set[str]] = {}
    for n in nodes:
        vis = {n}
        dq = deque([n])
        while dq:
            cur = dq.popleft()
            for p in valid_parents[cur]:
                if p not in vis:
                    vis.add(p)
                    dq.append(p)
        cones[n] = vis
        if "S1R1" not in vis:
            blocking.append(f"Cone({n}) does not reach root S1R1")
        if n in EXPECTED_CONE_SIZES and len(vis) != EXPECTED_CONE_SIZES[n]:
            blocking.append(f"|Cone({n})| = {len(vis)}, expected {EXPECTED_CONE_SIZES[n]}")

    # Zero-axis upstream inheritance via continuous non-zero paths to S1R1
    zero_axis_audit: list[dict] = []
    for n in nodes:
        reg = chs[n]["regime"]
        zero_axes = REGIME_ZERO_AXES.get(reg, ())
        if not zero_axes:
            continue
        suppliers: dict[str, list[str]] = {}
        for ax in zero_axes:
            supp, reaches_root = _nonzero_upstream_path(n, ax, valid_parents, chs)
            suppliers[ax] = supp
            if not supp or not reaches_root:
                blocking.append(f"{n} ({reg}) lacks non-zero upstream path to S1R1 for zero axis {ax}")
        zero_axis_audit.append({"quotient": n, "zero_axes": list(zero_axes), "cone_size": len(cones[n]), "suppliers": suppliers})

    # External nodes relative to Cone(S7R5)
    cone_s7r5 = cones.get("S7R5", set())
    external_nodes = sorted((n for n in nodes if n not in cone_s7r5), key=quotient_idx)
    if len(external_nodes) != 11:
        blocking.append(f"External nodes outside Cone(S7R5) = {len(external_nodes)}, expected 11")
    for ext in external_nodes:
        in_cone_parents = [p for p in valid_parents[ext] if p in cone_s7r5]
        if not in_cone_parents:
            blocking.append(f"External node {ext} has no parent inside Cone(S7R5)")

    # J(7,3) and product graphs
    j73_edges, p7_j73_edges, k7_j73_edges = _audit_johnson_products(all_triples, blocking)

    records: dict[str, dict] = {}
    for n in nodes:
        records[n] = {
            **chs[n],
            "children": sorted(children[n], key=quotient_idx),
            "cone": sorted(cones[n], key=quotient_idx),
            "cone_size": len(cones[n]),
        }

    return {
        "nodes": nodes,
        "edge_count": edge_count,
        "roots": roots,
        "sinks": sinks,
        "cones": cones,
        "cone_s7r5": cone_s7r5,
        "external_nodes": external_nodes,
        "zero_axis_audit": zero_axis_audit,
        "j73_edges": j73_edges,
        "p7_j73_edges": p7_j73_edges,
        "k7_j73_edges": k7_j73_edges,
        "records": records,
    }


def _resolve_target(report: dict, layer_tok: str | None, stratum_tok: str | None) -> tuple[list[str], str]:
    qs = report["quotients"]
    if stratum_tok:
        s = stratum_tok.strip().upper()
        if re.fullmatch(r"[1-7]", s):
            s = f"S{s}"
        sel = [k for k in sorted(qs, key=quotient_idx) if qs[k]["stratum"] == s]
        return sel, f"Stratum {s}"
    if layer_tok:
        tok = layer_tok.strip().upper()
        if tok in qs:
            return [tok], tok
        if re.fullmatch(r"\d{2}", tok):
            ch = int(tok)
            sel = [k for k, v in qs.items() if v["chapter"] == ch]
            return sel, f"Chapter {ch}"
    return sorted(qs, key=quotient_idx), "All 35 Quotient Chapters"


def format_markdown(report: dict, layer_tok: str | None = None, stratum_tok: str | None = None) -> str:
    s = report["summary"]
    sel, scope = _resolve_target(report, layer_tok, stratum_tok)
    if s.get("layout") == "canonical-64":
        lines = [
            f"# Stochology Appendix B Graph Verification ({scope})",
            "",
            f"- **Status:** `{s['status']}` · Layout: `canonical-64` (Appendix B-only) · Stratum 0: `{s['meta_quotients']}` meta-quotients / `{s['meta_configurations']}` configs (`J_S(7,3)` `{s['j_s73_edges']}` edges, span `{s['span_palindrome']}`) · S1–S7: `{s['quotients']}` quotients / `{s['configurations']}` configs (`{s['endogenous']}` endo + `{s['exogenous']}` exo) · Total: `{s['total_part_v_configurations']}`",
            f"- **Johnson & Product Graphs:** `J(7,3)` `{s['j73_edges']}` edges (12-reg) · `P7□J(7,3)` `{s['p7_j73_edges']}` edges · `K7□J(7,3)` `{s['k7_j73_edges']}` edges (18-reg)",
        ]
    else:
        lines = [
            f"# Stochology Part V Quotient-1 Graph Verification ({scope})",
            "",
            f"- **Status:** `{s['status']}` · Stratum 0: `{s['meta_quotients']}` meta-quotients / `{s['meta_configurations']}` configs (`G_meta` `{s['g_meta_edges']}` edges, `J_S(7,3)` `{s['j_s73_edges']}` edges, span `{s['span_palindrome']}`) · S1–S7: `{s['quotients']}` quotients / `{s['configurations']}` configs (`{s['endogenous']}` endo + `{s['exogenous']}` exo) · Total: `{s['total_part_v_configurations']}`",
            f"- **G1 DAG:** `{s['g1_edges']}` edges · Root: `{', '.join(s['roots'])}` · Sinks (`{len(s['sinks'])}`): `{', '.join(s['sinks'])}`",
            f"- **Cones:** `|Cone(S7R1)| = {s['cone_s7r1']}`, `|Cone(S7R5)| = {s['cone_s7r5']}`, External (`{len(s['external_nodes'])}`): `{', '.join(s['external_nodes'])}`",
            f"- **Johnson & Product Graphs:** `J(7,3)` `{s['j73_edges']}` edges (12-reg) · `P7□J(7,3)` `{s['p7_j73_edges']}` edges · `K7□J(7,3)` `{s['k7_j73_edges']}` edges (18-reg)",
        ]
    if report["blocking"]:
        lines.extend(["", "## Blocking Defects", ""])
        for b in report["blocking"]:
            lines.append(f"- {b}")
    lines.extend(["", "## Quotient Slice", "", "| Quotient | Ch | Stratum | Anchor | Fiber | Parents in G1 | `|Cone|` |", "| :--- | :---: | :---: | :---: | :---: | :--- | :---: |"])
    for qid in sel:
        q = report["quotients"][qid]
        cone_cell = "n/a" if s.get("layout") == "canonical-64" else str(q["cone_size"])
        lines.append(
            f"| `{qid}` | {q['chapter']} | `{q['stratum']}` | `{q['anchor']}*` | `{q['fiber']} ({q['endo']}/{q['exo']})` | `{', '.join(q['parents']) or '—'}` | {cone_cell} |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Part V Quotient 1 G1 DAG and product graphs.")
    parser.add_argument("--layer", help="Target quotient (e.g. S1R1 or chapter 56)")
    parser.add_argument("--stratum", help="Target stratum (e.g. S3)")
    parser.add_argument(
        "--layout",
        choices=VALID_LAYOUTS,
        default=None,
        help="Layout contract to enforce (defaults to reconstruction.toml active_layout).",
    )
    add_report_args(parser)
    args = parser.parse_args()

    return emit_cli_report(
        validate_graphs(layout=load_active_layout(args.layout)),
        lambda r: format_markdown(r, args.layer, args.stratum),
        args.out,
        as_json=args.json,
    )


if __name__ == "__main__":
    raise SystemExit(main())
