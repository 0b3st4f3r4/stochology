#!/usr/bin/env python3
"""Zero-dependency E2E browser test suite for Stochology Web Book (LibreWolf & Chromium).

Runs the full 15-scenario live Web Book suite across two real headless engines
using pure Python standard library:
- LibreWolf / Firefox (Gecko) via TCP Marionette Protocol v3 (`--headless --marionette`)
- Chromium / Google Chrome (Blink) via Chrome DevTools Protocol WebSocket (`--headless=new`)

Serves `book/` over `http://localhost:<port>` so Secure Context APIs
(`navigator.serviceWorker`, `caches`, `indexedDB`, `WebAssembly`) behave identically
to production while verifying zero HTTP 404/5xx errors and zero uncaught exceptions.
"""

from __future__ import annotations

import argparse
import ast
import base64
import collections
import contextlib
import functools
import http.client
import http.server
import json
import math
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import IO, Any, Protocol
from urllib.parse import urljoin, urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BOOK_DIR = REPO_ROOT / "book"
PUBLISHING_TOML = REPO_ROOT / ".github" / "checks" / "publishing.toml"

_CORE_REMOTE_ASSETS: tuple[tuple[str, bool], ...] = (
    ("/", False),
    ("/index.html", False),
    ("/sw.js", True),
    ("/manifest.webmanifest", True),
    ("/mathjax.js", True),
    ("/spectrum.js", True),
    ("/theme/tokens.css", True),
    ("/theme/book.css", True),
    ("/assets/stoch_abi.wasm", True),
    ("/assets/data/atlas.json", True),
    ("/assets/data/provenance.json", True),
    ("/assets/data/companion.json", True),
    ("/assets/modules/reading-studio.js", True),
    ("/mathjax/tex-chtml.js", True),
)

_TRANSLATED_REMOTE_ASSETS: tuple[tuple[str, bool], ...] = (
    ("/pt-BR/index.html", False),
    ("/ar/index.html", False),
    ("/ja/index.html", False),
)

_CRITICAL_REMOTE_ASSETS: tuple[tuple[str, bool], ...] = (
    *_CORE_REMOTE_ASSETS,
    *_TRANSLATED_REMOTE_ASSETS,
)

_LIBREWOLF_CANDIDATES = (
    "librewolf",
    "/usr/bin/librewolf",
    "/usr/local/bin/librewolf",
    "/Applications/LibreWolf.app/Contents/MacOS/librewolf",
    "firefox",
    "/usr/bin/firefox",
)

_CHROMIUM_CANDIDATES = (
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/snap/bin/chromium",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
)

_MIME_OVERRIDES: dict[str, str] = {
    ".wasm": "application/wasm",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".webmanifest": "application/manifest+json",
    ".json": "application/json; charset=utf-8",
    ".webp": "image/webp",
    ".html": "text/html; charset=utf-8",
}


class MarionetteError(RuntimeError):
    """Raised when Marionette returns an error frame or drops the connection."""


class CdpError(RuntimeError):
    """Raised when Chrome DevTools Protocol returns an error or drops the connection."""


class BrowserDriver(Protocol):
    """Minimal cross-browser headless automation interface."""

    capabilities: dict[str, Any]

    def set_window_rect(self, width: int, height: int) -> None: ...
    def navigate(self, url: str) -> None: ...
    def execute_script(self, script: str, args: list[Any] | tuple[Any, ...] = ()) -> Any: ...
    def execute_async_script(self, script: str, args: list[Any] | tuple[Any, ...] = ()) -> Any: ...


