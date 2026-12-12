#!/usr/bin/env python3
"""Export Stochology atlas and provenance graphs to Neo4j Cypher and CSV."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from build_web_assets import build_atlas_json, build_provenance_json  # noqa: E402

CHUNK_SIZE = 100
DASHBOARD_JSON = Path(__file__).resolve().parent / "neodash-dashboard.json"
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _chapter_part(num: int) -> str:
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


def _cypher_lit(val: object) -> str:
    """Serialize a Python value as a strict Neo4j Cypher literal."""
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return repr(val)
    if isinstance(val, str):
        return json.dumps(val, ensure_ascii=False)
    if isinstance(val, list):
        return "[" + ", ".join(_cypher_lit(item) for item in val) + "]"
    if isinstance(val, dict):
        pairs: list[str] = []
        for k, v in val.items():
            if not isinstance(k, str) or not _IDENT_RE.match(k):
                raise ValueError(f"Invalid Cypher map key: {k!r}")
            pairs.append(f"{k}: {_cypher_lit(v)}")
        return "{" + ", ".join(pairs) + "}"
    raise TypeError(f"Unsupported Cypher literal type: {type(val).__name__}")


def _chunks(items: list[dict], size: int = CHUNK_SIZE) -> list[list[dict]]:
    if not items:
        return []
    return [items[i : i + size] for i in range(0, len(items), size)]


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def _load_dashboard() -> dict | None:
    if not DASHBOARD_JSON.is_file():
        return None
    obj = json.loads(DASHBOARD_JSON.read_text(encoding="utf-8"))
    return {
        "uuid": obj.get("uuid", "stochology-dual-atlas-v1"),
        "title": obj["title"],
        "version": obj.get("version", "2.4"),
        "user": "neo4j",
        "content": json.dumps(obj, separators=(",", ":"), ensure_ascii=False),
    }


def _collect_data(atlas_only: bool, include_dashboard: bool = True) -> dict:
    atlas = build_atlas_json()

    strata_ids = sorted({o["stratum"] for o in atlas["orders"]})
    strata = [{"id": sid, "rank": int(sid[1:])} for sid in strata_ids]

    timeline_by_site = {t["site"]: t for t in atlas["timeline"]}
    site_ids = sorted({tid for o in atlas["orders"] for tid in o["triple"]} | set(timeline_by_site))
    guard_sites = []
    for tid in site_ids:
        tl = timeline_by_site.get(tid, {})
        guard_sites.append(
            {
                "id": tid,
                "window": tl.get("window", ""),
                "title": tl.get("title", ""),
                "note": tl.get("note", ""),
            }
        )

    chapters_map: dict[int, dict] = {}

    def ensure_chapter(num: int, file_name: str = "") -> None:
        if num not in chapters_map:
            chapters_map[num] = {"num": num, "part": _chapter_part(num), "file": file_name}
        elif file_name and not chapters_map[num]["file"]:
            chapters_map[num]["file"] = file_name

    orders = []
    edges_guards = []
    edges_argued_in = []
    for o in atlas["orders"]:
        sig_e, sig_v, sig_g = o["sig"]
        ensure_chapter(o["ch"], o["file"])
        orders.append(
            {
                "id": o["order"],
                "ch": o["ch"],
                "file": o["file"],
                "stratum": o["stratum"],
                "name": o["name"],
                "primary": o["primary"],
                "regime": o["regime"],
                "sigE": sig_e,
                "sigV": sig_v,
                "sigG": sig_g,
                "sigMin": min(o["sig"]),
            }
        )
        edges_argued_in.append({"order": o["order"], "ch": o["ch"]})
        for tid in o["triple"]:
            edges_guards.append({"order": o["order"], "site": tid, "primary": tid == o["primary"]})

    edges_feeds = [{"from": a, "to": b} for a, b in atlas["g1Edges"]]
    edges_j73 = [
        {"a": e["a"], "b": e["b"], "lateral": bool(e["lateral"]), "direct": bool(e["direct"])}
        for e in atlas["j73Edges"]
    ]

    entry_doors = [{"id": d["id"], "title": d["title"]} for d in atlas["doors"]]
    edges_door_includes = [
        {"door": d["id"], "order": oid} for d in atlas["doors"] for oid in d["orders"]
    ]

    edges_horizon = []
    for t in atlas["timeline"]:
        ensure_chapter(t["laminar"], t["laminarFile"])
        ensure_chapter(t["superposed"], t["superFile"])
        edges_horizon.append({"site": t["site"], "ch": t["laminar"], "kind": "LAMINAR_CH"})
        edges_horizon.append({"site": t["site"], "ch": t["superposed"], "kind": "SUPERPOSED_CH"})

    sources: list[dict] = []
    claims: list[dict] = []
    edges_claim_cites: list[dict] = []
    symbols: list[dict] = []
    theorems: list[dict] = []
    edges_theorem_verifies: list[dict] = []

    if not atlas_only:
        prov = build_provenance_json()

        by_obj: dict[int, tuple[dict, list[str]]] = {}
        for k, entry in prov["sources"].items():
            eid = id(entry)
            if eid not in by_obj:
                by_obj[eid] = (entry, [])
            by_obj[eid][1].append(k)

        alias_to_id: dict[str, str] = {}
        for entry, keys in by_obj.values():
            cid = sorted(keys)[0]
            for k in keys:
                alias_to_id[k] = cid
            sources.append(
                {
                    "id": cid,
                    "author": entry["author"],
                    "year": entry["year"],
                    "entry": entry["entry"],
                    "doi": entry["doi"],
                }
            )
        sources.sort(key=lambda r: r["id"])

        for idx, row in enumerate(prov["ledger"], start=1):
            clid = f"CL{idx:03d}"
            claims.append(
                {
                    "id": clid,
                    "claim": row["claim"],
                    "sourceLabel": row["source"],
                    "report": row["report"],
                }
            )
            ym = re.search(r"([12]\d{3}[a-z]?)", row["source"])
            first_word = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ\-]+", row["source"])
            if ym and first_word:
                key = f"{first_word[0].lower()}:{ym.group(1)}"
                src_id = alias_to_id.get(key)
                if src_id:
                    edges_claim_cites.append({"claim": clid, "source": src_id})

        for idx, sym in enumerate(prov["symbols"], start=1):
            symbols.append(
                {
                    "id": f"SYM{idx:02d}",
                    "plain": sym["plain"],
                    "latex": sym["sym"],
                    "name": sym["name"],
                    "role": sym["role"],
                    "collision": bool(sym["collision"]),
                }
            )

        for item in prov["lean"]:
            theorems.append(
                {
                    "id": item["thm"],
                    "name": item["thm"],
                    "plane": item["plane"],
                    "note": item["note"],
                    "sig": item["sig"],
                    "module": item["module"],
                }
            )
            for ch_num in item["chapters"]:
                ensure_chapter(ch_num)
                edges_theorem_verifies.append({"theorem": item["thm"], "ch": ch_num})

    chapters = [chapters_map[k] for k in sorted(chapters_map)]
    dashboard = _load_dashboard() if include_dashboard else None

    return {
        "atlas_only": atlas_only,
        "dashboard": dashboard,
        "orders": orders,
        "strata": strata,
        "guard_sites": guard_sites,
        "entry_doors": entry_doors,
        "chapters": chapters,
        "edges_argued_in": edges_argued_in,
        "edges_guards": edges_guards,
        "edges_feeds": edges_feeds,
        "edges_j73": edges_j73,
        "edges_door_includes": edges_door_includes,
        "edges_horizon": edges_horizon,
        "sources": sources,
        "claims": claims,
        "edges_claim_cites": edges_claim_cites,
        "symbols": symbols,
        "theorems": theorems,
        "edges_theorem_verifies": edges_theorem_verifies,
    }


def _emit_unwind(lines: list[str], rows: list[dict], cypher_body: str) -> None:
    for chunk in _chunks(rows):
        lines.append(f"UNWIND {_cypher_lit(chunk)} AS row")
        lines.append(cypher_body.rstrip() + ";")
        lines.append("")


def _build_seed_cypher(data: dict) -> str:
    lines: list[str] = [
        "// Stochology Knowledge Graph Seed (Neo4j 5+, zero-APOC, idempotent)",
        "// Generated deterministically by tools/neo4j/export_neo4j.py from book-src/ via tools/build_web_assets.py.",
        "",
        "CREATE CONSTRAINT order_id IF NOT EXISTS FOR (o:Order) REQUIRE o.id IS UNIQUE;",
        "CREATE CONSTRAINT stratum_id IF NOT EXISTS FOR (s:Stratum) REQUIRE s.id IS UNIQUE;",
        "CREATE CONSTRAINT site_id IF NOT EXISTS FOR (t:GuardSite) REQUIRE t.id IS UNIQUE;",
        "CREATE CONSTRAINT door_id IF NOT EXISTS FOR (d:EntryDoor) REQUIRE d.id IS UNIQUE;",
        "CREATE CONSTRAINT chapter_num IF NOT EXISTS FOR (c:Chapter) REQUIRE c.num IS UNIQUE;",
    ]
    if not data["atlas_only"]:
        lines.extend(
            [
                "CREATE CONSTRAINT source_id IF NOT EXISTS FOR (s:Source) REQUIRE s.id IS UNIQUE;",
                "CREATE CONSTRAINT claim_id IF NOT EXISTS FOR (c:Claim) REQUIRE c.id IS UNIQUE;",
                "CREATE CONSTRAINT symbol_id IF NOT EXISTS FOR (s:Symbol) REQUIRE s.id IS UNIQUE;",
                "CREATE CONSTRAINT theorem_id IF NOT EXISTS FOR (t:Theorem) REQUIRE t.id IS UNIQUE;",
            ]
        )
    if data.get("dashboard") is not None:
        lines.append(
            "CREATE CONSTRAINT neodash_dashboard_uuid IF NOT EXISTS FOR (d:_Neodash_Dashboard) REQUIRE d.uuid IS UNIQUE;"
        )
    lines.append("")

    _emit_unwind(
        lines,
        data["strata"],
        "MERGE (s:Stratum {id: row.id})\nSET s.rank = row.rank",
    )
    _emit_unwind(
        lines,
        data["guard_sites"],
        "MERGE (t:GuardSite {id: row.id})\nSET t.window = row.window, t.title = row.title, t.note = row.note",
    )
    _emit_unwind(
        lines,
        data["entry_doors"],
        "MERGE (d:EntryDoor {id: row.id})\nSET d.title = row.title",
    )
    _emit_unwind(
        lines,
        data["chapters"],
        "MERGE (c:Chapter {num: row.num})\n"
        "SET c.part = row.part,\n"
        "    c.file = CASE WHEN row.file <> '' THEN row.file ELSE coalesce(c.file, '') END",
    )
    _emit_unwind(
        lines,
        data["orders"],
        "MERGE (o:Order {id: row.id})\n"
        "SET o.ch = row.ch, o.file = row.file, o.stratum = row.stratum, o.name = row.name,\n"
        "    o.primary = row.primary, o.regime = row.regime,\n"
        "    o.sigE = row.sigE, o.sigV = row.sigV, o.sigG = row.sigG, o.sigMin = row.sigMin\n"
        "WITH o, row\n"
        "MATCH (s:Stratum {id: row.stratum})\n"
        "MERGE (o)-[:IN_STRATUM]->(s)",
    )
    _emit_unwind(
        lines,
        data["edges_argued_in"],
        "MATCH (o:Order {id: row.order}), (c:Chapter {num: row.ch})\nMERGE (o)-[:ARGUED_IN]->(c)",
    )
    _emit_unwind(
        lines,
        data["edges_guards"],
        "MATCH (o:Order {id: row.order}), (t:GuardSite {id: row.site})\n"
        "MERGE (o)-[r:GUARDS]->(t)\nSET r.primary = row.primary",
    )
    _emit_unwind(
        lines,
        data["edges_feeds"],
        "MATCH (a:Order {id: row.from}), (b:Order {id: row.to})\nMERGE (a)-[:FEEDS]->(b)",
    )
    _emit_unwind(
        lines,
        data["edges_j73"],
        "MATCH (a:Order {id: row.a}), (b:Order {id: row.b})\n"
        "MERGE (a)-[r:J73_COUPLES]->(b)\nSET r.lateral = row.lateral, r.direct = row.direct",
    )
    _emit_unwind(
        lines,
        data["edges_door_includes"],
        "MATCH (d:EntryDoor {id: row.door}), (o:Order {id: row.order})\nMERGE (d)-[:INCLUDES]->(o)",
    )
    laminar_rows = [r for r in data["edges_horizon"] if r["kind"] == "LAMINAR_CH"]
    superposed_rows = [r for r in data["edges_horizon"] if r["kind"] == "SUPERPOSED_CH"]
    _emit_unwind(
        lines,
        laminar_rows,
        "MATCH (t:GuardSite {id: row.site}), (c:Chapter {num: row.ch})\nMERGE (t)-[:LAMINAR_CH]->(c)",
    )
    _emit_unwind(
        lines,
        superposed_rows,
        "MATCH (t:GuardSite {id: row.site}), (c:Chapter {num: row.ch})\nMERGE (t)-[:SUPERPOSED_CH]->(c)",
    )

    if not data["atlas_only"]:
        _emit_unwind(
            lines,
            data["sources"],
            "MERGE (s:Source {id: row.id})\n"
            "SET s.author = row.author, s.year = row.year, s.entry = row.entry, s.doi = row.doi",
        )
        _emit_unwind(
            lines,
            data["claims"],
            "MERGE (c:Claim {id: row.id})\n"
            "SET c.claim = row.claim, c.sourceLabel = row.sourceLabel, c.report = row.report",
        )
        _emit_unwind(
            lines,
            data["edges_claim_cites"],
            "MATCH (c:Claim {id: row.claim}), (s:Source {id: row.source})\nMERGE (c)-[:CITES]->(s)",
        )
        _emit_unwind(
            lines,
            data["symbols"],
            "MERGE (s:Symbol {id: row.id})\n"
            "SET s.plain = row.plain, s.latex = row.latex, s.name = row.name,\n"
            "    s.role = row.role, s.collision = row.collision",
        )
        _emit_unwind(
            lines,
            data["theorems"],
            "MERGE (t:Theorem {id: row.id})\n"
            "SET t.name = row.name, t.plane = row.plane, t.note = row.note,\n"
            "    t.sig = row.sig, t.module = row.module",
        )
        _emit_unwind(
            lines,
            data["edges_theorem_verifies"],
            "MATCH (t:Theorem {id: row.theorem}), (c:Chapter {num: row.ch})\nMERGE (t)-[:VERIFIES]->(c)",
        )

    if data.get("dashboard") is not None:
        _emit_unwind(
            lines,
            [data["dashboard"]],
            "MERGE (d:_Neodash_Dashboard {uuid: row.uuid})\n"
            "SET d.title = row.title, d.version = row.version, d.user = row.user,\n"
            "    d.date = datetime(), d.content = row.content",
        )

    return "\n".join(lines).rstrip() + "\n"


def _write_all_csvs(csv_dir: Path, data: dict) -> None:
    _write_csv(
        csv_dir / "orders.csv",
        ["id", "ch", "file", "stratum", "name", "primary", "regime", "sigE", "sigV", "sigG", "sigMin"],
        data["orders"],
    )
    _write_csv(csv_dir / "strata.csv", ["id", "rank"], data["strata"])
    _write_csv(csv_dir / "guard_sites.csv", ["id", "window", "title", "note"], data["guard_sites"])
    _write_csv(csv_dir / "entry_doors.csv", ["id", "title"], data["entry_doors"])
    _write_csv(csv_dir / "chapters.csv", ["num", "part", "file"], data["chapters"])
    _write_csv(csv_dir / "edges_argued_in.csv", ["order", "ch"], data["edges_argued_in"])
    _write_csv(csv_dir / "edges_feeds.csv", ["from", "to"], data["edges_feeds"])
    _write_csv(csv_dir / "edges_j73.csv", ["a", "b", "lateral", "direct"], data["edges_j73"])
    _write_csv(csv_dir / "edges_guards.csv", ["order", "site", "primary"], data["edges_guards"])
    _write_csv(csv_dir / "edges_door_includes.csv", ["door", "order"], data["edges_door_includes"])
    _write_csv(csv_dir / "edges_horizon.csv", ["site", "ch", "kind"], data["edges_horizon"])

    if not data["atlas_only"]:
        _write_csv(csv_dir / "sources.csv", ["id", "author", "year", "entry", "doi"], data["sources"])
        _write_csv(csv_dir / "claims.csv", ["id", "claim", "sourceLabel", "report"], data["claims"])
        _write_csv(csv_dir / "edges_claim_cites.csv", ["claim", "source"], data["edges_claim_cites"])
        _write_csv(
            csv_dir / "symbols.csv",
            ["id", "plain", "latex", "name", "role", "collision"],
            data["symbols"],
        )
        _write_csv(
            csv_dir / "theorems.csv",
            ["id", "name", "plane", "note", "sig", "module"],
            data["theorems"],
        )
        _write_csv(
            csv_dir / "edges_theorem_verifies.csv",
            ["theorem", "ch"],
            data["edges_theorem_verifies"],
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        default="target/neo4j",
        help="Output directory for seed.cypher and csv/ (default: target/neo4j)",
    )
    parser.add_argument(
        "--atlas-only",
        action="store_true",
        help="Export only the 35-order dual atlas, guard sites, entry doors, and Part VI-VII horizon",
    )
    parser.add_argument(
        "--no-dashboard",
        action="store_true",
        help="Skip embedding neodash-dashboard.json as a :_Neodash_Dashboard node in seed.cypher",
    )
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = (ROOT / out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    data = _collect_data(atlas_only=args.atlas_only, include_dashboard=not args.no_dashboard)
    seed_path = out_dir / "seed.cypher"
    seed_path.write_text(_build_seed_cypher(data), encoding="utf-8", newline="\n")
    _write_all_csvs(out_dir / "csv", data)

    lateral_count = sum(1 for e in data["edges_j73"] if e["lateral"])
    try:
        rel_out = out_dir.relative_to(ROOT).as_posix()
    except ValueError:
        rel_out = str(out_dir)

    summary = (
        f"export_neo4j: ok ({rel_out}, orders={len(data['orders'])}, "
        f"g1={len(data['edges_feeds'])}, j73={len(data['edges_j73'])}, "
        f"lateral={lateral_count}, doors={len(data['entry_doors'])}, "
        f"timeline={len(data['guard_sites'])}"
    )
    if not args.atlas_only:
        summary += (
            f", sources={len(data['sources'])}, claims={len(data['claims'])}, "
            f"cites={len(data['edges_claim_cites'])}, symbols={len(data['symbols'])}, "
            f"theorems={len(data['theorems'])}"
        )
    summary += f", dashboard={1 if data.get('dashboard') else 0})"
    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
