#!/usr/bin/env python3
"""Run `mdbook serve` with full Stochology web assets, PWA shell, WASM, and live reload."""
from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any, TextIO

ROOT = Path(__file__).resolve().parents[1]
BACKEND_ENV_KEY = "MDBOOK_OUTPUT__WEB_ASSETS__COMMAND"
DEFAULT_PORT = 3000


def resolve_port(
    args: argparse.Namespace,
    env: Mapping[str, str] | None = None,
) -> int:
    """Resolve and validate the HTTP port from CLI flags, positional arg, `$PORT`, or default."""
    flag_port = getattr(args, "port", None)
    pos_port = getattr(args, "port_pos", None)
    if isinstance(flag_port, bool):
        raise ValueError(f"Invalid --port value: {flag_port!r}")
    if isinstance(pos_port, bool):
        raise ValueError(f"Invalid positional port value: {pos_port!r}")
    if flag_port is not None and pos_port is not None and flag_port != pos_port:
        raise ValueError(f"Conflicting ports: positional {pos_port} vs --port {flag_port}")

    port = flag_port if flag_port is not None else pos_port
    if port is None:
        src_env = os.environ if env is None else env
        raw_env = src_env.get("PORT", "").strip()
        if raw_env:
            if not (raw_env.isascii() and raw_env.isdigit()):
                raise ValueError(f"Invalid PORT environment value: {raw_env!r}")
            port = int(raw_env)
        else:
            port = DEFAULT_PORT

    if not 1 <= port <= 65535:
        raise ValueError(f"Port must be between 1 and 65535, got {port}")
    return port


def _supported_langs(root: Path = ROOT) -> list[str]:
    pub_toml = root / ".github" / "checks" / "publishing.toml"
    if pub_toml.is_file():
        pub = tomllib.loads(pub_toml.read_text(encoding="utf-8"))
        langs = pub.get("languages", {}).get("all", [])
        if langs:
            return [str(lang) for lang in langs]
    editions_dir = root / "translations" / "editions"
    if editions_dir.is_dir():
        return sorted(p.name[:-7] for p in editions_dir.glob("*.tar.xz"))
    return []


def validate_langs(langs_spec: str, root: Path = ROOT) -> str:
    """Validate and normalize `--langs` (empty, `'all'`, or comma-separated edition codes)."""
    raw = langs_spec.strip()
    if not raw:
        return ""
    if raw.lower() == "all":
        return "all"

    supported = set(_supported_langs(root))
    tokens: list[str] = []
    seen: set[str] = set()
    for part in raw.split(","):
        tok = part.strip()
        if not tok:
            raise ValueError(f"Invalid empty language code in --langs: {langs_spec!r}")
        if supported and tok not in supported:
            raise ValueError(
                f"Unsupported language {tok!r} in --langs (expected 'all' or {', '.join(sorted(supported))})"
            )
        if tok not in seen:
            seen.add(tok)
            tokens.append(tok)
    return ",".join(tokens)


def build_serve_cmd(
    args: argparse.Namespace,
    env: Mapping[str, str] | None = None,
) -> list[str]:
    """Build the `mdbook serve` command line from parsed arguments."""
    port = resolve_port(args, env)
    cmd = [
        "mdbook",
        "serve",
        "-n",
        args.hostname,
        "-p",
        str(port),
        "-d",
        args.dest_dir,
        "--watcher",
        args.watcher,
    ]
    if args.open:
        cmd.append("--open")
    return cmd