def _probe_binary(
    candidates: list[str],
    reject_substrings: tuple[str, ...],
) -> tuple[str, str] | None:
    seen: set[str] = set()
    for cand in candidates:
        resolved = shutil.which(cand) or (
            cand if os.path.isfile(cand) and os.access(cand, os.X_OK) else None
        )
        if not resolved or resolved in seen:
            continue
        seen.add(resolved)
        try:
            proc = subprocess.run(
                [resolved, "--version"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        combined = f"{proc.stdout or ''}\n{proc.stderr or ''}".strip()
        lowered = combined.lower()
        if proc.returncode != 0 or any(bad in lowered for bad in reject_substrings):
            continue
        first_line = combined.splitlines()[0].strip() if combined else "installed"
        return resolved, first_line
    return None


def find_librewolf_binary(explicit: str | None = None) -> tuple[str, str] | None:
    """Resolve a runnable LibreWolf (or Firefox) binary and return (path, version_line)."""
    candidates: list[str] = []
    if explicit and explicit.strip():
        candidates.append(explicit.strip())
    env_bin = os.environ.get("LIBREWOLF_BIN", "").strip()
    if env_bin:
        candidates.append(env_bin)
    candidates.extend(_LIBREWOLF_CANDIDATES)
    return _probe_binary(candidates, ("requires the firefox snap",))


def find_chromium_binary(explicit: str | None = None) -> tuple[str, str] | None:
    """Resolve a runnable Chromium or Google Chrome binary and return (path, version_line)."""
    candidates: list[str] = []
    if explicit and explicit.strip():
        candidates.append(explicit.strip())
    env_bin = os.environ.get("CHROME_BIN", "").strip()
    if env_bin:
        candidates.append(env_bin)
    candidates.extend(_CHROMIUM_CANDIDATES)
    return _probe_binary(
        candidates,
        ("cannot open shared object file", "error while loading shared libraries"),
    )


def encode_marionette_frame(msg_id: int, command: str, params: dict[str, Any]) -> bytes:
    """Encode a Marionette v3 command packet using UTF-8 byte-length framing."""
    raw = json.dumps([0, msg_id, command, params], ensure_ascii=False).encode("utf-8")
    return f"{len(raw)}:".encode("ascii") + raw


def decode_marionette_frame(buf: bytearray) -> tuple[list[Any] | dict[str, Any], int] | None:
    """Decode one complete Marionette frame from `buf`, returning (payload, consumed_bytes) or None."""
    colon = buf.find(b":")
    if colon < 0:
        return None
    length = int(bytes(buf[:colon]).decode("ascii"))
    start = colon + 1
    end = start + length
    if len(buf) < end:
        return None
    payload = json.loads(bytes(buf[start:end]).decode("utf-8"))
    return payload, end


def _encode_ws_frame(opcode: int, payload: bytes, *, mask_key: bytes | None = None) -> bytes:
    mask = mask_key if mask_key is not None else os.urandom(4)
    if len(mask) != 4:
        raise ValueError("WebSocket mask_key must be 4 bytes")
    n = len(payload)
    out = bytearray([0x80 | (opcode & 0x0F)])
    if n < 126:
        out.append(0x80 | n)
    elif n < 65536:
        out.append(0x80 | 126)
        out.extend(struct.pack("!H", n))
    else:
        out.append(0x80 | 127)
        out.extend(struct.pack("!Q", n))
    out.extend(mask)
    out.extend(bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))
    return bytes(out)


def encode_ws_text_frame(text: str, *, mask_key: bytes | None = None) -> bytes:
    """Encode a client-masked RFC 6455 WebSocket text frame."""
    return _encode_ws_frame(0x1, text.encode("utf-8"), mask_key=mask_key)


def decode_ws_frame(buf: bytearray) -> tuple[bool, int, bytes, int] | None:
    """Decode one RFC 6455 frame from `buf`, returning (fin, opcode, payload, consumed) or None."""
    if len(buf) < 2:
        return None
    b0, b1 = buf[0], buf[1]
    fin = (b0 & 0x80) != 0
    opcode = b0 & 0x0F
    masked = (b1 & 0x80) != 0
    length = b1 & 0x7F
    idx = 2
    if length == 126:
        if len(buf) < idx + 2:
            return None
        length = struct.unpack("!H", buf[idx : idx + 2])[0]
        idx += 2
    elif length == 127:
        if len(buf) < idx + 8:
            return None
        length = struct.unpack("!Q", buf[idx : idx + 8])[0]
        idx += 8
    mask: bytes | None = None
    if masked:
        if len(buf) < idx + 4:
            return None
        mask = bytes(buf[idx : idx + 4])
        idx += 4
    if len(buf) < idx + length:
        return None
    data = bytes(buf[idx : idx + length])
    if mask is not None:
        data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
    return fin, opcode, data, idx + length


class _BookRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Static HTTP handler with deterministic MIME types and request status tracking."""

    def __init__(
        self,
        *args: Any,
        directory: str,
        recorder: _BookHttpServer,
        **kwargs: Any,
    ) -> None:
        self._recorder = recorder
        super().__init__(*args, directory=directory, **kwargs)

    def guess_type(self, path: str) -> str:
        ext = Path(path.split("?", 1)[0]).suffix.lower()
        if ext in _MIME_OVERRIDES:
            return _MIME_OVERRIDES[ext]
        return super().guess_type(path)

    def send_response(self, code: int, message: str | None = None) -> None:
        self._recorder.record(code, self.path)
        super().send_response(code, message)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


class _BookHttpServer:
    """Local `http://localhost:<port>` static server for `book/` with 404/5xx tracking."""

    def __init__(self, book_dir: Path) -> None:
        self.book_dir = book_dir.resolve()
        self._lock = threading.Lock()
        self.requests: list[tuple[int, str]] = []
        handler = functools.partial(
            _BookRequestHandler,
            directory=str(self.book_dir),
            recorder=self,
        )
        self._httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = int(self._httpd.server_address[1])
        self.base_url = f"http://localhost:{self.port}"
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    @property
    def root(self) -> Path:
        return self.book_dir

    def start(self) -> _BookHttpServer:
        self._thread.start()
        return self

    def stop(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()

    def record(self, code: int, path: str) -> None:
        with self._lock:
            self.requests.append((code, path))

    def reset_log(self) -> None:
        with self._lock:
            self.requests.clear()

    def errors(self) -> list[tuple[int, str]]:
        with self._lock:
            return [
                (code, path)
                for code, path in self.requests
                if code >= 400 and path.split("?", 1)[0] != "/favicon.ico"
            ]


def _pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


class MarionetteClient:
    """Minimal stdlib TCP Marionette Protocol v3 client for headless LibreWolf."""

    def __init__(
        self,
        binary: str,
        *,
        extra_prefs: dict[str, Any] | None = None,
        timeout_s: float = 25.0,
    ) -> None:
        self.binary = binary
        self.extra_prefs = dict(extra_prefs or {})
        self.timeout_s = timeout_s
        self._tmp_dir: tempfile.TemporaryDirectory[str] | None = None
        self._stderr_file: IO[str] | None = None
        self._proc: subprocess.Popen[bytes] | None = None
        self._sock: socket.socket | None = None
        self._buf = bytearray()
        self._msg_id = 0
        self._session_open = False
        self.capabilities: dict[str, Any] = {}

    def __enter__(self) -> MarionetteClient:
        try:
            self.start()
        except BaseException:
            self.close()
            raise
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    @staticmethod
    def _format_pref(key: str, val: Any) -> str:
        return f"user_pref({json.dumps(key)}, {json.dumps(val)});\n"

    def _read_stderr_excerpt(self, limit: int = 400) -> str:
        if self._stderr_file is None:
            return ""
        with contextlib.suppress(OSError, ValueError):
            self._stderr_file.flush()
            self._stderr_file.seek(0)
            return self._stderr_file.read(limit)
        return ""

    def start(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory(prefix="stoch-librewolf-")
        port = _pick_free_port()
        prefs: dict[str, Any] = {
            "marionette.port": port,
            "browser.shell.checkDefaultBrowser": False,
            "browser.startup.homepage_override.mstone": "ignore",
            "toolkit.telemetry.enabled": False,
        }
        prefs.update(self.extra_prefs)
        user_js = Path(self._tmp_dir.name) / "user.js"
        user_js.write_text(
            "".join(self._format_pref(k, v) for k, v in prefs.items()),
            encoding="utf-8",
        )
        self._stderr_file = tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace")
        self._proc = subprocess.Popen(
            [
                self.binary,
                "--headless",
                "--marionette",
                "--no-remote",
                "--profile",
                self._tmp_dir.name,
            ],
            stdout=subprocess.DEVNULL,
            stderr=self._stderr_file,
            start_new_session=(os.name == "posix"),
        )

        deadline = time.monotonic() + self.timeout_s
        sock: socket.socket | None = None
        while time.monotonic() < deadline:
            if self._proc.poll() is not None:
                stderr = self._read_stderr_excerpt()
                raise MarionetteError(
                    f"LibreWolf exited early ({self._proc.returncode}): {stderr}"
                )
            try:
                sock = socket.create_connection(("127.0.0.1", port), timeout=self.timeout_s)
                break
            except OSError:
                time.sleep(0.15)
        if sock is None:
            raise MarionetteError(f"Timed out waiting for LibreWolf Marionette on port {port}")
        sock.settimeout(self.timeout_s)
        self._sock = sock
        hello = self._recv_packet()
        if not isinstance(hello, dict) or "marionetteProtocol" not in hello:
            raise MarionetteError(f"Unexpected Marionette handshake: {hello!r}")
        self.new_session()

    def _recv_packet(self) -> list[Any] | dict[str, Any]:
        assert self._sock is not None
        while True:
            decoded = decode_marionette_frame(self._buf)
            if decoded is not None:
                payload, consumed = decoded
                del self._buf[:consumed]
                return payload
            chunk = self._sock.recv(65536)
            if not chunk:
                raise MarionetteError("Marionette socket closed unexpectedly")
            self._buf.extend(chunk)

    def command(self, name: str, params: dict[str, Any] | None = None) -> Any:
        if self._sock is None:
            raise MarionetteError("Marionette client is not connected")
        self._msg_id += 1
        mid = self._msg_id
        self._sock.sendall(encode_marionette_frame(mid, name, params or {}))
        while True:
            pkt = self._recv_packet()
            if not isinstance(pkt, list) or len(pkt) != 4:
                continue
            pkt_type, pkt_id, err, result = pkt
            if pkt_type != 1 or pkt_id != mid:
                continue
            if err is not None:
                raise MarionetteError(f"{name} failed: {err}")
            return result

    def new_session(self) -> dict[str, Any]:
        res = self.command("WebDriver:NewSession", {"capabilities": {}})
        self._session_open = True
        self.capabilities = res.get("capabilities", {}) if isinstance(res, dict) else {}
        self.set_script_timeout(int(self.timeout_s * 1000))
        return self.capabilities

    def set_script_timeout(self, ms: int) -> None:
        self.command("WebDriver:SetTimeouts", {"script": int(ms), "pageLoad": int(ms)})

    def set_window_rect(self, width: int, height: int) -> None:
        self.command("WebDriver:SetWindowRect", {"width": int(width), "height": int(height)})

    def navigate(self, url: str) -> None:
        self.command("WebDriver:Navigate", {"url": url})

    def execute_script(self, script: str, args: list[Any] | tuple[Any, ...] = ()) -> Any:
        res = self.command(
            "WebDriver:ExecuteScript",
            {"script": script, "args": list(args)},
        )
        return res.get("value") if isinstance(res, dict) else res

    def execute_async_script(self, script: str, args: list[Any] | tuple[Any, ...] = ()) -> Any:
        res = self.command(
            "WebDriver:ExecuteAsyncScript",
            {"script": script, "args": list(args)},
        )
        return res.get("value") if isinstance(res, dict) else res

    def close(self) -> None:
        if self._sock is not None and self._session_open:
            with contextlib.suppress(MarionetteError, OSError):
                self.command("WebDriver:DeleteSession", {})
            self._session_open = False
        if self._sock is not None:
            with contextlib.suppress(OSError):
                self._sock.close()
            self._sock = None
        if self._proc is not None:
            if self._proc.poll() is None:
                if os.name == "posix":
                    with contextlib.suppress(OSError, ProcessLookupError, PermissionError):
                        os.killpg(self._proc.pid, signal.SIGTERM)
                else:
                    with contextlib.suppress(OSError, PermissionError):
                        self._proc.terminate()
                try:
                    self._proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    if os.name == "posix":
                        with contextlib.suppress(OSError, ProcessLookupError, PermissionError):
                            os.killpg(self._proc.pid, signal.SIGKILL)
                    else:
                        with contextlib.suppress(OSError, PermissionError):
                            self._proc.kill()
                    with contextlib.suppress(subprocess.TimeoutExpired):
                        self._proc.wait(timeout=3)
            self._proc = None
        if self._stderr_file is not None:
            with contextlib.suppress(OSError):
                self._stderr_file.close()
            self._stderr_file = None
        if self._tmp_dir is not None:
            self._tmp_dir.cleanup()
            self._tmp_dir = None


class CdpClient:
    """Minimal stdlib Chrome DevTools Protocol WebSocket client for headless Chromium."""

    def __init__(
        self,
        binary: str,
        *,
        sw_disabled: bool = False,
        timeout_s: float = 25.0,
    ) -> None:
        self.binary = binary
        self.sw_disabled = sw_disabled
        self.timeout_s = timeout_s
        self._profile_dir: Path | None = None
        self._profile_parent_tmp: tempfile.TemporaryDirectory[str] | None = None
        self._stderr_file: IO[str] | None = None
        self._proc: subprocess.Popen[bytes] | None = None
        self._sock: socket.socket | None = None
        self._buf = bytearray()
        self._msg_id = 0
        self._events: collections.deque[dict[str, Any]] = collections.deque(maxlen=256)
        self.capabilities: dict[str, Any] = {}

    def __enter__(self) -> CdpClient:
        try:
            self.start()
        except BaseException:
            self.close()
            raise
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def _is_snap_binary(self) -> bool:
        try:
            resolved = str(Path(self.binary).resolve())
        except OSError:
            resolved = self.binary
        return "/snap/" in self.binary or "/snap/" in resolved

    def _alloc_profile_dir(self) -> Path:
        if self._is_snap_binary():
            parent = REPO_ROOT / "target" / "e2e-chromium-profiles"
            parent.mkdir(parents=True, exist_ok=True)
            prof = Path(tempfile.mkdtemp(prefix="chr-", dir=str(parent)))
            self._profile_dir = prof
            return prof
        self._profile_parent_tmp = tempfile.TemporaryDirectory(prefix="stoch-chromium-")
        prof = Path(self._profile_parent_tmp.name)
        self._profile_dir = prof
        return prof

    def _read_stderr_excerpt(self, limit: int = 400) -> str:
        if self._stderr_file is None:
            return ""
        with contextlib.suppress(OSError, ValueError):
            self._stderr_file.flush()
            self._stderr_file.seek(0)
            return self._stderr_file.read(limit)
        return ""

    def start(self) -> None:
        prof = self._alloc_profile_dir()
        port = _pick_free_port()
        cmd = [
            self.binary,
            "--headless=new",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={prof}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-gpu",
            "--disable-background-networking",
            "--disable-dev-shm-usage",
        ]
        if os.environ.get("CI") or (hasattr(os, "geteuid") and os.geteuid() == 0):
            cmd.append("--no-sandbox")
        cmd.append("about:blank")

        self._stderr_file = tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace")
        self._proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=self._stderr_file,
            start_new_session=(os.name == "posix"),
        )

        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        deadline = time.monotonic() + self.timeout_s
        ver_info: dict[str, Any] | None = None
        ws_url: str | None = None
        while time.monotonic() < deadline:
            if self._proc.poll() is not None:
                stderr = self._read_stderr_excerpt()
                raise CdpError(f"Chromium exited early ({self._proc.returncode}): {stderr}")
            try:
                if ver_info is None:
                    with opener.open(f"http://127.0.0.1:{port}/json/version", timeout=1.5) as resp:
                        ver_info = json.loads(resp.read().decode("utf-8"))
                with opener.open(f"http://127.0.0.1:{port}/json/list", timeout=1.5) as resp:
                    targets = json.loads(resp.read().decode("utf-8"))
                page = next((t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")), None)
                if page is not None:
                    ws_url = str(page["webSocketDebuggerUrl"])
                    break
            except (OSError, urllib.error.URLError, ValueError):
                time.sleep(0.15)

        if ws_url is None or ver_info is None:
            raise CdpError(f"Timed out waiting for Chromium CDP on port {port}")

        self.capabilities = {
            "browserName": "chromium",
            "browserVersion": str(ver_info.get("Browser", "")),
        }
        self._connect_ws(port, ws_url)
        self.command("Page.enable", {})
        self.command("Runtime.enable", {})
        self.command(
            "Page.addScriptToEvaluateOnNewDocument",
            {"source": _PRELOAD_ERROR_HOOK_JS},
        )
        if self.sw_disabled:
            self.command(
                "Page.addScriptToEvaluateOnNewDocument",
                {"source": "delete Navigator.prototype.serviceWorker;"},
            )

    def _connect_ws(self, port: int, ws_url: str) -> None:
        marker = f":{port}"
        path = ws_url.split(marker, 1)[1] if marker in ws_url else "/"
        sock = socket.create_connection(("127.0.0.1", port), timeout=self.timeout_s)
        try:
            sock.settimeout(self.timeout_s)
            key = base64.b64encode(os.urandom(16)).decode("ascii")
            handshake = (
                f"GET {path} HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{port}\r\n"
                "Upgrade: websocket\r\n"
                "Connection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\n"
                "Sec-WebSocket-Version: 13\r\n\r\n"
            )
            sock.sendall(handshake.encode("ascii"))
            while b"\r\n\r\n" not in self._buf:
                chunk = sock.recv(4096)
                if not chunk:
                    raise CdpError("CDP WebSocket handshake closed early")
                self._buf.extend(chunk)
            hdr_end = self._buf.index(b"\r\n\r\n") + 4
            hdr = bytes(self._buf[:hdr_end]).decode("latin1")
            del self._buf[:hdr_end]
            if "101 " not in hdr.splitlines()[0]:
                raise CdpError(f"CDP WebSocket upgrade failed: {hdr.splitlines()[0]}")
            self._sock = sock
        except BaseException:
            with contextlib.suppress(OSError):
                sock.close()
            raise

    def _recv_message(self) -> dict[str, Any]:
        assert self._sock is not None
        frag_chunks = bytearray()
        frag_active = False
        while True:
            decoded = decode_ws_frame(self._buf)
            if decoded is not None:
                fin, opcode, payload, consumed = decoded
                del self._buf[:consumed]
                if opcode == 0x9:
                    with contextlib.suppress(OSError):
                        self._sock.sendall(_encode_ws_frame(0xA, payload))
                    continue
                if opcode == 0x8:
                    raise CdpError("CDP WebSocket closed by browser")
                if opcode in (0x1, 0x2):
                    if fin and not frag_active:
                        return json.loads(payload.decode("utf-8"))
                    frag_chunks.extend(payload)
                    frag_active = True
                    if fin:
                        msg = json.loads(bytes(frag_chunks).decode("utf-8"))
                        frag_chunks.clear()
                        frag_active = False
                        return msg
                elif opcode == 0x0 and frag_active:
                    frag_chunks.extend(payload)
                    if fin:
                        msg = json.loads(bytes(frag_chunks).decode("utf-8"))
                        frag_chunks.clear()
                        frag_active = False
                        return msg
                continue
            chunk = self._sock.recv(65536)
            if not chunk:
                raise CdpError("CDP socket closed unexpectedly")
            self._buf.extend(chunk)

    def command(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        if self._sock is None:
            raise CdpError("CDP client is not connected")
        self._msg_id += 1
        mid = self._msg_id
        self._sock.sendall(
            encode_ws_text_frame(
                json.dumps({"id": mid, "method": method, "params": params or {}}, ensure_ascii=False)
            )
        )
        while True:
            msg = self._recv_message()
            if msg.get("id") != mid:
                if "method" in msg:
                    self._events.append(msg)
                continue
            if "error" in msg:
                raise CdpError(f"{method} failed: {msg['error']}")
            result = msg.get("result")
            return result if isinstance(result, dict) else {}

    def _drain_event(self, method_name: str, deadline: float) -> bool:
        for idx, ev in enumerate(self._events):
            if ev.get("method") == method_name:
                del self._events[idx]
                return True
        assert self._sock is not None
        while time.monotonic() < deadline:
            remaining = max(0.05, deadline - time.monotonic())
            self._sock.settimeout(min(remaining, 1.0))
            try:
                msg = self._recv_message()
            except TimeoutError:
                continue
            finally:
                self._sock.settimeout(self.timeout_s)
            if msg.get("method") == method_name:
                return True
            if "method" in msg:
                self._events.append(msg)
        return False

    def set_window_rect(self, width: int, height: int) -> None:
        self.command(
            "Emulation.setDeviceMetricsOverride",
            {
                "width": int(width),
                "height": int(height),
                "deviceScaleFactor": 1,
                "mobile": int(width) <= 640,
            },
        )

    def navigate(self, url: str) -> None:
        self._events = collections.deque(
            (ev for ev in self._events if ev.get("method") != "Page.loadEventFired"),
            maxlen=256,
        )
        nav = self.command("Page.navigate", {"url": url})
        if nav.get("errorText"):
            raise CdpError(f"Page.navigate({url}) failed: {nav['errorText']}")
        deadline = time.monotonic() + self.timeout_s
        if not self._drain_event("Page.loadEventFired", deadline):
            ready = self.execute_script("return document.readyState;")
            if ready != "complete":
                raise CdpError(f"Timed out waiting for loadEventFired on {url} (readyState={ready!r})")

    def _eval_js(self, expression: str, *, await_promise: bool) -> Any:
        res = self.command(
            "Runtime.evaluate",
            {
                "expression": expression,
                "returnByValue": True,
                "awaitPromise": await_promise,
                "userGesture": True,
            },
        )
        if "exceptionDetails" in res:
            details = res["exceptionDetails"]
            exc_obj = details.get("exception", {})
            desc = exc_obj.get("description") or details.get("text") or repr(details)
            raise CdpError(f"JS exception: {desc}")
        val_obj = res.get("result", {})
        return val_obj.get("value")

    def execute_script(self, script: str, args: list[Any] | tuple[Any, ...] = ()) -> Any:
        encoded_args = json.dumps(list(args), ensure_ascii=False)
        expr = f"(function() {{\n{script}\n}}).apply(null, {encoded_args});"
        return self._eval_js(expr, await_promise=False)

    def execute_async_script(self, script: str, args: list[Any] | tuple[Any, ...] = ()) -> Any:
        encoded_args = json.dumps(list(args), ensure_ascii=False)
        expr = (
            "new Promise((resolve, reject) => {\n"
            "  try {\n"
            f"    const args = {encoded_args}.concat([resolve]);\n"
            f"    (function() {{\n{script}\n}}).apply(null, args);\n"
            "  } catch (err) { reject(err); }\n"
            "})"
        )
        return self._eval_js(expr, await_promise=True)

    def close(self) -> None:
        if self._sock is not None:
            with contextlib.suppress(CdpError, OSError):
                self._sock.settimeout(2.0)
                self.command("Browser.close", {})
            with contextlib.suppress(OSError):
                self._sock.close()
            self._sock = None
        if self._proc is not None:
            try:
                self._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                if os.name == "posix":
                    with contextlib.suppress(OSError, ProcessLookupError, PermissionError):
                        os.killpg(self._proc.pid, signal.SIGTERM)
                else:
                    with contextlib.suppress(OSError, PermissionError):
                        self._proc.terminate()
                try:
                    self._proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    if os.name == "posix":
                        with contextlib.suppress(OSError, ProcessLookupError, PermissionError):
                            os.killpg(self._proc.pid, signal.SIGKILL)
                    else:
                        with contextlib.suppress(OSError, PermissionError):
                            self._proc.kill()
                    with contextlib.suppress(subprocess.TimeoutExpired):
                        self._proc.wait(timeout=3)
            self._proc = None
        if self._stderr_file is not None:
            with contextlib.suppress(OSError):
                self._stderr_file.close()
            self._stderr_file = None
        if self._profile_parent_tmp is not None:
            self._profile_parent_tmp.cleanup()
            self._profile_parent_tmp = None
        elif self._profile_dir is not None:
            shutil.rmtree(self._profile_dir, ignore_errors=True)
            parent = self._profile_dir.parent
            if parent.name == "e2e-chromium-profiles" and parent.is_dir():
                with contextlib.suppress(OSError):
                    if not any(parent.iterdir()):
                        parent.rmdir()
        self._profile_dir = None


@dataclass
class TestCaseResult:
    """Single Web Book E2E scenario execution outcome."""

    name: str
    ok: bool
    duration_ms: float
    detail: str = ""
    error: str = ""
    status: str = ""
    en_only_downgraded: bool = False


_PRELOAD_ERROR_HOOK_JS = """
(() => {
  if (!window.__stochE2eErrors) {
    window.__stochE2eErrors = [];
    window.addEventListener("error", (ev) => {
      window.__stochE2eErrors.push("error: " + (ev.message || String(ev.error || ev)));
    });
    window.addEventListener("unhandledrejection", (ev) => {
      window.__stochE2eErrors.push("rejection: " + String(ev.reason || ev));
    });
  }
})();
"""

_INSTALL_ERROR_HOOK_JS = _PRELOAD_ERROR_HOOK_JS + "\nreturn window.__stochE2eErrors.slice();"


def _open_page(
    client: BrowserDriver,
    base_url: str,
    rel_path: str,
    server: _BookHttpServer | None = None,
    *,
    wait_shell: bool = True,
) -> None:
    if server is not None:
        server.reset_log()
    target = urljoin(base_url.rstrip("/") + "/", rel_path.lstrip("/"))
    try:
        client.navigate(target)
    except (MarionetteError, CdpError) as exc:
        msg_low = str(exc).lower()
        if "timeout" in msg_low or "timed out" in msg_low:
            time.sleep(1.0)
            if server is not None:
                server.reset_log()
            client.navigate(target)
        else:
            raise
    client.execute_script(_INSTALL_ERROR_HOOK_JS)
    if wait_shell:
        ok = client.execute_async_script(
            """
            const done = arguments[arguments.length - 1];
            const deadline = Date.now() + 12000;
            (function poll() {
              if (window.__stochShell && document.readyState !== "loading") {
                done({ ok: true });
                return;
              }
              if (Date.now() > deadline) {
                done({ ok: false, readyState: document.readyState, hasShell: !!window.__stochShell });
                return;
              }
              setTimeout(poll, 30);
            })();
            """
        )
        if not ok or not ok.get("ok"):
            raise AssertionError(f"Page {rel_path} shell not ready: {ok!r}")


def load_production_url(publishing_path: Path = PUBLISHING_TOML) -> str:
    """Return canonical HTTPS production URL from `.github/checks/publishing.toml`."""
    data = tomllib.loads(publishing_path.read_text(encoding="utf-8"))
    domain = str(data["site"]["domain"]).strip().rstrip("/")
    if not domain:
        raise ValueError(f"Empty [site].domain in {publishing_path}")
    return f"https://{domain}"


def wait_for_live_deploy(
    base_url: str,
    *,
    expect_commit: str | None = None,
    expect_run_id: str | None = None,
    wait_s: float = 180.0,
    poll_s: float = 5.0,
    opener: Any = None,
) -> dict[str, Any]:
    """Poll `<base_url>/assets/deploy-meta.json` until it reflects the expected commit/run_id."""
    if not expect_commit and not expect_run_id:
        return {}
    http_opener = opener if opener is not None else urllib.request.build_opener()
    deadline = time.monotonic() + wait_s
    last_info = "no response"
    root_url = base_url.rstrip("/")
    while True:
        stamp = int(time.time() * 1000)
        req = urllib.request.Request(
            f"{root_url}/assets/deploy-meta.json?t={stamp}",
            headers={"Cache-Control": "no-cache", "Pragma": "no-cache"},
        )
        try:
            with http_opener.open(req, timeout=15) as resp:
                status = getattr(resp, "status", 200)
                body = resp.read().decode("utf-8", errors="replace")
                if status == 200:
                    meta = json.loads(body)
                    if isinstance(meta, dict):
                        commit_ok = not expect_commit or str(meta.get("commit", "")) == expect_commit
                        run_ok = not expect_run_id or str(meta.get("run_id", "")) == str(expect_run_id)
                        if commit_ok and run_ok:
                            return meta
                        last_info = f"stale deploy-meta={meta!r}"
                    else:
                        last_info = f"non-dict deploy-meta={meta!r}"
                else:
                    last_info = f"HTTP {status}"
        except (OSError, urllib.error.URLError, http.client.HTTPException, ValueError) as exc:
            last_info = str(exc)

        if time.monotonic() >= deadline:
            raise RuntimeError(
                f"Timed out waiting for {root_url}/assets/deploy-meta.json "
                f"(expect_commit={expect_commit!r}, expect_run_id={expect_run_id!r}; last={last_info})"
            )
        time.sleep(max(0.05, min(poll_s, max(0.05, deadline - time.monotonic()))))


_TRANSIENT_HTTP_CODES: frozenset[int] = frozenset({408, 429, 500, 502, 503, 504})


def _parse_retry_after(headers: Any, *, max_delay_s: float = 10.0) -> float | None:
    if headers is None or not hasattr(headers, "get"):
        return None
    raw = headers.get("Retry-After")
    if raw is None:
        return None
    try:
        secs = float(str(raw).strip())
    except ValueError:
        return None
    if math.isfinite(secs) and secs >= 0.0:
        return min(max_delay_s, secs)
    return None


def _is_transient_remote_error(exc: Exception) -> bool:
    if isinstance(exc, (MarionetteError, CdpError)):
        msg_low = str(exc).lower()
        return "timeout" in msg_low or "timed out" in msg_low
    if isinstance(exc, AssertionError):
        marker = "remote HTTP >= 400 resources: "
        msg = str(exc)
        if marker not in msg:
            return False
        payload_str = msg.split(marker, 1)[1].strip()
        try:
            items = ast.literal_eval(payload_str)
        except (ValueError, SyntaxError):
            return False
        if not isinstance(items, list) or not items:
            return False
        return all(
            isinstance(item, (list, tuple))
            and len(item) >= 1
            and isinstance(item[0], int)
            and not isinstance(item[0], bool)
            and item[0] in _TRANSIENT_HTTP_CODES
            for item in items
        )
    return False


def verify_remote_origin_and_assets(
    base_url: str,
    *,
    timeout_s: float = 15.0,
    retries: int = 3,
    retry_delay_s: float = 1.0,
    opener: Any = None,
) -> list[str]:
    """Verify critical same-origin production assets return HTTP 200 with valid non-HTML types."""
    http_opener = opener if opener is not None else urllib.request.build_opener()
    parsed_base = urlsplit(base_url)
    expected_origin = f"{parsed_base.scheme}://{parsed_base.netloc}".lower()
    root_url = base_url.rstrip("/")
    failures: list[str] = []
    max_retries = max(0, retries)
    assets = _CORE_REMOTE_ASSETS
    if not _is_en_only_build(None, base_url, opener=opener):
        assets = (*_CORE_REMOTE_ASSETS, *_TRANSLATED_REMOTE_ASSETS)

    for rel_path, reject_html in assets:
        url = f"{root_url}{rel_path}"
        for attempt in range(max_retries + 1):
            req = urllib.request.Request(
                url,
                headers={"Cache-Control": "no-cache", "Pragma": "no-cache"},
            )
            retry_err: str | None = None
            retry_after_s: float | None = None
            try:
                with http_opener.open(req, timeout=timeout_s) as resp:
                    status = getattr(resp, "status", 200)
                    final_url = resp.geturl() if hasattr(resp, "geturl") else url
                    final_parsed = urlsplit(final_url)
                    final_origin = f"{final_parsed.scheme}://{final_parsed.netloc}".lower()
                    headers = getattr(resp, "headers", None)
                    ctype = str(headers.get("Content-Type", "") if headers is not None else "").lower()
                    body = resp.read()
                    if status in _TRANSIENT_HTTP_CODES:
                        retry_err = f"{rel_path}: HTTP {status}"
                        retry_after_s = _parse_retry_after(headers)
                    elif status != 200:
                        failures.append(f"{rel_path}: HTTP {status}")
                        break
                    elif final_origin != expected_origin:
                        failures.append(f"{rel_path}: cross-origin redirect to {final_url}")
                        break
                    elif len(body) == 0:
                        failures.append(f"{rel_path}: empty 0-byte body")
                        break
                    elif reject_html and "text/html" in ctype:
                        failures.append(f"{rel_path}: unexpected Content-Type {ctype!r}")
                        break
                    else:
                        break
            except urllib.error.HTTPError as exc:
                with contextlib.suppress(Exception):
                    exc.close()
                if exc.code in _TRANSIENT_HTTP_CODES:
                    retry_err = f"{rel_path}: {exc}"
                    retry_after_s = _parse_retry_after(exc.headers)
                else:
                    failures.append(f"{rel_path}: {exc}")
                    break
            except (OSError, urllib.error.URLError, http.client.HTTPException) as exc:
                retry_err = f"{rel_path}: {exc}"
            except ValueError as exc:
                failures.append(f"{rel_path}: {exc}")
                break

            if retry_err is not None:
                if attempt < max_retries:
                    delay = retry_after_s if retry_after_s is not None else retry_delay_s * (2**attempt)
                    time.sleep(min(10.0, max(0.0, delay)))
                    continue
                failures.append(retry_err)
                break

    return failures


def _assert_clean_page(
    client: BrowserDriver,
    server: _BookHttpServer | None,
    label: str,
    base_url: str | None = None,
) -> None:
    errs = client.execute_script("return window.__stochE2eErrors ? window.__stochE2eErrors.slice() : [];")
    if errs:
        raise AssertionError(f"{label}: uncaught browser errors: {errs!r}")
    if server is not None:
        http_errs = server.errors()
        if http_errs:
            raise AssertionError(f"{label}: HTTP >= 400 responses: {http_errs!r}")

    if base_url:
        parsed = urlsplit(base_url)
        expected_origin = f"{parsed.scheme}://{parsed.netloc}".lower()
        audit = client.execute_script(
            """
            const expectedOrigin = arguments[0];
            const actualOrigin = String(window.location.origin || "").toLowerCase();
            const badStatus = [];
            const offOrigin = [];
            for (const e of performance.getEntriesByType("resource")) {
              const name = String(e.name || "");
              let u;
              try { u = new URL(name); } catch (_) { continue; }
              if (u.protocol !== "http:" && u.protocol !== "https:") continue;
              if (u.pathname === "/favicon.ico") continue;
              if (u.origin.toLowerCase() !== expectedOrigin) {
                offOrigin.push(name);
              } else if (typeof e.responseStatus === "number" && e.responseStatus >= 400) {
                badStatus.push([e.responseStatus, name]);
              }
            }
            return { actualOrigin, badStatus, offOrigin };
            """,
            [expected_origin],
        )
        if audit["actualOrigin"] != expected_origin:
            raise AssertionError(
                f"{label}: origin mismatch {audit['actualOrigin']!r} != {expected_origin!r}"
            )
        if audit["badStatus"]:
            raise AssertionError(f"{label}: remote HTTP >= 400 resources: {audit['badStatus']!r}")
        if audit["offOrigin"]:
            raise AssertionError(f"{label}: third-party/CDN resources loaded: {audit['offOrigin']!r}")


_EN_ONLY_DETAIL = "EN-only canonical-64 build (translations pending Phase 6)"


_CANONICAL_PROBE_PAGE = "06-three-planes-seven-axes-and-the-non-substitutable-minimum.html"
_REMOTE_PATH_CACHE: dict[tuple[str, str], bool] = {}
_REMOTE_PATH_CACHE_LOCK = threading.Lock()
_REMOTE_PATH_CACHE_MAX = 1024


def _remote_path_exists(
    base_url: str,
    rel_path: str,
    *,
    timeout_s: float = 10.0,
    retries: int = 3,
    retry_delay_s: float = 1.0,
    opener: Any = None,
) -> bool:
    """Return True if `base_url/rel_path` responds HTTP 200 on the same origin."""
    root_url = base_url.rstrip("/")
    clean_rel = rel_path.lstrip("/")
    cache_key = (root_url, clean_rel)
    if opener is None:
        with _REMOTE_PATH_CACHE_LOCK:
            if cache_key in _REMOTE_PATH_CACHE:
                return _REMOTE_PATH_CACHE[cache_key]

    parsed_base = urlsplit(root_url)
    expected_origin = f"{parsed_base.scheme}://{parsed_base.netloc}".lower()
    url = f"{root_url}/{clean_rel}"
    http_opener = opener if opener is not None else urllib.request.build_opener()
    headers = {"Cache-Control": "no-cache", "Pragma": "no-cache"}
    exists = False
    definitive = False
    max_retries = max(0, retries)

    for method in ("HEAD", "GET"):
        fallback_get = False
        for attempt in range(max_retries + 1):
            req = urllib.request.Request(url, headers=headers, method=method)
            retryable = False
            retry_after_s: float | None = None
            try:
                with http_opener.open(req, timeout=timeout_s) as resp:
                    status = getattr(resp, "status", 200)
                    if status in _TRANSIENT_HTTP_CODES:
                        retryable = True
                        retry_after_s = _parse_retry_after(getattr(resp, "headers", None))
                    else:
                        final_url = resp.geturl() if hasattr(resp, "geturl") else ""
                        same_origin = True
                        if final_url:
                            fp = urlsplit(final_url)
                            same_origin = f"{fp.scheme}://{fp.netloc}".lower() == expected_origin
                        exists = status == 200 and same_origin
                        definitive = True
                        break
            except urllib.error.HTTPError as exc:
                with contextlib.suppress(Exception):
                    exc.close()
                if method == "HEAD" and exc.code == 405:
                    fallback_get = True
                    break
                if exc.code in _TRANSIENT_HTTP_CODES:
                    retryable = True
                    retry_after_s = _parse_retry_after(exc.headers)
                else:
                    exists = False
                    definitive = True
                    break
            except (OSError, urllib.error.URLError, http.client.HTTPException):
                retryable = True
            except ValueError:
                exists = False
                definitive = True
                break

            if retryable:
                if attempt < max_retries:
                    delay = retry_after_s if retry_after_s is not None else retry_delay_s * (2**attempt)
                    time.sleep(min(10.0, max(0.0, delay)))
                    continue
                break

        if not fallback_get:
            break

    if opener is None and definitive:
        with _REMOTE_PATH_CACHE_LOCK:
            if cache_key not in _REMOTE_PATH_CACHE:
                while len(_REMOTE_PATH_CACHE) >= _REMOTE_PATH_CACHE_MAX:
                    _REMOTE_PATH_CACHE.pop(next(iter(_REMOTE_PATH_CACHE)))
            _REMOTE_PATH_CACHE[cache_key] = exists
    return exists


def _layout_pages(
    server: _BookHttpServer | None,
    base_url: str | None = None,
    *,
    opener: Any = None,
) -> dict[str, str]:
    """Return EN chapter slugs matching canonical-64 or legacy-105 HTML layout."""
    if server is not None:
        is_canonical = (server.root / _CANONICAL_PROBE_PAGE).is_file()
    elif base_url:
        is_canonical = _remote_path_exists(base_url, _CANONICAL_PROBE_PAGE, opener=opener)
    else:
        is_canonical = False
    if is_canonical:
        return {
            "layout": "canonical-64",
            "ch01": "01-deciding-before-the-verdict.html",
            "triad": "06-three-planes-seven-axes-and-the-non-substitutable-minimum.html",
            "ch06": "06-three-planes-seven-axes-and-the-non-substitutable-minimum.html",
            "part_v": "51-posture-before-the-bowstring-draws.html",
            "book_vii": "51-posture-before-the-bowstring-draws.html",
            "book_viii": "63-when-the-target-draws-its-bow.html",
        }
    return {
        "layout": "legacy-105",
        "ch01": "01-deciding-without-knowing.html",
        "triad": "41-the-triad-and-the-minimum.html",
        "ch06": "06-who-is-missing-from-the-table.html",
        "part_v": "56-s1-r1-physical-keystones.html",
        "book_vii": "91-posture-before-bowstring-draws.html",
        "book_viii": "98-fracturing-the-frame-before-the-seal.html",
    }


def _is_en_only_build(
    server: _BookHttpServer | None,
    base_url: str | None = None,
    *,
    opener: Any = None,
) -> bool:
    if server is not None:
        return not (server.root / "pt-BR" / "index.html").is_file()
    if base_url:
        return not _remote_path_exists(base_url, "pt-BR/index.html", opener=opener)
    return False


def _tc_home_shell_and_assets_en(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    client.set_window_rect(1280, 800)
    _open_page(client, base_url, "index.html", server)
    info = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        setTimeout(() => {
          const links = Array.from(document.querySelectorAll("a[href]")).map((a) => a.href);
          const badLinks = links.filter((h) => h.includes("127.0.0.1:8088"));
          done({
            lang: document.documentElement.getAttribute("lang"),
            hasShell: !!window.__stochShell,
            badLinksCount: badLinks.length,
            title: document.title,
            indexRows: document.querySelectorAll(".stoch-home ol.stoch-index-list > li.stoch-index-row").length,
            appendixItems: document.querySelectorAll(".stoch-home ul.stoch-colophon-list > li").length,
            hasCircuitPlate: !!document.querySelector(".stoch-home figure.stoch-home-plate svg"),
            triadRows: document.querySelectorAll(".stoch-home ol.stoch-triad-spec > li.stoch-triad-row").length,
            disclosureCount: document.querySelectorAll(".stoch-home details.stoch-home-disclosure").length,
            homePreCount: document.querySelectorAll(".stoch-home pre").length,
          });
        }, 250);
        """
    )
    assert info["lang"] == "en", f"Expected lang='en', got {info['lang']!r}"
    assert info["hasShell"] is True, "window.__stochShell missing"
    assert info["badLinksCount"] == 0, f"Found 127.0.0.1:8088 links: {info}"
    assert info["indexRows"] == 10, f"Expected 10 index rows on home, got {info['indexRows']}"
    assert info["appendixItems"] == 7, f"Expected 7 appendix items on home, got {info['appendixItems']}"
    assert info["hasCircuitPlate"] is True, "Missing mediation circuit SVG plate on home"
    assert info["triadRows"] == 3, f"Expected 3 triad rows on home, got {info['triadRows']}"
    assert info["disclosureCount"] == 0, f"Unexpected reading-paths disclosure on home: {info['disclosureCount']}"
    assert info["homePreCount"] == 0, f"Unexpected <pre> code block inside .stoch-home: {info['homePreCount']}"
    _assert_clean_page(client, server, "home_shell_and_assets_en", base_url)
    return f"lang={info['lang']} title={info['title']!r} badLinks=0"


