"""Chromium PDF printing, stdlib xref/dest parsing, mirrored margin rulers, ink-grain stamping, and lossless compaction."""

from __future__ import annotations

import math
import os
import re
import shutil
import struct
import subprocess
import zlib
from pathlib import Path

_CHECKS_DIR = os.path.dirname(os.path.abspath(__file__))
INK_GRAIN_TILE_PATH = os.path.join(_CHECKS_DIR, "ink-grain-256.bin")
COVER_TRAPEZOID_GRAIN_PATH = os.path.join(_CHECKS_DIR, "cover-trapezoid-grain.png")
INK_GRAIN_DPI = 720


def _read_trapezoid_grain_dims() -> tuple[int, int]:
    """Read PNG IHDR dimensions of cover-trapezoid-grain.png, falling back to (800, 669)."""
    try:
        with open(COVER_TRAPEZOID_GRAIN_PATH, "rb") as fh:
            hdr = fh.read(24)
        if len(hdr) == 24 and hdr[:8] == b"\x89PNG\r\n\x1a\n" and hdr[12:16] == b"IHDR":
            w, h = struct.unpack(">II", hdr[16:24])
            if w > 0 and h > 0:
                return w, h
    except OSError:
        pass
    return 800, 669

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
    if root_obj is None or (not offsets and not getattr(offsets, "compressed", None)):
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


def _inject_resource_category_entry(
    res_dict: bytes,
    category: bytes,
    entry_name: bytes,
    entry_ref: bytes,
    data: bytes,
    offsets: dict[int, int],
    updated_objs: dict[int, bytes],
) -> bytes:
    """Register `/entry_name entry_ref` inside a PDF /Resources dict under `/category` (e.g. XObject or Font)."""
    tok = b"/" + entry_name + b" " + entry_ref
    if b"/" + entry_name + b" " in res_dict:
        return res_dict

    cat_pat = rb"/" + re.escape(category)
    m_cat_inline = re.search(cat_pat + rb"\s*<<", res_dict)
    m_cat_ref = re.search(cat_pat + rb"\s+(\d+)\s+\d+\s+R\b", res_dict)

    if m_cat_ref and (not m_cat_inline or m_cat_ref.start() < m_cat_inline.start()):
        cat_obj = int(m_cat_ref.group(1))
        cat_body = updated_objs.get(cat_obj) or _read_pdf_obj(data, offsets, cat_obj)
        m_open = re.search(rb"<<", cat_body)
        if m_open and (b"/" + entry_name + b" ") not in cat_body:
            pos = m_open.end()
            updated_objs[cat_obj] = cat_body[:pos] + b" " + tok + b" " + cat_body[pos:]
        return res_dict

    if m_cat_inline:
        pos = m_cat_inline.end()
        return res_dict[:pos] + b" " + tok + b" " + res_dict[pos:]

    end_pos = res_dict.rfind(b">>")
    if end_pos < 0:
        raise ValueError("Malformed /Resources dictionary (missing closing >>)")
    return res_dict[:end_pos] + b" /" + category + b" << " + tok + b" >> " + res_dict[end_pos:]


def _inject_xobject_into_resources(
    res_dict: bytes,
    xobj_name: bytes,
    xobj_ref: bytes,
    data: bytes,
    offsets: dict[int, int],
    updated_objs: dict[int, bytes],
) -> bytes:
    """Register `/xobj_name xobj_ref` inside a PDF /Resources dictionary (inline or indirect /XObject)."""
    return _inject_resource_category_entry(
        res_dict, b"XObject", xobj_name, xobj_ref, data, offsets, updated_objs
    )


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


def _inject_resource_entry_on_page_or_parent(
    page_obj: int,
    page_body: bytes,
    category: bytes,
    entry_name: bytes,
    entry_ref: bytes,
    data: bytes,
    offsets: dict[int, int],
    new_objs: dict[int, bytes],
) -> bytes:
    """Register `/entry_name entry_ref` under `/category` on the page's or nearest ancestor's /Resources dict."""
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
            new_objs[res_obj] = _inject_resource_category_entry(
                res_body, category, entry_name, entry_ref, data, offsets, new_objs
            )
            return page_body
        if m_res_in:
            res_start = m_res_in.end() - 2
            res_tok, res_end = _extract_balanced_token(body, res_start, b"<<", b">>")
            updated_body = (
                body[:res_start]
                + _inject_resource_category_entry(
                    res_tok, category, entry_name, entry_ref, data, offsets, new_objs
                )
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
        + b" /Resources << /"
        + category
        + b" << /"
        + entry_name
        + b" "
        + entry_ref
        + b" >> >> "
        + page_body[end_pos:]
    )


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
    return _inject_resource_entry_on_page_or_parent(
        page_obj, page_body, b"XObject", xobj_name, xobj_ref, data, offsets, new_objs
    )


