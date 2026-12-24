"""LaTeX-to-MathML compiler and lightweight HTML/SVG DOM primitives for Stochology PDFs."""

from __future__ import annotations

import functools
import html
import re
from dataclasses import dataclass, field

HTML_VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)

def xml_escape_text(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def xml_escape_attr(text: str) -> str:
    return xml_escape_text(text).replace('"', "&quot;")


@dataclass(slots=True)
class Node:
    tag: str
    attrs: list[tuple[str, str]] = field(default_factory=list)
    children: list[Node | str] = field(default_factory=list)
    is_svg: bool = False


def render_node(node: Node | str) -> str:
    if isinstance(node, str):
        return xml_escape_text(node)

    attrs_str = (
        ""
        if not node.attrs
        else "".join(
            f' {k}="{xml_escape_attr(v)}"' if v is not None else f' {k}="{k}"'
            for k, v in node.attrs
        )
    )
    if not node.children:
        if node.is_svg or node.tag in HTML_VOID_TAGS:
            return f"<{node.tag}{attrs_str} />"
        return f"<{node.tag}{attrs_str}></{node.tag}>"

    # Keep CSS inside SVG <style> raw so selectors/quotes are preserved untouched.
    if node.tag == "style" and node.is_svg:
        inner = "".join(ch if isinstance(ch, str) else render_node(ch) for ch in node.children)
        return f"<{node.tag}{attrs_str}>{inner}</{node.tag}>"

    inner = "".join(render_node(ch) for ch in node.children)
    return f"<{node.tag}{attrs_str}>{inner}</{node.tag}>"

TEX_SYMBOLS: dict[str, tuple[str, str]] = {
    "alpha": ("mi", "α"),
    "beta": ("mi", "β"),
    "gamma": ("mi", "γ"),
    "delta": ("mi", "δ"),
    "epsilon": ("mi", "ϵ"),
    "varepsilon": ("mi", "ε"),
    "zeta": ("mi", "ζ"),
    "eta": ("mi", "η"),
    "theta": ("mi", "θ"),
    "vartheta": ("mi", "ϑ"),
    "iota": ("mi", "ι"),
    "kappa": ("mi", "κ"),
    "lambda": ("mi", "λ"),
    "mu": ("mi", "μ"),
    "nu": ("mi", "ν"),
    "xi": ("mi", "ξ"),
    "pi": ("mi", "π"),
    "varpi": ("mi", "ϖ"),
    "rho": ("mi", "ρ"),
    "varrho": ("mi", "ϱ"),
    "sigma": ("mi", "σ"),
    "varsigma": ("mi", "ς"),
    "tau": ("mi", "τ"),
    "upsilon": ("mi", "υ"),
    "phi": ("mi", "ϕ"),
    "varphi": ("mi", "φ"),
    "chi": ("mi", "χ"),
    "psi": ("mi", "ψ"),
    "omega": ("mi", "ω"),
    "Gamma": ("mi", "Γ"),
    "Delta": ("mi", "Δ"),
    "Theta": ("mi", "Θ"),
    "Lambda": ("mi", "Λ"),
    "Xi": ("mi", "Ξ"),
    "Pi": ("mi", "Π"),
    "Sigma": ("mi", "Σ"),
    "Upsilon": ("mi", "Υ"),
    "Phi": ("mi", "Φ"),
    "Psi": ("mi", "Ψ"),
    "Omega": ("mi", "Ω"),
    "ell": ("mi", "ℓ"),
    "infty": ("mi", "∞"),
    "emptyset": ("mi", "∅"),
    "varnothing": ("mi", "∅"),
    "partial": ("mo", "∂"),
    "nabla": ("mo", "∇"),
    "dots": ("mo", "…"),
    "ldots": ("mo", "…"),
    "cdots": ("mo", "⋯"),
    "vdots": ("mo", "⋮"),
    "ddots": ("mo", "⋱"),
    "prime": ("mo", "′"),
    "square": ("mo", "□"),
    "dagger": ("mo", "†"),
    "top": ("mo", "⊤"),
    "bot": ("mo", "⊥"),
    "perp": ("mo", "⊥"),
    "cdot": ("mo", "·"),
    "times": ("mo", "×"),
    "pm": ("mo", "±"),
    "mp": ("mo", "∓"),
    "circ": ("mo", "∘"),
    "ast": ("mo", "∗"),
    "star": ("mo", "⋆"),
    "oplus": ("mo", "⊕"),
    "otimes": ("mo", "⊗"),
    "cap": ("mo", "∩"),
    "cup": ("mo", "∪"),
    "sqcup": ("mo", "⊔"),
    "setminus": ("mo", "∖"),
    "wedge": ("mo", "∧"),
    "land": ("mo", "∧"),
    "vee": ("mo", "∨"),
    "lor": ("mo", "∨"),
    "neg": ("mo", "¬"),
    "lnot": ("mo", "¬"),
    "forall": ("mo", "∀"),
    "exists": ("mo", "∃"),
    "lbrace": ("mo", "{"),
    "rbrace": ("mo", "}"),
    "langle": ("mo", "⟨"),
    "rangle": ("mo", "⟩"),
    "lceil": ("mo", "⌈"),
    "rceil": ("mo", "⌉"),
    "lfloor": ("mo", "⌊"),
    "rfloor": ("mo", "⌋"),
    "lvert": ("mo", "|"),
    "rvert": ("mo", "|"),
    "lVert": ("mo", "‖"),
    "rVert": ("mo", "‖"),
    "Vert": ("mo", "‖"),
    "mid": ("mo", "∣"),
    "nmid": ("mo", "∤"),
    "parallel": ("mo", "∥"),
    "le": ("mo", "≤"),
    "leq": ("mo", "≤"),
    "ge": ("mo", "≥"),
    "geq": ("mo", "≥"),
    "ne": ("mo", "≠"),
    "neq": ("mo", "≠"),
    "approx": ("mo", "≈"),
    "equiv": ("mo", "≡"),
    "sim": ("mo", "∼"),
    "simeq": ("mo", "≃"),
    "cong": ("mo", "≅"),
    "asymp": ("mo", "≍"),
    "propto": ("mo", "∝"),
    "ll": ("mo", "≪"),
    "gg": ("mo", "≫"),
    "lesssim": ("mo", "≲"),
    "gtrsim": ("mo", "≳"),
    "lessgtr": ("mo", "≶"),
    "gtrless": ("mo", "≷"),
    "lesseqgtr": ("mo", "⋚"),
    "gtreqless": ("mo", "⋛"),
    "prec": ("mo", "≺"),
    "succ": ("mo", "≻"),
    "preceq": ("mo", "⪯"),
    "succeq": ("mo", "⪰"),
    "in": ("mo", "∈"),
    "notin": ("mo", "∉"),
    "ni": ("mo", "∋"),
    "subset": ("mo", "⊂"),
    "subseteq": ("mo", "⊆"),
    "subsetneq": ("mo", "⊊"),
    "supset": ("mo", "⊃"),
    "supseteq": ("mo", "⊇"),
    "vdash": ("mo", "⊢"),
    "nvdash": ("mo", "⊬"),
    "models": ("mo", "⊨"),
    "to": ("mo", "→"),
    "rightarrow": ("mo", "→"),
    "leftarrow": ("mo", "←"),
    "leftrightarrow": ("mo", "↔"),
    "longrightarrow": ("mo", "⟶"),
    "longleftarrow": ("mo", "⟵"),
    "longleftrightarrow": ("mo", "⟷"),
    "Longrightarrow": ("mo", "⟹"),
    "Longleftarrow": ("mo", "⟸"),
    "Longleftrightarrow": ("mo", "⟺"),
    "implies": ("mo", "⟹"),
    "iff": ("mo", "⟺"),
    "mapsto": ("mo", "↦"),
    "longmapsto": ("mo", "⟼"),
    "hookrightarrow": ("mo", "↪"),
    "rightleftharpoons": ("mo", "⇌"),
    "uparrow": ("mo", "↑"),
    "downarrow": ("mo", "↓"),
}

BIG_OPS: dict[str, str] = {
    "sum": "∑",
    "prod": "∏",
    "int": "∫",
    "oint": "∮",
    "bigcup": "⋃",
    "bigcap": "⋂",
    "bigvee": "⋁",
    "bigoplus": "⨁",
    "bigotimes": "⨂",
}

NAMED_LIMIT_OPS = frozenset({"lim", "liminf", "limsup", "sup", "inf", "max", "min", "argmax", "argmin"})
NAMED_FUNCS = frozenset(
    {
        "Pr",
        "det",
        "dim",
        "ker",
        "arg",
        "ln",
        "log",
        "exp",
        "sin",
        "cos",
        "tan",
        "sinh",
        "cosh",
        "tanh",
        "arcsin",
        "arccos",
        "arctan",
        "bmod",
    }
)

SPACING_CMDS: dict[str, str] = {
    ",": "0.167em",
    ":": "0.222em",
    ";": "0.278em",
    "!": "-0.167em",
    " ": "0.25em",
    "quad": "1em",
    "qquad": "2em",
    "thinspace": "0.167em",
    "medspace": "0.222em",
    "thickspace": "0.278em",
    "enspace": "0.5em",
}

TEX_ESCAPED_CHARS: dict[str, tuple[str, str]] = {
    "{": ("mo", "{"),
    "}": ("mo", "}"),
    "%": ("mo", "%"),
    "$": ("mo", "$"),
    "&": ("mo", "&"),
    "#": ("mo", "#"),
    "_": ("mo", "_"),
    "|": ("mo", "‖"),
}

ACCENT_CMDS: dict[str, str] = {
    "hat": "^",
    "widehat": "^",
    "bar": "¯",
    "overline": "¯",
    "tilde": "~",
    "widetilde": "~",
    "dot": "˙",
    "ddot": "¨",
    "vec": "→",
}

VARIANT_CMDS: dict[str, str] = {
    "mathrm": "normal",
    "mathbf": "bold",
    "boldsymbol": "bold-italic",
    "mathbb": "double-struck",
    "mathcal": "script",
    "mathsf": "sans-serif",
    "mathtt": "monospace",
}

SIZE_DELIM_CMDS = frozenset(
    {"left", "right", "middle", "bigl", "bigr", "Bigl", "Bigr", "big", "Big", "biggl", "biggr"}
)


_UNICODE_CMD_RE = re.compile(r"\\unicode\{\s*(?:0x|x)([0-9A-Fa-f]+)\s*\}")
_TEX_TOK_RE = re.compile(
    r"\s+"
    r"|(\\\\)"
    r"|\\([^\W\d_]+)"
    r"|\\(.)"
    r"|\\$"
    r"|([{}_^&])"
    r"|(\d+(?:\.\d+)*)"
    r"|([^\W\d_])"
    r"|(\S)",
    re.DOTALL,
)
_TOK_KIND = (None, "rowsep", "cmd", "esc", None, "num", "ident", "op")


def _preprocess_tex(raw: str) -> str:
    s = html.unescape(raw)
    s = s.replace("’", "'").replace("‘", "'").replace("–", "-").replace("—", "-")
    if "\\unicode" in s:
        s = _UNICODE_CMD_RE.sub(lambda m: chr(int(m.group(1), 16)), s)
    return s.strip()


def _tokenize_tex(s: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    append = tokens.append
    tok_kind = _TOK_KIND
    for m in _TEX_TOK_RE.finditer(s):
        idx = m.lastindex
        if idx is None:
            continue
        val = m.group(idx)
        append((tok_kind[idx] or val, val))
    return tokens


def _extract_braced_raw(s: str, pos: int) -> tuple[str, int]:
    """Read `{...}` starting near pos, preserving spaces literally for \\text."""
    while pos < len(s) and s[pos].isspace():
        pos += 1
    if pos >= len(s) or s[pos] != "{":
        if pos < len(s):
            return s[pos], pos + 1
        return "", pos
    depth = 0
    start = pos + 1
    i = pos
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            i += 2
            continue
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                return s[start:i], i + 1
        i += 1
    return s[start:], len(s)


_TEXT_CMD_PREFIXES = (
    (r"\operatorname", "operatorname"),
    (r"\textit", "textit"),
    (r"\texttt", "texttt"),
    (r"\text", "text"),
)


class TexParser:
    """Compile a LaTeX math expression into a Presentation MathML `Node`."""

    def __init__(self, tex: str, display: bool = False) -> None:
        self.raw = _preprocess_tex(tex)
        self.display = display
        self.text_literals: list[str] = []
        masked = self._mask_text_commands(self.raw)
        self.tokens = _tokenize_tex(masked)
        self.pos = 0

    def _mask_text_commands(self, s: str) -> str:
        if r"\text" not in s and r"\operatorname" not in s:
            return s
        out: list[str] = []
        i = 0
        n = len(s)
        while i < n:
            matched = None
            if s[i] == "\\":
                for prefix, cmd in _TEXT_CMD_PREFIXES:
                    if s.startswith(prefix, i) and (i + len(prefix) == n or not s[i + len(prefix)].isalpha()):
                        matched = cmd
                        i += len(prefix)
                        break
            if matched is not None:
                content, i = _extract_braced_raw(s, i)
                clean = (
                    content.replace("\\&", "&")
                    .replace("\\%", "%")
                    .replace("\\_", "_")
                    .replace("\\#", "#")
                    .replace("\\$", "$")
                    .replace("\\{", "{")
                    .replace("\\}", "}")
                )
                idx = len(self.text_literals)
                self.text_literals.append(f"{matched}:{clean}")
                out.append(f"\\textlit{{{idx}}}")
                continue
            out.append(s[i])
            i += 1
        return "".join(out)

    def peek(self, offset: int = 0) -> tuple[str, str] | None:
        idx = self.pos + offset
        if 0 <= idx < len(self.tokens):
            return self.tokens[idx]
        return None

    def consume(self) -> tuple[str, str] | None:
        tok = self.peek()
        if tok is not None:
            self.pos += 1
        return tok

    def parse(self) -> Node:
        nodes = self._parse_seq(stop_tokens=frozenset())
        body = nodes[0] if len(nodes) == 1 else Node("mrow", children=nodes)
        attrs = [
            ("xmlns", "http://www.w3.org/1998/Math/MathML"),
            ("display", "block" if self.display else "inline"),
        ]
        return Node("math", attrs=attrs, children=[body])

    def _wrap_row(self, items: list[Node | str]) -> Node:
        if not items:
            return Node("mrow")
        if len(items) == 1 and isinstance(items[0], Node):
            return items[0]
        return Node("mrow", children=items)

    def _parse_group_or_atom(self, variant: str | None = None) -> Node:
        tok = self.peek()
        if tok is None:
            return Node("mrow")
        if tok[0] == "{":
            self.consume()
            items = self._parse_seq(stop_tokens=frozenset({"}"}), variant=variant)
            if self.peek() == ("}", "}"):
                self.consume()
            return self._wrap_row(items)
        atom = self._parse_atom(variant=variant)
        return atom if atom is not None else Node("mrow")

    def _parse_optional_bracket(self) -> Node | None:
        if self.peek() != ("op", "["):
            return None
        self.consume()
        items: list[Node | str] = []
        while (tok := self.peek()) is not None and tok != ("op", "]"):
            items.append(self._parse_scripted_atom())
        if self.peek() == ("op", "]"):
            self.consume()
        return self._wrap_row(items)

    def _collect_variant_run(self, variant: str) -> Node:
        if self.peek() != ("{", "{"):
            return self._parse_group_or_atom(variant=variant)
        self.consume()
        items = self._parse_seq(stop_tokens=frozenset({"}"}), variant=variant)
        if self.peek() == ("}", "}"):
            self.consume()
        if variant in ("normal", "bold", "sans-serif", "monospace"):
            merged: list[Node | str] = []
            for item in items:
                if (
                    merged
                    and isinstance(merged[-1], Node)
                    and merged[-1].tag == "mi"
                    and isinstance(item, Node)
                    and item.tag == "mi"
                    and dict(merged[-1].attrs).get("mathvariant") == dict(item.attrs).get("mathvariant") == variant
                ):
                    merged[-1].children[0] = str(merged[-1].children[0]) + str(item.children[0])
                else:
                    merged.append(item)
            items = merged
        return self._wrap_row(items)

    def _parse_delim_token(self) -> Node | None:
        tok = self.peek()
        if tok is None:
            return None
        kind, val = tok
        if kind == "op" and val == ".":
            self.consume()
            return None
        if kind == "esc" and val in TEX_ESCAPED_CHARS:
            self.consume()
            t, ch = TEX_ESCAPED_CHARS[val]
            return Node(t, [("stretchy", "true")], [ch])
        if kind == "cmd" and val in TEX_SYMBOLS:
            self.consume()
            t, ch = TEX_SYMBOLS[val]
            return Node(t, [("stretchy", "true")], [ch])
        if kind == "op" and val in "()[]|/":
            self.consume()
            return Node("mo", [("stretchy", "true")], [val])
        return Node("mo", [("stretchy", "true")], [self.consume()[1]])

    def _parse_env(self, env_name: str) -> Node:
        rows: list[list[Node]] = []
        current_row: list[Node] = []
        current_cell: list[Node | str] = []

        def flush_cell() -> None:
            current_row.append(self._wrap_row(current_cell.copy()))
            current_cell.clear()

        def flush_row() -> None:
            flush_cell()
            rows.append(current_row.copy())
            current_row.clear()

        while (tok := self.peek()) is not None:
            if tok == ("cmd", "end"):
                self.consume()
                _ = self._parse_raw_brace_text()
                break
            if tok == ("rowsep", "\\\\"):
                self.consume()
                if self.peek() == ("op", "["):
                    _ = self._parse_optional_bracket()
                flush_row()
                continue
            if tok == ("&", "&"):
                self.consume()
                flush_cell()
                continue
            current_cell.append(self._parse_scripted_atom())

        if current_cell or current_row:
            flush_row()
        if rows and len(rows[-1]) == 1 and isinstance(rows[-1][0], Node) and rows[-1][0].tag == "mrow" and not rows[-1][0].children:
            rows.pop()

        mtrs = [Node("mtr", children=[Node("mtd", children=[cell]) for cell in r]) for r in rows]
        if env_name == "bmatrix":
            return Node(
                "mrow",
                children=[
                    Node("mo", [("stretchy", "true")], ["["]),
                    Node("mtable", children=mtrs),
                    Node("mo", [("stretchy", "true")], ["]"]),
                ],
            )
        if env_name == "pmatrix":
            return Node(
                "mrow",
                children=[
                    Node("mo", [("stretchy", "true")], ["("]),
                    Node("mtable", children=mtrs),
                    Node("mo", [("stretchy", "true")], [")"]),
                ],
            )
        if env_name == "smallmatrix":
            return Node(
                "mtable",
                attrs=[("displaystyle", "false"), ("rowspacing", "0.2em"), ("columnspacing", "0.4em")],
                children=mtrs,
            )
        if env_name == "cases":
            return Node(
                "mrow",
                children=[
                    Node("mo", [("stretchy", "true")], ["{"]),
                    Node("mtable", attrs=[("columnalign", "left left"), ("columnspacing", "1em")], children=mtrs),
                ],
            )
        if env_name == "aligned":
            max_cols = max((len(r) for r in rows), default=2)
            aligns = " ".join("right" if idx % 2 == 0 else "left" for idx in range(max_cols))
            return Node("mtable", attrs=[("columnalign", aligns), ("columnspacing", "0.25em")], children=mtrs)
        return Node("mtable", children=mtrs)

    def _parse_raw_brace_text(self) -> str:
        tok = self.peek()
        if tok == ("{", "{"):
            self.consume()
            parts: list[str] = []
            depth = 1
            while (t := self.consume()) is not None:
                if t[0] == "{":
                    depth += 1
                elif t[0] == "}":
                    depth -= 1
                    if depth == 0:
                        break
                parts.append(t[1])
            return "".join(parts)
        return self.consume()[1] if tok else ""

    def _parse_atom(self, variant: str | None = None) -> Node | None:
        tok = self.peek()
        if tok is None:
            return None
        kind, val = tok

        if kind == "{":
            return self._parse_group_or_atom(variant=variant)
        if kind == "num":
            self.consume()
            attrs = [("mathvariant", variant)] if variant else []
            return Node("mn", attrs=attrs, children=[val])
        if kind == "ident":
            self.consume()
            attrs = [("mathvariant", variant)] if variant else []
            return Node("mi", attrs=attrs, children=[val])
        if kind == "op":
            self.consume()
            if val == "'":
                return Node("mo", children=["′"])
            return Node("mo", children=[val])
        if kind == "esc":
            self.consume()
            if val in SPACING_CMDS:
                return Node("mspace", [("width", SPACING_CMDS[val])])
            if val in TEX_ESCAPED_CHARS:
                t, ch = TEX_ESCAPED_CHARS[val]
                return Node(t, children=[ch])
            return Node("mo", children=[val])
        if kind == "cmd":
            self.consume()
            if val == "textlit":
                idx = int(self._parse_raw_brace_text())
                kind_lit, content = self.text_literals[idx].split(":", 1)
                if kind_lit == "operatorname":
                    return Node("mo", [("mathvariant", "normal")], [content])
                lead_sp = content != content.lstrip(" ")
                trail_sp = content != content.rstrip(" ")
                trimmed = content.strip(" ")
                if not trimmed:
                    return Node("mspace", [("width", "0.25em")])
                if lead_sp or trail_sp:
                    seq: list[Node | str] = []
                    if lead_sp:
                        seq.append(Node("mspace", [("width", "0.22em")]))
                    seq.append(Node("mtext", children=[trimmed]))
                    if trail_sp:
                        seq.append(Node("mspace", [("width", "0.22em")]))
                    return Node("mrow", children=seq)
                return Node("mtext", children=[content])
            if val == "mkern":
                num_parts: list[str] = []
                while (nt := self.peek()) is not None and not (nt[0] == "ident" and nt[1] in ("m", "u", "e", "p")):
                    if nt[0] in ("num", "op"):
                        num_parts.append(self.consume()[1])
                    else:
                        break
                for _ in range(2):
                    if self.peek() is not None and self.peek()[0] == "ident" and self.peek()[1] in ("m", "u", "e", "x", "p", "t"):
                        self.consume()
                try:
                    mu = float("".join(num_parts) or "3")
                    em = max(0.05, mu / 18.0)
                    return Node("mspace", [("width", f"{em:.3f}em")])
                except ValueError:
                    return Node("mspace", [("width", "0.2em")])
            if val in SPACING_CMDS:
                return Node("mspace", [("width", SPACING_CMDS[val])])
            if val in SIZE_DELIM_CMDS:
                delim = self._parse_delim_token()
                return delim if delim is not None else Node("mrow")
            if val == "begin":
                env_name = self._parse_raw_brace_text()
                return self._parse_env(env_name)
            if val == "frac":
                return Node("mfrac", children=[self._parse_group_or_atom(), self._parse_group_or_atom()])
            if val == "tfrac":
                return Node(
                    "mstyle",
                    [("displaystyle", "false")],
                    [Node("mfrac", children=[self._parse_group_or_atom(), self._parse_group_or_atom()])],
                )
            if val == "dfrac":
                return Node(
                    "mstyle",
                    [("displaystyle", "true")],
                    [Node("mfrac", children=[self._parse_group_or_atom(), self._parse_group_or_atom()])],
                )
            if val == "binom":
                top = self._parse_group_or_atom()
                bot = self._parse_group_or_atom()
                return Node(
                    "mrow",
                    children=[
                        Node("mo", [("stretchy", "true")], ["("]),
                        Node("mfrac", [("linethickness", "0")], [top, bot]),
                        Node("mo", [("stretchy", "true")], [")"]),
                    ],
                )
            if val == "sqrt":
                idx = self._parse_optional_bracket()
                rad = self._parse_group_or_atom()
                return Node("mroot", children=[rad, idx]) if idx is not None else Node("msqrt", children=[rad])
            if val in ACCENT_CMDS:
                base = self._parse_group_or_atom(variant=variant)
                return Node("mover", [("accent", "true")], [base, Node("mo", children=[ACCENT_CMDS[val]])])
            if val == "underline":
                base = self._parse_group_or_atom(variant=variant)
                return Node("munder", children=[base, Node("mo", [("stretchy", "true")], ["_"])])
            if val == "underbrace":
                base = self._parse_group_or_atom(variant=variant)
                return Node("munder", children=[base, Node("mo", [("stretchy", "true")], ["⏟"])])
            if val == "stackrel":
                top = self._parse_group_or_atom()
                base = self._parse_group_or_atom()
                return Node("mover", children=[base, top])
            if val == "xrightarrow":
                sub = self._parse_optional_bracket()
                sup = self._parse_group_or_atom()
                arrow = Node("mo", [("stretchy", "true")], ["→"])
                return Node("munderover", children=[arrow, sub, sup]) if sub is not None else Node("mover", children=[arrow, sup])
            if val in VARIANT_CMDS:
                return self._collect_variant_run(VARIANT_CMDS[val])
            if val == "not":
                nxt = self._parse_atom()
                if isinstance(nxt, Node) and nxt.children and isinstance(nxt.children[0], str):
                    neg_map = {"→": "↛", "=": "≠", "≡": "≢", "∈": "∉", "⊂": "⊄", "⊆": "⊈", "∼": "≁", "≈": "≉"}
                    ch = nxt.children[0]
                    nxt.children[0] = neg_map.get(ch, ch + "\u0338")
                    return nxt
                return Node("mo", children=["¬"])
            if val in BIG_OPS:
                return Node("mo", [("movablelimits", "true")], [BIG_OPS[val]])
            if val in NAMED_LIMIT_OPS:
                op_text = {"liminf": "lim\u2009inf", "limsup": "lim\u2009sup"}.get(val, val)
                return Node("mo", [("mathvariant", "normal"), ("movablelimits", "true")], [op_text])
            if val in NAMED_FUNCS:
                return Node("mi", [("mathvariant", "normal")], [val])
            if val == "pmod":
                arg = self._parse_group_or_atom()
                return Node(
                    "mrow",
                    children=[
                        Node("mspace", [("width", "0.444em")]),
                        Node("mo", children=["("]),
                        Node("mi", [("mathvariant", "normal")], ["mod"]),
                        Node("mspace", [("width", "0.278em")]),
                        arg,
                        Node("mo", children=[")"]),
                    ],
                )
            if val in TEX_SYMBOLS:
                t, ch = TEX_SYMBOLS[val]
                attrs = [("mathvariant", variant)] if variant and t == "mi" else []
                return Node(t, attrs=attrs, children=[ch])
            raise ValueError(f"Unsupported LaTeX command '\\{val}' in TeX: {self.raw!r}")

        self.consume()
        return Node("mtext", children=[val])

    def _parse_scripted_atom(self, variant: str | None = None) -> Node:
        base = self._parse_atom(variant=variant)
        if base is None:
            return Node("mrow")

        sub: Node | None = None
        sup: Node | None = None
        primes: list[str] = []

        while (tok := self.peek()) is not None:
            if tok[0] == "op" and tok[1] == "'":
                self.consume()
                primes.append("′")
                continue
            if tok == ("cmd", "prime"):
                self.consume()
                primes.append("′")
                continue
            if tok[0] == "_" and sub is None:
                self.consume()
                sub = self._parse_group_or_atom(variant=variant)
                continue
            if tok[0] == "^" and sup is None:
                self.consume()
                sup = self._parse_group_or_atom(variant=variant)
                continue
            break

        if primes:
            prime_node = Node("mo", children=["".join(primes)])
            sup = prime_node if sup is None else Node("mrow", children=[prime_node, sup])

        if sub is None and sup is None:
            return base

        use_underover = (
            isinstance(base, Node)
            and (
                (
                    base.tag == "munder"
                    and len(base.children) == 2
                    and isinstance(base.children[1], Node)
                    and base.children[1].children == ["⏟"]
                )
                or (dict(base.attrs).get("movablelimits") == "true" and self.display)
            )
        )
        if use_underover:
            if sub is not None and sup is not None:
                return Node("munderover", children=[base, sub, sup])
            if sub is not None:
                return Node("munder", children=[base, sub])
            return Node("mover", children=[base, sup])  # type: ignore[list-item]

        if sub is not None and sup is not None:
            return Node("msubsup", children=[base, sub, sup])
        if sub is not None:
            return Node("msub", children=[base, sub])
        return Node("msup", children=[base, sup])  # type: ignore[list-item]

    def _parse_seq(self, stop_tokens: frozenset[str], variant: str | None = None) -> list[Node | str]:
        items: list[Node | str] = []
        while (tok := self.peek()) is not None:
            if tok[0] in stop_tokens or tok == ("cmd", "end") or tok[0] in ("rowsep", "&"):
                break
            items.append(self._parse_scripted_atom(variant=variant))
        return items


@functools.lru_cache(maxsize=1024)
def _split_wide_display_tex(expr: str) -> tuple[str, ...]:
    """Break wide single-line display equations into readable stacked clauses for 16x23cm print."""
    cleaned = expr.strip()
    if r"\begin{" in cleaned or len(cleaned) <= 125:
        return (cleaned,)

    def _scan_step(text: str, i: int, depth: int, lr_depth: int) -> tuple[int, int, int, str]:
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            if text[i + 1].isalpha():
                j = i + 1
                while j < len(text) and text[j].isalpha():
                    j += 1
                cmd = text[i + 1 : j]
                if cmd == "left":
                    lr_depth += 1
                elif cmd == "right":
                    lr_depth = max(0, lr_depth - 1)
                return j, depth, lr_depth, cmd
            return i + 2, depth, lr_depth, text[i + 1]
        if ch == "{":
            return i + 1, depth + 1, lr_depth, "{"
        if ch == "}":
            return i + 1, max(0, depth - 1), lr_depth, "}"
        return i + 1, depth, lr_depth, ch

    # Pass 1: split top-level \qquad / \quad separators.
    pass1: list[str] = []
    start = 0
    i = 0
    depth = 0
    lr_depth = 0
    while i < len(cleaned):
        nxt, new_depth, new_lr, tok = _scan_step(cleaned, i, depth, lr_depth)
        if depth == 0 and lr_depth == 0 and tok in ("quad", "qquad"):
            piece = cleaned[start:i].strip()
            if piece:
                pass1.append(piece)
            start = nxt
            while start < len(cleaned) and cleaned[start].isspace():
                start += 1
        i = nxt
        depth = new_depth
        lr_depth = new_lr
    tail = cleaned[start:].strip()
    if tail:
        pass1.append(tail)
    if not pass1:
        pass1 = [cleaned]

    # Pass 2: wrap remaining overly long single clauses at top-level relations or + \underbrace.
    relation_cmds = frozenset({"le", "leq", "ge", "geq", "implies"})
    result: list[str] = []
    for clause in pass1:
        if r"\begin{" in clause or len(clause) <= 165:
            result.append(clause)
            continue
        sub_start = 0
        j = 0
        c_depth = 0
        c_lr = 0
        while j < len(clause):
            nxt, new_depth, new_lr, tok = _scan_step(clause, j, c_depth, c_lr)
            can_split = (
                c_depth == 0
                and c_lr == 0
                and (j - sub_start) >= 78
                and (
                    tok in relation_cmds
                    or (tok == "=" and (j == 0 or clause[j - 1] != ":"))
                    or (tok == "+" and clause[nxt:].lstrip().startswith(r"\underbrace"))
                )
            )
            if can_split:
                head = clause[sub_start:j].strip()
                if head:
                    result.append(head)
                    sub_start = j
            j = nxt
            c_depth = new_depth
            c_lr = new_lr
        rem = clause[sub_start:].strip()
        if rem:
            result.append(rem)
    return tuple(result) or (cleaned,)


_MATH_SPAN_RE = re.compile(r"\$\$([\s\S]*?)\$\$|\$([^$]+?)\$")


@functools.lru_cache(maxsize=4096)
def _parse_tex_cached(clause: str, display: bool) -> Node:
    return TexParser(clause, display=display).parse()


def compile_math_in_text(text: str) -> list[Node | str]:
    """Split text around $$...$$ and $...$ math spans and compile each to MathML."""
    if "$" not in text:
        return [text]

    parts: list[Node | str] = []
    pos = 0
    for match in _MATH_SPAN_RE.finditer(text):
        start, end = match.span()
        if start > pos:
            parts.append(text[pos:start])
        if match.group(1) is not None:
            clauses = _split_wide_display_tex(match.group(1))
            math_nodes: list[Node | str] = []
            for clause in clauses:
                math_node = _parse_tex_cached(clause, True)
                if len(clause) > 135 or (r"\begin{" in clause and len(clause) > 220):
                    math_node = Node(
                        math_node.tag,
                        [*math_node.attrs, ("class", "math-compact")],
                        math_node.children,
                        math_node.is_svg,
                    )
                math_nodes.append(math_node)
            parts.append(Node("span", [("class", "math-display")], math_nodes))
        else:
            parts.append(_parse_tex_cached(match.group(2), False))
        pos = end
    if pos < len(text):
        parts.append(text[pos:])
    return parts


def clean_heading_tex(title: str) -> str:
    """Turn inline LaTeX markers in SUMMARY/title strings into readable plain text."""
    s = re.sub(r"\$\$?([^$]+?)\$\$?", lambda m: _plain_tex(m.group(1)), title)
    s = s.replace(r"\_", "_").replace("*", "").replace("`", "")
    return re.sub(r"\s+", " ", s).strip()


def _plain_tex(expr: str) -> str:
    expr = html.unescape(expr)
    expr = expr.replace(r"\_", "_")
    expr = expr.replace(r"\binom{7}{3}", "C(7,3)")
    expr = re.sub(r"\\(?:mathrm|mathcal|mathbb|text)\{([^}]*)\}", r"\1", expr)
    expr = expr.replace("_{", "_").replace("}", "").replace("{", "")
    expr = expr.replace(r"\ge", "≥").replace(r"\le", "≤").replace(r"\to", "→")
    return expr