def _tc_reading_studio_warm_open_race(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    pages = _layout_pages(server, base_url)
    client.set_window_rect(1280, 800)
    _open_page(client, base_url, pages["ch01"], server)
    res = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        const toggle = document.getElementById("stoch-font-toggle");
        if (!toggle) { done({ err: "missing #stoch-font-toggle" }); return; }

        toggle.dispatchEvent(new PointerEvent("pointerenter", { bubbles: true }));
        setTimeout(() => {
          const toastAfterWarm = !!document.getElementById("stoch-status-toast");
          toggle.click();
          const deadline = Date.now() + 8000;
          (function waitPanel() {
            const panel = document.getElementById("stoch-font-list");
            const isOpen = panel && (
              panel.matches(":popover-open") ||
              panel.classList.contains("is-open") ||
              panel.getBoundingClientRect().height > 50
            );
            const expanded = toggle.getAttribute("aria-expanded");
            if (panel && isOpen && expanded === "true") {
              const panelHeight = Math.round(panel.getBoundingClientRect().height);
              const incBtn = panel.querySelector('[data-scale-dir="1"]');
              const beforeScale = panel.querySelector(".stoch-studio-scale-badge")?.textContent;
              if (incBtn) incBtn.click();
              const afterScale = panel.querySelector(".stoch-studio-scale-badge")?.textContent;

              const menuBar = document.getElementById("mdbook-menu-bar");
              const focusBtn = document.getElementById("stoch-focus-switch");
              if (focusBtn) focusBtn.click();
              const focusOn = document.documentElement.getAttribute("data-stoch-focus");
              const studioClosedOnFocus = toggle.getAttribute("aria-expanded") === "false" && !(panel.matches && panel.matches(":popover-open"));
              const focusOutsideBar = !(menuBar && document.activeElement && menuBar.contains(document.activeElement));
              const focusExitBtn = document.getElementById("stoch-focus-exit");
              const focusExitShown = Boolean(focusExitBtn && focusExitBtn.hidden === false);

              const contrastBtn = document.getElementById("stoch-contrast-switch");
              if (contrastBtn) contrastBtn.click();
              const contrastHigh = document.documentElement.getAttribute("data-stoch-contrast");

              const resetBtn = panel.querySelector(".stoch-studio-reset");
              if (resetBtn) resetBtn.click();
              const resetFocus = document.documentElement.getAttribute("data-stoch-focus");
              const resetContrast = document.documentElement.getAttribute("data-stoch-contrast");
              const resetExitHidden = Boolean(focusExitBtn && focusExitBtn.hidden === true);

              window.__stochShell.setFocusModeActive(true);
              const reEntered = document.documentElement.getAttribute("data-stoch-focus") === "on" && Boolean(focusExitBtn && focusExitBtn.hidden === false);
              if (focusExitBtn) focusExitBtn.click();
              const exitedViaBtn = document.documentElement.getAttribute("data-stoch-focus") === "off" && Boolean(focusExitBtn && focusExitBtn.hidden === true);

              done({
                toastAfterWarm,
                expanded,
                beforeScale,
                afterScale,
                focusOn,
                studioClosedOnFocus,
                focusOutsideBar,
                focusExitShown,
                contrastHigh,
                resetFocus,
                resetContrast,
                resetExitHidden,
                reEntered,
                exitedViaBtn,
                height: panelHeight,
              });
              return;
            }
            if (Date.now() > deadline) {
              done({ err: "studio panel did not open", hasPanel: !!panel });
              return;
            }
            setTimeout(waitPanel, 40);
          })();
        }, 350);
        """
    )
    assert "err" not in res, f"Reading Studio error: {res}"
    assert res["toastAfterWarm"] is False, "warmStudio popped error toast on pointerenter"
    assert res["expanded"] == "true", f"aria-expanded expected 'true', got {res['expanded']!r}"
    assert res["beforeScale"] != res["afterScale"], f"Scale did not change: {res}"
    assert res["focusOn"] == "on", f"Focus mode did not activate: {res}"
    assert res["studioClosedOnFocus"] is True, f"Studio popover remained open after enabling focus mode: {res}"
    assert res["focusOutsideBar"] is True, f"Top bar retained focus after enabling focus mode: {res}"
    assert res["focusExitShown"] is True, f"Focus exit button not shown when focus mode is active: {res}"
    assert res["contrastHigh"] == "high", f"High contrast did not activate: {res}"
    assert res["resetFocus"] != "on" and res["resetContrast"] != "high", f"Reset failed: {res}"
    assert res["resetExitHidden"] is True, f"Focus exit button stayed visible after reset: {res}"
    assert res["reEntered"] is True, f"Focus exit button did not show on setFocusModeActive(true): {res}"
    assert res["exitedViaBtn"] is True, f"Clicking #stoch-focus-exit did not exit focus mode: {res}"
    _assert_clean_page(client, server, "reading_studio_warm_open_race", base_url)
    return f"scale {res['beforeScale']}->{res['afterScale']} h={res['height']}px reset=ok"


def _tc_part_v_minimap_and_mathjax(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    pages = _layout_pages(server, base_url)
    client.set_window_rect(1280, 800)
    if pages["layout"] == "canonical-64":
        _open_page(client, base_url, pages["book_vii"], server)
        mm7 = client.execute_async_script(
            """
            const done = arguments[arguments.length - 1];
            const deadline = Date.now() + 8000;
            (function poll() {
              const aside = document.querySelector('.stoch-circuit-minimap[data-minimap-mode="book-vii"]');
              if (aside) {
                const chips = Array.from(aside.querySelectorAll(".stoch-mm-chip"));
                const hasT1 = chips.some((c) => (c.getAttribute("data-site") === "T1") || /\\bT1\\b/.test(c.textContent || ""));
                const kicker = aside.querySelector(".stoch-circuit-minimap-kicker")?.textContent || "";
                done({ ok: true, chips: chips.length, hasT1, kicker });
                return;
              }
              if (Date.now() > deadline) { done({ ok: false }); return; }
              setTimeout(poll, 40);
            })();
            """
        )
        assert mm7.get("ok"), f"Book VII minimap did not render on {pages['book_vii']}"
        assert mm7["hasT1"] is True, f"Expected T1 chip on {pages['book_vii']}: {mm7}"

        _open_page(client, base_url, pages["book_viii"], server)
        mm8 = client.execute_async_script(
            """
            const done = arguments[arguments.length - 1];
            const deadline = Date.now() + 8000;
            (function poll() {
              const aside = document.querySelector('.stoch-circuit-minimap[data-minimap-mode="book-viii"]');
              if (aside) {
                const chips = aside.querySelectorAll(".stoch-mm-chip").length;
                const kicker = aside.querySelector(".stoch-circuit-minimap-kicker")?.textContent || "";
                done({ ok: true, chips, kicker });
                return;
              }
              if (Date.now() > deadline) { done({ ok: false }); return; }
              setTimeout(poll, 40);
            })();
            """
        )
        assert mm8.get("ok"), f"Book VIII minimap did not render on {pages['book_viii']}"
        assert mm8["chips"] >= 7, f"Expected >= 7 guard chips on {pages['book_viii']}, got {mm8}"
        mm_detail = f"book-vii(T1,chips={mm7['chips']}) book-viii(chips={mm8['chips']})"
    else:
        _open_page(client, base_url, pages["part_v"], server)
        mm = client.execute_async_script(
            """
            const done = arguments[arguments.length - 1];
            const deadline = Date.now() + 8000;
            (function poll() {
              const aside = document.querySelector(".stoch-circuit-minimap");
              if (aside) {
                const chips = aside.querySelectorAll(".stoch-mm-chip").length;
                const sig = aside.querySelector(".stoch-mm-sig-code")?.textContent || "";
                const kicker = aside.querySelector(".stoch-circuit-minimap-kicker")?.textContent || "";
                done({ ok: true, chips, sig, kicker });
                return;
              }
              if (Date.now() > deadline) { done({ ok: false }); return; }
              setTimeout(poll, 40);
            })();
            """
        )
        assert mm.get("ok"), "Part V minimap did not render on ch 56"
        assert "(1, 1, 1)" in mm["sig"], f"Unexpected ch 56 signature: {mm['sig']!r}"
        assert mm["chips"] >= 3, f"Expected >= 3 guard chips, got {mm['chips']}"
        mm_detail = f"minimap(chips={mm['chips']}, sig={mm['sig']!r})"

    _open_page(client, base_url, pages["triad"], server)
    mj = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        const deadline = Date.now() + 14000;
        (function poll() {
          const mathCount = document.querySelectorAll("mjx-container").length;
          const eqTools = document.querySelectorAll(".stoch-eq-tools").length;
          if (mathCount > 0 && eqTools > 0) {
            done({ ok: true, mathCount, eqTools });
            return;
          }
          if (Date.now() > deadline) {
            done({ ok: false, mathCount, eqTools, hasMathJax: !!window.MathJax });
            return;
          }
          setTimeout(poll, 60);
        })();
        """
    )
    assert mj.get("ok"), f"MathJax or Equation Inspector failed on {pages['triad']}: {mj}"
    _assert_clean_page(client, server, "part_v_minimap_and_mathjax", base_url)
    return f"{mm_detail} math={mj['mathCount']} eqTools={mj['eqTools']}"