def _wrap_page_contents(page_body: bytes, q_obj: int, ov_obj: int, page_obj: int) -> bytes:
    """Wrap a page's /Contents stream(s) with leading `q` state save and trailing overlay stream."""
    m_c_arr = re.search(rb"/Contents\s*\[", page_body)
    m_c_ref = re.search(rb"/Contents\s+(\d+)\s+\d+\s+R\b", page_body)
    if m_c_arr and (not m_c_ref or m_c_arr.start() < m_c_ref.start()):
        arr_tok, arr_end = _extract_balanced_token(page_body, m_c_arr.end() - 1, b"[", b"]")
        inner = arr_tok[1:-1].strip()
        wrapped_c = f"[{q_obj} 0 R ".encode("ascii") + inner + f" {ov_obj} 0 R]".encode("ascii")
        return page_body[: m_c_arr.end() - 1] + wrapped_c + page_body[arr_end:]
    if m_c_ref:
        c_ref = m_c_ref.group(1)
        wrapped_c = f"/Contents [{q_obj} 0 R {c_ref.decode('ascii')} 0 R {ov_obj} 0 R]".encode("ascii")
        return page_body[: m_c_ref.start()] + wrapped_c + page_body[m_c_ref.end() :]
    end_pos = page_body.rfind(b">>")
    if end_pos < 0:
        raise ValueError(f"Malformed /Page object {page_obj} (missing >>)")
    return (
        page_body[:end_pos]
        + f" /Contents [{q_obj} 0 R {ov_obj} 0 R] ".encode("ascii")
        + page_body[end_pos:]
    )


