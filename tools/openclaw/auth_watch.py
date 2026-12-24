#!/usr/bin/env python3
"""Portable OpenClaw OAuth & quota watchdog with native desktop alerts.

Inspects `openclaw models status --json` and recent OpenClaw gateway JSONL logs
for provider authentication failures (`expired`, `missing`, `invalid_grant`, `401`,
`failoverReason: auth`, `modelRouteIssues`) or quota exhaustion (`429` / `402`),
deduplicates alerts over a cooldown window, and emits native Linux (`notify-send`)
or macOS (`osascript`) notifications plus a structured status artifact.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any

DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REMIND_HOURS = 6.0
DEFAULT_LOG_WINDOW_MINUTES = 60
DEFAULT_INTERVAL_MINUTES = 10

REAUTH_COMMANDS: dict[str, str] = {
    "google": "openclaw models auth login --provider google --agent main",
    "openai": "openclaw models auth login --provider openai --agent system-2 --device-code",
    "xai": "openclaw models auth login --provider xai --agent redteam-auditor",
}

_KNOWN_PROVIDERS = ("google", "openai", "xai", "openrouter", "anthropic", "deepseek")
_AUTH_LOG_PATTERNS = (
    '"failoverreason": "auth"',
    "'failoverreason': 'auth'",
    '"failoverreason":"auth"',
    "invalid_grant",
    "couldn't sign in to",
    "status=401",
    '"status": 401',
    '"status":401',
    "http 401",
)
_TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?")
# Bare "auth" is intentionally excluded: `openclaw models status --json` uses {"auth": {"oauth": ...}}.
_REDACTED_KEY_RE = re.compile(
    r"^(?:authorization|[A-Za-z0-9_-]*(?:token|api[_-]?key|secret|password|passwd|credentials?))$",
    re.IGNORECASE,
)
_HWS = r'(?:[ \t]|\\t)'
_WS_FOLD = rf'(?:[ \t]|\\t|\r?\n[ \t]|(?:\\r)?\\n{_HWS})'
_FOLD_CONT = rf'(?:(?:\r?\n[ \t]|(?:\\r)?\\n{_HWS}){_WS_FOLD}*)'
_JSON_ESC_BODY = r'(?:[^"\\\r\n]|\\{4}|\\{3}"|\\{1,3}[^"\\\r\n])'
_JSON_ESC_FOLD_BODY = r'(?:[^"\\\r\n]|\\{4}|\\{3}"|\\{1,3}[^"\\\r\n]|\r?\n[ \t])'
_SINGLE_VAL_SCHEMES = r'(?:Bearer|Basic|Token|ApiKey|Negotiate|NTLM)'
_UNQUOTED_VAL = (
    r'(?:[^\s,;}"\'\r\n\\]|\\{4}|\\{2,3}[^\s,;}"\'\r\n\\]|\\[^\s,;}"\'\r\n\\rnt])+'
    r'(?:\\{1,3}(?=[\r\n]|$))?'
)
_UNQUOTED_PARAM = (
    r'(?:[^\s,;}"\'\r\n\\]|\\{4}|\\{2,3}[^\s,;}"\'\r\n\\]|\\[^\s,;}"\'\r\n\\rnt]'
    r'|;(?=[^\s,;}"\'\r\n])(?![A-Za-z0-9_.-]+=))+(?:\\{1,3}(?=[\r\n]|$))?'
)
_UNQUOTED_KV_VAL = (
    r'(?:(?:[^\s,;}"\'&\r\n\\]|\\{4}|\\{1,3}[^\s,;}"\'&\r\n\\]){2,}(?:\\{1,3}(?=[\r\n]|$))?'
    r'|[^\s,;}"\'&\r\n\\]\\{1,3}(?=[\r\n]|$)|\\{2,4}(?=[\r\n]|$))'
)
_AUTH_PARAM = (
    rf'[A-Za-z0-9_.-]+={_FOLD_CONT}?'
    rf'(?:(?!(?:\\)?"[ \t]*[,}}])'
    rf'(?:\\"{_JSON_ESC_FOLD_BODY}*(?:\\"|\\{{0,3}}(?=["\r\n]|$))'
    rf'|"(?:[^"\\\r\n]|\\[^\r\n]|\r?\n[ \t])*(?:"|\\?(?=[\r\n]|$))'
    rf'|\'(?:[^\'\\\r\n]|\\[^\r\n]|\r?\n[ \t])*(?:\'|\\?(?=[\r\n]|$)))'
    rf'|{_UNQUOTED_PARAM}'
    rf'|(?={_WS_FOLD}*(?:[,;"]|\\"|[\r\n]|(?:\\r)?\\n|$)|{_WS_FOLD}+[A-Za-z0-9_.-]+=))'
)
_AUTH_DELIM = rf'(?:{_WS_FOLD}*[,;](?:{_WS_FOLD}*[,;])*{_WS_FOLD}*|{_WS_FOLD}+(?=[A-Za-z0-9_.-]+=))'
_AUTH_SINGLE_VAL = (
    rf'(?:\\"{_JSON_ESC_FOLD_BODY}*(?:\\"|\\{{0,3}}(?=["\r\n]|$))'
    rf'|"(?:[^"\\\r\n]|\\[^\r\n]|\r?\n[ \t])*(?:"|\\?(?=[\r\n]|$))'
    rf'|\'(?:[^\'\\\r\n]|\\[^\r\n]|\r?\n[ \t])*(?:\'|\\?(?=[\r\n]|$))'
    rf'|{_UNQUOTED_VAL})'
)
_SECRET_REDACT_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(rf"(\bBearer{_WS_FOLD}+)[A-Za-z0-9._\-+/=]{{4,}}", re.IGNORECASE), r"\1[REDACTED]"),
    (
        re.compile(
            rf'((?:["\'])?\bAuthorization(?:["\'])?[ \t]*[:=]{_WS_FOLD}*)(?!"[ \t]*[,}}])"'
            r'(?:[^"\\\r\n]|\\[^\r\n]|\r?\n[ \t])*(?:"|\\?(?=[\r\n]|$))',
            re.IGNORECASE,
        ),
        r'\1"[REDACTED]"',
    ),
    (
        re.compile(
            rf"((?:[\"'])?\bAuthorization(?:[\"'])?[ \t]*[:=]{_WS_FOLD}*)(?!'[ \t]*[,}}])'"
            r"(?:[^'\\\r\n]|\\[^\r\n]|\r?\n[ \t])*(?:'|\\?(?=[\r\n]|$))",
            re.IGNORECASE,
        ),
        r"\1'[REDACTED]'",
    ),
    (
        re.compile(
            rf'((?:\\")?\bAuthorization(?:\\")?[ \t]*[:=]{_WS_FOLD}*)(?!\\"[ \t]*[,}}])(\\")'
            rf'{_JSON_ESC_FOLD_BODY}*(?:\\"|\\{{0,3}}(?=["\r\n]|$))',
            re.IGNORECASE,
        ),
        r"\1\2[REDACTED]\2",
    ),
    (
        re.compile(
            rf'((?:\\?["\'])?\bAuthorization(?:\\?["\'])?[ \t]*[:=]{_WS_FOLD}*)(?!\\?["\'])(?!\[REDACTED\])'
            rf'(?:{_SINGLE_VAL_SCHEMES}{_WS_FOLD}+{_AUTH_SINGLE_VAL}(?:{_FOLD_CONT}{_AUTH_SINGLE_VAL})*'
            rf'|[A-Za-z][A-Za-z0-9._-]*{_WS_FOLD}+{_AUTH_PARAM}(?:{_AUTH_DELIM}{_AUTH_PARAM}|{_FOLD_CONT}{_AUTH_SINGLE_VAL})*'
            rf'|[A-Za-z][A-Za-z0-9._-]*{_WS_FOLD}+{_AUTH_SINGLE_VAL}(?:{_FOLD_CONT}{_AUTH_SINGLE_VAL})*'
            rf'|{_UNQUOTED_VAL})',
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
    (re.compile(r"(?<![A-Za-z0-9+.-])([a-z][a-z0-9+.-]*://[^:\s/@]+:)[^@\s/]+(@)", re.IGNORECASE), r"\1[REDACTED]\2"),
    (
        re.compile(
            r"\b(?:sk-[A-Za-z0-9_\-]{8,}|ghp_[A-Za-z0-9]{10,}|github_pat_[A-Za-z0-9_]{10,}|"
            r"gho_[A-Za-z0-9]{10,}|xox[baprs]-[A-Za-z0-9\-]{10,}|ya29\.[A-Za-z0-9._\-]{10,}|"
            r"AIza[0-9A-Za-z_\-]{20,})\b"
        ),
        "[REDACTED]",
    ),
    (
        re.compile(
            r'((?:["\'])?\b[A-Za-z0-9_-]*(?:token|api[_-]?key|secret|password|passwd|credentials?)'
            r'(?:["\'])?[ \t]*[:=][ \t]*)"(?:[^"\\\r\n]|\\[^\r\n])+(?:"|\\?(?=[\r\n]|$))',
            re.IGNORECASE,
        ),
        r'\1"[REDACTED]"',
    ),
    (
        re.compile(
            r"((?:[\"'])?\b[A-Za-z0-9_-]*(?:token|api[_-]?key|secret|password|passwd|credentials?)"
            r"(?:[\"'])?[ \t]*[:=][ \t]*)'(?:[^'\\\r\n]|\\[^\r\n])+(?:'|\\?(?=[\r\n]|$))",
            re.IGNORECASE,
        ),
        r"\1'[REDACTED]'",
    ),
    (
        re.compile(
            rf'((?:\\")?\b[A-Za-z0-9_-]*(?:token|api[_-]?key|secret|password|passwd|credentials?)'
            rf'(?:\\")?[ \t]*[:=][ \t]*)(\\"){_JSON_ESC_BODY}+(?:\\"|\\{{0,3}}(?=["\r\n]|$))',
            re.IGNORECASE,
        ),
        r"\1\2[REDACTED]\2",
    ),
    (
        re.compile(
            rf'((?:\\?["\'])?\b[A-Za-z0-9_-]*(?:token|api[_-]?key|secret|password|passwd|credentials?)'
            rf'(?:\\?["\'])?[ \t]*[:=][ \t]*)(?!\\?["\'])(?!\[REDACTED\]){_UNQUOTED_KV_VAL}',
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
)


def _reject_json_constant(_val: str) -> Any:
    raise ValueError("Non-standard JSON constant")


def _redact_json_obj(obj: Any, json_depth: int, obj_depth: int = 0, *, redact_leaf: bool = False) -> Any:
    if obj_depth > 64:
        raise RecursionError("JSON nesting depth exceeded")
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            child_redact = redact_leaf or (isinstance(k, str) and bool(_REDACTED_KEY_RE.match(k)))
            out[k] = _redact_json_obj(v, json_depth, obj_depth + 1, redact_leaf=child_redact)
        return out
    if isinstance(obj, list):
        return [_redact_json_obj(item, json_depth, obj_depth + 1, redact_leaf=redact_leaf) for item in obj]
    if isinstance(obj, str):
        if redact_leaf:
            return "[REDACTED]" if obj else ""
        return _redact_secrets(obj, _depth=json_depth + 1)
    if redact_leaf and isinstance(obj, (int, float)) and not isinstance(obj, bool):
        return "[REDACTED]"
    return obj


def _redact_secrets(text: str, *, _depth: int = 0) -> str:
    if _depth < 3:
        stripped = text.strip()
        if stripped and stripped[0] in "{[":
            try:
                parsed = json.loads(text, parse_constant=_reject_json_constant)
                if isinstance(parsed, (dict, list)):
                    return json.dumps(_redact_json_obj(parsed, _depth), ensure_ascii=False, allow_nan=False)
            except (json.JSONDecodeError, ValueError, RecursionError):
                pass
    redacted = text
    for pattern, repl in _SECRET_REDACT_PATTERNS:
        redacted = pattern.sub(repl, redacted)
    return redacted


def reauth_command_for(provider: str) -> str:
    """Return the exact CLI reauthentication command for a provider."""
    prov = provider.strip().lower()
    if prov in REAUTH_COMMANDS:
        return REAUTH_COMMANDS[prov]
    return f"openclaw models auth login --provider {prov} --agent main"


def parse_models_status_json(raw_stdout: str) -> dict[str, Any]:
    """Extract the first JSON object from `openclaw models status --json` output."""
    idx = raw_stdout.find("{")
    if idx < 0:
        raise ValueError("No JSON object found in openclaw models status output")
    obj, _ = json.JSONDecoder().raw_decode(raw_stdout, idx)
    if not isinstance(obj, dict):
        raise ValueError("Parsed openclaw models status payload is not a JSON object")
    return obj


def fetch_models_status(openclaw_bin: str | None = None, timeout_sec: int = 20) -> dict[str, Any]:
    """Run `openclaw models status --json` and return parsed JSON payload."""
    bin_path = openclaw_bin or shutil.which("openclaw")
    if not bin_path:
        raise FileNotFoundError("openclaw binary not found on PATH")
    proc = subprocess.run(
        [bin_path, "models", "status", "--json"],
        capture_output=True,
        text=True,
        timeout=timeout_sec,
        check=False,
    )
    if proc.returncode != 0 and "{" not in proc.stdout:
        raise RuntimeError(f"openclaw models status failed (rc={proc.returncode}): {proc.stderr.strip()[:240]}")
    return parse_models_status_json(proc.stdout)


def _parse_iso_timestamp(raw: str) -> datetime | None:
    text = raw.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _extract_provider_hint(text_lower: str) -> str | None:
    for pattern in (
        r"provider=([a-z0-9_-]+)",
        r"['\"]provider['\"]\s*:\s*['\"]([a-z0-9_-]+)['\"]",
        r"couldn't sign in to ([a-z0-9_-]+)",
        r"--provider\s+([a-z0-9_-]+)",
    ):
        match = re.search(pattern, text_lower)
        if match and match.group(1) in _KNOWN_PROVIDERS:
            return match.group(1)
    for prov in _KNOWN_PROVIDERS:
        if f"{prov}/" in text_lower:
            return prov
    return None


def scan_recent_log_events(
    logs_dir: Path,
    *,
    now: datetime,
    window_minutes: int = DEFAULT_LOG_WINDOW_MINUTES,
) -> list[dict[str, Any]]:
    """Scan today's (and boundary yesterday's) OpenClaw logs for auth/quota failures."""
    if not logs_dir.is_dir():
        return []
    now_utc = now.astimezone(timezone.utc) if now.tzinfo else now.replace(tzinfo=timezone.utc)
    cutoff = now_utc - timedelta(minutes=max(1, window_minutes))

    dates = [now_utc.date()]
    if cutoff.date() != now_utc.date():
        dates.insert(0, cutoff.date())

    seen: dict[tuple[str, str], dict[str, Any]] = {}
    for day in dates:
        log_path = logs_dir / f"openclaw-{day.isoformat()}.log"
        if not log_path.is_file():
            continue
        with log_path.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                low = line.lower()
                is_quota_google = "google_plan_allowance_exhausted" in low
                is_quota_xai = ("xai" in low) and ("status=402" in low or '"status": 402' in low or '"status":402' in low)
                is_auth = any(pat in low for pat in _AUTH_LOG_PATTERNS)
                if not (is_quota_google or is_quota_xai or is_auth):
                    continue

                ts: datetime | None = None
                detail = line.strip()
                if detail.startswith("{"):
                    try:
                        rec = json.loads(detail)
                        if isinstance(rec, dict):
                            meta = rec.get("_meta")
                            meta = meta if isinstance(meta, dict) else {}
                            ts_raw = rec.get("time") or meta.get("date") or ""
                            if isinstance(ts_raw, str):
                                ts = _parse_iso_timestamp(ts_raw)
                            detail = " ".join(str(rec.get(k) or "") for k in ("1", "2", "message"))
                    except json.JSONDecodeError:
                        pass
                if ts is None:
                    m_ts = _TS_RE.search(line)
                    if m_ts:
                        ts = _parse_iso_timestamp(m_ts.group(0))
                if ts is None or ts < cutoff:
                    continue

                detail_low = detail.lower()
                if is_quota_google:
                    key = ("google", "QUOTA_EXHAUSTED")
                    seen[key] = {
                        "provider": "google",
                        "kind": "QUOTA_EXHAUSTED",
                        "timestamp": ts.isoformat(),
                        "detail": "Google AI Ultra monthly allowance exhausted (HTTP 429 google_plan_allowance_exhausted).",
                    }
                if is_quota_xai:
                    key = ("xai", "QUOTA_EXHAUSTED")
                    seen[key] = {
                        "provider": "xai",
                        "kind": "QUOTA_EXHAUSTED",
                        "timestamp": ts.isoformat(),
                        "detail": "xAI SuperGrok weekly quota/credits exhausted (HTTP 402).",
                    }
                if is_auth:
                    prov = _extract_provider_hint(detail_low) or _extract_provider_hint(low)
                    if prov:
                        safe_detail = _redact_secrets(detail).strip()[:200]
                        key = (prov, "REAUTH_REQUIRED")
                        seen[key] = {
                            "provider": prov,
                            "kind": "REAUTH_REQUIRED",
                            "timestamp": ts.isoformat(),
                            "detail": safe_detail,
                        }
    return list(seen.values())


_PROVIDER_FAILURE_REASONS: dict[str, str] = {
    "expired": "oauth status=expired",
    "missing": "oauth status=missing",
    "invalid": "oauth status=invalid",
    "error": "oauth status=error",
}


def _iter_provider_health_entries(auth_section: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract non-secret provider health metadata entries from the OpenClaw status payload."""
    for section_name, section_val in auth_section.items():
        if section_name == "oauth" and isinstance(section_val, dict):
            entries = section_val.get("providers")
            if isinstance(entries, list):
                return [entry for entry in entries if isinstance(entry, dict)]
    return []