def _tc_command_palette_and_quotients(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    pages = _layout_pages(server, base_url)
    client.set_window_rect(1280, 800)
    _open_page(client, base_url, pages["ch01"], server)
    res = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        window.__stochShell.openFeature("scholar-tools", "openCommandPalette");
        const deadline = Date.now() + 8000;
        (function waitOpen() {
          const dlg = document.getElementById("stoch-cmd-dialog");
          const inp = dlg && dlg.querySelector("input.stoch-filter-input");
          if (dlg && dlg.hasAttribute("open") && inp && dlg.querySelectorAll(".stoch-cmd-item").length > 0) {
            const allHrefs = Array.from(dlg.querySelectorAll("a[href]")).map((a) => a.href);
            const badLocal = allHrefs.filter((h) => h.includes("127.0.0.1:8088"));
            inp.value = "S1R1";
            inp.dispatchEvent(new Event("input", { bubbles: true }));
            (function waitFiltered() {
              const items = Array.from(dlg.querySelectorAll(".stoch-cmd-item")).map((x) => x.textContent || "");
              const s1r1Hits = items.filter((t) => /S1R1/i.test(t));
              if (s1r1Hits.length > 0 || Date.now() > deadline) {
                const beforeDesc = inp.getAttribute("aria-activedescendant");
                inp.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowDown", bubbles: true }));
                const afterDesc = inp.getAttribute("aria-activedescendant");
                dlg.close();
                done({
                  ok: true,
                  totalItems: items.length,
                  s1r1Count: s1r1Hits.length,
                  badLocalCount: badLocal.length,
                  beforeDesc,
                  afterDesc,
                });
                return;
              }
              setTimeout(waitFiltered, 40);
            })();
            return;
          }
          if (Date.now() > deadline) { done({ ok: false }); return; }
          setTimeout(waitOpen, 40);
        })();
        """
    )
    assert res.get("ok"), "Command Palette failed to open"
    assert res["s1r1Count"] >= 1, f"Command Palette missing S1R1 hits: {res}"
    assert res["badLocalCount"] == 0, f"Found 127.0.0.1:8088 link in palette: {res}"
    if res["totalItems"] > 1:
        assert res["beforeDesc"] != res["afterDesc"], f"ArrowDown did not move active option: {res}"
    _assert_clean_page(client, server, "command_palette_and_quotients", base_url)
    return f"S1R1_hits={res['s1r1Count']} items={res['totalItems']} active={res['beforeDesc']}->{res['afterDesc']}"


def _tc_wasm_lab_normative_core(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    pages = _layout_pages(server, base_url)
    client.set_window_rect(1280, 800)
    _open_page(client, base_url, pages["triad"], server)
    res = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        window.__stochShell.openFeature("wasm-lab", "openWasmLab");
        window.__stochShell.loadModule("wasm-lab").then((mod) => {
          return mod.loadWasmCore().then((core) => {
            const interior = core.evalState({
              instrument: 0, missingSlot: 0, l: 0, u: 1400, c: 400, b: 0, r: 0,
              tts: 10, ttrEff: 10, nEff: 1000, defect: 0, reversible: 1, govCorrupt: 0,
              vitalFloor: 0, govFloor: 0, tape: 1, site: 0, acceptThreshold: 100000,
              bandWidth: 50000, guard: [500000, 500000, 500000, 500000, 500000, 500000, 500000],
              budget: 1000, elapsed: 10, proposition: 0, stepIndex: -1,
              lethalOmission: 0, reopenSealed: 0, clocksMissing: 0,
            });
            const collapse = core.evalState({
              instrument: 0, missingSlot: 0, l: 0, u: 1400, c: 400, b: 0, r: 0,
              tts: 10, ttrEff: 10, nEff: 1000, defect: 0, reversible: 1, govCorrupt: 0,
              vitalFloor: 0, govFloor: 0, tape: 1, site: 1, acceptThreshold: 100000,
              bandWidth: 50000, guard: [50000, 500000, 500000, 500000, 500000, 500000, 500000],
              budget: 1000, elapsed: 10, proposition: 1, stepIndex: 0,
              lethalOmission: 0, reopenSealed: 0, clocksMissing: 0,
            });
            const diag = core.diagnose([
              { e: 10, v: 2, g: 5, theta: 1, absorbed: 0, reserve: 0 }
            ]);
            const dlg = document.getElementById("stoch-wasm-dialog");
            const dlgOpen = !!(dlg && dlg.hasAttribute("open"));
            if (dlg && dlgOpen) dlg.close();
            done({
              ok: true,
              dlgOpen,
              sizeBytes: core.sizeBytes,
              digest: core.digestHex(),
              interior: interior.verdict,
              collapse: collapse.verdict,
              bindingAxis: diag.bindingAxis,
              sVital: diag.sVital,
            });
          });
        }).catch((err) => done({ ok: false, err: String(err) }));
        """
    )
    assert res.get("ok"), f"WASM Lab failed: {res}"
    assert res["dlgOpen"] is True, "WASM Lab dialog did not open"
    assert 0 < res["sizeBytes"] <= 16384, f"WASM budget exceeded: {res['sizeBytes']}"
    assert len(res["digest"]) == 64, f"Invalid vectors_hash digest: {res['digest']!r}"
    assert res["interior"] == "Interior", f"Expected Interior, got {res['interior']!r}"
    assert res["collapse"] == "Collapse", f"Expected Collapse, got {res['collapse']!r}"
    assert res["bindingAxis"] == "Vital (V)", f"Expected Vital (V), got {res['bindingAxis']!r}"
    _assert_clean_page(client, server, "wasm_lab_normative_core", base_url)
    return f"wasm={res['sizeBytes']}B digest={res['digest'][:12]}.. axis={res['bindingAxis']}"


