"""Optical GPOS kerning classes and zero feature for Telos Stochs (UI)."""

from __future__ import annotations

from metrics import StyleSpec

_CLASSES = {
    "@A": ["A", "Agrave", "Aacute", "Acircumflex", "Atilde", "Adieresis", "Aring", "Amacron"],
    "@C": ["C", "Ccedilla", "Cacute", "Ccaron", "G", "O", "Ograve", "Oacute", "Ocircumflex", "Otilde", "Odieresis", "Omacron", "Q", "Oslash"],
    "@F": ["F"],
    "@L": ["L", "Lslash"],
    "@P": ["P"],
    "@R": ["R"],
    "@T": ["T", "Tdotbelow"],
    "@V": ["V"],
    "@W": ["W"],
    "@Y": ["Y", "Yacute"],
    "@a": ["a", "agrave", "aacute", "acircumflex", "atilde", "adieresis", "aring", "amacron", "ae"],
    "@o": ["c", "ccedilla", "d", "e", "egrave", "eacute", "ecircumflex", "edieresis", "emacron", "g", "o", "ograve", "oacute", "ocircumflex", "otilde", "odieresis", "omacron", "oslash", "oe", "q"],
    "@r": ["r", "rdotbelow"],
    "@u": ["u", "ugrave", "uacute", "ucircumflex", "udieresis", "umacron", "n", "ntilde", "m", "p"],
    "@v": ["v", "w"],
    "@y": ["y", "yacute", "ydieresis"],
    "@t": ["t", "tdotbelow"],
    "@f": ["f"],
    "@punct_low": ["period", "comma"],
    "@quote": ["quotesingle", "quotedbl", "quoteleft", "quoteright", "quotedblleft", "quotedblright"],
}

_PAIRS: list[tuple[str, str, int]] = [
    ("@A", "@V", -56), ("@A", "@W", -48), ("@A", "@T", -52), ("@A", "@Y", -60), ("@A", "@C", -20),
    ("@V", "@A", -56), ("@W", "@A", -48), ("@T", "@A", -52), ("@Y", "@A", -60), ("@F", "@A", -54),
    ("@P", "@A", -48), ("@L", "@T", -48), ("@L", "@V", -52), ("@L", "@W", -44), ("@L", "@Y", -56),
    ("@C", "@A", -18), ("@C", "@V", -20), ("@C", "@Y", -24), ("@R", "@V", -22), ("@R", "@Y", -26),
    ("@R", "@T", -20),
    ("@T", "@o", -54), ("@T", "@a", -48), ("@T", "@r", -42), ("@T", "@u", -36), ("@T", "@y", -36),
    ("@V", "@o", -48), ("@V", "@a", -46), ("@V", "@r", -38), ("@V", "@u", -34),
    ("@W", "@o", -42), ("@W", "@a", -40), ("@W", "@r", -34), ("@W", "@u", -28),
    ("@Y", "@o", -56), ("@Y", "@a", -52), ("@Y", "@r", -44), ("@Y", "@u", -38),
    ("@F", "@o", -42), ("@F", "@a", -42), ("@F", "@r", -30),
    ("@P", "@o", -26), ("@P", "@a", -32),
    ("@A", "@v", -28), ("@A", "@y", -28), ("@A", "@t", -18),
    ("@a", "@v", -20), ("@a", "@y", -20), ("@o", "@v", -16), ("@o", "@y", -16),
    ("@v", "@o", -22), ("@v", "@a", -24), ("@y", "@o", -22), ("@y", "@a", -24),
    ("@r", "@o", -18), ("@r", "@a", -18), ("@f", "@o", -18), ("@f", "@a", -18), ("@t", "@o", -12),
    ("@F", "@punct_low", -68), ("@P", "@punct_low", -64), ("@T", "@punct_low", -58),
    ("@V", "@punct_low", -64), ("@W", "@punct_low", -56), ("@Y", "@punct_low", -68),
    ("@r", "@punct_low", -44), ("@v", "@punct_low", -46), ("@y", "@punct_low", -46),
    ("@A", "@quote", -46), ("@L", "@quote", -42), ("@f", "@quote", 22),
    ("@quote", "@a", -28), ("@quote", "@o", -24), ("@quote", "@t", -16), ("@quote", "@A", -46),
]


def build_sans_fea(style: StyleSpec, available_glyphs: set[str]) -> str:
    """Emit GPOS kern + zero feature for Telos Stochs."""
    if style.is_mono:
        return ""
    scale = 0.90 if style.weight_class >= 600 else 1.0
    lines = [
        "languagesystem DFLT dflt;",
        "languagesystem latn dflt;",
        "",
        "feature zero {",
        "  sub zero by zero.slash;",
        "} zero;",
        "",
    ]
    valid_classes: dict[str, list[str]] = {}
    for cname, members in _CLASSES.items():
        present = [g for g in members if g in available_glyphs]
        if present:
            valid_classes[cname] = present
            lines.append(f"{cname} = [{' '.join(present)}];")
    lines.append("")
    lines.append("feature kern {")
    for left, right, val in _PAIRS:
        if left in valid_classes and right in valid_classes:
            kval = int(round(val * scale))
            lines.append(f"  pos {left} {right} {kval};")
    lines.append("} kern;")
    lines.append("")
    return "\n".join(lines)