def build_serve_env(
    args: argparse.Namespace,
    base_env: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Return environment variables enabling the mdBook web-asset hydration backend."""
    env = dict(os.environ if base_env is None else base_env)
    env[BACKEND_ENV_KEY] = shlex.join(
        [sys.executable, str(Path(__file__).resolve()), "--backend"]
    )
    env["STOCH_SERVE_BUILD_WASM"] = "1" if args.build_wasm else "0"
    env["STOCH_SERVE_NO_PDF"] = "1" if args.no_pdf else "0"
    env["STOCH_SERVE_NO_OPTIMIZE_PLATES"] = "1" if args.no_optimize_plates else "0"
    env["STOCH_SERVE_LANGS"] = args.langs or ""
    return env


def _remove_stale_pdf(html_dir: Path) -> None:
    """Remove any stale `stochology.pdf` symlink or regular file from `html_dir`."""
    dst = html_dir.resolve() / "stochology.pdf"
    if dst.is_symlink() or dst.is_file():
        dst.unlink()


def _link_or_copy_pdf(root: Path, html_dir: Path) -> bool:
    """Expose root `stochology.pdf` inside `html_dir` via symlink (or copy fallback)."""
    src = (root.resolve() / "stochology.pdf").resolve()
    dst = html_dir.resolve() / "stochology.pdf"
    if dst.is_dir() and not dst.is_symlink():
        raise IsADirectoryError(f"Refusing to overwrite directory: {dst}")
    if not src.is_file():
        _remove_stale_pdf(html_dir)
        return False
    if dst.exists() and not dst.is_symlink() and dst.resolve() == src:
        return True
    if dst.is_symlink() or dst.exists():
        dst.unlink()
    try:
        os.symlink(src, dst)
    except OSError:
        shutil.copy2(src, dst)
    return True


def _hydrate_translations(root: Path, html_dir: Path, langs_spec: str) -> None:
    """Render requested translated web editions into `html_dir/<lang>/` and copy PWA shell."""
    langs_clean = validate_langs(langs_spec, root=root)
    if not langs_clean:
        return

    child_env = os.environ.copy()
    child_env.pop(BACKEND_ENV_KEY, None)
    for key in list(child_env):
        if key.startswith("STOCH_SERVE_"):
            child_env.pop(key, None)

    cmd = [
        sys.executable,
        str(root / ".github" / "checks" / "build_translated_pdfs.py"),
        "--out-dir",
        str(html_dir),
        "--web-only",
    ]
    if langs_clean != "all":
        cmd.append(f"--langs={langs_clean}")
    subprocess.run(cmd, cwd=root, env=child_env, check=True)

    editions_dir = root / "translations" / "editions"
    theme_dir = root / "theme"
    pwa_dir = theme_dir / "pwa"
    for lang_dir in sorted(html_dir.iterdir()):
        if lang_dir.is_symlink() or not lang_dir.is_dir():
            continue
        if not (lang_dir / "index.html").is_file():
            continue
        if not (editions_dir / f"{lang_dir.name}.tar.xz").is_file():
            continue
        if (pwa_dir / "manifest.webmanifest").is_file() and not (lang_dir / "manifest.webmanifest").is_file():
            shutil.copy2(pwa_dir / "manifest.webmanifest", lang_dir / "manifest.webmanifest")
        if (pwa_dir / "spectrum.js").is_file():
            shutil.copy2(pwa_dir / "spectrum.js", lang_dir / "spectrum.js")
        if (theme_dir / "favicon.svg").is_file():
            shutil.copy2(theme_dir / "favicon.svg", lang_dir / "favicon.svg")
        if (pwa_dir / "icons").is_dir():
            shutil.copytree(pwa_dir / "icons", lang_dir / "icons", dirs_exist_ok=True)


def run_backend(stdin_stream: TextIO | None = None) -> int:
    """mdBook output-backend entry point: hydrate `<dest>/html/` after `[output.html]`."""
    tools_dir = str(Path(__file__).resolve().parent)
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import build_web_assets

    raw = (sys.stdin if stdin_stream is None else stdin_stream).read()
    ctx = json.loads(raw)
    dest = Path(ctx["destination"]).resolve()
    root = Path(ctx.get("root") or ROOT).resolve()
    html_dir = (dest.parent / "html").resolve()
    if not html_dir.is_dir():
        raise FileNotFoundError(f"Missing mdBook HTML output directory: {html_dir}")

    build_wasm = os.environ.get("STOCH_SERVE_BUILD_WASM") == "1"
    optimize_plates = os.environ.get("STOCH_SERVE_NO_OPTIMIZE_PLATES") != "1"
    stats = build_web_assets.hydrate_book(
        html_dir,
        build_wasm=build_wasm,
        optimize_plates=optimize_plates,
    )

    if os.environ.get("STOCH_SERVE_NO_PDF") == "1":
        _remove_stale_pdf(html_dir)
        pdf_ok = False
    else:
        pdf_ok = _link_or_copy_pdf(root, html_dir)

    langs_spec = os.environ.get("STOCH_SERVE_LANGS", "").strip()
    if langs_spec:
        _hydrate_translations(root, html_dir, langs_spec)

    print(
        f"serve_book: hydrated {html_dir} (wasm={stats['wasm_size']}B, "
        f"offline_assets={stats['offline_assets']}, pdf={pdf_ok})",
        file=sys.stderr,
    )
    return 0


def _normalize_exit_code(returncode: int) -> int:
    """Convert negative signal return codes into POSIX `128 + signum`."""
    return 128 + (-returncode) if returncode < 0 else returncode


def _terminate_process(
    proc: subprocess.Popen[Any],
    *,
    use_pgroup: bool,
    timeout_s: float = 5.0,
) -> None:
    """Send SIGTERM and escalate to SIGKILL on timeout across process or process group."""
    if proc.poll() is not None:
        return
    try:
        if use_pgroup and hasattr(os, "killpg"):
            os.killpg(proc.pid, signal.SIGTERM)
        else:
            proc.terminate()
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        try:
            if use_pgroup and hasattr(os, "killpg"):
                os.killpg(proc.pid, signal.SIGKILL)
            else:
                proc.kill()
        except ProcessLookupError:
            pass
        proc.wait()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "port_pos",
        nargs="?",
        type=int,
        metavar="PORT",
        default=None,
        help="Optional positional HTTP port (default: $PORT or 3000)",
    )
    parser.add_argument("--backend", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("-n", "--hostname", default="localhost", help="Hostname to listen on (default: localhost)")
    parser.add_argument("-p", "--port", type=int, default=None, help="HTTP port (default: $PORT or 3000)")
    parser.add_argument("-d", "--dest-dir", default="book", help="Output directory passed to mdbook serve (default: book)")
    parser.add_argument("-o", "--open", action="store_true", help="Open the served book in a browser")
    parser.add_argument(
        "--watcher",
        choices=("poll", "native"),
        default="poll",
        help="mdBook filesystem watcher mode (default: poll)",
    )
    parser.add_argument("--build-wasm", action="store_true", help="Rebuild stoch-abi WASM before copying")
    parser.add_argument(
        "--langs",
        default="",
        help="Comma-separated translated web editions to hydrate (or 'all')",
    )
    parser.add_argument("--no-pdf", action="store_true", help="Skip symlinking/copying root stochology.pdf")
    parser.add_argument(
        "--no-optimize-plates",
        action="store_true",
        help="Skip converting plates/*.jpg to WebP during hydration",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.backend:
        return run_backend()

    try:
        cmd = build_serve_cmd(args)
        args.langs = validate_langs(args.langs, root=ROOT)
    except ValueError as exc:
        parser.error(str(exc))

    if shutil.which("mdbook") is None:
        print("serve_book: 'mdbook' executable not found on PATH.", file=sys.stderr)
        return 2

    env = build_serve_env(args)
    use_pgroup = os.name == "posix"
    is_main = threading.current_thread() is threading.main_thread()
    received_signals: list[int] = []
    prev_sigint = None
    prev_sigterm = None

    def _on_signal(signum: int, _frame: object) -> None:
        received_signals.append(signum)
        raise KeyboardInterrupt

    if is_main:
        prev_sigint = signal.getsignal(signal.SIGINT)
        prev_sigterm = signal.getsignal(signal.SIGTERM)
        signal.signal(signal.SIGINT, _on_signal)
        signal.signal(signal.SIGTERM, _on_signal)

    proc: subprocess.Popen[Any] | None = None
    try:
        proc = subprocess.Popen(cmd, cwd=ROOT, env=env, start_new_session=use_pgroup)
        rc = proc.wait()
        return _normalize_exit_code(rc)
    except KeyboardInterrupt:
        if proc is not None:
            _terminate_process(proc, use_pgroup=use_pgroup, timeout_s=5.0)
        sig = received_signals[0] if received_signals else int(signal.SIGINT)
        return 128 + sig
    finally:
        if proc is not None:
            _terminate_process(proc, use_pgroup=use_pgroup, timeout_s=5.0)
        if is_main:
            signal.signal(signal.SIGINT, prev_sigint)
            signal.signal(signal.SIGTERM, prev_sigterm)


if __name__ == "__main__":
    raise SystemExit(main())