def _write_incremental_pdf_update(
    pdf_path: str,
    data: bytes,
    offsets: dict[int, int],
    root_obj: int,
    old_startxref: int,
    tail: bytes,
    new_objs: dict[int, bytes],
    *,
    tmp_suffix: str = ".inc.tmp",
) -> None:
    """Atomically append an incremental PDF update (objects + xref + trailer) to `pdf_path`."""
    if not new_objs:
        return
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

    tmp_path = f"{pdf_path}{tmp_suffix}"
    try:
        with open(tmp_path, "wb") as handle:
            handle.writelines(chunks)
            handle.writelines(xref_lines)
            handle.write(b"trailer\n")
            handle.writelines(trailer_parts)
        os.replace(tmp_path, pdf_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


_PAGE_RULER_LABELS: tuple[str, ...] = tuple(
    "0" if s == 0 else ("1" if s == 10 else f"{s / 10:.1f}") for s in range(11)
)


def _compute_ruler_chapter_labels(chap_idx: int, chap_total: int) -> list[str]:
    """Compute the 11 proportional 0-to-1 chapter/section ruler labels for page `chap_idx` of `chap_total`."""
    if chap_total <= 0 or chap_idx < 0 or chap_idx >= chap_total:
        return []
    decimals = 1 if chap_total == 1 else (3 if chap_total <= 100 else 4)
    labels: list[str] = []
    for step in range(11):
        if chap_idx == 0 and step == 0:
            labels.append("0")
        elif chap_idx == chap_total - 1 and step == 10:
            labels.append("1")
        else:
            labels.append(f"{(chap_idx + step / 10.0) / chap_total:.{decimals}f}")
    return labels


def _compute_ruler_book_labels(book_idx: int, book_total: int) -> list[str]:
    """Compute the 11 proportional 0-to-1 book ruler labels for page `book_idx` of `book_total`."""
    if book_total <= 0 or book_idx < 0 or book_idx >= book_total:
        return []
    labels: list[str] = []
    for step in range(11):
        if book_idx == 0 and step == 0:
            labels.append("0")
        elif book_idx == book_total - 1 and step == 10:
            labels.append("1")
        else:
            labels.append(f"{(book_idx + step / 10.0) / book_total:.4f}")
    return labels


def _helvetica_num_width(text: str, font_size: float) -> float:
    """Exact Adobe Type 1 Helvetica / Helvetica-Bold width for tabular digits and decimal point."""
    return sum(0.278 if ch == "." else 0.556 for ch in text) * font_size


def _ruler_axis_geometry(
    x0: float, y0: float, x1: float, y1: float, *, is_recto: bool, is_rtl: bool
) -> tuple[float, float, float, float]:
    """Return `(x_left_spine, x_right_spine, y_top, y_bot)` in bottom-up PDF points."""
    w = x1 - x0
    h = y1 - y0
    sx = w / 160.0
    sy = h / 230.0
    y_top = y1 - 18.0 * sy
    y_bot = y0 + 19.0 * sy
    if not is_rtl:
        m_left = (22.0 if is_recto else 15.0) * sx
        m_right = (15.0 if is_recto else 22.0) * sx
    else:
        m_left = (15.0 if is_recto else 22.0) * sx
        m_right = (22.0 if is_recto else 15.0) * sx
    offset = 10.923 * sx  # 31.0 pt outside text column on standard 160x230 mm sheet
    x_left_spine = max(x0 + 8.0, x0 + m_left - offset)
    x_right_spine = min(x1 - 8.0, x1 - m_right + offset)
    return x_left_spine, x_right_spine, y_top, y_bot


def _build_ruler_ticks_ops(
    x_spine: float, y_top: float, y_bot: float, inward_dir: int
) -> bytes:
    """Build batched PDF vector path operators for spine + 100-step vernier ticks (0..1)."""
    r_h = y_top - y_bot
    d = float(inward_dir)
    lines: list[str] = [
        "0 J",
        f"0.810 0.840 0.870 RG 0.42 w {x_spine:.3f} {y_bot:.3f} m {x_spine:.3f} {y_top:.3f} l S",
    ]
    minor_segs: list[str] = []
    half_segs: list[str] = []
    for idx in range(1, 100):
        if idx % 10 == 0:
            continue
        y = y_top - (idx / 100.0) * r_h
        if idx % 5 == 0:
            half_segs.append(f"{x_spine - d * 1.2:.3f} {y:.3f} m {x_spine + d * 2.8:.3f} {y:.3f} l")
        else:
            minor_segs.append(f"{x_spine - d * 1.0:.3f} {y:.3f} m {x_spine + d * 1.6:.3f} {y:.3f} l")
    if minor_segs:
        lines.append("0.760 0.790 0.830 RG 0.30 w " + " ".join(minor_segs) + " S")
    if half_segs:
        lines.append("0.650 0.690 0.740 RG 0.38 w " + " ".join(half_segs) + " S")

    major_segs: list[str] = []
    anchor_segs: list[str] = []
    for step in range(11):
        y = y_top - (step / 10.0) * r_h
        if step in (0, 5, 10):
            anchor_segs.append(f"{x_spine - d * 2.0:.3f} {y:.3f} m {x_spine + d * 5.2:.3f} {y:.3f} l")
        else:
            major_segs.append(f"{x_spine - d * 1.5:.3f} {y:.3f} m {x_spine + d * 4.0:.3f} {y:.3f} l")
    lines.append("0.480 0.520 0.570 RG 0.48 w " + " ".join(major_segs) + " S")
    lines.append("0.280 0.330 0.410 RG 0.82 w " + " ".join(anchor_segs) + " S")
    return ("\n".join(lines) + "\n").encode("ascii")


def _build_ruler_labels_ops(
    x_spine: float,
    y_top: float,
    y_bot: float,
    inward_dir: int,
    labels: list[str] | tuple[str, ...],
    font_size: float,
    reg_font: str = "StochRulerFont",
    bold_font: str = "StochRulerFontBold",
) -> bytes:
    """Build PDF text operators for the 11 ruler labels centered on each tenth tick."""
    r_h = y_top - y_bot
    lines: list[str] = ["BT"]
    cur_anchor: bool | None = None
    for step, txt in enumerate(labels):
        y = y_top - (step / 10.0) * r_h
        y_base = y - 0.355 * font_size
        is_anchor = step in (0, 5, 10)
        if is_anchor != cur_anchor:
            cur_anchor = is_anchor
            if is_anchor:
                lines.append(f"0.280 0.330 0.410 rg /{bold_font} {font_size:.2f} Tf")
            else:
                lines.append(f"0.480 0.520 0.570 rg /{reg_font} {font_size:.2f} Tf")
        if inward_dir > 0:
            x_txt = x_spine + 7.2
        else:
            x_txt = x_spine - 7.2 - _helvetica_num_width(txt, font_size)
        lines.append(f"1 0 0 1 {x_txt:.3f} {y_base:.3f} Tm ({txt}) Tj")
    lines.append("ET")
    return ("\n".join(lines) + "\n").encode("ascii")


def _apply_margin_rulers(
    pdf_path: str,
    *,
    excluded_pages: set[int] | None = None,
    chapter_index: dict[int, tuple[int, int]] | None = None,
    book_index: dict[int, tuple[int, int]] | None = None,
    is_rtl: bool = False,
) -> tuple[int, int]:
    """Stamp inner chapter (0..1) and outer all-chapters (0..1) margin rulers onto content pages."""
    with open(pdf_path, "rb") as handle:
        data = handle.read()

    tail = data[max(0, len(data) - 4096) :]
    m_sx = re.findall(rb"startxref\s+(\d+)\s+%%EOF", tail)
    if not m_sx:
        raise ValueError(f"Could not locate classic startxref in {pdf_path}")
    old_startxref = int(m_sx[-1])

    offsets, root_obj, _, page_map = _load_pdf_catalog_and_pages(data, pdf_path)
    excluded = excluded_pages or set()
    chapter_map = chapter_index or {}
    book_map = book_index or {}

    target_pages = [(p_obj, p_num) for p_obj, p_num in page_map.items() if p_num not in excluded]
    if not target_pages:
        return 0, 0

    next_obj = max(offsets) + 1
    q_obj = next_obj
    next_obj += 1
    font_reg_obj = next_obj
    next_obj += 1
    font_bold_obj = next_obj
    next_obj += 1

    new_objs: dict[int, bytes] = {}
    q_comp = zlib.compress(b"q\n", level=9)
    new_objs[q_obj] = (
        f"<< /Filter /FlateDecode /Length {len(q_comp)} >>\nstream\n".encode("ascii")
        + q_comp
        + b"\nendstream"
    )
    new_objs[font_reg_obj] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    new_objs[font_bold_obj] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"

    mediabox_cache: dict[int, tuple[float, float, float, float]] = {}
    box_ids: dict[tuple[float, float, float, float], int] = {}
    # Cache per (box_id, is_recto): (i_form_name, i_form_obj, o_form_name, o_form_obj, inner_geom, outer_geom)
    form_cache: dict[
        tuple[int, bool],
        tuple[bytes, int, bytes, int, tuple[float, int, float, float], tuple[float, int, float, float]],
    ] = {}

    stamped_pages = 0
    book_ruler_pages = 0

    for p_obj, page_num in target_pages:
        page_body = _read_pdf_obj(data, offsets, p_obj).strip()
        if not page_body:
            raise ValueError(f"Could not read /Page object {p_obj} from {pdf_path}")

        x0, y0, x1, y1 = _resolve_page_mediabox(p_obj, data, offsets, cache=mediabox_cache)
        box_key = (round(x0, 4), round(y0, 4), round(x1, 4), round(y1, 4))
        b_id = box_ids.get(box_key)
        if b_id is None:
            b_id = len(box_ids)
            box_ids[box_key] = b_id

        is_recto = (page_num % 2 == 1)
        fkey = (b_id, is_recto)
        cached = form_cache.get(fkey)
        if cached is None:
            x_left, x_right, y_top, y_bot = _ruler_axis_geometry(
                box_key[0], box_key[1], box_key[2], box_key[3], is_recto=is_recto, is_rtl=is_rtl
            )
            left_is_inner = is_recto != is_rtl
            if left_is_inner:
                inner_x, inner_dir = x_left, +1
                outer_x, outer_dir = x_right, -1
            else:
                inner_x, inner_dir = x_right, -1
                outer_x, outer_dir = x_left, +1
            side_tag = b"R" if is_recto else b"V"
            i_form_name = b"StochRulerI" + side_tag + str(b_id).encode("ascii")
            o_form_name = b"StochRulerO" + side_tag + str(b_id).encode("ascii")

            i_stream_raw = _build_ruler_ticks_ops(inner_x, y_top, y_bot, inner_dir)
            i_comp = zlib.compress(i_stream_raw, level=9)
            i_form_obj = next_obj
            next_obj += 1
            new_objs[i_form_obj] = (
                f"<< /Type /XObject /Subtype /Form /FormType 1 "
                f"/BBox [{box_key[0]:.4f} {box_key[1]:.4f} {box_key[2]:.4f} {box_key[3]:.4f}] "
                f"/Resources << >> "
                f"/Filter /FlateDecode /Length {len(i_comp)} >>\nstream\n".encode("ascii")
                + i_comp
                + b"\nendstream"
            )

            o_stream_raw = _build_ruler_ticks_ops(outer_x, y_top, y_bot, outer_dir)
            o_comp = zlib.compress(o_stream_raw, level=9)
            o_form_obj = next_obj
            next_obj += 1
            new_objs[o_form_obj] = (
                f"<< /Type /XObject /Subtype /Form /FormType 1 "
                f"/BBox [{box_key[0]:.4f} {box_key[1]:.4f} {box_key[2]:.4f} {box_key[3]:.4f}] "
                f"/Resources << >> "
                f"/Filter /FlateDecode /Length {len(o_comp)} >>\nstream\n".encode("ascii")
                + o_comp
                + b"\nendstream"
            )

            cached = (
                i_form_name,
                i_form_obj,
                o_form_name,
                o_form_obj,
                (inner_x, inner_dir, y_top, y_bot),
                (outer_x, outer_dir, y_top, y_bot),
            )
            form_cache[fkey] = cached

        i_form_name, i_form_obj, o_form_name, o_form_obj, inner_geom, outer_geom = cached
        inner_x, inner_dir, y_top, y_bot = inner_geom
        outer_x, outer_dir, _, _ = outer_geom

        chap_entry = chapter_map.get(page_num)
        if chap_entry is not None and chap_entry[1] > 0:
            inner_labels: list[str] | tuple[str, ...] = _compute_ruler_chapter_labels(chap_entry[0], chap_entry[1])
        else:
            inner_labels = _PAGE_RULER_LABELS
        inner_label_ops = _build_ruler_labels_ops(inner_x, y_top, y_bot, inner_dir, inner_labels, 4.5)

        book_entry = book_map.get(page_num)
        if book_entry is not None and book_entry[1] > 0:
            book_idx, book_total = book_entry
            outer_labels = _compute_ruler_book_labels(book_idx, book_total)
            outer_label_ops = _build_ruler_labels_ops(outer_x, y_top, y_bot, outer_dir, outer_labels, 4.5)
            ov_raw = (
                b"Q\nq /Artifact << /Type /Pagination >> BDC /"
                + i_form_name
                + b" Do /"
                + o_form_name
                + b" Do\n"
                + inner_label_ops
                + outer_label_ops
                + b"EMC Q\n"
            )
            page_body = _inject_resource_entry_on_page_or_parent(
                p_obj, page_body, b"XObject", i_form_name, f"{i_form_obj} 0 R".encode("ascii"), data, offsets, new_objs
            )
            page_body = _inject_resource_entry_on_page_or_parent(
                p_obj, page_body, b"XObject", o_form_name, f"{o_form_obj} 0 R".encode("ascii"), data, offsets, new_objs
            )
            book_ruler_pages += 1
        else:
            ov_raw = (
                b"Q\nq /Artifact << /Type /Pagination >> BDC /"
                + i_form_name
                + b" Do\n"
                + inner_label_ops
                + b"EMC Q\n"
            )
            page_body = _inject_resource_entry_on_page_or_parent(
                p_obj, page_body, b"XObject", i_form_name, f"{i_form_obj} 0 R".encode("ascii"), data, offsets, new_objs
            )

        ov_comp = zlib.compress(ov_raw, level=9)
        ov_obj = next_obj
        next_obj += 1
        new_objs[ov_obj] = (
            f"<< /Filter /FlateDecode /Length {len(ov_comp)} >>\nstream\n".encode("ascii")
            + ov_comp
            + b"\nendstream"
        )
        page_body = _inject_resource_entry_on_page_or_parent(
            p_obj, page_body, b"Font", b"StochRulerFont", f"{font_reg_obj} 0 R".encode("ascii"), data, offsets, new_objs
        )
        page_body = _inject_resource_entry_on_page_or_parent(
            p_obj, page_body, b"Font", b"StochRulerFontBold", f"{font_bold_obj} 0 R".encode("ascii"), data, offsets, new_objs
        )

        page_body = _wrap_page_contents(page_body, q_obj, ov_obj, p_obj)
        new_objs[p_obj] = page_body
        stamped_pages += 1

    _write_incremental_pdf_update(
        pdf_path, data, offsets, root_obj, old_startxref, tail, new_objs, tmp_suffix=".rulers.tmp"
    )
    return stamped_pages, book_ruler_pages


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
    trap_w, trap_h = _read_trapezoid_grain_dims()
    trap_w_re = re.compile(rf"/Width\s+{trap_w}\b".encode("ascii"))
    trap_h_re = re.compile(rf"/Height\s+{trap_h}\b".encode("ascii"))

    def _is_trapezoid_xobj(xobj_num: int) -> bool:
        cached = trapezoid_xobj_cache.get(xobj_num)
        if cached is not None:
            return cached
        obj_raw = _read_pdf_obj(data, offsets, xobj_num)
        header_part = obj_raw.split(b"stream", 1)[0]
        res = (
            b"/Subtype /Image" in header_part
            and trap_w_re.search(header_part) is not None
            and trap_h_re.search(header_part) is not None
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

        page_body = _wrap_page_contents(page_body, q_obj, ov_obj, p_obj)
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

    _write_incremental_pdf_update(
        pdf_path, data, offsets, root_obj, old_startxref, tail, new_objs, tmp_suffix=".grain.tmp"
    )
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


class _PdfOffsets(dict):
    """PDF object offset map supporting classic byte offsets and PDF 1.5 /ObjStm entries."""

    def __init__(self) -> None:
        super().__init__()
        self.compressed: dict[int, tuple[int, int]] = {}
        self.objstm_cache: dict[int, dict[int, bytes]] = {}


def _extract_obj_dict_and_stream(obj_body: bytes) -> tuple[bytes, bytes] | None:
    """Split an indirect stream object body into (dict_bytes, raw_stream_bytes)."""
    m_dict = re.search(rb"<<", obj_body)
    if not m_dict:
        return None
    dict_bytes, dict_end = _extract_balanced_token(obj_body, m_dict.start(), b"<<", b">>")
    m_stm = re.search(rb"stream(?:\r\n|\n|\r)", obj_body[dict_end:])
    if not m_stm:
        return None
    stm_start = dict_end + m_stm.end()
    m_len = re.search(rb"/Length\s+(\d+)\b(?!\s+\d+\s+R\b)", dict_bytes)
    if m_len:
        length = int(m_len.group(1))
        stm_end = stm_start + length
        if stm_end <= len(obj_body):
            tail_probe = obj_body[stm_end : stm_end + 16].lstrip(b"\r\n ")
            if tail_probe.startswith(b"endstream"):
                return dict_bytes, obj_body[stm_start:stm_end]
    end_idx = obj_body.find(b"endstream", stm_start)
    if end_idx == -1:
        return None
    raw = obj_body[stm_start:end_idx]
    if raw.endswith(b"\r\n"):
        raw = raw[:-2]
    elif raw.endswith((b"\n", b"\r")):
        raw = raw[:-1]
    return dict_bytes, raw


def _unfilter_png_predictor(raw: bytes, columns: int, bpp: int = 1) -> bytes:
    """Decode PNG row predictors (types 0–4) used in PDF FlateDecode /DecodeParms."""
    row_len = columns * bpp
    stride = row_len + 1
    if stride <= 1 or len(raw) % stride != 0:
        return raw
    out = bytearray()
    prev = bytearray(row_len)
    for row_off in range(0, len(raw), stride):
        ftype = raw[row_off]
        cur = bytearray(raw[row_off + 1 : row_off + stride])
        if ftype == 1:
            for i in range(bpp, row_len):
                cur[i] = (cur[i] + cur[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(row_len):
                cur[i] = (cur[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(row_len):
                left = cur[i - bpp] if i >= bpp else 0
                cur[i] = (cur[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(row_len):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                cur[i] = (cur[i] + pr) & 0xFF
        elif ftype != 0:
            raise ValueError(f"Unsupported PNG predictor filter type {ftype}")
        out.extend(cur)
        prev = cur
    return bytes(out)


def _decode_pdf_stream_bytes(dict_bytes: bytes, raw: bytes) -> bytes:
    """Decode uncompressed or FlateDecode (with optional PNG predictor) PDF stream bytes."""
    m_flt = re.search(rb"/Filter\s*(/\w+)", dict_bytes)
    if m_flt:
        flt = m_flt.group(1)
        if flt not in (b"/FlateDecode", b"/Fl"):
            raise ValueError(f"Unsupported PDF stream filter {flt!r}")
        data = zlib.decompress(raw)
    elif re.search(rb"/Filter\s*\[", dict_bytes):
        m_arr = re.search(rb"/Filter\s*\[", dict_bytes)
        assert m_arr is not None
        arr, _ = _extract_balanced_token(dict_bytes, m_arr.end() - 1, b"[", b"]")
        flts = re.findall(rb"/\w+", arr)
        data = raw
        for flt in flts:
            if flt in (b"/FlateDecode", b"/Fl"):
                data = zlib.decompress(data)
            else:
                raise ValueError(f"Unsupported PDF stream filter {flt!r}")
    else:
        data = raw

    m_dp = re.search(rb"/DecodeParms\s*<<", dict_bytes)
    if m_dp:
        dp_bytes, _ = _extract_balanced_token(dict_bytes, m_dp.end() - 2, b"<<", b">>")
        m_pred = re.search(rb"/Predictor\s+(\d+)", dp_bytes)
        pred = int(m_pred.group(1)) if m_pred else 1
        if pred >= 10:
            m_cols = re.search(rb"/Columns\s+(\d+)", dp_bytes)
            m_colors = re.search(rb"/Colors\s+(\d+)", dp_bytes)
            m_bpc = re.search(rb"/BitsPerComponent\s+(\d+)", dp_bytes)
            cols = int(m_cols.group(1)) if m_cols else 1
            colors = int(m_colors.group(1)) if m_colors else 1
            bpc = int(m_bpc.group(1)) if m_bpc else 8
            bpp = max(1, (colors * bpc + 7) // 8)
            data = _unfilter_png_predictor(data, cols, bpp)
    return data


def _parse_pdf_xref_stream(
    data: bytes, xref_off: int, offsets: _PdfOffsets
) -> tuple[int | None, int | None] | None:
    """Parse a PDF 1.5 /Type /XRef stream object at `xref_off` and return (root_obj, prev_off)."""
    m_head = re.match(rb"\s*\d+\s+\d+\s+obj\b", data[xref_off : xref_off + 64])
    if not m_head:
        return None
    start = xref_off + m_head.end()
    end = data.find(b"endobj", start)
    obj_body = data[start:] if end == -1 else data[start:end]
    split = _extract_obj_dict_and_stream(obj_body)
    if split is None:
        return None
    dict_bytes, raw_stm = split
    if not re.search(rb"/Type\s*/XRef\b", dict_bytes):
        return None
    m_w = re.search(rb"/W\s*\[", dict_bytes)
    if not m_w:
        return None
    w_arr, _ = _extract_balanced_token(dict_bytes, m_w.end() - 1, b"[", b"]")
    widths = [int(x) for x in re.findall(rb"\d+", w_arr)]
    if len(widths) != 3:
        return None
    w0, w1, w2 = widths
    entry_size = w0 + w1 + w2
    if entry_size <= 0:
        return None

    m_size = re.search(rb"/Size\s+(\d+)", dict_bytes)
    size_val = int(m_size.group(1)) if m_size else 0
    m_idx = re.search(rb"/Index\s*\[", dict_bytes)
    if m_idx:
        idx_arr, _ = _extract_balanced_token(dict_bytes, m_idx.end() - 1, b"[", b"]")
        idx_nums = [int(x) for x in re.findall(rb"\d+", idx_arr)]
        ranges = [(idx_nums[i], idx_nums[i + 1]) for i in range(0, len(idx_nums) - 1, 2)]
    else:
        ranges = [(0, size_val)]

    decoded = _decode_pdf_stream_bytes(dict_bytes, raw_stm)
    pos = 0
    for start_num, count in ranges:
        for i in range(count):
            if pos + entry_size > len(decoded):
                break
            f0 = int.from_bytes(decoded[pos : pos + w0], "big") if w0 else 1
            f1 = int.from_bytes(decoded[pos + w0 : pos + w0 + w1], "big") if w1 else 0
            f2 = int.from_bytes(decoded[pos + w0 + w1 : pos + entry_size], "big") if w2 else 0
            pos += entry_size
            obj_num = start_num + i
            if obj_num in offsets or obj_num in offsets.compressed:
                continue
            if f0 == 1:
                offsets[obj_num] = f1
            elif f0 == 2:
                offsets.compressed[obj_num] = (f1, f2)

    m_root = re.search(rb"/Root\s+(\d+)\s+\d+\s+R\b", dict_bytes)
    m_prev = re.search(rb"/Prev\s+(\d+)", dict_bytes)
    return (int(m_root.group(1)) if m_root else None, int(m_prev.group(1)) if m_prev else None)


def _decode_pdf_objstm(data: bytes, offsets: _PdfOffsets, stm_obj: int) -> dict[int, bytes]:
    """Decompress and index all objects stored in a PDF 1.5 /ObjStm stream."""
    if stm_obj in offsets.objstm_cache:
        return offsets.objstm_cache[stm_obj]
    entries: dict[int, bytes] = {}
    offsets.objstm_cache[stm_obj] = entries
    stm_off = offsets.get(stm_obj)
    if stm_off is None or stm_off < 0 or stm_off >= len(data):
        return entries
    m_head = re.match(rb"\s*\d+\s+\d+\s+obj\b", data[stm_off : stm_off + 64])
    if not m_head:
        return entries
    start = stm_off + m_head.end()
    end = data.find(b"endobj", start)
    obj_body = data[start:] if end == -1 else data[start:end]
    split = _extract_obj_dict_and_stream(obj_body)
    if split is None:
        return entries
    dict_bytes, raw_stm = split
    if not re.search(rb"/Type\s*/ObjStm\b", dict_bytes):
        return entries
    m_n = re.search(rb"/N\s+(\d+)", dict_bytes)
    m_first = re.search(rb"/First\s+(\d+)", dict_bytes)
    if not m_n or not m_first:
        return entries
    n_objs = int(m_n.group(1))
    first = int(m_first.group(1))
    decoded = _decode_pdf_stream_bytes(dict_bytes, raw_stm)
    hdr_tokens = decoded[:first].split()
    pairs: list[tuple[int, int]] = []
    for i in range(0, min(len(hdr_tokens) - 1, n_objs * 2), 2):
        if hdr_tokens[i].isdigit() and hdr_tokens[i + 1].isdigit():
            pairs.append((int(hdr_tokens[i]), int(hdr_tokens[i + 1])))
    ordered = sorted(pairs, key=lambda p: p[1])
    for i, (obj_id, rel_off) in enumerate(ordered):
        abs_start = first + rel_off
        abs_end = (first + ordered[i + 1][1]) if i + 1 < len(ordered) else len(decoded)
        if 0 <= abs_start <= abs_end <= len(decoded):
            entries[obj_id] = decoded[abs_start:abs_end]
    return entries


def _parse_pdf_xref(data: bytes) -> tuple[dict[int, int], int | None]:
    """Parse classic PDF xref table(s) and PDF 1.5 /XRef + /ObjStm streams; fallback to scanning outside streams."""
    tail = data[max(0, len(data) - 4096) :]
    m_sx = re.findall(rb"startxref\s+(\d+)\s+%%EOF", tail)
    offsets = _PdfOffsets()
    root_obj: int | None = None
    visited: set[int] = set()

    if m_sx:
        xref_off = int(m_sx[-1])
        while 0 <= xref_off < len(data) and xref_off not in visited:
            visited.add(xref_off)
            sub = data[xref_off:]
            if not sub.startswith(b"xref"):
                try:
                    xres = _parse_pdf_xref_stream(data, xref_off, offsets)
                except (ValueError, zlib.error):
                    xres = None
                if xres is None:
                    break
                s_root, s_prev = xres
                if root_obj is None and s_root is not None:
                    root_obj = s_root
                xref_off = s_prev if s_prev is not None else -1
                continue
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
                        m_root = re.search(rb"/Root\s+(\d+)\s+\d+\s+R\b", tr_chunk)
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

    if (not offsets and not offsets.compressed) or root_obj is None:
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
        if not offsets.compressed:
            for obj_num in list(offsets):
                hdr_slice = _read_pdf_obj(data, offsets, obj_num)[:512]
                if re.search(rb"/Type\s*/ObjStm\b", hdr_slice):
                    try:
                        for c_id in _decode_pdf_objstm(data, offsets, obj_num):
                            if c_id not in offsets:
                                offsets.compressed.setdefault(c_id, (obj_num, 0))
                    except (ValueError, zlib.error):
                        pass
        for obj_num in list(offsets) + list(offsets.compressed):
            if re.search(rb"/Type\s*/Catalog\b", _read_pdf_obj(data, offsets, obj_num)):
                root_obj = obj_num
                break
        if root_obj is None:
            m_root = re.search(rb"/Root\s+(\d+)\s+\d+\s+R\b", tail)
            if m_root:
                root_obj = int(m_root.group(1))

    return offsets, root_obj


def _read_pdf_obj(data: bytes, offsets: dict[int, int], obj_num: int) -> bytes:
    off = offsets.get(obj_num)
    if off is not None and 0 <= off < len(data):
        m_head = re.match(rb"\s*\d+\s+\d+\s+obj\b", data[off : off + 64])
        if not m_head:
            return b""
        start = off + m_head.end()
        end = data.find(b"endobj", start)
        if end == -1:
            return data[start : start + 262144]
        return data[start:end]
    if isinstance(offsets, _PdfOffsets):
        comp = offsets.compressed.get(obj_num)
        if comp is not None:
            try:
                return _decode_pdf_objstm(data, offsets, comp[0]).get(obj_num, b"")
            except (ValueError, zlib.error):
                return b""
    return b""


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
        Path(tmp_html).resolve().as_uri(),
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
