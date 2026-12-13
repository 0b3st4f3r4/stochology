"""Chromium PDF printing, stdlib xref/dest parsing, ink-grain stamping, and lossless compaction."""

from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import zlib

_CHECKS_DIR = os.path.dirname(os.path.abspath(__file__))
INK_GRAIN_TILE_PATH = os.path.join(_CHECKS_DIR, "ink-grain-256.bin")
INK_GRAIN_DPI = 720

def find_chromium_binary() -> str:
    candidates: list[str] = []
    env_bin = os.environ.get("CHROME_BIN", "").strip()
    if env_bin:
        candidates.append(env_bin)
    candidates.extend(
        [
            "google-chrome",
            "google-chrome-stable",
            "chromium",
            "chromium-browser",
            "/snap/bin/chromium",
            "/usr/bin/google-chrome",
            "/usr/bin/chromium",
            "/usr/bin/chromium-browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        ]
    )
    for cand in candidates:
        resolved = shutil.which(cand) or (cand if os.path.isfile(cand) and os.access(cand, os.X_OK) else None)
        if resolved:
            return resolved
    raise RuntimeError(
        "No Chromium or Google Chrome executable found (checked CHROME_BIN and standard paths)"
    )


def _load_pdf_catalog_and_pages(
    data: bytes, source: str
) -> tuple[dict[int, int], int, bytes, dict[int, int]]:
    """Parse PDF xref/catalog and resolve logical leaf page order."""
    offsets, root_obj = _parse_pdf_xref(data)
    if root_obj is None or not offsets:
        raise ValueError(f"Could not locate PDF /Root catalog in {source}")
    catalog = _read_pdf_obj(data, offsets, root_obj)
    m_pages = re.search(rb"/Pages\s+(\d+)\s+\d+\s+R\b", catalog)
    if not m_pages:
        raise ValueError(f"Could not locate /Pages root in catalog of {source}")
    page_map = _collect_pdf_page_order(data, offsets, int(m_pages.group(1)))
    if not page_map:
        raise ValueError(f"No PDF leaf pages found in {source}")
    return offsets, root_obj, catalog, page_map


def validate_pdf(output_pdf: str, min_pages: int) -> tuple[int, float]:
    """Verify PDF signature, trailer marker, size, and page object count."""
    if not os.path.isfile(output_pdf):
        raise ValueError(f"PDF output missing: {output_pdf}")
    size_bytes = os.path.getsize(output_pdf)
    if size_bytes < 200_000:
        raise ValueError(f"PDF suspiciously small ({size_bytes} bytes)")

    with open(output_pdf, "rb") as handle:
        data = handle.read()
    if not data.startswith(b"%PDF-1."):
        raise ValueError("Invalid PDF header (expected %PDF-1.x)")
    if b"%%EOF" not in data[-1024:]:
        raise ValueError("Missing %%EOF trailer marker at end of PDF")

    # Use logical page tree count when available so incremental updates do not double-count /Page dicts.
    try:
        _, _, _, page_map = _load_pdf_catalog_and_pages(data, output_pdf)
        page_count = len(page_map)
    except (ValueError, KeyError, IndexError, UnicodeDecodeError, re.error):
        page_count = len(re.findall(rb"/Type\s*/Page(?![sA-Za-z])", data))
    if page_count < min_pages:
        raise ValueError(f"Expected at least {min_pages} PDF pages, found {page_count}")
    return page_count, size_bytes / 1024.0


def _build_fullpage_grain_mask_stream(
    width_pt: float, height_pt: float, dpi: int = INK_GRAIN_DPI
) -> tuple[int, int, bytes]:
    """Tile the pre-baked 256x256 seamless blue-noise mask into one 1-bit FlateDecode stream."""
    if not os.path.isfile(INK_GRAIN_TILE_PATH):
        raise FileNotFoundError(f"Missing blue-noise tile asset: {INK_GRAIN_TILE_PATH}")
    with open(INK_GRAIN_TILE_PATH, "rb") as handle:
        tile_raw = zlib.decompress(handle.read())
    if len(tile_raw) != 256 * 32:
        raise ValueError(f"Invalid ink-grain tile payload size: {len(tile_raw)} (expected 8192)")

    w_px = max(8, math.ceil((width_pt / 72.0) * dpi / 8.0) * 8)
    w_bytes = w_px // 8
    h_px = max(1, round((height_pt / 72.0) * dpi))
    h_reps, h_rem = divmod(w_bytes, 32)
    rows_tiled = [
        (tile_raw[r * 32 : (r + 1) * 32] * h_reps) + tile_raw[r * 32 : r * 32 + h_rem]
        for r in range(256)
    ]
    v_reps, v_rem = divmod(h_px, 256)
    block = b"".join(rows_tiled)
    full_raw = (block * v_reps) + b"".join(rows_tiled[:v_rem])
    return w_px, h_px, zlib.compress(full_raw, level=6)


def _inject_xobject_into_resources(
    res_dict: bytes,
    xobj_name: bytes,
    xobj_ref: bytes,
    data: bytes,
    offsets: dict[int, int],
    updated_objs: dict[int, bytes],
) -> bytes:
    """Register `/xobj_name xobj_ref` inside a PDF /Resources dictionary (inline or indirect /XObject)."""
    tok = b"/" + xobj_name + b" " + xobj_ref
    if b"/" + xobj_name + b" " in res_dict:
        return res_dict

    m_xo_inline = re.search(rb"/XObject\s*<<", res_dict)
    m_xo_ref = re.search(rb"/XObject\s+(\d+)\s+\d+\s+R\b", res_dict)

    if m_xo_ref and (not m_xo_inline or m_xo_ref.start() < m_xo_inline.start()):
        xo_obj = int(m_xo_ref.group(1))
        xo_body = updated_objs.get(xo_obj) or _read_pdf_obj(data, offsets, xo_obj)
        m_open = re.search(rb"<<", xo_body)
        if m_open and tok not in xo_body:
            pos = m_open.end()
            updated_objs[xo_obj] = xo_body[:pos] + b" " + tok + b" " + xo_body[pos:]
        return res_dict

    if m_xo_inline:
        pos = m_xo_inline.end()
        return res_dict[:pos] + b" " + tok + b" " + res_dict[pos:]

    end_pos = res_dict.rfind(b">>")
    if end_pos < 0:
        raise ValueError("Malformed /Resources dictionary (missing closing >>)")
    return res_dict[:end_pos] + b" /XObject << " + tok + b" >> " + res_dict[end_pos:]


def _resolve_page_mediabox(
    page_obj: int,
    data: bytes,
    offsets: dict[int, int],
    cache: dict[int, tuple[float, float, float, float]] | None = None,
) -> tuple[float, float, float, float]:
    """Read /MediaBox for a leaf /Page object, walking /Parent if inherited."""
    cur: int | None = page_obj
    seen: list[int] = []
    seen_set: set[int] = set()
    box: tuple[float, float, float, float] | None = None
    while cur is not None and cur not in seen_set:
        if cache is not None and cur in cache:
            box = cache[cur]
            break
        seen.append(cur)
        seen_set.add(cur)
        body = _read_pdf_obj(data, offsets, cur)
        m_mb = re.search(
            rb"/MediaBox\s*\[\s*([-+0-9.]+)\s+([-+0-9.]+)\s+([-+0-9.]+)\s+([-+0-9.]+)\s*\]",
            body,
        )
        if m_mb:
            box = (
                float(m_mb.group(1)),
                float(m_mb.group(2)),
                float(m_mb.group(3)),
                float(m_mb.group(4)),
            )
            break
        m_parent = re.search(rb"/Parent\s+(\d+)\s+\d+\s+R\b", body)
        cur = int(m_parent.group(1)) if m_parent else None
    if box is None:
        box = (0.0, 0.0, 454.08, 652.08)
    if cache is not None:
        for obj_id in seen:
            cache[obj_id] = box
    return box


def _inject_resources_on_page_or_parent(
    page_obj: int,
    page_body: bytes,
    xobj_name: bytes,
    xobj_ref: bytes,
    data: bytes,
    offsets: dict[int, int],
    new_objs: dict[int, bytes],
) -> bytes:
    """Register `/xobj_name xobj_ref` on the page's or nearest ancestor's /Resources dict."""
    cur: int | None = page_obj
    seen: set[int] = set()
    while cur is not None and cur not in seen:
        seen.add(cur)
        body = page_body if cur == page_obj else (new_objs.get(cur) or _read_pdf_obj(data, offsets, cur))
        m_res_in = re.search(rb"/Resources\s*<<", body)
        m_res_ref = re.search(rb"/Resources\s+(\d+)\s+\d+\s+R\b", body)
        if m_res_ref and (not m_res_in or m_res_ref.start() < m_res_in.start()):
            res_obj = int(m_res_ref.group(1))
            res_body = new_objs.get(res_obj) or _read_pdf_obj(data, offsets, res_obj)
            new_objs[res_obj] = _inject_xobject_into_resources(
                res_body, xobj_name, xobj_ref, data, offsets, new_objs
            )
            return page_body
        if m_res_in:
            res_start = m_res_in.end() - 2
            res_tok, res_end = _extract_balanced_token(body, res_start, b"<<", b">>")
            updated_body = (
                body[:res_start]
                + _inject_xobject_into_resources(res_tok, xobj_name, xobj_ref, data, offsets, new_objs)
                + body[res_end:]
            )
            if cur == page_obj:
                return updated_body
            new_objs[cur] = updated_body
            return page_body
        m_par = re.search(rb"/Parent\s+(\d+)\s+\d+\s+R\b", body)
        cur = int(m_par.group(1)) if m_par else None

    end_pos = page_body.rfind(b">>")
    return (
        page_body[:end_pos]
        + b" /Resources << /XObject << /"
        + xobj_name
        + b" "
        + xobj_ref
        + b" >> >> "
        + page_body[end_pos:]
    )


def _apply_ink_economy_grain(pdf_path: str, dpi: int = INK_GRAIN_DPI) -> tuple[int, int, int, float]:
    """Stamp every page with one shared 600 DPI 1-bit blue-noise white knockout mask."""
    with open(pdf_path, "rb") as handle:
        data = handle.read()

    tail = data[max(0, len(data) - 4096) :]
    m_sx = re.findall(rb"startxref\s+(\d+)\s+%%EOF", tail)
    if not m_sx:
        raise ValueError(f"Could not locate classic startxref in {pdf_path}")
    old_startxref = int(m_sx[-1])

    offsets, root_obj, _, page_map = _load_pdf_catalog_and_pages(data, pdf_path)

    info_ref = None
    id_entry = None
    m_tr = re.search(rb"trailer\s*<<", tail)
    if m_tr:
        tr_dict, _ = _extract_balanced_token(tail, m_tr.end() - 2, b"<<", b">>")
        m_info = re.search(rb"/Info\s+(\d+\s+\d+\s+R)", tr_dict)
        if m_info:
            info_ref = m_info.group(1)
        m_id = re.search(rb"/ID\s*\[", tr_dict)
        if m_id:
            id_tok, _ = _extract_balanced_token(tr_dict, m_id.end() - 1, b"[", b"]")
            id_entry = id_tok

    mediabox_cache: dict[int, tuple[float, float, float, float]] = {}
    first_page_obj = next(iter(page_map))
    fx0, fy0, fx1, fy1 = _resolve_page_mediabox(first_page_obj, data, offsets, cache=mediabox_cache)
    w_px, h_px, mask_comp = _build_fullpage_grain_mask_stream(fx1 - fx0, fy1 - fy0, dpi=dpi)

    next_obj = max(offsets) + 1
    mask_obj = next_obj
    next_obj += 1
    q_obj = next_obj
    next_obj += 1

    new_objs: dict[int, bytes] = {}
    new_objs[mask_obj] = (
        f"<< /Type /XObject /Subtype /Image /Width {w_px} /Height {h_px} "
        f"/BitsPerComponent 1 /ImageMask true /Decode [1 0] /Interpolate false "
        f"/Filter /FlateDecode /Length {len(mask_comp)} >>\nstream\n".encode("ascii")
        + mask_comp
        + b"\nendstream"
    )
    q_comp = zlib.compress(b"q\n", level=9)
    new_objs[q_obj] = (
        f"<< /Filter /FlateDecode /Length {len(q_comp)} >>\nstream\n".encode("ascii")
        + q_comp
        + b"\nendstream"
    )

    trapezoid_xobj_cache: dict[int, bool] = {}

    def _is_trapezoid_xobj(xobj_num: int) -> bool:
        cached = trapezoid_xobj_cache.get(xobj_num)
        if cached is not None:
            return cached
        obj_raw = _read_pdf_obj(data, offsets, xobj_num)
        header_part = obj_raw.split(b"stream", 1)[0]
        res = (
            b"/Subtype /Image" in header_part
            and b"/Width 2400" in header_part
            and b"/Height 2007" in header_part
        )
        trapezoid_xobj_cache[xobj_num] = res
        return res

    def _page_has_trapezoid_grain(page_body_bytes: bytes) -> bool:
        res_tok = b""
        m_rr = re.search(rb"/Resources\s+(\d+)\s+\d+\s+R\b", page_body_bytes)
        m_ri = re.search(rb"/Resources\s*<<", page_body_bytes)
        if m_rr and (not m_ri or m_rr.start() < m_ri.start()):
            res_tok = _read_pdf_obj(data, offsets, int(m_rr.group(1)))
        elif m_ri:
            res_tok, _ = _extract_balanced_token(page_body_bytes, m_ri.end() - 2, b"<<", b">>")
        if not res_tok:
            return False
        m_xr = re.search(rb"/XObject\s+(\d+)\s+\d+\s+R\b", res_tok)
        m_xi = re.search(rb"/XObject\s*<<", res_tok)
        x_tok = b""
        if m_xr and (not m_xi or m_xr.start() < m_xi.start()):
            x_tok = _read_pdf_obj(data, offsets, int(m_xr.group(1)))
        elif m_xi:
            x_tok, _ = _extract_balanced_token(res_tok, m_xi.end() - 2, b"<<", b">>")
        for m_obj in re.finditer(rb"/[A-Za-z0-9_.+-]+\s+(\d+)\s+\d+\s+R\b", x_tok):
            if _is_trapezoid_xobj(int(m_obj.group(1))):
                return True
        return False

    total_pages = len(page_map)
    overlay_cache: dict[tuple[float, float, float, float, float], int] = {}
    for p_obj, page_num in page_map.items():
        page_body = _read_pdf_obj(data, offsets, p_obj).strip()
        if not page_body:
            raise ValueError(f"Could not read /Page object {p_obj} from {pdf_path}")

        x0, y0, x1, y1 = _resolve_page_mediabox(p_obj, data, offsets, cache=mediabox_cache)
        if page_num == 1 or (total_pages > 1 and page_num == total_pages):
            plinth_ratio: float | None = (3019.0 - 1756.0) / 3019.0
        elif _page_has_trapezoid_grain(page_body):
            plinth_ratio = (3019.0 - 1660.0) / 3019.0
        else:
            plinth_ratio = None

        key = (
            round(x0, 4),
            round(y0, 4),
            round(x1, 4),
            round(y1, 4),
            round(plinth_ratio, 6) if plinth_ratio is not None else 0.0,
        )
        ov_obj = overlay_cache.get(key)
        if ov_obj is None:
            ov_obj = next_obj
            next_obj += 1
            overlay_cache[key] = ov_obj
            if plinth_ratio is not None:
                # Front cover, back cover, and Part dividers carry trapezoidal perspective grain in their dark chamber; clip uniform 720 DPI grain strictly to the lower white plinth.
                plinth_h = (key[3] - key[1]) * plinth_ratio
                ov_raw = (
                    f"Q\nq {key[0]:.4f} {key[1]:.4f} {key[2] - key[0]:.4f} {plinth_h:.4f} re W n "
                    f"1 1 1 rg {key[2] - key[0]:.4f} 0 0 {key[3] - key[1]:.4f} "
                    f"{key[0]:.4f} {key[1]:.4f} cm /StochInkGrain Do Q\n"
                ).encode("ascii")
            else:
                ov_raw = (
                    f"Q\nq 1 1 1 rg {key[2] - key[0]:.4f} 0 0 {key[3] - key[1]:.4f} "
                    f"{key[0]:.4f} {key[1]:.4f} cm /StochInkGrain Do Q\n"
                ).encode("ascii")
            ov_comp = zlib.compress(ov_raw, level=9)
            new_objs[ov_obj] = (
                f"<< /Filter /FlateDecode /Length {len(ov_comp)} >>\nstream\n".encode("ascii")
                + ov_comp
                + b"\nendstream"
            )

        m_c_arr = re.search(rb"/Contents\s*\[", page_body)
        m_c_ref = re.search(rb"/Contents\s+(\d+)\s+\d+\s+R\b", page_body)
        if m_c_arr and (not m_c_ref or m_c_arr.start() < m_c_ref.start()):
            arr_tok, arr_end = _extract_balanced_token(page_body, m_c_arr.end() - 1, b"[", b"]")
            inner = arr_tok[1:-1].strip()
            wrapped_c = f"[{q_obj} 0 R ".encode("ascii") + inner + f" {ov_obj} 0 R]".encode("ascii")
            page_body = page_body[: m_c_arr.end() - 1] + wrapped_c + page_body[arr_end:]
        elif m_c_ref:
            c_ref = m_c_ref.group(1)
            wrapped_c = f"/Contents [{q_obj} 0 R {c_ref.decode('ascii')} 0 R {ov_obj} 0 R]".encode("ascii")
            page_body = page_body[: m_c_ref.start()] + wrapped_c + page_body[m_c_ref.end() :]
        else:
            end_pos = page_body.rfind(b">>")
            if end_pos < 0:
                raise ValueError(f"Malformed /Page object {p_obj} (missing >>)")
            page_body = (
                page_body[:end_pos]
                + f" /Contents [{q_obj} 0 R {ov_obj} 0 R] ".encode("ascii")
                + page_body[end_pos:]
            )

        page_body = _inject_resources_on_page_or_parent(
            p_obj,
            page_body,
            b"StochInkGrain",
            f"{mask_obj} 0 R".encode("ascii"),
            data,
            offsets,
            new_objs,
        )

        new_objs[p_obj] = page_body

    chunks: list[bytes] = [data if data.endswith(b"\n") else data + b"\n"]
    cur_off = len(chunks[0])
    written_offsets: dict[int, int] = {}
    for obj_num in sorted(new_objs):
        written_offsets[obj_num] = cur_off
        entry = f"{obj_num} 0 obj\n".encode("ascii") + new_objs[obj_num].strip() + b"\nendobj\n"
        chunks.append(entry)
        cur_off += len(entry)

    xref_off = cur_off
    sorted_nums = sorted(written_offsets)
    xref_lines: list[bytes] = [b"xref\n"]

    def _flush_xref_run(run_ids: list[int]) -> None:
        xref_lines.append(f"{run_ids[0]} {len(run_ids)}\n".encode("ascii"))
        xref_lines.extend(f"{written_offsets[r_num]:010d} 00000 n \n".encode("ascii") for r_num in run_ids)

    run: list[int] = [sorted_nums[0]]
    for num in sorted_nums[1:]:
        if num == run[-1] + 1:
            run.append(num)
        else:
            _flush_xref_run(run)
            run = [num]
    _flush_xref_run(run)

    size_total = max(max(offsets), max(written_offsets)) + 1
    trailer_parts = [
        f"<< /Size {size_total} /Root {root_obj} 0 R /Prev {old_startxref}".encode("ascii")
    ]
    if info_ref:
        trailer_parts.append(b" /Info " + info_ref)
    if id_entry:
        trailer_parts.append(b" /ID " + id_entry)
    trailer_parts.append(f" >>\nstartxref\n{xref_off}\n%%EOF\n".encode("ascii"))

    tmp_grain = f"{pdf_path}.grain.tmp"
    try:
        with open(tmp_grain, "wb") as handle:
            handle.writelines(chunks)
            handle.writelines(xref_lines)
            handle.write(b"trailer\n")
            handle.writelines(trailer_parts)
        os.replace(tmp_grain, pdf_path)
    finally:
        if os.path.exists(tmp_grain):
            os.remove(tmp_grain)

    return len(page_map), w_px, h_px, len(mask_comp) / 1024.0


def _decode_pdf_name(raw_name: bytes) -> str:
    decoded = re.sub(
        rb"#([0-9A-Fa-f]{2})",
        lambda m: bytes([int(m.group(1), 16)]),
        raw_name,
    )
    return decoded.decode("utf-8", errors="replace")


def _extract_balanced_token(data: bytes, start: int, open_tok: bytes, close_tok: bytes) -> tuple[bytes, int]:
    """Extract balanced delimiter span starting at open_tok, ignoring string literals."""
    idx = start
    depth = 0
    n = len(data)
    olen = len(open_tok)
    clen = len(close_tok)
    while idx < n:
        ch = data[idx : idx + 1]
        if ch == b"(":
            idx += 1
            paren = 1
            while idx < n and paren > 0:
                b = data[idx : idx + 1]
                if b == b"\\":
                    idx += 2
                    continue
                if b == b"(":
                    paren += 1
                elif b == b")":
                    paren -= 1
                idx += 1
            continue
        if data[idx : idx + olen] == open_tok:
            depth += 1
            idx += olen
            continue
        if data[idx : idx + clen] == close_tok:
            depth -= 1
            idx += clen
            if depth == 0:
                return data[start:idx], idx
            continue
        idx += 1
    return data[start:], n


def _parse_pdf_xref(data: bytes) -> tuple[dict[int, int], int | None]:
    """Parse classic PDF xref table(s) via startxref; fallback to scanning outside streams."""
    tail = data[max(0, len(data) - 4096) :]
    m_sx = re.findall(rb"startxref\s+(\d+)\s+%%EOF", tail)
    offsets: dict[int, int] = {}
    root_obj: int | None = None
    visited: set[int] = set()

    if m_sx:
        xref_off = int(m_sx[-1])
        while 0 <= xref_off < len(data) and xref_off not in visited:
            visited.add(xref_off)
            sub = data[xref_off:]
            if not sub.startswith(b"xref"):
                break
            nl_pos = sub.find(b"\n")
            if nl_pos == -1:
                break
            pos = nl_pos + 1
            while pos < len(sub):
                line_start = pos
                line_end = sub.find(b"\n", pos)
                if line_end == -1:
                    line_end = len(sub)
                line = sub[pos:line_end].strip()
                pos = line_end + 1
                if not line:
                    continue
                if line.startswith(b"trailer"):
                    tr_chunk = sub[line_start : min(len(sub), line_start + 4096)]
                    if root_obj is None:
                        m_root = re.search(rb"/Root\s+(\d+)\s+0\s+R", tr_chunk)
                        if m_root:
                            root_obj = int(m_root.group(1))
                    m_prev = re.search(rb"/Prev\s+(\d+)", tr_chunk)
                    xref_off = int(m_prev.group(1)) if m_prev else -1
                    break
                parts = line.split()
                if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                    start_num = int(parts[0])
                    count = int(parts[1])
                    for idx in range(count):
                        rec_end = sub.find(b"\n", pos)
                        if rec_end == -1:
                            rec_end = len(sub)
                        rec = sub[pos:rec_end].strip().split()
                        pos = rec_end + 1
                        if len(rec) >= 3 and rec[2] == b"n" and rec[0].isdigit():
                            offsets.setdefault(start_num + idx, int(rec[0]))
                else:
                    break
            else:
                break

    if not offsets or root_obj is None:
        # Preserve exact byte offsets into `data` by replacing stream spans with equal-length spaces.
        if b"stream" not in data:
            cleaned = data
        else:
            out = bytearray()
            pos = 0
            stream_start_re = re.compile(rb"stream\r?\n")
            endstream_re = re.compile(rb"\r?\nendstream")
            while True:
                m_start = stream_start_re.search(data, pos)
                if m_start is None:
                    break
                m_end = endstream_re.search(data, m_start.end())
                if m_end is None:
                    break
                out.extend(data[pos:m_start.start()])
                out.extend(b" " * (m_end.end() - m_start.start()))
                pos = m_end.end()
            if pos == 0:
                cleaned = data
            else:
                out.extend(data[pos:])
                cleaned = bytes(out)
        for m in re.finditer(rb"(?:^|[\r\n])(\d+)\s+0\s+obj\b", cleaned):
            offsets.setdefault(int(m.group(1)), m.start(1))
        for obj_num in offsets:
            if re.search(rb"/Type\s*/Catalog\b", _read_pdf_obj(data, offsets, obj_num)):
                root_obj = obj_num
                break
        if root_obj is None:
            m_root = re.search(rb"/Root\s+(\d+)\s+0\s+R", tail)
            if m_root:
                root_obj = int(m_root.group(1))

    return offsets, root_obj


def _read_pdf_obj(data: bytes, offsets: dict[int, int], obj_num: int) -> bytes:
    off = offsets.get(obj_num)
    if off is None or off < 0 or off >= len(data):
        return b""
    m_head = re.match(rb"\s*\d+\s+\d+\s+obj\b", data[off : off + 64])
    if not m_head:
        return b""
    start = off + m_head.end()
    end = data.find(b"endobj", start)
    if end == -1:
        return data[start : start + 262144]
    return data[start:end]


def _collect_pdf_page_order(data: bytes, offsets: dict[int, int], pages_root: int) -> dict[int, int]:
    """Traverse the PDF /Pages tree in reading order and return {page_obj_num: 1-based page}."""
    page_objs: list[int] = []
    seen: set[int] = set()

    def walk(node_obj: int) -> None:
        if node_obj in seen:
            return
        seen.add(node_obj)
        body = _read_pdf_obj(data, offsets, node_obj)
        if re.search(rb"/Type\s*/Pages\b", body):
            m_kids = re.search(rb"/Kids\s*\[", body)
            if m_kids:
                arr, _ = _extract_balanced_token(body, m_kids.end() - 1, b"[", b"]")
                for kid in re.findall(rb"(\d+)\s+0\s+R", arr):
                    walk(int(kid))
        elif re.search(rb"/Type\s*/Page(?![sA-Za-z])", body):
            page_objs.append(node_obj)

    walk(pages_root)
    return {obj_num: idx for idx, obj_num in enumerate(page_objs, 1)}


def _resolve_dest_value(
    val: bytes, data: bytes, offsets: dict[int, int], page_map: dict[int, int], depth: int = 0
) -> int | None:
    if depth > 3:
        return None
    val_s = val.lstrip()
    if val_s.startswith(b"["):
        m_p = re.match(rb"\[\s*(\d+)\s+0\s+R\b", val_s)
        if m_p:
            return page_map.get(int(m_p.group(1)))
    elif val_s.startswith(b"<<"):
        m_d = re.search(rb"/D\s*\[", val_s)
        if m_d:
            arr, _ = _extract_balanced_token(val_s, m_d.end() - 1, b"[", b"]")
            m_p = re.match(rb"\[\s*(\d+)\s+0\s+R\b", arr)
            if m_p:
                return page_map.get(int(m_p.group(1)))
    else:
        m_ref = re.match(rb"(\d+)\s+0\s+R\b", val_s)
        if m_ref:
            target = _read_pdf_obj(data, offsets, int(m_ref.group(1))).strip()
            return _resolve_dest_value(target, data, offsets, page_map, depth + 1)
    return None


def _parse_pdf_dests_dict(
    dict_bytes: bytes, data: bytes, offsets: dict[int, int], page_map: dict[int, int]
) -> dict[str, int]:
    inner = dict_bytes.strip()
    if inner.startswith(b"<<") and inner.endswith(b">>"):
        inner = inner[2:-2]
    result: dict[str, int] = {}
    i = 0
    n = len(inner)
    ws = b" \t\r\n\f\x00"
    delim = ws + b"<>[]()/{}%"

    while i < n:
        while i < n and inner[i : i + 1] in ws:
            i += 1
        if i >= n:
            break
        if inner[i : i + 1] != b"/":
            i += 1
            continue
        k_start = i + 1
        k_end = k_start
        while k_end < n and inner[k_end : k_end + 1] not in delim:
            k_end += 1
        name = _decode_pdf_name(inner[k_start:k_end])
        i = k_end
        while i < n and inner[i : i + 1] in ws:
            i += 1
        if i >= n:
            break
        pg, i = _parse_dest_at(inner, i, data, offsets, page_map)
        if pg is not None and name:
            result[name] = pg
    return result


def _parse_dest_at(
    inner: bytes,
    pos: int,
    data: bytes,
    offsets: dict[int, int],
    page_map: dict[int, int],
) -> tuple[int | None, int]:
    """Parse one PDF destination value (`[...]`, `<<...>>`, or `N 0 R`) at `pos`."""
    if inner[pos : pos + 1] == b"[":
        tok, pos = _extract_balanced_token(inner, pos, b"[", b"]")
        return _resolve_dest_value(tok, data, offsets, page_map), pos
    if inner[pos : pos + 2] == b"<<":
        tok, pos = _extract_balanced_token(inner, pos, b"<<", b">>")
        return _resolve_dest_value(tok, data, offsets, page_map), pos
    m_ref = re.match(rb"(\d+\s+0\s+R)\b", inner[pos:])
    if m_ref:
        return _resolve_dest_value(m_ref.group(1), data, offsets, page_map), pos + m_ref.end()
    return None, pos + 1


_PDF_LITERAL_ESC_MAP: dict[int, int] = {
    ord("n"): 10,
    ord("r"): 13,
    ord("t"): 9,
    ord("b"): 8,
    ord("f"): 12,
}


def _decode_pdf_literal_str(raw: bytes, start: int) -> tuple[str, int]:
    """Decode PDF (...) literal string starting at '(' and return (text, next_pos)."""
    i = start + 1
    n = len(raw)
    out = bytearray()
    depth = 1
    while i < n and depth > 0:
        b = raw[i]
        if b == ord("\\"):
            i += 1
            if i >= n:
                break
            esc = raw[i]
            if esc in _PDF_LITERAL_ESC_MAP:
                out.append(_PDF_LITERAL_ESC_MAP[esc])
                i += 1
            elif esc in (ord("("), ord(")"), ord("\\")):
                out.append(esc)
                i += 1
            elif 48 <= esc <= 55:
                oct_digits = raw[i : i + 3]
                m_oct = re.match(rb"[0-7]{1,3}", oct_digits)
                if m_oct:
                    out.append(int(m_oct.group(0), 8) & 0xFF)
                    i += m_oct.end()
            else:
                out.append(esc)
                i += 1
        elif b == ord("("):
            depth += 1
            out.append(b)
            i += 1
        elif b == ord(")"):
            depth -= 1
            if depth > 0:
                out.append(b)
            i += 1
        else:
            out.append(b)
            i += 1
    return out.decode("utf-8", errors="replace"), i


def _walk_names_dest_tree(
    node_obj: int, data: bytes, offsets: dict[int, int], page_map: dict[int, int]
) -> dict[str, int]:
    out: dict[str, int] = {}
    seen: set[int] = set()

    def walk(obj_id: int) -> None:
        if obj_id in seen:
            return
        seen.add(obj_id)
        body = _read_pdf_obj(data, offsets, obj_id)
        m_kids = re.search(rb"/Kids\s*\[", body)
        if m_kids:
            arr, _ = _extract_balanced_token(body, m_kids.end() - 1, b"[", b"]")
            for kid in re.findall(rb"(\d+)\s+0\s+R", arr):
                walk(int(kid))
        m_names = re.search(rb"/Names\s*\[", body)
        if m_names:
            arr, _ = _extract_balanced_token(body, m_names.end() - 1, b"[", b"]")
            inner = arr[1:-1]
            j = 0
            m_len = len(inner)
            ws = b" \t\r\n\f\x00"
            while j < m_len:
                while j < m_len and inner[j : j + 1] in ws:
                    j += 1
                if j >= m_len:
                    break
                if inner[j : j + 1] == b"(":
                    key, j = _decode_pdf_literal_str(inner, j)
                elif inner[j : j + 1] == b"<" and inner[j : j + 2] != b"<<":
                    end_hex = inner.find(b">", j + 1)
                    if end_hex == -1:
                        break
                    hex_bytes = re.sub(rb"\s+", b"", inner[j + 1 : end_hex])
                    if len(hex_bytes) % 2:
                        hex_bytes += b"0"
                    key = bytes.fromhex(hex_bytes.decode("ascii", errors="ignore")).decode(
                        "utf-8", errors="replace"
                    )
                    j = end_hex + 1
                else:
                    j += 1
                    continue
                while j < m_len and inner[j : j + 1] in ws:
                    j += 1
                if j >= m_len:
                    break
                pg, j = _parse_dest_at(inner, j, data, offsets, page_map)
                if pg is not None and key:
                    out[key] = pg

    walk(node_obj)
    return out


def extract_pdf_dest_pages(pdf_path: str) -> dict[str, int]:
    """Resolve named PDF destinations (/Dests dict and /Names -> /Dests tree) to 1-based page numbers."""
    with open(pdf_path, "rb") as handle:
        data = handle.read()
    offsets, _, catalog, page_map = _load_pdf_catalog_and_pages(data, pdf_path)

    dests: dict[str, int] = {}

    m_dests_ref = re.search(rb"/Dests\s+(\d+)\s+0\s+R", catalog)
    if m_dests_ref:
        dest_obj_bytes = _read_pdf_obj(data, offsets, int(m_dests_ref.group(1)))
        dests.update(_parse_pdf_dests_dict(dest_obj_bytes, data, offsets, page_map))
    else:
        m_dests_inline = re.search(rb"/Dests\s*<<", catalog)
        if m_dests_inline:
            inline_dict, _ = _extract_balanced_token(catalog, m_dests_inline.end() - 2, b"<<", b">>")
            dests.update(_parse_pdf_dests_dict(inline_dict, data, offsets, page_map))

    m_names_ref = re.search(rb"/Names\s+(\d+)\s+0\s+R", catalog)
    names_body = _read_pdf_obj(data, offsets, int(m_names_ref.group(1))) if m_names_ref else b""
    if not names_body:
        m_names_inline = re.search(rb"/Names\s*<<", catalog)
        if m_names_inline:
            names_body, _ = _extract_balanced_token(catalog, m_names_inline.end() - 2, b"<<", b">>")
    if names_body:
        m_nd = re.search(rb"/Dests\s+(\d+)\s+0\s+R", names_body)
        if m_nd:
            for k, v in _walk_names_dest_tree(int(m_nd.group(1)), data, offsets, page_map).items():
                dests.setdefault(k, v)

    return dests


def _run_chromium_print(
    browser: str, html_doc: str, tmp_html: str, tmp_profile: str, tmp_pdf: str
) -> None:
    with open(tmp_html, "w", encoding="utf-8") as handle:
        handle.write(html_doc)
    if os.path.exists(tmp_pdf):
        os.remove(tmp_pdf)
    os.makedirs(tmp_profile, exist_ok=True)
    cmd = [
        browser,
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        "--disable-dev-shm-usage",
        f"--user-data-dir={tmp_profile}",
        "--no-pdf-header-footer",
        "--generate-pdf-document-outline",
        f"--print-to-pdf={tmp_pdf}",
        f"file://{tmp_html}",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=False)
    if res.returncode != 0 or not os.path.isfile(tmp_pdf):
        tail = res.stderr[-2000:] if res.stderr else ""
        raise RuntimeError(f"Chromium failed (exit {res.returncode}): {tail}")


def _compact_pdf_lossless(pdf_path: str) -> float:
    """Losslessly pack PDF objects into PDF 1.5 object streams (ObjStm) to cut Chromium PDF bloat ~65%."""
    orig_size = os.path.getsize(pdf_path)
    tmp_opt = f"{pdf_path}.opt.tmp"
    compacted = False
    try:
        mutool = shutil.which("mutool")
        qpdf = shutil.which("qpdf")
        if mutool:
            res = subprocess.run(
                [mutool, "clean", "-z", "-Z", pdf_path, tmp_opt],
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            compacted = res.returncode == 0 and os.path.isfile(tmp_opt)
        elif qpdf:
            res = subprocess.run(
                [qpdf, "--object-streams=generate", "--compress-streams=y", pdf_path, tmp_opt],
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            compacted = res.returncode in (0, 3) and os.path.isfile(tmp_opt)
        else:
            try:
                import pymupdf  # type: ignore

                doc = pymupdf.open(pdf_path)
                try:
                    doc.save(tmp_opt, deflate=True, use_objstms=True, garbage=0)
                finally:
                    doc.close()
                compacted = os.path.isfile(tmp_opt)
            except (ImportError, OSError, RuntimeError, ValueError):
                compacted = False

        if compacted and os.path.isfile(tmp_opt):
            new_size = os.path.getsize(tmp_opt)
            if 200_000 <= new_size < orig_size:
                with open(tmp_opt, "rb") as fh:
                    head = fh.read(16)
                    fh.seek(max(0, new_size - 1024))
                    tail = fh.read(1024)
                if head.startswith(b"%PDF-1.") and b"%%EOF" in tail:
                    os.replace(tmp_opt, pdf_path)
                    return new_size / 1024.0
    finally:
        if os.path.exists(tmp_opt):
            os.remove(tmp_opt)
    return orig_size / 1024.0
