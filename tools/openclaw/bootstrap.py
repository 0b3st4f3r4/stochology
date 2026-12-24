#!/usr/bin/env python3
"""Portable bootstrap for Stochology's 12-agent Tri-Tier Cognitive Brain in OpenClaw (Linux & macOS).

Renders versioned templates from tools/openclaw/templates/ using the active
machine's repo root, OpenClaw directory, optional review root, and paired host
node ID, while non-destructively merging into openclaw.json so local OAuth/API
credentials, gateway tokens, and session histories remain untouched.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

AGENT_WORKSPACES: dict[str, str] = {
    "main": "workspace",
    "system-1": "workspace-system-1",
    "system-2": "workspace-system-2",
    "rust-core": "workspace-rust-core",
    "lean-formal": "workspace-lean-formal",
    "manuscript-editor": "workspace-manuscript-editor",
    "edition-translator": "workspace-edition-translator",
    "formal-auditor": "workspace-formal-auditor",
    "citation-auditor": "workspace-citation-auditor",
    "ai-pattern-auditor": "workspace-ai-pattern-auditor",
    "redteam-auditor": "workspace-redteam-auditor",
    "ci-custody": "workspace-ci-custody",
}


def detect_paired_host_node() -> tuple[str, str]:
    """Best-effort detection of the first paired/connected OpenClaw host node."""
    fallback_label = platform.node().split(".", 1)[0] or "local-host"
    fallback_id = "<paired-host-node-id>"
    if shutil.which("openclaw") is None:
        return fallback_label, fallback_id
    try:
        proc = subprocess.run(
            ["openclaw", "nodes", "status", "--json"],
            capture_output=True,
            text=True,
            timeout=6,
            check=False,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return fallback_label, fallback_id
        payload = json.loads(proc.stdout)
        nodes = payload.get("nodes") if isinstance(payload, dict) else payload
        if not isinstance(nodes, list):
            return fallback_label, fallback_id
        paired = [n for n in nodes if isinstance(n, dict) and n.get("paired")]
        connected = [n for n in paired if n.get("connected")]
        chosen = connected[0] if connected else (paired[0] if paired else None)
        if chosen:
            nid = str(chosen.get("nodeId") or chosen.get("id") or "").strip()
            lbl = str(chosen.get("displayName") or chosen.get("name") or fallback_label).strip()
            if nid:
                return lbl, nid
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, TypeError, ValueError):
        pass
    return fallback_label, fallback_id


def _render_text(template: str, variables: dict[str, str]) -> str:
    out = template
    for key, val in variables.items():
        out = out.replace(f"{{{{{key}}}}}", val)
    return out


def _render_obj(obj: Any, variables: dict[str, str]) -> Any:
    if isinstance(obj, str):
        return _render_text(obj, variables)
    if isinstance(obj, list):
        return [_render_obj(x, variables) for x in obj]
    if isinstance(obj, dict):
        return {k: _render_obj(v, variables) for k, v in obj.items()}
    return obj


def _deep_merge_preserve_secrets(existing: dict[str, Any], template_cfg: dict[str, Any]) -> dict[str, Any]:
    merged: dict[str, Any] = json.loads(json.dumps(existing))

    # Tools top-level profile (preserve unknown nested keys under codeMode, agentToAgent, sessions)
    if "tools" in template_cfg:
        cur_tools = merged.get("tools") if isinstance(merged.get("tools"), dict) else {}
        tpl_tools = template_cfg["tools"]
        new_tools = {**cur_tools, **tpl_tools}
        for sub_key in ("codeMode", "agentToAgent", "sessions"):
            if isinstance(tpl_tools.get(sub_key), dict):
                prev_sub = cur_tools.get(sub_key) if isinstance(cur_tools.get(sub_key), dict) else {}
                new_tools[sub_key] = {**prev_sub, **tpl_tools[sub_key]}
        merged["tools"] = new_tools

    # Agents (merge defaults + entries preserving unknown local fields)
    tpl_agents = template_cfg.get("agents", {})
    cur_agents = merged.get("agents") if isinstance(merged.get("agents"), dict) else {}
    cur_defaults = cur_agents.get("defaults") if isinstance(cur_agents.get("defaults"), dict) else {}
    tpl_defaults = tpl_agents.get("defaults", {})
    new_defaults = {**cur_defaults, **tpl_defaults}
    for nested_key in ("model", "subagents", "contextPruning", "compaction", "contextLimits", "systemAgent"):
        if isinstance(tpl_defaults.get(nested_key), dict):
            base_nested = cur_defaults.get(nested_key) if isinstance(cur_defaults.get(nested_key), dict) else {}
            new_defaults[nested_key] = {**base_nested, **tpl_defaults[nested_key]}

    cur_entries = cur_agents.get("entries") if isinstance(cur_agents.get("entries"), dict) else {}
    tpl_entries = tpl_agents.get("entries", {})
    new_entries = {**cur_entries}
    for aid, tpl_entry in tpl_entries.items():
        prev_entry = cur_entries.get(aid) if isinstance(cur_entries.get(aid), dict) else {}
        combined = {**prev_entry, **tpl_entry}
        for sub_key in ("model", "tools", "identity", "subagents"):
            if isinstance(tpl_entry.get(sub_key), dict):
                prev_sub = prev_entry.get(sub_key) if isinstance(prev_entry.get(sub_key), dict) else {}
                merged_sub = {**prev_sub, **tpl_entry[sub_key]}
                if sub_key == "tools" and "allow" in merged_sub and "alsoAllow" in merged_sub:
                    allow_vals = merged_sub.get("allow")
                    also_vals = merged_sub.pop("alsoAllow", None)
                    base_allow = [x for x in allow_vals if isinstance(x, str)] if isinstance(allow_vals, list) else []
                    seen = set(base_allow)
                    if isinstance(also_vals, list):
                        for item in also_vals:
                            if isinstance(item, str) and item not in seen:
                                base_allow.append(item)
                                seen.add(item)
                    merged_sub["allow"] = base_allow
                combined[sub_key] = merged_sub
        new_entries[aid] = combined

    merged["agents"] = {
        **cur_agents,
        "defaults": new_defaults,
        "ownership": tpl_agents.get("ownership", cur_agents.get("ownership", "explicit")),
        "entries": new_entries,
    }

    # Plugins (keep plugins.allow strictly unset; preserve any extra provider configs)
    cur_plugins = merged.get("plugins") if isinstance(merged.get("plugins"), dict) else {}
    cur_plugins.pop("allow", None)
    cur_p_entries = cur_plugins.get("entries") if isinstance(cur_plugins.get("entries"), dict) else {}
    tpl_p_entries = template_cfg.get("plugins", {}).get("entries", {})
    new_p_entries = {**cur_p_entries}
    for pid, tpl_pcfg in tpl_p_entries.items():
        prev_pcfg = cur_p_entries.get(pid) if isinstance(cur_p_entries.get(pid), dict) else {}
        combined_p = {**prev_pcfg, **tpl_pcfg}
        if isinstance(tpl_pcfg.get("config"), dict):
            prev_sub_cfg = prev_pcfg.get("config") if isinstance(prev_pcfg.get("config"), dict) else {}
            combined_p["config"] = {**prev_sub_cfg, **tpl_pcfg["config"]}
        new_p_entries[pid] = combined_p

    merged["plugins"] = {**cur_plugins, "entries": new_p_entries}

    # Merge non-secret model caps (e.g., contextTokens) by model id while preserving OAuth/provider endpoints
    tpl_providers = template_cfg.get("models", {}).get("providers")
    if isinstance(tpl_providers, dict):
        cur_models = merged.get("models") if isinstance(merged.get("models"), dict) else {}
        cur_provs = cur_models.get("providers") if isinstance(cur_models.get("providers"), dict) else {}
        new_provs = {**cur_provs}
        for prov_id, tpl_prov in tpl_providers.items():
            if not isinstance(tpl_prov, dict):
                continue
            prev_prov = cur_provs.get(prov_id) if isinstance(cur_provs.get(prov_id), dict) else {}
            tpl_m_list = [m for m in (tpl_prov.get("models") or []) if isinstance(m, dict) and m.get("id")]
            prev_m_list = [m for m in (prev_prov.get("models") or []) if isinstance(m, dict) and m.get("id")]
            if prev_m_list:
                by_id = {m["id"]: dict(m) for m in prev_m_list}
                for tm in tpl_m_list:
                    mid = tm["id"]
                    if mid in by_id:
                        for cap_k in ("contextTokens", "contextWindow", "maxTokens"):
                            if cap_k in tm:
                                by_id[mid][cap_k] = tm[cap_k]
                    elif not prev_prov.get("baseUrl"):
                        by_id[mid] = dict(tm)
                merged_prov = {**prev_prov, "models": list(by_id.values())}
            elif tpl_m_list and not prev_prov.get("baseUrl"):
                merged_prov = {**prev_prov, "models": tpl_m_list}
            else:
                merged_prov = {**prev_prov}
            new_provs[prov_id] = merged_prov
        merged["models"] = {**cur_models, "providers": new_provs}

    return merged


def _atomic_copy_file(src: Path, dst: Path, mode: int) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{dst.name}.", dir=str(dst.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as out_fh, src.open("rb") as in_fh:
            shutil.copyfileobj(in_fh, out_fh)
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, dst)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def _atomic_write_text(path: Path, text: str, mode: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def run_bootstrap(
    *,
    repo_root: Path,
    openclaw_dir: Path,
    review_root: Path,
    node_label: str | None = None,
    node_id: str | None = None,
    detect_node: bool = True,
    skip_config: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    detected_label, detected_id = detect_paired_host_node() if detect_node else (
        platform.node().split(".", 1)[0] or "local-host",
        "<paired-host-node-id>",
    )
    variables = {
        "REPO_ROOT": str(repo_root.resolve()),
        "OPENCLAW_DIR": str(openclaw_dir.expanduser()),
        "REVIEW_ROOT": str(review_root.expanduser()),
        "HOST_NODE_LABEL": node_label or detected_label,
        "HOST_NODE_ID": node_id or detected_id,
    }

    written_files: list[str] = []
    render_targets: list[tuple[Path, Path, int]] = [
        (
            TEMPLATES_DIR / "shared-guidance" / "stochology-contract.md.tmpl",
            openclaw_dir / "shared-guidance" / "stochology-contract.md",
            0o644,
        ),
        (
            TEMPLATES_DIR / "policy.jsonc",
            openclaw_dir / "workspace" / "policy.jsonc",
            0o644,
        ),
    ]
    for aid, ws_dir in AGENT_WORKSPACES.items():
        render_targets.append(
            (
                TEMPLATES_DIR / "workspaces" / aid / "AGENTS.md.tmpl",
                openclaw_dir / ws_dir / "AGENTS.md",
                0o644,
            )
        )

    unresolved: list[str] = []
    for src, dst, mode in render_targets:
        rendered = _render_text(src.read_text(encoding="utf-8"), variables)
        if re.search(r"\{\{[A-Z0-9_]+\}\}", rendered):
            unresolved.append(str(dst))
        if not dry_run:
            _atomic_write_text(dst, rendered, mode)
        written_files.append(str(dst))

    if not dry_run:
        run_dir = openclaw_dir / "run"
        run_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(run_dir, 0o700)

    config_path = openclaw_dir / "openclaw.json"
    merged_status = "skipped"
    if not skip_config:
        tpl_raw = json.loads((TEMPLATES_DIR / "openclaw.template.json").read_text(encoding="utf-8"))
        tpl_rendered = _render_obj(tpl_raw, variables)
        existing_cfg: dict[str, Any] = {}
        if config_path.is_file():
            loaded = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing_cfg = loaded
        merged_cfg = _deep_merge_preserve_secrets(existing_cfg, tpl_rendered)
        if not dry_run:
            if config_path.is_file():
                _atomic_copy_file(config_path, openclaw_dir / "openclaw.json.bak-bootstrap", 0o600)
            _atomic_write_text(
                config_path,
                json.dumps(merged_cfg, indent=2, ensure_ascii=False) + "\n",
                0o600,
            )
        merged_status = "would_merge" if dry_run else "merged"

    return {
        "os": platform.system(),
        "repo_root": variables["REPO_ROOT"],
        "openclaw_dir": variables["OPENCLAW_DIR"],
        "review_root": variables["REVIEW_ROOT"],
        "review_root_present": Path(variables["REVIEW_ROOT"]).exists(),
        "host_node_label": variables["HOST_NODE_LABEL"],
        "host_node_id": variables["HOST_NODE_ID"],
        "rendered_files": written_files,
        "unresolved_placeholders": unresolved,
        "openclaw_json": str(config_path),
        "config_status": merged_status,
        "dry_run": dry_run,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=DEFAULT_REPO_ROOT)
    parser.add_argument(
        "--openclaw-dir",
        type=Path,
        default=Path(os.environ.get("OPENCLAW_DIR") or (Path.home() / ".openclaw")),
    )
    parser.add_argument(
        "--review-root",
        type=Path,
        default=Path(os.environ.get("STOCHOLOGY_REVIEW_ROOT") or (Path.home() / "stochology-review")),
    )
    parser.add_argument("--node-name", default=None)
    parser.add_argument("--node-id", default=None)
    parser.add_argument("--no-detect-node", action="store_true")
    parser.add_argument("--skip-config", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    summary = run_bootstrap(
        repo_root=args.repo_root,
        openclaw_dir=args.openclaw_dir,
        review_root=args.review_root,
        node_label=args.node_name,
        node_id=args.node_id,
        detect_node=not args.no_detect_node,
        skip_config=args.skip_config,
        dry_run=args.dry_run,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 1 if summary["unresolved_placeholders"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
