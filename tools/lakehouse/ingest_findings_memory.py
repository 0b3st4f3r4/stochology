#!/usr/bin/env python3
"""Offline BAAI/bge-m3 semantic ingestion of OpenClaw review findings into PostgreSQL `lake.findings_memory`.

Reads append-only OpenClaw review reports (`reports/reviews/attested/rodada*.md` and
`reports/reviews/ch*/*202612*.md`), extracts structured findings and high-signal summaries
without touching or truncating legacy `2026-11-23` rows, computes `1024-d` normalized
`BAAI/bge-m3` embeddings strictly from the local HuggingFace cache (`local_files_only=True`),
and idempotently upserts changed/new records by `(finding_id, section_id)`.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parents[1]
ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from stack._common import add_pg_args, connect_pg  # noqa: E402

DEFAULT_REPORTS_DIR = ROOT / "reports" / "reviews"
DEFAULT_EMBED_MODEL = "BAAI/bge-m3"
EXPECTED_DIM = 1024

_VERDICT_RE = re.compile(
    r"(?:Leontief\s+Verdict|Verdict)\s*[:*]*\s*`?(BLOCKED|STRUCTURAL-REVISION|EDITORIAL-ONLY|CLEAN)`?",
    re.IGNORECASE,
)
_SPECIALIST_RE = re.compile(r"(?:^|\n)\s*(?:-\s*)?\*{0,2}Specialist\*{0,2}\s*:\s*`?([A-Za-z0-9._-]+)`?", re.IGNORECASE)
_COMMIT_RE = re.compile(r"Commit\s+`([0-9a-f]{7,40})`", re.IGNORECASE)
_WAVE_RE = re.compile(r"-w(\d+)(?:\.md)?$", re.IGNORECASE)
_CH_DIR_RE = re.compile(r"^ch(\d{2,3})$", re.IGNORECASE)
_CH_NAME_RE = re.compile(r"ch(\d{2,3})", re.IGNORECASE)
_BOOK_SRC_CH_RE = re.compile(r"book-src/(\d{2,3})-", re.IGNORECASE)
_OPENCLAW_DATE_RE = re.compile(
    r"(?<!\d)(?:"
    r"202612(?:0[1-9]|[12]\d|3[01])"
    r"|(?:202[7-9]|20[3-9]\d|2[1-9]\d{2})(?:"
    r"(?:0[13578]|1[02])(?:0[1-9]|[12]\d|3[01])"
    r"|(?:0[469]|11)(?:0[1-9]|[12]\d|30)"
    r"|02(?:0[1-9]|1\d|2\d)"
    r")"
    r")(?!\d)"
)

_KNOWN_SPECIALISTS = (
    "redteam-auditor",
    "ai-pattern-auditor",
    "citation-auditor",
    "formal-auditor",
    "edition-translator",
    "manuscript-editor",
    "ci-custody",
    "system-1",
    "system-2",
    "rust-core",
    "lean-formal",
    "main",
)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _clean_cell(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text.replace("`", "").strip())
    return cleaned.strip("| ").strip()


def _map_severity(raw_sev: str, verdict: str) -> str:
    s = raw_sev.strip().lower()
    if "level 1" in s or "critical" in s or "blocked" in s:
        return "critical"
    if "level 2" in s or "major" in s or "structural" in s:
        return "major"
    if "level 3" in s or "minor" in s or "editorial" in s:
        return "minor"
    v = verdict.upper()
    if v == "BLOCKED":
        return "critical"
    if v == "STRUCTURAL-REVISION":
        return "major"
    if v == "EDITORIAL-ONLY":
        return "minor"
    return "info"


def _infer_specialist(path: Path, text: str) -> str:
    m = _SPECIALIST_RE.search(text)
    if m:
        return m.group(1).strip().lower()
    name_low = path.name.lower()
    for sp in _KNOWN_SPECIALISTS:
        if name_low.startswith(sp):
            return sp
    if "aipattern" in name_low:
        return "ai-pattern-auditor"
    if "citations" in name_low:
        return "citation-auditor"
    if "attested" in path.parts:
        return "openclaw-blind-triad"
    return "unknown"


def _infer_chapter_key(path: Path, text: str) -> str:
    m_dir = _CH_DIR_RE.match(path.parent.name)
    if m_dir:
        return f"ch{m_dir.group(1)}"
    m_name = _CH_NAME_RE.search(path.name)
    if m_name:
        return f"ch{m_name.group(1)}"
    m_src = _BOOK_SRC_CH_RE.search(text[:1500])
    if m_src:
        return f"ch{m_src.group(1)}"
    return "corpus"


def _extract_summary_body(text: str, specialist: str) -> str:
    """Extract concise high-signal text (thesis, first impression, or findings prose)."""
    lines = text.splitlines()
    for heading in ("## Audited Central Thesis", "## Findings", "FIRST_IMPRESSION:"):
        for idx, line in enumerate(lines):
            if line.strip().startswith(heading):
                snippet_lines: list[str] = []
                for follow in lines[idx + 1 : idx + 18]:
                    s = follow.strip()
                    if s.startswith("## ") and snippet_lines:
                        break
                    if s and not s.startswith("| :---"):
                        snippet_lines.append(s)
                joined = " ".join(snippet_lines)
                if joined:
                    return joined[:1200]
    if specialist == "system-1":
        kept = [ln.strip() for ln in lines if any(k in ln for k in ("VALIDITY_REGIME", "FIRST_IMPRESSION", "HEURISTIC_TRAPS", "HANDOFF_TO_MEDIATION", "cliff", "Pedagogical"))]
        if kept:
            return " ".join(kept)[:1200]
    non_empty = [ln.strip() for ln in lines[1:16] if ln.strip() and not ln.strip().startswith("#")]
    return " ".join(non_empty)[:1200]


def _extract_table_findings(text: str) -> list[dict[str, str]]:
    """Parse structured Markdown findings table rows (ID | Severity | Tag | Location | Defect)."""
    rows: list[dict[str, str]] = []
    lines = text.splitlines()
    in_findings = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            in_findings = stripped.lower().startswith("## findings")
            continue
        if not in_findings and not stripped.startswith("| `F") and not stripped.startswith("| F"):
            continue
        if not stripped.startswith("|"):
            continue
        cells = [_clean_cell(c) for c in stripped.strip("|").split("|")]
        if len(cells) < 5:
            continue
        fid = cells[0]
        if not fid or set(fid) <= {"-", ":"} or fid.lower() in ("id", "finding", "none", "zero", "—"):
            continue
        sev = cells[1]
        tag = cells[2]
        loc = cells[3]
        defect = " | ".join(c for c in cells[4:] if c)
        if not defect or set(sev) <= {"-", ":"}:
            continue
        rows.append(
            {
                "row_id": fid[:40],
                "severity_raw": sev,
                "tag": tag[:80],
                "location": loc[:160],
                "defect": defect,
            }
        )
    return rows


def parse_review_file(path: Path, closed_chapters: set[str]) -> dict[str, Any]:
    """Parse a single OpenClaw Markdown review file into structured metadata and table findings."""
    text = path.read_text(encoding="utf-8", errors="replace")
    chapter_key = _infer_chapter_key(path, text)
    specialist = _infer_specialist(path, text)
    vm = _VERDICT_RE.search(text[:2500])
    verdict = vm.group(1).upper() if vm else "CLEAN"
    cm = _COMMIT_RE.search(text[:1500])
    commit_sha = cm.group(1) if cm else None
    wm = _WAVE_RE.search(path.name)
    wave_num = int(wm.group(1)) if wm else 0
    wave_label = "attested" if "attested" in path.parts else (f"w{wave_num}" if wave_num else "single")

    table_rows = _extract_table_findings(text)
    is_closed = chapter_key in closed_chapters or "attested" in path.parts

    records: list[dict[str, Any]] = []
    stem = path.stem[:80]
    for trow in table_rows:
        sev = _map_severity(trow["severity_raw"], verdict)
        status = "verified_clean" if verdict == "CLEAN" else ("fixed" if is_closed else "open")
        section_id = (trow["location"] or f"{chapter_key}:{specialist}:{wave_label}")[:160]
        finding_id = f"oc:{chapter_key}:{stem}:{trow['row_id']}"[:180]
        diagnosis = f"[{specialist} | {verdict} | {wave_label}] {trow['location']} — {trow['defect']}"[:1500]
        category = (trow["tag"] or specialist)[:80]
        embed_text = f"{chapter_key} {specialist} {verdict} {sev} {category} {section_id} {diagnosis}"[:1200]
        records.append(
            {
                "finding_id": finding_id,
                "section_id": section_id,
                "chapter_key": chapter_key,
                "severity": sev,
                "category": category,
                "status": status,
                "diagnosis": diagnosis,
                "remediation_commit": commit_sha,
                "content_sha256": _sha256(embed_text),
                "embed_text": embed_text,
            }
        )

    summary_body = _extract_summary_body(text, specialist)
    summary_sev = _map_severity("", verdict)
    summary_status = "verified_clean" if verdict == "CLEAN" else ("fixed" if is_closed else "open")
    summary_section = f"{chapter_key}:{specialist}:{wave_label}"[:160]
    summary_id = f"oc:{chapter_key}:{stem}:summary"[:180]
    summary_diag = f"[{specialist} | {verdict} | {wave_label}] {summary_body}"[:1500]
    summary_embed = f"{chapter_key} {specialist} {verdict} {summary_sev} {summary_section} {summary_diag}"[:1200]
    summary_record = {
        "finding_id": summary_id,
        "section_id": summary_section,
        "chapter_key": chapter_key,
        "severity": summary_sev,
        "category": specialist[:80],
        "status": summary_status,
        "diagnosis": summary_diag,
        "remediation_commit": commit_sha,
        "content_sha256": _sha256(summary_embed),
        "embed_text": summary_embed,
    }

    return {
        "path": path,
        "chapter_key": chapter_key,
        "specialist": specialist,
        "verdict": verdict,
        "wave_num": wave_num,
        "is_attested": "attested" in path.parts,
        "table_records": records,
        "summary_record": summary_record,
    }


def collect_findings_records(reports_dir: Path) -> list[dict[str, Any]]:
    """Discover OpenClaw review reports and emit deduplicated high-signal findings records."""
    if not reports_dir.is_dir():
        return []

    attested_files = sorted((reports_dir / "attested").glob("rodada*.md")) if (reports_dir / "attested").is_dir() else []
    closed_chapters: set[str] = set()
    for af in attested_files:
        m = _CH_NAME_RE.search(af.name)
        if m:
            closed_chapters.add(f"ch{m.group(1)}")
        txt = af.read_text(encoding="utf-8", errors="replace")[:2000]
        for cm in _BOOK_SRC_CH_RE.findall(txt):
            closed_chapters.add(f"ch{cm}")

    ch_files: list[Path] = []
    for ch_dir in sorted(reports_dir.glob("ch*")):
        if not ch_dir.is_dir() or not _CH_DIR_RE.match(ch_dir.name):
            continue
        for p in sorted(ch_dir.glob("*.md")):
            if _OPENCLAW_DATE_RE.search(p.name):
                ch_files.append(p)

    parsed_ch = [parse_review_file(p, closed_chapters) for p in ch_files]
    parsed_att = [parse_review_file(p, closed_chapters) for p in attested_files]

    latest_by_pair: dict[tuple[str, str], dict[str, Any]] = {}
    for item in parsed_ch:
        key = (item["chapter_key"], item["specialist"])
        prev = latest_by_pair.get(key)
        if prev is None or (item["wave_num"], item["path"].name) > (prev["wave_num"], prev["path"].name):
            latest_by_pair[key] = item

    emitted: dict[tuple[str, str], dict[str, Any]] = {}

    def _add(rec: dict[str, Any]) -> None:
        emitted[(rec["finding_id"], rec["section_id"])] = rec

    for item in parsed_att:
        for rec in item["table_records"]:
            _add(rec)
        _add(item["summary_record"])

    for item in parsed_ch:
        for rec in item["table_records"]:
            _add(rec)
        if item["specialist"] == "system-1":
            _add(item["summary_record"])
        elif item["verdict"] in ("BLOCKED", "STRUCTURAL-REVISION", "EDITORIAL-ONLY") and not item["table_records"]:
            _add(item["summary_record"])

    for item in latest_by_pair.values():
        _add(item["summary_record"])

    return [emitted[k] for k in sorted(emitted)]


def _encode_embeddings(texts: list[str], model_name: str, batch_size: int, device: str) -> list[list[float]]:
    import torch
    from sentence_transformers import SentenceTransformer

    chosen = ("cuda" if torch.cuda.is_available() else "cpu") if device == "auto" else device
    model = SentenceTransformer(model_name, device=chosen, local_files_only=True)
    if chosen.startswith("cuda"):
        model = model.half()
    try:
        vectors = model.encode(
            texts,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
    except RuntimeError as exc:
        if chosen.startswith("cuda") and "out of memory" in str(exc).lower():
            torch.cuda.empty_cache()
            model = SentenceTransformer(model_name, device="cpu", local_files_only=True)
            vectors = model.encode(
                texts,
                batch_size=max(8, batch_size // 2),
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        else:
            raise

    out: list[list[float]] = []
    for vec in vectors:
        coords = [float(x) for x in vec.tolist()]
        if len(coords) != EXPECTED_DIM:
            raise ValueError(f"Expected {EXPECTED_DIM}-d embedding from {model_name}, got {len(coords)}")
        out.append(coords)
    return out


def sync_findings_to_pg(
    records: list[dict[str, Any]],
    *,
    pg_host: str,
    pg_port: int,
    pg_db: str,
    pg_user: str,
    pg_password: str,
    model_name: str = DEFAULT_EMBED_MODEL,
    batch_size: int = 16,
    device: str = "auto",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Incrementally embed and upsert OpenClaw findings into `lake.findings_memory`."""
    existing_hashes: dict[tuple[str, str], str] = {}
    if not dry_run:
        conn = connect_pg(pg_host, pg_port, pg_db, pg_user, pg_password, connect_timeout=10)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT finding_id, section_id, content_sha256 "
                    "FROM lake.findings_memory WHERE embedding IS NOT NULL"
                )
                for fid, sid, sha in cur.fetchall():
                    existing_hashes[(str(fid), str(sid))] = str(sha)
        finally:
            conn.close()

    pending = [
        rec
        for rec in records
        if existing_hashes.get((rec["finding_id"], rec["section_id"])) != rec["content_sha256"]
    ]

    summary = {
        "total_extracted": len(records),
        "existing_embedded_rows": len(existing_hashes),
        "pending_upsert": len(pending),
        "upserted": 0,
        "chapters": sorted({r["chapter_key"] for r in records}),
    }

    if dry_run or not pending:
        return summary

    vectors = _encode_embeddings(
        [r["embed_text"] for r in pending],
        model_name=model_name,
        batch_size=batch_size,
        device=device,
    )

    from psycopg2.extras import execute_values

    payload = [
        (
            r["finding_id"],
            r["section_id"],
            r["chapter_key"],
            r["severity"],
            r["category"],
            r["status"],
            r["diagnosis"],
            r["remediation_commit"],
            r["content_sha256"],
            "[" + ",".join(f"{x:.7g}" for x in vec) + "]",
        )
        for r, vec in zip(pending, vectors)
    ]

    conn = connect_pg(pg_host, pg_port, pg_db, pg_user, pg_password, connect_timeout=10)
    try:
        with conn, conn.cursor() as cur:
            execute_values(
                cur,
                """
                INSERT INTO lake.findings_memory (
                    finding_id, section_id, chapter_key, severity, category,
                    status, diagnosis, remediation_commit, content_sha256, embedding, updated_at
                ) VALUES %s
                ON CONFLICT (finding_id, section_id) DO UPDATE SET
                    chapter_key = EXCLUDED.chapter_key,
                    severity = EXCLUDED.severity,
                    category = EXCLUDED.category,
                    status = EXCLUDED.status,
                    diagnosis = EXCLUDED.diagnosis,
                    remediation_commit = EXCLUDED.remediation_commit,
                    content_sha256 = EXCLUDED.content_sha256,
                    embedding = EXCLUDED.embedding,
                    updated_at = NOW()
                """,
                payload,
                template="(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::vector(1024), NOW())",
                page_size=64,
            )
    finally:
        conn.close()

    summary["upserted"] = len(payload)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS_DIR)
    parser.add_argument("--model", default=DEFAULT_EMBED_MODEL)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--device", default="auto", choices=("auto", "cpu", "cuda"))
    parser.add_argument("--dry-run", action="store_true")
    add_pg_args(parser)
    args = parser.parse_args()

    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    records = collect_findings_records(args.reports_dir)
    result = sync_findings_to_pg(
        records,
        pg_host=args.pg_host,
        pg_port=args.pg_port,
        pg_db=args.pg_db,
        pg_user=args.pg_user,
        pg_password=args.pg_password,
        model_name=args.model,
        batch_size=args.batch_size,
        device=args.device,
        dry_run=args.dry_run,
    )
    import json

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