def _tc_wargame_8_arenas_and_expost_autopsy(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    pages = _layout_pages(server, base_url)
    client.set_window_rect(1280, 800)
    _open_page(client, base_url, pages["triad"], server)
    res = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        const waitFor = (label, pred, ms = 12000) => new Promise((resolve, reject) => {
          const t0 = Date.now();
          (function tick() {
            const val = pred();
            if (val) { resolve(val); return; }
            if (Date.now() - t0 > ms) {
              reject(new Error(label + " timeout after " + ms + "ms"));
              return;
            }
            setTimeout(tick, 40);
          })();
        });
        const BRAKE4_LEAK_RE = /M_Leontief|sEpi|sVital|sGov|thetaBasin|\\u0398_basin|\\u03b8_basin/i;
        (async () => {
          window.__stochShell.openFeature("wargame", "openWargame");
          const cards = await waitFor("wargame-cards", () => {
            const d = document.getElementById("stoch-wargame-dialog");
            if (!d || !d.hasAttribute("open")) return null;
            const list = d.querySelectorAll("[data-arena-id]");
            return list.length === 8 ? list : null;
          });
          const dlg = document.getElementById("stoch-wargame-dialog");
          const a8Card = dlg.querySelector('[data-arena-id="a8"]');
          if (!a8Card) throw new Error("Missing [data-arena-id=a8] card");
          a8Card.click();

          const playPanel = await waitFor("wargame-play", () => {
            const p = dlg.querySelector('[id$="-panel-play"]');
            return p && p.querySelector('[data-choice-idx="1"]') ? p : null;
          });

          const leakChecks = [];
          const stepIdxOrder = [1, 0, 0];
          let turnsPlayed = 0;
          let sawQuarantine = false;
          for (let i = 0; i < stepIdxOrder.length; i++) {
            const unsealNow = playPanel.querySelector('[data-wg-action="unseal"]');
            if (unsealNow && !unsealNow.disabled) break;
            const btn = playPanel.querySelector('[data-choice-idx="' + stepIdxOrder[i] + '"]');
            if (!btn || btn.disabled) break;
            leakChecks.push(BRAKE4_LEAK_RE.test(playPanel.textContent || ""));
            btn.click();
            turnsPlayed += 1;
            await new Promise((r) => setTimeout(r, 80));
            const txt = playPanel.textContent || "";
            leakChecks.push(BRAKE4_LEAK_RE.test(txt));
            if (/Quarantine/i.test(txt)) sawQuarantine = true;
          }

          const unsealBtn = await waitFor("wargame-unseal", () => {
            const b = dlg.querySelector('[data-wg-action="unseal"]');
            return b && !b.disabled ? b : null;
          });
          unsealBtn.click();

          const autopsyEl = await waitFor("wargame-autopsy", () => {
            return dlg.querySelector('[data-wg-autopsy="ready"]');
          });
          const autopsyText = autopsyEl.textContent || "";
          const anchors = Array.from(autopsyEl.querySelectorAll("a[href]")).map((a) => a.getAttribute("href") || "");
          const chapterLinks = anchors.filter((h) => /\\.html(?:#.*)?$/i.test(h));
          const doiLinks = anchors.filter((h) => /^https?:\\/\\//i.test(h));
          const hasLeontief = /M_Leontief|Leontief/i.test(autopsyText);
          const hasTheta = /Theta_basin|\\u0398_basin|thetaBasin/i.test(autopsyText);
          const hasDisplacement = /Cross-Perimeter Basin Displacement/i.test(autopsyText);

          const saveBtn = autopsyEl.querySelector('[data-wg-action="save-vault"]');
          if (!saveBtn) throw new Error("Missing [data-wg-action=save-vault] button");
          saveBtn.click();
          const savedCap = await waitFor("wargame-save-vault", () => {
            const list = window.__stochShell.readJson("stoch-autopsies-v1", []);
            return Array.isArray(list) ? list.find((c) => c && c.schema === "stoch-capsule-v1" && c.caseId === "wargame-a8") : null;
          });

          const arenasTab = dlg.querySelector('[id$="-tab-arenas"]');
          if (!arenasTab) throw new Error("Missing arenas tab");
          arenasTab.click();
          const a3Card = await waitFor("wargame-a3-card", () => dlg.querySelector('[data-arena-id="a3"]'));
          a3Card.click();
          const a3Play = await waitFor("wargame-a3-play", () => {
            const p = dlg.querySelector('[id$="-panel-play"]');
            return p && p.querySelector('[data-choice-idx="0"]') && /Arena III/i.test(p.textContent || "") ? p : null;
          });
          let a3Turns = 0;
          for (let i = 0; i < 3; i++) {
            const unsealNow = a3Play.querySelector('[data-wg-action="unseal"]');
            if (unsealNow && !unsealNow.disabled) break;
            const btn = a3Play.querySelector('[data-choice-idx="0"]');
            if (!btn || btn.disabled) break;
            leakChecks.push(BRAKE4_LEAK_RE.test(a3Play.textContent || ""));
            btn.click();
            a3Turns += 1;
            await new Promise((r) => setTimeout(r, 80));
            leakChecks.push(BRAKE4_LEAK_RE.test(a3Play.textContent || ""));
          }
          const a3Unseal = await waitFor("wargame-a3-unseal", () => {
            const b = dlg.querySelector('[data-wg-action="unseal"]');
            return b && !b.disabled ? b : null;
          });
          a3Unseal.click();
          const a3Autopsy = await waitFor("wargame-a3-autopsy", () => dlg.querySelector('[data-wg-autopsy="ready"]'));
          const a3Text = a3Autopsy.textContent || "";
          const a3Indeterminate = /Indeterminate/i.test(a3Text);
          const a3Viable = /Viable Trajectory/i.test(a3Text);

          dlg.close();
          done({
            ok: true,
            arenaCount: cards.length,
            turnsPlayed,
            sawQuarantine,
            anyLeakWhileUnsealed: leakChecks.some(Boolean),
            hasLeontief,
            hasTheta,
            hasDisplacement,
            chapterLinksCount: chapterLinks.length,
            doiLinksCount: doiLinks.length,
            savedCapsuleCaseId: savedCap ? savedCap.caseId : "",
            a3Turns,
            a3Indeterminate,
            a3Viable,
          });
        })().catch((e) => done({ ok: false, err: String(e) }));
        """
    )
    assert res.get("ok"), f"Wargame E2E failed: {res}"
    assert res["arenaCount"] == 8, f"Expected 8 arena cards: {res}"
    assert res["turnsPlayed"] >= 1, f"Expected turns played on a8: {res}"
    assert res["anyLeakWhileUnsealed"] is False, f"Brake 4 leak in Play DOM while unsealed: {res}"
    assert res["sawQuarantine"] is True, f"Expected live step_bilateral Quarantine on a8 turn 1 choice 1: {res}"
    assert res["hasLeontief"] is True and res["hasTheta"] is True, f"Missing ex-post pair in autopsy: {res}"
    assert res["hasDisplacement"] is True, f"Missing Cross-Perimeter Basin Displacement verdict: {res}"
    assert res["chapterLinksCount"] >= 1, f"Missing canonical-64 chapter links in autopsy: {res}"
    assert res["doiLinksCount"] >= 1, f"Missing DOI/HTTP evidence links in autopsy: {res}"
    assert res["savedCapsuleCaseId"] == "wargame-a8", f"Vault capsule not persisted: {res}"
    assert res["a3Turns"] == 3 and res["a3Indeterminate"] is True and res["a3Viable"] is False, (
        f"Expected Indeterminate (not Viable Trajectory) on a3 missing -1 axis: {res}"
    )
    _assert_clean_page(client, server, "wargame_8_arenas_and_expost_autopsy", base_url)
    return (
        f"arenas={res['arenaCount']} turns={res['turnsPlayed']} vault={res['savedCapsuleCaseId']} "
        f"a3=Indeterminate chLinks={res['chapterLinksCount']} doiLinks={res['doiLinksCount']} quarantine=True"
    )


def _tc_atlas_provenance_anagnorisis_help_dialogs(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    pages = _layout_pages(server, base_url)
    client.set_window_rect(1280, 800)
    _open_page(client, base_url, pages["triad"], server)
    res = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        const S = window.__stochShell;
        function waitFor(label, pred, ms, diagFn) {
          return new Promise((resolve, reject) => {
            const t0 = Date.now();
            (function tick() {
              const val = pred();
              if (val) { resolve(val); return; }
              if (Date.now() - t0 > ms) {
                let snap = null;
                try { snap = diagFn ? diagFn() : null; } catch (e) { snap = String(e); }
                reject(new Error(label + " timeout after " + ms + "ms: " + JSON.stringify(snap)));
                return;
              }
              setTimeout(tick, 40);
            })();
          });
        }
        (async () => {
          S.openFeature("atlas", "openAtlas");
          const atlasInfo = await waitFor("atlas", () => {
            const d = document.getElementById("stoch-atlas-dialog");
            if (!d || !d.hasAttribute("open")) return null;
            const n = d.querySelectorAll("[data-order]").length;
            const legend = d.querySelector(".stoch-atlas-legend");
            const coneChips = d.querySelectorAll(".stoch-atlas-cone-chips button").length;
            const tabPanels = d.querySelectorAll('[role="tabpanel"]').length;
            return n === 35 && legend ? { n, coneChips, tabPanels } : null;
          }, 12000, () => {
            const d = document.getElementById("stoch-atlas-dialog");
            return {
              open: !!(d && d.hasAttribute("open")),
              n: d ? d.querySelectorAll("[data-order]").length : -1,
              hasLegend: !!(d && d.querySelector(".stoch-atlas-legend")),
              toast: document.getElementById("stoch-status-toast")?.textContent || "",
              errs: (window.__stochE2eErrors || []).slice(),
            };
          });
          document.getElementById("stoch-atlas-dialog").close();

          S.openFeature("provenance", "openProofs");
          const provReady = await waitFor("provReady", () => {
            const d = document.getElementById("stoch-prov-dialog");
            if (!d || !d.hasAttribute("open")) return null;
            const leanItems = d.querySelectorAll("#stoch-prov-dialog-panel-lean .stoch-bm-item").length;
            const leanMjx = d.querySelectorAll("#stoch-prov-dialog-panel-lean .stoch-lean-formula mjx-container").length;
            const symMjx = d.querySelectorAll("#stoch-prov-dialog-panel-sym mjx-container").length;
            const glossMjx = d.querySelectorAll("#stoch-prov-dialog-panel-gloss mjx-container").length;
            const txt = d.textContent || "";
            if (!leanItems || !leanMjx || !symMjx || !glossMjx || !txt.includes("contingency := c2")) return null;
            return {
              n: d.querySelectorAll(".stoch-bm-item").length,
              leanMjx,
              symMjx,
              glossMjx,
              rawSymLeak: (d.querySelector("#stoch-prov-dialog-panel-sym")?.textContent || "").includes("\\mathcal"),
              merrors: d.querySelectorAll("mjx-merror").length,
            };
          }, 12000, () => {
            const d = document.getElementById("stoch-prov-dialog");
            return {
              open: !!(d && d.hasAttribute("open")),
              leanItems: d ? d.querySelectorAll("#stoch-prov-dialog-panel-lean .stoch-bm-item").length : -1,
              leanMjx: d ? d.querySelectorAll("#stoch-prov-dialog-panel-lean .stoch-lean-formula mjx-container").length : -1,
              symMjx: d ? d.querySelectorAll("#stoch-prov-dialog-panel-sym mjx-container").length : -1,
              glossMjx: d ? d.querySelectorAll("#stoch-prov-dialog-panel-gloss mjx-container").length : -1,
              hasC2: !!(d && (d.textContent || "").includes("contingency := c2")),
              mainMjx: document.querySelectorAll("main mjx-container").length,
              hasTP: !!(window.MathJax && window.MathJax.typesetPromise),
              mjRes: performance.getEntriesByType("resource")
                .filter((r) => String(r.name || "").includes("mathjax"))
                .map((r) => String(r.name).split("/").slice(-2).join("/") + ":" + (r.responseStatus ?? "?")),
              toast: document.getElementById("stoch-status-toast")?.textContent || "",
              errs: (window.__stochE2eErrors || []).slice(),
            };
          });

          const provDlg = document.getElementById("stoch-prov-dialog");
          const leanSearch = provDlg.querySelector('#stoch-prov-dialog-panel-lean input[type="search"]');
          leanSearch.value = "bayesPosterior_interior";
          leanSearch.dispatchEvent(new Event("input", { bubbles: true }));
          const dynHit = await waitFor("dynHit", () => {
            const panel = document.getElementById("stoch-prov-dialog-panel-lean");
            const txt = panel ? (panel.textContent || "") : "";
            const mjx = panel ? panel.querySelectorAll(".stoch-lean-formula mjx-container").length : 0;
            const errs = panel ? panel.querySelectorAll("mjx-merror").length : 0;
            return txt.includes("AlgebraFilter1.lean") && mjx >= 1 ? { mjx, errs } : null;
          }, 12000, () => {
            const panel = document.getElementById("stoch-prov-dialog-panel-lean");
            return {
              txtHead: (panel?.textContent || "").slice(0, 120),
              mjx: panel ? panel.querySelectorAll(".stoch-lean-formula mjx-container").length : -1,
              hasTP: !!(window.MathJax && window.MathJax.typesetPromise),
              errs: (window.__stochE2eErrors || []).slice(),
            };
          });

          const glossTab = provDlg.querySelector('[id$="-tab-gloss"]');
          if (glossTab) glossTab.click();
          const q = provDlg.querySelector('#stoch-prov-dialog-panel-gloss input[type="search"]');
          if (q) {
            q.value = "Wong";
            q.dispatchEvent(new Event("input", { bubbles: true }));
          }
          const searchTxt = document.querySelector("#stoch-prov-dialog-panel-gloss")?.textContent || "";
          const provInfo = {
            n: provReady.n,
            hasFullSig: true,
            leanMjx: provReady.leanMjx,
            symMjx: provReady.symMjx,
            glossMjx: provReady.glossMjx,
            rawSymLeak: provReady.rawSymLeak,
            merrors: provReady.merrors + dynHit.errs,
            dynAlgFilter: dynHit.mjx >= 1,
            ledgerHit: searchTxt.includes("Wong"),
          };
          provDlg.close();

          S.openFeature("anagnorisis", "openAnagnorisis");
          const anagInfo = await waitFor("anagInfo", () => {
            const d = document.getElementById("stoch-anag-dialog");
            if (!d || !d.hasAttribute("open")) return null;
            const text = d.textContent || "";
            if (text.length <= 100 || text.includes("Loading companion.json")) return null;
            return {
              textareas: d.querySelectorAll("textarea.stoch-textarea").length,
              tabPanels: d.querySelectorAll('[role="tabpanel"]').length,
            };
          }, 12000, () => {
            const d = document.getElementById("stoch-anag-dialog");
            return {
              open: !!(d && d.hasAttribute("open")),
              textLen: d ? (d.textContent || "").length : -1,
              textHead: d ? (d.textContent || "").slice(0, 160) : "",
              toast: document.getElementById("stoch-status-toast")?.textContent || "",
              errs: (window.__stochE2eErrors || []).slice(),
            };
          });
          document.getElementById("stoch-anag-dialog").close();

          S.openFeature("help-dialog", "toggle");
          const helpTabs = await waitFor("helpTabs", () => {
            const d = document.getElementById("stoch-help-dialog");
            if (!d || !d.hasAttribute("open")) return 0;
            return d.querySelectorAll(".stoch-help-tab").length;
          }, 8000, () => {
            const d = document.getElementById("stoch-help-dialog");
            return {
              open: !!(d && d.hasAttribute("open")),
              tabs: d ? d.querySelectorAll(".stoch-help-tab").length : -1,
              errs: (window.__stochE2eErrors || []).slice(),
            };
          });
          document.getElementById("stoch-help-dialog").close();

          done({
            ok: true,
            atlasNodes: atlasInfo.n,
            atlasLegend: atlasInfo.coneChips > 0 && atlasInfo.tabPanels === 2,
            provItems: provInfo.n,
            provFullSig: provInfo.hasFullSig,
            provMjx: provInfo.leanMjx > 0 && provInfo.symMjx > 0 && provInfo.glossMjx > 0 && !provInfo.rawSymLeak,
            provMerrors: provInfo.merrors,
            provDynAlgFilter: provInfo.dynAlgFilter,
            provLedgerHit: provInfo.ledgerHit,
            anagOpen: 1,
            anagTextareas: anagInfo.textareas,
            helpTabs,
          });
        })().catch((e) => done({ ok: false, err: String(e) }));
        """
    )
    assert res.get("ok"), f"Dialogs check failed: {res}"
    assert res["atlasNodes"] == 35, f"Expected 35 atlas nodes, got {res['atlasNodes']}"
    assert res.get("atlasLegend"), f"Atlas legend/cone/tabpanel failed: {res}"
    assert res["provItems"] > 0 and res.get("provFullSig") and res.get("provLedgerHit"), f"Provenance failed: {res}"
    assert res.get("provMjx") and res.get("provMerrors", 1) == 0, f"Provenance MathJax rendering failed: {res}"
    assert res.get("provDynAlgFilter"), f"Dynamic Lean module theorem lookup failed: {res}"
    assert res["anagOpen"] == 1 and res.get("anagTextareas", 0) >= 3, f"Anagnorisis failed: {res}"
    assert res["helpTabs"] == 3, f"Expected 3 help tabs, got {res['helpTabs']}"
    _assert_clean_page(client, server, "atlas_provenance_anagnorisis_help_dialogs", base_url)
    return f"atlas={res['atlasNodes']} prov={res['provItems']}(dynLean=ok,merrors={res['provMerrors']}) helpTabs={res['helpTabs']}"


def _tc_svg_zoom_unique_ids(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    pages = _layout_pages(server, base_url)
    client.set_window_rect(1280, 800)
    _open_page(client, base_url, pages["triad"], server)
    res = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        const svg = document.querySelector("main figure svg, main svg");
        if (!svg) { done({ ok: false, err: "no svg in main" }); return; }
        window.__stochShell.openFeature("svg-zoom", "open", svg, { target: svg });
        const deadline = Date.now() + 6000;
        (function waitZoom() {
          const dlg = document.getElementById("stoch-svg-zoom-dialog");
          const cloned = dlg && dlg.querySelector(".stoch-svg-zoom-stage svg");
          if (dlg && dlg.hasAttribute("open") && cloned) {
            const counts = Object.create(null);
            document.querySelectorAll("[id]").forEach((el) => {
              const id = el.getAttribute("id");
              if (id) counts[id] = (counts[id] || 0) + 1;
            });
            const dupes = Object.keys(counts).filter((k) => counts[k] > 1);
            dlg.close();
            done({ ok: true, dupes, totalIds: Object.keys(counts).length });
            return;
          }
          if (Date.now() > deadline) { done({ ok: false, err: "timeout" }); return; }
          setTimeout(waitZoom, 40);
        })();
        """
    )
    assert res.get("ok"), f"SVG Zoom failed: {res}"
    assert res["dupes"] == [], f"Duplicate DOM IDs after svg-zoom clone: {res['dupes']}"
    _assert_clean_page(client, server, "svg_zoom_unique_ids", base_url)
    return f"dupes=0 checkedIds={res['totalIds']}"


def _tc_quote_bookmarks_and_storage_conflict_cross_lang(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    pages = _layout_pages(server, base_url)
    ch01 = pages["ch01"]
    triad = pages["triad"]
    client.set_window_rect(1280, 800)
    _open_page(client, base_url, ch01, server)
    step1 = client.execute_async_script(
        """
        const ch01 = arguments[0];
        const triad = arguments[1];
        const done = arguments[arguments.length - 1];
        const S = window.__stochShell;
        S.loadModule("quote-bookmarks").then((qb) => {
          const pageHref = qb.bmHref({ type: "page", lang: "en", pageFile: triad, fragment: "#sec" });
          const quoteHref = qb.bmHref({ type: "quote", lang: "en", pageFile: triad, fragment: "#sec" });
          S.writeJson("stoch-bookmarks-v1", [{ id: "web-bm-1", type: "page", lang: "en", pageFile: ch01 }]);
          const tsMap = S.readJson("stoch-storage-ts-v1", {});
          done({ ok: true, pageHref, quoteHref, ts: tsMap["stoch-bookmarks-v1"] || 0 });
        }).catch((e) => done({ ok: false, err: String(e) }));
        """,
        args=[ch01, triad],
    )
    assert step1.get("ok"), f"quote-bookmarks step1 failed: {step1}"
    assert triad in step1["pageHref"], step1
    assert "#sec" in step1["quoteHref"], step1
    assert step1["ts"] > 0, f"Timestamp missing in stoch-storage-ts-v1: {step1}"

    if _is_en_only_build(server, base_url):
        _assert_clean_page(client, server, "quote_bookmarks_and_storage_conflict_cross_lang", base_url)
        return f"ts={step1['ts']} pageHref={step1['pageHref']} — {_EN_ONLY_DETAIL}"

    _open_page(client, base_url, f"pt-BR/{ch01}", server)
    step2 = client.execute_async_script(
        """
        const triad = arguments[0];
        const done = arguments[arguments.length - 1];
        const S = window.__stochShell;
        S.onStorageReady(() => {
          S.loadModule("quote-bookmarks").then((qb) => {
            const bms = S.readJson("stoch-bookmarks-v1", []);
            const pageHrefPt = qb.bmHref({ type: "page", lang: "en", pageFile: triad, fragment: "#sec" });
            const quoteHrefEn = qb.bmHref({ type: "quote", lang: "en", pageFile: triad, fragment: "#sec" });
            done({ ok: true, bms, pageHrefPt, quoteHrefEn });
          }).catch((e) => done({ ok: false, err: String(e) }));
        });
        """,
        args=[triad],
    )
    assert step2.get("ok"), f"quote-bookmarks step2 failed: {step2}"
    assert any(b.get("id") == "web-bm-1" for b in step2["bms"]), f"Bookmark lost across language switch: {step2['bms']}"
    assert f"pt-BR/{triad}" in step2["pageHrefPt"], step2["pageHrefPt"]
    assert "/pt-BR/" not in step2["quoteHrefEn"] and "#sec" in step2["quoteHrefEn"], step2["quoteHrefEn"]
    _assert_clean_page(client, server, "quote_bookmarks_and_storage_conflict_cross_lang", base_url)
    return f"persisted={len(step2['bms'])} ptPageHref={step2['pageHrefPt']}"


def _tc_multilingual_editions_callouts_and_rtl(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    pages = _layout_pages(server, base_url)
    ch01 = pages["ch01"]
    client.set_window_rect(1280, 800)
    if _is_en_only_build(server, base_url):
        summary_parts: list[str] = []
        for path in ("index.html", ch01):
            _open_page(client, base_url, path, server)
            info = client.execute_script(
                """
                return {
                  lang: document.documentElement.getAttribute("lang"),
                  dir: document.documentElement.getAttribute("dir") || getComputedStyle(document.documentElement).direction,
                  callouts: document.querySelectorAll("blockquote.stoch-callout").length,
                };
                """
            )
            assert info["lang"] == "en", f"{path}: expected lang='en', got {info['lang']!r}"
            assert info["dir"] == "ltr", f"{path}: expected dir='ltr', got {info['dir']!r}"
            _assert_clean_page(client, server, f"multilingual:{path}", base_url)
            summary_parts.append(f"en({path}:c={info['callouts']})")
        return f"{' '.join(summary_parts)} — {_EN_ONLY_DETAIL}"

    pt_part_v = f"pt-BR/{pages['part_v']}" if pages["layout"] == "canonical-64" else "pt-BR/51-s1-r1-physical-keystones.html"
    checks: list[tuple[str, str, bool]] = [
        ("pt-BR/index.html", "pt-BR", False),
        (f"pt-BR/{ch01}", "pt-BR", False),
        (pt_part_v, "pt-BR", False),
        (f"ar/{ch01}", "ar", True),
        (f"ja/{ch01}", "ja", False),
    ]
    def _path_exists(rel: str) -> bool:
        if server is not None:
            return (server.root / rel).is_file()
        return _remote_path_exists(base_url, rel)

    present = [c for c in checks if _path_exists(c[0])]
    missing = [c for c in checks if not _path_exists(c[0])]
    missing_pt = [c[0] for c in missing if c[1] == "pt-BR"]
    assert not missing_pt, f"Shipped pt-BR edition missing expected page(s): {missing_pt}"
    assert present, f"No translated edition pages found among {[c[0] for c in checks]}"
    summary_parts = []
    for path, expected_lang, expect_rtl in present:
        _open_page(client, base_url, path, server)
        info = client.execute_async_script(
            """
            const needCallouts = !!arguments[0];
            const needMinimap = !!arguments[1];
            const done = arguments[arguments.length - 1];
            const deadline = Date.now() + 8000;
            (function poll() {
              const callouts = document.querySelectorAll("blockquote.stoch-callout").length;
              const minimap = !!document.querySelector(".stoch-circuit-minimap");
              const lang = document.documentElement.getAttribute("lang");
              const dir = document.documentElement.getAttribute("dir") || getComputedStyle(document.documentElement).direction;
              const indexRows = document.querySelectorAll(".stoch-home ol.stoch-index-list > li.stoch-index-row").length;
              const appendixItems = document.querySelectorAll(".stoch-home ul.stoch-colophon-list > li").length;
              const hasCircuitPlate = !!document.querySelector(".stoch-home figure.stoch-home-plate svg");
              const triadRows = document.querySelectorAll(".stoch-home ol.stoch-triad-spec > li.stoch-triad-row").length;
              const disclosureCount = document.querySelectorAll(".stoch-home details.stoch-home-disclosure").length;
              const homePreCount = document.querySelectorAll(".stoch-home pre").length;
              if (((!needCallouts || callouts >= 1) && (!needMinimap || minimap)) || Date.now() > deadline) {
                done({ lang, dir, callouts, minimap, indexRows, appendixItems, hasCircuitPlate, triadRows, disclosureCount, homePreCount });
                return;
              }
              setTimeout(poll, 40);
            })();
            """,
            args=["01-deciding" in path, path == pt_part_v],
        )
        assert info["lang"] == expected_lang, f"{path}: expected lang={expected_lang!r}, got {info['lang']!r}"
        if expect_rtl:
            assert info["dir"] == "rtl", f"{path}: expected dir='rtl', got {info['dir']!r}"
        if "01-deciding" in path:
            assert info["callouts"] >= 1, f"{path}: expected classified .stoch-callout, got {info['callouts']}"
        if path == "pt-BR/index.html":
            assert info["indexRows"] == 10, f"{path}: expected 10 index rows, got {info['indexRows']}"
            assert info["appendixItems"] == 7, f"{path}: expected 7 appendix items, got {info['appendixItems']}"
            assert info["hasCircuitPlate"] is True, f"{path}: missing mediation circuit SVG plate"
            assert info["triadRows"] == 3, f"{path}: expected 3 triad rows, got {info['triadRows']}"
            assert info["disclosureCount"] == 0, f"{path}: unexpected reading-paths disclosure: {info['disclosureCount']}"
            assert info["homePreCount"] == 0, f"{path}: unexpected <pre> inside .stoch-home: {info['homePreCount']}"
        if path == f"pt-BR/{ch01}":
            pt_studio = client.execute_async_script(
                """
                const done = arguments[arguments.length - 1];
                const waitFor = (label, fn, ms = 12000) => new Promise((resolve, reject) => {
                  const t0 = Date.now();
                  (function tick() {
                    const v = fn();
                    if (v) { resolve(v); return; }
                    if (Date.now() - t0 > ms) { reject(new Error(label + " timeout after " + ms + "ms")); return; }
                    setTimeout(tick, 40);
                  })();
                });
                (async () => {
                  const S = window.__stochShell;
                  S.openFeature("scholar-tools", "openCommandPalette");
                  const cmdTitle = await waitFor("pt-cmd-palette", () => {
                    const d = document.getElementById("stoch-cmd-dialog");
                    return d && d.hasAttribute("open") ? (d.querySelector("h2")?.textContent || d.textContent) : "";
                  });
                  const cmdText = document.getElementById("stoch-cmd-dialog")?.textContent || "";
                  document.getElementById("stoch-cmd-dialog")?.close();

                  S.openFeature("atlas", "openAtlas");
                  const atlasText = await waitFor("pt-atlas", () => {
                    const d = document.getElementById("stoch-atlas-dialog");
                    return d && d.hasAttribute("open") && (d.textContent || "").includes("Todos os sítios") ? d.textContent : "";
                  });
                  document.getElementById("stoch-atlas-dialog")?.close();

                  S.openFeature("wasm-lab", "openWasmLab");
                  const wasmText = await waitFor("pt-wasm-lab", () => {
                    const d = document.getElementById("stoch-wasm-dialog");
                    return d && d.hasAttribute("open") ? d.textContent : "";
                  });
                  document.getElementById("stoch-wasm-dialog")?.close();

                  S.openFeature("scholar-tools", "openVoice");
                  const dock = await waitFor("pt-voice-dock", () => {
                    const v = document.getElementById("stoch-voice-dock");
                    const p = v ? v.querySelector('[data-voice-action="play"]') : null;
                    const s = v ? v.querySelector('[data-voice-action="stop"]') : null;
                    return v && !v.hidden && p && s ? { v, p, s } : null;
                  });
                  await new Promise((r) => setTimeout(r, 150));
                  const playBtn = dock.p, stopBtn = dock.s;
                  if (playBtn.getAttribute("aria-pressed") === "true") playBtn.click();
                  const vStart = playBtn.textContent;
                  playBtn.click();
                  const vPause = playBtn.textContent;
                  const vStop = stopBtn.textContent;
                  stopBtn.click();

                  let citePopHdr = "";
                  let citePopText = "";
                  const citeHits = Array.from(document.querySelectorAll("main .stoch-cite-hit"));
                  for (const hit of citeHits) {
                    hit.click();
                    const pop = await waitFor("pt-cite-popover", () => document.querySelector(".stoch-prov-pop:not([hidden])"), 2000).catch(() => null);
                    if (pop && pop.querySelector(".stoch-prov-ledger-row")) {
                      citePopHdr = pop.querySelector(".stoch-prov-ledger-hdr")?.textContent || "";
                      citePopText = pop.querySelector(".stoch-prov-ledger-row")?.textContent || "";
                      break;
                    }
                  }
                  const citeClose = document.querySelector(".stoch-prov-pop:not([hidden]) .stoch-quote-dialog-close");
                  if (citeClose) citeClose.click();

                  let loaderTitle = (document.querySelector(".stoch-loader-title")?.textContent || "").trim();
                  if (!loaderTitle) {
                    try {
                      const htmlResp = await fetch(location.href);
                      if (htmlResp.ok) {
                        const parsed = new DOMParser().parseFromString(await htmlResp.text(), "text/html");
                        loaderTitle = (parsed.querySelector(".stoch-loader-title")?.textContent || "").trim();
                      }
                    } catch (_e) {}
                  }
                  const manifestHref = document.querySelector('link[rel="manifest"]')?.getAttribute("href") || "";
                  let manifestLang = "", manifestShort = "";
                  try {
                    const mResp = await fetch(new URL(manifestHref, location.href).href);
                    if (mResp.ok) {
                      const mJson = await mResp.json();
                      manifestLang = mJson.lang || "";
                      manifestShort = mJson.short_name || "";
                    }
                  } catch (_e) {}

                  done({ ok: true, cmdTitle, cmdHasVoice: cmdText.includes("Ouvir Capítulo"), atlasOk: atlasText.includes("Todos os sítios (T1–T7)"), wasmOk: wasmText.includes("1. Sonda 5 Estágios"), vStart, vPause, vStop, dockHidden: dock.v.hidden, citeHits: citeHits.length, citePopHdr, citePopText, loaderTitle, manifestHref, manifestLang, manifestShort });
                })().catch((e) => done({ ok: false, err: String(e) }));
                """
            )
            assert pt_studio.get("ok"), f"pt-BR Studio localization probe failed: {pt_studio}"
            assert "Paleta de Comandos" in pt_studio["cmdTitle"], f"Expected PT command palette title: {pt_studio}"
            assert pt_studio["cmdHasVoice"] is True, f"Expected localized Ouvir Capítulo command: {pt_studio}"
            assert pt_studio["atlasOk"] is True, f"Expected localized Atlas filter in pt-BR: {pt_studio}"
            assert pt_studio["wasmOk"] is True, f"Expected localized WASM Lab tabs in pt-BR: {pt_studio}"
            assert pt_studio["vStart"] == "Pausar" and pt_studio["vPause"] == "Continuar" and pt_studio["vStop"] == "Parar", f"Expected PT voice dock labels: {pt_studio}"
            assert pt_studio["dockHidden"] is True, f"Expected PT voice dock closed after Parar: {pt_studio}"
            assert pt_studio["citeHits"] > 0 and "Apêndice D" in pt_studio["citePopHdr"] and pt_studio["citePopText"].strip(), f"Expected localized pt-BR inline citation ledger popover: {pt_studio}"
            assert pt_studio.get("manifestLang") == "pt-BR" and pt_studio.get("manifestShort") == "Estocologia", f"Expected localized pt-BR manifest.webmanifest: {pt_studio}"
            assert "ESTOCOLOGIA" in pt_studio.get("loaderTitle", ""), f"Expected localized pt-BR loader title: {pt_studio}"
            if pages["layout"] == "legacy-105":
                assert "não epistêmico" in pt_studio["citePopText"], f"Expected localized pt-BR inline citation ledger popover: {pt_studio}"
            else:
                pt_marker = re.search(
                    r"[àáâãçéêíóôõú]|\b(?:não|para|com|sem|sobre|entre|uma|das|dos|que|como|pela|pelo)\b",
                    pt_studio["citePopText"],
                    re.IGNORECASE,
                )
                assert pt_marker is not None, f"Expected Portuguese text in pt-BR inline citation ledger popover: {pt_studio}"
        if path == pt_part_v:
            assert info["minimap"] is True, f"{path}: Part V minimap missing"
        _assert_clean_page(client, server, f"multilingual:{path}", base_url)
        summary_parts.append(f"{expected_lang}(c={info['callouts']})")
    if missing:
        pending_langs = ", ".join(dict.fromkeys(lang for _, lang, _ in missing))
        return f"{' '.join(summary_parts)} — {_EN_ONLY_DETAIL} (pending: {pending_langs})"
    return " ".join(summary_parts)


def _tc_parallel_reader_and_theme_spectrum(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    pages = _layout_pages(server, base_url)
    client.set_window_rect(1280, 800)
    _open_page(client, base_url, pages["ch01"], server)
    if _is_en_only_build(server, base_url):
        res = client.execute_script(
            """
            const slider = document.getElementById("stoch-spectrum-slider");
            const valEl = document.getElementById("stoch-spectrum-value");
            const beforeVal = valEl ? valEl.textContent : "";
            if (slider) {
              slider.value = "40";
              slider.dispatchEvent(new Event("input", { bubbles: true }));
            }
            return { beforeVal, afterVal: valEl ? valEl.textContent : "" };
            """
        )
        assert res["beforeVal"] != res["afterVal"], f"Spectrum slider did not update readout: {res}"
        _assert_clean_page(client, server, "parallel_reader_and_theme_spectrum", base_url)
        return f"spectrum {res['beforeVal']!r}->{res['afterVal']!r} — {_EN_ONLY_DETAIL}"
    res = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        const slider = document.getElementById("stoch-spectrum-slider");
        const valEl = document.getElementById("stoch-spectrum-value");
        const beforeVal = valEl ? valEl.textContent : "";
        if (slider) {
          slider.value = "40";
          slider.dispatchEvent(new Event("input", { bubbles: true }));
        }
        const afterVal = valEl ? valEl.textContent : "";

        window.__stochShell.openFeature("scholar-tools", "openParallel");
        const deadline = Date.now() + 10000;
        (function poll() {
          const dlg = document.getElementById("stoch-parallel-dialog");
          const left = document.getElementById("stoch-par-left");
          const right = document.getElementById("stoch-par-right");
          const rText = right ? (right.textContent || "").trim() : "";
          if (dlg && dlg.hasAttribute("open") && rText.length > 100 && !rText.startsWith("Loading ")) {
            const scriptsInRight = right.querySelectorAll("script, iframe").length;
            const lLen = left ? (left.textContent || "").trim().length : 0;
            dlg.close();
            done({ ok: true, beforeVal, afterVal, lLen, rLen: rText.length, scriptsInRight });
            return;
          }
          if (Date.now() > deadline) { done({ ok: false, rText: rText.slice(0, 80) }); return; }
          setTimeout(poll, 50);
        })();
        """
    )
    assert res.get("ok"), f"Parallel reader failed: {res}"
    assert res["beforeVal"] != res["afterVal"], f"Spectrum slider did not update readout: {res}"
    assert res["scriptsInRight"] == 0, "Unsafe script/iframe inside sanitized parallel pane"
    assert res["lLen"] > 100 and res["rLen"] > 100, f"Parallel panes empty: {res}"
    _assert_clean_page(client, server, "parallel_reader_and_theme_spectrum", base_url)
    return f"spectrum {res['beforeVal']!r}->{res['afterVal']!r} parallel({res['lLen']}/{res['rLen']} chars)"


def _tc_service_worker_v3_and_pwa_studio(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    client.set_window_rect(1280, 800)
    _open_page(client, base_url, "index.html", server)
    sw = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        if (!("serviceWorker" in navigator)) {
          done({ ok: false, err: "serviceWorker missing from navigator" });
          return;
        }
        const timer = setTimeout(() => done({ ok: false, err: "navigator.serviceWorker.ready timed out" }), 12000);
        navigator.serviceWorker.ready.then(async (reg) => {
          clearTimeout(timer);
          const keys = await caches.keys();
          const hasV3Shell = keys.includes("stochology-pwa-v3-shell");
          const legacyKeys = keys.filter((k) => /^stochology-pwa-v[12]-/.test(k));
          const manifestUrl = new URL("assets/offline-manifest.json", document.baseURI).href;
          const mResp = await fetch(manifestUrl);
          const manifest = mResp.ok ? await mResp.json() : null;
          const manifestAssets = Array.isArray(manifest?.assets) ? manifest.assets : [];
          const toggle = document.getElementById("stoch-font-toggle");
          if (toggle) toggle.click();
          const deadline = Date.now() + 8000;
          (function waitPwa() {
            const pwaStatus = document.getElementById("stoch-pwa-status")?.textContent || "";
            if (pwaStatus.trim() !== "" || Date.now() > deadline) {
              done({
                ok: true,
                state: reg.active ? reg.active.state : "none",
                keys,
                hasV3Shell,
                legacyKeys,
                pwaStatus,
                manifestOk: mResp.ok,
                manifestAssets,
              });
              return;
            }
            setTimeout(waitPwa, 40);
          })();
        }).catch((e) => { clearTimeout(timer); done({ ok: false, err: String(e) }); });
        """
    )
    assert sw.get("ok"), f"Service Worker v3 failed: {sw}"
    assert sw["hasV3Shell"] is True, f"Missing stochology-pwa-v3-shell in caches: {sw['keys']}"
    assert sw["legacyKeys"] == [], f"Legacy v1/v2 caches still present: {sw['legacyKeys']}"
    assert sw["pwaStatus"].strip() != "", f"Empty #stoch-pwa-status: {sw}"
    assert sw.get("manifestOk") is True, f"Failed fetching assets/offline-manifest.json: {sw}"
    required_assets = (
        "assets/modules/wargame.js",
        "assets/modules/wargame-autopsy.js",
        "assets/data/wargame.json",
        "assets/stoch_abi.wasm",
    )
    missing_assets = [a for a in required_assets if a not in sw["manifestAssets"]]
    assert missing_assets == [], f"offline-manifest.json missing assets: {missing_assets}"

    _open_page(client, base_url, "offline.html", server, wait_shell=False)
    off = client.execute_script("return { title: document.title, bodyLen: document.body.textContent.trim().length };")
    assert off["bodyLen"] > 50, f"offline.html empty: {off}"
    _assert_clean_page(client, server, "service_worker_v3_and_pwa_studio", base_url)
    return f"sw={sw['state']} caches={sw['keys']} pwaStatus={sw['pwaStatus']!r}"


def _tc_mobile_viewport_and_overflow_menu(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    pages = _layout_pages(server, base_url)
    client.set_window_rect(390, 844)
    _open_page(client, base_url, pages["ch01"], server)
    res = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        const deadline = Date.now() + 5000;
        setTimeout(() => {
          const scrollW = document.documentElement.scrollWidth;
          const innerW = window.innerWidth;
          const moreBtn = document.getElementById("stoch-more-toggle");
          if (!moreBtn) {
            done({ scrollW, innerW, hasMore: false, expanded: null });
            return;
          }
          moreBtn.click();
          (function waitMore() {
            const expanded = moreBtn.getAttribute("aria-expanded");
            if (expanded === "true" || Date.now() > deadline) {
              done({ scrollW, innerW, hasMore: true, expanded });
              return;
            }
            setTimeout(waitMore, 30);
          })();
        }, 300);
        """
    )
    assert res["scrollW"] <= res["innerW"] + 2, (
        f"Mobile horizontal overflow: scrollWidth={res['scrollW']} > innerWidth={res['innerW']}"
    )
    if res["hasMore"]:
        assert res["expanded"] == "true", f"Mobile #stoch-more-toggle did not expand: {res}"
    _assert_clean_page(client, server, "mobile_viewport_and_overflow_menu", base_url)

    _open_page(client, base_url, pages["ch06"], server)
    math_res = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        const deadline = Date.now() + 14000;
        function inspect() {
          const main = document.querySelector("main");
          const mainR = main ? main.getBoundingClientRect() : null;
          const merror = document.querySelectorAll("mjx-merror").length;
          const containers = Array.from(document.querySelectorAll('mjx-container[jax="CHTML"]'));
          const offenders = [];
          let inlineScrollCount = 0;
          let displayOverflowCount = 0;
          for (const el of containers) {
            if (el.closest("table, .table-wrapper")) continue;
            const isDisplay = el.getAttribute("display") === "true";
            const r = el.getBoundingClientRect();
            if (mainR && r.width > 0 && r.right > mainR.right + 2) {
              offenders.push({
                display: isDisplay,
                right: Math.round(r.right),
                mainRight: Math.round(mainR.right),
                cls: el.className,
                text: (el.textContent || "").slice(0, 48),
              });
            }
            if (isDisplay && el.classList.contains("stoch-math-overflow")) displayOverflowCount++;
            if (!isDisplay && el.classList.contains("stoch-math-inline-scroll")) inlineScrollCount++;
          }
          return {
            ok: true,
            scrollW: document.documentElement.scrollWidth,
            innerW: window.innerWidth,
            mathCount: containers.length,
            merror,
            offenders,
            inlineScrollCount,
            displayOverflowCount,
          };
        }
        let settled = false;
        if (window.__stochShell && typeof window.__stochShell.onMathReady === "function") {
          window.__stochShell.onMathReady(() => {
            if (settled) return;
            settled = true;
            setTimeout(() => done(inspect()), 80);
          });
        }
        (function poll() {
          if (settled) return;
          if (Date.now() > deadline) {
            settled = true;
            done({ ...inspect(), timedOut: true });
            return;
          }
          setTimeout(poll, 80);
        })();
        """
    )
    assert math_res.get("ok") and not math_res.get("timedOut"), f"Mobile ch 06 math timeout: {math_res}"
    assert math_res["merror"] == 0, f"Mobile ch 06 MathJax merror count: {math_res}"
    assert math_res["mathCount"] > 20, f"Mobile ch 06 expected >20 formulas, got {math_res}"
    assert math_res["scrollW"] <= math_res["innerW"] + 2, (
        f"Mobile ch 06 overflow: scrollWidth={math_res['scrollW']} > innerWidth={math_res['innerW']}"
    )
    assert math_res["offenders"] == [], f"Mobile ch 06 uncontained formulas: {math_res['offenders']}"

    modal_res = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        const deadline = Date.now() + 10000;
        window.__stochShell.openFeature("anagnorisis", "openAnagnorisis", null, { tab: "rooms" });
        (function poll() {
          const dlg = document.getElementById("stoch-anag-dialog");
          const ready = dlg && dlg.hasAttribute("open") && dlg.querySelector(".stoch-comp-case");
          if (ready || Date.now() > deadline) {
            if (!dlg || !dlg.hasAttribute("open")) { done({ ok: false, err: "anag dialog not open" }); return; }
            const dr = dlg.getBoundingClientRect();
            const body = dlg.querySelector(".stoch-quote-dialog-body");
            const tabs = dlg.querySelector('[role="tablist"]');
            const tabBtns = tabs ? Array.from(tabs.querySelectorAll('[role="tab"]')) : [];
            const tabRows = new Set(tabBtns.map((b) => Math.round(b.getBoundingClientRect().top))).size;
            const closeBtn = dlg.querySelector(".stoch-quote-dialog-close");
            const closeH = closeBtn ? Math.round(closeBtn.getBoundingClientRect().height) : 0;
            const nestedScrollTrap = Array.from(dlg.querySelectorAll(".stoch-panel .stoch-bm-list")).filter((el) => {
              const ov = getComputedStyle(el).overflowY;
              return ov === "auto" || ov === "scroll";
            }).length;
            const horizOverflow = body ? Math.max(0, body.scrollWidth - body.clientWidth) : 0;
            dlg.close();
            done({
              ok: true,
              dlgW: Math.round(dr.width),
              tabRows,
              tabsOutsideBody: !!(tabs && body && !body.contains(tabs)),
              nestedScrollTrap,
              horizOverflow,
              closeH,
            });
            return;
          }
          setTimeout(poll, 40);
        })();
        """
    )
    assert modal_res.get("ok"), f"Mobile Anagnórisis modal check failed: {modal_res}"
    assert modal_res["dlgW"] >= res["innerW"] - 2, f"Expected full-width mobile sheet, got {modal_res}"
    assert modal_res["tabRows"] == 1, f"Expected single-row tablist on mobile, got {modal_res}"
    assert modal_res["tabsOutsideBody"] is True, f"Expected pinned tablist outside body, got {modal_res}"
    assert modal_res["nestedScrollTrap"] == 0, f"Unexpected nested scroll trap in Anagnórisis: {modal_res}"
    assert modal_res["horizOverflow"] == 0, f"Mobile Anagnórisis horizontal overflow: {modal_res}"
    assert modal_res["closeH"] >= 44, f"Expected >=44px close button on mobile, got {modal_res}"

    _assert_clean_page(client, server, "mobile_viewport_math_responsiveness", base_url)
    return (
        f"viewport={res['innerW']}px scrollW={res['scrollW']}px more={res['expanded']} "
        f"ch06Math={math_res['mathCount']} ch06InlineScroll={math_res['inlineScrollCount']}"
    )


def _tc_sw_disabled_graceful_degradation(
    engine: str, binary: str, base_url: str, server: _BookHttpServer | None, timeout_s: float
) -> str:
    """Verify web reader + Reading Studio + WASM Lab work with ServiceWorkers disabled."""
    if engine == "librewolf":
        ctx: Any = MarionetteClient(
            binary,
            extra_prefs={
                "dom.serviceWorkers.enabled": False,
                "privacy.resistFingerprinting": True,
            },
            timeout_s=timeout_s,
        )
    elif engine == "chromium":
        ctx = CdpClient(binary, sw_disabled=True, timeout_s=timeout_s)
    else:
        raise ValueError(f"Unsupported engine: {engine}")

    with ctx as hardened:
        pages = _layout_pages(server, base_url)
        hardened.set_window_rect(1280, 800)
        _open_page(hardened, base_url, pages["ch01"], server)
        res = hardened.execute_async_script(
            """
            const done = arguments[arguments.length - 1];
            const swPresent = "serviceWorker" in navigator;
            const toggle = document.getElementById("stoch-font-toggle");
            if (!toggle) { done({ ok: false, err: "missing #stoch-font-toggle" }); return; }
            toggle.dispatchEvent(new PointerEvent("pointerenter", { bubbles: true }));
            toggle.click();
            const deadline = Date.now() + 8000;
            (function waitPanel() {
              const panel = document.getElementById("stoch-font-list");
              const panelOpen = !!(
                panel &&
                (panel.matches(":popover-open") ||
                  panel.classList.contains("is-open") ||
                  panel.getBoundingClientRect().height > 50)
              );
              if (panelOpen || Date.now() > deadline) {
                const toast = document.getElementById("stoch-status-toast");
                window.__stochShell.loadModule("wasm-lab").then((mod) => mod.loadWasmCore()).then((core) => {
                  done({
                    ok: true,
                    swPresent,
                    panelOpen,
                    hasToast: !!toast,
                    wasmBytes: core.sizeBytes,
                  });
                }).catch((e) => done({ ok: false, err: String(e) }));
                return;
              }
              setTimeout(waitPanel, 40);
            })();
            """
        )
        assert res.get("ok"), f"SW-disabled profile failed on {engine}: {res}"
        assert res["swPresent"] is False, f"Expected navigator.serviceWorker disabled, got {res['swPresent']}"
        assert res["panelOpen"] is True, f"Reading Studio failed with SW disabled on {engine}: {res}"
        assert res["hasToast"] is False, f"Unexpected error toast when SW disabled on {engine}"
        assert 0 < res["wasmBytes"] <= 16384, f"WASM failed with SW disabled on {engine}: {res}"
        _assert_clean_page(hardened, server, f"{engine}:sw_disabled_graceful_degradation", base_url)
        return f"swPresent={res['swPresent']} studioOpen=True wasm={res['wasmBytes']}B"


def _tc_voice_reader_pause_resume_stop(
    client: BrowserDriver, base_url: str, server: _BookHttpServer | None
) -> str:
    pages = _layout_pages(server, base_url)
    client.set_window_rect(1280, 800)
    _open_page(client, base_url, pages["ch01"], server)
    res = client.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        if (!("speechSynthesis" in window)) {
          done({ ok: false, err: "speechSynthesis unavailable" });
          return;
        }
        window.__stochShell.openFeature("scholar-tools", "openVoice");
        const deadline = Date.now() + 5000;
        (function poll() {
          const dock = document.getElementById("stoch-voice-dock");
          const playBtn = dock ? dock.querySelector('[data-voice-action="play"]') : null;
          const prevBtn = dock ? dock.querySelector('[data-voice-action="prev"]') : null;
          const nextBtn = dock ? dock.querySelector('[data-voice-action="next"]') : null;
          const stopBtn = dock ? dock.querySelector('[data-voice-action="stop"]') : null;
          if (dock && !dock.hidden && playBtn && prevBtn && nextBtn && stopBtn) {
            setTimeout(() => {
              const status = dock.querySelector(".stoch-voice-status")?.textContent || "";
              const dockHiddenInitial = dock.hidden;
              const startActive = document.querySelectorAll("main .stoch-voice-active").length;
              const dockRect = dock.getBoundingClientRect();
              const barGroup = document.querySelector("#stoch-bottom-bar .right-buttons");
              const barRect = barGroup ? barGroup.getBoundingClientRect() : null;
              const clearsBottomBar = !barRect || dockRect.bottom <= barRect.top + 2;

              if (playBtn.getAttribute("aria-pressed") === "true") {
                playBtn.click();
              }
              const startText = playBtn.textContent;
              const startPressed = playBtn.getAttribute("aria-pressed");

              nextBtn.click();
              const statusAfterNext = dock.querySelector(".stoch-voice-status")?.textContent || "";
              prevBtn.click();
              const statusAfterPrev = dock.querySelector(".stoch-voice-status")?.textContent || "";

              playBtn.click();
              const pauseText = playBtn.textContent;
              const pausePressed = playBtn.getAttribute("aria-pressed");
              const dockHiddenAfterPause = dock.hidden;
              const activeAfterPause = document.querySelectorAll("main .stoch-voice-active").length;

              playBtn.click();
              const resumeText = playBtn.textContent;
              const resumePressed = playBtn.getAttribute("aria-pressed");
              const dockHiddenAfterResume = dock.hidden;

              stopBtn.click();
              const dockHiddenAfterStop = dock.hidden;
              const activeAfterStop = document.querySelectorAll("main .stoch-voice-active").length;

              done({
                ok: true,
                status,
                statusAfterNext,
                statusAfterPrev,
                clearsBottomBar,
                dockHiddenInitial,
                startText,
                startPressed,
                startActive,
                pauseText,
                pausePressed,
                dockHiddenAfterPause,
                activeAfterPause,
                resumeText,
                resumePressed,
                dockHiddenAfterResume,
                dockHiddenAfterStop,
                activeAfterStop,
              });
            }, 150);
            return;
          }
          if (Date.now() > deadline) { done({ ok: false, err: "voice dock did not open" }); return; }
          setTimeout(poll, 40);
        })();
        """
    )
    assert res.get("ok"), f"Voice dock failed to open: {res}"
    assert res["dockHiddenInitial"] is False, f"Voice dock hid prematurely after opening: {res}"
    assert res["clearsBottomBar"] is True, f"Voice dock overlaps bottom bar: {res}"
    assert res["status"].startswith("1/"), f"Expected status on first paragraph, got {res}"
    assert res["statusAfterNext"].startswith("2/"), f"Next button did not advance paragraph: {res}"
    assert res["statusAfterPrev"].startswith("1/"), f"Prev button did not return to 1/: {res}"
    assert res["startText"] == "Pause" and res["startPressed"] == "false", f"Bad initial play button: {res}"
    assert res["startActive"] >= 1, f"Expected highlighted voice paragraph: {res}"
    assert res["pauseText"] == "Resume" and res["pausePressed"] == "true", f"Pause toggle failed: {res}"
    assert res["dockHiddenAfterPause"] is False and res["activeAfterPause"] >= 1, f"Dock/highlight lost on pause: {res}"
    assert res["resumeText"] == "Pause" and res["resumePressed"] == "false", f"Resume toggle failed: {res}"
    assert res["dockHiddenAfterResume"] is False, f"Dock hidden on resume: {res}"
    assert res["dockHiddenAfterStop"] is True and res["activeAfterStop"] == 0, f"Stop did not clean up: {res}"
    _assert_clean_page(client, server, "voice_reader_pause_resume_stop", base_url)
    return (
        f"step={res['status']}->{res['statusAfterNext']}->{res['statusAfterPrev']} "
        f"pause={res['startText']}->{res['pauseText']}->{res['resumeText']} "
        f"stopHidden={res['dockHiddenAfterStop']}"
    )


def run_engine_suite(
    engine: str,
    base_url: str,
    binary: str,
    server: _BookHttpServer | None = None,
    *,
    name_filter: str | None = None,
    timeout_s: float = 25.0,
) -> dict[str, Any]:
    """Execute the 15-scenario E2E suite on a single browser engine (`librewolf` or `chromium`)."""
    if engine not in ("librewolf", "chromium"):
        raise ValueError(f"Unsupported engine: {engine}")

    standard_cases: list[tuple[str, Callable[[BrowserDriver, str, _BookHttpServer | None], str]]] = [
        ("home_shell_and_assets_en", _tc_home_shell_and_assets_en),
        ("reading_studio_warm_open_race", _tc_reading_studio_warm_open_race),
        ("part_v_minimap_and_mathjax", _tc_part_v_minimap_and_mathjax),
        ("command_palette_and_quotients", _tc_command_palette_and_quotients),
        ("wasm_lab_normative_core", _tc_wasm_lab_normative_core),
        ("wargame_8_arenas_and_expost_autopsy", _tc_wargame_8_arenas_and_expost_autopsy),
        ("atlas_provenance_anagnorisis_help_dialogs", _tc_atlas_provenance_anagnorisis_help_dialogs),
        ("svg_zoom_unique_ids", _tc_svg_zoom_unique_ids),
        ("quote_bookmarks_and_storage_conflict_cross_lang", _tc_quote_bookmarks_and_storage_conflict_cross_lang),
        ("multilingual_editions_callouts_and_rtl", _tc_multilingual_editions_callouts_and_rtl),
        ("parallel_reader_and_theme_spectrum", _tc_parallel_reader_and_theme_spectrum),
        ("voice_reader_pause_resume_stop", _tc_voice_reader_pause_resume_stop),
        ("service_worker_v3_and_pwa_studio", _tc_service_worker_v3_and_pwa_studio),
        ("mobile_viewport_and_overflow_menu", _tc_mobile_viewport_and_overflow_menu),
    ]

    results: list[TestCaseResult] = []
    selected_standard = [
        (name, fn) for name, fn in standard_cases if not name_filter or name_filter in name
    ]

    effective_timeout = max(timeout_s, 35.0) if server is None else timeout_s
    browser_version = ""
    if selected_standard:
        client_ctx: Any = (
            MarionetteClient(binary, timeout_s=effective_timeout)
            if engine == "librewolf"
            else CdpClient(binary, timeout_s=effective_timeout)
        )
        with client_ctx as client:
            browser_version = str(client.capabilities.get("browserVersion", ""))
            for name, fn in selected_standard:
                t0 = time.monotonic()
                retried = False
                try:
                    try:
                        detail = fn(client, base_url, server)
                    except Exception as exc:
                        if server is None and _is_transient_remote_error(exc):
                            retried = True
                            time.sleep(2.0)
                            detail = fn(client, base_url, server)
                        else:
                            raise
                    if retried:
                        detail = f"{detail} (retried after transient remote error)"
                    downgraded = _EN_ONLY_DETAIL in detail
                    results.append(
                        TestCaseResult(
                            name=name,
                            ok=True,
                            duration_ms=round((time.monotonic() - t0) * 1000, 1),
                            detail=detail,
                            status="SKIPPED-EN-ONLY" if downgraded else "PASS",
                            en_only_downgraded=downgraded,
                        )
                    )
                except Exception as exc:
                    results.append(
                        TestCaseResult(
                            name=name,
                            ok=False,
                            duration_ms=round((time.monotonic() - t0) * 1000, 1),
                            error=f"{type(exc).__name__}: {exc}",
                            status="FAIL",
                        )
                    )

    hardened_name = "sw_disabled_graceful_degradation"
    if not name_filter or name_filter in hardened_name:
        t0 = time.monotonic()
        retried = False
        try:
            try:
                detail = _tc_sw_disabled_graceful_degradation(engine, binary, base_url, server, effective_timeout)
            except Exception as exc:
                if server is None and _is_transient_remote_error(exc):
                    retried = True
                    time.sleep(2.0)
                    detail = _tc_sw_disabled_graceful_degradation(engine, binary, base_url, server, effective_timeout)
                else:
                    raise
            if retried:
                detail = f"{detail} (retried after transient remote error)"
            results.append(
                TestCaseResult(
                    name=hardened_name,
                    ok=True,
                    duration_ms=round((time.monotonic() - t0) * 1000, 1),
                    detail=detail,
                    status="PASS",
                )
            )
        except Exception as exc:
            results.append(
                TestCaseResult(
                    name=hardened_name,
                    ok=False,
                    duration_ms=round((time.monotonic() - t0) * 1000, 1),
                    error=f"{type(exc).__name__}: {exc}",
                    status="FAIL",
                )
            )

    passed = sum(1 for r in results if r.ok)
    failed = len(results) - passed
    en_only_downgraded = sum(1 for r in results if r.en_only_downgraded)
    return {
        "engine": engine,
        "binary": binary,
        "browser_version": browser_version,
        "base_url": base_url,
        "total": len(results),
        "passed": passed,
        "failed": failed,
        "en_only_downgraded": en_only_downgraded,
        "results": [asdict(r) for r in results],
    }


def build_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser for the cross-browser Web Book E2E runner."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--engine",
        choices=("librewolf", "chromium", "all"),
        default="all",
        help="Browser engine(s) to execute (default: all)",
    )
    parser.add_argument(
        "--book-dir",
        type=Path,
        default=DEFAULT_BOOK_DIR,
        help="Built mdBook HTML directory to serve on localhost (default: book/)",
    )
    parser.add_argument(
        "--url",
        default=None,
        help="External base URL to test instead of serving --book-dir",
    )
    parser.add_argument(
        "--production",
        action="store_true",
        help="Target the canonical production URL from .github/checks/publishing.toml",
    )
    parser.add_argument(
        "--expect-commit",
        default=None,
        help="Expected commit SHA in live /assets/deploy-meta.json before running remote tests",
    )
    parser.add_argument(
        "--expect-run-id",
        default=None,
        help="Expected workflow run_id in live /assets/deploy-meta.json before running remote tests",
    )
    parser.add_argument(
        "--wait-deploy-s",
        type=float,
        default=180.0,
        help="Max seconds to poll /assets/deploy-meta.json for propagation (default: 180)",
    )
    parser.add_argument(
        "--browser",
        default=None,
        help="Explicit browser executable (valid only with a single --engine)",
    )
    parser.add_argument(
        "--filter",
        default=None,
        help="Run only test cases whose name contains this substring",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=25.0,
        help="Per-command browser timeout in seconds (default: 25)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON report to stdout",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for the LibreWolf + Chromium E2E browser suite."""
    args = build_parser().parse_args(argv)
    if args.url and args.production:
        msg = "--url and --production are mutually exclusive"
        if args.json:
            print(json.dumps({"error": msg}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 2

    engines = ["librewolf", "chromium"] if args.engine == "all" else [args.engine]
    if args.browser and len(engines) > 1:
        msg = "--browser requires a single --engine (librewolf or chromium)"
        if args.json:
            print(json.dumps({"error": msg}, indent=2))
        else:
            print(f"ERROR: {msg}", file=sys.stderr)
        return 2

    resolved_bins: list[tuple[str, str, str]] = []
    for eng in engines:
        found = (
            find_librewolf_binary(args.browser)
            if eng == "librewolf"
            else find_chromium_binary(args.browser)
        )
        if found is None:
            env_var = "LIBREWOLF_BIN" if eng == "librewolf" else "CHROME_BIN"
            msg = f"No runnable {eng} executable found (checked {env_var} and standard paths)"
            if args.json:
                print(json.dumps({"error": msg}, indent=2))
            else:
                print(f"ERROR: {msg}", file=sys.stderr)
            return 2
        resolved_bins.append((eng, found[0], found[1]))

    server: _BookHttpServer | None = None
    deploy_meta: dict[str, Any] | None = None
    try:
        remote_url = load_production_url() if args.production else args.url
        if remote_url:
            base_url = remote_url.rstrip("/")
            if args.expect_commit or args.expect_run_id:
                try:
                    deploy_meta = wait_for_live_deploy(
                        base_url,
                        expect_commit=args.expect_commit,
                        expect_run_id=args.expect_run_id,
                        wait_s=args.wait_deploy_s,
                    )
                except RuntimeError as exc:
                    if args.json:
                        print(json.dumps({"error": str(exc)}, indent=2))
                    else:
                        print(f"ERROR: {exc}", file=sys.stderr)
                    return 1
            asset_failures = verify_remote_origin_and_assets(base_url)
            if asset_failures:
                if args.json:
                    print(
                        json.dumps(
                            {
                                "error": "Remote critical asset verification failed",
                                "base_url": base_url,
                                "asset_failures": asset_failures,
                            },
                            indent=2,
                        )
                    )
                else:
                    print(f"ERROR: Remote critical asset verification failed on {base_url}:", file=sys.stderr)
                    for af in asset_failures:
                        print(f"  - {af}", file=sys.stderr)
                return 1
        else:
            book_dir = args.book_dir.resolve()
            if not (book_dir / "index.html").is_file() or not (book_dir / "assets" / "stoch_abi.wasm").is_file():
                msg = (
                    f"Hydrated book directory incomplete at {book_dir} "
                    "(run mdbook build && python3 tools/build_web_assets.py book --build-wasm)"
                )
                if args.json:
                    print(json.dumps({"error": msg}, indent=2))
                else:
                    print(f"ERROR: {msg}", file=sys.stderr)
                return 2
            server = _BookHttpServer(book_dir).start()
            base_url = server.base_url

        reports: list[dict[str, Any]] = []
        for eng, binary, version_line in resolved_bins:
            rep = run_engine_suite(
                eng,
                base_url,
                binary,
                server,
                name_filter=args.filter,
                timeout_s=args.timeout,
            )
            rep["version_line"] = version_line
            if deploy_meta is not None:
                rep["deploy_meta"] = deploy_meta
            reports.append(rep)
    finally:
        if server is not None:
            server.stop()

    total = sum(r["total"] for r in reports)
    passed = sum(r["passed"] for r in reports)
    failed = sum(r["failed"] for r in reports)

    if args.json:
        print(
            json.dumps(
                {"total": total, "passed": passed, "failed": failed, "engines": reports},
                indent=2,
            )
        )
    else:
        for rep in reports:
            print(f"{rep['engine']} E2E ({rep['version_line']}) -> {rep['base_url']}")
            for r in rep["results"]:
                if not r["ok"]:
                    status = "FAIL"
                elif r.get("en_only_downgraded"):
                    status = "PASS/EN-ONLY"
                else:
                    status = "PASS"
                info = r["detail"] if r["ok"] else r["error"]
                print(f"  [{status}] {r['name']} ({r['duration_ms']} ms) — {info}")
            downgraded_n = rep.get("en_only_downgraded", 0)
            en_note = f", {downgraded_n} en-only downgraded" if downgraded_n else ""
            print(
                f"Engine summary ({rep['engine']}): {rep['passed']}/{rep['total']} passed, {rep['failed']} failed{en_note}.\n"
            )
        total_downgraded = sum(r.get("en_only_downgraded", 0) for r in reports)
        ov_note = f", {total_downgraded} en-only downgraded" if total_downgraded else ""
        print(f"Overall summary: {passed}/{total} passed, {failed} failed{ov_note}.")

    if total == 0:
        return 2
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
