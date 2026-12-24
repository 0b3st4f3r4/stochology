#!/usr/bin/env python3
"""Idempotently configure ~/.openclaw/openclaw.json and ~/.openclaw/portals.json
for the lightweight Docker Compose Stochology stack.

Preserves all existing agents, models, credentials, plugins, and gateway.auth.token,
and strictly keeps plugins.allow unset.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

DEFAULT_OPENCLAW_DIR = Path.home() / ".openclaw"
DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[2]

ALLOWED_ORIGINS = [
    "http://localhost:18789",
    "http://127.0.0.1:18789",
]

AGENT_SKILLS_MAP: dict[str, list[str]] = {
    "main": [
        "audit-deterministic",
        "review-chapter",
        "cross-check-stratum",
        "synthesize-triage",
        "federated-lakehouse",
        "healthcheck",
        "node-connect",
        "knowledge-recall",
        "knowledge-capture",
        "knowledge-claim-consolidation",
        "wiki-maintainer",
        "skill-creator",
    ],
    "manuscript-editor": [
        "coherence-editor",
        "review-chapter",
        "federated-lakehouse",
        "diagram-maker",
        "knowledge-recall",
        "wiki-maintainer",
    ],
    "formal-auditor": [
        "formal-stat",
        "logic-systems",
        "orders-homomorphism",
        "cross-check-stratum",
        "federated-lakehouse",
        "python-debugpy",
        "knowledge-recall",
        "knowledge-correct",
    ],
    "redteam-auditor": [
        "redteam-gov",
        "philosophy-sources",
        "cross-check-stratum",
        "federated-lakehouse",
        "browser-automation",
        "knowledge-recall",
        "knowledge-source-ingest",
        "knowledge-correct",
    ],
    "ci-custody": [
        "audit-deterministic",
        "synthesize-triage",
        "federated-lakehouse",
        "healthcheck",
        "node-connect",
        "knowledge-recall",
    ],
    "rust-core": [
        "logic-systems",
        "audit-deterministic",
        "node-inspect-debugger",
        "knowledge-recall",
    ],
    "lean-formal": [
        "formal-stat",
        "logic-systems",
        "knowledge-recall",
    ],
}

RETIRED_SKILLS = {"diagnose-gateway", "github"}

HARNESS_TOOLS = [
    "stochology_harness_analyze",
    "stochology_harness_rollup_verdict",
    "stochology_harness_get_forks",
    "stochology_harness_corpus_status",
]

DEFAULT_PORTALS = [
    {
        "id": "stochology-grafana",
        "title": "Stochology Grafana (Lakehouse & OpenClaw Ops)",
        "port": 3000,
        "path": "/",
        "description": "Optional Grafana dashboards for PostgreSQL Lakehouse + pgvector and OpenClaw ops.* snapshots.",
    },
    {
        "id": "stochology-hub",
        "title": "Stochology Services Hub",
        "port": 8088,
        "path": "/",
        "description": "Central Services Hub with live status and one-click links to Data Catalog, PostgreSQL, optional Grafana dashboards, and native OpenClaw.",
    },
    {
        "id": "stochology-catalog",
        "title": "Stochology Data Catalog & Query Gateway",
        "port": 8088,
        "path": "/catalog",
        "description": "Interactive offline Data Catalog, OpenAPI 3.1 discovery, and read-only federated DuckDB SQL (including lh.graph.* and pg.*).",
    },
]


def _merge_unique(existing: list[str] | None, additions: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    items = existing if isinstance(existing, list) else []
    for item in items:
        if isinstance(item, str) and item not in seen:
            result.append(item)
            seen.add(item)
    for item in additions:
        if item not in seen:
            result.append(item)
            seen.add(item)
    return result


def _atomic_copy_file(src: Path, dst: Path, mode: int = 0o600) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{dst.name}.", dir=str(dst.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as out_fh, src.open("rb") as in_fh:
            shutil.copyfileobj(in_fh, out_fh)
            out_fh.flush()
            os.fsync(out_fh.fileno())
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, dst)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def _atomic_write_json(path: Path, payload: Any, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _ensure_dict(parent: dict[str, Any], key: str) -> dict[str, Any]:
    val = parent.get(key)
    if not isinstance(val, dict):
        val = {}
        parent[key] = val
    return val


def update_openclaw_config(
    config: dict[str, Any],
    skills_dir: str,
    bind: str = "loopback",
) -> dict[str, Any]:
    updated = json.loads(json.dumps(config)) if isinstance(config, dict) else {}

    # Strictly keep plugins.allow unset so bundled & stochology-harness plugins stay active.
    plugins = updated.get("plugins")
    if isinstance(plugins, dict) and "allow" in plugins:
        plugins.pop("allow", None)

    gateway = _ensure_dict(updated, "gateway")
    gateway["bind"] = bind
    control_ui = _ensure_dict(gateway, "controlUi")
    control_ui["enabled"] = True
    control_ui["allowExternalEmbedUrls"] = True
    control_ui["allowedOrigins"] = _merge_unique(
        control_ui.get("allowedOrigins"),
        ALLOWED_ORIGINS,
    )

    skills_cfg = _ensure_dict(updated, "skills")
    load_cfg = _ensure_dict(skills_cfg, "load")
    load_cfg["extraDirs"] = _merge_unique(
        load_cfg.get("extraDirs"),
        [skills_dir],
    )

    agents_cfg = updated.get("agents")
    entries = agents_cfg.get("entries") if isinstance(agents_cfg, dict) else None
    if isinstance(entries, dict):
        for agent_id, extra_skills in AGENT_SKILLS_MAP.items():
            entry = entries.get(agent_id)
            if not isinstance(entry, dict):
                continue
            raw_skills = entry.get("skills")
            filtered_skills = [
                s for s in (raw_skills if isinstance(raw_skills, list) else [])
                if isinstance(s, str) and s not in RETIRED_SKILLS
            ]
            entry["skills"] = _merge_unique(filtered_skills, extra_skills)
            tools = _ensure_dict(entry, "tools")
            # OpenClaw Zod schema forbids setting both allow and alsoAllow in the same scope.
            if "allow" in tools:
                raw_allow = tools.get("allow")
                raw_also = tools.pop("alsoAllow", None)
                combined = [
                    *(raw_allow if isinstance(raw_allow, list) else []),
                    *(raw_also if isinstance(raw_also, list) else []),
                ]
                tools["allow"] = _merge_unique(combined, HARNESS_TOOLS)
            else:
                raw_also = tools.get("alsoAllow")
                tools["alsoAllow"] = _merge_unique(
                    raw_also if isinstance(raw_also, list) else [],
                    HARNESS_TOOLS,
                )

    return updated


RETIRED_PORTAL_IDS = {
    "stochology-neodash",
    "stochology-neo4j",
    "stochology-qdrant",
    "stochology-embeddings",
    "stochology-loki",
    "stochology-prometheus",
}


def update_portals_config(existing: Any) -> dict[str, Any]:
    if isinstance(existing, dict) and isinstance(existing.get("portals"), list):
        base = json.loads(json.dumps(existing))
        portals = base["portals"]
    else:
        base = {"version": 1, "portals": []}
        portals = base["portals"]

    portals = [
        p for p in portals
        if not (isinstance(p, dict) and p.get("id") in RETIRED_PORTAL_IDS)
    ]
    base["portals"] = portals

    by_id: dict[str, int] = {}
    for idx, item in enumerate(portals):
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            by_id[item["id"]] = idx

    for portal in DEFAULT_PORTALS:
        pid = portal["id"]
        if pid in by_id:
            portals[by_id[pid]] = {**portals[by_id[pid]], **portal}
        else:
            portals.append(dict(portal))

    return base


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--openclaw-dir",
        type=Path,
        default=DEFAULT_OPENCLAW_DIR,
        help="Path to ~/.openclaw directory",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=DEFAULT_REPO_ROOT,
        help="Path to stochology repository root",
    )
    parser.add_argument(
        "--bind",
        choices=("loopback", "lan"),
        default=os.environ.get("OPENCLAW_GATEWAY_BIND", "loopback"),
        help="Gateway bind mode (default: loopback)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute changes without writing files",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit non-zero if files are not already up to date",
    )
    args = parser.parse_args()

    cfg_path = args.openclaw_dir / "openclaw.json"
    portals_path = args.openclaw_dir / "portals.json"
    skills_dir = str((args.repo_root / ".agents" / "skills").resolve())

    if not cfg_path.is_file():
        print(f"Error: OpenClaw config not found at {cfg_path}", file=sys.stderr)
        return 1

    orig_cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    new_cfg = update_openclaw_config(orig_cfg, skills_dir, bind=args.bind)
    cfg_changed = orig_cfg != new_cfg

    if portals_path.is_file():
        orig_portals = json.loads(portals_path.read_text(encoding="utf-8"))
    else:
        orig_portals = None
    new_portals = update_portals_config(orig_portals)
    portals_changed = orig_portals != new_portals

    if args.check:
        if cfg_changed or portals_changed:
            print(
                f"Drift detected: openclaw.json={'changed' if cfg_changed else 'ok'}, "
                f"portals.json={'changed' if portals_changed else 'ok'}"
            )
            return 2
        print("OpenClaw config and portals.json are up to date.")
        return 0

    if args.dry_run:
        print(
            json.dumps(
                {
                    "openclaw_json_changed": cfg_changed,
                    "portals_json_changed": portals_changed,
                    "gateway_bind": new_cfg["gateway"]["bind"],
                    "allowed_origins": new_cfg["gateway"]["controlUi"]["allowedOrigins"],
                    "skills_extra_dirs": new_cfg["skills"]["load"]["extraDirs"],
                    "plugins_allow_present": isinstance(new_cfg.get("plugins"), dict) and "allow" in new_cfg["plugins"],
                    "agents_count": len(new_cfg["agents"]["entries"]) if isinstance(new_cfg.get("agents"), dict) and isinstance(new_cfg["agents"].get("entries"), dict) else 0,
                    "portals_count": len(new_portals["portals"]),
                },
                indent=2,
            )
        )
        return 0

    if cfg_changed:
        bak_path = args.openclaw_dir / "openclaw.json.pre-stack.bak"
        if not bak_path.exists():
            _atomic_copy_file(cfg_path, bak_path, mode=0o600)
        _atomic_write_json(cfg_path, new_cfg, mode=0o600)
        print(f"Updated {cfg_path} (gateway.bind={args.bind}, allowedOrigins, skills.load.extraDirs, agent skills/alsoAllow).")
    else:
        print(f"No changes needed in {cfg_path}.")

    if portals_changed:
        _atomic_write_json(portals_path, new_portals, mode=0o644)
        print(f"Updated {portals_path} ({len(new_portals['portals'])} portals declared).")
    else:
        print(f"No changes needed in {portals_path}.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
