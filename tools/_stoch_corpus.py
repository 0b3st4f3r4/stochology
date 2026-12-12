"""Shared stdlib-only corpus parsing helpers for Stochology tooling."""
from __future__ import annotations

import glob
import re
from pathlib import Path
from typing import Any

B1_ROW_RE = re.compile(r"^\| `(L\d\d)` \| (\d+) \| `(S\d)` \|")
PARENT_LINK_RE = re.compile(r"\[Layer\s+(\d+)\]\([^)]+\)")
_CITE_KEY_YEAR_RE = re.compile(r"([12]\d{3}[a-z]?)")
_CITE_KEY_WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ\-]+")


def chapter_part(num: int) -> str:
    """Map chapter number 0..99 to its manuscript part label."""
    if num == 0:
        return "Prologue"
    if 1 <= num <= 8:
        return "I"
    if 9 <= num <= 26:
        return "II"
    if 27 <= num <= 41:
        return "III"
    if 42 <= num <= 50:
        return "IV"
    if 51 <= num <= 85:
        return "V"
    if 86 <= num <= 92:
        return "VI"
    if 93 <= num <= 99:
        return "VII"
    return "Other"


def clean_md_inline(s: str) -> str:
    """Strip inline markdown escapes, links, and collapse whitespace."""
    s = re.sub(r"\\([_\[\]{}*])", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def parse_table_b1_orders(app_b_path: Path) -> dict[str, dict[str, Any]]:
    """Parse the 35-row Table B.1 order matrix from Appendix B."""
    orders_map: dict[str, dict[str, Any]] = {}
    for line in app_b_path.read_text(encoding="utf-8").splitlines():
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
            "name": clean_md_inline(cells[3]),
            "primary": cells[4].strip("`"),
            "triple": sorted(re.findall(r"T\d", cells[5])),
            "sig": sig,
            "regime": cells[7].strip(),
            "parents": [],
        }
    return orders_map


def populate_part_v_parents(orders_map: dict[str, dict[str, Any]], book_src: Path) -> None:
    """Attach chapter filenames and Cone(L_i) parent links from Part V chapter blockquotes."""
    for path_str in sorted(glob.glob(str(book_src / "[5-8][0-9]-*.md"))):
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
        orders_map[order]["parents"] = sorted(
            {f"L{int(x):02d}" for x in PARENT_LINK_RE.findall("\n".join(bq_lines))}
        )


def compute_g1_and_j73_edges(
    orders_map: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[list[str]], list[dict[str, Any]]]:
    """Compute sorted orders, directed G1 edges, and Johnson J(7,3) coupling edges."""
    orders = [orders_map[k] for k in sorted(orders_map)]
    g1_edges: list[list[str]] = []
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
    j73_edges: list[dict[str, Any]] = []
    for i in range(len(orders)):
        for j in range(i + 1, len(orders)):
            a, b = orders[i], orders[j]
            if len(set(a["triple"]) & set(b["triple"])) == 2:
                comparable = (b["order"] in get_anc(a["order"])) or (a["order"] in get_anc(b["order"]))
                direct = ((a["order"], b["order"]) in g1_set) or ((b["order"], a["order"]) in g1_set)
                j73_edges.append({"a": a["order"], "b": b["order"], "lateral": not comparable, "direct": direct})
    return orders, g1_edges, j73_edges


def extract_cite_keys(lead: str, year: str) -> list[str]:
    """Generate normalized citation lookup keys from an Appendix C author lead and year."""
    clean_lead = re.sub(r"[^A-Za-zÀ-ÖØ-öø-ÿ'\-\s,&]", " ", lead).strip()
    parts = [p.strip() for p in re.split(r"\s*&\s*|,\s*", clean_lead) if p.strip()]
    surnames = [p for p in parts if not re.match(r"^(?:[A-Z]\.?)+$", p)]
    if not surnames:
        surnames = parts[:1]
    keys: list[str] = []
    ym = _CITE_KEY_YEAR_RE.search(year)
    y = ym.group(1) if ym else re.sub(r"\s+", "", year)
    if surnames:
        s0 = surnames[0].split()[0].lower()
        keys.append(f"{s0}:{y}")
        if len(surnames) >= 2:
            s1 = surnames[1].split()[0].lower()
            keys.append(f"{s0}+{s1}:{y}")
    return keys


def extract_claim_source_key(source_label: str) -> str | None:
    """Extract the primary `surname:year` lookup key from an Appendix D source label."""
    ym = _CITE_KEY_YEAR_RE.search(source_label)
    first_word = _CITE_KEY_WORD_RE.findall(source_label)
    if ym and first_word:
        return f"{first_word[0].lower()}:{ym.group(1)}"
    return None


def group_source_aliases(
    sources_map: dict[str, dict[str, Any]],
) -> tuple[list[tuple[str, dict[str, Any]]], dict[str, str]]:
    """Deduplicate aliased source entries deterministically by content key rather than object id()."""
    by_content: dict[tuple[str, str, str, str], tuple[dict[str, Any], list[str]]] = {}
    for k, entry in sources_map.items():
        content_key = (
            str(entry.get("author", "")),
            str(entry.get("year", "")),
            str(entry.get("doi", "")),
            str(entry.get("entry", "")),
        )
        if content_key not in by_content:
            by_content[content_key] = (entry, [])
        by_content[content_key][1].append(k)

    canonical_entries: list[tuple[str, dict[str, Any]]] = []
    alias_to_id: dict[str, str] = {}
    for entry, keys in by_content.values():
        cid = sorted(keys)[0]
        for k in keys:
            alias_to_id[k] = cid
        canonical_entries.append((cid, entry))
    canonical_entries.sort(key=lambda pair: pair[0])
    return canonical_entries, alias_to_id