def evaluate_alerts(
    status_payload: dict[str, Any],
    log_events: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Build deduplicated auth and quota alerts without false positives on `expiring` OAuth tokens."""
    auth = status_payload.get("auth") if isinstance(status_payload.get("auth"), dict) else {}

    reauth_reasons: dict[str, list[str]] = {}
    quota_reasons: dict[str, list[str]] = {}

    def _add_reauth(provider: str, reason: str) -> None:
        prov = provider.strip().lower()
        if not prov:
            return
        reauth_reasons.setdefault(prov, [])
        if reason not in reauth_reasons[prov]:
            reauth_reasons[prov].append(reason)

    for prov_entry in _iter_provider_health_entries(auth):
        if not isinstance(prov_entry, dict):
            continue
        prov = str(prov_entry.get("provider") or "").strip().lower()
        status = str(prov_entry.get("status") or "").strip().lower()
        remaining_ms = prov_entry.get("remainingMs")
        # `expiring` with remainingMs > 0 is normal for 1h/4h auto-refresh access tokens.
        if status == "expired":
            _add_reauth(prov, _PROVIDER_FAILURE_REASONS["expired"])
        elif status == "missing":
            _add_reauth(prov, _PROVIDER_FAILURE_REASONS["missing"])
        elif status == "invalid":
            _add_reauth(prov, _PROVIDER_FAILURE_REASONS["invalid"])
        elif status == "error":
            _add_reauth(prov, _PROVIDER_FAILURE_REASONS["error"])
        elif status == "expiring" and isinstance(remaining_ms, (int, float)) and remaining_ms <= 0:
            _add_reauth(prov, "oauth remainingMs<=0")
        elif isinstance(remaining_ms, (int, float)) and remaining_ms <= 0 and status != "static":
            _add_reauth(prov, "oauth access token expired (remainingMs<=0)")

    for item in auth.get("unusableProfiles") or []:
        if isinstance(item, dict):
            prov = str(item.get("provider") or _extract_provider_hint(json.dumps(item).lower()) or "").strip().lower()
            reason = str(item.get("reason") or item.get("status") or "unusable profile").lower()
        else:
            raw = str(item)
            prov = _extract_provider_hint(raw.lower()) or ""
            reason = raw.lower()
        if prov and any(w in reason for w in ("auth", "expired", "invalid", "missing", "revoked", "login")):
            _add_reauth(prov, f"unusable profile ({reason[:80]})")

    for issue in auth.get("modelRouteIssues") or []:
        if isinstance(issue, dict):
            model_ref = str(issue.get("model") or issue.get("route") or "")
            msg = str(issue.get("message") or issue.get("reason") or "")
        else:
            model_ref = str(issue)
            msg = model_ref
        prov = _extract_provider_hint(f"{model_ref} {msg}".lower())
        # Only raise REAUTH_REQUIRED on concrete auth failure signals, never indeterminate/ok checks.
        if prov and any(w in msg.lower() for w in ("expired", "sign in", "login", "invalid_grant", "401", "revoked", "missing auth")):
            _add_reauth(prov, f"route issue ({model_ref})")

    for missing in auth.get("missingProvidersInUse") or []:
        prov = str(missing).strip().lower()
        if prov:
            _add_reauth(prov, "missing provider credentials in active use")

    for ev in log_events:
        prov = str(ev.get("provider") or "").strip().lower()
        kind = str(ev.get("kind") or "")
        detail = str(ev.get("detail") or "")
        if not prov:
            continue
        if kind == "REAUTH_REQUIRED":
            _add_reauth(prov, f"recent log auth failure ({detail[:100]})")
        elif kind == "QUOTA_EXHAUSTED":
            quota_reasons.setdefault(prov, [])
            if detail not in quota_reasons[prov]:
                quota_reasons[prov].append(detail)

    alerts: list[dict[str, Any]] = []
    for prov in sorted(reauth_reasons):
        reasons = reauth_reasons[prov]
        alerts.append(
            {
                "key": f"{prov}:REAUTH_REQUIRED",
                "provider": prov,
                "kind": "REAUTH_REQUIRED",
                "severity": "critical",
                "summary": f"Reautenticação necessária para {prov}: {'; '.join(reasons)}",
                "action": f"Execute: {reauth_command_for(prov)}",
            }
        )
    for prov in sorted(quota_reasons):
        reasons = quota_reasons[prov]
        alerts.append(
            {
                "key": f"{prov}:QUOTA_EXHAUSTED",
                "provider": prov,
                "kind": "QUOTA_EXHAUSTED",
                "severity": "warning",
                "summary": f"Cota de uso esgotada em {prov}: {'; '.join(reasons)}",
                "action": "OAuth está válido (não precisa reautenticar); aguardar reset da cota ou usar fallback.",
            }
        )
    return alerts


def send_desktop_notification(
    title: str,
    body: str,
    *,
    urgency: str = "normal",
    icon: str = "dialog-information",
) -> bool:
    """Send a desktop notification via `notify-send` (Linux) or `osascript` (macOS)."""
    system = platform.system()
    if system == "Linux":
        notify_bin = shutil.which("notify-send")
        if not notify_bin:
            return False
        try:
            proc = subprocess.run(
                [
                    notify_bin,
                    "--app-name=Stochology OpenClaw",
                    f"--urgency={urgency}",
                    f"--icon={icon}",
                    title,
                    body,
                ],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return False
        return proc.returncode == 0
    if system == "Darwin":
        osa_bin = shutil.which("osascript")
        if not osa_bin:
            return False
        escaped_body = body.replace("\\", "\\\\").replace('"', '\\"')
        escaped_title = title.replace("\\", "\\\\").replace('"', '\\"')
        script = f'display notification "{escaped_body}" with title "{escaped_title}"'
        try:
            proc = subprocess.run([osa_bin, "-e", script], capture_output=True, text=True, timeout=8, check=False)
        except (OSError, subprocess.SubprocessError):
            return False
        return proc.returncode == 0
    return False


def _atomic_write_json(path: Path, payload: dict[str, Any], mode: int) -> None:
    _atomic_write_text(path, json.dumps(payload, indent=2, sort_keys=True) + "\n", mode)


def reconcile_state_and_notify(
    alerts: list[dict[str, Any]],
    *,
    state_path: Path,
    latest_path: Path,
    now: datetime,
    remind_hours: float = DEFAULT_REMIND_HOURS,
    dry_run: bool = False,
    notifier: Callable[[str, str, str, str], bool] | None = None,
) -> dict[str, Any]:
    """Deduplicate active alerts, send notifications on new/expired cooldowns, and emit resolutions."""
    now_utc = now.astimezone(timezone.utc) if now.tzinfo else now.replace(tzinfo=timezone.utc)
    notify_fn = notifier or (
        lambda title, body, urgency, icon: send_desktop_notification(title, body, urgency=urgency, icon=icon)
    )

    prev_active: dict[str, dict[str, Any]] = {}
    if state_path.is_file():
        try:
            loaded = json.loads(state_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("active"), dict):
                prev_active = loaded["active"]
        except (OSError, json.JSONDecodeError):
            prev_active = {}

    current_by_key = {a["key"]: a for a in alerts}
    next_active: dict[str, dict[str, Any]] = {}
    notified: list[dict[str, Any]] = []
    resolved: list[dict[str, Any]] = []

    remind_delta = timedelta(hours=max(0.05, remind_hours))

    for key, alert in current_by_key.items():
        prior = prev_active.get(key)
        should_notify = False
        if prior is None:
            should_notify = True
        else:
            last_dt = _parse_iso_timestamp(str(prior.get("last_notified_at") or ""))
            if last_dt is None or (now_utc - last_dt) >= remind_delta:
                should_notify = True

        first_seen_at = str(prior.get("first_seen_at")) if prior and prior.get("first_seen_at") else now_utc.isoformat()
        last_notified_at = str(prior.get("last_notified_at") or "") if prior else ""

        if should_notify:
            if alert["kind"] == "REAUTH_REQUIRED":
                title = f"OpenClaw: reautenticar {alert['provider']}"
                icon = "dialog-error"
            else:
                title = f"OpenClaw: cota esgotada ({alert['provider']})"
                icon = "dialog-warning"
            body = f"{alert['summary']}\n{alert['action']}"
            delivered = True if dry_run else bool(notify_fn(title, body, alert["severity"], icon))
            if delivered:
                last_notified_at = now_utc.isoformat()
                notified.append({"key": key, "title": title, "severity": alert["severity"], "delivered": delivered})

        next_active[key] = {
            "first_seen_at": first_seen_at,
            "last_notified_at": last_notified_at,
            "kind": alert["kind"],
            "provider": alert["provider"],
        }

    for key, prior in prev_active.items():
        if key not in current_by_key:
            prov = str(prior.get("provider") or key.split(":", 1)[0])
            kind = str(prior.get("kind") or "ALERT")
            title = f"OpenClaw: {prov} recuperado"
            body = f"Condição anterior ({kind}) resolvida."
            delivered = True if dry_run else bool(notify_fn(title, body, "normal", "dialog-information"))
            resolved.append({"key": key, "provider": prov, "kind": kind, "delivered": delivered})

    latest_payload = {
        "checked_at": now_utc.isoformat(),
        "ok": not any(a["kind"] == "REAUTH_REQUIRED" for a in alerts),
        "alerts": alerts,
        "notified": notified,
        "resolved": resolved,
    }
    if not dry_run:
        _atomic_write_json(state_path, {"active": next_active, "updated_at": now_utc.isoformat()}, 0o600)
        _atomic_write_json(latest_path, latest_payload, 0o600)

    return latest_payload


def _reject_systemd_ctl(val: str) -> None:
    if any(ch in val for ch in ("\n", "\r", "\x00")):
        raise ValueError(f"Control character forbidden in systemd unit value: {val!r}")


def _systemd_path_value(val: str) -> str:
    """Format an unquoted absolute path for systemd WorkingDirectory= (rejecting quotes/ctls)."""
    _reject_systemd_ctl(val)
    if any(ch in val for ch in ('"', "'")):
        raise ValueError(f"Quotes forbidden in systemd WorkingDirectory path: {val!r}")
    if not val.startswith("/"):
        raise ValueError(f"systemd WorkingDirectory must be absolute: {val!r}")
    return val.replace("\\", "\\\\").replace("%", "%%")


def _systemd_env_quote(val: str) -> str:
    """Double-quote a value for systemd Environment= without doubling '$'."""
    _reject_systemd_ctl(val)
    escaped = val.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%")
    return f'"{escaped}"'


def _systemd_exec_quote(val: str) -> str:
    """Double-quote an argument for systemd ExecStart=, escaping '$' as '$$'."""
    _reject_systemd_ctl(val)
    escaped = val.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$")
    return f'"{escaped}"'


def _atomic_write_text(path: Path, content: str, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    fd_open = True
    try:
        os.fchmod(fd, mode)
        fh = os.fdopen(fd, "w", encoding="utf-8", newline="\n")
        fd_open = False
        with fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        if fd_open:
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def install_systemd_user_units(
    *,
    repo_root: Path,
    openclaw_dir: Path,
    interval_minutes: int = DEFAULT_INTERVAL_MINUTES,
) -> dict[str, Any]:
    """Install and enable a `systemd --user` timer to run this watchdog periodically."""
    if platform.system() != "Linux":
        raise RuntimeError("systemd --user installation is only supported on Linux")
    systemd_dir = Path.home() / ".config" / "systemd" / "user"
    systemd_dir.mkdir(parents=True, exist_ok=True)
    service_path = systemd_dir / "stochology-openclaw-auth-watch.service"
    timer_path = systemd_dir / "stochology-openclaw-auth-watch.timer"

    script_path = Path(__file__).resolve()
    py_bin = sys.executable or "python3"
    openclaw_bin = shutil.which("openclaw")
    extra_path = str(Path(openclaw_bin).parent) if openclaw_bin else ""
    env_line = (
        f"Environment={_systemd_env_quote(f'PATH={extra_path}:{os.environ.get("PATH", "")}')}\n"
        if extra_path
        else ""
    )

    service_text = (
        "[Unit]\n"
        "Description=Stochology OpenClaw OAuth and Quota Watchdog\n"
        "After=graphical-session.target\n\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"WorkingDirectory={_systemd_path_value(str(repo_root.resolve()))}\n"
        f"{env_line}"
        f"ExecStart={_systemd_exec_quote(py_bin)} {_systemd_exec_quote(str(script_path))} "
        f"--openclaw-dir {_systemd_exec_quote(str(openclaw_dir.expanduser()))}\n"
    )
    timer_text = (
        "[Unit]\n"
        "Description=Periodic check for OpenClaw OAuth expiration and provider quota\n\n"
        "[Timer]\n"
        "OnBootSec=2min\n"
        f"OnUnitActiveSec={max(1, interval_minutes)}min\n"
        "AccuracySec=30s\n"
        "Persistent=true\n\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )
    _atomic_write_text(service_path, service_text, 0o644)
    _atomic_write_text(timer_path, timer_text, 0o644)

    subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
    subprocess.run(["systemctl", "--user", "enable", "--now", timer_path.name], check=True)
    return {
        "service_path": str(service_path),
        "timer_path": str(timer_path),
        "interval_minutes": max(1, interval_minutes),
        "enabled": True,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for OpenClaw auth and quota watchdog."""
    parser = argparse.ArgumentParser(description="Monitor OpenClaw OAuth/quota status and send desktop alerts.")
    parser.add_argument(
        "--openclaw-dir",
        type=Path,
        default=Path(os.environ.get("OPENCLAW_DIR", Path.home() / ".openclaw")),
        help="Path to the OpenClaw state/config directory (default: ~/.openclaw).",
    )
    parser.add_argument("--remind-hours", type=float, default=DEFAULT_REMIND_HOURS)
    parser.add_argument("--log-window-minutes", type=int, default=DEFAULT_LOG_WINDOW_MINUTES)
    parser.add_argument("--interval-minutes", type=int, default=DEFAULT_INTERVAL_MINUTES)
    parser.add_argument("--install-systemd", action="store_true")
    parser.add_argument("--test-notify", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    openclaw_dir = args.openclaw_dir.expanduser()
    if args.install_systemd:
        res = install_systemd_user_units(
            repo_root=DEFAULT_REPO_ROOT,
            openclaw_dir=openclaw_dir,
            interval_minutes=args.interval_minutes,
        )
        print(json.dumps(res, indent=2))
        return 0

    if args.test_notify:
        ok = send_desktop_notification(
            "Stochology OpenClaw — Monitor de Auth ativo",
            "Alertas críticos de reautenticação (OAuth) e avisos de cota configurados.",
            urgency="normal",
            icon="dialog-information",
        )
        print(json.dumps({"test_notify_delivered": ok}))
        return 0 if ok else 1

    now = datetime.now(tz=timezone.utc)
    try:
        status_payload = fetch_models_status()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        alerts = [
            {
                "key": "openclaw:WATCHDOG_STATUS_ERROR",
                "provider": "openclaw",
                "kind": "REAUTH_REQUIRED",
                "severity": "critical",
                "summary": f"Falha ao consultar openclaw models status: {exc}",
                "action": "Verifique `openclaw models status` no terminal.",
            }
        ]
    else:
        log_events = scan_recent_log_events(
            openclaw_dir / "logs",
            now=now,
            window_minutes=args.log_window_minutes,
        )
        alerts = evaluate_alerts(status_payload, log_events)

    result = reconcile_state_and_notify(
        alerts,
        state_path=openclaw_dir / "state" / "auth-watch-state.json",
        latest_path=openclaw_dir / "state" / "auth-watch-latest.json",
        now=now,
        remind_hours=args.remind_hours,
        dry_run=args.dry_run,
    )
    if args.json:
        print(json.dumps(result, indent=2))
    elif result["alerts"]:
        for alert in result["alerts"]:
            print(f"[{alert['severity'].upper()}] {alert['summary']} -> {alert['action']}")
    else:
        print("OK: OpenClaw OAuth e provedores sem pendências.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
